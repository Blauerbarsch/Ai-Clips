"""Kulissen ohne Figuren, 16:9 (12 x 6,75 Einheiten), Boden bei z = 0. Hochformat zeigt nur die Mitte (x von -1,9 bis 1,9),
deshalb steht dort das Wichtige und aussen nur Beiwerk. Die Wand bleibt durchsichtig, die Farbe kommt aus dem Szenenplan (bg)."""
import numpy as np

from bau import *  # noqa: F401,F403
from dinge import _sdf

W, H, Z0 = 12, 6.75, -1.5


def pflanze(S, x, s=1.0, y=.9):
    e = empty((x, y, 0), s=s)
    cyl(.24, .24, S("#d9703f"), e, (0, 0, .24), r2=.31, bev=.03)
    c = Clay((-1, -.9, 0), (1, .9, 1.9), .022, "#4c9a57")
    for i in range(11):
        a = i * 2.4
        h = .75 + .38 * (i % 3) / 2
        p = [np.array((np.cos(a) * r, np.sin(a) * r * .7, .45 + z * h)) for r, z in ((0, 0), (.14, .55), (.42, 1.0))]
        c.add(roll(p[0], p[1], .06, .09), k=.02).add(roll(p[1], p[2], .09, .02), k=.02)
    c.object("blatt", S(None, "stoff"), .01, 0, parent=e)


def bild(S, x, z, w=.55, h=.42):
    box((w + .07, .05, h + .07), S("#d9a441"), None, (x, 1.4, z), bev=.03)
    box((w, .05, h), S("#bfe6f2"), None, (x, 1.36, z), bev=.01)
    bm = bmesh.new()
    P = [(-w, -h), (w, -h), (w, -.1 * h), (w * .5, h * .3), (w * .1, -h * .2), (-w * .4, h * .55), (-w, -.2 * h)]
    bm.faces.new([bm.verts.new((px * .97, 0, pz * .97)) for px, pz in P])
    meshob("berge", bm, S("#5fae6b"), None, (x, 1.305, z), smooth=False)


def fenster(S, x, z, w=.8, h=.95):
    r = S("#f6eedc")
    box((w, .03, h), S("#a5dcf5", "licht"), None, (x, 1.45, z), bev=0)
    sphere(.17, S("#ffe14d", "licht"), None, (x + w * .4, 1.42, z + h * .45), s=(1, .1, 1))
    for dx, dz, a, b in ((-w, 0, .06, h + .06), (w, 0, .06, h + .06), (0, h, w + .06, .06), (0, -h, w + .14, .08), (0, 0, .04, h), (0, 0, w, .04)):
        box((a, .07, b), r, None, (x + dx, 1.36, z + dz), bev=.02)
    for s in (-1, 1):
        c = Clay((-.45, -.2, -1.35), (.45, .2, 1.15), .022, "#f08a6b")
        for i in range(5):
            c.add(roll((-.26 + i * .13, 0, 1.0), (-.26 + i * .13 + s * .03, 0, -1.15), .085, .10), k=.02)
        o = c.object("vorhang", S(None, "stoff"), .01, 0)
        o.location = (x + s * (w + .22), 1.2, z)
    wire([(x - w - .6, 1.15, z + h + .18), (x + w + .6, 1.15, z + h + .18)], .035, S("#8a5a3a"))


def regalbrett(S, x, z, w=1.0):
    box((w, .24, .05), S("#c98a4e"), None, (x, 1.25, z), bev=.02)
    for i, (dx, c, h) in enumerate(((-.7, "#e4572e", .16), (-.38, "#f3e6c8", .13), (-.02, "#7cc36a", .2), (.35, "#e8a0bf", .15), (.7, "#f2c14a", .18))):
        cyl(.12, h, S(c, "glanz"), None, (x + dx * w, 1.2, z + .05 + h), bev=.03)
        if i % 2 == 0:
            cyl(.125, .025, S("#8a5a3a"), None, (x + dx * w, 1.2, z + .07 + 2 * h), bev=.01)


