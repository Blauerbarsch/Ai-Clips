"""Knetfiguren. Der Kopf hängt an einem eigenen Drehpunkt, Mimik und Haltung sind Parameter."""
import bpy
import numpy as np

import materials
from sculpt import Clay, ball, block, ring, roll, rot

MOODS = {
    # Mund: Breite, Öffnung, Biegung | Lider oben/unten (0 offen .. 1 zu) | Brauen: Höhe, Neigung
    "froh":     dict(mouth=(.23, .085, 1.6), lid=(.22, .24), brow=(.02, -6)),
    "spricht":  dict(mouth=(.16, .12, .5), lid=(.16, .20), brow=(.03, 6)),
    "schock":   dict(mouth=(.12, .17, -.3), lid=(.0, .0), brow=(.09, 14)),
    "genervt":  dict(mouth=(.17, .0, -1.3), lid=(.46, .26), brow=(-.035, -14)),
    "sauer":    dict(mouth=(.19, .115, -1.6), lid=(.20, .08), brow=(-.02, -24)),
    "ertappt":  dict(mouth=(.20, .05, .9), lid=(.02, .05), brow=(.09, 16)),
    "skeptisch": dict(mouth=(.15, .0, -.6), lid=(.36, .24), brow=(.0, -8)),
}

# Mimiken für die Einzelteile: drei Münder (zu, halb, offen), Lider, Brauen
FACES = {
    "ruhig":   dict(mouths=((.15, 0, .5), (.14, .055, .4), (.15, .11, .4)), lid=(.20, .18), brow=(.02, 3)),
    "froh":    dict(mouths=((.21, 0, 1.7), (.21, .06, 1.6), (.23, .115, 1.4)), lid=(.14, .26), brow=(.045, 5)),
    "lachen":  dict(mouths=((.23, .06, 1.7), (.24, .11, 1.5), (.25, .165, 1.2)), lid=(.62, .46), brow=(.06, 6)),
    "sauer":   dict(mouths=((.17, 0, -1.4), (.17, .06, -1.3), (.19, .115, -1.4)), lid=(.34, .20), brow=(-.03, -20)),
    "wut":     dict(mouths=((.20, .05, -1.2), (.21, .10, -1.1), (.22, .17, -.8)), lid=(.22, .24), brow=(-.035, -28)),
    "schreck": dict(mouths=((.09, .06, 0), (.11, .11, -.2), (.13, .175, -.3)), lid=(0, 0), brow=(.095, 14)),
    "traurig": dict(mouths=((.16, 0, -3.0), (.16, .05, -2.4), (.17, .10, -2.0)), lid=(.38, .10), brow=(.075, 32)),
    "skeptisch": dict(mouths=((.15, 0, -.6), (.14, .05, -.5), (.15, .10, -.3)), lid=(.42, .26), brow=(.0, -9), lift=.06),
    "muede":   dict(mouths=((.14, 0, -.9), (.14, .06, -.5), (.15, .13, -.2)), lid=(.60, .28), brow=(-.005, 12)),
    "frech":   dict(mouths=((.19, 0, 1.3), (.20, .055, 1.3), (.21, .11, 1.2)), lid=(.38, .26), brow=(.02, -7), lift=.075),
}

OLE = dict(name="Ole", skin="#e9a27c", blush="#d9604a", hair="#7a3b1c", iris="#3f8f6b",
           top="#2f8f8a", top2="#f0a23a", pants="#4a5a86", shoes="#d8472f", spots=True, hairstyle="wuschel", outfit="hoodie")
GERDA = dict(name="Gerda", skin="#eeb08f", blush="#dc6f62", hair="#d9d4d6", iris="#4b7fb5",
             top="#b8486c", top2="#f3e3c0", pants="#5d4a6b", shoes="#7c4a33", spots=False, hairstyle="dutt", outfit="weste", old=True, glasses="#c98a1e", lashes=True, brows="#9a9198")


HERBERT = dict(name="Herbert", skin="#e8a585", blush="#d2604e", hair="#c9c6c8", iris="#6b7f8c", brows="#b9b4b6",
               top="#7d8f4e", top2="#d9c9a0", pants="#6a5442", shoes="#4b3a30", spots=False, hairstyle="kranz",
               outfit="weste", old=True, moustache="#cfcacb")
LENA = dict(name="Lena", skin="#f0b592", blush="#e0705e", hair="#e0a63c", iris="#3f7fb8", brows="#a8742a",
            top="#e2584d", top2="#f6e2c2", pants="#3f6a8f", shoes="#f3efe6", spots=False, hairstyle="lang",
            outfit="hoodie", lashes=True)
