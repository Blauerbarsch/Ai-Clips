"""Weltraum-Orte und -Gegenstaende (SPACE und die neuen ITEMS in rvf/cartoon_plan.py), Aufbau wie raeume.py und dinge.py."""
import numpy as np

from bau import *  # noqa: F401,F403
from dinge import _sdf

ALL = "#1b2150"


def ring3(S, r, dick, col, loc, R=(0, 0, 0), parent=None, art="metall", s=None, n=48):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    e = empty(loc, R, parent, s or 1.0)
    wire([(np.cos(a) * r, 0, np.sin(a) * r) for a in t], dick, S(col, art), e, cyc=True)
    return e


def sterne(S, x0, x1, z0, z1, n, y=1.5, seed=1):
    rng = np.random.default_rng(seed)
    m = S("#ffffff", "licht")
    for _ in range(n):
        r = rng.uniform(.015, .04)
        sphere(r, m, None, (rng.uniform(x0, x1), y, rng.uniform(z0, z1)))


def ringplanet(S, x, z, r, c="#f08a5b", d="#ffd9a0", y=1.35):
    sphere(r, S(c), None, (x, y, z), s=(1, .35, 1))
    e = empty((x, y - .02, z), (-68, 14, 0))
    t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    wire([(np.cos(a) * r * 1.6, np.sin(a) * r * 1.0, 0) for a in t], r * .10, S(d), e, cyc=True)


def rakete(S, loc=(0, 0, 0), s=1.0, R=(0, 0, 0)):
    e = empty(loc, R, None, s)
    _sdf(S, "#eef2f7", [ball((0, 0, .05), (.24, .24, .56))], .8, .014, art="glanz", parent=e, paint=[(block((0, 0, .60), (1, 1, .2), .01), "#e5392f")])
    for a in (0, 120, 240):
        q = empty((0, 0, 0), (0, 0, a - 90), e)
        _sdf(S, "#e5392f", [roll((.20, 0, -.18), (.40, 0, -.50), .07, .05)], .8, .014, art="glanz", parent=q)
    cyl(.13, .06, S("#4a5560", "metall"), e, (0, 0, -.50), r2=.09, bev=.01)
    ring3(S, .10, .025, "#f2b632", (0, -.225, .16), parent=e)
    sphere(.09, S("#7fd4ff", "glanz"), e, (0, -.20, .16), s=(1, .5, 1))
    _sdf(S, "#ffb52e", [roll((0, 0, -.58), (0, 0, -.82), .10, .02)], .95, .014, art="licht", parent=e)
    return e


def ufo(S, x, z, s=1.0, y=.9):
    e = empty((x, y, z), (0, 6, 0), None, s)
    sphere(1, S("#dfe6ee", "metall"), e, s=(1.0, .7, .24))
    sphere(.45, S("#8ff0ff", "glanz"), e, (0, 0, .16), s=(1, .8, .9))
    for i in range(7):
        a = np.radians(200 + i * 23.3)
        sphere(.07, S(["#ff5a5f", "#ffd15a", "#58e08a"][i % 3], "licht"), e, (np.cos(a) * .86, np.sin(a) * .62, -.02))


def pult(S, x, s=1.0, i=0):
    e = empty((x, .7, 0), (0, 0, 0), None, s)
    box((.85, .42, .62), S("#5d6b8c"), e, (0, 0, .62), bev=.08)
    q = empty((0, -.1, 1.28), (24, 0, 0), e)
    box((.95, .5, .06), S("#38425f", "glanz"), q, bev=.04)
    for r in range(2):
        for k in range(6):
            sphere(.065, S(["#ff5a5f", "#ffd15a", "#58e08a", "#54d6e8"][(k + r + i) % 4], "licht"), q, (-.68 + k * .27, -.2 + r * .26, .07), s=(1, 1, .6))
    box((.52, .05, .36), S("#38425f", "glanz"), e, (0, .3, 1.85), bev=.05)
    box((.45, .02, .29), S("#54d6e8", "licht"), e, (0, .245, 1.85), bev=.01)
    wire([(-.36 + j * .09, .21, 1.85 + np.sin(j * 1.5 + i) * .13) for j in range(9)], .02, S("#ffffff", "licht"), e)


