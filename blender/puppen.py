"""Handpuppen aus Filz, Fell und Wolle. Aufruf: python puppen.py --out ../cartoon/public/puppen [--figur mia] [--scale .4]"""
import argparse

from bau import *  # noqa: F401,F403
from form import _noise  # noqa: F401
from stimmung import MOODS, MOUTHS
from teile import Atlas, clear, studio

M = {}
# Handpuppen klappen das ganze Maul auf, sonst sieht man das Reden im Fell kaum: die offene Stufe weiter als bei den anderen Stilen
WEIT = {"ruhig": (23, 35), "froh": (24, 36), "wuetend": (24, 36), "ernst": (21, 33), "angst": (24, 36), "traurig": (23, 35)}


def materials():
    M.update(filz=mat("filz", None, .95, sheen=.35, noise=(60, 6), bump=.35, vary=(14, .08)), haar=mat("haar", None, .75, sheen=.2),
             stoff=mat("stoff", None, .9, sheen=.25, noise=(90, 3), bump=.45, vary=(8, .06)), wolle=mat("wolle", None, .95, sheen=.3, noise=(70, 2), bump=.8))


def B(c, r, R=None):
    return ball(c, r, R)


# Form = Kugeln des Kopfes, fell = (Anzahl, Laenge) oder None fuer kurzen Filzflaum
FIGUREN = {
    "mia": dict(skin="#f29a3f", nose="#e0483a", hair="#7a2a4f", brow="#5c1d3b", top="#2fa79b", top2="#f6efd9", er=.175, ex=.175, ey=-.40, ez=.40,
                shape=[B((0, 0, .14), (.60, .50, .52)), B((0, -.04, -.26), (.53, .47, .36))], frisur="zoepfe"),
    "grumpf": dict(skin="#7b4fc0", nose="#f2a0b4", hair="#33185f", brow="#33185f", top="#e9edf2", top2=None, er=.155, ex=.165, ey=-.44, ez=.44, fell=.115,
                   shape=[B((0, 0, .22), (.58, .48, .60)), B((0, -.05, -.28), (.66, .52, .40))], frisur="hoerner", krawatte=True),
    "opa": dict(skin="#9ccf6a", nose="#c9566b", hair="#eceae4", brow="#eceae4", top="#8a5a3c", top2="#e8c27a", er=.15, ex=.165, ey=-.42, ez=.34,
                shape=[B((0, 0, .12), (.52, .48, .58)), B((0, -.05, -.26), (.60, .48, .36))], frisur="kranz", bart=True, brille=True),
    "lotte": dict(skin="#f7a3b5", nose="#f26b4e", hair="#f7c62f", brow="#c98a12", top="#d8433f", top2="#fff3df", er=.175, ex=.18, ey=-.40, ez=.36,
                  shape=[B((0, 0, .10), (.62, .50, .50)), B((0, -.04, -.26), (.54, .47, .35))], frisur="dutts"),
    "kalle": dict(skin="#48b7ad", nose="#f2b134", hair="#e8582a", brow="#a8340f", top="#f2c14a", top2="#3b4a8c", er=.165, ex=.17, ey=-.42, ez=.42,
                  shape=[B((0, 0, .20), (.50, .46, .62)), B((0, -.05, -.28), (.50, .47, .36))], frisur="irokese"),
    "zottel": dict(skin="#e25b5b", nose="#3a2130", hair="#8c1f3a", brow="#7a1832", top="#3f6fb0", top2="#ffffff", er=.19, ex=.185, ey=-.40, ez=.42, fell=.16,
                   shape=[B((0, 0, .12), (.60, .50, .56)), B((0, -.05, -.26), (.62, .50, .38))], frisur="ohren"),
}


def wedge(up, down, bend, hy=.10, z=-.12):
    u, d = np.radians(up), np.radians(down)

    def f(p):
        y = hy - p[..., 1]
        q = p[..., 2] - z - bend * p[..., 0] ** 2
        return np.maximum.reduce([q * np.cos(u) - y * np.sin(u), -q * np.cos(d) - y * np.sin(d), -y])
    return f, np.array((0, -.3, z)), 1.6


def flaum(o, throat, n, length=.020, seed=1, keep=None, **k):
    t = rgb(throat)

    def ok(V, C):
        m = (np.abs(C[:, :3] - t).sum(1) > .12).astype(float)
        return m if keep is None else m * keep(V)
    if length < .05:
        return fur(o, n, length, .0016, M["haar"], seed, jitter=.9, keep=ok, pts=3, tone=.12, rootdark=.8, **k)
    return fur(o, n, length, .0026, M["haar"], seed, lay=(0, -.1, -1.1), jitter=.35, curl=.012, keep=ok, pts=6, tone=.22, rootdark=.35)


