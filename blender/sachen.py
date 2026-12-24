"""Sprechende Sachen aus der Kueche: Gegenstand mit Gesicht, dazu Handschuhe und ein Tisch.
Aufruf: python sachen.py --out ../cartoon/public/sachen [--figur toaster] [--scale .4]"""
import argparse

from bau import *  # noqa: F401,F403
from stimmung import MOODS
from teile import Atlas, clear, studio

# je Mund drei Stufen (halbe Breite, halbe Hoehe, Biegung), Biegung > 0 lacht
MUND = {
    "ruhig":   ((.13, .012, .9), (.13, .055, .7), (.14, .10, .4)),
    "froh":    ((.18, .045, 1.5), (.18, .075, 1.3), (.18, .115, 1.0)),
    "lacht":   ((.20, .11, 1.3), (.20, .13, 1.2), (.21, .15, 1.1)),
    "wuetend": ((.14, .03, -1.6), (.15, .07, -1.4), (.16, .115, -1.0)),
    "tobt":    ((.19, .10, -.9), (.19, .13, -.8), (.20, .16, -.6)),
    "ernst":   ((.12, .010, -.3), (.12, .05, -.2), (.13, .09, 0)),
    "angst":   ((.16, .04, -1.8), (.16, .07, -1.5), (.16, .11, -1.1)),
    "traurig": ((.13, .012, -2.4), (.13, .05, -2.1), (.14, .09, -1.6)),
    "schock":  ((.09, .10, 0), (.10, .13, 0), (.12, .16, 0)),
}


def mund(p, loc, w, h, bend, lip, cv=0):
    """Mund auf gewoelbter Flaeche: y waechst mit cv * x^2."""
    e = empty(loc, (0, 0, 0), p)
    t = np.linspace(0, 2 * np.pi, 56, endpoint=False)
    y = lambda x: cv * x * x   # noqa: E731
    if h < .02:
        X = np.linspace(-w, w, 15)
        wire([(x, y(x) - .006, bend * x * x) for x in X], .02, mat("strich", "#3a0a10", .5), e, taper=[.5 + .5 * np.sin(np.pi * i / 14) for i in range(15)])
        return
    X, Z = w * np.cos(t), h * np.sin(t) * (1 - .25 * np.cos(t) ** 2) + bend * (w * np.cos(t)) ** 2
    wire([(x, y(x), z) for x, z in zip(X, Z)], .02, lip, e, cyc=True)
    lim = lambda x: h * np.sqrt(max(0, 1 - (x / w) ** 2)) * (1 - .25 * (x / w) ** 2)   # noqa: E731

    def strip(z0, z1, wf, dy, m):
        bm, n, a, b = bmesh.new(), 33, [], []
        for x in np.linspace(-w * wf, w * wf, n):
            q = lim(x)
            a.append(bm.verts.new((x, y(x) + dy, min(z1 * h, q) + bend * x * x)))
            b.append(bm.verts.new((x, y(x) + dy, max(min(z0 * h, q), -q) + bend * x * x)))
        for i in range(n - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        meshob("streifen", bm, m, e, smooth=False)
    strip(-1, 1, .999, .0, mat("hoehle", "#3a0a10", .7))
    if h > .05:
        strip(.42, 1, .94, -.006, mat("zahn", "#fffaf0", .25, coat=.5))
        sphere(1, mat("zunge", "#e8607a", .4, coat=.4, sss=.2), e, (0, y(0) - .001, -h * .60), s=(w * .52, .012, h * .34))


def gesicht(p, f, m, stufe, zu=False):
    r, s, (ey, ez), cv = f["r"] * GROSS, f["s"] * GROSS, f["auge"], f.get("cv", 0)
    em = eyemat(f["iris"], pup={"klein": .975, "gross": .92}.get(m.get("pup"), .95), ir=.86)
    lm = mat("lid", f["lid"], .3, coat=.6)
    yy = ey + cv * s * s
    for x, tilt in ((-1, m["tilt"]), (1, -m["tilt"])):
        q = (x * s, yy, ez)
        up = m["lid"][0 if x < 0 else 1] if isinstance(m["lid"], tuple) else m["lid"]
        if zu:
            up, tilt = .86, 0
        sphere(r, em, p, q, (-m["gaze"][1], 0, m["gaze"][0] - x * 4))
        lid(r * 1.05, up * .85, lm, p, q, tilt=tilt, th=.016)
        if m.get("low") and not zu:
            lid(r * 1.05, m["low"], lm, p, q, lower=True, th=.015)
        a, b = m["brow"]
        z = ez + r + .02
        wire([(x * (s + r * 1.05), yy - .07, z + a * .9 - .03), (x * (s + r * .4), yy - .12, z + a * .9 + .02), (x * (s - r * .3), yy - .13, z + b * .9 + .02), (x * (s - r * .85), yy - .12, z + b * .9)],
             .028, mat("braue", f.get("braue", "#1d1512"), .8), p, taper=[.5, 1.1, 1.15, .7])
    w, h, bend = MUND[m["mund"]][stufe]
    mund(p, (0, f["mund"][0] - .012, f["mund"][1]), w * f.get("mw", 1) * 1.22, h * f.get("mw", 1) * 1.22, bend * .85, mat("lippe", f["lippe"], .35, coat=.8), cv)


def _blech(half, r, m, p, loc):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.scale(bm, vec=half, verts=bm.verts)
    E = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).normalized().y) > .9 and e.verts[0].co.z > 0]
    bmesh.ops.bevel(bm, geom=E, offset=r, segments=16, profile=.5, affect="EDGES")
    o = meshob("blech", bm, m, p, loc)
    q = o.modifiers.new("b", "BEVEL")
    q.width, q.segments, q.limit_method, q.angle_limit = .05, 6, "ANGLE", np.radians(40)
    o.modifiers.new("w", "WEIGHTED_NORMAL")


