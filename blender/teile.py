"""Rechnet Einzelteile freigestellt (WebP mit Transparenz) und schreibt kit.json fuer cartoon/src/sprite3d.tsx.

Kamera ohne Perspektive: Ein Punkt (x, z) der Szene liegt immer bei (x * ppu, -z * ppu) Pixeln. Deshalb ist der
Drehpunkt eines Teils einfach ein Punkt in der Szene. Vorhandene Dateien werden uebersprungen (--neu rechnet alles).
"""
import json
import os
import time

import bpy
import numpy as np
from PIL import Image

from bau import area, link, world

ENGINE, SAMPLES, QUALITY = "CYCLES", 16, 84


class Atlas:
    def __init__(self, out, scale=1.0, neu=False, only=""):
        self.out, self.scale, self.neu, self.only = out, scale, neu, only
        os.makedirs(out, exist_ok=True)
        self.path = os.path.join(out, "kit.json")
        self.m = json.load(open(self.path)) if os.path.exists(self.path) else {}

    def todo(self, *names):
        """Muss davon noch etwas gerechnet werden?"""
        if self.only and not any(n.startswith(self.only) for n in names):
            return False
        return self.neu or any(n not in self.m or not os.path.exists(os.path.join(self.out, n + ".webp")) for n in names)

    def shoot(self, name, box, pivot=(0, 0), ppu=600, samples=None, crop=True, lossless=False):
        """box = (x0, z0, x1, z1) der Szene, pivot = Drehpunkt (x, z)."""
        if not self.todo(name):
            return
        x0, z0, x1, z1 = box
        k = ppu * self.scale
        sc = bpy.context.scene
        r = sc.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = round((x1 - x0) * k), round((z1 - z0) * k), 100
        cam = bpy.data.cameras.new("Kamera")
        cam.type, cam.ortho_scale = "ORTHO", max(x1 - x0, z1 - z0)
        cam.clip_end = 100
        o = link(bpy.data.objects.new("Kamera", cam), None, ((x0 + x1) / 2, -20, (z0 + z1) / 2), (90, 0, 0))
        sc.camera = o
        r.film_transparent = True
        r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
        r.engine = ENGINE
        if ENGINE == "CYCLES":
            c = sc.cycles
            c.samples, c.use_denoising, c.adaptive_threshold = samples or SAMPLES, True, .03
            c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 5, 2, 3
            r.use_persistent_data = True
        else:
            sc.eevee.taa_render_samples = 12
        tmp = os.path.join(self.out, "_" + name.replace("/", "_") + ".png")
        r.filepath = tmp
        t = time.time()
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(o)
        im = Image.open(tmp).convert("RGBA")
        os.remove(tmp)
        px, py = (pivot[0] - x0) * k, (z1 - pivot[1]) * k
        if crop:
            a = np.asarray(im)[..., 3] > 3
            if not a.any():
                raise RuntimeError("Leeres Bild: " + name)
            ys, xs = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]
            l, u = xs[0], ys[0]
            im = im.crop((l, u, xs[-1] + 1, ys[-1] + 1))
            px, py = px - l, py - u
        dst = os.path.join(self.out, name + ".webp")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        im.save(dst, quality=QUALITY, method=6)
        s = self.scale
        # Masse gelten fuer scale 1, damit Testlaeufe in klein dieselbe Aufstellung ergeben
        self.m[name] = [round(im.width / s, 1), round(im.height / s, 1), round(px / s, 1), round(py / s, 1)]
        self.save()
        print(f"{name}  {im.width}x{im.height}  {time.time() - t:.1f}s", flush=True)

    def save(self):
        tmp = self.path + ".neu"
        with open(tmp, "w") as f:
            json.dump(dict(sorted(self.m.items())), f, indent=0)
        os.replace(tmp, self.path)


def studio(view="Khronos PBR Neutral", warm="#fff0dc", cool="#bcd6ff", power=1.0, amb=.55):
    """Leere Szene mit Standardlicht: warm von links oben, kuehl von rechts, Kante von hinten."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.view_settings.view_transform = view
    world("#cfe0f2", amb)
    area((-2.6, -4.2, 4.0), (0, 0, 0), 1.8, 330 * power, warm)
    area((3.6, -3.0, 1.6), (0, 0, 0), 2, 130 * power, cool)
    area((1.4, 2.4, 3.2), (0, 0, .3), 1.0, 150 * power, "#ffe6c4")


def clear():
    """Figur weg, Licht bleibt."""
    for o in list(bpy.data.objects):
        if o.type not in ("LIGHT",):
            bpy.data.objects.remove(o)
    for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.hair_curves, bpy.data.materials):
        for d in list(coll):
            if not d.users:
                coll.remove(d)