THROAT, TONGUE = "#3d0712", "#e8607a"


def mund(f, root, up, down, bend):
    """Kopf mit Mundspalt und Zunge."""
    c = Clay((-.95, -.9, -.95), (.95, .8, 1.05), .0135, f["skin"])
    for prim in f["shape"]:
        c.add(prim, k=.14)
    c.carve(wedge(up, down, bend), THROAT, k=.03)
    h = c.object("kopf", M["filz"], .01, 0, seed=3, parent=root)
    if f.get("fell"):
        def frei(V):
            e = np.minimum(*[np.linalg.norm(V - (x * f["ex"], f["ey"], f["ez"]), axis=1) for x in (-1, 1)])
            return (e > f["er"] + .015).astype(float)
        flaum(h, THROAT, 90000, f["fell"], 9, frei)
    else:
        flaum(h, THROAT, 80000)
    if down > 8:
        a = np.radians(down)
        t = Clay((-.5, -.8, -.95), (.5, .3, .3), .0135, TONGUE)
        t.add(ball((0, -.24, -.12 - np.sin(a) * .34 + .035), (.26, .27, .055), rot(down, 0, 0)), k=.05)
        t.object("zunge", M["filz"], .006, 0, parent=root)


def frisur(f, h):
    kind, col, rng = f["frisur"], f["hair"], np.random.default_rng(4)
    if kind in ("zoepfe", "kranz", "dutts"):
        c = Clay((-1.15, -.8, -1.0), (1.15, 1.0, 1.25), .0145, col)
        long = kind == "zoepfe"
        for i in range(150):
            z = 1 - i / 150 * .95
            a = i * 2.39996
            s = np.sqrt(max(0, 1 - z * z))
            d = np.array([s * np.cos(a), s * np.sin(a), z])
            if d[1] < -.30 and d[2] < .80 or kind == "kranz" and d[2] > .55:
                continue
            R = (.60, .51, .56) if kind != "kranz" else (.53, .50, .60)
            p = d * R + (0, .02, .14)
            out = d * (1, 1, .2)
            out /= np.linalg.norm(out) + 1e-6
            q = [p, p + out * .10 + (0, 0, .06 if long else 0)]
            for j in range(5 if long else 1):
                q.append(q[-1] + out * (.07 if j < 1 else .012) + rng.normal(0, .02, 3) + (0, 0, -.115 - .015 * j if long else -.03))
            if d[1] < -.05:
                q = q[:4]
            for u, v in zip(q, q[1:]):
                c.add(roll(u, v, .036 if long else .05, .036 if long else .045), k=.006)
        if kind == "dutts":
            for x in (-1, 1):
                for i in range(40):
                    b = rng.normal(0, 1, 3)
                    b /= np.linalg.norm(b)
                    c.add(ball(np.array((x * .50, .05, .72)) + b * .15, .065), k=.01)
        o = c.object("wolle", M["wolle"], .004, 0, seed=2, parent=h)
        fur(o, 50000, .02, .0013, M["haar"], 5, jitter=1, pts=3, tone=.2)
    elif kind == "irokese":
        c = Clay((-.4, -.8, .2), (.4, .8, 1.45), .014, col)
        for i in range(46):
            a = np.radians(-35 + i * 3.1)
            p = np.array((rng.normal(0, .05), -np.cos(a) * .44 * 1 if a < np.pi / 2 else -np.cos(a) * .44, .22 + abs(np.sin(a)) * .58))
            if a < 0:
                continue
            e = p + np.array((rng.normal(0, .06), -np.cos(a) * .22, .20 + .22 * np.sin(a)))
            c.add(roll(p, e, .055, .035), k=.01)
        o = c.object("wolle", M["wolle"], .004, 0, seed=2, parent=h)
        fur(o, 30000, .03, .0015, M["haar"], 5, jitter=1, pts=3, tone=.2)
    elif kind == "hoerner":
        for x in (-1, 1):
            c = Clay((-1, -.4, .3), (1, .4, 1.3), .012, "#f3dfb0")
            P = [(x * .30, 0, .66), (x * .40, -.02, .82), (x * .44, -.04, .96), (x * .42, -.06, 1.08)]
            for i, (u, v) in enumerate(zip(P, P[1:])):
                c.add(roll(u, v, .10 - .028 * i, .075 - .028 * i), k=.03)
            for z in (.80, .94):
                c.paint(block((0, 0, z), (1, 1, .022), .005), "#e08a4a", .012)
            c.object("horn", M["filz"], .006, 0, seed=5, parent=h)
    elif kind == "ohren":
        for x in (-1, 1):
            c = Clay((-1.2, -.4, -.2), (1.2, .4, 1.1), .013, col)
            c.add(ball((x * .60, .06, .46), (.17, .10, .34), rot(0, x * 38, 0))).paint(ball((x * .62, -.06, .46), (.10, .10, .24), rot(0, x * 38, 0)), "#f7a3b5", .05)
            o = c.object("ohr", M["filz"], .006, 0, seed=5, parent=h)
            fur(o, 14000, .05, .002, M["haar"], 6, jitter=.5, pts=4)