CHROM = dict(color="#e9ecef", rough=.14, metal=1)


def toaster(p):
    red, chrom = mat("rot", "#d8231f", .22, coat=1), mat("chrom", **CHROM)
    _blech((.56, .27, .43), .24, red, p, (0, 0, .52))
    box((.58, .29, .045), chrom, p, (0, 0, .09), bev=.02)
    blk = mat("schwarz", "#1b1a1d", .45, coat=.3)
    for x in (-1, 1):
        cyl(.05, .03, blk, p, (x * .42, 0, .03), bev=.01)
    box((.40, .2, .012), chrom, p, (0, 0, .946), bev=.008)
    box((.035, .05, .03), blk, p, (.60, -.05, .62), bev=.012)
    k = mat("krume", None, .9, noise=(38, 8), bump=.6, vary=(22, .16), sss=.1)
    for loc, R in (((-.06, -.09, 1.20), (4, -9, 6)), ((.05, .11, 1.08), (0, 4, 0))):
        c = Clay((-.4, -.12, -.4), (.4, .12, .42), .0095, "#b8692a")
        c.add(block((0, 0, -.05), (.27, .038, .27), .03)).add(ball((-.13, 0, .20), (.19, .045, .13)), k=.03).add(ball((.13, 0, .20), (.19, .045, .13)), k=.03)
        for y in (-1, 1):
            c.paint(block((0, y * .06, -.04), (.225, .035, .225), .03), "#eebf74", .04)
            for x in (-.12, .12):
                c.paint(ball((x, y * .05, .18), (.14, .03, .09)), "#eebf74", .04)
        o = c.object("toast", k, .004, 0, parent=p)
        o.location, o.rotation_euler = loc, np.radians(R)


