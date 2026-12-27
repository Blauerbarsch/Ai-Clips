"""KI-Clips: Wan 2.2 (14B, Bild zu Video) in ComfyUI bewegt einzelne Szenen oder alle.

Die Figuren und Orte kommen weiter aus dem gewählten Stil. Zu jeder ausgewählten Szene rendert Remotion ein Standbild ohne Schrift,
Wan macht daraus Bewegung, und das fertige Video zeigt an dieser Stelle den Clip. So sehen die Leute überall gleich aus.
Untertitel, Comic-Wörter, Sprechblasen, Geräusche und Stimme liegen wie immer darüber.

Bewegung („motion“ in den Einstellungen eines Auftrags):
  figures  nur die Figuren, ohne Grafikkarte
  mixed    die großen Momente jedes Parts als KI-Clip ("clips" = wie viele), der Rest mit Figuren
  clips    jede Szene als KI-Clip"""
import contextlib
import glob
import hashlib
import http.client
import json
import math
import os
import re
import shutil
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
MIN_FREE_GB = 13                # freier Grafikspeicher
MIN_RAM_GB = 24                 # freier Arbeitsspeicher vor dem Start: ein Modell, der Textteil und ComfyUI (geschätzt)
STOP_RAM_GB = 3                 # darunter hört das Rechnen auf
FLOWS = ("workflows/wan22_14b_i2v_1.json", "workflows/wan22_14b_i2v_2.json")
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
    if d.get("visual") == "film":           # der Stil „Film“ rechnet seine Szenen selbst
        return "figures", DEFAULT_CLIPS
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
            "gb": round(sum(f[2] for f in miss) / 1e9), "ram_free": memory()[0], "ram_need": _min_ram(cfg)}


def check(cfg, d, now=False):
    """Fehlt etwas, soll das vor dem Start auffallen und nicht erst nach dem Sprechen der Stimme. now = der Auftrag beginnt jetzt,
    dann zählt auch der gerade freie Arbeitsspeicher. In der Warteschlange kann sich der noch ändern."""
    if choice(d)[0] == "figures":
        return
    s = state(cfg)
    if not s["ready"]:
        raise RuntimeError(("Für KI-Clips fehlt noch das Modell Wan 2.2 14B" if s["comfy"] else "Für KI-Clips fehlen noch ComfyUI und das Modell Wan 2.2 14B")
                           + f" (etwa {s['gb']} GB). Beides gibt es auf der Seite „Einrichtung“. Mit „Figuren“ geht es sofort.")
    total, need = memory()[1], _min_ram(cfg)
    if total is not None and total < need:
        raise RuntimeError(f"Dieser PC hat {total:.0f} GB Arbeitsspeicher, KI-Clips brauchen etwa {need:.0f} GB freien. Mit „Figuren“ geht es sofort.")
    if now:
        enough_ram(cfg)


class LowMemory(Exception):
    """Der Arbeitsspeicher wird knapp, die Clips hören sofort auf."""


def memory():
    """-> (freier, gesamter Arbeitsspeicher in GB), (None, None) = unbekannt. Frei heißt: ohne Auslagern verfügbar."""
    try:
        if os.name == "nt":
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in (
                    "total", "free", "page_total", "page_free", "virtual_total", "virtual_free", "extended")]
            st = Status(size=ctypes.sizeof(Status))
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return None, None
            return st.free / 1e9, st.total / 1e9
        with open("/proc/meminfo", encoding="ascii") as f:
            kb = {line.split(":")[0]: int(line.split()[1]) for line in f}
        return kb["MemAvailable"] * 1024 / 1e9, kb["MemTotal"] * 1024 / 1e9
    except (OSError, KeyError, ValueError, IndexError, AttributeError):
        return None, None


def _min_ram(cfg):
    return float(cfg["global"].get("clip_min_ram_gb", MIN_RAM_GB))


