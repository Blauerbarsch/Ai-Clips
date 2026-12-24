"""Menschen fuer zwei Stile: glaenzende Ballonfiguren und Comic in 3D (harte Schatten, Rasterpunkte, Tuschelinie).
Aufruf: python leute.py --stil ballon --out ../cartoon/public/ballon [--figur rosi] [--stimmung froh] [--scale .4]"""
import argparse

from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes

import teile
from bau import *  # noqa: F401,F403
from form import _noise
from sachen import MUND
from stimmung import MOODS
from teile import Atlas, clear, studio

# ---------------------------------------------------------------- Haut: Ballon


class Ballon:
    name, ENGINE, box = "ballon", "CYCLES", (-1.3, -.3, 1.3, 2.25)
    luft = {"tobt": 1.14, "wuetend": 1.06, "lacht": 1.04, "traurig": .92, "muede": .92, "angst": .95}
    rot = {"tobt": .58, "wuetend": .32, "lacht": .12, "froh": .06}

    def szene(self):
        studio(warm="#fff4ea", cool="#d6e6ff", power=.85, amb=.75)

    def neu(self):
        self.latex = mat("latex", None, .2, coat=1, sss=.08)

    def teil(self, c, name, parent=None, falten=0.0, naht=0.0, matt=False):
        """Aufgeblasene Form. naht = Schweissnaht in der Mitte mit Falten, falten = Luft ist raus."""
        g1 = np.arange(c.d.shape[1]) * c.v + c.lo[1]
        if naht:
            c.d = np.minimum(c.d, np.maximum(np.abs(g1)[None, :, None] - c.v * .9, c.d - naht)).astype(np.float32)
        v, f, n, _ = marching_cubes(np.pad(c.d, 1, constant_values=1.), 0.)
        v -= 1
        col = np.stack([map_coordinates(c.c[..., i], v.T, order=1, mode="nearest") for i in range(3)], -1)
        p = v * c.v + c.lo
        off = np.zeros(len(p))
        if naht:
            w = np.exp(-np.abs(p[:, 1]) / .16)
            off += .024 * w * (1 - 2.6 * np.abs(_noise(p, 7.5, 1)) + .5 * _noise(p, 15, 4))
        if falten:
            off -= falten * np.clip(1 - np.abs(_noise(p, 3.4, 9)) * 7, 0, 1)
        p = p + n * off[:, None]
        me = bpy.data.meshes.new(name)
        me.from_pydata(p, [], f[:, ::-1])
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        me.materials.append(self.latex)
        o = link(bpy.data.objects.new(name, me), parent)
        s = o.modifiers.new("glatt", "SMOOTH")
        s.factor, s.iterations = .5, 4
        return outward(o)

    def auge(self, iris, m):
        return eyemat(iris, pup={"klein": .972, "gross": .92}.get(m.get("pup"), .95), ir=.865)

    def farbe(self, c):
        return mat("farbe", c, .22, coat=1)

    def linie(self, o, t=0):
        return o


# ---------------------------------------------------------------- Haut: Comic

def toon(col=None, tint="#8c4a9c", spec=0, dots=True, thr=.35, shade_=.55):
    m = bpy.data.materials.new("toon")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])

    def M(op, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]

    def hell(bsdf):
        s, g = N.new("ShaderNodeShaderToRGB"), N.new("ShaderNodeSeparateColor")
        L.new(bsdf.outputs[0], s.inputs[0])
        L.new(s.outputs[0], g.inputs[0])
        return g.outputs[0]

    def misch(f, a, b, mode="MIX"):
        x = N.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", mode
        for sock, val in ((x.inputs[0], f), (x.inputs[6], a), (x.inputs[7], b)):
            if isinstance(val, (int, float, tuple)):
                sock.default_value = val
            else:
                L.new(val, sock)
        return x.outputs[2]
    if col:
        c = N.new("ShaderNodeRGB")
        c.outputs[0].default_value = (*rgb(col), 1)
        c = c.outputs[0]
    else:
        c = N.new("ShaderNodeAttribute")
        c.attribute_name = "Col"
        c = c.outputs["Color"]
    d = N.new("ShaderNodeBsdfDiffuse")
    d.inputs[0].default_value = (1, 1, 1, 1)
    v = hell(d)
    if dots:    # Rasterpunkte am Schattenrand, an die Szene gebunden
        w, x = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ")
        L.new(w.outputs["Position"], x.inputs[0])
        X, Y = M("MULTIPLY", x.outputs[0], 62), M("MULTIPLY", x.outputs[2], 62)
        v = M("ADD", v, M("MULTIPLY", M("MULTIPLY", M("SINE", M("ADD", X, Y)), M("SINE", M("SUBTRACT", X, Y))), .16))
    res = misch(M("GREATER_THAN", v, thr), misch(shade_, c, (*rgb(tint), 1), "MULTIPLY"), c)
    if spec:
        gl = N.new("ShaderNodeBsdfAnisotropic")
        gl.inputs["Roughness"].default_value = .32
        res = misch(M("MULTIPLY", M("GREATER_THAN", hell(gl), spec), .75), res, (1, 1, 1, 1))
    e = N.new("ShaderNodeEmission")
    L.new(res, e.inputs[0])
    L.new(e.outputs[0], N["Material Output"].inputs[0])
    return m


