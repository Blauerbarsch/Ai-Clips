"""Früchte aus Knete: Körper, Augen und Mimik wie bei den Menschen, aber ein eigener Kopf."""
import numpy as np

from figure import _extras, brows, eyes, teeth
from sculpt import Clay, ball, rgb, roll, rot


def _surface(c, x, z):
    """Vorderste Oberfläche (y) an der Stelle x, z."""
    i, k = int((x - c.lo[0]) / c.v), int((z - c.lo[2]) / c.v)
    if not (0 <= i < c.d.shape[0] and 0 <= k < c.d.shape[2]):
        return None
    hit = np.nonzero(c.d[i, :, k] < 0)[0]
    return c.lo[1] + hit[0] * c.v if len(hit) else None


def _face(c, f, mood, my, mz, line):
    """Augenhöhlen, Mund und rote Backen in eine Fruchtform drücken."""
    w, op, bend = mood["mouth"]
    c.base = rgb(f.get("face", f["skin"]))
    for x in (-1, 1):
        c.carve(ball((x * .195, -.36, .13), .20), k=.03)
    if op > 0:
        c.add(ball((0, my + .11, mz - op * .45), (w + .07, .20, op * .9 + .10)), k=.12)   # Kinn geht mit auf
        c.add(ball((0, my + .02, mz), (w + .055, .075, op + .05), bend=bend), k=.05)
        c.carve(ball((0, my - .06, mz), (w, .30, op), bend=bend), "#3a0a10", k=.025)
    else:
        pts = [np.array((x, my - .035 + x * x * .9, mz + bend * x * x)) for x in np.linspace(-w, w, 9)]
        c.add(ball((0, my + .02, mz - .03), (w * .8, .06, .05), bend=bend), k=.05)
        for a, b in zip(pts, pts[1:]):
            c.carve(roll(a, b, .022), line, k=.02)
    for x in (-1, 1):
        c.paint(ball((x * .34, -.36, -.14), (.10, .14, .07)), f["blush"], .12, .5)


def _finish(c, f, mood, mat, root, gaze, seed, my, mz):
    c.object("Kopf", mat, .012, .016, .16, seed, root)
    teeth(mood, mat, root, seed, my, mz)
    eyes(f, mood, mat, root, gaze, seed)
    brows(f, mood, mat, root, seed)
    _extras(f, mood, mat, root, seed)


def strawberry(f, mood, mat, root, gaze, seed):
    w, op, _ = mood["mouth"]
    my, mz = -.415, -.27
    c = Clay((-.85, -.85, -.85), (.85, .65, .8), .0095, f["skin"])
    c.add(ball((0, .03, .16), (.60, .47, .42))).add(ball((0, 0, -.24), (.42, .38, .42)), k=.28)
    _face(c, f, mood, my, mz, "#5e0d1a")
    for row, z in enumerate(np.arange(-.52, .52, .135)):                 # Kerne in kleinen Mulden
        for x in np.arange(-.56, .57, .15) + (0 if row % 2 else .075):
            if abs(abs(x) - .195) < .235 and abs(z - .13) < .25:
                continue
            if abs(x) < w + .09 and abs(z - mz) < max(op, .05) + .09:
                continue
            y = _surface(c, x, z)
            if y is not None:
                c.carve(ball((x, y - .008, z), (.036, .035, .048)), "#a5162a", k=.02)
                c.add(ball((x, y + .006, z), (.019, .016, .030)), "#ffd873", k=.004)
    _finish(c, f, mood, mat, root, gaze, seed, my, mz)
    g = Clay((-.9, -.9, .2), (.9, .9, 1.1), .0125, f["hair"])            # Blätterkrone
    g.add(ball((0, .03, .56), (.22, .20, .07)))
    q = np.array((0, .03, .58))
    for i in range(8):
        a = i * np.pi / 4 + .25
        d = np.array((np.cos(a), np.sin(a) * .85, 0))
        m = q + d * .34 + (0, 0, .02)
        e = m + d * .24 + (0, 0, -.17 if i % 2 else .10)
        g.add(roll(q, m, .09, .115), k=.03).add(roll(m, e, .115, .03), k=.03)
        g.carve(roll(q + (0, 0, .11), m + (0, 0, .12), .013), "#2c6a2a", k=.02)
    g.add(roll(q, (.06, .02, .86), .055, .07), "#6fae4a", k=.03)
    g.object("Blätter", mat, .008, .012, .1, seed, root)


