"""Gegenstände aus Knete. Die 18 Alltagsdinge kommen aus blender/dinge.py und bekommen hier Knete statt ihres Materials,
Beulen und Dellen. Dazu kommen die Dinge für die Weltraum-Storys."""
import json
import os
import sys

import bpy
import numpy as np

import kit
import materials
from sculpt import Clay, ball, block, rgb, ring, roll, rot, tube

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
PPU = 440


def S(color, art="matt"):
    """Material für blender/dinge.py: Knete in fester Farbe, Leuchtendes schwach leuchtend."""
    if art == "licht" and color:
        return materials.glow(color, .55)
    m = materials.clay("Ding", sss=0, rough=.40 if art in ("glanz", "metall") else .52)
    if color:
        at = next(n for n in m.node_tree.nodes if n.type == "ATTRIBUTE")
        c = m.node_tree.nodes.new("ShaderNodeRGB")
        c.outputs[0].default_value = (*rgb(color), 1)
        for l in list(at.outputs["Color"].links):
            m.node_tree.links.new(c.outputs[0], l.to_socket)
    return m


def rough_up():
    """Glatte Körper wie von Hand geformt aussehen lassen."""
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        if "Col" not in o.data.color_attributes and not o.name.startswith("stein"):
            r = o.modifiers.new("fein", "REMESH")
            r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", max(.006, min(.014, max(o.dimensions) / 60)), True
            s = o.modifiers.new("weich", "SMOOTH")
            s.factor, s.iterations = .5, 4
        for scale, amount in ((.35, .035), (.11, .012)):
            t = bpy.data.textures.new("beulen", "CLOUDS")
            t.noise_scale = scale
            d = o.modifiers.new("beulen", "DISPLACE")
            d.texture, d.strength, d.mid_level = t, amount * min(1, max(o.dimensions) / .5), .5
            d.texture_coords = "GLOBAL"


def _put(c, R=(0, 0, 0), loc=(0, 0, 0)):
    o = c.object("Ding", S(None), .008, .010, .12, 3)
    o.rotation_euler, o.location = np.radians(R), loc


def ship(S):
    c = Clay((-.8, -.6, -.8), (.8, .6, .85), .010, "#eeeae0")
    c.add(ball((0, 0, .05), (.27, .27, .58))).paint(ball((0, 0, .55), (.3, .3, .17)), "#e2584d", .02)
    for a in (0, 120, 240):
        d = np.array((np.sin(np.radians(a + 90)), np.cos(np.radians(a + 90)) * .6, 0))
        c.add(roll(d * .22 + (0, 0, -.22), d * .46 + (0, 0, -.52), .09, .06), "#e2584d", k=.03)
    c.add(ring((0, -.235, .16), .11, .032, rot(90)), "#5a6478", k=.01).add(ball((0, -.235, .16), (.10, .05, .10)), "#8fd6f2", k=.006)
    c.add(tube((0, 0, -.50), .15, .06, .03), "#5a6478", k=.02)
    c.add(roll((0, 0, -.55), (0, 0, -.74), .11, .02), "#ffb52e", k=.02)
    _put(c, (0, 16, 0))


def console(S):
    c = Clay((-.75, -.6, -.65), (.75, .5, .7), .010, "#7388a0")
    c.add(block((0, .05, -.36), (.38, .24, .24), .06)).add(block((0, -.04, -.04), (.62, .34, .10), .05, rot(24)), k=.05)
    c.add(block((0, .24, .32), (.50, .06, .28), .05, rot(-10)), "#55697a", k=.03).add(block((0, .185, .32), (.43, .03, .21), .03, rot(-10)), "#1d2a4a", k=.006)
    pts = [(-.36, .22), (-.22, .36), (-.10, .26), (.06, .46), (.18, .30), (.36, .42)]
    for (a, z), (b, w) in zip(pts, pts[1:]):
        c.add(roll((a, .15 - (z - .32) * -.17, z), (b, .15 - (w - .32) * -.17, w), .018), "#7ff0d0", k=.004)
    for i in range(10):
        x, r = -.44 + (i % 5) * .22, i // 5
        c.add(ball((x, -.20 + r * .20, .02 + r * .085), (.055, .05, .045)), ("#e2584d", "#ffd23f", "#58b868", "#f6efe2", "#4aa3c4")[(i * 2 + r) % 5], k=.006)
    _put(c, (0, 0, 14))


def laser(S):
    c = Clay((-.8, -.3, -.65), (.85, .3, .5), .009, "#dfe7ea")
    c.add(roll((-.34, 0, .10), (.20, 0, .10), .17, .13)).add(roll((.20, 0, .10), (.52, 0, .10), .065, .06), "#55697a", k=.03)
    for i in range(3):
        c.add(ring((.26 + i * .10, 0, .10), .10 - i * .012, .03, rot(0, 90, 0)), "#e2584d", k=.01)
    c.add(ball((.58, 0, .10), .085), "#7ff06a", k=.01)
    c.add(roll((-.22, 0, .0), (-.34, 0, -.42), .10, .11), "#55697a", k=.04).add(ring((-.09, 0, -.10), .10, .025, rot(90)), "#55697a", k=.01)
    c.add(ball((-.10, -.12, .14), (.09, .06, .07)), "#ffd23f", k=.01).add(roll((-.44, 0, .26), (-.20, 0, .28), .035), "#e2584d", k=.02)
    _put(c, (0, -14, 14))