def buecher(S, x, z, n=9, y=1.2, seed=1):
    rng = np.random.default_rng(seed)
    cols = ["#e4572e", "#2f8f8a", "#f2c14a", "#7c5cd6", "#e8a0bf", "#4aa3df", "#f3e6c8"]
    for i in range(n):
        h, w = rng.uniform(.2, .3), rng.uniform(.045, .07)
        box((w, .15, h), S(cols[int(rng.integers(7))]), None, (x, y, z + h), (0, 0, 0), bev=.012, seg=2)
        x += 2 * w + .008


def buecherregal(S, x, h=4):
    box((.95, .3, h / 2 * .82), S("#7d5236"), None, (x, 1.35, h / 2 * .82), bev=.03)
    for i in range(4):
        z = .16 + i * .79
        box((.86, .1, .33), S("#4a2f20"), None, (x, 1.03, z + .33), bev=.02)
        buecher(S, x - .80, z + .02, 10 if i % 2 else 12, .98, i + 3)


def kuehlschrank(S, x):
    m = S("#8fd3c4", "glanz")
    box((.72, .5, .95), m, None, (x, 1.0, .98), bev=.12)
    box((.72, .5, .62), m, None, (x, 1.0, 2.58), bev=.12)
    for z, h in ((1.45, .28), (2.40, .22)):
        wire([(x - .52, .42, z - h), (x - .52, .36, z - h + .06), (x - .52, .36, z + h - .06), (x - .52, .42, z + h)], .04, S("#e9ecef", "metall"))
    for dx, dz, c in ((.1, 2.8, "#ffe14d"), (.38, 2.62, "#ff8a80"), (.2, 1.5, "#ffffff")):
        box((.12, .012, .13), S(c), None, (x + dx, .485, dz), (0, 6 - dx * 30, 0), bev=.004)


def herd(S, x):
    w = S("#f3efe6", "glanz")
    box((.85, .5, .85), w, None, (x, 1.0, .85), bev=.05)
    box((.95, .56, .06), S("#c98a4e"), None, (x, 1.0, 1.75), bev=.03)
    box((.55, .03, .36), S("#2c3440", "glanz"), None, (x, .49, .75), bev=.03)
    for i in range(4):
        cyl(.06, .03, S("#e4572e", "glanz"), None, (x - .45 + i * .3, .47, 1.42), (90, 0, 0), bev=.01)
    cyl(.32, .20, S("#e4572e", "glanz"), None, (x - .3, .95, 2.02), bev=.04)
    sphere(.33, S("#e4572e", "glanz"), None, (x - .3, .95, 2.2), s=(1, 1, .3))
    sphere(.06, S("#2c3440"), None, (x - .3, .95, 2.36))
    cyl(.14, .22, S("#9be6f0", "glanz"), None, (x + .45, .95, 2.04), bev=.03)


def tuer(S, x, c="#b5683f"):
    box((1.02, .08, 2.12), S("#f3e6d0"), None, (x, 1.42, 2.1), bev=.04)
    box((.86, .10, 1.98), S(c), None, (x, 1.33, 1.98), bev=.03)
    for z, h in ((3.05, .55), (1.25, .75)):
        box((.60, .05, h), S(mix2(c, "#ffffff", .18)), None, (x, 1.25, z), bev=.05)
    sphere(.09, S("#ffd15a", "metall"), None, (x + .68, 1.14, 1.95))


def schreibtisch(S, x):
    box((1.45, .55, .07), S("#d49a60"), None, (x, .8, 1.75), bev=.03)
    for s in (-1, 1):
        box((.30, .48, .85), S("#b97a4c"), None, (x + s * 1.05, .8, .85), bev=.03)
        for z in (.5, 1.2):
            box((.22, .03, .24), S("#c98d56"), None, (x + s * 1.05, .31, z), bev=.02)
            sphere(.04, S("#f3e6c8"), None, (x + s * 1.05, .26, z))
    box((.62, .06, .42), S("#39434f", "glanz"), None, (x, .85, 2.62), bev=.05)
    box((.55, .02, .35), S("#7fd4ff", "licht"), None, (x, .78, 2.62), bev=.01)
    cyl(.07, .2, S("#39434f"), None, (x, .9, 2.0))
    cyl(.12, .14, S("#ff8a5c", "glanz"), None, (x + .95, .6, 1.96), bev=.02)
    for i in range(6):
        box((.30, .22, .02), S("#fbf7ee" if i % 2 else "#e9e2d2"), None, (x - .95, .6, 1.84 + i * .042), (0, 0, i * 9 - 20), bev=.005)


