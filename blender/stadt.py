"""Bilder fuer den Stil "In dieser Stadt": runde Kloetzchen-Leute, bunte Stadt, Zuschauer am Strassenrand und Riesen ueber den Haeusern.
Aufruf: python stadt.py --out ../cartoon/public/stadt [--figur tim] [--stimmung froh] [--nur kopf,koerper,menge,riese,ort] [--scale .4]"""
import argparse
import os

from PIL import Image, ImageFilter

import teile
from bau import *  # noqa: F401,F403
from sachen import MUND
from stimmung import MOODS
from teile import Atlas, clear, studio

TURN, PPU = 14, 520
ARM, THIGH, SHIN = .43, .46, .46

FIGUREN = {
    "tim": dict(skin="#ffcfa3", hair="#5a3420", frisur="kurz", top="#2f6fe8", hose="#37405a", schuh="#ff5a4d"),
    "bert": dict(skin="#f2b88a", hair="#d8502a", frisur="zacken", top="#28b8a8", hose="#4a3a6a", schuh="#ffd23f"),
    "lotte": dict(skin="#ffdcc0", hair="#f0b03a", frisur="lang", top="#ff6fae", hose="#3f63c8", schuh="#ffffff"),
    "mira": dict(skin="#9a603c", hair="#1f1a26", frisur="zopf", top="#ffc531", top2="#fff2c0", hose="#3f63c8", schuh="#ff5a4d"),
    "bea": dict(skin="#ffcfa3", hair="#8a4fc0", frisur="dutt", top="#7cc948", hose="#2f7f8a", schuh="#ffffff"),
    "locke": dict(skin="#70442c", hair="#2a1a14", frisur="locken", top="#ff8a30", hose="#37405a", schuh="#ffffff"),
    "kalle": dict(skin="#e8a878", hair="#5a3420", frisur="kappe", kappe="#7b3fe4", top="#ff5a4d", top2="#ffffff", hose="#37405a", schuh="#ffd23f"),
    "iro": dict(skin="#ffdcc0", hair="#ff4f9a", frisur="irokese", top="#33344a", hose="#4a3a6a", schuh="#7cc948"),
    "opa": dict(skin="#f2b88a", hair="#e8e4ee", frisur="glatze", top="#8a6a4a", hose="#4a4a55", schuh="#5a3420"),
    "amina": dict(skin="#c98658", hair="#28a0a8", frisur="tuch", top="#9a5be8", hose="#3a3a6a", schuh="#ffffff"),
    "zorp": dict(skin="#7ed957", hair="#3f9a3a", frisur="fuehler", top="#3b8f4a", hose="#2f6f4a", schuh="#ffd34d"),
}
_M = {}


def P(col, rough=.38, coat=.35):
    """Glatter Kunststoff, je Farbe nur einmal."""
    k = (col, rough, coat)
    if k not in _M:
        _M[k] = mat("p", col, rough, coat=coat, coatr=.15)
    return _M[k]


def leeren():
    clear()
    _M.clear()


# ---------------------------------------------------------------- Figur

def haare(k, f):
    D, fr = P(f["hair"], .55), f["frisur"]
    if fr in ("kurz", "lang", "zopf", "dutt", "zacken"):
        box((.485, .40, .16), D, k, (0, .045, .36), bev=.13)
        box((.485, .17, .36), D, k, (0, .27, .12), bev=.13)
    if fr in ("kurz", "lang", "zopf"):
        for i, x in enumerate((-.32, -.1, .13, .34)):
            box((.13, .09, .10), D, k, (x, -.36, .37 + .015 * (i % 2)), (0, (-14, 8, -10, 12)[i], 0), bev=.07)
    if fr == "zacken":
        for x, y, z, r in ((-.36, -.2, .50, -28), (-.13, -.26, .56, -10), (.12, -.26, .57, 12), (.35, -.2, .50, 30), (-.22, .1, .56, -16), (.2, .1, .57, 18)):
            box((.11, .11, .19), D, k, (x, y, z), (0, r, 0), bev=.1)
    if fr == "lang":
        for x in (-1, 1):
            box((.095, .24, .44), D, k, (x * .47, .10, -.10), bev=.085)
        box((.46, .13, .44), D, k, (0, .33, -.12), bev=.1)
    if fr == "zopf":
        for x in (-1, 1):
            box((.13, .13, .26), D, k, (x * .62, .1, .10), (0, -x * 20, 0), bev=.11)
            box((.07, .07, .05), P("#ffd23f"), k, (x * .52, .1, .26), bev=.03)
    if fr == "dutt":
        sphere(.2, D, k, (0, .05, .66))
        box((.40, .06, .07), D, k, (0, -.37, .385), bev=.055)
    if fr == "locken":
        for i in range(11):
            a = np.radians(-8 + i * 19.6)
            box((.15, .19, .15), D, k, (np.cos(a) * .47, .06, .10 + np.sin(a) * .40), (0, i * 31, 0), bev=.11)
        for i in range(4):
            box((.14, .12, .12), D, k, (-.33 + i * .22, -.31, .43), (0, i * 40, 0), bev=.1)
        box((.44, .32, .3), D, k, (0, .14, .22), bev=.14)
    if fr == "kappe":
        C = P(f["kappe"])
        box((.49, .43, .17), C, k, (0, .02, .35), bev=.14)
        box((.36, .24, .035), C, k, (0, -.58, .26), (8, 0, 0), bev=.03)
        sphere(.045, C, k, (0, .02, .53))
        box((.485, .15, .24), D, k, (0, .28, .08), bev=.1)
    if fr == "irokese":
        for i in range(5):
            box((.075, .11, .20), D, k, (0, -.3 + i * .17, .52 - .03 * abs(i - 1.5)), (-10 + i * 9, 0, 0), bev=.06)
    if fr == "glatze":
        for x in (-1, 1):
            box((.07, .24, .17), D, k, (x * .47, .14, .05), bev=.065)
        for x in (-1, 1):
            box((.12, .06, .05), D, k, (x * .10, -.44, -.125), (0, x * 14, 0), bev=.045)
    if fr == "tuch":
        box((.50, .42, .17), D, k, (0, .04, .345), bev=.14)
        for x in (-1, 1):
            box((.10, .34, .48), D, k, (x * .455, .02, -.04), bev=.09)
        box((.49, .15, .52), D, k, (0, .30, -.05), bev=.12)
        box((.43, .30, .12), D, k, (0, -.10, -.45), bev=.1)
    if fr == "fuehler":
        for x in (-1, 1):
            wire([(x * .2, 0, .36), (x * .24, 0, .58), (x * .36, -.03, .74)], .04, P(f["skin"], .45), k)
            sphere(.10, P("#ffe14d"), k, (x * .38, -.03, .78))
        for i in range(3):
            box((.07, .1, .07), D, k, (0, -.2 + i * .2, .42), bev=.05)