def huelle(S, fenster=()):
    """Schiffswand: Boden, Leisten und Nieten. Die Wandfarbe kommt aus dem Szenenplan."""
    box((9, 2.2, .08), S("#6a7390", "metall"), None, (0, -.6, -.08), bev=0)
    box((9, .06, .16), S("#4a5474"), None, (0, 1.5, .16), bev=.02)
    box((9, .05, .07), S("#4a5474"), None, (0, 1.52, 4.95), bev=.02)
    for x in np.arange(-5.4, 5.5, 1.8):
        if not any(a < x < b for a, b in fenster):
            box((.05, .04, 2.4), S("#4a5474"), None, (x, 1.54, 2.55), bev=.02)


def bridge(S):
    huelle(S, [(-3, 3)])
    box((2.75, .03, 1.15), S(ALL, "licht"), None, (0, 1.48, 3.35), bev=0)
    sterne(S, -2.6, 2.6, 2.3, 4.4, 60, 1.44)
    ringplanet(S, 1.05, 3.7, .42)
    rakete(S, (-.75, 1.25, 3.45), .62, (0, 62, 0))
    h = S("#aab6d2", "metall")
    for x in (-2.8, -.95, .95, 2.8):
        box((.08, .1, 1.2), h, None, (x, 1.36, 3.35), bev=.03)
    for z in (2.15, 4.55):
        box((2.9, .12, .09), h, None, (0, 1.36, z), bev=.03)
    for i, x in enumerate((-1.45, 1.45, -4.2, 4.2)):
        pult(S, x, .95, i)


def corridor(S):
    huelle(S, [(-2.2, 2.2)])
    box((1.02, .06, 1.85), S("#e0a840", "metall"), None, (0, 1.42, 1.85), bev=.2)
    box((.03, .08, 1.8), S("#6d4a1c"), None, (0, 1.36, 1.85), bev=0)
    ring3(S, .36, .06, "#6d4a1c", (0, 1.32, 2.3))
    cyl(.32, .04, S("#8ff0ff", "licht"), None, (0, 1.34, 2.3), (90, 0, 0), bev=.01)
    for i, (w, c) in enumerate(((1.35, "#8a96b8"), (1.85, "#6a7390"))):
        P = [(-w, 0), (-w - .12, 2.2), (-w * .72, 4.15 + i * .4), (w * .72, 4.15 + i * .4), (w + .12, 2.2), (w, 0)]
        wire([(x, 1.3 - i * .35, z) for x, z in P], .13, S(c, "metall"))
        for s in (-1, 1):
            cyl(.06, .35, S("#8ff0ff", "licht"), None, (s * (w + .02), 1.12 - i * .35, 1.6), bev=.02)
    box((.7, .05, .22), S("#1d2238", "glanz"), None, (0, 1.2, 4.02), bev=.05)
    text("DECK 9", .30, S("#ff8a5c", "licht"), None, (0, 1.12, 4.02), ext=.004)
    for x in (-4, 4):
        pult(S, x, 1, 2)
    for z, c in ((4.6, "#c96f4a"), (4.85, "#8a94a8")):
        for s in (-1, 1):
            wire([(s * 2.2, 1.35, z), (s * 6.2, 1.35, z)], .09, S(c, "metall"))