def milch(p):
    w, h = .36, 1.02
    weiss, blau = mat("karton", "#f7f9fb", .42, coat=.25), mat("blau", "#2a7de1", .42, coat=.25)
    box((w, w, h / 2), weiss, p, (0, 0, h / 2), bev=.014)
    box((w + .002, w + .002, .16), blau, p, (0, 0, .17), bev=.014)
    c = Clay((-.3, -.03, -.3), (.3, .03, .3), .006, "#ffffff")     # Milchtropfen statt Schrift, passt in jede Sprache
    c.add(ball((0, 0, -.03), (.075, .02, .075))).add(roll((0, 0, 0), (0, 0, .11), .05, .008), k=.03)
    c.object("tropfen", mat("weiss", "#ffffff", .3, coat=.6), 0, 0, parent=p).location = (0, -w - .004, .16)
    bm = bmesh.new()
    v = [bm.verts.new(q) for q in ((-w, -w, h), (w, -w, h), (w, w, h), (-w, w, h), (-w, -.012, h + .30), (w, -.012, h + .30), (w, .012, h + .30), (-w, .012, h + .30))]
    for f in ((0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7)):
        bm.faces.new([v[i] for i in f])
    meshob("giebel", bm, blau, p, smooth=False)
    box((w, .016, .065), blau, p, (0, 0, h + .355), bev=.006)
    cyl(.085, .035, mat("deckel", "#ffd23f", .35, coat=.5), p, (0, -.20, h + .175), (45, 0, 0), bev=.012)


def kanne(p):
    c = Clay((-1.05, -.7, 0), (1.05, .7, 1.45), .014, "#f2b83a")
    c.add(ball((0, 0, .56), (.60, .56, .52))).add(tube((0, 0, .07), .36, .06, .03), k=.03)
    c.add(roll((.45, 0, .45), (.76, 0, .78), .13, .075), k=.06).add(roll((.76, 0, .78), (.86, 0, .92), .075, .07), k=.03)
    c.paint(block((0, 0, .07), (1, 1, .075), .01), "#fff3df", .015)
    c.object("kanne", mat("glasur", None, .16, coat=1), 0, 0, parent=p)
    g = mat("glasur2", "#fff3df", .16, coat=1)
    t = np.linspace(1.75, 4.55, 16)
    wire([(-.60 + np.cos(a) * .27, 0, .60 + np.sin(a) * .30) for a in t], .055, g, p)
    sphere(.36, g, p, (0, 0, 1.0), s=(1, 1, .34))
    sphere(.085, mat("knauf", "#d8433f", .16, coat=1), p, (0, 0, 1.17))


def wecker(p):
    tk, chrom = mat("tuerkis", "#1fa79a", .22, coat=1), mat("messing", "#e8b64a", .2, metal=.9)
    cyl(.60, .20, tk, p, (0, 0, .72), (90, 0, 0), bev=.07)
    cyl(.52, .02, mat("blatt", "#fff8ea", .5, coat=.4), p, (0, -.20, .72), (90, 0, 0), bev=.005)
    t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    wire([(np.cos(a) * .53, -.205, .72 + np.sin(a) * .53) for a in t], .035, chrom, p, cyc=True)
    for i in range(12):
        a = i * np.pi / 6
        box((.012, .008, .034), blk_(), p, (np.sin(a) * .45, -.225, .72 + np.cos(a) * .45), (0, np.degrees(a), 0), bev=.003)
    for x in (-1, 1):
        e = empty((x * .34, 0, 1.30), (0, x * 28, 0), p)
        sphere(.24, chrom, e, s=(1, 1, .72))
        wire([(x * .40, 0, .25), (x * .50, 0, .03)], .05, chrom, p)
    wire([(0, 0, 1.30), (0, 0, 1.52)], .025, chrom, p)
    sphere(.06, chrom, p, (0, 0, 1.52))


def blk_():
    return mat("schwarz", "#1b1a1d", .45, coat=.3)