def auge(m, k, skin, er, p, g, x, up, tilt):
    sphere(er, eyemat("#4a2c18", pup={"klein": .965, "gross": .91}.get(m.get("pup"), .935), ir={"klein": .90}.get(m.get("pup"), .82)), k, p, (-g[1], 0, g[0] - x * 2), s=(1, .82, 1.14))
    for wie, unten in ((up * .95, False), (m.get("low", 0), True)):
        if wie > .03:
            l_ = lid(er * 1.06, wie, P(mix2(skin, "#c8643c", .18), .5), k, p, tilt=0 if unten else tilt, lower=unten)
            l_.scale = (1, .86, 1.14)


def kopf(f, mn, stufe, zu=False, parent=None):
    """Kopf mit Halspunkt bei (0, 0, 0)."""
    m = MOODS[mn]
    skin = mix2(f["skin"], "#e8202f", {"tobt": .42, "wuetend": .2, "lacht": .06}.get(mn, 0))
    root = empty((0, 0, 0), (0, 0, TURN)) if parent is None else parent
    H = P(skin, .45)
    cyl(.14, .1, H, root, (0, 0, -.02))
    k = empty((0, 0, .46), (0, 0, 0), root)
    box((.46, .40, .41), H, k, bev=.2, seg=8)
    Y = -.40
    er = .15
    for i, x in enumerate((-1, 1)):
        if f["frisur"] not in ("tuch", "locken", "lang"):
            box((.05, .09, .1), H, k, (x * .47, .02, -.02), bev=.045)
        g, p = m["gaze"], (x * .19, Y + .06, .07)
        up, tilt = m["lid"][i] if isinstance(m["lid"], tuple) else m["lid"], -x * m["tilt"]
        if zu:
            wire([(p[0] + t * .13, Y - .035, .035 - .055 * (1 - t * t)) for t in np.linspace(-1, 1, 9)], .023, P("#2a1410", .4), k)
        elif mn == "lacht":  # vor Lachen zugekniffen
            wire([(p[0] + t * .13, Y - .035, .015 + .10 * (1 - t * t)) for t in np.linspace(-1, 1, 9)], .023, P("#2a1410", .4), k)
        else:
            auge(m, k, skin, er, p, g, x, up, tilt)
        if not zu:
            a, b = m["brow"]
            z = .25
            wire([(x * .35, Y - .045, z + a * .6), (x * .21, Y - .078, z + .03 + (a + b) * .3), (x * .075, Y - .072, z + b * .6)], .036, P(mix2(f["hair"], "#1a1020", .2), .6), k)
        sphere(.07, P(mix2(skin, "#ff5a5a", .42), .6), k, (x * .32, Y + .035, -.14), s=(1, .3, .72))
    sphere(.055, P(mix2(skin, "#ff6a4a", .25), .4), k, (0, Y - .025, -.045), s=(1.1, 1, .85))
    w, h, be = MUND[m["mund"]][stufe]
    w, h, be = w * 1.02, h * .92, be * .8
    if h > .025:
        mouth(k, (0, Y - .012, -.215 - max(0, h - .08) * .5), w, h, be, P(mix2(skin, "#a03a30", .45), .5), lipr=.014, teeth=h > .045)
    else:
        wire([(x, Y - .012 + abs(x) * .05, -.21 + be * x * x) for x in np.linspace(-w, w, 7)], .018, P("#5a1f1a"), k)
    haare(k, f)
    return root


