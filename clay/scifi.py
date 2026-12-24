"""Aliens, Roboter und Raumanzug aus Knete. Die Köpfe sitzen auf demselben Halspunkt wie die Menschen und Früchte,
deshalb passt jeder Kopf auf den Raumanzug."""
import numpy as np

from figure import _extras, brows, eyes
from fruits import _face, _finish, _surface
from sculpt import Clay, ball, block, ring, roll, rot, tube


def green(f, mood, mat, root, gaze, seed):
    """Großer Schädel, schmales Kinn, zwei Fühler."""
    my, mz = -.40, -.27
    c = Clay((-.85, -.85, -.85), (.85, .65, 1.0), .0095, f["skin"])
    c.add(ball((0, .05, .24), (.68, .50, .50))).add(ball((0, -.02, -.24), (.36, .37, .36)), k=.24)
    _face(c, f, mood, my, mz, "#1f4a1c")
    for x, z, r in ((-.36, .52, .055), (-.22, .62, .038), (.40, .46, .042), (.30, .60, .03), (.05, .66, .035)):
        y = _surface(c, x, z)
        if y is not None:
            c.paint(ball((x, y, z), (r, .06, r)), "#4c9a3a", .03, .9)
    _finish(c, f, mood, mat, root, gaze, seed, my, mz)
    g = Clay((-.75, -.4, .5), (.75, .5, 1.35), .010, f["skin"])
    for x in (-1, 1):
        g.add(roll((x * .24, .02, .66), (x * .34, 0, .92), .055, .04), k=.02).add(roll((x * .34, 0, .92), (x * .46, -.04, 1.08), .04, .034), k=.02)
        g.add(ball((x * .49, -.05, 1.13), .095), f["hair"], k=.01)
    g.object("Fühler", mat, .006, .008, .08, seed, root)


def squid(f, mood, mat, root, gaze, seed):
    """Tintenfisch: hoher runder Kopf, Fangarme rundherum statt Haaren."""
    my, mz = -.415, -.27
    c = Clay((-.85, -.85, -.85), (.85, .65, 1.05), .0095, f["skin"])
    c.add(ball((0, .06, .26), (.58, .50, .60))).add(ball((0, 0, -.24), (.44, .39, .32)), k=.2)
    _face(c, f, mood, my, mz, "#3a1450")
    for x, z, r in ((-.30, .56, .07), (.26, .62, .055), (-.02, .70, .045), (.42, .40, .04), (-.45, .36, .035)):
        y = _surface(c, x, z)
        if y is not None:
            c.paint(ball((x, y, z), (r, .07, r)), f["hair"], .03, .9)
    _finish(c, f, mood, mat, root, gaze, seed, my, mz)
    g = Clay((-1.0, -.6, -.95), (1.0, .8, .2), .011, f["skin"])
    for i in range(7):                                                # Fangarme, die Spitzen rollen sich ein
        a = np.radians(-8 + i * 32.6)
        d = np.array((np.cos(a), np.sin(a), 0))
        p = d * (.42, .34, 0) + (0, .05, -.18)
        m, e = p + d * .20 + (0, 0, -.22), p + d * .28 + (0, 0, -.46)
        t = e + d * .13 + (0, 0, -.03)
        g.add(roll(p, m, .115, .095), k=.03).add(roll(m, e, .095, .07), k=.03).add(roll(e, t, .07, .045), k=.02)
        g.add(roll(t, t + (0, 0, .09), .045, .03), k=.02)
        for q in (m, e):
            g.add(ball(q + (0, -.075, .02), (.032, .03, .032)), f["hair"], k=.006)
    g.object("Fangarme", mat, .006, .010, .09, seed, root)