def gesicht(f, h, m, zu=False):
    r = f["er"]
    em = eyemat(None, pup={"klein": .955, "gross": .86}.get(m.get("pup"), .90))
    lm = mat("lid", mix2(f["skin"], "#6a2410", .22), .95, sheen=.3, noise=(60, 5), bump=.3)
    for x, tilt in ((-1, m["tilt"]), (1, -m["tilt"])):
        p = (x * f["ex"], f["ey"], f["ez"])
        g = m["gaze"]
        up = m["lid"] if not isinstance(m["lid"], tuple) else m["lid"][0 if x < 0 else 1]
        if zu:
            up, tilt = .80, 0
        sphere(r, em, h, p, (-g[1], 0, g[0] - x * 4))
        lid(r * 1.05, up, lm, h, p, tilt=tilt, th=.025)
        if m.get("low") and not zu:
            lid(r * 1.05, m["low"], lm, h, p, lower=True, th=.022)
        a, b = m["brow"]
        z = f["ez"] + r
        c = Clay((-.75, -.95, .1), (.75, -.1, 1.15), .012, f["brow"])
        q = [(x * (f["ex"] + r * 1.1), f["ey"] - .03, z + a - .02), (x * f["ex"], f["ey"] - .10, z + (a + b) / 2 + .03), (x * (f["ex"] - r * .7), f["ey"] - .13, z + b)]
        c.add(roll(q[0], q[1], .035, .046), k=.02).add(roll(q[1], q[2], .046, .036), k=.02)
        o = c.object("braue", M["filz"], 0, 0, parent=h)
        fur(o, 5000, .05 if f.get("fell") or f.get("bart") else .022, .0022, M["haar"], 3, lay=(x * .8, 0, .3), jitter=.4, pts=3)
    c = Clay((-.25, -.95, -.15), (.25, -.3, .35), .01, f["nose"])
    c.add(ball((0, -.57, .13), (.12, .10, .095)))
    o = c.object("nase", M["filz"], 0, 0, parent=h)
    fur(o, 9000, .035, .002, M["haar"], 2, lay=(0, 0, -.1), jitter=.5, pts=3)
    if f.get("bart"):
        c = Clay((-.6, -.95, -.35), (.6, -.3, .2), .012, f["hair"])
        for x in (-1, 1):
            c.add(roll((x * .04, -.58, .0), (x * .24, -.56, -.05), .06, .055), k=.03).add(roll((x * .24, -.56, -.05), (x * .40, -.48, -.16), .055, .02), k=.03)
        o = c.object("bart", M["filz"], 0, 0, parent=h)
        fur(o, 16000, .07, .0024, M["haar"], 8, lay=(0, -.1, -.5), jitter=.4, pts=4)
    if f.get("brille"):
        g = mat("brille", "#2a2024", .3, coat=1)
        for x in (-1, 1):
            t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
            wire([(x * f["ex"] + np.cos(a) * r * 1.22, f["ey"] - r * .95, f["ez"] - .02 + np.sin(a) * r * 1.22) for a in t], .017, g, h, cyc=True)
        wire([(-.03, f["ey"] - r, f["ez"]), (.03, f["ey"] - r, f["ez"])], .017, g, h)


TURN = 16   # alle Figuren schauen leicht nach rechts, der Szenenplan spiegelt sie bei Bedarf


def kopf(f, m, mund_, zu=False):
    root = empty((0, 0, 0), (2, 0, TURN))
    up, down, bend = MOUTHS[m["mund"]][mund_]
    if mund_ == 2:
        up, down = WEIT.get(m["mund"], (up, down))
    mund(f, root, up, down, bend)
    frisur(f, root)
    gesicht(f, root, m, zu)
    return root


