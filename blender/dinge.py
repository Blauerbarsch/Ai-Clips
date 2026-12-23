"""Die Gegenstaende des Szenenplans (ITEMS in rvf/cartoon_plan.py), etwa 1 Einheit gross, Mitte = Nullpunkt.
S(farbe, art) liefert das Material des Stils, art: matt | glanz | metall | stoff | licht."""
import numpy as np

from bau import *  # noqa: F401,F403


def _sdf(S, color, parts, box=.75, voxel=.013, k=.03, art="matt", loc=(0, 0, 0), R=(0, 0, 0), parent=None, carve=(), paint=()):
    c = Clay((-box,) * 3, (box,) * 3, voxel, color)
    for q in parts:
        c.add(q, k=k)
    for q, col in carve:
        c.carve(q, col, k=.015)
    for q, col in paint:
        c.paint(q, col, .02)
    o = c.object("ding", S(None, art), 0, 0, parent=parent)
    o.location, o.rotation_euler = loc, np.radians(R)
    return o


def _herz(S, col, side=0):
    P = [ball((x * .23, 0, .14), (.27, .17, .26)) for x in (-1, 1)] + [roll((x * .30, 0, .04), (0, 0, -.42), .20, .05) for x in (-1, 1)] + [ball((0, 0, -.08), (.26, .16, .24))]
    cut = []
    if side:
        zick = [(.0, .5), (-.07, .22), (.08, .04), (-.06, -.14), (.06, -.34), (.0, -.6)]
        for (a, z), (b, w) in zip(zick, zick[1:]):
            cut.append((block(((a + b) / 2 + side * .5, 0, (z + w) / 2), (.5, .5, abs(z - w) / 2 + .02), .002), None))
    return _sdf(S, col, P, carve=cut)


def lunchbox(S):
    e = empty((0, 0, -.05), (0, 0, 12))
    box((.52, .24, .30), S("#4aa3df", "glanz"), e, bev=.09)
    box((.535, .255, .035), S("#2b5f9e", "glanz"), e, (0, 0, .06), bev=.02)
    box((.09, .03, .09), S("#ffd15a", "glanz"), e, (0, -.26, .03), bev=.02)
    t = np.linspace(0, np.pi, 14)
    wire([(np.cos(a) * .2, 0, .28 + np.sin(a) * .16) for a in t], .04, S("#2b5f9e", "glanz"), e)


def chili(S):
    P = [(-.30, .30, .15), (-.10, .24, .17), (.10, .06, .15), (.22, -.16, .11), (.24, -.36, .06), (.17, -.50, .015)]
    _sdf(S, "#e5392f", [roll((a, 0, z), (b, 0, w), r, q) for (a, z, r), (b, w, q) in zip(P, P[1:])], art="glanz")
    _sdf(S, "#4fa85e", [ball((-.31, 0, .39), (.15, .15, .08), rot(0, -30, 0)), roll((-.33, 0, .42), (-.48, 0, .60), .045, .035)])


def food(S):
    e = empty((0, 0, -.15), (18, 0, 0))
    cyl(.30, .16, S("#f7ecd2", "glanz"), e, (0, 0, -.05), r2=.56, bev=.03)
    cyl(.52, .02, S("#e08a2e"), e, (0, 0, .10), bev=.01)
    rng = np.random.default_rng(3)
    for i in range(16):
        a, r = rng.uniform(0, 6.28), rng.uniform(.05, .40)
        sphere(rng.uniform(.06, .11), S(["#e08a2e", "#58b868", "#e5574b", "#f2c14a"][i % 4]), e, (np.cos(a) * r, np.sin(a) * r, .13))
    for x in (-.2, .02, .24):
        wire([(x + np.sin(j * 1.4) * .04, 0, .36 + j * .07) for j in range(6)], .025, S("#ffffff"), e, taper=[.3, 1, 1, 1, .8, .2])


def phone(S):
    e = empty((0, 0, 0), (0, 10, 14))
    box((.30, .045, .54), S("#2c3440", "glanz"), e, bev=.045)
    box((.265, .006, .46), S("#bfe9ff", "licht"), e, (0, -.045, 0), bev=.004)
    for z, c, x, w in ((.30, "#58b868", -.05, .17), (.08, "#ffffff", .06, .16), (-.14, "#58b868", -.03, .19)):
        box((w, .012, .075), S(c), e, (x, -.055, z), bev=.03)


def money(S):
    for i in range(3):
        e = empty((.05 - i * .05, .12 - i * .12, -.16 + i * .10), (14, -8 + i * 7, 0))
        box((.56, .02, .25), S("#8fd09a" if i % 2 == 0 else "#6fbf7e", "stoff"), e, bev=.015)
        cyl(.15, .012, S("#4fa85e"), e, (0, -.022, 0), (90, 0, 0), bev=.005)
        text("$", .24, S("#f7f4ea"), e, (0, -.042, 0), ext=.004)
        for x in (-.45, .45):
            cyl(.05, .012, S("#4fa85e"), e, (x, -.022, 0), (90, 0, 0), bev=.005)