MAYA = dict(name="Maya", skin="#8a5236", blush="#a8402f", hair="#2e1c18", iris="#6b4022", brows="#2e1a12",
            top="#e9b133", top2="#7a3f8f", pants="#5a3f7a", shoes="#e2607a", spots=False, hairstyle="afro",
            outfit="hoodie", lashes=True, earrings="#f0c04a")
BERND = dict(name="Bernd", skin="#eaa17f", blush="#d8553f", hair="#3a2a22", iris="#5a6b3a", brows="#33241c",
             top="#f1ece0", top2="#39456e", pants="#39456e", shoes="#2f2723", spots=False, hairstyle="tolle",
             outfit="anzug", tie="#c8342c", moustache="#3a2a22")
KIM = dict(name="Kim", skin="#e6b083", blush="#d8664e", hair="#1f1a22", iris="#5a3a22", brows="#1f1a22",
           top="#6f62c4", top2="#f0843c", pants="#3b3f4c", shoes="#58b894", spots=True, hairstyle="muetze",
           outfit="hoodie", cap="#f0843c")
AMINA = dict(name="Amina", skin="#d49a72", blush="#c85a48", hair="#2f7f9a", iris="#4a2f1c", brows="#2a1a14",
             top="#8f4f7a", top2="#f1d9c2", pants="#4a3a5c", shoes="#d9a02c", spots=False, hairstyle="tuch",
             outfit="weste", lashes=True)
PEOPLE = dict(ole=OLE, gerda=GERDA, herbert=HERBERT, lena=LENA, maya=MAYA, bernd=BERND, kim=KIM, amina=AMINA)