def engine(S):
    huelle(S, [(-2.2, 2.2)])
    cyl(.68, 1.55, S("#1f5c86", "glanz"), None, (0, 1.0, 2.35), bev=.05)
    cyl(.70, 1.5, S("#5ff0ff", "licht"), None, (0, 1.02, 2.35), bev=.05)
    for i in range(6):
        cyl(.74, .05, S("#eaffff", "licht"), None, (0, 1.0, 1.15 + i * .48), bev=.02)
    for z, r in ((.42, 1.0), (4.15, 1.0)):
        cyl(r, .38, S("#5d6b8c", "metall"), None, (0, 1.0, z), bev=.08)
    for a in (205, 270, 335):
        cyl(.08, 1.6, S("#aab6d2", "metall"), None, (np.cos(np.radians(a)) * .86, 1 + np.sin(np.radians(a)) * .7, 2.35), bev=.01)
    for i in range(7):
        box((.075, .01, .15), S("#ffd15a" if i % 2 == 0 else "#2b2430"), None, (-.6 + i * .2, -.02 + .12 * abs(i - 3) * .3, .42), (0, 20, 0), bev=0)
    for s in (-1, 1):
        wire([(s * .7, 1.2, 4.1), (s * 1.45, 1.2, 4.1), (s * 1.45, 1.2, 0)], .14, S("#c96f4a", "metall"))
        wire([(s * 1.8, 1.3, 5.3), (s * 1.8, 1.3, 2.2), (s * 2.6, 1.3, 2.2), (s * 6, 1.3, 2.2)], .10, S("#8a94a8", "metall"))
        ring3(S, .24, .05, "#e5392f", (s * 1.45, 1.0, 2.6), art="glanz")
        pult(S, s * 3.9, 1, 3)


def pilz(S, x, s, c):
    e = empty((x, .3, 0), (0, 0, 0), None, s)
    cyl(.13, .55, S("#f1e6d2"), e, (0, 0, .55), r2=.09, bev=.02)
    _sdf(S, c, [ball((0, 0, 0), (.52, .5, .34))], .7, .02, art="glanz", loc=(0, 0, 1.12), parent=e, carve=[(block((0, 0, -.5), (1, 1, .42), .02), None)])
    for a, z in ((-60, .22), (-100, .1), (-140, .2)):
        sphere(.07, S("#ffffff"), e, (np.cos(np.radians(a)) * .40, np.sin(np.radians(a)) * .40, 1.10 + z), s=(1, .5, 1))


def fels(S, x, y, s, c="#a86f8e"):
    _sdf(S, c, [ball((0, 0, 0), (.6, .5, .42)), ball((.42, 0, -.08), (.36, .34, .28)), ball((-.4, .05, -.05), (.34, .3, .3))], 1.0, .03, .06, "stoff", carve=[(block((0, 0, -1 - .1 * s), (2, 2, 1), .01), None)]).location = (x, y, .1 * s)


def planet(S):
    box((9, 2.6, .08), S("#c47ba0", "stoff"), None, (0, -.4, -.08), bev=0)
    ringplanet(S, 1.0, 4.35, .5, "#ffb36b", "#fff0cf", 1.5)
    sphere(.2, S("#fdf3da", "licht"), None, (-1.3, 1.5, 4.7), s=(1, .2, 1))
    for x, h, w, c in ((-4.6, 2.6, 1.6, "#8b5fa8"), (-1.5, 2.4, 1.1, "#9a68b0"), (1.7, 1.9, 1.2, "#8b5fa8"), (4.6, 2.8, 1.7, "#9a68b0"), (.1, 1.3, 1.0, "#7d5599")):
        _sdf(S, c, [roll((0, 0, 0), (.1, 0, h), w * .62, w * .16)], 3.4, .05, art="stoff", carve=[(block((0, 0, -2.5), (4, 4, 2.5), .01), None)]).location = (x, 1.75, 0)
    ufo(S, .15, 2.45, .62, 1.0)
    pilz(S, -1.55, 1.15, "#ff6fa8")
    pilz(S, -1.05, .7, "#9b7bff")
    pilz(S, 1.6, .95, "#5ff0c8")
    pilz(S, -3.6, 1.6, "#5ff0c8")
    pilz(S, 3.7, 1.6, "#ff6fa8")
    for x, y, s in ((.9, -.3, 1), (-2.4, .1, 1.4), (5, -.2, 1.5)):
        fels(S, x, y, s)


