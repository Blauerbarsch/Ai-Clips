"""Stil „Film“: ganze Szenen in echtem 3D, mit Blender gerechnet. Jeder Satz wird als Handlung gezeigt, mit Kamerafahrten und Schnitten.

Ablauf: film_plan.py wählt Ort, Handlung und Kamera, blender/film/drehen.py rechnet die Bilder in einer eigenen Python-Umgebung
(models/film-env, Paket bpy), film_ton.py macht den Ton, ffmpeg setzt alles mit Untertiteln zusammen.
Angemeldet in setup.PARTS, damit Blender auf der Seite „Einrichtung“ geladen werden kann."""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np

from . import film_plan, film_ton, subs

STYLE = "film"
DREHEN = os.path.join("blender", "film", "drehen.py")
READY = "film-env/fertig.txt"
BPY = "5.3.1"
FPS, SAMPLES = 24, 4
AREA = 460 * 818                # so viele Bildpunkte rechnet Blender, ffmpeg vergrößert. Mehr sieht man kaum, kostet aber viel Zeit
FONT = "Poppins ExtraBold"


# ---------------------------------------------------------------- Einrichtung
def python(models_dir):
    """Python mit Blender: die eigene Umgebung, sonst das laufende Python, wenn bpy dort installiert ist."""
    env = os.path.join(models_dir, "film-env", *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))
    if os.path.isfile(os.path.join(models_dir, *READY.split("/"))) and os.path.isfile(env):
        return env
    return sys.executable if importlib.util.find_spec("bpy") else ""


def need(models_dir):
    """Fehlt Blender, soll das vor dem Start auffallen und nicht erst nach dem Sprechen der Stimme."""
    if not python(models_dir):
        raise RuntimeError("Für den Stil „Film“ fehlt noch Blender. Es lässt sich auf der Seite „Einrichtung“ mit einem Klick laden.")


def check(base, cfg):
    from . import setup
    d = cfg["global"]["models_dir"]
    ok = bool(python(d))
    return setup._item("film", "Blender für den Stil „Film“", "ok" if ok else "warn", "Vorhanden." if ok else "Noch nicht geladen. Alle anderen Stile gehen ohne.",
                       need=False, why="Rechnet echte 3D-Szenen mit Kamerafahrten. Mit Nvidia-Karte geht es deutlich schneller.",
                       actions=[] if ok else [setup._action("film", "Laden", "Blender als Python-Paket", download=560, disk=1500, target=os.path.join(d, "film-env"),
                                                            license="GPL 3.0", url="https://www.blender.org/about/license/")])


def install(task, base, cfg):
    from . import setup
    d = cfg["global"]["models_dir"]
    env, uv = os.path.join(d, "film-env"), setup._get_uv(task)
    py = os.path.join(env, *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))
    task.label, task.pct = "Blender wird geladen", None
    if not os.path.isfile(py):
        setup._run(task, [uv, "venv", "--python", "3.13", env])
    setup._run(task, [uv, "pip", "install", "--python", py, f"bpy=={BPY}", "numpy", "scipy", "scikit-image", "pillow"])
    task.label = "Blender wird geprüft"
    setup._run(task, [py, "-c", "import bpy; print(bpy.app.version_string)"])
    with open(os.path.join(d, *READY.split("/")), "w", encoding="utf-8") as f:
        f.write("vollständig\n")


STEPS = {"film": (install, "Blender für den Stil „Film“")}


# ---------------------------------------------------------------- Video
def size(width, height):
    """Größe der gerechneten Bilder, gleiches Seitenverhältnis wie das Video, gerade Zahlen."""
    f = min(1.0, (AREA / (width * height)) ** .5)
    return round(width * f / 2) * 2, round(height * f / 2) * 2


def like(audio, model):
    """Gleiche Lautstärke wie die Vorlage."""
    a, b = np.sqrt(np.mean(np.square(audio)) or 1), np.sqrt(np.mean(np.square(model)))
    return np.clip(audio * (b / a), -1, 1).astype(np.float32)


def _key(shot, w, h, base):
    """Gleiche Einstellung, gleiche Bilder: Nach einem Abbruch geht es dort weiter, wo aufgehört wurde."""
    code = hashlib.sha256()
    for name in sorted(os.listdir(os.path.join(base, "blender", "film"))) :
        if name.endswith(".py"):
            with open(os.path.join(base, "blender", "film", name), "rb") as f:
                code.update(f.read())
    data = {k: v for k, v in shot.items() if k not in ("t0", "id", "sentence")}
    return hashlib.sha256((json.dumps([data, w, h, SAMPLES], sort_keys=True) + code.hexdigest()).encode()).hexdigest()[:16]


def frames(shots, duration):
    """Bildgenaue Längen: Jede Einstellung beginnt auf einem Bild, zusammen ergeben sie genau das Video."""
    marks = [round(s["t0"] * FPS) for s in shots] + [round(duration * FPS)]
    out = []
    for s, a, b in zip(shots, marks, marks[1:]):
        if b > a:
            out.append({**s, "t0": a / FPS, "dur": (b - a) / FPS})
    return out