def koerper(f, root):
    w = .45
    c = Clay((-.8, -.6, -1.9), (.8, .6, .35), .015, f["top"])
    c.add(roll((0, 0, -1.8), (0, 0, -.35), w, w * .86)).add(ball((0, .02, -.12), (w * 1.04, w * .72, .30)), k=.15).add(roll((0, 0, 0), (0, 0, .06), .18), k=.08)
    if f["top2"]:
        for z in np.arange(-1.76, 0, .26):
            c.paint(block((0, 0, z), (1, 1, .055), .01), f["top2"], .02)
    c.object("koerper", M["stoff"], .012, 0, seed=3, parent=root)
    if f.get("krawatte"):
        c = Clay((-.4, -.75, -1.5), (.4, -.2, .2), .011, "#d93a3a")
        c.add(block((0, -.47, -.12), (.085, .055, .07), .03))
        for i in range(9):
            c.add(block((0, -.47 - .004 * i, -.24 - i * .085), (.07 + .009 * i, .028, .055), .02), k=.02)
        for z in np.arange(-1.2, .1, .17):
            c.paint(block((0, -.5, z), (1, 1, .028), .005, rot(0, 28, 0)), "#f7c948", .012)
        c.object("krawatte", M["stoff"], .004, 0, parent=root)


ARM, FORE = .50, .46


def aermel(f, a, b, r, ende=False):
    c = Clay((-.35, -.35, min(a, b) - .3), (.35, .35, max(a, b) + .3), .0125, f["top"])
    c.add(roll((0, 0, a), (0, 0, b), r, r * .96))
    if ende:
        c.add(roll((0, 0, b + .06), (0, 0, b), r * 1.16, r * 1.16), f["top2"] or f["skin"], k=.02)
    elif f["top2"]:
        c.paint(block((0, 0, (a + b) / 2), (1, 1, .055), .01), f["top2"], .02)
    c.object("aermel", M["stoff"], .01, 0, seed=8)


def hand(f, kind):
    z = -FORE - .10
    c = Clay((-.42, -.3, z - .45), (.42, .3, z + .25), .011, f["skin"])
    c.add(ball((0, 0, z), (.12, .105, .12)))
    if kind == "faust":
        c.add(ball((0, -.03, z - .07), (.145, .12, .12)), k=.04).add(roll((-.09, -.09, z - .02), (.05, -.13, z - .05), .045), k=.02)
    else:
        for i in (-1, 0, 1):
            kurz = kind == "zeigen" and i != 1
            c.add(roll((i * .065, -.01, z - .04), (i * .095, -.02 - .06 * kurz, z - (.10 if kurz else .24)), .05, .052), k=.02)
        c.add(roll((.06, 0, z), (.19, -.03, z - .07), .048, .048), k=.03)
    o = c.object("hand", M["filz"], .006, 0, seed=4)
    fur(o, 16000, .05 if f.get("fell") else .018, .0022 if f.get("fell") else .0016, M["haar"], 6, lay=(0, 0, -.5), jitter=.7, pts=4 if f.get("fell") else 3, tone=.15, rootdark=.6)


def stoff():
    """Material-Baukasten fuer Kulissen und Gegenstaende: alles leicht stoffig, wie gebastelt."""
    cache = {}

    def S(color, art="matt"):
        k = (color, art)
        if k not in cache:
            kw = dict(matt=dict(rough=.8, noise=(60, 4), bump=.22, vary=(6, .06)), stoff=dict(rough=.95, sheen=.35, noise=(80, 4), bump=.4, vary=(9, .08)),
                      glanz=dict(rough=.35, coat=.5), metall=dict(rough=.3, metal=.7, coat=.3), licht=dict(rough=.6, emit=.7))[art]
            cache[k] = mat(art, color, **kw)
        return cache[k]
    return S


# Vorderkante, hinter der die Puppen spielen: Oberkante bei z = 0
def _theke(front, platte, knopf=None, art="matt"):
    def bau(S):
        box((8, .45, .07), S(platte), None, (0, -.6, -.07), bev=.04)
        box((8, .38, 1.3), S(front, art), None, (0, -.55, -1.4), bev=.02)
        for i in range(-7, 8):
            if knopf:
                box((.38, .03, .95), S(mix2(front, "#ffffff", .15), art), None, (i * .86, -.95, -1.35), bev=.04)
                sphere(.05, S(knopf, "glanz"), None, (i * .86 + .27, -1.02, -.75))
    return bau