def rumpf(f, r):
    """Oberkoerper, Halspunkt bei (0, 0, 0)."""
    box((.40, .25, .44), P(f["top"]), r, (0, 0, -.45), bev=.13)
    box((.385, .24, .15), P(f["hose"]), r, (0, 0, -.83), bev=.09)
    if f.get("top2"):
        for z in (-.63, -.42, -.21):
            box((.405, .255, .052), P(f["top2"]), r, (0, 0, z), bev=.02)


def hand(f, kind, b, z=-.37):
    S, w = P(f["skin"], .45), .118
    if kind == "faust":
        box((w * 1.12, w * 1.15, w * 1.05), S, b, (0, -.01, z - .06), bev=w * .55)
        box((w * .5, w * .42, w * .36), S, b, (w * .2, -w * 1.2, z - .03), bev=w * .3)
        return
    box((w * 1.02, w * 1.05, w * .9), S, b, (0, -.01, z - .05), bev=w * .6)
    if kind == "offen":
        box((w * 1.0, w * .55, w * .85), S, b, (0, -.01, z - .17), bev=w * .5)
    else:
        box((w * .36, w * .40, w * 1.2), S, b, (w * .5, -.02, z - .20), bev=w * .33)
    box((w * .36, w * .42, w * .72), S, b, (w * 1.0, -w * .4, z - .04), (0, -32, 0), bev=w * .33)


def oberarm(f, a):
    box((.118, .118, .25), P(f["top"]), a, (0, 0, -.20), bev=.073)


def unterarm(f, b):
    box((.113, .113, .215), P(f["top"]), b, (0, 0, -.15), bev=.073)
    if f.get("top2"):
        box((.118, .118, .035), P(f["top2"]), b, (0, 0, -.31), bev=.02)


def schenkel(f, a):
    box((.165, .165, .27), P(f["hose"]), a, (0, 0, -.22), bev=.1)


def wade(f, b):
    box((.158, .158, .245), P(f["hose"]), b, (0, 0, -.16), bev=.1)
    box((.185, .28, .118), P(f["schuh"]), b, (0, -.10, -.355), bev=.082)
    box((.193, .293, .033), P("#ffffff" if f["schuh"] != "#ffffff" else "#ff5a4d"), b, (0, -.10, -.445), bev=.024)


def ganz(f, mn, arm, ell, bein, knie, stufe=2, kipp=0):
    """Ganze Figur in fester Haltung, Fuesse bei z = 0 (fuer die Leute im Hintergrund)."""
    r = empty((0, 0, 1.85), (0, kipp, TURN))
    kopf(f, mn, stufe, parent=empty((0, 0, 0), (0, -kipp * .5, 0), r))
    rumpf(f, r)
    for i, x in enumerate((-1, 1)):
        a = empty((x * .51, 0, -.19), (arm[i][0], arm[i][1], 0), r)
        oberarm(f, a)
        b = empty((0, 0, -ARM), (ell[i], 0, 0), a)
        unterarm(f, b)
        hand(f, "offen", b)
        s = empty((x * .20, 0, -.93), (bein[i], x * -4, 0), r)
        schenkel(f, s)
        wade(f, empty((0, 0, -THIGH), (-knie[i], 0, 0), s))
    return r


HALTUNG = {   # Arme (vor, seitlich), Ellbogen, Beine, Knie
    "jubel1": dict(mn="lacht", arm=((-168, -24), (-165, 26)), ell=(-20, -30), bein=(-38, 8), knie=(-45, -20), kipp=5),
    "jubel2": dict(mn="froh", arm=((-150, -46), (-172, 18)), ell=(-35, -10), bein=(10, -42), knie=(-15, -55), kipp=-6),
    "steht": dict(mn="ruhig", arm=((-4, 10), (-4, -10)), ell=(-14, -14), bein=(0, 0), knie=(0, 0), stufe=0),
    "schreck": dict(mn="schock", arm=((-120, 34), (-120, -34)), ell=(-70, -70), bein=(-8, 8), knie=(0, -14), stufe=1),
}

# ---------------------------------------------------------------- Stadt

HAEUSER = [("#ffd94f", "#e2574c"), ("#8fd6ff", "#4a64c8"), ("#ff9fb8", "#8a4fc0"), ("#b6eb8a", "#e07a3a"), ("#ffb36b", "#3a8f9a"), ("#c9b0ff", "#d8486a")]
TUEREN = ["#ff5a4d", "#28b8a8", "#ffc531", "#4f8ff0", "#ff6fae", "#7cc948", "#9a5be8"]


