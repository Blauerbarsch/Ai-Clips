"""Kulisse Keller, komplett aus Knete. Figuren stehen um (0, 0, 0), Rückwand bei y = 1.9."""
import bpy
import numpy as np
from mathutils import Vector

import materials
from sculpt import Clay, ball, block, ring, rgb, roll, rot, tube


def _copy(ob, loc, R=(0, 0, 0), scale=(1, 1, 1)):
    o = bpy.data.objects.new(ob.name, ob.data)
    for m in ob.modifiers:
        n = o.modifiers.new(m.name, m.type)
        n.factor, n.iterations = m.factor, m.iterations
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler, o.scale = loc, np.radians(R), scale
    return o


def _put(ob, loc, R=(0, 0, 0)):
    ob.location, ob.rotation_euler = loc, np.radians(R)
    return ob


def letters(text, font, size, color, mat, loc, R=(90, 0, 0)):
    """Aufgeklebte Buchstaben aus ausgerollter Knete."""
    cu = bpy.data.curves.new("Schrift", "FONT")
    cu.body, cu.size, cu.extrude, cu.bevel_depth, cu.bevel_resolution = text, size, .016, .007, 3
    cu.offset, cu.space_character = -.003, 1.12
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    t = bpy.data.objects.new("Schrift", cu)
    me = bpy.data.meshes.new_from_object(t)
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.tile(np.append(rgb(color), 1).astype(np.float32), len(me.vertices)))
    me.materials.clear()
    me.materials.append(mat)
    o = bpy.data.objects.new("Schrift", me)
    bpy.context.scene.collection.objects.link(o)
    return _put(o, loc, R)


def carton(size, color, mat, seed=0, open_=False, label="", font="", ink="#33241a", text=.16):
    """Pappkarton aus Knetplatten mit Klebeband."""
    x, y, z = np.array(size) / 2
    c = Clay((-x - .28, -y - .28, -.05), (x + .28, y + .28, 2 * z + .3), .014, color)
    c.add(block((0, 0, z), (x, y, z), .035))
    if open_:
        c.carve(block((0, 0, z + .1), (x - .05, y - .05, z), .02), "#6b4526")
        c.add(block((-x - .06, 0, 2 * z - .06), (.13, y - .03, .03), .028, rot(0, -42)), k=.02)
        c.add(block((x + .06, 0, 2 * z - .06), (.13, y - .03, .03), .028, rot(0, 42)), k=.02)
        c.add(block((0, y + .03, 2 * z + .08), (x - .03, .03, .14), .028, rot(-14)), k=.02)
    else:
        c.carve(roll((-x, 0, 2 * z), (x, 0, 2 * z), .012), k=.02)
        c.add(block((0, 0, 2 * z), (.06, y + .012, .012), .01), "#d9c08a", k=.004)
        c.add(block((0, -y, 2 * z - .09), (.06, .012, .10), .01), "#d9c08a", k=.004)
    o = c.object("Karton", mat, .012, .010, .16, seed)
    if label:
        t = letters(label, font, text, ink, mat, (0, -y - .034, z * .95), (90, (-1) ** seed * 2, 0))
        t.parent = o
    return o


def _jar(color, lid, mat, seed):
    c = Clay((-.2, -.2, -.03), (.2, .2, .45), .01, color)
    c.add(tube((0, 0, .14), .115, .14, .04)).add(tube((0, 0, .30), .10, .035, .02), lid, k=.01)
    c.add(block((0, -.11, .14), (.07, .02, .055), .01), "#efe3c4", k=.004)
    return c.object("Glas", mat, .006, .006, .1, seed)


def _can(color, mat, seed):
    c = Clay((-.25, -.25, -.03), (.25, .25, .45), .01, "#8d8f94")
    c.add(tube((0, 0, .17), .17, .17, .02)).add(tube((0, 0, .17), .176, .10, .01), color, k=.006)
    c.add(ring((0, 0, .34), .16, .018), k=.006).add(ball((.06, -.15, .30), (.05, .04, .09)), color, k=.01)
    c.add(ball((.075, -.17, .19), (.03, .025, .07)), color, k=.01)
    return c.object("Farbdose", mat, .005, .006, .1, seed)