def lizard(f, mood, mat, root, gaze, seed):
    """Echse: kräftige Schnauze, heller Unterkiefer, Zackenkamm."""
    my, mz = -.47, -.27
    c = Clay((-.85, -.95, -.85), (.85, .65, .95), .0095, f["skin"])
    c.add(ball((0, .05, .14), (.52, .47, .46))).add(ball((0, -.10, -.26), (.47, .42, .27)), k=.16)
    c.paint(ball((0, -.35, -.48), (.42, .35, .16)), f["hair"], .06)
    _face(c, f, mood, my, mz, "#134a40")
    for x in (-1, 1):
        c.carve(ball((x * .07, -.545, -.09), (.024, .05, .018)), "#134a40", k=.02)
    rng = np.random.default_rng(5)
    for i in range(46):                                               # Schuppen
        x, z = rng.uniform(-.48, .48), rng.uniform(-.3, .58)
        if (abs(abs(x) - .195) < .24 and abs(z - .13) < .25) or (abs(x) < .36 and z < .1):
            continue
        y = _surface(c, x, z)
        if y is not None:
            c.add(ball((x, y, z), (.034, .018, .028)), "#2f9a80", k=.01)
    _finish(c, f, mood, mat, root, gaze, seed, my, mz)
    g = Clay((-.5, -.7, .1), (.5, .8, 1.15), .010, f["top2"])
    for i in range(6):                                                # Kamm von der Stirn bis zum Nacken
        a = np.radians(118 - i * 27)
        d = np.array((0, -np.cos(np.pi - a), np.sin(a)))
        p = d * (0, .46, .45) + (0, .05, .14)
        g.add(roll(p, p + d * (.30 - abs(i - 2) * .035), .095, .02), k=.02)
    g.object("Kamm", mat, .006, .008, .08, seed, root)


def horned(f, mood, mat, root, gaze, seed):
    """Zwei Hörner, dicke Nase, zwei kleine Hauer."""
    my, mz = -.415, -.29
    c = Clay((-.85, -.9, -.85), (.85, .65, .85), .0095, f["skin"])
    c.add(ball((0, .04, .10), (.56, .47, .50))).add(ball((0, -.02, -.26), (.50, .41, .32)), k=.14)
    for x in (-1, 1):
        c.add(roll((x * .50, .04, .02), (x * .74, .06, .10), .10, .03), k=.04)     # spitze Ohren
    _face(c, f, mood, my, mz, "#5a1f10")
    c.add(ball((0, -.50, -.05), (.17, .12, .10)), k=.05)
    for x in (-1, 1):
        c.carve(ball((x * .07, -.60, -.08), (.03, .04, .024)), "#5a1f10", k=.02)
    _finish(c, f, mood, mat, root, gaze, seed, my, mz)
    w = mood["mouth"][0]
    g = Clay((-.75, -.8, -.5), (.75, .5, 1.15), .010, f["hair"])
    for x in (-1, 1):
        g.add(roll((x * .30, .0, .50), (x * .50, -.02, .70), .125, .09), k=.02).add(roll((x * .50, -.02, .70), (x * .50, -.10, .96), .09, .022), k=.03)
        for i in range(3):
            g.carve(ring((x * (.36 + i * .06), -.01, .56 + i * .06), .115 - i * .012, .012, rot(0, x * 45, 0)), "#a98a58", k=.02)
        g.add(roll((x * w * .8, my - .06, mz - .05), (x * w * .84, my - .09, mz + .09), .038, .012), "#f6efe2", k=.006)
    g.object("Hörner", mat, .006, .008, .08, seed, root)


def robot(f, mood, mat, root, gaze, seed):
    """Kantiger Kopf, Schrauben an den Seiten, Antenne, Mund als Lautsprecher."""
    w, op, bend = mood["mouth"]
    my, mz = -.42, -.29
    c = Clay((-.85, -.8, -.75), (.85, .6, .75), .0095, f["skin"])
    c.add(block((0, .02, .02), (.52, .42, .52), .14))
    c.add(block((0, -.36, .14), (.45, .06, .22), .05), f["face"], k=.02)
    for x in (-1, 1):
        c.carve(ball((x * .195, -.40, .13), .19), k=.02)
        c.add(tube((x * .56, .02, .04), .15, .06, .03, rot(0, 90, 0)), f["top2"], k=.01)
        c.add(tube((x * .62, .02, .04), .075, .05, .02, rot(0, 90, 0)), f["face"], k=.01)
        for z in (.44, -.42):
            c.add(ball((x * .42, -.38, z), .035), f["top2"], k=.005)
    h = max(op, .022)
    c.add(ball((0, my + .02, mz), (w + .06, .055, h + .05), bend=bend), f["face"], k=.02)
    c.carve(ball((0, my - .04, mz), (w, .14, h), bend=bend), "#20242e", k=.015)
    c.object("Kopf", mat, .008, .010, .15, seed, root)
    g = Clay((-.4, -.6, -.65), (.4, -.2, 0), .008, "#ffd23f")
    for i in range(5):                                                # Gitterstäbe im Mund
        x = (i - 2) * w * .36
        z = mz + bend * x * x
        q = h * np.sqrt(max(.05, 1 - (x / w) ** 2)) * .92
        g.add(roll((x, my + .02, z - q), (x, my + .02, z + q), .016), k=.004)
    g.object("Gitter", mat, .001, 0, seed=seed, parent=root)
    eyes(f, mood, mat, root, gaze, seed)
    brows(f, mood, mat, root, seed)
    a = Clay((-.3, -.3, .4), (.3, .3, 1.15), .009, f["face"])
    a.add(tube((0, .02, .56), .13, .05, .02)).add(roll((0, .02, .58), (.03, .02, .88), .03, .026), k=.02)
    a.add(ball((.035, .02, .95), .09), f["hair"], k=.008)
    a.object("Antenne", mat, .003, .004, .08, seed, root)
    _extras(f, mood, mat, root, seed)