def haus(loc, turn, i, h=2.2, b=2.1, nacht=False):
    wand, dach = HAEUSER[i % 6]
    e = empty(loc, (0, 0, turn))
    W, D, w = P(wand, .6, .05), P(dach, .6, .05), P("#fffdf6", .5)
    glas = mat("licht", "#ffdf8a", .5, emit=3.2, emitcol="#ffc85a") if nacht and i % 3 else P("#8fd4ff" if not nacht else "#2a3a6a", .08, 1)
    box((b, 1.7, h), W, e, (0, 0, h), bev=.06)
    for j in range(int(h / .24) * 2 - 1):
        box((b + .012, 1.712, .014), P(mix2(wand, "#8a7a90", .22), .6, .05), e, (0, 0, .24 + j * .24), bev=0)
    bm = bmesh.new()
    hh = 1.7
    vs = [bm.verts.new(p) for p in ((-b, -1.7, 0), (b, -1.7, 0), (0, -1.7, hh), (-b, 1.7, 0), (b, 1.7, 0), (0, 1.7, hh))]
    for q in ((0, 1, 2), (4, 3, 5), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)):
        bm.faces.new([vs[n] for n in q])
    meshob("giebel", bm, W, e, (0, 0, 2 * h), smooth=False)
    a, L = np.degrees(np.arctan2(hh, b)), np.hypot(hh, b) / 2 + .22
    for x in (-1, 1):
        box((L, 2.0, .09), D, e, (x * (b / 2 + .09), 0, 2 * h + hh / 2 - .02), (0, x * a, 0), bev=.07)

    def fenster(x, z, s=1):
        box((.50 * s, .06, .60 * s), w, e, (x, -1.73, z), bev=.04)
        box((.41 * s, .05, .51 * s), glas, e, (x, -1.765, z), bev=.02)
        box((.03, .05, .52 * s), w, e, (x, -1.79, z), bev=.01)
        box((.42 * s, .05, .03), w, e, (x, -1.79, z), bev=.01)
        for q in (-1, 1):
            box((.17 * s, .05, .6 * s), D, e, (x + q * .70 * s, -1.73, z), bev=.03)
        box((.6 * s, .12, .06), w, e, (x, -1.80, z - .66 * s), bev=.03)
    fenster(-1.05, h * 2 - .95, .85)
    fenster(1.05, h * 2 - .95, .85)
    fenster(1.0, 1.35)
    fenster(0, 2 * h + .55, .5)
    box((.55, .08, 1.0), w, e, (-.95, -1.73, 1.0), bev=.05)
    box((.44, .08, .92), P(TUEREN[i * 3 % 7]), e, (-.95, -1.77, .92), bev=.05)
    sphere(.06, P("#ffd23f"), e, (-.62, -1.88, .9))
    box((.8, .55, .10), w, e, (-.95, -2.15, .1), bev=.05)
    box((.8, .5, .07), D, e, (-.95, -2.1, 2.25), (8, 0, 0), bev=.05)


def baum(loc, s=1):
    e = empty(loc, (0, 0, 0), None, s)
    cyl(.17, .7, P("#9a6238", .7, 0), e, (0, 0, .7), r2=.13)
    for i in range(7):
        a = i * 2.4
        sphere(.52 + .06 * (i % 4), P(mix2("#5cc24a", "#d8f06a", .15 * (i % 3)), .6, .05), e, (.45 * np.cos(a) * (i > 0), .45 * np.sin(a) * (i > 0), 1.8 + .13 * i))


def laterne(loc, nacht):
    e = empty(loc)
    cyl(.05, 1.35, P("#3a4358"), e, (0, 0, 1.35))
    cyl(.13, .06, P("#3a4358"), e, (0, 0, .06))
    sphere(.17, mat("lampe", "#fff2c4", .4, emit=9 if nacht else .5, emitcol="#ffdf9a"), e, (0, 0, 2.82))
    if nacht:
        l_ = bpy.data.lights.new("l", "POINT")
        l_.energy, l_.color, l_.shadow_soft_size = 160, rgb("#ffc97a"), .2
        link(bpy.data.objects.new("l", l_), None, (loc[0] * .93, loc[1], 2.7))


def boden(b=2.45):
    box((90, 60, .1), mat("gras", "#79cf4e", .9, vary=(3, .10)), None, (0, 40, -.16), bev=0)
    box((b, 60, .05), mat("strasse", "#5d6474", .85, vary=(9, .06)), None, (0, 40, -.05), bev=0)
    for x in (-1, 1):
        box((.75, 60, .07), P("#e6ddd0", .8, 0), None, (x * (b + .75), 40, -.01), bev=.05)


def strasse(nacht=False):
    boden(1.8)
    for i in range(24):
        box((.09, .65, .02), P("#ffd94a", .7, 0), None, (0, -12 + i * 2.6, .005), bev=0)
    for i in range(9):
        for x in (-1, 1):
            haus((x * 4.75, 4.2 + i * 5.5, 0), -x * 50, i * 2 + (x > 0) * 3, h=1.95 + .25 * ((i + (x > 0)) % 3), nacht=nacht)
            haus((x * 12.0, 6.5 + i * 5.5, 0), -x * 34, i + (x > 0) + 1, h=2.0, nacht=nacht)
            haus((x * 19.0, 8 + i * 5.5, 0), -x * 28, i * 2 + 1, h=2.1, nacht=nacht)
            (baum if i % 2 else lambda p, s: laterne(p, nacht))((x * 2.75, 1.7 + i * 5.5, 0), .68)


