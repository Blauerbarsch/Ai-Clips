"""Was im Raum steht, in genau der Anzahl aus dem Text: zwölf Schaufensterpuppen, drei Hunde, ein Auto.

Jede Bau-Funktion (p, i) baut Nummer i auf den Boden (z = 0), Vorderseite nach -y, in der Größe neben den Figuren (Erwachsene etwa 2,7 hoch).
Ab vier Stück entsteht ein Block aus Reihen, die nach hinten höher stehen. So ist jedes einzelne zu sehen und zu zählen."""
from spiel import *  # noqa: F401,F403

BUNT = ("#c9403e", "#3f7fd0", "#e8b030", "#4f9a58", "#8458c8", "#e07a32", "#2f9a98", "#e878a4")


def _starr(look, i, haltung, zu="ruhig0"):
    f = figur(look, (0, 0, 0), 0, None, (zu,), i)
    f.set({"zu": 0, **haltung}, 0, 0, i)
    f.mouth(zu)
    f.root["augen"] = [o.name for o in f.eye]
    return f.root


def _fest(p, r):
    """Aus einer beweglichen Figur wird ein festes Ding."""
    r.parent = p
    for o in (r, *r.children_recursive):
        if "frei" in o:
            del o["frei"]
    for n in r["augen"]:                    # die Iris rechnet mit den eigenen Koordinaten des Augapfels, er bleibt darum ein eigenes Ding
        bpy.data.objects[n]["frei"] = 1


def mannequin(p, i):
    """Schaufensterpuppe: elfenbeinweiß, ohne Gesicht, steif, auf einer runden Platte."""
    H = (dict(aLo=16, eL=-50, aRo=12, eR=-8, hz=14), dict(aRo=40, eR=-95, aLo=14, eL=-10, hz=-12), dict(aLx=-50, eL=-60, aRo=18, eR=-12), dict(aLo=34, eL=-88, aRo=34, eR=-88))[i % 4]
    r = _starr(dict(kind="mannequin", color=("red", "teal", "yellow", "purple", "white", "orange")[i % 6]), i, H)
    _fest(p, r)
    r.location.z, r.scale = .05, (.80,) * 3
    cyl(.38, .025, P("#3a3d48", .3, .4), p, (0, 0, .025), bev=.01)


def doll(p, i):
    """Stoffpuppe mit Knopfaugen, reicht einem Erwachsenen bis zur Hüfte."""
    e = empty((0, 0, .86), (0, 0, 0), p, 1.8)
    puppe(e, "", ("#a84a5a", "#3f6fb0", "#4f8a58", "#8458a8", "#c98a30")[i % 5], ("#8a4a24", "#e0a83a", "#30262a", "#b8482a")[i % 4])


