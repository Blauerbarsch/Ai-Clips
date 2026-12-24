"""Rechnet die Einzelteile für den Knete-Stil: Körper je Haltung, Köpfe je Mimik und Mund, Gegenstände, Kulissen.

python kit.py ole gerda --out ORDNER [--scale 0.4] [--only pose_stand,ruhig]     Figuren
python kit.py dinge --out ORDNER        Gegenstände
python kit.py kulissen --out ORDNER     Orte ohne Figuren
Fertige Bilder werden übersprungen. Danach pack.py aufrufen.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Vector  # noqa: E402
from PIL import Image  # noqa: E402

import figure  # noqa: E402
import fruits  # noqa: E402
import materials  # noqa: E402
import scifi  # noqa: E402

ALL = {**figure.PEOPLE, **fruits.FRUITS, **scifi.CREW}
BODY_PX, HEAD_PX = 440, 600            # Pixel je Einheit
NECK = (0, -.04, 1.43)

# Arme: Ellenbogen, Handgelenk, Fingerrichtung, Handfläche, Krümmung. Angegeben für die Seite +x, _m spiegelt.
A = dict(
    down=((.58, -.02, .98), (.56, -.16, .70), (0, -.1, -1), (-1, 0, 0), .4),
    hip=((.76, .02, 1.03), (.46, -.24, .82), (-1, -.3, -.3), (0, .8, .2), .6),
    open=((.62, -.16, 1.03), (.78, -.50, 1.14), (.45, -.6, .5), (0, -.2, 1), .15),
    high=((.66, -.14, 1.08), (.90, -.40, 1.34), (.35, -.25, .9), (0, -.9, .3), .1),
    point=((.66, -.16, 1.18), (.99, -.42, 1.27), (.95, -.3, .12), (0, 0, -1), "zeigen"),
    up=((.70, -.14, 1.04), (.86, -.42, 1.32), (.05, -.05, 1), (0, -1, 0), "zeigen"),
    cross=((.60, -.18, 1.00), (.12, -.50, 1.05), (-1, .05, .12), (0, 1, 0), .35),
    cross2=((.60, -.16, .98), (.12, -.56, .95), (-1, .05, .05), (0, 1, 0), .35),
    shrug=((.66, -.06, 1.06), (.92, -.36, 1.20), (.85, -.35, .2), (0, -.2, 1), .1),
    cheer=((.80, -.06, 1.46), (1.02, -.16, 1.78), (.15, -.1, 1), (0, -1, 0), .1),
    fear=((.60, -.24, .98), (.42, -.58, 1.12), (.0, -.15, 1), (0, -1, 0), .45),
    fist=((.72, -.08, 1.04), (.70, -.46, 1.10), (-.1, -.4, 1), (0, 1, 0), 1.0),
    hold=((.62, -.20, 1.00), (.44, -.56, 1.04), (-.45, -.55, .55), (-.8, .5, 0), .7),
    swingf=((.60, -.20, 1.00), (.52, -.48, .86), (-.1, -.8, -.4), (-1, 0, 0), .6),
    swingb=((.60, .16, 1.00), (.62, .16, .72), (.1, .3, -1), (-1, 0, 0), .5),
)
REST = figure.REST_LEGS
# Haltung: Arm rechts, Arm links, Beine
POSES = dict(
    stand=("down", "down"), hips=("hip", "hip"), explain=("open", "down"), both=("open", "open"), point=("point", "hip"),
    up=("up", "hip"), cross=("cross", "cross2"), shrug=("shrug", "shrug"), cheer=("cheer", "cheer"), fear=("fear", "fear"),
    fists=("fist", "fist"), phone=("hold", "down"), mug=("hold", "hip"), paper=("hold", "hold"), pad=("hold", "hold"),
    walk1=("swingf", "swingb", ((.01, -.10, .13), (0, .08, 0))), walk2=("swingb", "swingf", ((0, .08, 0), (-.01, -.10, .13))),
    jump=("cheer", "cheer", ((.10, -.02, .16), (-.10, -.02, .16))),
)
MIDS = ("hips", "explain", "both", "point", "up", "cross", "shrug", "cheer", "fear", "fists")   # Zwischenbilder von „stand“


def _m(a):
    f = np.array((-1, 1, 1))
    return tuple(np.array(v, float) * f for v in a[:4]) + (a[4],)


def arms_of(name, mid=False):
    r, l = POSES[name][:2]
    out = [A[r], _m(A[l])]
    if mid:
        rest = [A["down"], _m(A["down"])]
        out = [_between(p, q) for p, q in zip(rest, out)]
    return out


def _between(p, q):
    """Halbe Strecke, Ellenbogen und Hand laufen dabei auf einem Bogen nach vorn."""
    mid = [(np.array(a, float) + np.array(b, float)) / 2 for a, b in zip(p[:4], q[:4])]
    mid[1] = mid[1] + np.array((np.sign(mid[1][0]) * .05, -.08, 0))
    if np.linalg.norm(mid[2]) < .3:
        mid[2] = mid[2] + np.array((0, -.8, 0))
    return tuple(mid) + (.4,)


def prop(kind, mat, root):
    """Was die Figur in den Händen hält."""
    from sculpt import Clay, ball, block, ring, roll, rot, tube
    if kind == "phone":
        c = Clay((-.2, -.1, -.3), (.2, .1, .3), .007, "#23252e")
        c.add(block((0, 0, 0), (.115, .028, .20), .03)).add(block((0, .028, 0), (.09, .006, .165), .005), "#9fd8f2", k=.003)
        loc, r = (.30, -.72, 1.26), (12, 0, -14)
    elif kind == "mug":
        c = Clay((-.3, -.2, -.2), (.25, .2, .25), .008, "#e2584d")
        c.add(tube((0, 0, 0), .115, .13, .03)).carve(tube((0, 0, .10), .09, .10, .02), "#4a2a18", k=.01)
        c.add(ring((-.13, 0, 0), .065, .024, rot(90)), k=.015).add(ball((0, -.115, 0), (.05, .012, .05)), "#f6efe2", k=.004)
        loc, r = (.24, -.72, 1.20), (0, 0, 0)
    elif kind == "paper":
        c = Clay((-.4, -.1, -.35), (.4, .1, .35), .010, "#f8f3e6")
        c.add(block((0, 0, 0), (.30, .022, .24), .02))
        for i in range(4):
            c.carve(roll((-.2, -.03, .14 - i * .09), (.2 - .14 * (i == 3), -.03, .14 - i * .09), .012), "#7d8796", k=.006)
        loc, r = (0, -.76, 1.14), (-12, 0, 0)
    else:
        c = Clay((-.4, -.15, -.25), (.4, .15, .25), .008, "#5c6bc0")
        c.add(roll((-.13, 0, .02), (.13, 0, .02), .085)).add(roll((-.19, 0, .02), (-.23, 0, -.10), .075, .05), k=.03).add(roll((.19, 0, .02), (.23, 0, -.10), .075, .05), k=.03)
        for (x, z), col in (((.17, .05), "#ff5a5f"), ((.23, .0), "#ffd23f"), ((-.17, .05), "#f6efe2")):
            c.add(ball((x, -.085, z), .025), col, k=.004)
        loc, r = (0, -.76, 1.08), (-15, 0, 0)
    o = c.object(kind, mat, .003, .003, .08, 3, root)
    o.location, o.rotation_euler = loc, np.radians(r)


def lights():
    """Neutrales Studio: Hauptlicht leicht von links, weil Figuren auch gespiegelt gezeigt werden. Farbe kommt beim Zusammensetzen."""
    sc = bpy.context.scene
    for loc, e, col, size in (((-1.6, -4.4, 4.4), 330, (1, .93, .84), 1.5), ((2.6, -4.6, 1.8), 95, (.95, .95, 1), 2.6),
                              ((-2.8, 1.8, 3.2), 120, (.80, .88, 1), .9), ((2.8, 1.8, 3.2), 120, (.80, .88, 1), .9), ((0, -3.5, .3), 16, (1, .85, .7), 2.0)):
        l = bpy.data.lights.new("Licht", "AREA")
        l.energy, l.color, l.shape, l.size = e, col, "DISK", size
        o = bpy.data.objects.new("Licht", l)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 1.4)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.world = bpy.data.worlds.new("Welt")
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.10, .10, .11, 1)


def studio(samples):
    """Leere Bühne mit fester Kamera: 1 Einheit in der Figurenebene = px Pixel."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    c = bpy.data.cameras.new("Kamera")
    o = bpy.data.objects.new("Kamera", c)
    sc.collection.objects.link(o)
    sc.camera = o
    o.location, o.rotation_euler = (0, -11, 1.9), (np.radians(88), 0, 0)
    c.sensor_fit, c.sensor_width, c.sensor_height = "HORIZONTAL", 36, 36
    c.lens = 36 * 11 / 4.2                                   # Bild ist 4,2 Einheiten breit und hoch
    lights()
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.denoising_prefilter = samples, True, "FAST"
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 3, 2, 1
    sc.render.film_transparent = True
    sc.render.use_persistent_data = True
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -.35
    return sc