def platz(nacht=False):
    """Marktplatz mit Brunnen, Rathaus und Wimpeln."""
    box((90, 60, .1), mat("gras", "#79cf4e", .9, vary=(3, .10)), None, (0, 40, -.16), bev=0)
    box((17, 16, .05), mat("pflaster", "#e8d2a8", .85, vary=(5, .08)), None, (0, 3, -.05), bev=.03)
    for i in range(9):
        cyl(2.6 + i * 1.7, .012, P(("#e0c494", "#eedcb8")[i % 2], .8, 0), None, (0, 9, -.002 - i * .001), bev=0)
    c = P("#f4ead8", .5)
    cyl(2.1, .32, c, None, (0, 9, .32), bev=.08)
    cyl(1.85, .05, mat("wasser", "#5fd0f5", .05, coat=1), None, (0, 9, .62), bev=0)
    cyl(.28, .9, c, None, (0, 9, .9), bev=.05)
    cyl(.55, .10, c, None, (0, 9, 1.75), r2=1.0, bev=.03)
    w = mat("strahl", "#c8f0ff", .1, coat=1, emit=.2)
    for i in range(10):
        a = i * .628
        wire([(0, 9, 2.0), (.5 * np.cos(a), 9 + .5 * np.sin(a), 2.6), (1.15 * np.cos(a), 9 + 1.15 * np.sin(a), 1.9), (1.4 * np.cos(a), 9 + 1.4 * np.sin(a), .65)], .05, w)
    # Rathaus mit Uhr
    e, W, D = empty((0, 20, 0)), P("#ffe3b0", .6, .05), P("#e2574c", .6, .05)
    box((4.2, 2, 2.4), W, e, (0, 0, 2.4), bev=.08)
    box((4.4, 2.2, .16), D, e, (0, 0, 4.9), bev=.08)
    box((1.1, 1.3, 1.5), W, e, (0, -.3, 6.3), bev=.06)
    cyl(1.75, .75, D, e, (0, -.3, 8.5), (0, 0, 45), r2=.05, bev=0)
    cyl(.72, .08, P("#ffffff"), e, (0, -1.65, 6.5), (90, 0, 0))
    for r_, l_ in ((25, .5), (130, .36)):
        box((.04, .03, l_ / 2), P("#2b2b38"), e, (np.sin(np.radians(r_)) * l_ / 2, -1.76, 6.5 + np.cos(np.radians(r_)) * l_ / 2), (0, r_, 0), bev=.01)
    for x in range(-3, 4):
        if x:
            for z in (1.6, 3.6):
                box((.36, .06, .55), P("#fffdf6"), e, (x * 1.15, -2.03, z), bev=.05)
                box((.28, .06, .46), P("#8fd4ff", .08, 1), e, (x * 1.15, -2.07, z), bev=.03)
    box((.7, .1, 1.2), P("#8a5a34", .6), e, (0, -2.05, 1.2), bev=.08)
    for i in range(5):
        for x in (-1, 1):
            haus((x * (8.0 + i * 5.2), 18 - i * 2.4, 0), -x * (14 + i * 9), i * 2 + (x > 0) * 3, h=1.95 + .25 * ((i + (x > 0)) % 3))
            haus((x * (6.5 + i * 5.2), 27, 0), 0, i + 2 + (x > 0), h=2.3)
    for x in (-1, 1):
        for y in (4.5, 11, 15):
            baum((x * (4.6 + (y > 10) * .7), y, 0), .78)
        P_ = [(x * 9.5, 4, 5.2), (x * 6, 5, 4.4), (x * 3, 6, 4.5), (0, 7, 5.3)]
        wire(P_, .02, P("#ffffff"))
        for j in range(18):
            t = j / 18 * 3
            n, u = int(t), t - int(t)
            q = np.array(P_[n]) * (1 - u) + np.array(P_[n + 1]) * u
            bm = bmesh.new()
            bm.faces.new([bm.verts.new(v) for v in ((-.2, 0, 0), (.2, 0, 0), (0, 0, -.42))])
            meshob("wimpel", bm, P(TUEREN[j % 7], .6, 0), None, tuple(q - (0, 0, .03)), smooth=False)


def ort(A, name, bau, nacht=False):
    """Ganze Kulisse mit Fluchtpunkt, Himmel durchsichtig. Breite passt fuer 16:9, Hochformat zeigt die Mitte."""
    if not A.todo("ort/" + name):
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _M.clear()
    sc = bpy.context.scene
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    if nacht:
        world("#31407c", .55)
    else:
        world("#bfe2ff", .72)
    s = bpy.data.lights.new("sonne", "SUN")
    s.energy, s.angle, s.color = (.9, .05, rgb("#8fa8ff")) if nacht else (4.2, .05, rgb("#fff1d8"))
    link(bpy.data.objects.new("sonne", s), None, (0, 0, 9), (48, 8, -38))
    bau(nacht)
    c = bpy.data.cameras.new("K")
    o = link(bpy.data.objects.new("K", c), None, (.2, -5.8, 1.7))
    sc.camera = o
    o.rotation_euler = (Vector((0, 6, 1.35)) - Vector((.2, -5.8, 1.7))).to_track_quat("-Z", "Y").to_euler()
    c.sensor_fit, c.sensor_height, c.lens, c.clip_end = "VERTICAL", 36, 33, 300
    c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, 9, 2.2
    r, w, h = sc.render, round(3414 * A.scale), round(1920 * A.scale)
    r.resolution_x, r.resolution_y, r.film_transparent, r.engine = w, h, True, "CYCLES"
    r.image_settings.color_mode = "RGBA"
    q = sc.cycles
    q.samples, q.use_denoising, q.adaptive_threshold, q.max_bounces, q.diffuse_bounces, q.glossy_bounces = 24, True, .04, 5, 3, 2
    tmp = os.path.join(A.out, "_ort.png")
    r.filepath = tmp
    bpy.ops.render.render(write_still=True)
    dst = os.path.join(A.out, "ort", name + ".webp")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    Image.open(tmp).save(dst, quality=82, method=6)
    os.remove(tmp)
    A.m["ort/" + name] = [3414, 1920, 1707, 0]
    A.save()
    print("ort/" + name, flush=True)


