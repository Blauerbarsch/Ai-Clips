"""KI-Clips: Wan 2.2 (14B, Bild zu Video) in ComfyUI bewegt einzelne Szenen oder alle.

Die Figuren und Orte kommen weiter aus dem gewählten Stil. Zu jeder ausgewählten Szene rendert Remotion ein Standbild ohne Schrift,
Wan macht daraus Bewegung, und das fertige Video zeigt an dieser Stelle den Clip. So sehen die Leute überall gleich aus.
Untertitel, Comic-Wörter, Sprechblasen, Geräusche und Stimme liegen wie immer darüber.

Bewegung („motion“ in den Einstellungen eines Auftrags):
  figures  nur die Figuren, ohne Grafikkarte
  mixed    die großen Momente jedes Parts als KI-Clip ("clips" = wie viele), der Rest mit Figuren
  clips    jede Szene als KI-Clip"""
import contextlib
import hashlib
import http.client
import json
import math
import os
import re
import subprocess
import time

from . import comfy, llm, setup, styles, visuals

MODES = ("figures", "mixed", "clips")
DEFAULT_CLIPS, MAX_CLIPS = 3, 10
MODEL = "wan14"                 # Eintrag in setup.MODELS
FPS, MAX_FRAMES = 16, 81        # dafür ist Wan 2.2 14B gemacht: höchstens 5 Sekunden am Stück
STRETCH = 1.2                   # so viel langsamer darf ein Clip laufen, bevor ein zweiter dazukommt
MIN_SECONDS = 1.2               # kürzere Szenen lohnen keinen Clip
AREA = 480 * 848                # Bildpunkte je Bild, etwa 480p
RATE = 24.0                     # geschätzte Rechensekunden je Sekunde Clip (RTX 4080 Super), bis die erste Messung da ist
START_SECONDS = 60              # ComfyUI starten, Modell laden, Standbilder: einmal je Part
MIN_FREE_GB = 13
PROMPTS = 1                     # Stand der Anleitung unten: höher zählen, dann werden gespeicherte Pläne neu beschrieben

GUIDE = """You direct short animated clips. A video model gets one picture of a scene and brings it to life for a few seconds.
You get the title of a story and its numbered scenes: the sentence, who is in the picture and which thing is visible.
Answer with one line per scene, nothing else:
number | weight | movement
- weight: 0 to 10, how much the scene gains from real movement. 9 or 10 = the spectacular moments people remember: something
  crashes, explodes, chases, transforms, a big reveal, the punchline. 0 to 3 = somebody only talks, thinks or explains.
- movement: 10 to 30 plain English words. Say what the people and things that are IN the picture physically do, in the order it
  happens, with a clear beginning and end: the man slams the fridge door, the plates jump, he grabs his head in horror.
  Only what a camera can see. No names (say the woman, the boss, the duck), no thoughts, no dialogue, no text, no new people.
  Big, funny, readable acting. Do not mention the camera or the style."""
KEEP = ("Same characters, same faces, same clothes and same place as in the first picture, smooth natural full body movement, "
        "expressive face, static camera, no text")
FACES = {"Smile": "smiles", "SmileBig": "smiles happily", "SmileLol": "laughs", "Cute": "smiles sweetly", "Cheeky": "grins cheekily", "Calm": "looks calm",
         "Angry": "gets angry", "Rage": "rages", "VeryAngry": "rages", "Fear": "is terrified", "ConcernedFear": "gets scared", "Concerned": "worries",
         "Awe": "stares in amazement", "Tired": "sags tiredly", "Suspicious": "squints suspiciously", "Contempt": "looks down on the others", "Solemn": "looks sad"}
ACTS = {"walk": "walks", "shake": "trembles", "sob": "sobs", "jump": "jumps up and down", "laugh": "shakes with laughter"}
THINGS = {"launch": "lifts off with fire and smoke", "fly": "flies through the air", "drive": "rolls in", "spin": "spins", "fall": "falls down hard",
          "shake": "shakes violently", "grow": "grows bigger and bigger", "break": "breaks apart"}


# ---------------------------------------------------------------- Einstellungen, Dauer, Modell
def choice(d):
    """Aus den Feldern eines Auftrags -> (Bewegung, Zahl der Clips je Part). Unbekanntes wird zu Figuren."""
    d = d or {}
    mode = d.get("motion") if d.get("motion") in MODES else "figures"
    try:
        n = int(float(d.get("clips") or DEFAULT_CLIPS))
    except (TypeError, ValueError, OverflowError):
        n = DEFAULT_CLIPS
    return mode, min(MAX_CLIPS, max(1, n))