def _zaun(S):
    for i in range(-14, 15):
        box((.17, .05, 1.3), S("#fffaf0"), None, (i * .42, -.6, -1.25 + (i % 2) * .03), bev=.07)
    box((8, .05, .09), S("#efe3cc"), None, (0, -.52, -.45), bev=.02)
    for i in range(9):
        o = _busch(S, i)
        o.location = (-5.6 + i * 1.4 + .2 * (i % 2), -.9, -1.55)


def _busch(S, i):
    c = Clay((-.8, -.5, -.9), (.8, .5, .7), .03, "#5bb368")
    for x, z, r in ((-.35, 0, .3), (.05, .16, .36), (.4, 0, .3), (0, -.4, .55)):
        c.add(ball((x, 0, z), (r, .3, r)), k=.05)
    return c.object("busch", S(None, "stoff"), .04, .03, .2, i)


def _tuch(S):
    box((8, .5, .06), S("#fffaf0", "stoff"), None, (0, -.6, -.06), bev=.03)
    c = Clay((-6.2, -.2, -2.4), (6.2, .25, .02), .04, "#ff8fc0")
    for i in range(62):
        c.add(roll((-6.1 + i * .2, .08, 0), (-6.1 + i * .2, 0, -2.4), .10, .13), k=.05)
    c.object("tuch", S(None, "stoff"), .01, 0).location = (0, -1.0, -.1)


def _vorhang(S):
    box((8, .5, .08), S("#d9a441", "metall"), None, (0, -.6, -.08), bev=.04)
    c = Clay((-6.2, -.2, -2.4), (6.2, .25, .02), .04, "#c22f3d")
    for i in range(46):
        c.add(roll((-6.1 + i * .27, .06, 0), (-6.1 + i * .27, 0, -2.4), .13, .17), k=.04)
    c.object("tuch", S(None, "stoff"), .01, 0).location = (0, -.95, -.12)


THEKEN = {"none": _vorhang, "kitchen": _theke("#f2c14a", "#c98a4e", "#c0392b"), "office": _theke("#7a8fae", "#d49a60", "#f3e6c8"),
          "meeting": _theke("#8a5a3a", "#b97a4c"), "door": _theke("#2f8f8a", "#d49a60", "#f2c14a"), "home": _theke("#8a5a3a", "#c98d56", "#ffd15a"),
          "outside": _zaun, "party": _tuch}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--figur", default=",".join(FIGUREN))
    a.add_argument("--scale", type=float, default=1)
    a.add_argument("--neu", action="store_true")
    a.add_argument("--stimmung", default=",".join(MOODS))
    a = a.parse_args()
    A = Atlas(a.out, a.scale, a.neu)
    studio()
    KB = (-1.25, -1.15, 1.25, 1.5)
    for n in a.figur.split(","):
        f = FIGUREN[n]

        def neu():
            clear()
            materials()
        for mn in a.stimmung.split(","):
            for i in range(3):
                if A.todo(f"{n}/{mn}{i}"):
                    neu()
                    kopf(f, MOODS[mn], i)
                    A.shoot(f"{n}/{mn}{i}", KB, (0, -.35), 560)
        if A.todo(f"{n}/blink"):    # nur der Ausschnitt um die Augen, liegt beim Blinzeln ueber jedem Kopf
            neu()
            kopf(f, MOODS["ruhig"], 0, zu=True)
            r = f["er"]
            A.shoot(f"{n}/blink", (-f["ex"] - r * 1.0 + .10, f["ez"] - r * 1.25, f["ex"] + r * 1.0 + .16, f["ez"] + r * 1.3), (0, -.35), 560)
        if A.todo(f"{n}/koerper"):
            neu()
            koerper(f, empty((0, 0, 0), (0, 0, TURN)))
            A.shoot(f"{n}/koerper", (-.9, -1.7, .9, .4), (0, 0), 560)
        for teil, bau in (("oberarm", lambda: aermel(f, 0, -ARM, .125)), ("unterarm", lambda: aermel(f, 0, -FORE, .122, True))):
            if A.todo(f"{n}/{teil}"):
                neu()
                bau()
                A.shoot(f"{n}/{teil}", (-.4, -.9, .4, .3), (0, 0), 560)
        for h in ("offen", "faust", "zeigen"):
            if A.todo(f"{n}/hand_{h}"):
                neu()
                hand(f, h)
                A.shoot(f"{n}/hand_{h}", (-.45, -1.1, .45, .1), (0, 0), 560)


if __name__ == "__main__":
    main()