# ---------------------------------------------------------------- Riesen: stehen hinter den Haeusern, Unterkante bei z = 0

def _riesenauge(p, x, y, z, r, zu, blick=(0, -16)):
    if zu:
        wire([(x + q, y - r * .75 + abs(q) * .3, z - .5 * r * np.cos(q / r * 1.3)) for q in np.linspace(-r, r, 9)], r * .16, P("#4a2a14"), p)
    else:
        sphere(r, eyemat("#4a2c18", pup=.93, ir=.80), p, (x, y, z), (-blick[1], 0, blick[0]), s=(1, .7, 1.12))


def ente(zu, froh=False):
    m, O, Y = mat("ente", None, .22, coat=1, sss=.05), empty((0, 0, 0), (0, 0, 12)), "#ffd21f"
    c = Clay((-1.5, -1.75, -.1), (1.5, 1.6, 3.3), .028, Y)
    c.add(ball((0, .1, .75), (1.08, 1.28, .80))).add(ball((0, 1.05, 1.15), (.45, .5, .42), rot(-30, 0, 0)), k=.35).add(ball((0, -.35, 2.05), (.80, .78, .76)), k=.22)
    for x in (-1, 1):
        c.add(ball((x * 1.0, .15, .95), (.22, .72, .46), rot(-14, 0, x * 8)), "#ffc400", k=.05)
    c.object("ente", m, 0, 0, parent=O)
    c = Clay((-.7, -1.75, 1.2), (.7, -.7, 2.2), .016, "#ff8a1f")
    c.add(ball((0, -1.15, 1.90), (.44, .38, .12), rot(8 if zu else 16, 0, 0))).add(ball((0, -1.08, 1.75 if zu else 1.62), (.36, .30, .09), rot(-8 if zu else -20, 0, 0)), k=.02)
    if not zu:
        c.add(ball((0, -.95, 1.74), (.33, .2, .16)), "#8a1f2a", k=.01)
    c.object("schnabel", m, 0, 0, parent=O)
    for x in (-1, 1):
        _riesenauge(O, x * .33, -.98 if not zu else -.93, 2.25, .19, zu)
        sphere(.15, P("#ff9a5a", .5), O, (x * .54, -.90, 1.98), (0, 0, x * 32), s=(1, .3, .7))
        if not zu:
            wire([(x * .52, -1.0, 2.56 if froh else 2.60), (x * .33, -1.1, 2.66 if froh else 2.55), (x * .14, -1.12, 2.62 if froh else 2.44)], .045, P("#4a2a14"), O)
    if zu:
        muetze(O, (0, -.22, 2.62), 1)


def muetze(O, p, s):
    e = empty(p, (0, 0, 0), O, s)
    c = Clay((-1, -.9, -.45), (1.6, 1.2, 1.1), .02, "#4f6fe8")
    c.add(ball((0, 0, 0), (.60, .58, .36))).add(roll((.05, 0, .13), (.55, 0, .63), .40, .24), k=.15).add(roll((.55, 0, .63), (1.05, -.05, .33), .24, .10), k=.12)
    for z in (.33, .58):
        c.paint(block((0, 0, z), (2, 2, .05), .01), "#ffffff", .02)
    c.object("muetze", mat("mz", None, .8, sheen=.5), 0, 0, parent=e)
    sphere(.17, P("#ffffff", .8, 0), e, (1.12, -.05, .22))
    wire([(.62 * np.cos(t), .60 * np.sin(t), -.07 + .07 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)], .10, P("#ffffff", .8, 0), e, cyc=True)


