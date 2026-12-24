"""Rendert Standbilder im Knete-Stil.

Aufruf: python stills.py --out ORDNER [--shot totale|nah|chaos|fruechte] [--scale 0.4] [--samples 160]
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import basement  # noqa: E402
import figure  # noqa: E402
import fruits  # noqa: E402
import materials  # noqa: E402

FONT = os.environ.get("CLAY_FONT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "luckiest.ttf"))


def camera(loc, target, lens, focus, fstop):
    sc = bpy.context.scene
    c = bpy.data.cameras.new("Kamera")
    o = bpy.data.objects.new("Kamera", c)
    sc.collection.objects.link(o)
    sc.camera = o
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    c.lens = lens
    c.sensor_fit, c.sensor_height = "VERTICAL", 36
    c.dof.use_dof = True
    c.dof.focus_distance = (Vector(focus) - Vector(loc)).length
    c.dof.aperture_fstop = fstop


def wrap_path(root, z0, z1, turns, seed=2, gap=.02):
    """Pfad, der sich eng um eine Figur wickelt (für die verhedderte Lichterkette)."""
    dg = bpy.context.evaluated_depsgraph_get()
    vs, fs = [], []
    for o in root.children:
        if o.type == "MESH" and o.name.split(".")[0] in ("Oberteil", "Hose"):
            me = o.evaluated_get(dg).data
            n = len(vs)
            vs += [o.matrix_world @ v.co for v in me.vertices]
            fs += [[n + i for i in p.vertices] for p in me.polygons]
    tree = BVHTree.FromPolygons(vs, fs)
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6, 3)
    pts, c = [], np.array(root.location)
    for t in np.linspace(0, 1, int(turns * 40)):
        a = t * turns * 2 * np.pi - np.pi / 2
        z = z0 + (z1 - z0) * t + .10 * np.sin(a * .8 + ph[0]) + .06 * np.sin(a * 1.9 + ph[1])
        d = Vector((np.cos(a), np.sin(a), 0))
        hit = tree.ray_cast(Vector((c[0], c[1], z)) + d * 2, -d)[0]
        if hit:
            pts.append(np.array(hit + d * gap))
    return pts


def shot_totale(cloth):
    figure.build(figure.OLE, "genervt", loc=(-.30, 0, 0), turn=6, head=(2, -5, 10), gaze=(14, 2), mat=cloth, arms=[
        ((.62, -.10, 1.02), (.80, -.42, 1.24), (.25, -.35, .9), (0, -.55, .8), .15),
        ((-.58, -.05, .98), (-.60, -.30, .72), (-.1, -.3, -1), (1, 0, 0), .5)])
    box = basement.carton((1.05, .70, .62), "#bd8b52", cloth, 70, open_=True,
                          label="WEIHNACHTEN", font=FONT, ink="#b3261e", text=.135)
    box.location, box.rotation_euler = (.72, -.74, 0), (0, 0, np.radians(-12))
    x = np.linspace(0, 1, 60)
    path = np.c_[.32 - x * 1.30, -.85 - .50 * np.sin(x * 3.1) + .16 * np.sin(x * 19), np.where(x < .22, .70 - ((x - .06) / .16) ** 2 * .66, .04)]
    path[:, 2] = np.maximum(path[:, 2], .04)
    basement.light_chain(path, cloth)
    camera((.15, -7.6, 1.95), (.06, 0, 1.72), 56, (0, -.4, 1.9), .38)


def shot_nah(cloth):
    figure.build(figure.OLE, "spricht", turn=-4, head=(-3, 5, 12), gaze=(-6, 3), mat=cloth, arms=[
        ((.62, -.12, 1.02), (.60, -.52, 1.36), (-.05, -.1, 1), (-.3, -1, .1), .1),
        ((-.58, -.05, .98), (-.56, -.30, .72), (0, -.3, -1), (1, 0, 0), .5)])
    camera((.10, -4.6, 1.92), (.04, 0, 1.78), 67, (0, -.45, 1.95), .30)


def shot_chaos(cloth):
    o = figure.build(figure.OLE, "schock", loc=(-.56, 0, 0), turn=10, head=(4, 6, 14), gaze=(20, -4), mat=cloth, arms=[
        ((.56, -.06, .98), (.50, -.34, .84), (-.1, -1, .4), (0, 0, 1), .3),
        ((-.56, -.06, .98), (-.46, -.36, .86), (.1, -1, .4), (0, 0, 1), .3)])
    figure.build(figure.GERDA, "skeptisch", loc=(.72, -.12, 0), turn=-22, head=(-2, -5, -14), gaze=(-18, 0), seed=9, mat=cloth, arms=[
        ((.62, -.02, 1.02), (.36, -.34, .92), (-1, -.2, 0), (0, .8, .2), .5),
        ((-.62, -.02, 1.02), (-.36, -.34, .92), (1, -.2, 0), (0, .8, .2), .5)])
    bpy.context.view_layer.update()
    basement.light_chain(wrap_path(o, .45, 1.36, 4.2), cloth, spacing=.21)
    camera((.04, -6.6, 1.85), (-.02, 0, 1.66), 52, (0, -.4, 1.8), .36)


def shot_fruechte(cloth):
    figure.build(fruits.ERDBEERE, "sauer", loc=(-.62, -.10, 0), turn=16, head=(3, -5, 14), gaze=(22, -3), mat=cloth, arms=[
        ((.62, -.20, 1.04), (.66, -.60, 1.10), (.55, -.8, .05), (0, 0, -1), .1),
        ((-.66, -.02, 1.0), (-.44, -.28, .78), (1, -.1, 0), (0, .8, .2), .6)])
    figure.build(fruits.BANANE, "ertappt", loc=(.70, -.02, .06), turn=-14, head=(-2, 6, -8), gaze=(-20, -5), seed=9, mat=cloth, arms=[
        ((.62, -.08, 1.06), (.62, -.36, 1.36), (.1, -.1, 1), (0, -1, .1), .1),
        ((-.60, -.08, 1.06), (-.56, -.36, 1.36), (-.1, -.1, 1), (0, -1, .1), .1)])
    box = basement.carton((1.12, .92, .62), "#bd8b52", cloth, 70, open_=True,
                          label="WEIHNACHTEN", font=FONT, ink="#b3261e", text=.14)
    box.location, box.rotation_euler = (.72, -.08, 0), (0, 0, np.radians(-6))
    x = np.linspace(0, 1, 60)
    path = np.c_[.30 - x * 1.30, -.80 - .35 * np.sin(x * 3.1) + .10 * np.sin(x * 19), np.full(60, .04)]
    basement.light_chain(path, cloth)
    camera((.06, -7.4, 1.95), (.04, 0, 1.72), 54, (0, -.4, 1.8), .38)


SHOTS = {"totale": shot_totale, "nah": shot_nah, "chaos": shot_chaos, "fruechte": shot_fruechte}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--shot", choices=SHOTS, action="append")
    a.add_argument("--scale", type=float, default=1.0)
    a.add_argument("--samples", type=int, default=160)
    a = a.parse_args()
    for name in a.shot or SHOTS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        cloth = materials.clay("Knete Figur")
        basement.build(FONT)
        basement.lights()
        SHOTS[name](cloth)
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.samples, sc.cycles.use_denoising = a.samples, True
        sc.cycles.adaptive_threshold = .02
        sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 6, 3
        sc.view_settings.look = "AgX - Medium High Contrast"
        sc.view_settings.exposure = .2
        sc.render.resolution_x, sc.render.resolution_y = int(1080 * a.scale), int(1920 * a.scale)
        sc.render.filepath = os.path.join(os.path.abspath(a.out), name + ".png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"{name}: {time.time() - t:.1f} s gerechnet", flush=True)


if __name__ == "__main__":
    main()