def project(p):
    sc = bpy.context.scene
    v = world_to_camera_view(sc, sc.camera, Vector(p))
    return v.x, 1 - v.y


def shoot(path, px, objs, anchor, meta, base=None):
    """Nur den Ausschnitt um objs rechnen, Ankerpunkt in Pixeln dieses Ausschnitts merken.
    base = fertiges Bild derselben Mimik: dann nur die untere Gesichtshälfte neu rechnen und darunter einsetzen."""
    sc = bpy.context.scene
    size = int(round(4.2 * px))
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [project(o.evaluated_get(dg).matrix_world @ Vector(c)) for o in objs for c in o.evaluated_get(dg).bound_box]
    x, y = zip(*pts)
    x0, x1, y0, y1 = max(0, min(x) - .01), min(1, max(x) + .01), max(0, min(y) - .01), min(1, max(y) + .01)
    if base:
        cut = project((0, NECK[1], 1.91))[1]                 # unter den Augen
        y0 = cut - 12 / size
    r = sc.render
    r.resolution_x = r.resolution_y = size
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, 1 - y1, 1 - y0
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    ax, ay = project(anchor)
    left, top = int(x0 * size + .5), int(size - int((1 - y0) * size + .5))
    meta[os.path.basename(path)[:-4]] = [ax * size - left, ay * size - top, px]
    if base:
        _graft(path, base, meta, left, top, px, (ax * size, ay * size))


