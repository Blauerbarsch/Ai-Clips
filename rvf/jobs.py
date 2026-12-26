"""Gemeinsamer Einstieg für Web-Oberfläche und ComfyUI-Nodes: eine Story + Einstellungen -> Video(s)."""
import datetime as dt
import hashlib
import os

from . import lang as langs
from . import styles

FORMATS = {
    "9:16 (Reels, TikTok, Shorts)": (1080, 1920),
    "4:5 (Instagram Feed)": (1080, 1350),
    "1:1 (Quadrat)": (1080, 1080),
    "16:9 (YouTube)": (1920, 1080),
}
QUALITY = {"1080p": 1.0, "720p": 2 / 3, "1440p": 4 / 3}
LOOKS = {s.get("comfy_name", s["name"]): k for k, s in styles.STYLES.items()}  # Namen in ComfyUI
visual_or_default = styles.or_default


VOICES = list(langs.VOICES)


def size_for(fmt, quality):
    w, h = FORMATS.get(fmt, (1080, 1920))
    f = QUALITY.get(quality, 1.0)
    return int(w * f) // 2 * 2, int(h * f) // 2 * 2


def make_video(base_dir, cfg, title, body, profile, fmt="9:16 (Reels, TikTok, Shorts)", quality="1080p",
               parts="auto", part_seconds=85, voice=None, speed=None, captions=True, visual="cartoon",
               author=None, subreddit=None, plan=None, log=print, progress=None, language=None, fiction=False,
               motion="figures", clips=None):
    """motion, clips: Bewegung und Zahl der KI-Clips je Part, siehe rvf/clips.py.
    language: "de", "en" oder None/"auto" (am Text erkannt). fiction: Hinweis „frei erfunden“ in die Beschreibung."""
    import factory  # lazy: factory importiert diese Datei nicht
    prof = cfg["profiles"][profile]
    w, h = size_for(fmt, quality)
    sid = "prompt_" + hashlib.sha1((title + body).encode()).hexdigest()[:10]
    row = {"id": sid, "title": title, "body": body, "author": author or "", "subreddit": subreddit or "",
           "score": 0}
    if plan:  # fertiger Szenenplan (z. B. aus der Story-Sammlung) -> kein KI-Aufruf nötig
        import json
        pp = os.path.join(base_dir, "cache", "plans", f"{sid}.cartoon.json")
        if not os.path.exists(pp):
            os.makedirs(os.path.dirname(pp), exist_ok=True)
            with open(pp, "w", encoding="utf-8") as f:
                json.dump(plan, f)
    outdir = os.path.join(cfg["global"]["output_dir"], "eigene", dt.date.today().isoformat())
    opts = {"width": w, "height": h, "parts": parts, "part_seconds": part_seconds, "voice": voice, "speed": speed,
            "captions": captions, "visual": visual_or_default(visual), "outdir": outdir, "max_parts": 10,
            "fiction": fiction, "motion": motion, "clips": clips, "language": langs.pick(language, title + "\n" + body)}
    outputs, reason = factory.produce_story(row, profile, prof, cfg, opts=opts, log=log, progress=progress)
    if not outputs:
        raise RuntimeError(reason or "Kein Video erzeugt")
    return outputs