def flach(col):
    m = bpy.data.materials.new("flach")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    e = N.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*rgb(col), 1)
    L.new(e.outputs[0], N["Material Output"].inputs[0])
    return m


class Comic:
    name, ENGINE, box = "comic3d", "BLENDER_EEVEE", (-1.3, -.3, 1.3, 2.25)
    luft, rot = {}, {"tobt": .35, "wuetend": .18}

    def szene(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.view_settings.view_transform = "Standard"
        sun = bpy.data.lights.new("sonne", "SUN")
        sun.energy, sun.angle = 3.4, .01
        link(bpy.data.objects.new("sonne", sun), None).rotation_euler = np.radians((52, 8, -38))
        world("#ffffff", .12)

    def neu(self):
        self.t, self.ts, self.haut = toon(), toon(spec=1.1), toon(dots=False, thr=.13, shade_=.4)   # weniger Schatten; Punkte im Gesicht sehen aus wie Bartstoppeln
        self.tusche, self.tusche_innen = flach("#1a1020"), flach("#1a1020")
        self.tusche.use_backface_culling = self.tusche.use_backface_culling_shadow = True

    def linie(self, o, t=.022):
        o.data.materials.append(self.tusche)
        q = o.modifiers.new("tusche", "SOLIDIFY")
        q.thickness, q.offset, q.use_flip_normals, q.use_rim = t, 1, True, False
        q.material_offset = len(o.data.materials) - 1
        return o

    def teil(self, c, name, parent=None, falten=0.0, naht=0.0, matt=False):
        return self.linie(c.object(name, self.haut if name in ("kopf", "hand") else self.t if matt else self.ts, 0, 0, parent=parent), .024 if name in ("kopf", "haar", "koerper") else .018)

    def auge(self, iris, m):
        return eyemat(None, pup={"klein": .975, "gross": .93}.get(m.get("pup"), .955), toon=True)

    def farbe(self, c):
        return flach(c)


# ---------------------------------------------------------------- Figuren

LEUTE = {
    "ballon": {
        "rosi": dict(skin="#ff9d8a", hair="#f5b52e", frisur="locken", iris="#3aa0d8", top="#ff5f9e", hose="#fff6fb", schuh="#ff2f6d"),
        "bodo": dict(skin="#c98658", hair="#2c1a14", frisur="tolle", iris="#6a8f3a", top="#27356b", hose="#27356b", schuh="#1b1a1d", fliege="#ff4f9a"),
        "uschi": dict(skin="#ffc7a8", hair="#c9c4d8", frisur="dutt", iris="#7c5cd6", top="#8f6fe0", hose="#5b438f", schuh="#f2c14a"),
        "max": dict(skin="#ffd0a6", hair="#e4472e", frisur="kappe", iris="#7a4a22", top="#2fb8a4", hose="#3f6fb0", schuh="#e4472e"),
        "lena": dict(skin="#9a5f3c", hair="#5b2333", frisur="lang", iris="#2f8f6a", top="#ffc531", hose="#2f8f8a", schuh="#ffffff"),
        "karl": dict(skin="#ffb894", hair="#7a4a2c", frisur="glatze", iris="#3f6fb0", top="#5bb368", hose="#8a5a3c", schuh="#5a3d2b"),
        "zorp": dict(skin="#7ed957", hair="#3f9a3a", frisur="fuehler", iris="#e0489a", top="#3b8f4a", hose="#2f6f4a", schuh="#ffd34d"),
    },
    "comic3d": {
        "tim": dict(skin="#ffc89a", hair="#e8582a", frisur="stacheln", iris=None, top="#22b8a8", top2="#fff2c8", hose="#3b4a8c", schuh="#e8302a"),
        "mona": dict(skin="#f7b48e", hair="#8a7fd6", frisur="locken", iris=None, top="#e23e6d", hose="#4a3a7c", schuh="#ffd34d"),
        "jay": dict(skin="#8d5a3a", hair="#221a2a", frisur="tolle", iris=None, top="#ffc531", hose="#2f6fb0", schuh="#ffffff"),
        "nele": dict(skin="#ffd7b8", hair="#7a3420", frisur="lang", iris=None, top="#4fa3e8", top2="#ffffff", hose="#e8582a", schuh="#22b8a8"),
        "gerd": dict(skin="#f2a98a", hair="#d9d6e0", frisur="glatze", iris=None, top="#7cc04a", hose="#6b4a34", schuh="#3a2a2a"),
        "kim": dict(skin="#e8b07c", hair="#2a2438", frisur="dutt", iris=None, top="#a24fd0", hose="#2a2438", schuh="#ff5f9e"),
        "zorp": dict(skin="#7ed957", hair="#3f9a3a", frisur="fuehler", iris=None, top="#3b8f4a", hose="#2f6f4a", schuh="#ffd34d"),
    },
}
TURN = 14
KZ = .78      # Mitte des Kopfes ueber dem Halspunkt


def haare(H, f):
    """Frisuren rund um einen Kopf mit Mitte 0, Radius etwa .6."""
    k = f["frisur"]
    if k == "locken":
        for i in range(13):
            a = np.radians(-14 + i * (208 / 12))
            H.add(ball((np.cos(a) * .60, .08, .08 + np.sin(a) * .58), .175 + .02 * (i % 2)), k=.02)
        for i in range(7):
            a = np.radians(18 + i * 24)
            H.add(ball((np.cos(a) * .42, -.26, .26 + np.sin(a) * .38), .14), k=.02)
        H.add(ball((0, .15, .2), (.55, .42, .5)), k=.03)
        return
    if k == "glatze":
        for x in (-1, 1):
            for i in range(4):
                H.add(ball((x * (.56 - .02 * i), .10 + .08 * i, .02 + .11 * i - .1), .12), k=.03)
        return
    if k == "fuehler":   # Alien: Fuehler mit Kugeln und ein Kamm, sonst kahl
        for x in (-1, 1):
            H.add(roll((x * .24, 0, .50), (x * .34, -.04, .92), .085, .055), "#7ed957").add(roll((x * .34, -.04, .92), (x * .56, -.08, 1.14), .055, .05), "#7ed957", k=.03)
            H.add(ball((x * .60, -.09, 1.20), .15), "#ffe14d", k=.01)
        for i in range(4):
            H.add(ball((0, -.30 + i * .2, .54 + .06 * np.sin(i + .5)), (.09, .12, .12)), k=.02)
        return
    H.add(ball((0, .10, .18), (.64, .54, .54)))
    H.carve(ball((0, -.66, -.02), (.60, .52, .50)), k=.03)
    H.carve(block((0, 0, -.68), (1.2, 1.2, .42 if k != "lang" else .1), .02), k=.03)
    if k == "tolle":
        for i in range(5):
            x = -.34 + i * .15
            H.add(roll((x, -.30, .50), (x + .16, -.42, .74 + .05 * np.sin(i)), .15, .10), k=.05)
    elif k == "stacheln":
        for x, z, tx, tz, r in ((-.45, .42, -.74, .70, .15), (-.26, .56, -.40, 1.0, .17), (0, .62, .02, 1.12, .18), (.26, .56, .44, 1.02, .17), (.45, .42, .78, .72, .15)):
            H.add(roll((x, -.12, z), (tx, -.18, tz), r, .025), k=.05).add(roll((x, .24, z), (tx * 1.1, .28, tz * .95), r, .03), k=.05)
    elif k == "dutt":
        H.add(ball((0, .10, .86), (.27, .25, .24)), k=.03)
        for x in (-1, 1):
            H.add(roll((x * .10, -.36, .56), (x * .52, -.22, .16), .13, .09), k=.04)
    elif k == "lang":
        for x in (-1, 1):
            H.add(roll((x * .54, .06, .15), (x * .64, .06, -.50), .19, .21), k=.06).add(roll((x * .64, .06, -.50), (x * .74, .02, -.66), .19, .07), k=.05)
            H.add(roll((x * .06, -.38, .56), (x * .50, -.28, .20), .13, .08), k=.04)
        H.add(roll((-.4, .3, -.2), (.4, .3, -.2), .3), k=.08)
    elif k == "kappe":
        H.add(ball((0, .02, .24), (.65, .60, .52)), k=.02).carve(block((0, -.95, -.62), (1.2, 1.0, 1.04), .02), k=.02)
        H.add(ball((.05, -.60, .47), (.44, .36, .055), rot(-10, 0, 0)), k=.02).add(ball((0, .02, .76), .06), k=.01)


def kopf(h, f, mn, stufe, zu=False):
    """Kopf mit Halspunkt bei (0, 0, 0)."""
    m = MOODS[mn]
    luft, r_ = h.luft.get(mn, 1), h.rot.get(mn, 0)
    root = empty((0, 0, 0), (0, 0, TURN))
    k = empty((0, 0, KZ * luft), (0, 0, 0), root, luft)
    skin = mix2(f["skin"], "#e8202f", r_)
    c = Clay((-1.0, -.95, -.95), (1.0, .85, .95), .0135, skin)
    c.add(ball((0, 0, .06), (.60, .53, .57))).add(ball((0, -.04, -.32), (.50, .45, .36)), k=.18)
    for x in (-1, 1):
        c.add(ball((x * .33, -.28, -.20), (.22, .20, .19)), k=.12)
        if f["frisur"] not in ("locken", "lang"):
            c.add(ball((x * .60, .04, -.02), (.08, .11, .15)), k=.02)
        c.paint(ball((x * .40, -.42, -.18), (.15, .22, .11)), mix2(skin, "#f0304a", .45), .10, .7)
    w, hh, bend = MUND[m["mund"]][stufe]
    w, hh, bend, my, mz = w * 1.35, hh * 1.35, bend * .74, -.46, -.34
    if hh > .025:
        c.add(ball((0, my + .02, mz), (w + .05, .07, hh + .045), bend=bend), k=.05)
        c.carve(ball((0, my - .10, mz), (w, .36, hh), bend=bend), None if h.name == "comic3d" else "#4a0b1c", k=.012)
        if h.name == "comic3d":   # dunkler Schlund mit scharfer Kante statt weicher Farbe
            z = Clay((-.55, -.85, -.95), (.55, .2, .15), .009, "#4a0b1c")
            z.add(ball((0, my + .07, mz), (w * 1.05, .05, hh * 1.05), bend=bend))
            h.linie(z.object("schlund", flach("#4a0b1c"), 0, 0, parent=k), .012)
    else:
        X = np.linspace(-w, w, 11)
        P = [np.array((x, my - .035 + x * x * .9, mz + bend * x * x)) for x in X]
        for a, b in zip(P, P[1:]):
            c.carve(roll(a, b, .024), None if h.name == "comic3d" else "#5a1420", k=.015)
        if h.name == "comic3d":   # Mund zu: ein klarer Tuschestrich
            wire([tuple(q) for q in P], .021, h.tusche_innen, k, taper=[.5] + [1] * 9 + [.5])
    h.teil(c, "kopf", k, falten=.03 if luft < .94 else 0)
    n = Clay((-.25, -.95, -.3), (.25, -.3, .2), .009, mix2(skin, "#f04a4a", .35))
    n.add(ball((0, -.56, -.07), (.095, .13, .085)))
    h.teil(n, "nase", k, matt=True)
    if hh > .025:
        z = Clay((-.5, -.8, -.85), (.5, .1, .1), .009, "#ffffff")
        z.add(ball((0, my + .06, mz), (w * .97, .12, hh * .97), bend=bend)).carve(block((0, -.3, mz + hh * .42 - 1 + bend * w * w * .4), (1, 1, 1), .01), k=.01)
        o = z.object("zahn", h.farbe("#ffffff"), 0, 0, parent=k)
        h.linie(o, .010)
        if hh > .08:
            z = Clay((-.5, -.8, -1.0), (.5, .1, .1), .009, "#ff6d86")
            z.add(ball((0, my + .10, mz - hh * .74), (w * .66, .16, hh * .42)))
            h.teil(z, "zunge", k, matt=True)
    er, ex, ey, ez = .195, .215, -.40, .17
    em = h.auge(f["iris"], m)
    for x, tilt in ((-1, m["tilt"]), (1, -m["tilt"])):
        p, g = (x * ex, ey, ez), m["gaze"]
        up = m["lid"][0 if x < 0 else 1] if isinstance(m["lid"], tuple) else m["lid"]
        if zu:
            up, tilt = .86, 0
        o = sphere(er, em, k, p, (-g[1], 0, g[0] - x * 3))
        h.linie(o, .016)
        if h.name == "comic3d" and not zu:   # gemaltes Glanzlicht
            sphere(er * .17, flach("#ffffff"), k, (p[0] + er * np.sin(np.radians(g[0])) * .9 - er * .13, p[1] - er * 1.0, p[2] + er * .2 + er * np.sin(np.radians(g[1]))), s=(1, .3, 1))
        lcol = mix2(skin, "#a8323c", .28)
        for wie, unten in ((up * .9, False), (0 if zu else m.get("low", 0), True)):
            if wie > .03:
                l = lid(er * 1.05, wie, h.latex if h.name == "ballon" else h.t, k, p, tilt=0 if unten else tilt, lower=unten, th=.02)
                colorize(l, lcol)
                h.linie(l, .012)
        a, b = m["brow"]
        z = ez + er + .02
        q = [(x * (ex + er * 1.0), ey - .06, z + a - .02), (x * ex, ey - .14, z + (a + b) / 2 + .03), (x * (ex - er * .72), ey - .16, z + b)]
        c = Clay((-.65, -.85, .1), (.65, -.1, .95), .011, mix2(f["hair"], "#1a1020", .25))
        c.add(roll(q[0], q[1], .032, .050), k=.03).add(roll(q[1], q[2], .050, .038), k=.03)
        h.teil(c, "braue", k, matt=True)
    H = Clay((-1.15, -1.1, -.95), (1.15, 1.0, 1.35), .0145, f["hair"])
    haare(H, f)
    h.teil(H, "haar", k)
    if f["frisur"] == "glatze":
        b = Clay((-.6, -.95, -.4), (.6, -.3, .1), .011, f["hair"])
        for x in (-1, 1):
            b.add(roll((x * .05, -.60, -.17), (x * .24, -.56, -.20), .065, .055), k=.02).add(roll((x * .24, -.56, -.20), (x * .36, -.48, -.14), .055, .02), k=.02)
        h.teil(b, "bart", k)
    return root


RUMPF, THIGH, SHIN, ARM, FORE = .84, .34, .34, .40, .38


def koerper(h, f):
    root = empty((0, 0, 0), (0, 0, TURN))
    c = Clay((-.85, -.6, -1.05), (.85, .6, .2), .0135, f["top"])
    c.add(ball((0, 0, -.30), (.40, .30, .30))).add(ball((0, 0, -.62), (.44, .34, .32)), k=.12)
    if f.get("top2"):
        for z in np.arange(-.8, 0, .2):
            c.paint(block((0, 0, z), (1, 1, .045), .005), f["top2"], .015)
    c.paint(block((0, 0, -.95), (1, 1, .22), .02), f["hose"], .02)
    c.add(roll((0, 0, -.1), (0, 0, .10), .13), f["skin"], k=.03)
    c.add(ring((0, -.02, -.04), .17, .06), f.get("top2") or mix2(f["top"], "#ffffff", .3), k=.02)
    h.teil(c, "koerper", root, naht=.035)
    if f.get("fliege"):
        c = Clay((-.3, -.5, -.3), (.3, -.1, .1), .008, f["fliege"])
        for x in (-1, 1):
            c.add(ball((x * .10, -.27, -.12), (.10, .05, .07)), k=.01)
        c.add(ball((0, -.29, -.12), .04), k=.01)
        h.teil(c, "fliege", root)


def wurst(h, f, name, ln, r, col, ende=None, prall=1.0):
    c = Clay((-.4, -.4, -ln - .35), (.4, .4, .3), .0115, col)
    if h.name == "ballon":
        c.add(roll((0, 0, 0), (0, 0, -ln / 2), r * .68, r * 1.12), k=.03).add(roll((0, 0, -ln / 2), (0, 0, -ln), r * 1.12, r * .68), k=.03)
    else:
        c.add(roll((0, 0, 0), (0, 0, -ln), r, r * .92))
    if ende:
        c.add(roll((0, 0, -ln + .05), (0, 0, -ln), r * 1.1, r * 1.1), ende, k=.01)
    h.teil(c, name, None)


def schuh(h, f):
    c = Clay((-.35, -.5, -SHIN - .28), (.45, .3, .25), .0115, f["hose"])
    c.add(roll((0, 0, 0), (0, 0, -SHIN + .05), .115, .10))
    z = -SHIN - .04
    c.add(ball((.07, -.10, z), (.20, .20, .115)), f["schuh"], k=.02).add(ball((.09, -.10, z - .085), (.225, .22, .045)), mix2(f["schuh"], "#ffffff", .7), k=.008)
    h.teil(c, "wade", None)


def hand(h, f, kind):
    z = -FORE - .10
    c = Clay((-.4, -.3, z - .42), (.4, .3, z + .22), .0095, f["skin"])
    c.add(ball((0, 0, z), (.115, .095, .115)))
    if kind == "faust":
        c.add(ball((0, -.03, z - .07), (.13, .11, .11)), k=.03)
        for i in range(4):
            c.add(ball((-.08 + i * .053, -.10, z - .10), .038), k=.01)
        c.add(roll((-.09, -.09, z - .02), (.05, -.13, z - .04), .04), k=.012)
    else:
        for i in range(4):
            kurz = kind == "zeigen" and i != 3   # Zeigefinger neben dem Daumen
            x = (i - 1.5) * .056
            c.add(roll((x, -.01, z - .05), (x * 1.55, -.02 - .06 * kurz, z - (.11 if kurz else .245)), .036, .036), k=.012)
        c.add(roll((.06, 0, z), (.18, -.03, z - .08), .040, .038), k=.02)
    h.teil(c, "hand", None)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--stil", choices=LEUTE, required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--figur", default="")
    a.add_argument("--stimmung", default=",".join(MOODS))
    a.add_argument("--scale", type=float, default=1)
    a.add_argument("--neu", action="store_true")
    a = a.parse_args()
    h = {"ballon": Ballon, "comic3d": Comic}[a.stil]()
    teile.ENGINE = h.ENGINE
    A = Atlas(a.out, a.scale, a.neu)
    h.szene()
    for n in (a.figur or ",".join(LEUTE[a.stil])).split(","):
        f = LEUTE[a.stil][n]

        def mach(name, box, bau):
            if A.todo(name):
                clear()
                h.neu()
                bau()
                A.shoot(name, box, (0, 0), 520)
        for mn in a.stimmung.split(","):
            for i in range(3):
                mach(f"{n}/{mn}{i}", h.box, lambda: kopf(h, f, mn, i))
        z, d = KZ + .17, .10
        mach(f"{n}/blink", (d - .45, z - .235, d + .45, z + .235), lambda: kopf(h, f, "ruhig", 0, True))
        mach(f"{n}/koerper", (-.9, -1.2, .9, .3), lambda: koerper(h, f))
        mach(f"{n}/oberarm", (-.5, -1, .5, .4), lambda: wurst(h, f, "arm", ARM, .115, f["top"]))
        mach(f"{n}/unterarm", (-.5, -1, .5, .4), lambda: wurst(h, f, "arm", FORE, .105, f["top"], f.get("top2") or mix2(f["top"], "#ffffff", .3)))
        mach(f"{n}/schenkel", (-.5, -1, .5, .4), lambda: wurst(h, f, "bein", THIGH, .135, f["hose"]))
        mach(f"{n}/wade", (-.5, -1, .6, .4), lambda: schuh(h, f))
        for k in ("offen", "faust", "zeigen"):
            mach(f"{n}/hand_{k}", (-.5, -1.1, .5, .1), lambda: hand(h, f, k))


if __name__ == "__main__":
    main()