def kaktus(p):
    topf = mat("topf", "#d9703f", .7, noise=(50, 4), bump=.12)
    cyl(.34, .20, topf, p, (0, 0, .20), r2=.42, bev=.02)
    cyl(.46, .06, topf, p, (0, 0, .40), bev=.03)
    c = Clay((-1.0, -.65, .3), (1.0, .65, 1.75), .014, "#4fa85e")
    c.add(roll((0, 0, .45), (0, 0, 1.16), .42, .40))
    for s, z in ((-1, .72), (1, .92)):
        c.add(roll((s * .36, .05, z), (s * .64, .05, z + .04), .125, .13), k=.04).add(roll((s * .64, .05, z + .04), (s * .67, .05, z + .34), .13, .12), k=.03)
    c.object("kaktus", mat("haut", None, .5, coat=.3, noise=(30, 3), bump=.08), .004, 0, parent=p)
    st, rng = mat("stachel", "#fff3cf", .6), np.random.default_rng(3)
    for i in range(70):
        a, z = rng.uniform(0, 6.28), rng.uniform(.6, 1.5)
        rr = .41 if z < 1.16 else np.sqrt(max(.01, .40 ** 2 - (z - 1.16) ** 2))
        d = np.array((np.cos(a), np.sin(a), 0 if z < 1.16 else (z - 1.16) / .4))
        q = np.array((np.cos(a) * rr, np.sin(a) * rr, z))
        if d[1] < -.45 and z < 1.38:
            continue
        wire([q, q + d / np.linalg.norm(d) * .075], .006, st, p, taper=[1, .2])
    for i in range(6):
        a = i * np.pi / 3
        sphere(.10, mat("bluete", "#ff5f9e", .5, sss=.2), p, (np.cos(a) * .10, np.sin(a) * .10 - .02, 1.60), s=(1, 1, .6))
    sphere(.07, mat("mitte", "#ffd23f", .6), p, (0, -.02, 1.66))


def senf(p):
    c = Clay((-.6, -.6, 0), (.6, .6, 1.3), .013, "#f7c62f")
    c.add(roll((0, 0, .34), (0, 0, .84), .40, .37)).add(tube((0, 0, .22), .40, .20, .08), k=.05)
    c.object("flasche", mat("plastik", None, .3, coat=.7, sss=.1), 0, 0, parent=p)
    g = mat("kappe", "#d8433f", .3, coat=.7)
    cyl(.24, .07, g, p, (0, 0, 1.24), bev=.02)
    cyl(.17, .17, g, p, (0, 0, 1.45), r2=.035, bev=.015)


FIGUREN = {
    "toaster": dict(bau=toaster, r=.155, s=.165, auge=(-.265, .66), mund=(-.275, .33), iris="#3f86c4", lid="#b81a18", lippe="#8f1212", schulter=(.54, .46)),
    "milch": dict(bau=milch, r=.140, s=.148, auge=(-.355, .82), mund=(-.36, .53), iris="#5b9a3c", lid="#cfe0f5", lippe="#2a5fa8", braue="#1b4f96", schulter=(.36, .50), mw=.95),
    "kanne": dict(bau=kanne, r=.150, s=.165, auge=(-.50, .74), mund=(-.555, .44), cv=.55, iris="#7a4a22", lid="#d99a1f", lippe="#a8431f", schulter=(.52, .42)),
    "wecker": dict(bau=wecker, r=.145, s=.155, auge=(-.20, .84), mund=(-.225, .52), iris="#7c5cd6", lid="#bfe6df", lippe="#12776d", schulter=(.56, .62)),
    "kaktus": dict(bau=kaktus, r=.140, s=.150, auge=(-.385, 1.12), mund=(-.41, .83), cv=1.0, iris="#c9801f", lid="#3f8f4c", lippe="#2c6b38", schulter=(.64, .95), mw=.85),
    "senf": dict(bau=senf, r=.135, s=.145, auge=(-.355, .84), mund=(-.395, .54), cv=1.1, iris="#2f8f8a", lid="#e0a81a", lippe="#a86a12", schulter=(.38, .56), mw=.85),
}
TURN = 14
GROSS = 1.16   # Augen etwas groesser, damit die Mimik auf dem Handy wirkt