def _empty(name, loc, R=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location, e.rotation_euler, e.parent = loc, np.radians(R), parent
    return e


def folds(c, i0, i1, at, color=None, k=.05):
    """Falten im Kopftuch, von der Wange schräg zur anderen Schulter. Sie laufen an beiden Enden in den Stoff aus."""
    t = np.linspace(0, 1, 10)
    r = .008 + .034 * np.sin(np.pi * (.06 + .88 * t))
    for i in range(i0, i1):
        x, z = .43 - .02 * i - (.80 - .06 * i) * t, -.40 - .05 * i - (.13 + .10 * i) * np.sin(t * np.pi * .62)
        y = -.04 - (.40 + .025 * i) * np.sqrt(np.maximum(.04, 1 - (x / .54) ** 2))
        pts = np.stack([x, y, z], 1) + at
        for p, q, u, v in zip(pts, pts[1:], r, r[1:]):
            c.add(roll(p, q, u, v), color, k=k)


def drape(b, f):
    """Unterer Teil des Kopftuchs, gehört zum Körper, damit Hände und Gegenstände davor liegen."""
    b.add(ball((0, -.09, 1.33), (.43, .36, .17)), f["hair"], k=.012).add(ball((0, -.25, 1.18), (.31, .25, .21)), f["hair"], k=.05)
    folds(b, 1, 3, (0, -.02, 1.92), f["hair"], k=.04)


def _hair(kind, color, rng):
    c = Clay((-.9, -.8, -.85), (.9, .85, 1.15), .0125, color)
    if kind == "wuschel":
        c.add(ball((0, .06, .16), (.525, .475, .48)))
        c.carve(block((0, -.62, -.04), (.9, .42, .56), .1), k=.08)       # Gesicht frei
        c.carve(block((0, 0, -.62), (.9, .9, .42), .05), k=.05)
        n = 78
        for i in range(n):                                           # dicke gerollte Strähnen
            z = 1 - i / n * 1.12
            a = i * 2.39996
            s = np.sqrt(max(0, 1 - z * z))
            d = np.array([s * np.cos(a), s * np.sin(a), z])
            if d[1] < -.12 and d[2] < .80:
                continue
            p = d * (.5, .455, .47) + (0, .05, .17)
            side = np.cross(d, (0, 0, 1)) + rng.normal(0, .5, 3)
            tip = d * .45 + side * .75 + (0, -.15, .15 * max(d[2], 0) - .22)
            tip /= np.linalg.norm(tip)
            ln = rng.uniform(.13, .21)
            r = rng.uniform(.066, .092)
            m = p + (d * .75 + tip * .35) * ln * .6
            e = m + tip * ln * .55
            t = e + (tip * .7 + (0, -.05, -.55)) * ln * .4               # Spitze fällt leicht um
            c.add(roll(p, m, r, r), k=.012)
            c.add(roll(m, e, r, r * .86), k=.012)
            c.add(roll(e, t, r * .86, r * .58), k=.012)
    elif kind == "kranz":                                             # Glatze mit Haarkranz
        for x in (-1, 1):
            for i in range(9):
                a = np.radians(-8 + i * 13)
                p = np.array((x * np.cos(a) * .50, .06 + np.sin(a) * .42, .02 + .10 * np.sin(i * 1.9)))
                c.add(ball(p + (x * .03, 0, .04), (.10, .10, .13)), k=.03)
        c.add(roll((-.08, -.12, .575), (.10, -.24, .575), .026, .014), k=.01)
    elif kind == "lang":
        c.add(ball((0, .08, .15), (.56, .49, .50)))
        c.carve(ball((0, -.60, -.12), (.50, .52, .60)), k=.06)
        c.carve(block((0, 0, -.60), (.9, .9, .34), .05), k=.05)
        for x in (-1, 1):
            for i in range(6):                                        # lange Strähnen bis zur Schulter
                a = np.radians(i * 24 - 6)
                p = np.array((x * np.cos(a) * .54, .03 + np.sin(a) * .42, .30))
                m = p + (x * .05, 0, -.42)
                e = m + (x * (.02 + .05 * (i % 2)), -.03, -.34)
                c.add(roll(p, m, .10, .115), k=.03).add(roll(m, e, .115, .05), k=.03)
        for i in range(8):                                            # Pony, zur Seite gekämmt
            t = i / 7
            p = np.array((.16 - .60 * t, -.24 - .16 * np.sin(np.pi * min(1, t * 1.1 + .1)), .60 - .10 * t))
            c.add(roll((.14, -.14, .59), p + (-.03, -.05, -.10 - .10 * t), .075, .05), k=.02)
        for i in range(3):
            c.add(roll((.14, -.14, .59), (.30 + i * .10, -.32 + i * .10, .50 - i * .09), .075, .06), k=.02)
    elif kind == "afro":
        c.add(ball((0, .10, .32), (.70, .58, .60)))
        c.carve(ball((0, -.66, -.08), (.54, .62, .68)), k=.05)
        c.carve(block((0, 0, -.62), (.9, .9, .42), .05), k=.05)
        n = 150
        for i in range(n):                                            # Kugeln an Kugeln
            z = 1 - i / n * 1.45
            a = i * 2.39996
            s = np.sqrt(max(0, 1 - z * z))
            p = np.array((s * np.cos(a) * .69, .10 + s * np.sin(a) * .57, .32 + z * .59))
            if p[1] < -.10 and p[2] < .57:
                continue
            c.add(ball(p, rng.uniform(.075, .105)), k=.015)
    elif kind == "tolle":
        c.add(ball((0, .08, .15), (.525, .475, .485)))
        c.carve(ball((0, -.58, -.10), (.52, .5, .57)), k=.05)
        c.carve(block((0, 0, -.60), (.9, .9, .46), .05), k=.05)
        for i in range(7):                                            # nach hinten gekämmte Tolle
            x = -.33 + i * .11
            y = -.36 + abs(x) * .35
            c.add(roll((x, y, .55 - abs(x) * .22), (x * 1.05 + .03, y + .12, .76 - abs(x) * .4), .085, .095), k=.02)
            c.add(roll((x * 1.05 + .03, y + .12, .76 - abs(x) * .4), (x, .22, .66 - abs(x) * .3), .095, .07), k=.02)
    elif kind == "muetze":                                            # Strickmütze, vorne schaut Haar heraus
        c.add(ball((0, .06, .16), (.52, .47, .47)))
        c.carve(ball((0, -.58, -.10), (.50, .5, .55)), k=.05)
        c.carve(block((0, 0, -.62), (.9, .9, .46), .05), k=.05)
        for i in range(6):
            x = -.32 + i * .13
            c.add(roll((x, -.33 + abs(x) * .3, .50), (x - .05, -.45 + abs(x) * .45, .39), .06, .035), k=.015)
    elif kind == "tuch":                                              # Kopftuch
        band = "#f3d3a0"
        c.add(ball((0, .07, .11), (.59, .52, .585))).add(ball((0, .08, -.38), (.46, .40, .22)), k=.16)
        c.carve(ball((0, -.56, -.02), (.435, .46, .56)), k=.04)
        c.carve(ball((0, .0, 0), (.485, .46, .52)), k=.02)

        def over(a, w, h, lift=0.0):                                  # Punkt auf dem Tuch, a läuft einmal ums Gesicht
            x, z = w * np.cos(a), .0 + h * np.sin(a)
            q = max(.02, 1 - (x / .61) ** 2 - ((z - .10) / .62) ** 2)
            return np.array((x, .07 - .53 * np.sqrt(q) - lift, z))

        def lay(w, h, r, color=None, a0=-40, a1=220, n=22, lift=0.0, k=.012):
            pts = [over(np.radians(a0 + (a1 - a0) * i / n), w, h, lift) for i in range(n + 1)]
            for p, q in zip(pts, pts[1:]):
                c.add(roll(p, q, r), color, k=k)
        lay(.420, .490, .045, band, 0, 180)                           # helles Untertuch am Haaransatz
        lay(.470, .555, .060, a0=-62, a1=242, lift=.015, k=.03)       # Stoffkante rund ums Gesicht
        lay(.560, .640, .040, a0=35, a1=205, k=.07)
        c.add(ball((0, -.07, -.52), (.45, .38, .15)), k=.10)          # um den Hals, der Rest liegt auf dem Körper (drape)
        folds(c, 0, 1, (0, 0, 0), k=.06)
        c.add(ball((.33, -.43, -.46), (.055, .04, .055)), "#f0c04a", k=.006)      # Nadel
        for i in range(60):                                           # Tupfen
            z, a = .98 - i / 60 * 1.25, i * 2.39996
            q = np.sqrt(max(0, 1 - z * z))
            p = np.array((q * np.cos(a) * .62, .07 + q * np.sin(a) * .56, .11 + z * .615))
            if p[1] > -.30 or p[2] > .60:
                c.paint(ball(p, .045), band, .012)
    else:                                                            # Dutt
        c.add(ball((0, .07, .15), (.53, .475, .49)))
        c.carve(ball((0, -.56, -.08), (.52, .5, .56)), k=.06)
        c.carve(block((0, 0, -.62), (.9, .9, .42), .05), k=.05)
        for i in range(-7, 8):                                       # gekämmte Rillen zum Dutt
            a = i * .2
            x0 = np.array((np.sin(a) * .53, .0 - .24 * np.cos(a), .16 + .45 * np.cos(a)))
            c.add(roll(x0, (np.sin(a) * .20, .12, .66), .062, .045), k=.03)
        c.add(ball((0, .12, .76), (.23, .22, .19)), k=.03)
        for i in range(5):
            c.add(ring((0, .12, .68 + i * .045), .20 - abs(i - 1.5) * .025, .038, rot(6, 8 * (-1) ** i, 0)), k=.015)
    return c


def teeth(mood, mat, root, seed, my, mz):
    """Zähne und Zunge für einen offenen Mund bei (0, my, mz)."""
    w, op, bend = mood["mouth"]
    if op > 0:
        t = Clay((-.4, -.6, -.6), (.4, 0, .1), .008, "#f4ead2")
        n = 6
        for i in range(n):                                            # Zähne einzeln
            x = (i - (n - 1) / 2) * w * .29
            t.add(block((x, my + .045 + x * x * .9, mz + op * .74 + bend * x * x), (w * .14, .035, min(.06, op * .52)), .02), k=.006)
        t.object("Zähne", mat, .003, 0, seed=seed, parent=root)
        t = Clay((-.4, -.6, -.7), (.4, .1, .1), .01, "#d4575c")
        t.add(ball((0, my + .10, mz - op * .72), (w * .66, .16, op * .42), rot(-8), bend=bend * .5))
        t.carve(roll((0, my - .1, mz - op * .30), (0, my + .15, mz - op * .30), .012), k=.03)
        t.object("Zunge", mat, .006, .004, .1, seed, root)


def eyes(f, mood, mat, root, gaze, seed):
    """Glänzende Augäpfel mit dicken Knetlidern."""
    s = f.get("face", f["skin"])
    em = materials.eye(f["iris"])
    up, low = mood["lid"]
    for x in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.185)
        e = bpy.context.object
        e.name, e.parent, e.location = "Auge", root, (x * .195, -.375, .13)
        e.rotation_euler = np.radians((-gaze[1], 0, gaze[0] - x * 2))
        e.data.materials.append(em)
        bpy.ops.object.shade_smooth()
        l = Clay((-.26,) * 3, (.26,) * 3, .008, s)                       # Lider als Schalen
        for part, amount in ((1, up), (-1, low)):
            if amount <= 0:
                continue
            cap = Clay((-.26,) * 3, (.26,) * 3, .008, s)
            cap.add(ball((0, 0, 0), .226))
            edge = part * (.205 - amount * .36)
            tilt = rot(0, x * (5 if part > 0 else -4), 0)
            cap.carve(block(tilt @ np.array((0, 0, edge - part * .4)), (.5, .5, .4), .01, tilt), k=.02)
            l.d = np.minimum(l.d, cap.d)
        l.paint(ball((0, -.1, .2), (.25, .2, .08)), f["blush"], .15, .25)
        if up or low:
            l.object("Lid", mat, .004, .004, .1, seed + x, root).location = (x * .195, -.375, .13)


