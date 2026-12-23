"""Baut aus Szenenbildern/-clips die Videospur (exakt auf die Erzählung getaktet)
und setzt Titelkarte + kinetische Untertitel darüber."""
import os
import subprocess

from PIL import Image

from .render import probe_duration, _esc


def _ease(t):
    return t * t * (3 - 2 * t)


CAMERAS = {
    #            start (zoom, cx, cy)      ende (zoom, cx, cy)   zoom 1.0 = ganzes Bild
    "push_in":   ((1.00, 0.50, 0.50), (1.22, 0.50, 0.46)),
    "pull_out":  ((1.25, 0.50, 0.45), (1.02, 0.50, 0.50)),
    "pan_left":  ((1.18, 0.60, 0.50), (1.18, 0.40, 0.50)),
    "pan_right": ((1.18, 0.40, 0.50), (1.18, 0.60, 0.50)),
    "rise":      ((1.18, 0.50, 0.60), (1.15, 0.50, 0.40)),
    "static":    ((1.06, 0.50, 0.50), (1.10, 0.50, 0.50)),
}


def camera_track(segments, out_path, W, H, fps):
    """segments: [(bildpfad, dauer_s, kamera)] -> stummes mp4 mit sanften Kamerafahrten."""
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "18", "-pix_fmt", "yuv420p", out_path], stdin=subprocess.PIPE)
    for img_path, dur, cam in segments:
        src = Image.open(img_path).convert("RGB")
        # auf 9:16 zuschneiden, dann hochskalieren, damit der Zoom scharf bleibt
        sw, sh = src.size
        tw = min(sw, int(sh * W / H))
        th = int(tw * H / W)
        src = src.crop(((sw - tw) // 2, (sh - th) // 2, (sw - tw) // 2 + tw, (sh - th) // 2 + th))
        src = src.resize((int(W * 1.3), int(H * 1.3)), Image.LANCZOS)
        sw, sh = src.size
        (z0, x0, y0), (z1, x1, y1) = CAMERAS.get(cam, CAMERAS["push_in"])
        n = max(1, round(dur * fps))
        for i in range(n):
            t = _ease(i / max(1, n - 1))
            z, cx, cy = z0 + (z1 - z0) * t, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            bw, bh = sw / z, sh / z
            left = min(max(cx * sw - bw / 2, 0), sw - bw)
            top = min(max(cy * sh - bh / 2, 0), sh - bh)
            frame = src.resize((W, H), Image.BILINEAR, box=(left, top, left + bw, top + bh))
            p.stdin.write(frame.tobytes())
    p.stdin.close()
    p.wait()


def clip_track(segments, out_path, W, H, fps, tmpdir):
    """segments: [(clippfad, dauer_s)] -> KI-Clips auf Szenenlänge gebracht und aneinandergehängt."""
    parts = []
    for i, (clip, dur) in enumerate(segments):
        cl = probe_duration(clip)
        factor = min(dur / cl, 1.6) if dur > cl else 1.0       # bis 1,6x Zeitlupe, sonst Standbild am Ende
        pad = max(0.0, dur - cl * factor) + 0.1
        o = os.path.join(tmpdir, f"seg{i}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", clip, "-an", "-vf",
                        f"setpts={factor:.4f}*PTS,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                        f"fps={fps},tpad=stop_mode=clone:stop_duration={pad:.2f},trim=duration={dur:.3f},setsar=1",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", o], check=True)
        parts.append(o)
    lst = os.path.join(tmpdir, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{x}'\n" for x in parts)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    out_path], check=True)


def compose(out_path, track, audio_path, ass_path, card_path, card_end, duration, cfg, card_scale=1.0):
    fps = cfg["fps"]
    vf = (f"[0:v]setsar=1,eq=contrast=1.04:saturation=1.08[bg];"
          f"[2:v]format=rgba,scale=iw*{card_scale:.3f}:-1,fade=t=out:st={max(0.0, card_end - 0.25):.2f}:d=0.25:alpha=1[card];"
          f"[bg][card]overlay=x=(W-w)/2:y='(H-h)/2-H*0.03+H*0.36*pow(max(0\\,1-t/0.45)\\,3)':"
          f"enable='lt(t,{card_end:.2f})':shortest=1[v1];[v1]ass='{_esc(ass_path)}'[v]")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", track, "-i", audio_path,
                    "-loop", "1", "-framerate", str(fps), "-i", card_path,
                    "-filter_complex", vf + ";[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]", "-map", "[v]", "-map", "[a]",
                    "-t", f"{duration:.2f}", "-c:v", "libx264", "-preset", cfg.get("x264_preset", "veryfast"),
                    "-crf", str(cfg.get("crf", 21)), "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p",
                    "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                    out_path], check=True)


def mixed_track(segments, out_path, W, H, fps, tmpdir):
    """Segmente: (bild, dauer, kamera) oder (clip.mp4, dauer) – beliebig gemischt."""
    if all(len(x) == 3 for x in segments):
        return camera_track(segments, out_path, W, H, fps)
    if all(len(x) == 2 for x in segments):
        return clip_track(segments, out_path, W, H, fps, tmpdir)
    parts = []
    for i, seg in enumerate(segments):
        o = os.path.join(tmpdir, f"mix{i}.mp4")
        if len(seg) == 3:
            camera_track([seg], o, W, H, fps)
            parts.append((o, seg[1]))
        else:
            parts.append(seg)
    clip_track(parts, out_path, W, H, fps, tmpdir)
