"""Eigener Look: "Story Worlds".

Jede Nische bekommt eine prozedural animierte Welt (kein Gameplay, keine fremden
Clips, keine Bildgenerierungskosten) plus drei wiederkehrende Marken-Elemente:
  1. Erzähler-Orb: pulsiert live mit der KI-Stimme
  2. Fortschrittsbalken oben + Nischen-HUD (Funkspruch, REC-Kamera, Urteils-Meter, Karma-Meter …)
  3. Kinetische Untertitel mit Schlüsselwort-Betonung und Sprechblasen für Dialoge
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .subs import _ass_time, ass_color

THEMES = {
    "cosmos": {  # HFY / Sci-Fi
        "grad": ["0x02030a", "0x0b1a3a", "0x1b0b3a", "0x02030a"], "grad_speed": 0.004,
        "layers": [("stars_small", 40), ("stars_big", 110)],
        "fx": ["vignette"], "hud": "transmission", "accent2": "#FFE14D", "box": "#0E5A8A",
    },
    "vhs": {  # Creepy
        "grad": ["0x050505", "0x14101c", "0x0a0a0a"], "grad_speed": 0.006,
        "layers": [("dust", 25), ("scanlines", 0)],
        "fx": ["noise", "flicker", "rgbshift", "vignette"], "hud": "rec", "accent2": "#FF3B3B", "box": "#3A1E5C",
    },
    "verdict": {  # AITA / Drama
        "grad": ["0x1a0f2e", "0x3a1240", "0x0f1f3a", "0x24103a"], "grad_speed": 0.01,
        "layers": [("bokeh", 35)],
        "fx": ["vignette"], "hud": "verdict", "accent2": "#FF5CA8", "box": "#5A1E6E",
    },
    "karma": {  # Revenge
        "grad": ["0x0a0000", "0x3a0505", "0x120000"], "grad_speed": 0.008,
        "layers": [("stripes", 60), ("embers", 140)],
        "fx": ["vignette"], "hud": "karma", "accent2": "#FFB020", "box": "#7A0E0E",
    },
    "terminal": {  # Work / Kunden
        "grad": ["0x020a05", "0x06281a", "0x020a05"], "grad_speed": 0.006,
        "layers": [("grid", 50), ("scanlines", 0)],
        "fx": ["vignette"], "hud": "ticket", "accent2": "#FFE14D", "box": "#0B4A2A",
    },
    "sunny": {  # TIFU / lustig
        "grad": ["0x2a0f00", "0x5a2a05", "0x3a0f2a", "0x1a0a20"], "grad_speed": 0.012,
        "layers": [("confetti", 70)],
        "fx": ["vignette"], "hud": "fail", "accent2": "#4DE1FF", "box": "#8A3A0E",
    },
}


# ------------------------------------------------------------------ Texturen
def _tile(img):
    """Stapelt eine Textur 2x übereinander (für nahtloses Scrollen)."""
    w, h = img.size
    out = Image.new("RGBA", (w, h * 2))
    out.paste(img, (0, 0))
    out.paste(img, (0, h))
    return out


def make_texture(kind, W, H, accent, seed=0):
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    a = tuple(int(accent.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    if kind == "stars_small":
        for _ in range(900):
            x, y = rng.integers(0, W), rng.integers(0, H)
            v = int(rng.integers(90, 220))
            d.point((x, y), fill=(v, v, 255, 255))
    elif kind == "stars_big":
        for _ in range(70):
            x, y, r = rng.integers(0, W), rng.integers(0, H), rng.uniform(1.5, 3.5)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 255))
            d.line((x - 4 * r, y, x + 4 * r, y), fill=(*a, 120))
            d.line((x, y - 4 * r, x, y + 4 * r), fill=(*a, 120))
    elif kind in ("bokeh", "embers", "confetti", "dust"):
        n = {"bokeh": 26, "embers": 90, "confetti": 70, "dust": 220}[kind]
        for _ in range(n):
            x, y = rng.integers(0, W), rng.integers(0, H)
            if kind == "bokeh":
                r = rng.uniform(30, 110)
                col = (*a, int(rng.integers(25, 60)))
                d.ellipse((x - r, y - r, x + r, y + r), fill=col)
            elif kind == "embers":
                r = rng.uniform(1.5, 4)
                d.ellipse((x - r, y - r, x + r, y + r), fill=(255, int(rng.integers(80, 180)), 30, 220))
            elif kind == "confetti":
                cols = [(255, 214, 10), (255, 92, 168), (77, 225, 255), (120, 255, 140)]
                c = cols[int(rng.integers(0, 4))]
                w_, h_ = rng.uniform(8, 18), rng.uniform(16, 30)
                ang = rng.uniform(0, math.pi)
                pts = [(x + math.cos(ang + t) * w_ * s1 - math.sin(ang + t) * 0, y + math.sin(ang + t) * h_ * s1)
                       for t, s1 in ((0, 1), (math.pi / 2, 1), (math.pi, 1), (3 * math.pi / 2, 1))]
                d.polygon(pts, fill=(*c, 200))
            else:  # dust
                v = int(rng.integers(120, 230))
                d.point((x, y), fill=(v, v, v, 160))
        if kind == "bokeh":
            img = img.filter(ImageFilter.GaussianBlur(10))
        if kind == "embers":
            glow = img.filter(ImageFilter.GaussianBlur(6))
            img = Image.alpha_composite(glow, img)
    elif kind == "stripes":
        period = H // 24  # teilt H -> nahtlos
        for i in range(-W // period - 2, H // period + W // period + 2):
            y0 = i * period
            d.polygon([(0, y0), (W, y0 - W), (W, y0 - W + period // 3), (0, y0 + period // 3)],
                      fill=(*a, 26))
    elif kind == "grid":
        step = H // 24
        for x in range(0, W, step):
            d.line((x, 0, x, H), fill=(*a, 40), width=2)
        for y in range(0, H, step):
            d.line((0, y, W, y), fill=(*a, 40), width=2)
    elif kind == "scanlines":
        for y in range(0, H, 4):
            d.line((0, y, W, y), fill=(0, 0, 0, 70))
        return img  # statisch
    return _tile(img)


def build_background(theme_name, accent, W, H, fps, duration, tmpdir, has_clip):
    """Liefert (ffmpeg-Inputs, filter_complex-Teil -> [bg], nächster Input-Index-Offset)."""
    th = THEMES[theme_name]
    inputs, chain = [], []
    if not has_clip:
        cols = ":".join(f"c{i}={c}" for i, c in enumerate(th["grad"]))
        inputs += ["-f", "lavfi", "-i",
                   f"gradients=s={W // 4}x{H // 4}:{cols}:n={len(th['grad'])}:speed={th['grad_speed']}:"
                   f"r={fps}:d={duration + 1:.2f}"]
        chain.append(f"[{{i0}}:v]scale={W}:{H}:flags=bicubic,setsar=1[b0]")
    else:
        chain.append(f"[{{i0}}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,"
                     f"fps={fps},eq=brightness=-0.12:saturation=0.9[b0]")
    cur = "b0"
    for li, (kind, speed) in enumerate(th["layers"]):
        tex = make_texture(kind, W, H, accent, seed=li + 7)
        p = os.path.join(tmpdir, f"tex_{li}.png")
        tex.save(p)
        inputs += ["-loop", "1", "-framerate", str(fps), "-i", p]
        idx = "{i%d}" % (li + 1)
        y = "0" if speed == 0 else f"-{H}+mod(t*{speed}\\,{H})"
        chain.append(f"[{cur}][{idx}:v]overlay=0:'{y}':shortest=1[b{li + 1}]")
        cur = f"b{li + 1}"
    fx = []
    if "noise" in th["fx"]:
        fx.append("noise=alls=14:allf=t")
    if "flicker" in th["fx"]:
        fx.append("eq=brightness='0.04*sin(t*23)*sin(t*3.1)':eval=frame")
    if "rgbshift" in th["fx"]:
        fx.append("rgbashift=rh=5:bh=-5")
    if "vignette" in th["fx"]:
        fx.append("vignette=PI/4.2")
    chain.append(f"[{cur}]{','.join(fx) or 'null'},format=yuv420p[bg]")
    return inputs, chain, len(th["layers"]) + 1


# ------------------------------------------------------------------ ASS-Overlays
def _circle(r):
    k = 0.5523 * r
    return (f"m {r} 0 b {r} {k} {k} {r} 0 {r} b {-k} {r} {-r} {k} {-r} 0 "
            f"b {-r} {-k} {-k} {-r} 0 {-r} b {k} {-r} {r} {-k} {r} 0")


def _rect(x1, y1, x2, y2):
    return f"m {x1} {y1} l {x2} {y1} {x2} {y2} {x1} {y2}"


def envelope(audio, sr, fps=15):
    hop = sr // fps
    n = len(audio) // hop
    rms = np.sqrt(np.mean(audio[: n * hop].reshape(n, hop) ** 2, axis=1))
    rms = rms / (np.percentile(rms, 95) or 1)
    sm = np.copy(rms)
    for i in range(1, len(sm)):
        sm[i] = max(rms[i], sm[i - 1] * 0.75)   # schneller Anstieg, weiches Abklingen
    return np.clip(sm, 0, 1.3), fps


def orb_events(env, fps, accent, x=540, y=330, r=62, start=0.0):
    acc = ass_color(accent)
    ev = []
    dt = 1.0 / fps
    # statischer Ring
    ev.append(f"Dialogue: 2,{_ass_time(start)},{_ass_time(len(env) * dt)},Shape,,0,0,0,,"
              f"{{\\an7\\pos({x},{y})\\bord5\\3c{acc}\\1a&HFF&\\p1}}{_circle(r + 26)}{{\\p0}}")
    for i in range(int(start * fps), len(env) - 1):
        s0, s1 = 100 + env[i] * 55, 100 + env[i + 1] * 55
        g0, g1 = 100 + env[i] * 140, 100 + env[i + 1] * 140
        t0, t1 = _ass_time(i * dt), _ass_time((i + 1) * dt)
        ms = int(dt * 1000)
        ev.append(f"Dialogue: 1,{t0},{t1},Shape,,0,0,0,,{{\\an7\\pos({x},{y})\\bord0\\1c{acc}\\1a&H90&\\blur18"
                  f"\\fscx{g0:.0f}\\fscy{g0:.0f}\\t(0,{ms},\\fscx{g1:.0f}\\fscy{g1:.0f})\\p1}}{_circle(r)}{{\\p0}}")
        ev.append(f"Dialogue: 3,{t0},{t1},Shape,,0,0,0,,{{\\an7\\pos({x},{y})\\bord0\\1c&HFFFFFF&\\1a&H10&"
                  f"\\fscx{s0 * 0.6:.0f}\\fscy{s0 * 0.6:.0f}\\t(0,{ms},\\fscx{s1 * 0.6:.0f}\\fscy{s1 * 0.6:.0f})\\p1}}"
                  f"{_circle(r)}{{\\p0}}")
    return ev


def progress_events(duration, accent, W=1080, y=90):
    acc = ass_color(accent)
    T = _ass_time(duration)
    ms = int(duration * 1000)
    return [
        f"Dialogue: 2,0:00:00.00,{T},Shape,,0,0,0,,{{\\an7\\pos(0,0)\\bord0\\1c&HFFFFFF&\\1a&HC0&\\p1}}"
        f"{_rect(60, y, W - 60, y + 10)}{{\\p0}}",
        f"Dialogue: 3,0:00:00.00,{T},Shape,,0,0,0,,{{\\an7\\pos(0,0)\\bord0\\1c{acc}\\clip(60,{y - 5},61,{y + 15})"
        f"\\t(0,{ms},\\clip(60,{y - 5},{W - 60},{y + 15}))\\p1}}{_rect(60, y, W - 60, y + 10)}{{\\p0}}",
    ]


def hud_events(kind, duration, accent, accent2, display_name, W=1080, H=1920):
    acc, acc2 = ass_color(accent), ass_color(accent2)
    T = _ass_time(duration)
    ev = []
    label_y = 165
    if kind == "transmission":
        # HUD-Ecken + Funkspruch-Label mit blinkendem Punkt
        for (x, y, sx, sy) in ((50, 50, 1, 1), (W - 50, 50, -1, 1), (50, H - 50, 1, -1), (W - 50, H - 50, -1, -1)):
            ev.append(f"Dialogue: 2,0:00:00.00,{T},Shape,,0,0,0,,{{\\an7\\pos(0,0)\\bord0\\1c{acc}\\1a&H40&\\p1}}"
                      f"m {x} {y} l {x + 90 * sx} {y} {x + 90 * sx} {y + 8 * sy} {x + 8 * sx} {y + 8 * sy} "
                      f"{x + 8 * sx} {y + 90 * sy} {x} {y + 90 * sy}{{\\p0}}")
        ev.append(f"Dialogue: 2,0:00:00.00,{T},Hud,,0,0,0,,{{\\pos({W // 2},{label_y})\\c{acc}}}"
                  f"◉ INCOMING TRANSMISSION")
    elif kind == "rec":
        for s in range(int(duration) + 1):
            t0, t1 = _ass_time(s), _ass_time(min(duration, s + 1))
            ev.append(f"Dialogue: 2,{t0},{_ass_time(min(duration, s + 0.55))},Shape,,0,0,0,,"
                      f"{{\\an7\\pos(90,150)\\bord0\\1c&H0000FF&\\p1}}{_circle(16)}{{\\p0}}")
            ev.append(f"Dialogue: 2,{t0},{t1},Hud,,0,0,0,,{{\\an4\\pos(125,150)}}REC  00:{s // 60:02d}:{s % 60:02d}")
        ev.append(f"Dialogue: 2,0:00:00.00,{T},Hud,,0,0,0,,{{\\an6\\pos({W - 80},150)\\fs34}}CAM 03 · NIGHT")
    elif kind == "verdict":
        # Urteils-Meter unten: NTA (grün) <-> YTA (rot), Nadel schwankt -> "Comment your verdict"
        y = H - 300
        ev.append(f"Dialogue: 2,0:00:00.00,{T},Shape,,0,0,0,,{{\\an7\\pos(0,0)\\bord0\\1c&H66DD33&\\p1}}"
                  f"{_rect(140, y, 540, y + 22)}{{\\p0}}")
        ev.append(f"Dialogue: 2,0:00:00.00,{T},Shape,,0,0,0,,{{\\an7\\pos(0,0)\\bord0\\1c&H4444FF&\\p1}}"
                  f"{_rect(540, y, 940, y + 22)}{{\\p0}}")
        ev.append(f"Dialogue: 2,0:00:00.00,{T},Hud,,0,0,0,,{{\\pos(140,{y - 40})\\an4}}NTA")
        ev.append(f"Dialogue: 2,0:00:00.00,{T},Hud,,0,0,0,,{{\\pos(940,{y - 40})\\an6}}YTA")
        rng = np.random.default_rng(3)
        x, t, step = 540.0, 0.0, 2.5
        while t < duration:
            nx = float(np.clip(x + rng.normal(0, 140), 170, 910))
            ev.append(f"Dialogue: 3,{_ass_time(t)},{_ass_time(min(duration, t + step))},Shape,,0,0,0,,"
                      f"{{\\an7\\bord3\\3c&H000000&\\1c&HFFFFFF&\\move({x:.0f},{y - 12},{nx:.0f},{y - 12})\\p1}}"
                      f"m -16 -24 l 16 -24 0 4{{\\p0}}")
            x, t = nx, t + step
        ev.append(f"Dialogue: 4,{_ass_time(max(0, duration - 4))},{T},Hud,,0,0,0,,"
                  f"{{\\pos({W // 2},{y + 80})\\c{acc2}\\fs46\\t(0,200,\\fscx115\\fscy115)}}WHAT'S YOUR VERDICT? ⬇")
    elif kind == "karma":
        y = H - 300
        ms = int(duration * 1000)
        ev.append(f"Dialogue: 2,0:00:00.00,{T},Shape,,0,0,0,,{{\\an7\\pos(0,0)\\bord4\\3c&HFFFFFF&\\1a&HFF&\\p1}}"
                  f"{_rect(140, y, 940, y + 34)}{{\\p0}}")
        ev.append(f"Dialogue: 3,0:00:00.00,{T},Shape,,0,0,0,,{{\\an7\\pos(0,0)\\bord0\\1c{acc2}"
                  f"\\clip(140,{y},141,{y + 34})\\t(0,{ms},0.6,\\clip(140,{y},940,{y + 34}))\\p1}}"
                  f"{_rect(146, y + 6, 934, y + 28)}{{\\p0}}")
        ev.append(f"Dialogue: 2,0:00:00.00,{_ass_time(max(0, duration - 3))},Hud,,0,0,0,,"
                  f"{{\\pos({W // 2},{y - 40})}}KARMA LOADING…")
        ev.append(f"Dialogue: 4,{_ass_time(max(0, duration - 3))},{T},Hud,,0,0,0,,"
                  f"{{\\pos({W // 2},{y - 40})\\c{acc2}\\t(0,150,\\fscx130\\fscy130)\\t(150,300,\\fscx100\\fscy100)}}"
                  f"KARMA DELIVERED ✔")
    elif kind == "ticket":
        ev.append(f"Dialogue: 2,0:00:00.00,{T},Hud,,0,0,0,,{{\\an4\\pos(80,150)\\c{acc}\\fs36}}"
                  f"TICKET #{abs(hash(display_name)) % 90000 + 10000} · STATUS: ")
        ev.append(f"Dialogue: 2,0:00:00.00,{_ass_time(duration * 0.7)},Hud,,0,0,0,,{{\\an6\\pos({W - 80},150)"
                  f"\\c&H3BB8FF&\\fs36}}ESCALATED")
        ev.append(f"Dialogue: 2,{_ass_time(duration * 0.7)},{T},Hud,,0,0,0,,{{\\an6\\pos({W - 80},150)"
                  f"\\c{acc}\\fs36\\t(0,200,\\fscx125\\fscy125)}}RESOLVED ✔")
    elif kind == "fail":
        ev.append(f"Dialogue: 2,0:00:00.00,{T},Hud,,0,0,0,,{{\\pos({W // 2},{label_y})\\c{acc2}}}"
                  f"FAIL-O-METER")
        y = H - 300
        rng = np.random.default_rng(5)
        n = int(duration // 3) + 1
        for i in range(n):
            lvl = min(10, 1 + int(i * 10 / max(1, n - 1)))
            bar = "▮" * lvl + "▯" * (10 - lvl)
            ev.append(f"Dialogue: 2,{_ass_time(i * 3)},{_ass_time(min(duration, i * 3 + 3))},Hud,,0,0,0,,"
                      f"{{\\pos({W // 2},{y})\\fs52\\c{acc}\\t(0,120,\\fscx112\\fscy112)\\t(120,240,\\fscx100\\fscy100)}}"
                      f"{bar}")
    return ev


def outro_events(text, start, duration, accent2, W=1080, H=1920):
    if not text:
        return []
    acc2 = ass_color(accent2)
    return [f"Dialogue: 6,{_ass_time(start)},{_ass_time(duration)},Bubble,,0,0,0,,"
            f"{{\\an5\\pos({W // 2},{int(H * (0.34 if H > W else 0.22))})\\3c{acc2}\\fscx40\\fscy40\\t(0,180,\\fscx112\\fscy112)"
            f"\\t(180,280,\\fscx100\\fscy100)}}{text}"]