def brows(f, mood, mat, root, seed):
    hi, tilt = mood["brow"]
    b = Clay((-.55, -.75, 0), (.55, -.1, .75), .009, f.get("brows", f["hair"]))
    for x in (-1, 1):
        lift = hi + (mood.get("lift", 0) if x > 0 else 0)
        sl = np.tan(np.radians(-tilt)) * .13
        p0 = np.array((x * .07, -.515, .355 + lift - sl))
        p1 = np.array((x * .20, -.50, .385 + lift))
        p2 = np.array((x * .34, -.41, .355 + lift + sl))
        r = .034 if f.get("lashes") else .043
        b.add(roll(p0, p1, r * .85, r), k=.02).add(roll(p1, p2, r, r * .55), k=.02)
    b.object("Brauen", mat, .008, .008, .07, seed, root)


def _head(f, mood, mat, root, gaze, seed):
    s = f["skin"]
    w, op, bend = mood["mouth"]
    c = Clay((-.72, -.85, -.72), (.72, .6, .72), .0095, s)
    c.add(ball((0, .02, .10), (.50, .46, .49))).add(ball((0, -.03, -.24), (.455, .40, .34)), k=.15)
    for x in (-1, 1):
        c.add(ball((x * .27, -.27, -.17), (.16, .13, .14)), k=.12)      # Backen
        if f["hairstyle"] != "tuch":                                    # Ohren, unter dem Kopftuch nicht zu sehen
            c.add(ball((x * .53, .04, -.03), (.075, .12, .165), rot(0, x * 12, x * -20)), k=.03)
            c.carve(ball((x * .575, -.045, -.02), (.045, .07, .10), rot(0, x * 12, x * -20)), k=.03)
        c.carve(ball((x * .195, -.36, .13), .20), k=.03)
    c.add(ball((0, -.37, -.47), (.13, .08, .08)), k=.10)                # Kinn
    my = -.425
    mz = -.29
    if op > 0:
        c.add(ball((0, my + .11, mz - op * .45), (w + .07, .20, op * .9 + .10)), k=.12)   # Kinn geht mit auf
        c.add(ball((0, my + .02, mz), (w + .055, .075, op + .05), bend=bend), k=.05)
        c.carve(ball((0, my - .06, mz), (w, .30, op), bend=bend), "#4a0f12", k=.025)
    else:
        xs = np.linspace(-w, w, 9)
        pts = [np.array((x, my - .035 + x * x * 1.1, mz + bend * x * x)) for x in xs]
        c.add(ball((0, my + .03, mz - .035), (w * .75, .06, .05), bend=bend), k=.05)   # Unterlippe
        for a, b in zip(pts, pts[1:]):
            c.carve(roll(a, b, .02), "#8a3a2c", k=.02)
    for x in (-1, 1):
        c.paint(ball((x * .30, -.36, -.17), (.13, .12, .10)), f["blush"], .16, .42)
        c.paint(ball((x * .60, 0, -.03), (.08, .14, .17)), f["blush"], .12, .4)
    nose = ball((0, -.53, -.07), (.125, .135, .115))
    c.add(nose, k=.045).paint(ball((0, -.62, -.08), (.12, .1, .1)), f["blush"], .14, .5)
    for x in (-1, 1):
        c.carve(ball((x * .05, -.60, -.165), (.024, .04, .02)), "#7d3426", k=.02)
    if f["spots"]:                                                    # Pickel und Sommersprossen
        for x, z in ((.33, -.21), (-.24, -.12), (-.37, -.25), (.36, -.30), (.10, -.47)):
            y = -np.sqrt(max(0.02, 1 - (x / .5) ** 2 - ((z - .1) / .60) ** 2)) * .45 - (.045 if z < 0 else .02)
            c.add(ball((x, y, z), .030), "#cf5040", k=.02)
    elif f.get("old"):                                                 # Lachfalten
        for x in (-1, 1):
            c.carve(roll((x * .17, -.50, -.14), (x * .27, -.42, -.27), .012), k=.03)
            for i in range(3):
                c.carve(roll((x * .40, -.29, .10 - i * .05), (x * .47, -.17, .13 - i * .08), .008), k=.02)
        for i in range(2):
            c.carve(roll((-.16, -.40, .39 + i * .05), (.16, -.40, .39 + i * .05), .009), k=.025)
    c.object("Kopf", mat, .014, .019, .15, seed, root)

    teeth(mood, mat, root, seed, my, mz)
    eyes(f, mood, mat, root, gaze, seed)
    brows(f, mood, mat, root, seed)
    h = _hair(f["hairstyle"], f["hair"], np.random.default_rng(seed))
    h.object("Haare", mat, .006, .010, .09, seed, root)
    _extras(f, mood, mat, root, seed)