def banana(f, mood, mat, root, gaze, seed):
    my, mz = -.415, -.27
    c = Clay((-.85, -.85, -.85), (.85, .65, 1.25), .0095, f["skin"])
    axis = [(.20, -.62, .20), (.07, -.44, .35), (0, -.2, .445), (0, .05, .46), (.03, .3, .43),
            (.10, .55, .34), (.22, .78, .20), (.31, .93, .10), (.36, 1.08, .085)]                  # x, z, Dicke
    for (x0, z0, r0), (x1, z1, r1) in zip(axis, axis[1:]):
        c.add(roll((x0, .02, z0), (x1, .02, z1), r0, r1), k=.12)
    for side in (-.36, .36):                                            # Längskanten der Schale
        pts = [(side * r / .46 + x, .02 - r * .62, z) for x, z, r in axis[1:8]]
        for a, b in zip(pts, pts[1:]):
            c.add(roll(a, b, .035), k=.07)
    c.paint(ball((.36, 0, 1.10), (.13, .13, .09)), "#5b3a1a", .08)
    _face(c, f, mood, my, mz, "#5a2a12")
    for x, z in ((-.33, -.42), (.33, .52), (-.22, .60), (.38, -.1), (.05, .72)):      # braune Flecken
        y = _surface(c, x, z)
        if y is not None:
            c.paint(ball((x, y, z), (.035, .05, .055)), "#8a5a20", .03, .8)
    _finish(c, f, mood, mat, root, gaze, seed, my, mz)


def lemon(f, mood, mat, root, gaze, seed):
    my, mz = -.415, -.27
    c = Clay((-.85, -.85, -.85), (.85, .65, 1.0), .0095, f["skin"])
    c.add(ball((0, .03, .03), (.57, .47, .54))).add(ball((0, .03, .60), (.17, .15, .13)), k=.16)
    c.add(ball((0, .0, -.50), (.17, .15, .10)), k=.14)
    _face(c, f, mood, my, mz, "#7a4a12")
    rng = np.random.default_rng(3)
    for i in range(130):                                              # Poren in der Schale
        a, z = i * 2.4, 1 - i / 65
        q = np.sqrt(max(0, 1 - z * z))
        x, zz = np.cos(a) * q * .55, .03 + z * .52
        y = _surface(c, x, zz)
        if y is not None and np.sin(a) < 0 and not (abs(abs(x) - .195) < .25 and abs(zz - .13) < .25) and not (abs(x) < .34 and abs(zz - mz) < .24):
            c.carve(ball((x, y - .008, zz), rng.uniform(.014, .022)), k=.012)
    _finish(c, f, mood, mat, root, gaze, seed, my, mz)
    g = Clay((-.5, -.5, .5), (.6, .5, 1.1), .010, f["hair"])
    g.add(roll((0, .03, .66), (.03, .03, .84), .045, .055), "#7a5a2a", k=.01)
    g.add(ball((.22, .0, .86), (.21, .10, .045), rot(0, -18, 10)), k=.02).carve(roll((.05, -.05, .84), (.40, -.06, .94), .010), k=.02)
    g.object("Blatt", mat, .006, .008, .1, seed, root)


