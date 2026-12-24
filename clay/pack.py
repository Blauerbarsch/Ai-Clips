"""Schneidet die gerechneten Teile zu, speichert sie als WebP und schreibt kit.json für cartoon/src/clay.tsx.

python pack.py ORDNER ../cartoon/public/knete
kit.json: {"ole/pose_stand": [Breite, Höhe, px, py, Hals dx, Hals dy], "ole/vorn_froh_1": [Breite, Höhe, px, py], ...}
px, py = Drehpunkt (Boden zwischen den Füßen, Hals beim Kopf, Mitte beim Gegenstand).
"""
import glob
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image
from scipy import ndimage


def uncover(a, x, y, ppu):
    """Am Kopf ist unter dem Kinn alles tiefschwarz, was im Kragen steckt. Das wird durchsichtig, dann liegt der Kragen davor."""
    x0, x1, y0 = int(max(0, x - .42 * ppu)), int(x + .42 * ppu), int(max(0, y - .2 * ppu))
    win = a[y0:, x0:x1]
    clear = win[..., 3] < 40
    v = win[..., :3].max(-1)
    lab, _ = ndimage.label((v < 20) | clear)
    core = np.isin(lab, np.unique(lab[clear])) & (v < 20) & ~clear
    low = (v < 20) & ~clear
    low[:int(max(0, y - .05 * ppu)) - y0] = False                    # kleine Reste ganz unten, die der Rand umschließt
    spots, _ = ndimage.label(low)
    core |= (np.bincount(spots.ravel())[spots] < 900) & low
    hit = ndimage.binary_propagation(core, mask=(v < 42) & ~clear & ndimage.binary_dilation(core, iterations=7))
    soft = ndimage.gaussian_filter(ndimage.binary_dilation(hit, iterations=2).astype(np.float32), 1.0)
    win[..., 3] = (win[..., 3] * (1 - np.clip(soft * 1.15, 0, 1))).astype(np.uint8)


def neck(a, x, y, ppu):
    """Am Körper ist der Halsstumpf schwarz, weil dort der Kopf sitzt. Er bekommt dunkle Hautfarbe wie im Schatten."""
    x0, x1, y0, y1 = int(max(0, x - .35 * ppu)), int(x + .35 * ppu), int(max(0, y - .35 * ppu)), int(y + .25 * ppu)
    win = a[y0:y1, x0:x1]
    solid, v = win[..., 3] > 200, win[..., :3].max(-1)
    black = ndimage.binary_dilation(solid & (v < 14), iterations=2) & solid
    rim = ndimage.binary_dilation(black, iterations=6) & ~black & solid
    if black.sum() > 20 and rim.any():
        win[black, :3] = np.median(win[rim][:, :3], axis=0) * .62


def one(job):
    src, dst, m = job
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        box = Image.open(src).getchannel("A").point(lambda v: 255 * (v > 3)).getbbox()
    else:
        im = Image.open(src).convert("RGBA")
        box = im.getchannel("A").point(lambda v: 255 * (v > 3)).getbbox()
        a = np.array(im.crop(box))
        if os.path.basename(src).startswith(("vorn_", "seite_")):
            uncover(a, m[0] - box[0], m[1] - box[1], m[2])
        elif len(m) > 4:
            neck(a, m[0] - box[0] + m[3], m[1] - box[1] + m[4], m[2])
        a[a[..., 3] < 4] = 0
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        Image.fromarray(a).save(dst, quality=86, alpha_quality=92, method=5)
    return [box[2] - box[0], box[3] - box[1], round(m[0] - box[0], 1), round(m[1] - box[1], 1)] + [round(float(v), 1) for v in m[3:]]


def main():
    src, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    names, jobs = [], []
    for mp in sorted(glob.glob(os.path.join(src, "*", "meta.json"))):
        d = os.path.dirname(mp)
        for name, m in json.load(open(mp)).items():
            p = os.path.join(d, name + ".png")
            if os.path.exists(p):
                names.append(f"{os.path.basename(d)}/{name}")
                jobs.append((p, os.path.join(out, names[-1] + ".webp"), m))
    with ThreadPoolExecutor(4) as ex:
        kit = dict(zip(names, ex.map(one, jobs)))
    for p in sorted(glob.glob(os.path.join(src, "kulissen", "*.png"))):
        name = "kulissen/" + os.path.basename(p)[:-4]
        os.makedirs(os.path.join(out, "kulissen"), exist_ok=True)
        try:
            im = Image.open(p).convert("RGB")
        except OSError:                                               # wird gerade noch geschrieben
            continue
        im.save(os.path.join(out, name + ".webp"), quality=84, method=5)
        kit[name] = [im.width, im.height, im.width / 2, round(im.height * json.load(open(p[:-4] + ".json"))["floorY"], 1)]
    with open(os.path.join(out, "kit.json"), "w") as f:
        f.write("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in sorted(kit.items())) + "\n}\n")
    size = sum(os.path.getsize(p) for p in glob.glob(os.path.join(out, "**", "*"), recursive=True) if os.path.isfile(p))
    print(f"{len(kit)} Teile, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
