"""Setzt alles mit ffmpeg zusammen: animierte Story-World (oder optional eigener
Clip), Titelkarte mit Slide-in, ASS-Ebene (Untertitel, Orb, HUD), Stimme + Musik."""
import glob
import json
import os
import random
import subprocess

from . import motion

VIDEO_EXT = (".mp4", ".mov", ".mkv", ".webm")
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".ogg", ".flac")


def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)["format"]["duration"])


def _pick(folder, exts):
    if not folder or not os.path.isdir(folder):
        return None
    files = [f for f in glob.glob(os.path.join(folder, "**", "*"), recursive=True) if f.lower().endswith(exts)]
    return random.choice(files) if files else None


def _esc(path):
    return path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def render(out_path, audio_path, ass_path, card_path, card_end, duration, cfg, prof, base_dir, tmpdir,
           preview_at=None):
    W, H, fps = cfg["width"], cfg["height"], cfg["fps"]
    theme = prof.get("theme", "cosmos")
    clip = _pick(os.path.join(base_dir, prof["backgrounds"]), VIDEO_EXT) if prof.get("backgrounds") else None
    music = _pick(os.path.join(base_dir, prof.get("music", "")), AUDIO_EXT) if cfg.get("music_volume", 0) > 0 else None

    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    if clip:
        cd = probe_duration(clip)
        start = random.uniform(0, max(0.0, cd - duration - 1)) if cd > duration + 1 else 0
        cmd += ["-ss", f"{start:.2f}", "-stream_loop", "-1", "-i", clip]
        bg_inputs, chain, n_bg = motion.build_background(theme, prof["accent_color"], W, H, fps, duration, tmpdir, True)
    else:
        bg_inputs, chain, n_bg = motion.build_background(theme, prof["accent_color"], W, H, fps, duration, tmpdir, False)
    cmd += bg_inputs
    if clip:
        n_bg += 0  # Clip ist Input 0, Texturen folgen
    mapping = {f"i{k}": k for k in range(n_bg + 1)}
    chain = [c.format(**mapping) for c in chain]
    a_idx = n_bg if not clip else n_bg  # Inputs: [bg...] dann Audio
    a_idx = len([x for x in cmd if x == "-i"])
    cmd += ["-i", audio_path]
    c_idx = a_idx + 1
    cmd += ["-loop", "1", "-framerate", str(fps), "-i", card_path]
    m_idx = None
    if music:
        m_idx = c_idx + 1
        cmd += ["-stream_loop", "-1", "-i", music]

    ce = card_end
    vf = ";".join(chain) + ";" + (
        f"[{c_idx}:v]format=rgba,fade=t=out:st={max(0.0, ce - 0.25):.2f}:d=0.25:alpha=1[card];"
        f"[bg][card]overlay=x=(W-w)/2:y='(H-h)/2-60+700*pow(max(0\\,1-t/0.45)\\,3)':"
        f"enable='lt(t,{ce:.2f})':shortest=1[v1];"
        f"[v1]ass='{_esc(ass_path)}'[v]")
    if preview_at is not None:
        # Nur Standbilder für schnelle Vorschau
        cmd += ["-filter_complex", vf, "-map", "[v]", "-ss", f"{preview_at:.2f}", "-frames:v", "1", out_path]
        subprocess.run(cmd, check=True)
        return
    if m_idx is not None:
        vol = cfg.get("music_volume", 0.12)
        af = (f"[{m_idx}:a]volume={vol},afade=t=out:st={max(0, duration - 1.5):.2f}:d=1.5[m];"
              f"[{a_idx}:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    else:
        af = f"[{a_idx}:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    cmd += ["-filter_complex", vf + ";" + af, "-map", "[v]", "-map", "[a]",
            "-t", f"{duration:.2f}",
            "-c:v", "libx264", "-preset", cfg.get("x264_preset", "veryfast"), "-crf", str(cfg.get("crf", 21)),
            "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", str(fps),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out_path]
    subprocess.run(cmd, check=True)