def katze(zu):
    O, F = empty((0, 0, 0), (0, 0, 12)), "#ff9a3d"
    m = mat("fell", None, .6, sheen=.5)
    c = Clay((-1.4, -1.5, -.1), (1.7, 1.4, 3.5), .028, F)
    c.add(ball((0, .1, .8), (.92, .85, .95))).add(ball((0, -.2, 2.1), (.98, .78, .80)), k=.2)
    c.paint(ball((0, -.7, .75), (.5, .6, .62)), "#fff0dc", .06).paint(ball((0, -.95, 1.82), (.42, .35, .27)), "#fff0dc", .06)
    for x in (-1, 1):
        c.add(roll((x * .58, -.1, 2.6), (x * .74, -.1, 3.22), .28, .05), k=.08).paint(ball((x * .66, -.36, 2.88), (.12, .2, .2)), "#ff8fa0", .05)
        c.add(ball((x * .45, -.75, .16), (.26, .34, .18)), "#fff0dc", k=.05)
        for i in range(3):
            c.paint(ball((x * .98, -.2, 1.85 + i * .25), (.30, .5, .05)), "#d8642a", .04)
    for i in (-1, 0, 1):
        c.paint(ball((i * .2, -.5, 2.85), (.055, .6, .24)), "#d8642a", .04)
    c.add(roll((.7, .6, .3), (1.25, .5, .7), .2, .18), k=.1).add(roll((1.25, .5, .7), (1.3, .4, 1.35), .18, .15), k=.05)
    c.object("katze", m, 0, 0, parent=O)
    for x in (-1, 1):
        _riesenauge(O, x * .38, -.80, 2.20, .22, zu)
        for i in (-1, 0, 1):
            wire([(x * .3, -1.02, 1.86 + i * .05), (x * .95, -1.12, 1.88 + i * .14)], .012, P("#ffffff"), O)
    sphere(.085, P("#ff6f86"), O, (0, -1.03, 1.96), s=(1.2, .7, .8))
    wire([(-.2, -.97, 1.80), (-.1, -1.0, 1.73), (0, -1.01, 1.83), (.1, -1.0, 1.73), (.2, -.97, 1.80)], .022, P("#5a2a1a"), O)
    if zu:
        muetze(O, (0, -.1, 2.86), .8)


def baby(zu):
    O, S = empty((0, 0, 0), (0, 0, 12)), "#ffcfa3"
    c = Clay((-1.5, -1.4, -.1), (1.5, 1.2, 3.5), .028, S)
    c.add(ball((0, .1, .75), (.72, .62, .80)), "#8fd6ff").add(ball((0, -.1, 2.15), (.98, .88, .86)), S, k=.08)
    c.paint(block((0, 0, .15), (2, 2, .42), .1), "#ffffff", .03)
    for x in (-1, 1):
        c.add(ball((x * .97, .0, 2.02), (.13, .2, .22)), S, k=.04).add(ball((x * .5, -.72, 1.86), (.26, .2, .22)), S, k=.12)
        c.add(roll((x * .62, -.1, 1.15), (x * 1.05, -.55, .85), .2, .18), "#8fd6ff", k=.06).add(ball((x * 1.1, -.65, .8), (.19, .19, .19)), S, k=.03)
        c.add(roll((x * .4, -.3, .25), (x * .68, -.95, .18), .24, .2), S, k=.06)
        c.paint(ball((x * .55, -.85, 1.88), (.18, .3, .14)), "#ff7a7a", .1, .6)
    c.object("baby", mat("haut", None, .45, sss=.15, coat=.2), 0, 0, parent=O)
    for x in (-1, 1):
        _riesenauge(O, x * .36, -.84, 2.28, .21, zu)
    sphere(.09, P("#ff9a7a", .45), O, (0, -1.0, 2.06))
    cyl(.24, .05, P("#ff5a8f"), O, (0, -1.02, 1.74), (90, 0, 0))
    wire([(.13 * np.cos(t), -1.16, 1.72 + .13 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 16, endpoint=False)], .035, P("#ffd23f"), O, cyc=True)
    wire([(0, -.1, 2.98), (.06, -.2, 3.2), (.24, -.25, 3.22), (.22, -.3, 3.05)], .05, P("#8a5a34", .6), O)


def hamster(zu):
    O = empty((0, 0, 0), (0, 0, 12))
    c = Clay((-1.5, -1.5, -.1), (1.5, 1.4, 3.3), .028, "#e0a060")
    c.add(ball((0, .1, 1.0), (1.05, .95, 1.05))).add(ball((0, -.1, 2.0), (.95, .82, .78)), k=.3)
    c.paint(ball((0, -.85, .95), (.62, .5, .8)), "#fff4e4", .08)
    for x in (-1, 1):
        c.add(ball((x * .48, -.62, 1.72), (.42, .34, .34)), "#fff4e4", k=.12)
        c.add(ball((x * .68, .05, 2.68), (.24, .12, .26)), k=.05).carve(ball((x * .68, -.1, 2.70), (.14, .1, .16)), "#ff9fa8", k=.03)
        c.add(roll((x * .75, -.55, 1.15), (x * .30, -1.05, 1.18), .16, .13), k=.05).add(ball((x * .5, -.72, .1), (.28, .36, .13)), "#ff9fa8", k=.04)
    c.object("hamster", mat("fell", None, .65, sheen=.5), 0, 0, parent=O)
    for x in (-1, 1):
        _riesenauge(O, x * .38, -.80, 2.20, .19, zu)
    sphere(.09, P("#ff6f86"), O, (0, -.96, 1.98), s=(1.2, .8, .8))
    for x in (-1, 1):
        box((.055, .03, .09), P("#ffffff"), O, (x * .06, -.98, 1.70), bev=.02)
    c = Clay((-.4, -1.5, .85), (.4, -.8, 1.6), .012, "#ff8a30")
    c.add(roll((-.22, -1.18, 1.02), (.24, -1.18, 1.32), .16, .06), k=.03)
    c.object("moehre", mat("mo", None, .5), 0, 0, parent=O)
    for i in range(3):
        wire([(-.3, -1.18, .98), (-.42 - i * .04, -1.2 + i * .05, 1.02 - i * .07)], .03, P("#5cc24a"), O)
    if zu:
        muetze(O, (0, -.05, 2.62), .8)