def whiteboard(S, x, z):
    box((1.25, .05, .82), S("#c9d2da", "metall"), None, (x, 1.42, z), bev=.03)
    box((1.17, .03, .74), S("#fbfcfd", "glanz"), None, (x, 1.36, z), bev=.01)
    wire([(x - .9, 1.30, z - .45), (x - .4, 1.30, z - .1), (x - .05, 1.30, z - .25), (x + .45, 1.30, z + .3), (x + .9, 1.30, z + .45)], .035, S("#e5392f"))
    for i, h in enumerate((.2, .36, .5)):
        box((.10, .012, h / 2), S(["#4aa3df", "#58b868", "#f2c14a"][i]), None, (x + .1 + i * .27, 1.31, z - .6 + h / 2), bev=.004)


def uhr(S, x, z):
    cyl(.40, .06, S("#e4572e", "glanz"), None, (x, 1.4, z), (90, 0, 0), bev=.03)
    cyl(.33, .06, S("#fffaf0"), None, (x, 1.36, z), (90, 0, 0), bev=.01)
    wire([(x, 1.27, z), (x, 1.27, z + .24)], .022, S("#2b2430"))
    wire([(x, 1.27, z), (x + .15, 1.27, z - .08)], .03, S("#2b2430"))


def sofa(S, x):
    P = [block((0, .25, .55), (1.45, .62, .42), .2), block((0, .75, 1.25), (1.45, .28, .72), .24)] + [block((s * 1.55, .2, .80), (.28, .68, .62), .24) for s in (-1, 1)]
    c = Clay((-2, -.7, 0), (2, 1.2, 2.1), .028, "#d1665a")
    for q in P:
        c.add(q, k=.03)
    for s in (-1, 1):
        c.add(block((s * .66, .05, 1.02), (.62, .55, .17), .14), "#dd7a6c", k=.01)
    o = c.object("sofa", S(None, "stoff"), .008, 0)
    o.location = (x, .55, 0)
    for s, col in ((-1, "#f2c14a"), (1, "#2f8f8a")):
        q = _sdf(S, col, [block((0, 0, 0), (.32, .12, .32), .1)], .5, .02, art="stoff")
        q.location, q.rotation_euler = (x + s * 1.05, .55, 1.62), np.radians((-14, s * 12, 0))


def lampe(S, x):
    cyl(.28, .05, S("#4a4a55"), None, (x, 1.0, .05))
    cyl(.035, 1.5, S("#4a4a55"), None, (x, 1.0, 1.5), bev=0)
    cyl(.55, .34, S("#ffe6a0", "licht"), None, (x, 1.0, 3.15), r2=.34, bev=.02)


def haus(S, x, c, d, s=1.0):
    e = empty((x, 1.4, 0), s=s)
    box((1.05, .5, 1.1), S(c), e, (0, 0, 1.1), bev=.03)
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-1.3, -.7, 0), (1.3, -.7, 0), (0, -.7, 1.15), (-1.3, .7, 0), (1.3, .7, 0), (0, .7, 1.15))]
    for f in ((0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)):
        bm.faces.new([v[i] for i in f])
    o = meshob("dach", bm, S(d), e, (0, 0, 2.16), smooth=False)
    q = o.modifiers.new("b", "BEVEL")
    q.width, q.segments = .06, 3
    for dx in (-.52, .52):
        box((.27, .04, .30), S("#f6eedc"), e, (dx, -.52, 1.55), bev=.02)
        box((.21, .04, .24), S("#ffe9a8", "licht"), e, (dx, -.55, 1.55), bev=.01)
    box((.26, .05, .48), S("#6d4630"), e, (0, -.52, .48), bev=.03)
    sphere(.04, S("#ffd15a"), e, (.15, -.6, .46))
    box((.14, .14, .4), S("#a5553f"), e, (.6, .1, 3.0), bev=.02)