def rate():
    """-> (Rechensekunden je Sekunde Clip, auf diesem Rechner gemessen?)"""
    r = setup.load_state().get("clip_rate")
    return (float(r), True) if isinstance(r, (int, float)) and r > 0 else (RATE, False)


def extra_seconds(d, parts, seconds):
    """So lange rechnen die Clips etwa zusätzlich. seconds = Länge aller Parts zusammen."""
    mode, n = choice(d)
    if mode == "figures":
        return 0
    moving = seconds if mode == "clips" else min(seconds, parts * n * 4)     # eine Szene dauert im Schnitt 4 s
    return moving * rate()[0] + parts * START_SECONDS


def state(cfg):
    """Für die Oberfläche: Tempo und ob ComfyUI und das Modell da sind."""
    r, measured = rate()
    code = setup.comfy_code(comfy.settings(cfg)["dir"])
    miss = setup._model_missing(code, setup.MODELS[MODEL]) if code else setup.MODELS[MODEL]["files"]
    return {"rate": round(r, 1), "measured": measured, "start": START_SECONDS, "comfy": bool(code), "ready": bool(code) and not miss,
            "gb": round(sum(f[2] for f in miss) / 1e9)}


def check(cfg, d):
    """Fehlt etwas, soll das vor dem Start auffallen und nicht erst nach dem Sprechen der Stimme."""
    if choice(d)[0] == "figures":
        return
    s = state(cfg)
    if not s["ready"]:
        raise RuntimeError(("Für KI-Clips fehlt noch das Modell Wan 2.2 14B" if s["comfy"] else "Für KI-Clips fehlen noch ComfyUI und das Modell Wan 2.2 14B")
                           + f" (etwa {s['gb']} GB). Beides gibt es auf der Seite „Einrichtung“. Mit „Figuren“ geht es sofort.")


# ---------------------------------------------------------------- Was bewegt sich, welche Szenen lohnen sich
def describe(plan, texts, log=print, tick=None):
    """Lässt das Sprachmodell zu jeder Szene Bewegung und Gewicht aufschreiben (scene["motion"], scene["weight"]). Ohne Modell kommt
    beides aus dem Szenenplan. -> True, wenn sich der Plan geändert hat."""
    if plan.get("motions") == PROMPTS:
        return False
    todo, found = plan["scenes"], {}
    try:
        for a in range(0, len(todo), 20):
            part = todo[a:a + 20]
            lines = [f"{i + 1} | {' '.join(texts[s['first_sentence']:s['last_sentence'] + 1])} | {_who(s, plan)} | {_thing(s) or '-'}" for i, s in enumerate(part)]
            text = llm.chat(GUIDE, f"Story: {texts[0]}\n\n" + "\n".join(lines), max_tokens=len(part) * 60 + 100, temperature=0.6, cancelled=tick)
            for m in re.finditer(r"^\W*(\d+)\s*\|\s*(\d+)[^|\n]*\|(.+)$", text, re.M):
                move = " ".join(re.sub(r"[|*\"„“]", " ", m[3]).split())[:260]
                if 0 < int(m[1]) <= len(part) and len(move) > 8:
                    found[a + int(m[1]) - 1] = (min(10, int(m[2])), move)
    except llm.LLMError as e:
        log(f"    Bewegungen kommen aus dem Szenenplan, das Sprachmodell fehlt: {e}")
    for i, s in enumerate(todo):
        s["weight"], s["motion"] = found.get(i) or (_weight(s), _movement(s, plan))
    if found:       # sonst beim nächsten Mal noch einmal versuchen
        plan["motions"] = PROMPTS
    return bool(found)


def _person(actor, plan):
    kind = (plan.get("cast") or {}).get(actor["id"], {}).get("species", "human")
    return "person" if kind in ("human", "") else kind.replace("alien_", "") + (" alien" if kind.startswith("alien") else "")


def _who(s, plan):
    return " and ".join(f"{_person(a, plan)} ({a.get('face', 'Calm')})" for a in s["actors"]) or "nobody, only the thing"


def _thing(s):
    giant = s.get("giant") or ""
    return s.get("show") or (s.get("item") if s.get("item") not in (None, "", "none") else "") or (f"giant {giant.split('_')[0]}" if giant else "")


