"""Titelkarte im Stil eines Reddit-Posts (ohne Reddit-Logo/Markenzeichen)."""
import os
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FALLBACK_FONTS = [
    "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FALLBACK_REGULAR = [
    "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def find_font(name, bold=True):
    try:
        path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True).stdout.strip()
        if path and os.path.exists(path) and name.split()[0].lower() in os.path.basename(path).lower():
            return path
    except FileNotFoundError:
        pass
    for p in (FALLBACK_FONTS if bold else FALLBACK_REGULAR):
        if os.path.exists(p):
            return p
    return None


def _wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _fmt(n):
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def make_card(out_path, title, subreddit, author, score, display_name, accent, font_name, part_label=None):
    W = 940
    bold = ImageFont.truetype(find_font(font_name, True), 52)
    small_b = ImageFont.truetype(find_font(font_name, True), 34)
    small = ImageFont.truetype(find_font(font_name, False) or find_font(font_name, True), 30)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    lines = _wrap(probe, title, bold, W - 90)[:7]
    if len(lines) == 7:
        lines[-1] = lines[-1].rstrip(".,") + "…"
    line_h = 64
    H = 150 + len(lines) * line_h + 110
    pad = 30
    shadow = Image.new("RGBA", (W + 2 * pad, H + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((pad, pad + 10, W + pad, H + pad + 10), radius=38, fill=(0, 0, 0, 110))
    img = shadow.filter(ImageFilter.GaussianBlur(14))
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, W, H), radius=38, fill=(255, 255, 255, 255))
    # Avatar mit Initiale
    d.ellipse((45, 40, 135, 130), fill=accent)
    ini = display_name[:1].upper()
    d.text((90, 85), ini, font=bold, fill="white", anchor="mm")
    d.text((160, 48), display_name, font=small_b, fill=(20, 20, 20))
    meta = f"r/{subreddit} · u/{author}" if subreddit else (f"u/{author}" if author else "")
    d.text((160, 92), meta, font=small, fill=(120, 124, 126))
    y = 160
    for ln in lines:
        d.text((45, y), ln, font=bold, fill=(15, 15, 15))
        y += line_h
    y += 25
    # Fußzeile: Herz, Kommentar, Teilen
    d.text((45, y), f"♥ {_fmt(score)}" if score else "♥ 99+", font=small_b, fill=(255, 69, 58))
    gray = (120, 124, 126)
    d.rounded_rectangle((262, y + 4, 302, y + 34), radius=10, outline=gray, width=4)   # Sprechblase
    d.polygon([(272, y + 32), (272, y + 44), (284, y + 32)], fill=gray)
    d.text((316, y), "99+", font=small_b, fill=gray)
    if part_label:
        pw = d.textlength(part_label, font=small_b)
        d.rounded_rectangle((W - 75 - pw, y - 8, W - 40, y + 46), radius=22, fill=accent)
        d.text((W - 57 - pw, y), part_label, font=small_b, fill="white")
    img.alpha_composite(card, (pad, pad))
    img.save(out_path)
    return img.size