def heart(S):
    _herz(S, "#f0386b").rotation_euler = np.radians((0, -6, 10))


def broken_heart(S):
    a, b = _herz(S, "#f0386b", 1), _herz(S, "#c42b57", -1)
    a.location, b.location = (-.05, 0, 0), (.05, 0, -.03)
    a.rotation_euler, b.rotation_euler = np.radians((0, -9, 6)), np.radians((0, 9, 6))


def letter(S):
    e = empty((0, 0, 0), (0, -7, 12))
    box((.56, .035, .37), S("#f7ecd2", "stoff"), e, bev=.02)
    m = S("#e3cfa2", "stoff")
    for x in (-1, 1):
        wire([(x * .54, -.04, .35), (0, -.055, -.06)], .018, m, e)
    cyl(.11, .025, S("#d8362e", "glanz"), e, (0, -.06, -.06), (90, 0, 0), bev=.02)
    _sdf(S, "#f7ecd2", [ball((x * .022, 0, .01), .03) for x in (-1, 1)] + [ball((0, 0, -.02), .025)], .1, .006, .01, loc=(0, -.09, -.06), parent=e)


def laptop(S):
    e = empty((0, 0, -.05), (12, 0, 14))
    box((.56, .36, .03), S("#9aa7b4", "metall"), e, (0, 0, -.32), bev=.02)
    for r in range(3):
        for i in range(9):
            box((.045, .035, .012), S("#3a4450"), e, (-.44 + i * .11, -.02 - r * .10 + .12, -.285), bev=.008, seg=2)
    s = empty((0, .34, -.30), (-14, 0, 0), e)
    box((.56, .025, .37), S("#4a5560", "metall"), s, (0, 0, .37), bev=.02)
    box((.51, .006, .32), S("#7fd4ff", "licht"), s, (0, -.027, .37), bev=.004)
    wire([(-.38, -.045, .20), (-.18, -.045, .40), (0, -.045, .32), (.22, -.045, .54), (.38, -.045, .50)], .022, S("#e5392f"), s)


def cake(S):
    e = empty((0, 0, -.12), (12, 0, 0))
    cyl(.56, .03, S("#ffffff", "glanz"), e, (0, 0, -.36), bev=.015)
    cyl(.48, .16, S("#c98a56"), e, (0, 0, -.17), bev=.04)
    cyl(.33, .14, S("#f7a3b5"), e, (0, 0, .13), bev=.04)
    for R, z, n in ((.48, .0, 16), (.33, .27, 11)):
        for i in range(n):
            a = i / n * 2 * np.pi
            sphere(.075, S("#fff6ea"), e, (np.cos(a) * R, np.sin(a) * R, z))
    for x in (-.16, 0, .16):
        cyl(.026, .10, S("#7fd4ff"), e, (x, 0, .40), bev=.005)
        sphere(.045, S("#ffb52e", "licht"), e, (x, 0, .56), s=(.7, .7, 1.4))


def ring_(S):
    e = empty((0, 0, 0), (0, 8, 24))
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    wire([(np.cos(a) * .32, 0, -.14 + np.sin(a) * .32) for a in t], .065, S("#f2b632", "metall"), e, cyc=True)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, segments=8, radius1=.02, radius2=.23, depth=.24)
    meshob("stein", bm, S("#9be6f0", "glanz"), e, (0, 0, .28), smooth=False)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=.23, radius2=.13, depth=.09)
    meshob("stein", bm, S("#c5f4fa", "glanz"), e, (0, 0, .445), smooth=False)


def trophy(S):
    g = S("#f2b632", "metall")
    _sdf(S, "#f2b632", [roll((0, 0, .34), (0, 0, .06), .30, .16), roll((0, 0, .06), (0, 0, -.22), .05, .06)], .75, art="metall", carve=[(ball((0, 0, .62), (.26, .26, .26)), None)])
    for x in (-1, 1):
        t = np.linspace(-1.2, 1.7, 14)
        wire([(x * (.27 + np.cos(a) * .17), 0, .28 + np.sin(a) * .17) for a in t], .035, g)
    cyl(.17, .05, g, None, (0, 0, -.25), r2=.10)
    box((.24, .2, .11), S("#5a3d2b"), None, (0, 0, -.40), bev=.025)
    text("1", .26, S("#fff6d8"), None, (0, -.30, .28), ext=.01)