def baum(S, x, s=1.0):
    e = empty((x, .9, 0), s=s)
    cyl(.15, .7, S("#8a5a3a"), e, (0, 0, .7), r2=.11)
    c = Clay((-1.1, -.9, 1), (1.1, .9, 3.4), .03, "#5bb368")
    for p, r in (((0, 0, 2.2), .72), ((-.5, 0, 1.85), .46), ((.5, .05, 1.95), .50), ((.15, 0, 2.75), .46)):
        c.add(ball(p, r), k=.06)
    c.object("krone", S(None, "stoff"), .05, .04, .22, parent=e)


def wolke(S, x, z, s=1.0):
    q = _sdf(S, "#ffffff", [ball((-.4, 0, 0), (.32, .2, .22)), ball((0, 0, .12), (.40, .24, .32)), ball((.42, 0, 0), (.34, .2, .24)), ball((0, 0, -.08), (.6, .2, .16))], .95, .03, .05, "stoff")
    q.location, q.scale = (x, 1.5, z), (s,) * 3


def girlande(S, x0, x1, z, sag=.5):
    n = max(6, int((x1 - x0) / .42))
    f = lambda u: z - sag * 4 * u * (1 - u)   # noqa: E731
    wire([(x0 + (x1 - x0) * i / 24, 1.2, f(i / 24)) for i in range(25)], .02, S("#fffaf0"))
    cols = ["#ff5a5f", "#ffd15a", "#58b868", "#4aa3df", "#ff8fc0"]
    for i in range(n):
        u = (i + .5) / n
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(p) for p in ((-.16, 0, 0), (.16, 0, 0), (0, 0, -.36))])
        o = meshob("wimpel", bm, S(cols[i % 5], "stoff"), None, (x0 + (x1 - x0) * u, 1.16, f(u)), (0, (u - .5) * -40 * sag, 0), smooth=False)
        q = o.modifiers.new("s", "SOLIDIFY")
        q.thickness = .02


def ballon(S, x, z, c):
    _sdf(S, c, [ball((0, 0, 0), (.36, .36, .44)), roll((0, 0, -.40), (0, 0, -.47), .05, .07)], .6, .022, art="glanz").location = (x, 1.0, z)
    wire([(x, 1, z - .48), (x + .05, 1, z - .9), (x - .05, 1, z - 1.3), (x + .02, 1, z - 1.8)], .012, S("#fffaf0"))


def boden(S, c, d=None):
    box((9, 2.2, .08), S(c), None, (0, -.6, -.08), bev=0)
    if d:
        box((9, .05, .14), S(d), None, (0, 1.52, .14), bev=.02)


def kitchen(S):
    boden(S, "#d9b98c", "#fbf3e3")
    kuehlschrank(S, 1.15)
    herd(S, -.75)
    regalbrett(S, -.7, 3.55, 1.0)
    fenster(S, -3.6, 2.9)
    pflanze(S, 2.65, 1.2)
    box((1.5, .5, .85), S("#f3efe6", "glanz"), None, (-3.4, 1.0, .85), bev=.05)
    box((1.6, .56, .06), S("#c98a4e"), None, (-3.4, 1.0, 1.75), bev=.03)
    regalbrett(S, 4.4, 3.2, 1.1)
    herd(S, 4.5)


def office(S):
    boden(S, "#a9b7c4", "#fbf3e3")
    schreibtisch(S, .15)
    whiteboard(S, -.35, 4.05)
    uhr(S, 1.45, 4.15)
    pflanze(S, -1.75, 1.25)
    buecherregal(S, 3.3)
    fenster(S, -4.0, 2.9)
    pflanze(S, 5.0, 1.3)