def helmet(S):
    c = Clay((-.65, -.7, -.65), (.65, .6, .65), .010, "#eeeae0")
    c.add(ball((0, .02, .08), (.50, .48, .48))).add(ring((0, 0, -.40), .34, .085), "#f0843c", k=.02)
    c.carve(ball((0, -.44, .10), (.37, .22, .28)), "#1d2a4a", k=.02).add(ring((0, -.36, .10), .355, .045, rot(90) @ np.diag((1, 1, 1)), .78), "#f0843c", k=.01)
    c.add(ball((0, -.31, .10), (.335, .14, .255)), "#2a3f7a", k=.006)
    c.add(roll((-.20, -.43, .22), (-.08, -.445, .27), .022), "#cfe6ff", k=.006).add(ball((-.24, -.415, .13), .024), "#cfe6ff", k=.006)
    for x in (-1, 1):
        c.add(tube((x * .49, .02, .06), .12, .05, .02, rot(0, 90, 0)), "#c9ced6", k=.01)
    c.add(roll((.36, .05, .40), (.44, .05, .60), .022), "#c9ced6", k=.01).add(ball((.45, .05, .61), .042), "#e2584d", k=.004)
    _put(c, (6, 0, 20))


def planet(S):
    c = Clay((-.85, -.85, -.6), (.85, .85, .6), .011, "#e98a5b")
    c.add(ball((0, 0, 0), .42))
    for z, w, col in ((.20, .05, "#f6c58a"), (.02, .06, "#d86a4a"), (-.18, .05, "#f6c58a")):
        c.paint(block((0, 0, z), (1, 1, w), .01), col, .04)
    c.add(ball((-.17, -.36, .10), (.09, .05, .06)), "#fbe2b8", k=.02)
    c.add(ring((0, 0, 0), .66, .045), "#8f7fe0", k=.004).add(ring((0, 0, 0), .56, .035), "#c9b8f6", k=.004)
    _put(c, (24, -16, 0))


def tape(S):
    c = Clay((-.7, -.25, -.5), (.7, .25, .5), .009, "#f0843c")
    c.add(block((0, 0, 0), (.58, .09, .37), .06)).add(block((0, -.085, .08), (.47, .02, .19), .03), "#f6efe2", k=.006)
    for x in (-.22, .22):
        c.carve(tube((x, -.1, .06), .10, .06, .01, rot(90)), "#3a2f3a", k=.008).add(ring((x, -.09, .06), .055, .022, rot(90)), "#f6efe2", k=.004)
    c.carve(block((0, -.1, .06), (.07, .04, .055), .01), "#3a2f3a", k=.008)
    for i in range(3):
        c.add(roll((-.30, -.11, .215 - i * 0), (.30, -.11, .215), .012), "#4aa3c4", k=.004)
    c.add(block((0, -.085, -.27), (.30, .03, .08), .03), "#c96a2a", k=.01)
    _put(c, (0, -8, 14))


def pizza(S):
    c = Clay((-.65, -.3, -.75), (.65, .3, .6), .010, "#f6c94f")
    for i in range(16):
        t = i / 15
        c.add(roll((-.44 * (1 - t), 0, .30 - t * .85), (.44 * (1 - t), 0, .30 - t * .85), .062), k=.03)
    c.add(roll((-.46, 0, .36), (.46, 0, .36), .105), "#c98a45", k=.02)
    for x, z in ((-.18, .14), (.17, .10), (.0, -.14), (.03, .22)):
        c.add(ball((x, -.055, z), (.095, .035, .095)), "#d23f32", k=.006)
    for x, z in ((-.02, .04), (.10, -.06), (-.10, -.02), (-.27, .24), (.27, .22)):
        c.add(ball((x, -.06, z), (.035, .03, .022)), "#58a84a", k=.004)
    for x, l in ((-.12, .17), (.09, .13), (.24, .08)):                # Käse tropft
        z = .30 - (1 - abs(x) / .46) * .85
        c.add(roll((x, -.02, z + .05), (x, -.03, z - l * .6), .05, .04), k=.02)
    _put(c, (0, 14, 16))


SPACE = dict(ship=ship, console=console, laser=laser, helmet=helmet, planet=planet, tape=tape, pizza=pizza)


def render(a):
    import dinge
    out = os.path.join(a.out, "dinge")
    os.makedirs(out, exist_ok=True)
    mp = os.path.join(out, "meta.json")
    meta = json.load(open(mp)) if os.path.exists(mp) else {}
    only = set(a.only.split(",")) if a.only else None
    for name, make in {**dinge.DINGE, **SPACE}.items():
        if (only and name not in only) or (name in meta and os.path.exists(os.path.join(out, name + ".png"))):
            continue
        kit.studio(a.samples)
        make(S)
        for o in bpy.context.scene.objects:                           # Mitte des Dings in die Bildmitte der Studiokamera
            if o.parent is None and o.type in ("MESH", "EMPTY", "FONT", "CURVE"):
                o.location.z += 1.5
        bpy.context.view_layer.update()
        if name in dinge.DINGE:
            rough_up()
        bpy.context.view_layer.update()
        kit.shoot(os.path.join(out, name + ".png"), PPU * a.scale, [o for o in bpy.context.scene.objects if o.type in ("MESH", "FONT", "CURVE")], (0, 0, 1.5), meta)
        json.dump(meta, open(mp, "w"))