def car(S):
    e = empty((0, 0, 0), (0, 0, 20))
    _sdf(S, "#e5392f", [block((0, 0, -.10), (.62, .27, .14), .10), block((-.04, 0, .12), (.34, .24, .17), .12)], .8, .014, .06, "glanz", parent=e,
         paint=[(block((-.20, -.3, .15), (.12, .3, .09), .03), "#bfe9ff"), (block((.10, -.3, .15), (.13, .3, .09), .03), "#bfe9ff"), (block((.36, 0, .15), (.12, .19, .09), .03), "#bfe9ff")])
    for x in (-.37, .37):
        for y in (-.25, .25):
            cyl(.145, .06, S("#2c3440"), e, (x, y, -.24), (90, 0, 0), bev=.03)
            cyl(.07, .07, S("#cfd8dc", "metall"), e, (x, y, -.24), (90, 0, 0), bev=.01)
    for y in (-.17, .17):
        sphere(.055, S("#fff3b0", "licht"), e, (.60, y, -.08))


def skull(S):
    _sdf(S, "#f7f4ea", [ball((0, 0, .12), (.40, .38, .38)), block((0, -.06, -.27), (.20, .20, .15), .06)], k=.08, art="glanz",
         carve=[(ball((x * .16, -.34, .04), (.115, .2, .13)), "#2b2430") for x in (-1, 1)] + [(ball((0, -.38, -.12), (.045, .12, .065)), "#2b2430")]
         + [(block((x, -.28, -.33), (.012, .06, .09), .004), "#2b2430") for x in (-.12, -.04, .04, .12)]).rotation_euler = np.radians((0, 5, 14))


def gift(S):
    e = empty((0, 0, -.08), (12, 0, 22))
    box((.38, .38, .30), S("#7c5cd6", "stoff"), e, (0, 0, -.10), bev=.03)
    box((.42, .42, .08), S("#a58bf0", "stoff"), e, (0, 0, .24), bev=.03)
    y = S("#ffd15a", "glanz")
    box((.07, .43, .32), y, e, (0, 0, -.08), bev=.01)
    box((.43, .07, .32), y, e, (0, 0, -.08), bev=.01)
    box((.07, .43, .09), y, e, (0, 0, .245), bev=.01)
    for x in (-1, 1):
        t = np.linspace(0, 2 * np.pi, 18, endpoint=False)
        wire([(x * (.19 - .17 * np.cos(a)), 0, .44 + .11 * np.sin(a)) for a in t], .042, y, e, cyc=True)
    sphere(.075, y, e, (0, 0, .40))


def coffee(S):
    e = empty((-.05, 0, -.10), (14, 0, 0))
    cyl(.27, .30, S("#f4efe6", "glanz"), e, (0, 0, -.06), r2=.33, bev=.03)
    cyl(.29, .015, S("#6b4226", "glanz"), e, (0, 0, .235), bev=.004)
    t = np.linspace(-1.5, 1.5, 12)
    wire([(.32 + np.cos(a) * .17, 0, -.03 + np.sin(a) * .17) for a in t], .05, S("#f4efe6", "glanz"), e)
    box((.33, .33, .055), S("#e5574b", "glanz"), e, (0, 0, 9), bev=.01)
    for x in (-.12, .1):
        wire([(x + np.sin(j * 1.4) * .04, 0, .38 + j * .06) for j in range(6)], .025, S("#ffffff"), e, taper=[.3, 1, 1, 1, .8, .2])


def bomb(S):
    sphere(.38, S("#2c3440", "glanz"), None, (-.04, 0, -.08))
    cyl(.11, .05, S("#4a5560", "metall"), None, (.17, 0, .28), (0, 32, 0))
    wire([(.19, 0, .32), (.26, 0, .44), (.36, 0, .45), (.42, 0, .52)], .025, S("#c9a96a"))
    for i in range(8):
        a = i * np.pi / 4
        wire([(.43, 0, .54), (.43 + np.cos(a) * (.13 if i % 2 else .09), 0, .54 + np.sin(a) * (.13 if i % 2 else .09))], .018, S("#ffd15a", "licht"))


def key(S):
    e = empty((0, 0, 0), (0, 20, 10))
    m = S("#f2b632", "metall")
    t = np.linspace(0, 2 * np.pi, 30, endpoint=False)
    wire([(-.33 + np.cos(a) * .17, 0, np.sin(a) * .17) for a in t], .055, m, e, cyc=True)
    wire([(-.16, 0, 0), (.52, 0, 0)], .055, m, e)
    for x, h in ((.32, .19), (.47, .15)):
        box((.045, .045, h / 2), m, e, (x, 0, -h / 2), bev=.015)


DINGE = {"lunchbox": lunchbox, "chili": chili, "food": food, "phone": phone, "money": money, "heart": heart, "broken_heart": broken_heart,
         "letter": letter, "laptop": laptop, "cake": cake, "ring": ring_, "trophy": trophy, "car": car, "skull": skull, "gift": gift,
         "coffee": coffee, "bomb": bomb, "key": key}