def _extras(f, mood, mat, root, seed):
    """Brille, Schnurrbart, Wimpern, Ohrringe, Stirnband, Mütze."""
    if f.get("glasses"):
        g = Clay((-.6, -.8, -.25), (.6, .1, .5), .008, f["glasses"])
        for x in (-1, 1):
            g.add(ring((x * .205, -.575, .11), .205, .020, rot(90, 0, x * 7)), k=.01)
            g.add(roll((x * .41, -.55, .13), (x * .55, -.02, .10), .016), k=.01)
        g.add(roll((-.02, -.60, .13), (.02, -.60, .13), .018), k=.01)
        g.object("Brille", mat, .002, .002, .08, seed, root)
    if f.get("moustache"):
        op = mood["mouth"][1]
        b = Clay((-.4, -.8, -.45), (.4, -.3, .05), .008, f["moustache"])
        for x in (-1, 1):
            b.add(roll((x * .03, -.53, -.185), (x * .15, -.53, -.205 - op * .1), .052, .055), k=.02)
            b.add(roll((x * .15, -.53, -.205 - op * .1), (x * .29, -.45, -.25 - op * .2), .055, .02), k=.02)
        b.object("Bart", mat, .006, .008, .06, seed, root)
    if f.get("lashes"):
        up = mood["lid"][0]
        w = Clay((-.5, -.8, -.1), (.5, -.1, .5), .007, "#1d1413")
        for x in (-1, 1):
            z = .13 + .205 - max(up, .04) * .36
            for i in range(3):
                a = np.radians(28 + i * 21)
                r0 = np.sqrt(max(.0, .222 ** 2 - (z - .13) ** 2))
                p = np.array((x * (.195 + np.sin(a) * r0), -.375 - np.cos(a) * r0, z))
                w.add(roll(p, p + (x * (.035 + i * .016), -.03, .045), .014, .007), k=.006)
        w.object("Wimpern", mat, 0, 0, seed=seed, parent=root)
    if f.get("earrings"):
        g = Clay((-.7, -.2, -.45), (.7, .2, 0), .007, f["earrings"])
        for x in (-1, 1):
            g.add(ring((x * .60, -.03, -.27), .065, .018, rot(90)), k=.005)
        g.object("Ohrringe", mat, .001, 0, seed=seed, parent=root)
    if f.get("cap"):
        g = Clay((-.75, -.7, .1), (.75, .75, 1.2), .0115, f["cap"])
        g.add(ball((0, .06, .34), (.60, .54, .50))).carve(block((0, 0, -.12), (.9, .9, .52), .02), k=.02)
        for i in range(30):                                           # Rippen
            a = i * np.pi / 15
            d = np.array((np.cos(a), np.sin(a), 0))
            g.add(roll(d * (.575, .515, 0) + (0, .06, .38), d * (.40, .36, 0) + (0, .06, .74), .040, .030), k=.012)
            g.add(roll(d * (.60, .54, 0) + (0, .06, .36), d * (.60, .54, 0) + (0, .06, .47), .050), "#f7e6c8", k=.012)
        g.add(ball((0, .06, .90), .13), "#f7e6c8", k=.02)
        for i in range(16):
            a, z = i * 2.4, 1 - i / 8
            q = np.sqrt(max(0, 1 - z * z))
            g.add(ball((np.cos(a) * q * .11, .06 + np.sin(a) * q * .11, .90 + z * .11), .042), "#f7e6c8", k=.008)
        g.object("Mütze", mat, .005, .006, .08, seed, root).location = (0, .03, .07)