def space(S):
    box((9, .03, 6), S(ALL, "licht"), None, (0, 2.6, 3), bev=0)
    sterne(S, -6, 6, .2, 5.3, 170, 2.5, 4)
    ringplanet(S, 1.0, 4.0, .55, y=1.7)
    sphere(1.25, S("#4aa3df"), None, (-1.25, 2.0, 1.5), s=(1, .3, 1))
    for x, z, w, h in ((-1.6, 1.9, .42, .24), (-.85, 1.45, .34, .3), (-1.35, 1.0, .3, .16)):
        sphere(1, S("#7cc36a"), None, (x, 1.70, z), s=(w, .06, h))
    rakete(S, (.55, 1.1, 2.6), .85, (0, 55, 0))
    for x, z, s in ((-1.4, 4.2, .28), (1.65, 1.7, .32), (-3.9, 3.6, .5), (4.2, 2.6, .6), (3.2, 4.5, .3)):
        o = _sdf(S, "#a59bab", [ball((0, 0, 0), (.6, .5, .5)), ball((.3, 0, .2), (.4, .4, .36))], 1.0, .03, .1, "stoff")
        o.location, o.scale = (x, 1.6, z), (s,) * 3
    _sdf(S, "#a59bab", [block((0, 0, -1.4), (7, 2.4, 1.56), .15)] + [ball((x, 1.2, .02), (.9, .5, .24)) for x in (-5, -3, -1.2, .7, 2.4, 4.4)], 7.5, .06, .1, "stoff").location = (0, -.4, -.16)
    for x, y, r in ((-1.0, -.6, .3), (.9, -1.2, .4), (3, -.4, .36), (-3.4, -1, .4)):
        ring3(S, r, .05, "#877d90", (x, y, .02), (90, 0, 0), art="stoff")


def station(S):
    huelle(S, [(-2.2, 2.2)])
    cyl(1.30, .04, S(ALL, "licht"), None, (0, 1.5, 3.2), (90, 0, 0), bev=0)
    rng = np.random.default_rng(5)
    for _ in range(34):
        a, r = rng.uniform(0, 6.28), 1.15 * np.sqrt(rng.uniform(0, 1))
        sphere(rng.uniform(.015, .035), S("#ffffff", "licht"), None, (np.cos(a) * r, 1.44, 3.2 + np.sin(a) * r))
    ring3(S, 1.36, .12, "#aab6d2", (0, 1.36, 3.2))
    rakete(S, (.1, 1.2, 3.15), .95, (0, 48, 0))
    box((.75, .05, .22), S("#1d2238", "glanz"), None, (0, 1.2, 4.75), bev=.05)
    text("DOCK 7", .30, S("#8ff0ff", "licht"), None, (0, 1.12, 4.75), ext=.004)
    for s, c in ((-1, "#e5574b"), (1, "#2f8f8a")):
        wire([(s * 1.75, 1.3, 4.7), (s * 1.75, 1.3, 3.3)], .02, S("#c9d2da"))
        box((.30, .03, .55), S(c, "stoff"), None, (s * 1.75, 1.25, 4.05), bev=.02)
    for x, z, w, c in ((-1.45, .42, .42, "#c96f4a"), (-1.35, 1.12, .3, "#e0a840"), (1.5, .5, .5, "#5d6b8c"), (3.6, .6, .6, "#c96f4a"), (4.4, .45, .45, "#e0a840"), (-3.8, .6, .6, "#5d6b8c")):
        box((w, .4, w), S(c, "metall"), None, (x, .8, z), bev=.05)
        box((w * .7, .03, w * .7), S(mix2(c, "#ffffff", .25)), None, (x, .39, z), bev=.03)


RAEUME = {"bridge": bridge, "corridor": corridor, "engine": engine, "planet": planet, "space": space, "station": station}


# ---------------------------------------------------------------- Gegenstaende

def ding_ship(S):
    rakete(S, (0, 0, .05), .98, (0, 24, 0))


def ding_console(S):
    e = empty((0, 0, -.05), (22, 0, 10))
    box((.60, .34, .10), S("#5d6b8c", "metall"), e, (0, 0, -.22), bev=.05)
    for r in range(2):
        for k in range(5):
            sphere(.055, S(["#ff5a5f", "#ffd15a", "#58e08a"][(k + r) % 3], "licht"), e, (-.40 + k * .2, -.17 + r * .17, -.10), s=(1, 1, .7))
    box((.50, .05, .30), S("#38425f", "glanz"), e, (0, .22, .22), bev=.05)
    box((.43, .02, .24), S("#54d6e8", "licht"), e, (0, .165, .22), bev=.01)
    wire([(-.34 + j * .085, .13, .22 + np.sin(j * 1.5) * .12) for j in range(9)], .02, S("#ffffff", "licht"), e)