def avocado(f, mood, mat, root, gaze, seed):
    my, mz = -.40, -.27
    c = Clay((-.85, -.85, -.85), (.85, .65, 1.15), .0095, f["skin"])
    c.add(ball((0, .06, -.02), (.60, .44, .54))).add(ball((0, .07, .48), (.36, .32, .42)), k=.25)
    inner = ball((0, -.36, -.02), (.52, .14, .47))
    c.add(inner, "#dbe08a", k=.03).add(ball((0, -.29, .46), (.28, .14, .34)), "#dbe08a", k=.10)
    _face(c, f, mood, my - .05, mz, "#6b5a1c")
    _finish(c, f, mood, mat, root, gaze, seed, my - .05, mz)


def orange(f, mood, mat, root, gaze, seed):
    my, mz = -.415, -.27
    c = Clay((-.85, -.85, -.85), (.85, .65, .9), .0095, f["skin"])
    c.add(ball((0, .03, .04), (.61, .48, .57)))
    _face(c, f, mood, my, mz, "#7a2f0c")
    for i in range(150):
        a, z = i * 2.4, 1 - i / 75
        q = np.sqrt(max(0, 1 - z * z))
        x, zz = np.cos(a) * q * .59, .04 + z * .55
        y = _surface(c, x, zz)
        if y is not None and np.sin(a) < 0 and not (abs(abs(x) - .195) < .25 and abs(zz - .13) < .25) and not (abs(x) < .34 and abs(zz - mz) < .24):
            c.carve(ball((x, y - .008, zz), .018), k=.012)
    _finish(c, f, mood, mat, root, gaze, seed, my, mz)
    g = Clay((-.6, -.5, .4), (.6, .5, 1.0), .010, f["hair"])
    g.add(roll((0, .03, .58), (.02, .03, .74), .04, .05), "#7a5a2a", k=.01)
    for x in (-1, 1):
        g.add(ball((x * .21, .0, .72), (.21, .11, .045), rot(0, -x * 16, 0)), k=.02).carve(roll((x * .05, -.05, .70), (x * .38, -.06, .79), .010), k=.02)
    g.object("Blätter", mat, .006, .008, .1, seed, root)


ERDBEERE = dict(name="Erdbeere", make_head=strawberry, skin="#d92b3c", blush="#8f1226", hair="#3d8b37",
                iris="#4b8a3a", top="#f3ead6", top2="#58b894", pants="#3f6fa8", shoes="#f0b429",
                spots=False, hairstyle="", outfit="hoodie", brows="#5e0d1a")
BANANE = dict(name="Banane", make_head=banana, skin="#f4c62c", blush="#d98a1a", hair="#5b3a1a",
              iris="#7a4a22", top="#6a4fb3", top2="#f08a4b", pants="#3a3f55", shoes="#e8e2d2",
              spots=False, hairstyle="", outfit="hoodie", brows="#4e3215")
ZITRONE = dict(name="Zitrone", make_head=lemon, skin="#f7dd3a", blush="#e59a1a", hair="#5fa63f",
               iris="#4f7fb0", top="#4aa3c4", top2="#f6f0e0", pants="#6a5442", shoes="#e2584d",
               spots=False, hairstyle="", outfit="hoodie", brows="#8a6414", lashes=True)
AVOCADO = dict(name="Avocado", make_head=avocado, skin="#3f6b2f", face="#dbe08a", blush="#d98a3a", hair="#3f6b2f",
               iris="#7a4a22", top="#e58aa8", top2="#5a3a2a", pants="#4a5a86", shoes="#f3efe6",
               spots=False, hairstyle="", outfit="hoodie", brows="#33501f")
ORANGE = dict(name="Orange", make_head=orange, skin="#f28a22", blush="#c9401c", hair="#4f9a3a",
              iris="#2f6f9a", top="#f1ece0", top2="#39456e", pants="#39456e", shoes="#2f2723",
              spots=False, hairstyle="", outfit="anzug", tie="#58b894", brows="#7a3a10")
FRUITS = dict(erdbeere=ERDBEERE, banane=BANANE, zitrone=ZITRONE, avocado=AVOCADO, orange=ORANGE)