RIESEN = {"ente": ente, "katze": katze, "baby": baby, "hamster": hamster}


def schild():
    """Schild fuer die Stadt-Regel, Unterkante bei z = 0. Den Text schreibt der Stil darauf."""
    for x in (-1, 1):
        box((.07, .07, 1.0), P("#8a5a34", .7, 0), None, (x * .85, .1, .8), bev=.03)
    box((1.34, .08, 1.0), P("#fffaf0", .6, 0), None, (0, 0, 2.2), bev=.07)
    box((1.34, .1, .26), P("#e2392f", .5), None, (0, -.02, 2.95), bev=.07)


MUNDFELD = (-.34, .0, .46, .46)  # Bildausschnitt, in dem sich die Mundstufen unterscheiden


def mund_einsetzen(A, kopf_, ziel):
    """Offene Münder: nur der Mund wird neu gerechnet und mit weichem Rand in das Bild mit geschlossenem Mund gesetzt."""
    bild = Image.open(os.path.join(A.out, kopf_ + ".webp")).convert("RGBA")
    neu = Image.open(os.path.join(A.out, "mund.webp")).convert("RGBA")
    k, m = A.m[kopf_], A.m.pop("mund")
    ecke = (round((k[2] - m[2]) * A.scale), round((k[3] - m[3]) * A.scale))
    rand = round(.03 * PPU * A.scale)
    maske = Image.new("L", neu.size, 0)
    maske.paste(255, (rand, rand, neu.width - rand, neu.height - rand))
    voll = bild.copy()
    voll.paste(neu, ecke)
    weich = Image.new("L", bild.size, 0)
    weich.paste(maske.filter(ImageFilter.BoxBlur(rand // 2)), ecke)
    Image.composite(voll, bild, weich).save(os.path.join(A.out, ziel + ".webp"), quality=84, method=6)
    os.remove(os.path.join(A.out, "mund.webp"))
    A.m[ziel] = list(k)
    A.save()
    print(ziel, flush=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--figur", default="")
    a.add_argument("--stimmung", default=",".join(MOODS))
    a.add_argument("--nur", default="kopf,koerper,menge,riese,ort")
    a.add_argument("--scale", type=float, default=.9)
    a.add_argument("--neu", action="store_true")
    a = a.parse_args()
    A, nur = Atlas(a.out, a.scale, a.neu), a.nur.split(",")
    studio(warm="#fff4e2", cool="#d6e6ff", power=.9, amb=.75)

    def mach(name, box_, bau, ppu=PPU, crop=True):
        if A.todo(name):
            leeren()
            bau()
            A.shoot(name, box_, (0, 0), ppu, crop=crop)

    def dreh():
        return empty((0, 0, 0), (0, 0, TURN))
    for n in (a.figur or ",".join(FIGUREN)).split(","):
        f = FIGUREN[n]
        if "kopf" in nur:
            for mn in filter(None, a.stimmung.split(",")):
                mach(f"{n}/{mn}0", (-.85, -.2, .85, 1.4), lambda: kopf(f, mn, 0))
                for i in (1, 2):
                    if A.todo(f"{n}/{mn}{i}"):
                        mach("mund", MUNDFELD, lambda: kopf(f, mn, i), crop=False)
                        mund_einsetzen(A, f"{n}/{mn}0", f"{n}/{mn}{i}")
            mach(f"{n}/blink", (-.35, .33, .47, .74), lambda: kopf(f, "ruhig", 0, True))
        if "koerper" in nur:
            mach(f"{n}/koerper", (-.7, -1.2, .7, .2), lambda: rumpf(f, dreh()))
            for t, bau in (("oberarm", oberarm), ("unterarm", unterarm), ("schenkel", schenkel), ("wade", wade)):
                mach(f"{n}/{t}", (-.5, -.8, .5, .4), lambda: bau(f, dreh()))
            for k in ("offen", "faust", "zeigen"):
                mach(f"{n}/hand_{k}", (-.5, -.95, .5, .1), lambda: hand(f, k, dreh()))
        if "menge" in nur and n != "zorp":
            for h, d in HALTUNG.items():
                mach(f"{n}/{h}", (-1.4, -.3, 1.4, 3.6), lambda: ganz(f, **d), 260)
    if "riese" in nur:
        for n, bau in RIESEN.items():
            for zu in (True, False):
                mach(f"riese/{n}_{'schlaf' if zu else 'wach'}", (-1.9, -.2, 1.9, 3.9), lambda: bau(zu), 300)
        mach("riese/ente_froh", (-1.9, -.2, 1.9, 3.9), lambda: ente(False, True), 300)   # die anderen schauen wach schon freundlich
        mach("riese/schild", (-1.5, -.3, 1.5, 3.4), schild, 300)
    if "ort" in nur:
        for n, bau, nacht in (("strasse", strasse, False), ("platz", platz, False), ("nacht", strasse, True)):
            ort(A, n, bau, nacht)


if __name__ == "__main__":
    main()
