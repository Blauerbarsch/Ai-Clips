#!/usr/bin/env python3
"""Reddit Story Video Factory – Massenproduktion von 9:16-Story-Videos.

  python factory.py fetch   [--profile hfy]            Storys von Reddit in die Queue holen
  python factory.py produce [--profile hfy] [--count 3] Videos aus der Queue rendern
  python factory.py run     [--count 2]                 fetch + produce für alle Profile (für Cronjob)
  python factory.py add --profile hfy --file story.txt  eigene Story importieren (1. Zeile = Titel)
  python factory.py stats                               Überblick über die Queue
  python factory.py ui                                  Browser-Oberfläche (http://127.0.0.1:8765)
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import traceback

import numpy as np
import soundfile as sf
import yaml

from rvf import clips as ai_clips, things, textproc, tts, subs, card, render, fetch, motion, scenes, visuals, render3d, lowpoly_plan, cartoon_plan, styles, cliff, film, film_plan
from rvf import lang as langs
from rvf import llm, planner, setup, storage, storygen, updater
from rvf.db import DB

BASE = os.path.dirname(os.path.abspath(__file__))


def _merge(a, b):
    for k, v in (b or {}).items():
        a[k] = _merge(a.get(k) or {}, v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return a


def load_cfg(path):
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    _merge(cfg, setup.config_defaults())   # in der Einrichtung gewählter ComfyUI-Ordner
    # Eigene Einstellungen in config.local.yaml überschreiben config.yaml und bleiben beim Aktualisieren erhalten.
    local = os.path.join(os.path.dirname(os.path.abspath(path)), "config.local.yaml")
    if os.path.exists(local):
        with open(local, encoding="utf-8") as f:
            _merge(cfg, yaml.safe_load(f))
    g = cfg["global"]
    if updater.release(BASE) and g["output_dir"] == "output":     # Windows-Setup: Videos nicht im Programmordner verstecken
        g["output_dir"] = setup.videos_dir()
    for k in ("output_dir", "db_path", "models_dir"):
        g[k] = os.path.join(BASE, g[k])
    return cfg


def profiles(cfg, name=None):
    for pname, prof in cfg["profiles"].items():
        if name and pname != name:
            continue
        if not name and prof.get("enabled", True) is False:
            continue
        yield pname, prof


# ---------------------------------------------------------------- fetch
def cmd_fetch(cfg, db, args):
    g = cfg["global"]
    for pname, prof in profiles(cfg, args.profile):
        new = 0
        for sub in prof.get("subreddits", []):
            try:
                posts = fetch.fetch_subreddit(sub, prof.get("sort", "top"), prof.get("time_filter", "week"),
                                              ua=g["user_agent"])
            except Exception as e:
                print(f"  ! r/{sub}: {e}")
                continue
            ok = [p for p in posts if fetch.acceptable(p, prof)]
            added = sum(db.add(p, pname) for p in ok)
            new += added
            print(f"  r/{sub}: {len(posts)} Posts, {len(ok)} passend, {added} neu")
            time.sleep(1.5)
        print(f"[{pname}] {new} neue Storys in der Queue")


# ---------------------------------------------------------------- produce
def _scene_times(plan, starts, duration):
    segs = []
    for sc in plan["scenes"]:
        ids = [i for i in range(sc["first_sentence"], sc["last_sentence"] + 1) if i in starts]
        if ids:
            segs.append([starts[ids[0]], sc])
    if not segs:
        raise ValueError("Keine Szenen für diesen Part")
    segs[0][0] = 0.0
    return [(st, segs[k + 1][0] if k + 1 < len(segs) else duration + 0.2, sc) for k, (st, sc) in enumerate(segs)]


def build_lowpoly_track(out, plan, starts, sent_ids, duration, audio, prof, g, tmp):
    """Low-Poly-3D: Szenenplan -> JSON-Spec -> three.js-Renderer (headless Chrome) -> Videospur."""
    env, efps = motion.envelope(audio, tts.SR, fps=30)
    cast = plan.get("cast", {})
    sc_out = []
    for k, (st, en, sc) in enumerate(_scene_times(plan, starts, duration)):
        sc2 = {kk: v for kk, v in sc.items() if kk not in ("first_sentence", "last_sentence")}
        sc2["actors"] = [{**cast.get(a["id"], {}), **a, "seed": i * 13} for i, a in enumerate(sc.get("actors", []))]
        sc_out.append({**sc2, "start": st, "end": en, "seed": k + 1})
    sc = 1280 / max(g["width"], g["height"])
    rw, rh = int(g["width"] * sc) // 2 * 2, int(g["height"] * sc) // 2 * 2
    spec = {"width": rw, "height": rh, "outWidth": g["width"], "outHeight": g["height"], "fps": g["fps"],
            "duration": duration + 0.1, "accent": prof["accent_color"], "env": [round(float(x), 3) for x in env],
            "envFps": efps, "scenes": sc_out}
    sp = os.path.join(tmp, "lowpoly_spec.json")
    with open(sp, "w") as f:
        json.dump(spec, f)
    subprocess.run(["node", os.path.join(BASE, "lowpoly", "render.mjs"), sp, out], check=True)


class Cancelled(Exception):
    """Auftrag wurde in der Oberfläche abgebrochen."""


def _run_node(cmd, cwd, progress):
    """Startet render.mjs, reicht dessen JSON-Fortschritt weiter und beendet ihn bei Abbruch sauber."""
    import signal
    kw = {"start_new_session": True} if os.name != "nt" else {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace", **kw)
    err, tail, bundle = None, [], None
    try:
        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except ValueError:
                tail = (tail + [line])[-20:]
                continue
            if ev.get("step") == "error":
                err = ev.get("error", "")
            elif ev.get("step") == "bundled":
                bundle = ev.get("dir")
            elif progress:
                pct = float(ev.get("pct", 0))
                progress(ev.get("step"), pct)
        proc.wait()
    except BaseException:
        try:
            if os.name != "nt":
                os.killpg(proc.pid, signal.SIGTERM)
            else:
                proc.terminate()
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        raise
    finally:
        _drop_bundle(bundle)
    if proc.returncode != 0:
        msg = (err or "\n".join(tail) or f"Exit-Code {proc.returncode}").strip()
        raise RuntimeError("Rendern fehlgeschlagen: " + _explain(msg))


def _drop_bundle(path):
    """Löscht den Remotion-Bundle-Ordner eines Laufs (Kopie von cartoon/public, über 100 MB), auch nach Fehler oder Abbruch.
    Nur Ordner namens remotion-webpack-bundle-* im Temp-Ordner, nichts anderes."""
    import shutil
    import tempfile
    if not path:
        return
    path = os.path.realpath(path)
    tmp = os.path.realpath(tempfile.gettempdir())
    if os.path.dirname(path) == tmp and os.path.basename(path).startswith("remotion-webpack-bundle-") and os.path.isdir(path):
        shutil.rmtree(path, ignore_errors=True)


def _explain(msg):
    """Häufige technische Fehler in verständliche Sätze übersetzen (Original bleibt dahinter)."""
    low = msg.lower()
    hints = [("enospc", "Kein Speicherplatz mehr frei."),
             ("no space left", "Kein Speicherplatz mehr frei."),
             ("failed to launch the browser", "Der Render-Browser startet nicht. Bitte die Installation erneut ausführen."),
             ("could not find chrome", "Der Render-Browser fehlt. Bitte die Installation erneut ausführen."),
             ("cannot find module", "Ein Programmteil fehlt. Bitte die Installation erneut ausführen."),
             ("timeout", "Ein Bild hat zu lange gebraucht (Zeitüberschreitung)."),
             ("out of memory", "Zu wenig Arbeitsspeicher.")]
    for k, h in hints:
        if k in low:
            return f"{h}\n\nDetails: {msg[-1500:]}"
    return msg[-2000:]


def build_cartoon_video(mp4, plan, tl, sent_ids, duration, audio, prof, g, row, part_label, outro, captions, tmp,
                        progress=None, lang="en", images=None, moving=None):
    """2D-Comic (Remotion, Ordner cartoon/): Szenenplan + Stimme -> fertiges MP4 inkl. Untertitel, SFX, Musik.
    moving(props, Ordner, Adresse, Standbild-Renderer) rechnet KI-Clips, siehe rvf/clips.py."""
    import shutil
    import uuid
    starts = {sid: tl[k][0] for k, sid in enumerate(sent_ids)}
    scs = []
    for st, en, sc in _scene_times(plan, starts, duration):
        scs.append({**{k: v for k, v in sc.items() if k not in ("first_sentence", "last_sentence")},
                    "start": round(st, 3), "end": round(en, 3)})
    words = [{"s": round(a, 3), "e": round(b, 3), "w": w} for a, b, w, _ in subs.word_times(tl)]
    cdir = os.path.join(BASE, "cartoon")
    job = "jobs/" + uuid.uuid4().hex[:10]
    jdir = os.path.join(cdir, "public", job)
    os.makedirs(jdir, exist_ok=True)
    try:
        sf.write(os.path.join(jdir, "voice.wav"), audio, tts.SR)
        things.attach(scs, images or {}, plan.get("cast") or {"me": {}}, jdir, job)
        props = {"style": prof["visual"], "width": g["width"], "height": g["height"], "duration": round(duration + 0.6, 3),
                 "voice": job + "/voice.wav", "music": "music.wav", "musicVolume": prof.get("music_volume", 0.13),
                 "subreddit": row.get("subreddit") or (prof.get(lang) or {}).get("subreddit_label") or prof.get("subreddit_label", ""), "title": tl[0][2],
                 "partLabel": part_label or "", "titleEnd": round(tl[0][1] + 0.35, 3),
                 "outroText": outro[0] if outro else "", "outroStart": outro[1] if outro else None,
                 "lang": lang, "cast": plan.get("cast", {}), "scenes": scs, "words": words, "captions": bool(captions),
                 "hot": plan.get("hot_words", [])}
        props["scenes"][-1]["end"] = props["duration"]   # sonst wären die letzten Bilder schwarz
        pp = os.path.join(tmp, "props.json")
        styles.add_choice(props, langs.choice(lang), last_part=not outro)
        node = shutil.which("node", path=os.environ.get("RVF_NODE_PATH", "") + os.pathsep + os.environ.get("PATH", ""))
        if not node:
            raise RuntimeError("Node.js wurde nicht gefunden. Bitte die Installation erneut ausführen.")

        def run(data, tell):
            with open(pp, "w", encoding="utf-8") as f:
                json.dump(data, f)
            cmd = [node, os.path.join(cdir, "render.mjs"), pp, os.path.abspath(mp4)]
            if g.get("render_concurrency"):
                cmd.append(str(g["render_concurrency"]))
            _run_node(cmd, cdir, tell)

        if moving:
            props["clips"] = moving(props, jdir, job, run)
        run(props, progress)
    finally:
        shutil.rmtree(jdir, ignore_errors=True)


def build_scene_track(out, plan, starts, sent_ids, duration, prof, g, tmp):
    """Ordnet jeder Szene ihren Zeitraum in diesem Part zu und rendert die Bildspur."""
    segs = []
    for sc in plan["scenes"]:
        ids = [i for i in range(sc["first_sentence"], sc["last_sentence"] + 1) if i in starts]
        if ids:
            segs.append([starts[ids[0]], sc])
    if sent_ids[0] == 0 and segs and segs[0][0] > 0:
        segs[0][0] = 0.0
    if not segs:
        raise ValueError("Keine Szenen für diesen Part")
    segs[0][0] = 0.0
    cache = os.path.join(BASE, "cache", "images")
    out_segs = []
    for k, (st, sc) in enumerate(segs):
        end = segs[k + 1][0] if k + 1 < len(segs) else duration + 0.2
        prompt = scenes.full_prompt(sc, plan, prof.get("scene_light", ""))
        prov = prof.get("image_provider", "comfy")
        vcfg = {**g, **prof}
        vcfg = {k: (os.path.join(BASE, v) if k.endswith("_workflow") and isinstance(v, str) else v)
                for k, v in vcfg.items()}
        img = visuals.scene_image(prompt, cache, prov, seed=k, cfg=vcfg)
        mode = prof.get("visual_mode", "camera")
        if mode == "ai_video" or (mode == "hybrid" and k == 0):
            out_segs.append((visuals.scene_clip(img, sc["motion_prompt"] or "subtle motion, slow camera push", cache,
                                                provider=prov, cfg=vcfg), end - st))
        else:
            out_segs.append((img, end - st, sc.get("camera", "push_in")))
    render3d.mixed_track(out_segs, out, g["width"], g["height"], g["fps"], tmp)


def write_overlay(path, audio, tl, duration, card_end, has_next, prof, g, font_family, sid, minimal=False, lang="en"):
    """Eine ASS-Datei mit allen animierten Ebenen: Untertitel, Orb, Fortschritt, HUD, Outro."""
    th = motion.THEMES[prof.get("theme", "cosmos")]
    acc, acc2 = prof["accent_color"], prof.get("accent2", th["accent2"])
    words = subs.word_times(tl[1:-1] if has_next else tl[1:])   # "Follow for part X!" kommt als Banner
    W, H = g["width"], g["height"]
    fs = int(g["font_size"] * min(W, H) / 1080 * (0.85 if W > H else 1.0))
    cap_y = int(H * (0.58 if H > W else 0.80))
    ev = subs.caption_events(words, th, acc, acc2, fs, g["max_words_per_caption"],
                             set(w.lower() for w in prof.get("emphasis", [])), y=cap_y, x=W // 2) \
        if g.get("captions", True) else []
    ev += motion.progress_events(duration, acc, W=W, y=int(min(W, H) * 0.083))
    if not minimal:
        env, efps = motion.envelope(audio, tts.SR)
        ev += motion.orb_events(env, efps, acc, y=440, r=78, start=card_end)
        ev += motion.hud_events(th["hud"], duration, acc, acc2, prof["display_name"])
    outro = (langs.t(lang, "follow_banner", n=re.search(r"\d+", tl[-1][2]).group()) if has_next
             else langs.t(lang, "more_banner")) + " ➜"
    ev += motion.outro_events(outro, tl[-1][0] if has_next else max(0, duration - 2.2), duration, acc2, W=W, H=H)
    with open(path, "w", encoding="utf-8") as f:
        f.write(subs.ass_header(W, H, font_family, fs, acc, th["box"]))
        f.write("\n".join(ev) + "\n")


def _assemble(clips, pauses):
    """clips: Liste von (audio, text). Gibt Audio + Timeline [(start, end, text)] zurück."""
    out, tl, t = [], [], 0.0
    for (a, text), p in zip(clips, pauses):
        d = len(a) / tts.SR
        tl.append((t, t + d, text))
        out += [a, np.zeros(int(p * tts.SR), dtype=np.float32)]
        t += d + p
    audio = np.concatenate(out)
    return audio / (np.max(np.abs(audio)) or 1) * 0.89, tl


def _split_by_duration(durs, max_s, max_parts, force_n=None, sentences=None, cuts=()):
    """Teilt in gleich lange Parts, jeder außer dem letzten endet möglichst mit einem Cliffhanger (rvf/cliff.py)."""
    total = sum(durs)
    n = int(force_n) if force_n else int(np.ceil(total / max_s))
    n = max(1, min(n, len(durs)))
    if not force_n and n > max_parts:
        return None
    return cliff.split(durs, sentences or [""] * len(durs), n, cuts, 0 if force_n else max_s)


def produce_story(row, pname, prof, cfg, preview=False, opts=None, log=print, progress=None):
    """opts (optional, z. B. aus der Web-Oberfläche): width, height, parts ("auto" oder Zahl),
    part_seconds, voice, speed, captions, outdir."""
    opts = opts or {}
    g = {**cfg["global"]}
    for k in ("width", "height", "captions"):
        if opts.get(k) is not None:
            g[k] = opts[k]
    if opts.get("part_seconds"):
        g["max_part_seconds"] = float(opts["part_seconds"])
    prof = {**prof, "voice": {**prof["voice"]}}
    lang = langs.pick(opts.get("language") or prof.get("language"), row["title"] + "\n" + row["body"])
    prof["voice"] = langs.resolve_voice(prof, lang, opts["voice"], opts.get("speed"), log, g["models_dir"]) if opts.get("voice") else {
        **langs.default_voice(prof, lang, g["models_dir"], opts.get("visual") or prof.get("visual")), **({"speed": float(opts["speed"])} if opts.get("speed") else {})}
    if opts.get("visual"):
        prof["visual"] = opts["visual"]
    prof["visual"] = styles.or_default(prof.get("visual"))  # Low-Poly und Diorama sind abgeschaltet -> 2D-Comic
    is_film = prof["visual"] == film.STYLE        # Blender rechnet ganze Szenen, eigener Drehplan (rvf/film.py)
    if is_film:
        film.need(g["models_dir"])
    opts = {**opts, "visual": prof["visual"]}
    ai_clips.check(cfg, opts, now=True)
    motion, clip_count = ai_clips.choice(opts)
    voice = prof["voice"]
    step = progress or (lambda *a, **k: None)

    now = ["Szenenplan", 2]

    def planning(label, part):
        now[:] = label, 2 + 13 * part
        step(*now)

    def tick():   # fragt während der Szenenplanung ständig, ob der Auftrag abgebrochen wurde
        step(*now)

    step("Stimme wird geladen", 1)
    eng = tts.get_engine(voice, g["models_dir"])
    soften = prof.get("soften", True)
    title = textproc.clean(row["title"], soften, lang)
    spoken_text = textproc.clean(row["body"], soften, lang)
    body_sents = textproc.sentences(spoken_text)
    if not body_sents:
        raise ValueError("Leerer Text nach Bereinigung")

    def synth(text):
        return tts.trim_silence(eng.synth(text, voice))

    plan = None
    if is_film:
        plan_path = os.path.join(BASE, "cache", "plans", f"{row['id']}.film.json")
        if os.path.exists(plan_path):
            with open(plan_path, encoding="utf-8") as f:
                plan = scenes.normalize(json.load(f), len(body_sents) + 1)
        else:
            log("    Drehplan ...")
            planning("Drehplan", 0)
            plan = film_plan.plan(title, body_sents, prof, log, tick, planning)
            planner.save(plan, plan_path)
    elif prof["visual"] in styles.STYLES:   # alle Stile zeichnen denselben Szenenplan
        plan_path = os.path.join(BASE, "cache", "plans", f"{row['id']}.cartoon.json")
        if os.path.exists(plan_path):
            with open(plan_path, encoding="utf-8") as f:
                plan = scenes.normalize(json.load(f), len(body_sents) + 1)
        else:
            log("    Szenenplan (2D-Comic) ...")
            planning("Szenenplan", 0)
            plan = cartoon_plan.plan(title, body_sents, prof, log, tick, planning)
            want = opts.get("parts") if str(opts.get("parts", "auto")).isdigit() else np.ceil(
                sum(map(textproc.count_words, body_sents)) / storygen.words_per_second(lang, voice.get("speed"), voice.get("voice"))
                / max(10, g["max_part_seconds"] - 8))
            if int(want) > 1 and not plan.get("fallback"):
                planning("Suche die Cliffhanger", 1)
                plan["cuts"] = cliff.choose(body_sents, int(want), log, cancelled=tick)
            planner.save(plan, plan_path)
    elif prof.get("visual") == "lowpoly":
        plan_path = os.path.join(BASE, "cache", "plans", f"{row['id']}.lowpoly.json")
        if os.path.exists(plan_path):
            with open(plan_path, encoding="utf-8") as f:
                plan = scenes.normalize(json.load(f), len(body_sents) + 1)
        else:
            plan = lowpoly_plan.plan(title, body_sents, prof, log, tick)
            planner.save(plan, plan_path)
    elif prof.get("visual") == "diorama":
        plan_path = os.path.join(BASE, "cache", "plans", f"{row['id']}.json")
        if os.path.exists(plan_path):
            with open(plan_path, encoding="utf-8") as f:
                plan = scenes.normalize(json.load(f), len(body_sents) + 1)
        else:
            plan = scenes.plan_scenes(title, body_sents, prof.get("display_name", ""), log, tick)
            planner.save(plan, plan_path)

    if plan and not is_film and prof["visual"] in styles.STYLES and g.get("draw_things") and plan.get("drawable") != cartoon_plan.ORDERS \
            and any(s.get("show") for s in plan["scenes"]):
        planning("Bilder werden ausgesucht", 1)
        cartoon_plan.drawable(plan, [title] + body_sents, log, tick)
        if plan.get("drawable") == cartoon_plan.ORDERS:
            planner.save(plan, plan_path)
    if plan and motion != "figures":
        planning("Bewegungen werden geplant", 1)
        if ai_clips.describe(plan, [title] + body_sents, log, tick):
            planner.save(plan, plan_path)
    llm.unload(log)   # Grafikspeicher frei machen, bevor gerendert wird
    images = things.draw(plan, prof["visual"], cfg, BASE, log, lambda label, part: step(label, 15 + 5 * part)) \
        if plan and not is_film and prof["visual"] in styles.STYLES else {}
    step("Stimme wird gesprochen", 20)
    title_clip = synth(title)
    spoken = tts.speak(body_sents, voice, g["models_dir"], g["sentence_pause"], lambda x: step("Stimme wird gesprochen", 20 + 5 * x),
                       textproc.paragraph_starts(spoken_text))
    body = [(a, s) for (a, _), s in zip(spoken, body_sents)]
    gaps = [p for _, p in spoken]
    if is_film:                  # wörtliche Rede spricht die Figur selbst, wenn es dafür eine zweite Stimme gibt
        other = {i: langs.partner(voice, lang, plan["cast"][who].get("kind") in film_plan.WOMEN, g["models_dir"])
                 for i, who in film_plan.speakers(plan, body_sents).items() if who in plan["cast"]}
        for i, v in other.items():
            if v:
                body[i - 1] = (film.like(tts.trim_silence(tts.get_engine(v, g["models_dir"]).synth(body_sents[i - 1], v)), body[i - 1][0]), body_sents[i - 1])
    log(f"    Stimme fertig: {len(body_sents)} Sätze")
    durs = [len(a) / tts.SR + p for (a, _), p in zip(body, gaps)]
    budget = g["max_part_seconds"] - len(title_clip) / tts.SR - g["title_pause"] - 2.5
    force = opts.get("parts") if str(opts.get("parts", "auto")).isdigit() else None
    parts = _split_by_duration(durs, budget, int(opts.get("max_parts", prof.get("max_parts", 3))), force, body_sents,
                               (plan or {}).get("cuts") or ())
    if parts is None:
        return None, f"zu lang ({sum(durs):.0f}s)"
    n = len(parts)
    extra = {t: synth(t) for i in range(1, n) for t in (langs.t(lang, "follow", n=i + 1),
                                                        langs.t(lang, "part", n=i + 1, title=title))}
    tts.release()      # ab hier braucht nur noch das Rendern Grafikspeicher

    day = dt.date.today().isoformat()
    outdir = opts.get("outdir") or os.path.join(g["output_dir"], pname, day)
    os.makedirs(outdir, exist_ok=True)
    font = card.find_font(g["font"], True)
    font_family = g["font"] if font and g["font"].split()[0].lower() in font.lower() else \
        ("Inter ExtraBold" if font and "Inter" in font else "DejaVu Sans")
    outputs = []
    for pi, idx in enumerate(parts, 1):
        clips, pauses = [], []
        title_text = title if pi == 1 else langs.t(lang, "part", n=pi, title=title)
        clips.append((title_clip if pi == 1 else extra[title_text], title_text))
        pauses.append(g["title_pause"])
        for i in idx:
            clips.append(body[i])
            pauses.append(gaps[i])
        if pi < n:
            follow = langs.t(lang, "follow", n=pi + 1)
            clips.append((extra[follow], follow))
            pauses.append(0.6)
        else:
            pauses[-1] = 0.8
        audio, tl = _assemble(clips, pauses)
        duration = len(audio) / tts.SR
        card_end = tl[0][1] + g["title_pause"] * 0.6
        stem = row["id"] if prof["visual"] == "cartoon" else f"{row['id']}_{prof['visual']}"   # je Stil eine eigene Datei
        stem += f"_p{pi}" if n > 1 else ""
        if prof["visual"] in styles.STYLES:
            mp4 = os.path.join(outdir, stem + ".mp4")
            sent_ids = [0] + [i + 1 for i in idx]
            outro = ((langs.t(lang, "follow_banner", n=pi + 1) + "!", tl[-1][0]) if pi < n else None)
            lo, span = 25 + 75 * (pi - 1) / n, 75 / n
            label = f"Teil {pi}/{n}: " if n > 1 else ""
            names = {"browser": "Render-Browser wird vorbereitet", "bundle": "Video wird vorbereitet",
                     "render": "Bilder werden gerendert", "done": "Video wird gespeichert"}

            moving = None
            if motion != "figures":     # die Clips dauern viel länger als das Rendern: 70 % der Anzeige
                def moving(props, folder, url, run, lo=lo, span=span * 0.7, label=label):
                    say = lambda text, part: step(label + text, lo + span * part)      # noqa: E731
                    picked = ai_clips.pick([s for s in props["scenes"] if s["start"] < duration], motion, clip_count)
                    if not picked:
                        return []
                    log(f"    {len(picked)} von {len(props['scenes'])} Szenen werden KI-Clips")
                    return ai_clips.make(props, picked, prof["visual"], cfg, BASE, folder, url,
                                      lambda data: run(data, lambda st, pct: say("Standbilder für die KI-Clips", 0)), log, say)
                lo, span = lo + span * 0.7, span * 0.3

            def part_progress(st, pct, lo=lo, span=span, label=label):
                inner = {"browser": 0, "bundle": 2 + pct * 0.05, "render": 7 + pct * 0.93, "done": 100}.get(st, 0)
                step(label + names.get(st, st or ""), lo + span * inner / 100)

            log(f"    Rendern{' ' + label.strip(': ') if label else ''} ({duration:.0f}s Video) ...")
            with tempfile.TemporaryDirectory() as tmp:
                if is_film:
                    film.build(mp4, plan, tl, sent_ids, duration, audio, tts.SR, prof, g, tmp, BASE, _run_node, part_progress, log)
                else:
                    build_cartoon_video(mp4, plan, tl[:len(sent_ids)] + tl[len(sent_ids):], sent_ids, duration, audio, prof,
                                        g, row, langs.t(lang, "part_label", n=pi, of=n) if n > 1 else "", outro, g.get("captions", True), tmp,
                                        progress=part_progress, lang=lang, images=images, moving=moving)
            if preview:
                for k, at in enumerate((1.2, duration * 0.3, duration * 0.62, duration - 0.6)):
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at:.2f}", "-i", mp4,
                                    "-frames:v", "1", "-q:v", "3", os.path.join(outdir, f"{stem}_still{k}.jpg")],
                                   check=True)
        else:
          with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "voice.wav")
            sf.write(wav, audio, tts.SR)
            ass = os.path.join(tmp, "overlay.ass")
            scene3d = prof.get("visual") in ("diorama", "lowpoly")
            write_overlay(ass, audio, tl, duration, card_end, pi < n, prof, g, font_family, row["id"],
                          minimal=scene3d, lang=lang)
            png = os.path.join(tmp, "card.png")
            card.make_card(png, row["title"], row["subreddit"], row["author"], row["score"] or 0,
                           prof["display_name"], prof["accent_color"], g["font"],
                           langs.t(lang, "part_label", n=pi, of=n).title() if n > 1 else None)
            mp4 = os.path.join(outdir, stem + ".mp4")
            if scene3d:
                # Satzindex (0 = Titel, 1.. = Story-Sätze) -> Startzeit in diesem Part
                sent_ids = [0] + [i + 1 for i in idx]
                starts = {sid: tl[k][0] for k, sid in enumerate(sent_ids)}
                track = os.path.join(tmp, "track.mp4")
                if prof.get("visual") == "lowpoly":
                    build_lowpoly_track(track, plan, starts, sent_ids, duration, audio, prof, g, tmp)
                else:
                    build_scene_track(track, plan, starts, sent_ids, duration, prof, g, tmp)
                render3d.compose(mp4, track, wav, ass, png, card_end, duration, g,
                                 card_scale=min(g["width"], g["height"]) / 1080 * (0.9 if g["width"] > g["height"] else 1))
            else:
                render.render(mp4, wav, ass, png, card_end, duration, g, prof, BASE, tmp)
            if preview:
                for k, at in enumerate((1.2, duration * 0.3, duration * 0.62, duration - 0.6)):
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at:.2f}", "-i", mp4,
                                    "-frames:v", "1", "-q:v", "3", os.path.join(outdir, f"{stem}_still{k}.jpg")],
                                   check=True)
        caption = [row["title"] + (" " + langs.t(lang, "caption_part", n=pi, of=n) if n > 1 else ""), ""]
        if pi < n:
            caption.append(langs.t(lang, "caption_follow", handle=prof.get("handle_hint", ""), n=pi + 1).replace("  ", " "))
        if row["author"]:
            caption.append(langs.t(lang, "caption_author", author=row["author"])
                           + (langs.t(lang, "caption_sub", sub=row["subreddit"]) if row["subreddit"] else ""))
        if opts.get("fiction"):
            caption.append(langs.t(lang, "fiction"))
        vinfo = langs.VOICES.get(voice.get("voice"), {})
        if vinfo.get("ai_label"):
            caption.append(langs.t(lang, "ai_voice"))
        if vinfo.get("credit"):
            caption.append(vinfo["credit"])
        caption += ["", langs.hashtags(prof, lang)]
        with open(os.path.join(outdir, stem + ".txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(caption).strip() + "\n")
        outputs.append(mp4)
        log(f"    -> {os.path.relpath(mp4, BASE)} ({duration:.0f}s)")
    return outputs, None


def cmd_produce(cfg, db, args):
    for pname, prof in profiles(cfg, args.profile):
        rows = db.next_queued(pname, args.count)
        print(f"[{pname}] produziere {len(rows)} Story(s)")
        for row in rows:
            print(f"  • {row['title'][:80]}")
            try:
                outputs, reason = produce_story(row, pname, prof, cfg, preview=args.preview)
                if outputs:
                    db.set_status(row["id"], "rendered", outputs=outputs)
                    storage.Store(BASE, cfg["global"]["output_dir"]).deliver(outputs)
                else:
                    db.set_status(row["id"], "skipped", error=reason)
                    print(f"    übersprungen: {reason}")
            except Exception as e:
                traceback.print_exc()
                db.set_status(row["id"], "failed", error=str(e))


def cmd_add(cfg, db, args):
    with open(args.file, encoding="utf-8") as f:
        lines = f.read().strip().split("\n")
    title, body = lines[0].strip(), "\n".join(lines[1:]).strip()
    sid = "manual_" + hashlib.sha1((title + body).encode()).hexdigest()[:10]
    ok = db.add({"id": sid, "title": title, "body": body, "author": args.author, "subreddit": args.subreddit,
                 "score": args.score}, args.profile)
    print(f"{'Hinzugefügt' if ok else 'Schon vorhanden'}: {sid}")


def cmd_stats(cfg, db, args):
    for r in db.stats():
        print(f"{r['profile']:<16}{r['status']:<10}{r['n']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=os.path.join(BASE, "config.yaml"))
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("fetch"); p.add_argument("--profile")
    p = sp.add_parser("produce"); p.add_argument("--profile"); p.add_argument("--count", type=int, default=3)
    p.add_argument("--preview", action="store_true", help="zusätzlich Standbilder pro Video speichern")
    p = sp.add_parser("run"); p.add_argument("--profile"); p.add_argument("--count", type=int, default=2)
    p.add_argument("--preview", action="store_true")
    p = sp.add_parser("add"); p.add_argument("--profile", required=True); p.add_argument("--file", required=True)
    p.add_argument("--author"); p.add_argument("--subreddit"); p.add_argument("--score", type=int, default=0)
    sp.add_parser("stats")
    p = sp.add_parser("ui", help="Browser-Oberfläche starten"); p.add_argument("--port", type=int, default=8765)
    p.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    cfg = load_cfg(args.config)
    os.makedirs(cfg["global"]["output_dir"], exist_ok=True)
    db = DB(cfg["global"]["db_path"])
    if args.cmd == "ui":
        from rvf import webui
        return webui.serve(BASE, cfg, args.host, args.port)
    if args.cmd == "run":
        cmd_fetch(cfg, db, args)
        cmd_produce(cfg, db, args)
    else:
        {"fetch": cmd_fetch, "produce": cmd_produce, "add": cmd_add, "stats": cmd_stats}[args.cmd](cfg, db, args)


if __name__ == "__main__":
    sys.exit(main())