NO = dict(spots=False, hairstyle="", outfit="raumanzug", top="#eeeae0", top2="#f0843c", pants="#eeeae0", shoes="#5a6478")
SUIT = dict(NO, name="Raumanzug", skin="#f0843c", hair="#000000", iris="#000000", blush="#d9604a")
GRUEN = dict(NO, name="Alien", make_head=green, skin="#7fcf5a", blush="#3f9a4a", hair="#f28ab8", iris="#6a3fb0", brows="#2f6a2a")
KRAKE = dict(NO, name="Krake", make_head=squid, skin="#a56fd8", blush="#e0609a", hair="#f3b9e0", iris="#e08a2a", brows="#4a2070")
ECHSE = dict(NO, name="Echse", make_head=lizard, skin="#46bd9c", blush="#e59a4a", hair="#e9efb8", iris="#d8a520", brows="#14584a", top2="#f2894a")
HORN = dict(NO, name="Horn", make_head=horned, skin="#e5714a", blush="#a82f2a", hair="#efdcae", iris="#3f9a8a", brows="#5a1f10")
ROBOT = dict(NO, name="Roboter", make_head=robot, skin="#8fb2c4", face="#dfe7ea", blush="#6a8fa4", hair="#ff5a4a", iris="#2f8fe0", brows="#33424e",
             outfit="roboter", top="#8fb2c4", top2="#ffb52e", pants="#55697a", shoes="#39465a")
CREW = dict(raumanzug=SUIT, roboter=ROBOT, gruen=GRUEN, krake=KRAKE, echse=ECHSE, horn=HORN)
NUR_KOPF, NUR_KOERPER = ("gruen", "krake", "echse", "horn"), ("raumanzug",)


def dress(b, f):
    """Anzugteile auf dem Oberkörper (figure.body ruft das auf)."""
    if f["outfit"] == "raumanzug":
        b.add(ring((0, -.01, 1.44), .30, .075, squash=.92), f["top2"], k=.015)                # Halsring für den Helm
        b.add(ring((0, -.01, 1.52), .285, .045, squash=.92), "#c9ced6", k=.01)
        b.add(block((0, .36, 1.08), (.30, .14, .30), .07), "#c9ced6", k=.03)                  # Rucksack
        b.add(block((0, -.375, 1.03), (.20, .05, .125), .035, rot(-8)), "#c9ced6", k=.012)    # Bedienfeld
        for i, col in enumerate(("#e2584d", "#ffd23f", "#58b868")):
            b.add(ball((-.11 + i * .11, -.435, 1.08), .036), col, k=.004)
        b.add(block((0, -.425, .98), (.13, .018, .022), .01, rot(-8)), "#4aa3c4", k=.004)
        for x in (-1, 1):                                                                     # Gurte
            b.add(roll((x * .20, -.24, 1.36), (x * .18, -.35, 1.14), .032), f["top2"], k=.01)
        b.add(ring((0, -.01, .70), .365, .04, squash=.9), "#8a93a4", k=.015)
    else:
        b.add(ring((0, -.01, 1.44), .22, .06, squash=.92), f["face"], k=.015)
        b.add(block((0, -.36, 1.02), (.24, .06, .20), .04, rot(-7)), f["face"], k=.012)
        b.add(tube((-.10, -.43, 1.08), .062, .02, .01, rot(83)), "#20242e", k=.004).add(ball((-.10, -.45, 1.08), (.045, .02, .045)), "#58e08a", k=.004)
        for i in range(3):
            b.carve(roll((.02, -.44, 1.13 - i * .05), (.17, -.44, 1.13 - i * .05), .010), "#20242e", k=.01)
        for i, col in enumerate(("#e2584d", "#ffd23f", "#4aa3c4")):
            b.add(ball((-.12 + i * .12, -.445, .92), .032), col, k=.004)
        for x in (-1, 1):
            b.add(ball((x * .38, -.02, 1.33), (.15, .15, .14)), f["top2"], k=.02)