def person(p, i):
    kind = ("man", "woman", "oldman", "woman", "man", "oldwoman")[i % 6]
    hair = {"man": ("short", "spiky", "cap"), "woman": ("long", "bun", "curly"), "oldman": ("bald",), "oldwoman": ("bun",)}[kind]
    r = _starr(dict(kind=kind, hair=hair[i // 2 % len(hair)], hair_color="gray" if "old" in kind else ("brown", "black", "blond", "red")[i % 4],
                    skin=("light", "tan", "brown", "pale", "dark")[i % 5], color=tuple(FARBE)[i * 5 % 12]), i, dict(aLo=10, aRo=10, hz=8 * sin(i * 2)))
    _fest(p, r)


def child(p, i):
    kind = ("boy", "girl")[i % 2]
    r = _starr(dict(kind=kind, hair=(("short", "messy", "cap") if kind == "boy" else ("braids", "long", "bun"))[i // 2 % 3], hair_color=("brown", "blond", "black", "red")[i % 4],
                    skin=("light", "tan", "pale", "brown")[i % 4], color=tuple(FARBE)[i * 5 % 12]), i, dict(hz=8 * sin(i * 2)))
    _fest(p, r)


def shadow(p, i):
    _fest(p, _starr(dict(kind="shadow"), i, dict(aLo=6, aRo=6)))


def clown(p, i):
    f = _starr(dict(kind=("man", "woman")[i % 2], hair="curly", hair_color=("red", "blue", "pink")[i % 3], skin="pale", color=("yellow", "red", "teal", "purple")[i % 4], stripes=1), i,
               dict(aLo=26, eL=-60, aRo=20, hz=9 * sin(i * 2)), "lacht0")
    k = bpy.data.objects[f["augen"][0]].parent.parent
    sphere(.10, P("#e0302a", .3, .5), k, (0, -.46, -.05))
    for x in (-1, 1):
        box((.20, .10, .13), P(("#e0302a", "#3f7fd0")[i % 2], .8), f, (x * .20, -.30, 1.66), bev=.06)
    _fest(p, f)


def pizza(p, i):
    """Pizzakartons übereinander, oben offen."""
    B, z = P("#efe2c8", .85), 0
    for k in range(1 + i % 2):
        box((.36, .36, .05), B, p, (0, 0, z + .05), (0, 0, 7 * sin(i + k * 2)), bev=.012)
        z += .11
    box((.36, .02, .34), B, p, (0, .37, z + .30), (-12, 0, 0), bev=.012)
    cyl(.32, .025, P("#d89a48", .8), p, (0, 0, z + .02), bev=.02)
    cyl(.27, .012, P("#f0c85a", .5, .2), p, (0, 0, z + .05), bev=.01)
    for k in range(6):
        cyl(.055, .008, P("#b8322a", .5, .2), p, (.17 * math.cos(k * 1.05), .17 * sin(k * 1.05), z + .066), bev=0)


def _tier(p, i, fell, ohr, schnauze, s, schwanz):
    """Sitzendes Tier: großer Kopf, runder Körper."""
    e = empty((0, 0, 0), (0, 0, 14 * sin(i * 2.3)), p, s)
    F, B, D = P(fell, .85), P(mix2(fell, "#ffffff", .55), .85), P("#1b1518", .3, .4)
    sphere(.40, F, e, (0, .12, .42), s=(.86, .95, 1.05))
    sphere(.27, B, e, (0, -.17, .44), s=(.8, .5, 1.1))
    for x in (-1, 1):
        cyl(.10, .20, F, e, (x * .17, -.22, .20), bev=.07)
        sphere(.12, B, e, (x * .17, -.29, .09), s=(1, 1.2, .7))
        ohr(e, x, F)
        sphere(.075, P("#ffffff", .2, .4), e, (x * .15, -.45, 1.10), s=(1, .55, 1.2))
        sphere(.050, D, e, (x * .15, -.485, 1.10), s=(1, .5, 1.25))
        sphere(.013, P("#ffffff", .3, emit=2.5), e, (x * .15 + .02, -.512, 1.13))
    box((.36, .31, .30), F, e, (0, -.12, 1.03), bev=.2, seg=8)
    sphere(schnauze, B, e, (0, -.42, .93), s=(1.1, .8, .75))
    sphere(.045, D, e, (0, -.42 - schnauze * .8, .97), s=(1.3, .8, .9))
    wire(schwanz, .06, F, e)


def dog(p, i):
    def ohr(e, x, F):
        box((.07, .12, .20), P("#5a3a24", .85), e, (x * .38, -.08, 1.05), (0, -x * 12, 0), bev=.065)
    _tier(p, i, ("#c98f52", "#8a5f3c", "#e8d8bc", "#6a6470")[i % 4], ohr, .17, 1.0, [(0, .45, .25), (.10, .62, .45), (.18, .66, .72)])


def cat(p, i):
    def ohr(e, x, F):
        cyl(.12, .11, F, e, (x * .22, -.10, 1.40), (0, x * 12, 0), r2=.01, bev=0)
        cyl(.07, .07, P("#e8a0a0", .8), e, (x * .22, -.155, 1.385), (0, x * 12, 0), r2=.008, bev=0)
    _tier(p, i, ("#e09a4a", "#5a5a66", "#efe6da", "#2c2a34")[i % 4], ohr, .11, .82, [(0, .45, .15), (.35, .50, .12), (.52, .30, .16), (.50, .10, .25)])


def rat(p, i):
    F, R_ = P(("#7a7480", "#5f5a66", "#94826e")[i % 3], .9), P("#e8a0a8", .7)
    e = empty((0, 0, 0), (0, 0, 50 * sin(i * 2.1 + 1)), p, 1.1)
    sphere(.26, F, e, (0, .10, .24), s=(.8, 1.3, .9))
    sphere(.17, F, e, (0, -.28, .30), s=(.85, 1.3, .9))
    sphere(.035, R_, e, (0, -.51, .28))
    for x in (-1, 1):
        sphere(.09, R_, e, (x * .13, -.20, .44), s=(1, .4, 1))
        sphere(.032, P("#120e12", .2, .5), e, (x * .10, -.40, .37))
    wire([(0, .42, .15), (.10, .70, .06), (-.05, .95, .05), (.10, 1.15, .05)], .028, R_, e)


def spider(p, i):
    F = P("#1d1a22", .5, .2)
    e = empty((0, 0, 0), (0, 0, 40 * sin(i * 1.9)), p, 1.0)
    sphere(.24, F, e, (0, .22, .36), s=(1, 1.15, .95))
    sphere(.15, F, e, (0, -.10, .30))
    for x in (-1, 1):
        for y in (0, 1):
            sphere(.03, P("#ff3a30", .3, emit=3), e, (x * (.045 + .035 * y), -.23, .33 + .05 * y))
        for k in range(4):
            a = -.7 + k * .47
            wire([(x * .1, -.08 + .04 * k, .30), (x * .42, a * .55, .62), (x * .74, a, .02)], .026, F, e)


def bird(p, i):
    F = P(("#22222c", "#2c2a36")[i % 2], .6, .2)
    e = empty((0, 0, 0), (0, 0, 30 * sin(i * 2.7)), p, 1.15)
    sphere(.21, F, e, (0, .06, .36), (28, 0, 0), s=(.85, .95, 1.25))
    sphere(.15, F, e, (0, -.12, .66))
    cyl(.05, .09, P("#e0a030", .5), e, (0, -.30, .65), (90, 0, 0), r2=.006, bev=0)
    box((.09, .20, .025), F, e, (0, .34, .24), (-28, 0, 0), bev=.02)
    for x in (-1, 1):
        sphere(.03, P("#fff4d0", .3, emit=1.5), e, (x * .08, -.235, .70))
        box((.03, .16, .17), F, e, (x * .19, .10, .38), (28, 0, 0), bev=.028)
        cyl(.018, .08, P("#e0a030", .5), e, (x * .08, .02, .08), bev=0)


def car(p, i):
    """Kleines rundes Auto von vorn schräg."""
    C, G, D = P(BUNT[i % 8], .3, .5), P("#9fc8e8", .15, .6), P("#23252e", .7)
    e = empty((0, 0, 0), (0, 0, 24), p)
    box((.86, 1.55, .34), C, e, (0, 0, .62), bev=.20)
    box((.72, .82, .34), C, e, (0, .18, 1.12), bev=.22)
    box((.60, .04, .22), G, e, (0, -.60, 1.14), (-20, 0, 0), bev=.05)
    for x in (-1, 1):
        box((.03, .60, .19), G, e, (x * .71, .18, 1.16), bev=.03)
        sphere(.13, mat("licht", "#fff3c0", .3, emit=2.5), e, (x * .56, -1.50, .72), s=(1, .4, 1))
        for y in (-.95, .95):
            cyl(.32, .12, D, e, (x * .80, y, .32), (0, 90, 0), bev=.06)
            cyl(.16, .13, P("#cfd4dc", .3, metal=.7), e, (x * .80, y, .32), (0, 90, 0), bev=.02)
    box((.80, .06, .10), P("#d8dce4", .3, .3), e, (0, -1.54, .42), bev=.05)


def chair(p, i):
    stuhl(p, (0, 0, 0), ("#8a5a34", "#7a4a2c")[i % 2])


def table(p, i):
    H = P("#8a5a34", .5, .1)
    box((.72, .48, .05), H, p, (0, 0, 1.05), bev=.03)
    for x in (-1, 1):
        for y in (-1, 1):
            box((.05, .05, .50), H, p, (x * .62, y * .38, .50), bev=.02)


def candle(p, i):
    h = .22 + .08 * (i % 3)
    cyl(.20, .02, P("#d9a441", .3, metal=1), p, (0, 0, .02))
    cyl(.10, h, P("#f3ead2", .6, sss=.2), p, (0, 0, .04 + h), bev=.03)
    sphere(.055, mat("flamme", "#ffd27a", .5, emit=16, emitcol="#ffae4a"), p, (0, 0, .15 + 2 * h), s=(.8, .8, 1.7))


def bottle(p, i):
    G = P(("#2f6a48", "#7a4424", "#3a5a7a")[i % 3], .15, .6)
    cyl(.15, .30, G, p, (0, 0, .30), bev=.05)
    cyl(.055, .14, G, p, (0, 0, .72), bev=.02)
    cyl(.155, .13, P("#f3e8cc", .8), p, (0, 0, .30), bev=0)


def clock(p, i):
    """Wanduhr auf einem Ständer, alle zeigen dieselbe Zeit."""
    cyl(.05, .65, P("#5a3420", .5), p, (0, .04, .65))
    cyl(.28, .03, P("#5a3420", .5), p, (0, .04, .03))
    cyl(.38, .07, P(("#c9403e", "#d9a441", "#3f7fd0", "#4f9a58")[i % 4], .4, .3), p, (0, 0, 1.55), (90, 0, 0))
    cyl(.31, .075, P("#fbf6e6", .6), p, (0, -.005, 1.55), (90, 0, 0), bev=0)
    box((.10, .008, .018), P("#1a1a1a"), p, (.09, -.09, 1.55), bev=0)
    box((.015, .008, .125), P("#1a1a1a"), p, (0, -.09, 1.67), bev=0)


def book(p, i):
    rng, z = np.random.default_rng(i), 0
    for k in range(4):
        box((.27, .20, .055), P(BUNT[(i * 3 + k) % 8], .7), p, (0, 0, z + .055), (0, 0, rng.uniform(-14, 14)), bev=.012)
        box((.255, .19, .04), P("#f4ecd8", .9), p, (.02, -.016, z + .055), (0, 0, 0), bev=0)
        z += .112


def grave(p, i):
    S = P(("#8a8f98", "#7c818c")[i % 2], .9, noise=(20, 2), bump=.2)
    e = empty((0, 0, 0), (3 * sin(i * 3), 5 * sin(i * 2), 0), p)
    box((.42, .11, .42), S, e, (0, 0, .42), bev=.03)
    cyl(.42, .11, S, e, (0, 0, .82), (90, 0, 0), bev=.03)
    for z, b in ((.84, .20), (.70, .26), (.58, .16)):
        box((b, .006, .022), P("#4a4e58"), e, (0, -.114, z), bev=0)
    box((.46, .55, .06), P("#5a4636", .95), p, (0, -.50, .04), bev=.05)


def balloon(p, i):
    F = P(BUNT[i % 8], .2, .7)
    z = 1.9 + .25 * sin(i * 2.2)
    sphere(.34, F, p, (0, 0, z), s=(1, 1, 1.18))
    cyl(.05, .04, F, p, (0, 0, z - .42), r2=.02, bev=0)
    wire([(0, 0, z - .45), (.05, 0, z * .5), (-.04, 0, .35), (0, 0, .06)], .008, P("#e8e8ee"), p)
    box((.09, .09, .06), P("#e8b030", .5), p, (0, 0, .06), bev=.02)


def door(p, i):
    """Freistehende Tür im Rahmen."""
    H, W = P(BUNT[(i * 3) % 8], .5, .1), P("#e9dcc2", .6)
    box((.56, .06, 1.22), H, p, (0, 0, 1.24), bev=.02)
    for x in (-1, 1):
        box((.06, .10, 1.30), W, p, (x * .62, 0, 1.30), bev=.02)
    box((.68, .10, .06), W, p, (0, 0, 2.58), bev=.02)
    for z, h in ((.66, .34), (1.72, .50)):
        box((.36, .02, h), P(mix2(BUNT[(i * 3) % 8], "#000000", .2), .5), p, (0, -.06, z), bev=.015)
    sphere(.055, P("#d9a441", .3, metal=1), p, (.42, -.11, 1.15))


def picture(p, i):
    """Bild auf einer Staffelei, darauf ein Gesicht."""
    H = P("#5a3420", .5)
    for x in (-1, 1):
        box((.03, .03, .85), H, p, (x * .30, .08, .84), (6, x * 7, 0), bev=.01)
    box((.46, .04, .56), P("#d9a441", .4, .3), p, (0, 0, 1.42), bev=.03)
    box((.39, .01, .49), P(("#6a7f94", "#8a6a5a", "#5f7a62", "#7a6488")[i % 4], .8), p, (0, -.036, 1.42), bev=0)
    sphere(.18, P(tuple(HAUT.values())[i % 5]), p, (0, -.045, 1.48), s=(1, .08, 1.15))
    sphere(.20, P(tuple(HAAR.values())[i % 5]), p, (0, -.043, 1.60), s=(1, .08, .75))
    box((.24, .01, .10), P(BUNT[i % 8]), p, (0, -.045, 1.10), bev=.008)
    for x in (-1, 1):
        sphere(.022, P("#16161c"), p, (x * .065, -.062, 1.49), s=(1, .3, 1))


def pumpkin(p, i):
    for k in range(7):
        a = k * 2 * pi / 7
        sphere(.24, P("#e07a26", .6, .15), p, (.15 * math.cos(a), .15 * sin(a), .28), s=(.8, .8, 1.1))
    cyl(.04, .09, P("#5a7a34", .8), p, (0, 0, .58), r2=.03)
    for x in (-1, 1):
        box((.055, .02, .045), mat("glueh", "#ffd050", .5, emit=6, emitcol="#ffb030"), p, (x * .12, -.335, .36), (0, 45, 0), bev=0)
    box((.13, .02, .03), mat("glueh2", "#ffd050", .5, emit=6, emitcol="#ffb030"), p, (0, -.345, .20), bev=.01)


def egg(p, i):
    sphere(.20, P(("#f6ead2", "#e8c8a0", "#fbf6ea")[i % 3], .5, .15), p, (0, 0, .26), s=(1, 1, 1.3))


def plant(p, i):
    cyl(.22, .20, P("#b8643c", .8), p, (0, 0, .20), r2=.27)
    for k in range(9):
        a, h = k * 2.4, .55 + .10 * (k % 3)
        wire([(0, 0, .38), (.15 * math.cos(a), .15 * sin(a), .38 + h * .7), (.38 * math.cos(a), .38 * sin(a), .38 + h * .75)], .05, P(("#4f9a58", "#3f8048")[k % 2], .7), p, taper=[1, 1.2, .1])


def suitcase(p, i):
    C = P(("#8a4a2c", "#3f6f8a", "#6a7a48", "#a8484a")[i % 4], .6, .15)
    box((.44, .16, .33), C, p, (0, 0, .36), bev=.05)
    for x in (-.26, .26):
        box((.03, .165, .335), P("#3a241a", .6), p, (x, 0, .36), bev=.01)
    wire([(-.12, 0, .68), (-.10, 0, .78), (.10, 0, .78), (.12, 0, .68)], .025, P("#3a241a", .5), p)


def _aus(name, s):
    """Ein Ding, das sonst in der Hand liegt, größer und auf dem Boden."""
    def bau(p, i):
        o = ding(name)[0]
        o.parent, o.scale = p, (s,) * 3
        for x in (o, *o.children_recursive):
            if "frei" in x:
                del x["frei"]
        bpy.context.view_layer.update()
        M = p.matrix_world.inverted()
        o.location.z -= min((M @ x.matrix_world @ Vector(c)).z for x in o.children_recursive if x.type != "EMPTY" for c in x.bound_box)
    return bau


GRUPPEN = {"mannequin": mannequin, "doll": doll, "person": person, "child": child, "shadow": shadow, "dog": dog, "cat": cat, "rat": rat, "spider": spider, "bird": bird,
           "car": car, "chair": chair, "table": table, "candle": candle, "bottle": bottle, "clock": clock, "book": book, "grave": grave, "balloon": balloon, "door": door,
           "picture": picture, "pumpkin": pumpkin, "egg": egg, "plant": plant, "suitcase": suitcase,
           "box": _aus("box", 1.5), "bag": _aus("bag", 1.4), "gift": _aus("gift", 1.7), "cake": _aus("cake", 1.7), "skull": _aus("skull", 1.6), "bomb": _aus("bomb", 1.7),
           "trophy": _aus("trophy", 1.7), "money": _aus("money", 1.7), "phone": _aus("phone", 1.8), "clown": clown, "pizza": pizza}
OHNE_STUFEN = ("person", "child", "shadow", "clown", "dog", "cat", "rat", "spider", "bird", "car", "chair", "table", "grave", "balloon", "door", "plant")      # unter freiem Himmel
NIE_STUFEN = ("car", "table", "door", "balloon", "grave")


ABSTAND = {"mannequin": (.90, .50), "doll": (.80, .42), "person": (1.08, .80), "child": (.88, .70), "shadow": (1.16, .80), "clown": (1.08, .80)}      # enger als die ausgestreckten Arme


def _kasten(o):
    """Weltkasten eines Dings: (min, max)."""
    K = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector(map(min, zip(*K))), Vector(map(max, zip(*K)))


def moebel():
    """Weltkästen aller Möbel, damit die Kamera nie in einem Regal steckt."""
    bpy.context.view_layer.update()
    L = []
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.hide_render:
            a, b = _kasten(o)
            if b.z > .3 and max(b.x - a.x, b.y - a.y) < 3.2:
                L.append((a, b))
    return L


def raeumen(felder):
    """Möbel, die im Weg stehen, verschwinden ganz: auch was sie berühren und was darauf steht. Wände, Böden und Teppiche bleiben."""
    bpy.context.view_layer.update()
    L = []
    for o in bpy.data.objects:
        if o.type in ("MESH", "CURVE") and not o.hide_render:
            a, b = _kasten(o)
            if b.z > .09 and a.z < 4.0 and max(b.x - a.x, b.y - a.y) < 3.2:
                L.append((o, a, b))

    def nah(a, b, c, d, e):
        return all(a[k] < d[k] + e and b[k] > c[k] - e for k in range(3))
    weg = [x for x in L if any(nah(x[1], x[2], *f, 0) for f in felder)]
    rest, k = [x for x in L if x not in weg], 0
    while k < len(weg):
        neu_ = [x for x in rest if nah(x[1], x[2], weg[k][1], weg[k][2], .012)]
        weg += neu_
        rest = [x for x in rest if x not in neu_]
        k += 1
    for o, *_ in weg:
        bpy.data.objects.remove(o)


class Gruppe:
    """Steht fest im Raum hinter der Spielstelle. ecken = Punkte, die die Kamera „group“ zeigen muss."""

    def __init__(s, g, ort, breit, zaehlen):
        n, was = min(max(int(g.get("n") or 1), 1), 24), g["what"]
        bau, neu_ = GRUPPEN[was], bool(g.get("extra")) and n > 3
        s.extra = neu_
        M = ort.anker.matrix_world.copy()
        x0, x1, *_ = ort.raum
        p = [empty((0, 0, -50), (0, 0, 0)) for _ in range(n)]
        for i, e in enumerate(p):
            bau(e, i)
        bpy.context.view_layer.update()
        K = [_kasten(o) for o in p[0].children_recursive if o.type in ("MESH", "CURVE", "FONT") and not o.hide_render and o.dimensions.length > .01]
        b, t = (max(b_[k] for _, b_ in K) - min(a_[k] for a_, _ in K) for k in (0, 1))
        s.h = h = max(b_.z for _, b_ in K) + 50
        dx, dy = ABSTAND.get(was) or (max(b * 1.02, .34), min(max(t * 1.02, .42), 3.2))
        b, t = (dx, dy) if was in ABSTAND else (b, t)
        block, stufe = n - neu_, 0 if was in (NIE_STUFEN if ort.drin else OHNE_STUFEN) else min(.68, (.42 if h > 1.6 or was not in OHNE_STUFEN else .55) * h)
        if block <= 3:
            r = max(.95, .42 + b / 2)
            Q = [[(r, .45)], [(-r, .55), (r, .55)], [(-r, .55), (r, .55), (0, 1.35)]][block - 1]
            Q = [(x, y + max(0, t / 2 - .5), 0) for x, y in Q]
            s.breite, podest = 2 * r if block > 1 else .6, []
        else:
            platz = max(2.0, min(x1 - x0 + .3, 4.8 if breit else 3.3))
            sp = min(max(1, int(platz / dx)), math.ceil(block / 2) if breit else max(3, round(block ** .5 - .2)), block)
            if h > 2 and block > 9 and ort.drin:                       # hohe Leute im Raum: lieber eng nebeneinander als vier Reihen
                sp = max(sp, 4 if block <= 16 else 5)
                dx = min(dx, platz / sp)
            rh = math.ceil(block / sp)
            stufe = min(stufe, (4.0 - h) / max(rh - 1, 1)) if ort.drin else stufe
            dy = min(dy, 2.2 / max(rh - 1, 1)) if ort.drin else dy
            Q = []
            for k in range(block):
                j, i = divmod(k, sp)
                m = min(sp, block - j * sp)
                Q.append(((i - (m - 1) / 2) * dx + (dx * .25 * (-1) ** j if not stufe and m == sp else 0), .85 + max(0, t / 2 - .3) + j * dy + (1.5 if ort.raum[2] > 0 else 0), j * stufe))
            s.breite = sp * dx
            podest = [(Q[j * sp][1], dy / 2, j * stufe / 2) for j in range(1, rh)] if stufe else []
        s.flach, s.n, s.reihen = not stufe and block > 5 and h > 1.6, n, 1 if stufe or block < 4 else rh
        s.vorn = Q[0][1] - t / 2
        if neu_:                                                       # das eine zu viel steht allein vor den anderen
            Q.append((max(.95, .42 + b / 2, s.breite / 2 + .30), .05, 0))
        bpy.context.view_layer.update()
        s.punkte = [M @ Vector(q) for q in Q]
        F = [(q + Vector((-max(b / 2, .3), -max(t / 2, .25), .1)), q + Vector((max(b / 2, .3), max(t / 2, .25), max(h, .8)))) for q in s.punkte]
        raeumen(F)
        for art in ("sitz", "bett"):                                   # wo die Gruppe steht, ist kein Sofa mehr
            q = getattr(ort, art)
            if q and any(c.x - .8 < q[0] < d.x + .8 and c.y - .6 < q[1] < d.y + .6 for c, d in F):
                setattr(ort, art, None)
        for y, tief, hoch in podest:
            q = M @ Vector((0, y, 0))
            box((s.breite / 2 + .08, tief, hoch), P("#4a4652", .7), None, (q.x, q.y, hoch - .002), bev=.02)
        for e, q in zip(p, s.punkte):
            e.location, e.rotation_euler = q, ort.anker.rotation_euler
        bpy.context.view_layer.update()
        s.ecken = [q + Vector((sx * b / 2, 0, z)) for q in s.punkte for sx in (-1, 1) for z in (0, h + (.42 if zaehlen else .1))]
        s.mitte = sum(s.punkte, Vector()) / n + Vector((0, 0, h / 2))
        s.tags = []
        if zaehlen:
            g_ = max(.20, min(.36, dx * .5))
            for i, q in enumerate(s.punkte):
                e = empty(q + Vector((0, 0, h + .24)), (0, 0, math.degrees(ort.anker.rotation_euler.z)))
                e["frei"] = 1
                rot = neu_ and i == n - 1
                k = cyl(g_ * .62, .015, mat("marke2" if rot else "marke", "#d8322a" if rot else "#ffd23e", .5, emit=1.1, emitcol="#ff3a2a" if rot else "#ffc21e"), e, (0, .02, 0), (90, 0, 0), bev=.01)
                w = text(str(i + 1), g_ * .95, mat("ziffer", "#ffffff" if rot else "#231a14", .9), e, (0, -.012, 0), (90, 0, 0), ext=.002, font=HAND)
                k["frei"] = w["frei"] = 1
                s.tags.append(e)

    def bild(s, t, D):
        n = len(s.tags)
        for i, e in enumerate(s.tags):                                 # eine Nummer nach der anderen, am Ende sind alle zu sehen
            a = .12 + i * min(D * (.36 if s.extra else .62), n * .16) / max(n, 1)
            if i == n - 1 and n > 3:
                a += .12
            k = ab(t, a, a + .16, "back")
            e.scale = (max(k, 1e-4),) * 3