def _tv(mat, screen):
    c = Clay((-.55, -.4, -.1), (.55, .4, 1.15), .014, "#8a4f2b")
    c.add(block((0, 0, .36), (.46, .30, .33), .07)).carve(ball((-.09, -.36, .37), (.30, .16, .25)), "#2b1a12")
    c.add(block((-.09, -.22, .37), (.27, .04, .215), .04), "#33413f", k=.01)
    for z in (.52, .38):
        c.add(tube((.34, -.31, z), .05, .035, .015, rot(90)), "#e8d9b0", k=.004)
    for i in range(4):
        c.carve(roll((.28, -.31, .26 - i * .035), (.40, -.31, .26 - i * .035), .009), "#4a2814", k=.01)
    for x in (-1, 1):
        c.add(roll((0, .05, .68), (x * .28, .08, 1.02), .016), "#b9bcc2", k=.01).add(ball((x * .28, .08, 1.02), .03), "#b9bcc2", k=.01)
        c.add(roll((x * .33, 0, .06), (x * .37, 0, -.02), .045), "#55301a", k=.02)
    return c.object("Fernseher", mat, .009, .010, .14, 5)


def _mouse(mat):
    c = Clay((-.2, -.3, -.02), (.2, .5, .35), .007, "#a39aa0")
    c.add(ball((0, .05, .10), (.095, .13, .10))).add(ball((0, -.10, .15), (.075, .10, .07)), k=.03)
    for x in (-1, 1):
        c.add(ball((x * .07, -.05, .235), (.055, .02, .055)), k=.01)
        c.add(ball((x * .07, -.066, .235), (.036, .012, .036)), "#e59aa0", k=.004)
        c.add(ball((x * .033, -.178, .17), .016), "#0a0808", k=.003)
        c.add(ball((x * .05, -.06, .02), (.03, .05, .02)), "#e59aa0", k=.006)
    c.add(ball((0, -.20, .145), .018), "#e0707a", k=.004)
    for a, b in (((0, .16, .05), (.07, .28, .03)), ((.07, .28, .03), (.0, .38, .03)), ((.0, .38, .03), (.06, .46, .06))):
        c.add(roll(a, b, .016, .014), "#e59aa0", k=.008)
    return c.object("Maus", mat, .003, .003, .07, 3)


BULBS = ("#ff4a36", "#ffc22e", "#46c95a", "#3f8dff", "#ff6fb5")


def light_chain(path, mat, spacing=.19, strength=5.0, on=True, bulb=.036):
    """Lichterkette entlang eines Pfads (Punkteliste)."""
    path = np.asarray(path, float)
    cu = bpy.data.curves.new("Kabel", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", .012, 4
    sp = cu.splines.new("NURBS")
    sp.points.add(len(path) - 1)
    sp.points.foreach_set("co", np.c_[path, np.ones(len(path))].ravel())
    sp.use_endpoint_u = True
    o = bpy.data.objects.new("Kabel", cu)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.tile(np.append(rgb("#2f6b3c"), 1).astype(np.float32), len(me.vertices)))
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("Kabel", me))
    mats = [materials.glow(c, strength if on else 0) for c in BULBS]
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    rng = np.random.default_rng(4)
    for i, s in enumerate(np.arange(spacing / 2, seg[-1], spacing)):
        p = np.array([np.interp(s, seg, path[:, k]) for k in range(3)])
        d = rng.normal(0, .5, 3) + (0, -.6, -.5)
        d /= np.linalg.norm(d)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=bulb, location=p + d * bulb * .9)
        b = bpy.context.object
        b.scale = (1, 1, 1.45)
        b.rotation_euler = Vector(d).to_track_quat("Z", "Y").to_euler()
        b.data.materials.append(mats[i % len(mats)])
        bpy.ops.object.shade_smooth()