def bauen(n, m, stufe, zu=False):
    root = empty((0, 0, 0), (0, 0, TURN))
    FIGUREN[n]["bau"](root)
    gesicht(root, FIGUREN[n], m, stufe, zu)


def handschuh(kind):
    """Weisser Handschuh, haengt nach unten, Nullpunkt = Handgelenk."""
    c = Clay((-.3, -.25, -.45), (.3, .25, .12), .0075, "#fbf7ee")
    c.add(ball((0, 0, -.10), (.105, .085, .11))).add(ring((0, 0, -.005), .062, .03), k=.01)
    if kind == "faust":
        c.add(ball((0, -.03, -.15), (.12, .10, .10)), k=.03).add(roll((-.08, -.08, -.11), (.04, -.11, -.13), .036), k=.015)
    else:
        for i in (-1, 0, 1):
            kurz = kind == "zeigen" and i != 1
            c.add(roll((i * .055, -.01, -.15), (i * .082, -.02 - .05 * kurz, -(.20 if kurz else .31)), .040, .042), k=.014)
        c.add(roll((.05, 0, -.10), (.155, -.03, -.17), .038, .038), k=.02)
    c.object("hand", mat("handschuh", None, .6, sss=.08), 0, 0)


def tisch(S):
    """Tischplatte leicht zur Kamera gekippt, damit die Sachen sichtbar darauf stehen. Oberkante hinten bei z = .55."""
    holz = mat("holz", "#c98a4e", .42, coat=.35)
    N, L = holz.node_tree.nodes, holz.node_tree.links
    co, mp, nz, cr = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeValToRGB")
    mp.inputs["Scale"].default_value = (.35, 4, 4)
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Distortion"].default_value = 2.4, 9, .7
    L.new(co.outputs["Object"], mp.inputs[0])
    L.new(mp.outputs[0], nz.inputs["Vector"])
    e = cr.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = .3, (*rgb("#9a5f2e"), 1), .7, (*rgb("#dfa968"), 1)
    L.new(nz.outputs[0], cr.inputs[0])
    L.new(cr.outputs[0], N["Principled BSDF"].inputs["Base Color"])
    box((8, 1.45, .06), holz, None, (0, 0, -.08), (24, 0, 0), bev=.03)
    box((8, .06, .11), holz, None, (0, -1.36, -.74), bev=.03)
    box((8, .05, 1.2), mat("front", "#f4ede0", .6), None, (0, -1.1, -2.0), bev=.02)


THEKEN = {"none": tisch}


def stoff():
    import puppen
    return puppen.stoff()


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--figur", default=",".join(FIGUREN))
    a.add_argument("--stimmung", default=",".join(MOODS))
    a.add_argument("--scale", type=float, default=1)
    a.add_argument("--neu", action="store_true")
    a = a.parse_args()
    A = Atlas(a.out, a.scale, a.neu)
    studio(power=.75)
    BOX = (-1.1, -.05, 1.15, 1.95)
    for h in ("offen", "faust", "zeigen"):
        if A.todo("hand/" + h):
            clear()
            handschuh(h)
            A.shoot("hand/" + h, (-.35, -.5, .35, .15), (0, 0), 560)
    for n in a.figur.split(","):
        f = FIGUREN[n]
        for mn in a.stimmung.split(","):
            for i in range(3):
                if A.todo(f"{n}/{mn}{i}"):
                    clear()
                    bauen(n, MOODS[mn], i)
                    A.shoot(f"{n}/{mn}{i}", BOX, (0, 0), 560)
        if A.todo(f"{n}/blink"):
            clear()
            bauen(n, MOODS["ruhig"], 0, True)
            (_, ez), r, s = f["auge"], f["r"] * GROSS, f["s"] * GROSS
            dx = -f["auge"][0] * np.sin(np.radians(TURN))
            A.shoot(f"{n}/blink", (dx - s - r * 1.12, ez - r * 1.15, dx + s + r * 1.12, ez + r * 1.12), (0, 0), 560)


if __name__ == "__main__":
    main()