def _movement(s, plan):
    """Ersatz ohne Sprachmodell: Mimik und Bewegung aus dem Szenenplan in Worten."""
    out = []
    for a in s["actors"]:
        late = a.get("face2") if a.get("face2") not in (None, "none") else ""
        anim = a.get("anim2") if a.get("anim2") not in (None, "none", "idle") else a.get("anim")
        does = [ACTS.get(anim, ""), FACES.get(a.get("face"), ""), late and "then suddenly " + FACES.get(late, "changes expression")]
        out.append(f"the {_person(a, plan)} " + (", ".join(x for x in does if x) or "gestures lively"))
    thing = _thing(s)
    if thing:
        out.append(f"the {thing} " + THINGS.get(s.get("show_move"), "moves a little"))
    return "; ".join(out) or "everything in the picture comes to life"


def _weight(s):
    face = any(a.get("face2") not in (None, "none") for a in s["actors"])
    return min(10, 2 + 3 * bool(s.get("giant")) + 3 * (s.get("show_move") not in (None, "none")) + 2 * bool(s.get("punch"))
               + (s.get("particles") not in (None, "none")) + bool(s.get("word")) + face)


def pick(scenes, mode, count):
    """Nummern der Szenen eines Parts, die ein Clip werden. Gemischt: der Anfang (er entscheidet, ob jemand dranbleibt) und die
    stärksten Momente, möglichst nicht direkt hintereinander."""
    long = [i for i, s in enumerate(scenes) if s["end"] - s["start"] >= MIN_SECONDS]
    if mode == "clips":
        return long
    if mode != "mixed" or not long:
        return []
    got = [long[0]]
    while len(got) < min(count, len(long)):
        left = [i for i in long if i not in got]
        got.append(max(left, key=lambda i: (scenes[i].get("weight", 0) - 4 * any(abs(i - g) == 1 for g in got), -i)))
    return sorted(got)


def pieces(seconds):
    """Eine Szene -> [(Länge im Video, Bilder)]. Wan kann 5 Sekunden, längere Szenen gehen mit dem letzten Bild weiter."""
    n = max(1, math.ceil(seconds / (MAX_FRAMES / FPS * STRETCH) - 1e-6))
    frames = min(MAX_FRAMES, 4 * math.ceil(seconds / n * FPS / 4) + 1)        # Wan rechnet in Viererschritten plus 1
    return [(seconds / n, frames)] * n


def size(width, height):
    """Bildgröße für Wan: gleiche Form wie das Video, durch 16 teilbar."""
    k = math.sqrt(AREA / (width * height))
    return round(width * k / 16) * 16, round(height * k / 16) * 16


# ---------------------------------------------------------------- Rechnen
def still_props(props, picked, folder):
    """Angaben für render.mjs: ein Bild je Szene ohne Schrift, kurz nach Beginn, wenn alle an ihrem Platz stehen."""
    blank = {"word": "", "bubble": "", "bubble_actor": "", "item_label": "", "particles": "none", "punch": False}
    shots = []
    for i in picked:
        s = props["scenes"][i]
        shots.append({"at": round(s["start"] + min(1.0, 0.45 * (s["end"] - s["start"])), 3), "out": os.path.join(folder, f"start_{i}.png")})
    return {**props, "scenes": [{**s, **blank} for s in props["scenes"]], "captions": False, "outroText": "", "outroStart": None, "plain": True, "stills": shots}


def _prompt(scene, style):
    look = styles.STYLES.get(style, {}).get("thing", "comic illustration, thick black ink outlines, flat bold colors")
    return f"{scene.get('motion') or 'the characters move and react lively'}. {look}. {KEEP}"