def _graft(path, base, meta, left, top, px, anchor):
    """Untere Gesichtshälfte mit weichem Übergang in das Grundbild setzen."""
    b, low = Image.open(base).convert("RGBA"), Image.open(path).convert("RGBA")
    m = meta[os.path.basename(base)[:-4]]
    bl, bt = round(anchor[0] - m[0]), round(anchor[1] - m[1])
    x0, y0 = min(bl, left), min(bt, top)
    out = Image.new("RGBA", (max(bl + b.width, left + low.width) - x0, top + low.height - y0))
    out.paste(b, (bl - x0, bt - y0))
    ramp = Image.fromarray(np.clip(np.arange(low.height) * 255 / 12, 0, 255).astype(np.uint8)[:, None].repeat(low.width, 1))
    under = out.crop((left - x0, top - y0, left - x0 + low.width, top - y0 + low.height))
    out.paste(Image.composite(low, under, ramp), (left - x0, top - y0))
    out.save(path)
    meta[os.path.basename(path)[:-4]] = [anchor[0] - x0, anchor[1] - y0, px]


def kids(root):
    return [o for o in root.children_recursive if o.type == "MESH"]


def wipe(root):
    for o in list(root.children_recursive) + [root]:
        bpy.data.objects.remove(o)
    for me in [m for m in bpy.data.meshes if not m.users]:
        bpy.data.meshes.remove(me)


def head(f, face, k, mat, turn, seed):
    v = figure.FACES[face]
    mood = dict(v, mouth=v["mouths"][k])
    root = figure._empty("Kopf", (0, -.04, 1.93), (2, 0, turn))
    f.get("make_head", figure._head)(f, mood, mat, root, (0, 0), seed)
    return root