def ding_laser(S):
    e = empty((0, 0, 0), (0, -14, 14))
    _sdf(S, "#e9edf3", [roll((-.30, 0, .12), (.16, 0, .12), .15, .11), roll((-.26, 0, .0), (-.34, 0, -.36), .085, .10)], .75, .012, .03, "glanz", parent=e)
    for x, r in ((.20, .13), (.32, .11), (.43, .09)):
        ring3(S, r, .032, "#ff5a5f", (x, 0, .12), (0, 0, 90), e, "glanz")
    cyl(.035, .16, S("#4a5560", "metall"), e, (.38, 0, .12), (0, 90, 0), bev=.005)
    sphere(.075, S("#5ff0ff", "licht"), e, (.58, 0, .12))
    sphere(.07, S("#ffd15a", "licht"), e, (-.20, -.13, .14), s=(1, .5, 1))


def ding_helmet(S):
    _sdf(S, "#f4f6f8", [ball((0, 0, .06), (.50, .46, .48)), block((0, 0, -.38), (.36, .34, .06), .05)], .75, .013, .03, "glanz")
    sphere(1, S("#2d6fa8", "glanz"), None, (0, -.17, .08), s=(.39, .33, .31))
    for s in (-1, 1):
        cyl(.13, .05, S("#ff8a3c", "glanz"), None, (s * .50, 0, .04), (0, 90, 0), bev=.02)
    wire([(-.24, -.46, .22), (-.12, -.49, .28)], .022, S("#ffffff", "licht"))


def ding_planet(S):
    _sdf(S, "#f08a5b", [ball((0, 0, 0), .38)], .5, .011, art="matt", paint=[(block((0, 0, .14), (1, 1, .05), .02), "#ffb98a"), (block((0, 0, -.14), (1, 1, .06), .02), "#d96a45")]).rotation_euler = np.radians((0, 14, 0))
    e = empty((0, 0, 0), (-18, 14, 0))
    t = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    wire([(np.cos(a) * .64, np.sin(a) * .64, 0) for a in t], .05, S("#ffd9a0"), e, cyc=True)


def ding_tape(S):
    e = empty((0, 0, 0), (0, -8, 12))
    box((.58, .09, .37), S("#38425f", "glanz"), e, bev=.05)
    box((.48, .02, .16), S("#ffd15a"), e, (0, -.09, .12), bev=.02)
    text("MIX", .20, S("#2b2430"), e, (0, -.12, .12), ext=.004)
    for x in (-.24, .24):
        cyl(.095, .02, S("#f4f6f8"), e, (x, -.09, -.13), (90, 0, 0), bev=.008)
        cyl(.045, .03, S("#38425f"), e, (x, -.10, -.13), (90, 0, 0), bev=.004)


def ding_pizza(S):
    e = empty((0, 0, 0), (58, 0, 16))
    cyl(.60, .04, S("#d9964a"), e, bev=.03)
    ring3(S, .56, .07, "#c97f36", (0, 0, .03), (90, 0, 0), e, "matt")
    cyl(.52, .02, S("#ffcf5a", "glanz"), e, (0, 0, .055), bev=.01)
    rng = np.random.default_rng(2)
    for i in range(8):
        a, r = i * .85, (.18 if i % 3 == 0 else .38)
        cyl(.095, .012, S("#d8362e", "glanz"), e, (np.cos(a) * r, np.sin(a) * r, .085), bev=.008)
    for i in range(12):
        a, r = rng.uniform(0, 6.28), rng.uniform(.08, .46)
        sphere(.035, S("#4fa85e"), e, (np.cos(a) * r, np.sin(a) * r, .09), s=(1.4, .8, .5))


DINGE = {"ship": ding_ship, "console": ding_console, "laser": ding_laser, "helmet": ding_helmet, "planet": ding_planet, "tape": ding_tape, "pizza": ding_pizza}
