"""Legt Untertitel (1-2 Wörter, *Wort* = gelb) und Namensschild auf ein Bild."""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "luckiest.ttf")


def caption(im, words, y=.66, size=118):
    d = ImageDraw.Draw(im)
    k = im.width / 1080
    f = ImageFont.truetype(FONT, int(size * k))
    parts = [(w.strip("*"), "#ffd21f" if w.startswith("*") else "white") for w in words.split()]
    gap = d.textlength(" ", f) * 1.1
    total = sum(d.textlength(w, f) for w, _ in parts) + gap * (len(parts) - 1)
    if total > im.width * .92:
        return caption(im, words, y, size * .92 * im.width * .98 / total)
    x = (im.width - total) / 2
    for w, col in parts:
        d.text((x, im.height * y + 5 * k), w, "#000000", f, "lm", stroke_width=int(9 * k), stroke_fill="#000000")
        d.text((x, im.height * y), w, col, f, "lm", stroke_width=int(9 * k), stroke_fill="#120c0a")
        x += d.textlength(w, f) + gap
    return im


def nameplate(im, text):
    d = ImageDraw.Draw(im)
    k = im.width / 1080
    f = ImageFont.truetype(FONT, int(58 * k))
    d.text((60 * k, 150 * k), text, "white", f, "lm", stroke_width=int(6 * k), stroke_fill="#120c0a")
    return im


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("src")
    a.add_argument("dst")
    a.add_argument("--text", default="")
    a.add_argument("--name", default="")
    a = a.parse_args()
    img = Image.open(a.src).convert("RGB")
    if a.text:
        caption(img, a.text)
    if a.name:
        nameplate(img, a.name)
    img.save(a.dst, quality=94)