def build(font, mat=None, side=2.42):
    mat = mat or materials.clay("Knete Kulisse", rough=.62, sss=0, print_scale=2.6, prints=.6, bump=.7)
    brick = materials.clay("Knete Ziegel", rough=.7, sss=0, print_scale=3.0, prints=.6, bump=.8, vary=.5)
    rng = np.random.default_rng(11)

    # Boden aus großen, ungleichen Platten
    f = Clay((-side - .3, -5.2, -.3), (side + .3, 2.1, .1), .03, "#77706c")
    f.add(block((0, -1.5, -.16), (side + .2, 3.5, .1), .03), "#4b4543")
    for iy in range(8):
        n = int(side) + 1
        for ix in range(-n, n + 1):
            x = ix * 1.02 + (.5 if iy % 2 else 0) - .2
            f.add(block((x, 1.45 - iy * .92, -.10 + rng.uniform(-.012, .012)), (.485, .435, .10), .05,
                        rot(0, 0, rng.uniform(-2, 2))), ("#7f7873", "#8b8279", "#736d6c")[rng.integers(3)], k=.01)
    f.object("Boden", mat, .010, .014, .3, 1)

    # Ziegelwand: sechs geformte Ziegel, immer wieder gedreht verwendet
    kinds = []
    for i, col in enumerate(("#8a5242", "#7d493c", "#94604a", "#75443a", "#8c5646", "#82604f")):
        c = Clay((-.32, -.16, -.17), (.32, .16, .17), .012, col)
        c.add(block((0, 0, 0), (.245, .09, .108), .045))
        if i % 3 == 2:
            c.carve(ball((.22, -.1, .1), .07), k=.03)
        kinds.append(c.object("Ziegel", brick, .014, .016, .13, 60 + i))
    for iz in range(19):
        half = int(side / .515) + 1
        for ix in range(-half, half + 1):
            x = ix * .515 + (.257 if iz % 2 else 0)
            z = .12 + iz * .238
            a, b = x - .245, x + .245
            if b > .52 and a < 1.52 and 2.80 < z < 3.64:                # Fenster: Ziegel kürzen
                a, b = (a, .52) if a < .52 else (1.52, b)
                if b - a < .10:
                    continue
            _copy(kinds[rng.integers(6)], ((a + b) / 2, 1.93 + rng.uniform(-.02, .02), z),
                  (rng.uniform(-2, 2), rng.uniform(-2, 2) + 180 * rng.integers(2), rng.uniform(-2, 2)), ((b - a) / .49, 1, 1))
    for iz in range(19):                                              # Seitenwände
        for iy in range(12):
            for sx in (-1, 1):
                y = 1.75 - iy * .515 - (.257 if iz % 2 else 0)
                _copy(kinds[rng.integers(6)], (sx * side, y, .12 + iz * .238), (0, rng.uniform(-2, 2), 90 + rng.uniform(-2, 2)))
    for k in kinds:
        k.hide_render = True
    m = Clay((-side - .5, 1.8, -.2), (side + .5, 2.4, 4.7), .035, "#6f625a")         # Mörtel
    m.add(block((0, 2.12, 2.2), (side + .4, .16, 2.4), .02)).carve(block((1.02, 2.1, 3.22), (.44, .4, .34), .02))
    m.object("Mörtel", mat, .01, .01, .2, 2)
    for sx in (-1, 1):
        w = Clay((-.2, -3, 0), (.2, 3, 4.6), .05, "#6f625a")
        w.add(block((0, 0, 2.2), (.08, 2.9, 2.3), .02))
        _put(w.object("Mörtel", mat, .01, 0), (sx * (side + .1), -1, 0))

    # Kellerfenster mit Schnee
    c = Clay((.4, 1.6, 2.7), (1.65, 2.3, 3.8), .013, "#e3d6bb")
    for z in (2.88, 3.56):
        c.add(block((1.02, 1.86, z), (.50, .10, .055), .03))
    for x in (.56, 1.02, 1.48):
        c.add(block((x, 1.88, 3.22), (.05 if x != 1.02 else .03, .08, .36), .03), k=.01)
    c.add(ball((.86, 1.93, 2.95), (.20, .06, .075)), "#f4f7fb", k=.02).add(ball((1.28, 1.93, 2.94), (.19, .06, .05)), "#f4f7fb", k=.02)
    c.object("Fenster", mat, .008, .01, .13, 9)
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(1.02, 2.2, 3.22), rotation=(np.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(materials.glow("#5f92f0", .9))

    # Holzdecke mit Balken
    c = Clay((-2.7, -2.6, 4.0), (2.7, 2.1, 4.75), .024, "#7d5533")
    for i in range(8):
        c.add(block((0, 1.75 - i * .56, 4.60), (2.6, .27, .06), .04), ("#7d5533", "#6f4a2c")[i % 2], k=.01)
    for x in (-1.55, 0, 1.55):
        c.add(block((x, -.3, 4.40), (.13, 2.2, .17), .05), "#8d6139", k=.01)
    c.object("Decke", mat, .012, .014, .22, 14)

    # Rohr
    c = Clay((-2.5, 1.35, 0), (2.5, 1.95, 4.2), .018, "#9c7a55")
    c.add(roll((-2.4, 1.66, 3.86), (1.86, 1.66, 3.86), .085)).add(roll((1.86, 1.66, 3.86), (1.86, 1.66, .1), .085), k=.04)
    for x in (-1.5, -.1, 1.3):
        c.add(tube((x, 1.66, 3.86), .125, .055, .02, rot(0, 90)), "#b08c62", k=.01)
    for z in (3.5, 1.9):
        c.add(tube((1.86, 1.66, z), .125, .055, .02), "#b08c62", k=.01)
    c.object("Rohr", mat, .01, .01, .14, 12)

    # Regal links hinten
    c = Clay((-2.35, 1.05, -.05), (-.35, 1.9, 3.2), .014, "#a8733f")
    for z in (.42, 1.22, 2.02, 2.82):
        c.add(block((-1.33, 1.48, z), (.93, .30, .045), .03, rot(0, rng.uniform(-1.2, 1.2))), k=.01)
    for x in (-2.22, -.44):
        for y in (1.23, 1.73):
            c.add(block((x, y, 1.5), (.055, .05, 1.52), .03, rot(0, rng.uniform(-.8, .8))), "#96632f", k=.01)
    c.object("Regal", mat, .012, .012, .16, 13)
    jars = [("#b5382e", "#e6d8b4"), ("#d98b2b", "#3f6d58"), ("#7d9a3e", "#c9463a"), ("#7a3562", "#e6d8b4"), ("#d8b23a", "#5a4030")]
    for i, (col, lid) in enumerate(jars):
        _put(_jar(col, lid, mat, 30 + i), (-2.02 + i * .30, 1.36 + .08 * (i % 2), 2.07), (0, 0, rng.uniform(-20, 20)))
    for x, y, z, col in ((-1.98, 1.42, 1.27, "#2f7fb0"), (-1.58, 1.44, 1.27, "#d9a02c"), (-1.78, 1.46, 1.62, "#b8433a")):
        _put(_can(col, mat, int(z * 10)), (x, y, z), (0, 0, rng.uniform(-25, 25)))
    _put(carton((.62, .42, .44), "#b98a55", mat, 41, label="KABEL", font=font, text=.17), (-.92, 1.44, 1.27), (0, 0, 4))
    _put(carton((.85, .45, .48), "#a97a48", mat, 42, label="BÜCHER", font=font, text=.19), (-1.7, 1.45, .47), (0, 0, -3))
    _put(carton((.8, .42, .40), "#c39a68", mat, 43), (-1.5, 1.45, 2.87), (0, 0, 5))
    c = Clay((-.3,) * 3, (.3,) * 3, .012, "#c9402f")                    # Ball
    c.add(ball((0, 0, 0), .24)).paint(ring((0, 0, 0), .24, .06, rot(25, 20)), "#f1e6cf", .012)
    _put(c.object("Ball", mat, .006, .01, .12, 44), (-.78, 1.42, .72))

    # Rechts: Kartons und alter Fernseher
    _put(carton((1.05, .75, .72), "#b5854f", mat, 45, label="OMAS KRAM", font=font, text=.18), (1.38, 1.02, 0), (0, 0, -7))
    _put(_tv(mat, None), (1.42, 1.05, .75), (0, 0, -12))
    c = Clay((-.4, -.4, -.05), (.4, .4, .4), .013, "#38353a")              # Reifen
    c.add(ring((0, 0, .1), .27, .10))
    for i in range(16):
        a = i * np.pi / 8
        c.carve(roll((np.cos(a) * .37, np.sin(a) * .37, 0), (np.cos(a) * .37, np.sin(a) * .37, .2), .018), k=.015)
    _put(c.object("Reifen", mat, .006, .008, .1, 46), (.52, 1.52, .38), (78, 0, -12))
    _put(_mouse(mat), (-.98, -.62, 0), (0, 0, 28))

    # Glühbirne
    c = Clay((-.12, -.12, -.05), (.12, .12, 1.3), .01, "#2a2523")
    c.add(roll((0, 0, .1), (.015, 0, 1.25), .018)).add(tube((0, 0, .06), .055, .08, .02), k=.02)
    _put(c.object("Fassung", mat, .004, .003, .08, 47), (-.35, .55, 3.42))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=.115, location=(-.35, .55, 3.31))
    bpy.context.object.data.materials.append(materials.glow("#ffc46a", 14))
    bpy.ops.object.shade_smooth()


def lights(target=(0, 0, 1.4)):
    sc = bpy.context.scene

    def add(kind, loc, energy, color, size, tgt=target):
        l = bpy.data.lights.new("Licht", kind)
        l.energy, l.color = energy, color
        if kind == "AREA":
            l.shape, l.size = "DISK", size
        else:
            l.shadow_soft_size = size
        o = bpy.data.objects.new("Licht", l)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    add("AREA", (-1.7, -3.2, 3.9), 165, (1, .86, .66), 1.1)                # Hauptlicht, warm
    add("AREA", (2.0, -3.6, 1.8), 22, (.80, .86, 1), 2.2)                 # Aufhellung
    add("POINT", (-.35, .50, 3.1), 60, (1, .70, .36), .12)                # Glühbirne
    add("AREA", (1.05, 1.75, 3.3), 60, (.42, .64, 1), .7, (-.1, -.6, .9))   # Mondlicht als Kante
    w = sc.world or bpy.data.worlds.new("Welt")
    sc.world = w
    w.node_tree.nodes["Background"].inputs[0].default_value = (.020, .022, .035, 1)