def _last_frame(clip, out):
    """Letztes Bild eines Clips, damit der nächste dort weitermacht."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-0.5", "-i", clip, "-update", "1", out], check=True, stdin=subprocess.DEVNULL)


def make(props, picked, style, cfg, base, folder, url, stills, log=print, tick=None):
    """Rechnet die Clips und legt sie in folder ab. stills(Angaben) rendert die Standbilder. -> [{src, start, end, rate, scene}] für Auto.tsx.
    tick(Text, Anteil) für die Anzeige, darf zum Abbrechen eine Ausnahme werfen."""
    say, g = tick or (lambda label, part: None), cfg["global"]
    say("Standbilder für die KI-Clips", 0)
    stills(still_props(props, picked, folder))
    flow = os.path.join(base, g.get("clip_workflow", "workflows/wan22_14b_i2v.json"))
    with open(flow, encoding="utf-8") as f:
        version = f.read()
    cache = os.path.join(base, "cache", "clips")
    os.makedirs(cache, exist_ok=True)
    w, h = size(props["width"], props["height"])
    jobs = [(i, k, *p) for i in picked for k, p in enumerate(pieces(props["scenes"][i]["end"] - props["scenes"][i]["start"]))]
    out, timed, failed, error = [], [], set(), ""
    visuals.COMFY_URL = comfy.settings(cfg)["url"]
    need = {**cfg, "global": {**g, "comfy": {**(g.get("comfy") or {}), "min_free_gb": max(MIN_FREE_GB, comfy.settings(cfg)["min_free_gb"])}}}
    with contextlib.ExitStack() as stack:       # ComfyUI startet erst, wenn wirklich ein Clip fehlt
        running = False
        for n, (i, k, seconds, frames) in enumerate(jobs):
            if i in failed:
                continue
            scene, start = props["scenes"][i], os.path.join(folder, f"start_{i}.png")
            prompt = _prompt(scene, style)
            with open(start, "rb") as f:
                key = hashlib.sha1(f.read() + json.dumps([prompt, w, h, frames, version]).encode()).hexdigest()[:16]
            clip = os.path.join(cache, key + ".mp4")
            try:
                if not os.path.exists(clip):
                    if not running:
                        say("ComfyUI startet", n / len(jobs))
                        stack.enter_context(comfy.need(need, base, log))
                        running = True
                    t0, left = time.time(), sum(j[3] for j in jobs[n:]) / FPS
                    per = sorted(timed)[len(timed) // 2] if timed else rate()[0]

                    def waiting(n=n, t0=t0, left=left, per=per):
                        say(f"KI-Clip {n + 1} von {len(jobs)}, noch {about(max(5, left * per - (time.time() - t0)))}", n / len(jobs))
                    waiting()
                    visuals.comfy_run(flow, {"%IMAGE%": visuals._comfy_upload(start, f"aiclips_{key}.png"), "%PROMPT%": prompt, "%SEED%": int(key[:8], 16),
                                             "%WIDTH%": w, "%HEIGHT%": h, "%LENGTH%": frames}, clip + ".tmp", timeout=3600, tick=waiting)
                    os.replace(clip + ".tmp", clip)
                    timed.append((time.time() - t0) / (frames / FPS))
                    log(f"    KI-Clip {n + 1} von {len(jobs)} fertig ({time.time() - t0:.0f} s): {scene.get('motion', '')[:90]}")
                name = f"clip_{i}_{k}.mp4"
                with open(clip, "rb") as a, open(os.path.join(folder, name), "wb") as b:
                    b.write(a.read())
                if n + 1 < len(jobs) and jobs[n + 1][0] == i:
                    _last_frame(clip, start)
            except (OSError, RuntimeError, LookupError, ValueError, http.client.HTTPException, subprocess.SubprocessError) as e:
                error = str(e)[:300]
                failed.add(i)
                log(f"    KI-Clip {n + 1} hat nicht geklappt: {error}")
                if not running:             # ComfyUI startet gar nicht: weitere Versuche bringen nichts
                    break
                continue
            begin = scene["start"] + k * seconds
            out.append({"src": f"{url}/{name}", "start": round(begin, 3), "end": round(begin + seconds, 3), "rate": round(frames / FPS / seconds, 4), "scene": i})
    if not out:
        raise RuntimeError(f"Kein KI-Clip hat geklappt: {error} Mit „Figuren“ geht es ohne ComfyUI.")
    if failed:
        log(f"    {len(failed)} von {len(picked)} Szenen zeigen stattdessen die Figuren.")
        out = [c for c in out if c["scene"] not in failed]
    # Der erste Clip lädt das Modell mit und zählt nur, wenn es keinen zweiten gibt
    if timed:
        real = sorted(timed[1:] or timed)
        setup.save_state(clip_rate=round(real[len(real) // 2], 1))
    return out


def about(seconds):
    m = seconds / 60
    return "unter 1 Min." if m < 0.75 else f"etwa {round(m)} Min." if m < 90 else f"etwa {m / 60:.1f} Std.".replace(".", ",", 1)