def meeting(S):
    boden(S, "#a9b7c4", "#fbf3e3")
    whiteboard(S, 0, 3.6)
    uhr(S, 1.55, 4.45)
    pflanze(S, -1.7, 1.2)
    pflanze(S, 1.75, 1.2)
    fenster(S, -3.9, 2.9)
    fenster(S, 3.9, 2.9)


def door(S):
    boden(S, "#c9a27a", "#fbf3e3")
    tuer(S, .3)
    bild(S, -1.4, 3.2, .42, .5)
    pflanze(S, 1.75, 1.15)
    tuer(S, -3.6, "#2f8f8a")
    tuer(S, 4.2, "#d9a441")


def home(S):
    boden(S, "#c9a27a", "#fbf3e3")
    sofa(S, -.1)
    bild(S, -.95, 3.55)
    bild(S, .75, 3.8, .42, .32)
    lampe(S, 1.75)
    pflanze(S, -2.6, 1.3)
    fenster(S, -4.3, 2.9)
    buecherregal(S, 3.6)
    pflanze(S, 5.1, 1.2)


def outside(S):
    box((9, 2.6, .08), S("#8fce74", "stoff"), None, (0, -.4, -.08), bev=0)
    haus(S, -1.05, "#f0a07a", "#8a3f4a", 1.12)
    haus(S, 1.45, "#b9a3e0", "#4d5f9a", 1.0)
    haus(S, -4.4, "#8fd3c4", "#3d6b52", 1.1)
    haus(S, 4.9, "#f7d06a", "#a5553f", 1.15)
    baum(S, .28, .85)
    baum(S, -2.75, 1.15)
    baum(S, 3.1, 1.2)
    for x, z, s in ((-1.1, 4.65, .8), (1.2, 4.5, .62), (-3.8, 4.5, 1), (3.6, 4.65, .9)):
        wolke(S, x, z, s)
    sphere(.42, S("#ffe14d", "licht"), None, (.35, 1.6, 4.75))
    for i in range(27):
        x = -5.85 + i * .45
        box((.13, .05, .55), S("#fffaf0"), None, (x, -.1, .5), bev=.05)
    box((9, .04, .06), S("#f3e9d8"), None, (0, 0, .7), bev=.01)


def party(S):
    boden(S, "#d9a0c0", "#fbf3e3")
    girlande(S, -2.1, 2.1, 4.7, .45)
    girlande(S, -6.2, -2.1, 4.7, .5)
    girlande(S, 2.1, 6.2, 4.7, .5)
    for x, z, c in ((-1.55, 3.0, "#ff5a5f"), (-1.05, 3.45, "#ffd15a"), (1.6, 3.1, "#4aa3df"), (1.1, 3.6, "#ff8fc0"), (-3.6, 3.2, "#58b868"), (-3.1, 2.7, "#7c5cd6"), (3.6, 3.2, "#ff8a5c"), (4.2, 2.8, "#58b868")):
        ballon(S, x, z, c)
    box((1.4, .5, .06), S("#fffaf0", "stoff"), None, (0, .9, 1.5), bev=.03)
    box((1.35, .46, .72), S("#ff8fc0", "stoff"), None, (0, .9, .72), bev=.04)
    for r, z, c in ((.5, 1.78, "#fff3df"), (.36, 2.16, "#f7a3b5"), (.22, 2.5, "#fff3df")):
        cyl(r, .2, S(c), None, (0, .9, z), bev=.05)
    pflanze(S, 5.2, 1.3)
    pflanze(S, -5.2, 1.3)


RAEUME = {"kitchen": kitchen, "office": office, "meeting": meeting, "door": door, "home": home, "outside": outside, "party": party}
FARBE = {"kitchen": "#4aa3c7", "outside": "#8fd3f5"}


def fang(S):
    """Durchsichtige Wand, die nur Schatten auffaengt."""
    o = box((9, .02, 6), S("#ffffff"), None, (0, 1.6, 4), bev=0)
    o.is_shadow_catcher = True