def _hand(c, wrist, direction, palm, bend, thumb, color):
    """Hand mit vier dicken Fingern. direction = Fingerrichtung, palm = Handflächen-Normale,
    bend = Krümmung 0..1 oder "zeigen" (Zeigefinger gestreckt)."""
    u = np.asarray(direction, float) / np.linalg.norm(direction)
    n = np.asarray(palm, float) - np.dot(palm, u) * u
    n /= np.linalg.norm(n)
    s = np.cross(u, n) * thumb
    w = np.asarray(wrist, float)
    c.add(roll(w, w + u * .10, .068, .085), color, k=.02)
    c.add(roll(w + u * .11 - s * .035, w + u * .11 + s * .035, .07), color, k=.04)
    for i in range(3):
        o = (i - 1) * .062
        curl = (0 if i == 2 else 1) if bend == "zeigen" else bend
        a = w + u * .15 + s * o
        b = a + u * .085 + n * curl * .04 + s * o * .25
        e = b + u * (.12 if bend == "zeigen" else .07) * (1 - curl) + n * curl * .09 - u * max(0, curl - .6) * .10
        c.add(roll(a, b, .040, .038), color, k=.012).add(roll(b, e, .038, .034), color, k=.012)
    a = w + u * .06 + s * .07
    c.add(roll(a, a + u * .06 + s * .09 + n * .02, .042, .036), color, k=.02)