def enough_ram(cfg):
    """Lieber gar nicht anfangen, als den PC zum Auslagern zu bringen."""
    free, need = memory()[0], _min_ram(cfg)
    if free is not None and free < need:
        raise RuntimeError(f"Für KI-Clips ist gerade zu wenig Arbeitsspeicher frei: {free:.0f} GB von etwa {need:.0f} GB, die nötig sind. "
                           "Schließ andere große Programme und starte noch einmal. Mit „Figuren“ geht es sofort.")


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
    tick(Text, Anteil) für die Anzeige, darf zum Abbrechen eine Ausnahme werfen.

    Wan 2.2 14B besteht aus zwei Modellen zu je 14 GB. Damit nie beide im Arbeitsspeicher liegen, rechnet erst das eine für alle Clips
    seine Hälfte, wird entladen, und dann macht das andere alle fertig. Fortsetzungen langer Szenen kommen in der nächsten Runde."""
    say, g = tick or (lambda label, part: None), cfg["global"]
    say("Standbilder für die KI-Clips", 0)
    stills(still_props(props, picked, folder))
    flows = [os.path.join(base, f) for f in g.get("clip_workflows", FLOWS)]
    version = ""
    for flow in flows:
        with open(flow, encoding="utf-8") as f:
            version += f.read()
    cache = os.path.join(base, "cache", "clips")
    os.makedirs(cache, exist_ok=True)
    w, h = size(props["width"], props["height"])
    parts = {i: pieces(props["scenes"][i]["end"] - props["scenes"][i]["start"]) for i in picked}
    total, out, failed, error, low = sum(map(len, parts.values())), [], set(), "", False
    steps, took = 0, ([], [])         # fertige Halbschritte, Sekunden je Sekunde Clip und Modell
    visuals.COMFY_URL = comfy.settings(cfg)["url"]
    need = {**cfg, "global": {**g, "comfy": {**(g.get("comfy") or {}), "min_free_gb": max(MIN_FREE_GB, comfy.settings(cfg)["min_free_gb"])}}}
    with contextlib.ExitStack() as stack:       # ComfyUI startet erst, wenn wirklich ein Clip fehlt
        running = False
        for k in range(max(map(len, parts.values()))):
            now = []
            for i in picked:
                if i in failed or k >= len(parts[i]):
                    continue
                start, prompt = os.path.join(folder, f"start_{i}.png"), _prompt(props["scenes"][i], style)
                with open(start, "rb") as f:
                    key = hashlib.sha1(f.read() + json.dumps([prompt, w, h, parts[i][k][1], version]).encode()).hexdigest()[:16]
                now.append((i, start, prompt, key, os.path.join(cache, key + ".mp4")))
            todo = [j for j in now if not os.path.exists(j[4])]
            steps += 2 * (len(now) - len(todo))
            for half, flow in enumerate(flows if todo else []):
                if running:
                    _unload()
                for i, start, prompt, key, clip in todo:
                    if i in failed or low:
                        continue
                    frames, latent, t0 = parts[i][k][1], os.path.join(folder, key + ".latent"), time.time()
                    try:
                        if not running:
                            say("ComfyUI startet", steps / (2 * total))
                            enough_ram(cfg)
                            stack.enter_context(comfy.need(need, base, log))
                            running = True

                        def waiting(t0=t0, steps=steps, half=half):
                            free = memory()[0]
                            if free is not None and free < STOP_RAM_GB:
                                raise LowMemory(f"Der Arbeitsspeicher ist fast voll (noch {free:.1f} GB frei).")
                            left = (2 * total - steps) / 2 * (sum(p[1] for ps in parts.values() for p in ps) / FPS / total) * _pace(took) - (time.time() - t0)
                            say(f"KI-Clips, Schritt {steps + 1} von {2 * total}, noch {about(max(5, left))}", steps / (2 * total))
                        waiting()
                        values = {"%IMAGE%": visuals._comfy_upload(start, f"aiclips_{key}.png"), "%PROMPT%": prompt, "%SEED%": int(key[:8], 16),
                                  "%WIDTH%": w, "%HEIGHT%": h, "%LENGTH%": frames}
                        if half:
                            values["%LATENT%"] = visuals._comfy_upload(latent, f"aiclips_{key}.latent")
                        target = clip if half else latent
                        visuals.comfy_run(flow, values, target + ".tmp", timeout=3600, tick=waiting)
                        os.replace(target + ".tmp", target)
                        took[half].append((time.time() - t0) / (frames / FPS))
                        steps += 1
                    except LowMemory as e:
                        error, low = str(e), True
                        log(f"    {error} Die KI-Clips hören hier auf, damit der PC nicht hängen bleibt.")
                    except (OSError, RuntimeError, LookupError, ValueError, http.client.HTTPException) as e:
                        error = str(e)[:300]
                        failed.add(i)
                        log(f"    KI-Clip für Szene {i + 1} hat nicht geklappt: {error}")
                        if not running:             # ComfyUI startet gar nicht: weitere Versuche bringen nichts
                            low = True
            for i, start, prompt, key, clip in now:
                if i in failed or not os.path.exists(clip):
                    failed.add(i)
                    continue
                seconds, frames = parts[i][k]
                name, begin = f"clip_{i}_{k}.mp4", props["scenes"][i]["start"] + k * seconds
                shutil.copyfile(clip, os.path.join(folder, name))
                out.append({"src": f"{url}/{name}", "start": round(begin, 3), "end": round(begin + seconds, 3), "rate": round(frames / FPS / seconds, 4), "scene": i})
                log(f"    KI-Clip für Szene {i + 1} fertig: {props['scenes'][i].get('motion', '')[:90]}")
                if k + 1 < len(parts[i]):
                    try:
                        _last_frame(clip, start)
                    except (OSError, subprocess.SubprocessError) as e:
                        error = str(e)[:300]
                        failed.add(i)
            if low:
                failed.update(i for i in picked if k + 1 < len(parts[i]))
                break
        if running:
            _unload()           # ein ComfyUI, das weiterläuft, soll den Speicher vor dem Rendern hergeben
    _tidy(cfg)
    out = [c for c in out if c["scene"] not in failed]
    if not out:
        raise RuntimeError(f"Kein KI-Clip hat geklappt: {error} Mit „Figuren“ geht es ohne ComfyUI.")
    if failed:
        log(f"    {len(failed)} von {len(picked)} Szenen zeigen stattdessen die Figuren.")
    if took[0] and took[1]:
        setup.save_state(clip_rate=round(_pace(took), 1))
    return sorted(out, key=lambda c: c["start"])


def _pace(took):
    """Rechensekunden je Sekunde Clip, beide Modelle zusammen. Der erste Lauf lädt das Modell mit und zählt nur, wenn es keinen zweiten gibt."""
    mid = [sorted(t[1:] or t)[len(t[1:] or t) // 2] for t in took if t]
    return sum(mid) if len(mid) == 2 else rate()[0]


def _unload():
    try:
        visuals._comfy_json("/free", {"unload_models": True, "free_memory": True})
    except (OSError, ValueError, http.client.HTTPException):
        pass


def _tidy(cfg):
    """Löscht, was für die Clips in den Ordnern von ComfyUI entstanden ist. Die fertigen Clips liegen in cache/clips."""
    code = setup.comfy_code(comfy.settings(cfg)["dir"])
    for pattern in ("input/aiclips_*.png", "input/aiclips_*.latent", "output/ai-clips/zwischen_*.latent", "output/ai-clips/clip_*.mp4"):
        for f in glob.glob(os.path.join(glob.escape(code), *pattern.split("/"))) if code else []:
            with contextlib.suppress(OSError):
                os.remove(f)


def about(seconds):
    m = seconds / 60
    return "unter 1 Min." if m < 0.75 else f"etwa {round(m)} Min." if m < 90 else f"etwa {m / 60:.1f} Std.".replace(".", ",", 1)