def captions(words, width, height, round_shots=()):
    """Wenige Worte auf einmal, klein geschrieben, weiß mit dunklem Rand, mit kurzem Aufploppen."""
    fs = int(92 * min(width, height) / 1080)
    cards, cur = [], []
    for a, b, w, _ in words:
        if cur and (len(" ".join(x[2] for x in cur)) + len(w) > 11 or re.search(r"[.,:;!?…]$", cur[-1][2]) or a - cur[-1][1] > .3):
            cards.append(cur)
            cur = []
        cur.append((a, b, w))
    if cur:
        cards.append(cur)
    out = []
    for i, c in enumerate(cards):
        a, b = c[0][0], c[-1][1] + .22
        if i + 1 < len(cards):
            b = min(b, cards[i + 1][0][0])
        text = re.sub(r"^[\"“”„»«]+|[\"“”„»«.,:;]+$", "", " ".join(x[2] for x in c).lower()).replace("{", "(").replace("}", ")").replace("\\", "")
        if not text:
            continue
        low = any(t0 <= a < t1 for t0, t1 in round_shots)
        y = int(height * ((.80 if low else .69) if height >= width else .84))
        out.append(f"Dialogue: 2,{_ts(a)},{_ts(max(b, a + .08))},Film,,0,0,0,,{{\\an5\\pos({width // 2},{y})\\fscx82\\fscy82\\t(0,100,\\fscx100\\fscy100)}}{text}")
    head = subs.ass_header(width, height, FONT, fs, "#ffffff", "#000000").replace(
        "\n[Events]", f"Style: Film,{FONT},{fs},&H00FFFFFF,&H00FFFFFF,&H00140C0C,&H00000000,0,0,0,0,100,100,0,0,1,{max(3, fs // 9)},0,5,40,40,0,1\n\n[Events]", 1)
    return head + "\n".join(out) + "\n"


def _ts(t):
    t = max(0, round(t * 100))
    return f"{t // 360000}:{t // 6000 % 60:02d}:{t // 100 % 60:02d}.{t % 100:02d}"


def build(mp4, plan, tl, sent_ids, duration, audio, sr, prof, g, tmp, base, run, progress=None, log=print):
    """Szenenplan und Stimme -> fertiges MP4. run(Befehl, Ordner, Fortschritt) startet Blender und kann abbrechen."""
    starts = {sid: tl[k][0] for k, sid in enumerate(sent_ids)}
    shots = frames(film_plan.shots(plan, starts, duration), duration)
    w, h = size(g["width"], g["height"])
    cache = os.path.join(base, "cache", "film")
    for s in shots:
        s["id"] = _key(s, w, h, base)
    todo = list({s["id"]: s for s in shots}.values())
    job = os.path.join(tmp, "film.json")
    with open(job, "w", encoding="utf-8") as f:
        json.dump({"out": cache, "width": w, "height": h, "fps": FPS, "samples": SAMPLES, "device": g.get("film_device", "auto"), "shots": todo}, f)
    log(f"    {len(shots)} Einstellungen, {round(duration * FPS)} Bilder")
    run([python(g["models_dir"]), os.path.join(base, DREHEN), job], base, progress)
    # Bilder in einer Reihe, runde Blicke durch den Türspion auf schwarzem Grund
    reihe, nr = os.path.join(tmp, "bilder"), 0
    os.makedirs(reihe)
    for s in shots:
        for i in range(round(s["dur"] * FPS)):
            quelle, ziel = os.path.join(cache, s["id"], f"{i:04d}.jpg"), os.path.join(reihe, f"{nr:05d}.jpg")
            if s["camera"] == "peephole":
                from PIL import Image
                with Image.open(quelle) as im:
                    k = min(w, h) - 4
                    b = Image.new("RGB", (w, h))
                    b.paste(im.resize((k, k), Image.LANCZOS), ((w - k) // 2, int((h - k) * (.42 if h > w else .5))))
                    b.save(ziel, quality=95)
            else:
                try:
                    os.link(quelle, ziel)
                except OSError:
                    shutil.copyfile(quelle, ziel)
            nr += 1
    if progress:
        progress("done", 100)
    ton = os.path.join(tmp, "ton.wav")
    film_ton.mischen(ton, audio, sr, shots, plan.get("mood", "tense"), duration, os.path.join(base, "cartoon", "public", "music.wav"), prof.get("music_volume", .12))
    with open(os.path.join(tmp, "film.ass"), "w", encoding="utf-8") as f:
        f.write(captions(subs.word_times(tl) if g.get("captions", True) else [], g["width"], g["height"],
                         [(s["t0"], s["t0"] + s["dur"]) for s in shots if s["camera"] == "peephole"]))
    os.makedirs(os.path.join(tmp, "schrift"), exist_ok=True)
    shutil.copyfile(os.path.join(base, "assets", "film-cap.ttf"), os.path.join(tmp, "schrift", "film-cap.ttf"))
    bild = f"scale={g['width']}:{g['height']}:flags=lanczos,unsharp=5:5:0.6,ass=film.ass:fontsdir=schrift"      # läuft in tmp, so braucht kein Pfad Schutzzeichen
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join("bilder", "%05d.jpg"), "-i", "ton.wav", "-vf", bild,
                        "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                        "-shortest", os.path.abspath(mp4)], cwd=tmp, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("Video ließ sich nicht zusammensetzen: " + r.stderr[-800:])
    for s in todo:
        shutil.rmtree(os.path.join(cache, s["id"]), ignore_errors=True)