REST_LEGS = ((0, 0, 0), (0, 0, 0))


def build(f, mood="froh", loc=(0, 0, 0), turn=0, head=(0, 0, 0), gaze=(0, 0), arms=None, seed=1, mat=None, legs=REST_LEGS):
    """arms: je Seite (Ellenbogen, Handgelenk, Fingerrichtung, Handfläche, Krümmung); Seite +x zuerst."""
    mat = mat or materials.clay("Knete Figur")
    root = _empty(f["name"], loc, (0, 0, turn))
    hr = _empty(f["name"] + " Kopf", (0, -.04, 1.93), head, root)
    f.get("make_head", _head)(f, MOODS[mood], mat, hr, gaze, seed)
    body(f, mat, root, arms, legs, seed)
    return root


def body(f, mat, root, arms=None, legs=REST_LEGS, seed=1):
    """Körper ohne Kopf. legs: je Fuß Versatz (seitlich, tief, hoch), Seite +x zuerst."""
    arms = arms or [((.58, -.02, .98), (.56, -.16, .70), (0, -.1, -1), (-1, 0, 0), .4),
                    ((-.58, -.02, .98), (-.56, -.16, .70), (0, -.1, -1), (1, 0, 0), .4)]
    outfit = f["outfit"]
    oma = outfit == "weste"
    b = Clay((-1.35, -1.1, .35), (1.35, .7, 2.2), .0125, f["top"])
    b.add(ball((0, 0, .92), (.42, .36, .40))).add(ball((0, 0, 1.22), (.335, .275, .30)), k=.15)
    b.add(ball((0, -.10, .86), (.33, .30, .26)), k=.12)                 # Bauch
    hem = f["top2"] if outfit in ("hoodie", "raumanzug", "roboter") else f["top"]
    b.add(ring((0, -.01, .60), .345, .062, squash=.88), hem, k=.02)     # Bund
    for i, (el, wr, *_r) in enumerate(arms):
        x = 1 if i == 0 else -1
        sh = np.array((x * .29, 0, 1.32))
        el, wr = np.array(el), np.array(wr)
        b.add(roll(sh, el, .135, .118), k=.05).add(roll(el, wr, .118, .105), k=.04)
        ax = (wr - el) / np.linalg.norm(wr - el)
        for t in (0.0, .055):                                         # Bündchen
            b.add(roll(wr + ax * t, wr + ax * (t + .012), .128 - t * .2), hem, k=.008)
        side = np.cross(el - sh, wr - el)
        if np.linalg.norm(side) > .01:                                # Falten im Ellenbogen
            for t in (-.05, .04):
                q = el + (wr - el) * .1 + ax * t
                b.carve(ring(q, .125, .010, _align(ax)), k=.03)
    if oma:
        b.paint(ball((0, -.30, 1.0), (.055, .3, .5)), f["top2"], .02)
        for i in range(4):
            z = .74 + i * .17
            y = -.41 + max(0, z - .9) * .28
            b.add(ball((.085, y, z), (.036, .025, .036)), "#f0c04a", k=.008)
        b.add(ring((0, -.02, 1.46), .20, .06, rot(8), .9), f["top2"], k=.02)
        for i in range(0 if f["hairstyle"] == "tuch" else 11):        # Perlenkette
            a = np.radians(-90 + (i - 5) * 15)
            b.add(ball((np.cos(a) * .27, np.sin(a) * .28 - .02, 1.40 - .05 * np.cos(np.radians((i - 5) * 18))), .036), "#f6efe2", k=.004)
    elif outfit in ("raumanzug", "roboter"):
        import scifi
        scifi.dress(b, f)
    elif outfit == "anzug":                                           # Hemd, Hosenträger, Krawatte
        for x in (-1, 1):
            for z0, z1 in ((.62, .90), (.90, 1.16), (1.16, 1.36)):
                ys = [-(.36 * np.sqrt(max(.05, 1 - ((z - .92) / .52) ** 2)) + .035) for z in (z0, z1)]
                b.add(roll((x * .20, ys[0], z0), (x * .19, ys[1], z1), .032), f["top2"], k=.006)
            b.add(roll((x * .02, -.30, 1.37), (x * .20, -.17, 1.45), .058, .045), k=.02)    # Kragen
        b.add(ball((0, -.345, 1.31), (.052, .04, .05)), f["tie"], k=.01)
        b.add(roll((0, -.35, 1.27), (0, -.405, 1.02), .034, .062), f["tie"], k=.01)
        b.add(roll((0, -.405, 1.02), (0, -.425, .84), .062, .012), f["tie"], k=.01)
        b.add(ring((0, -.01, .585), .35, .05, squash=.88), "#2b221e", k=.01)
        b.add(block((0, -.345, .585), (.05, .03, .045), .015), "#e0b23c", k=.005)
    else:
        b.paint(block((0, 0, 1.115), (2, 2, .045), .01), f["top2"], .012)  # Streifen
        b.add(ring((0, .07, 1.40), .34, .10, rot(-20), .92), k=.03)     # Kapuze
        b.add(ball((0, .34, 1.32), (.34, .17, .24)), k=.06)
        b.add(block((0, -.375, .80), (.215, .045, .105), .04, rot(-6)), k=.012)  # Bauchtasche
        for x in (-1, 1):
            b.carve(roll((x * .235, -.40, .90), (x * .20, -.44, .74), .014), k=.015)
            b.add(roll((x * .10, -.30, 1.33), (x * .115, -.335, 1.10), .021), "#f4ead2", k=.006)
            b.add(ball((x * .117, -.345, 1.07), .034), "#f4ead2", k=.006)
    if f["hairstyle"] == "tuch":
        drape(b, f)
    b.object("Oberteil", mat, .012, .014, .15, seed + 20, root)

    h = Clay((-1.5, -1.4, .3), (1.5, .7, 2.5), .0125, f["skin"])
    for i, (el, wr, di, pa, cu) in enumerate(arms):
        ax = (np.array(wr) - el) / np.linalg.norm(np.array(wr) - el)
        _hand(h, np.array(wr) + ax * .06, di, pa, cu, 1 if i == 0 else -1, f["skin"])
    h.add(roll((0, .0, 1.35), (0, 0, 1.6), .15), k=.05)                  # Hals
    h.object("Hände", mat, .005, .007, .09, seed + 30, root)

    p = Clay((-.75, -.7, -.02), (.75, .5, .95), .0125, f["pants"])
    p.add(ball((0, 0, .60), (.35, .30, .20)))
    for x, lg in zip((1, -1), np.array(legs, float)):
        foot = np.array((x * .19, 0, .17)) + lg
        knee = np.array((x * .18, -.02, .35)) + lg * (.6, .5, .55) + (0, -.35 * lg[2], 0)
        p.add(roll((x * .17, 0, .52), knee, .155, .150), k=.05).add(roll(knee, foot, .150, .145), k=.04)
        p.add(ring(foot - (0, 0, .035), .115, .045), k=.02)
        p.carve(ring(knee - (0, 0, .03), .155, .012, rot(10 * x)), k=.03)
    p.object("Hose", mat, .010, .012, .14, seed + 40, root)
    for x, lg in zip((1, -1), np.array(legs, float)):
        s = Clay((-.55, -.6, -.05), (.55, .4, .35), .0125, f["shoes"])
        s.add(ball((x * .215, -.13, .125), (.15, .24, .12), rot(0, 0, x * 14)))
        s.add(ball((x * .195, .02, .14), (.13, .14, .12)), k=.04)
        s.add(ball((x * .213, -.085, .04), (.175, .295, .062), rot(0, 0, x * 14)), "#f1e6cf", k=.008)
        for i in range(3):
            s.add(roll((x * .22 - .035, -.12 - i * .05, .236 - i * .012), (x * .22 + .035, -.12 - i * .05, .236 - i * .012), .018), "#f1e6cf", k=.006)
        s.object("Schuh", mat, .005, .004, .1, seed + 50 + x, root).location = lg


def _align(ax):
    """Drehmatrix, deren z-Achse auf ax zeigt."""
    z = ax / np.linalg.norm(ax)
    x = np.cross((0, 1, 0) if abs(z[1]) < .9 else (1, 0, 0), z)
    x /= np.linalg.norm(x)
    return np.c_[x, np.cross(z, x), z]