def figure_parts(key, a):
    f, seed = ALL[key], 1 + list(ALL).index(key)
    out = os.path.join(a.out, key)
    os.makedirs(out, exist_ok=True)
    mp = os.path.join(out, "meta.json")
    meta = json.load(open(mp)) if os.path.exists(mp) else {}
    only = set(a.only.split(",")) if a.only else None

    def want(name):
        return (not only or name in only) and not (name in meta and os.path.exists(os.path.join(out, name + ".png")))

    def done():
        json.dump(meta, open(mp, "w"))
    studio(a.samples)
    mat = materials.clay("Knete", sss=0)                      # ohne Streulicht: kaum sichtbar anders, ein Viertel schneller
    jobs = [("pose_" + p, p, False) for p in POSES] + [("mid_" + p, p, True) for p in MIDS]
    if key not in scifi.NUR_KOPF and any(want(j[0]) for j in jobs):
        dummy = head(figure.OLE if key in scifi.NUR_KOERPER else f, "ruhig", 0, mat, 10, seed)
        for o in kids(dummy):
            o.visible_camera = False                         # wirft nur Schatten auf den Körper
        dummy.scale, dummy.location.z = (.76, .78, .80), 2.06     # etwas kleiner und höher, sonst entsteht ein schwarzer Rand am Hals
        bpy.context.view_layer.update()
        for name, p, mid in jobs:
            if not want(name):
                continue
            root = figure._empty("Körper", (0, 0, 0), (0, 0, 8))
            figure.body(f, mat, root, arms_of(p, mid), POSES[p][2] if len(POSES[p]) > 2 and not mid else REST, seed)
            if p in ("phone", "mug", "paper", "pad"):
                prop(p, mat, root)
            bpy.context.view_layer.update()
            shoot(os.path.join(out, name + ".png"), BODY_PX * a.scale, kids(root), (0, 0, 0), meta)
            meta[name] += list(np.array(project(NECK)) * 4.2 * BODY_PX * a.scale - np.array(project((0, 0, 0))) * 4.2 * BODY_PX * a.scale)
            wipe(root)
            done()
        wipe(dummy)
    if key in scifi.NUR_KOERPER:
        return
    views = (("seite", 27, 12),) if key in scifi.NUR_KOPF else (("vorn", 4, 0), ("seite", 27, 12))
    faces = [(fc, k) for fc in figure.FACES if fc != "_zu" for k in range(3)]
    if any(want(f"{v[0]}_{fc}_{k}") for fc, k in faces for v in views) or any(want("lid_" + v[0]) for v in views):
        body = figure._empty("Körper", (0, 0, 0), (0, 0, 8))
        figure.body(scifi.SUIT if key in scifi.NUR_KOPF else f, mat, body, arms_of("stand"), REST, seed)
        if key in scifi.CREW:
            body.location.z = -.30                           # sonst steckt das Kinn im Halsring und wird schwarz
        for o in kids(body):
            o.visible_camera = False
        for fc, k in faces + [("lid", 0)]:
            names = ["lid_" + v[0] if fc == "lid" else f"{v[0]}_{fc}_{k}" for v in views]
            if not any(want(n) for n in names):
                continue
            if fc == "lid":                                  # nur geschlossene Lider, der Rest stanzt aus
                figure.FACES["_zu"] = dict(figure.FACES["ruhig"], lid=(.86, .22))
                r = head(f, "_zu", 0, mat, 0, seed)
                for o in kids(r):
                    o.is_holdout = not o.name.startswith("Lid")
            else:
                r = head(f, fc, k, mat, 0, seed)
            eyes = [o for o in kids(r) if o.name.startswith("Auge")]
            rest = [o.rotation_euler.copy() for o in eyes]
            for n, (v, turn, gaze) in zip(names, views):
                if not want(n):
                    continue
                r.rotation_euler = np.radians((2, 0, turn))
                for o, e in zip(eyes, rest):
                    o.rotation_euler = (e[0], e[1], e[2] + np.radians(gaze))
                bpy.context.view_layer.update()
                shown = [o for o in kids(r) if fc != "lid" or o.name.startswith("Lid")]
                base = os.path.join(out, f"{v}_{fc}_0.png") if k else None
                shoot(os.path.join(out, n + ".png"), HEAD_PX * a.scale, shown, NECK, meta, base)
                done()
            wipe(r)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("what", nargs="+")
    a.add_argument("--out", required=True)
    a.add_argument("--scale", type=float, default=1)
    a.add_argument("--samples", type=int, default=6)
    a.add_argument("--only", default="")
    a = a.parse_args()
    for w in a.what:
        if w == "dinge":
            import things
            things.render(a)
        elif w == "kulissen":
            import places
            places.render(a)
        else:
            figure_parts(w, a)


if __name__ == "__main__":
    main()
