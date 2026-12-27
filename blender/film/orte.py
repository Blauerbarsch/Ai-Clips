"""Die Orte für den Stil „Film“: ganze 3D-Räume mit Licht für Tag, Abend und Nacht.

Jeder Ort gibt ein Ort-Objekt zurück. Dessen Anker ist die Stelle, an der gespielt wird: Figuren stehen bei (0, 0) und schauen
nach -y zur Kamera. raum sind die Grenzen, in denen die Kamera bleiben muss (in Weltkoordinaten)."""
from figur import *  # noqa: F401,F403

HAND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand.ttf")
HIMMEL = {"day": ("#a9d4f5", 1.0), "evening": ("#5a4a7a", .6), "night": ("#1b2a58", .42)}
HAEUSER = list(stadt.HAEUSER)


class Ort:
    def __init__(self, raum, mark=(0, 0, 0), turn=0, drin=True, **kw):
        self.anker = empty(mark, (0, 0, turn))
        self.raum, self.drin, self.tuer, self.griff, self.sitz, self.bett, self.boden = raum, drin, None, None, None, None, 0
        self.lampen = []             # Lichter, die bei „Licht aus“ und „Flackern“ mitmachen
        self.schnee = None
        self.riegel, self.weg = None, "quer"
        self.__dict__.update(kw)


def tuer(p=None, holz="#8f2f2a", innen=True):
    """Haustür, Anschlag links (x = -.95), Ebene y = 0. Gibt das Türblatt zurück."""
    W, H = P("#e9dcc2", .6), P(holz, .45, .15, vary=(3, .10))
    r = empty((0, 0, 0), (0, 0, 0), p)
    for x in (-1, 1): box((.13, .17, 1.86), W, r, (x*1.12, 0, 1.86), bev=.03)
    box((1.28, .19, .15), W, r, (0, 0, 3.80), bev=.04)
    b = empty((-.96, 0, 0), (0, 0, 0), r); c = empty((.96, 0, 0), (0, 0, 0), b)
    box((.95, .06, 1.80), H, c, (0, 0, 1.82), bev=.02)
    for y in (-.065, .065):
        for z, h in ((.78, .52), (2.72, .72)):
            for x in (-.44, .44):
                box((.33, .02, h), P(mix2(holz, "#000000", .25), .5), c, (x, y, z), bev=.015); box((.25, .03, h-.09), H, c, (x, y, z), bev=.03)
        M = P("#d9a441", .28, metal=1)
        box((.09, .02, .20), M, c, (.76, y*1.1, 1.62), bev=.03)
        g = empty((.76, y*1.1, 1.66), (0, 0, 0), c); g.name = "griff"
        s_ = 1 if y > 0 else -1
        cyl(.035, .06, M, g, (0, s_*.06, 0), (90, 0, 0)); box((.17, .028, .034), M, g, (-.13, s_*.125, 0), bev=.026)
        cyl(.055, .03, M, c, (0, y*1.15, 2.05), (90, 0, 0), bev=.01); cyl(.032, .034, P("#0a0d14", .05, 1), c, (0, y*1.15, 2.05), (90, 0, 0), bev=0)
    return r, b, c

def flur():
    """Flur, innen y < 0, Tuer bei y = 0, Treppe links nach hinten oben."""
    T = P("#54705f", .8, vary=(2, .06)); W = P("#e2d4b8", .6); F = P("#7a4a2c", .42, .25, vary=(5, .15)); D = P("#5a3420", .5, .15)
    box((12, .1, .1), P("#000000"), None, (0, 30, -5))
    # Waende: Tuerwand, links, rechts, hinten
    box((1.0, .1, 4), T, None, (-2.25, .0, 4), bev=0); box((1.0, .1, 4), T, None, (2.25, 0, 4), bev=0); box((1.26, .1, 2.1), T, None, (0, 0, 6.02), bev=0)
    box((.1, 6, 4), T, None, (-3.1, -5.9, 4), bev=0); box((.1, 6, 4), T, None, (2.5, -5.9, 4), bev=0); box((3, .1, 4), T, None, (0, -11.5, 4), bev=0)
    box((3, 6, .05), P("#d8cfc0", .8), None, (0, -5.9, 7.6), bev=0)
    for i in range(20): box((.14, 6, .05), F, None, (-2.95+i*.288, -5.9, -.05), bev=.012)
    for z, h in ((.52, .5),):                      # Holzpaneele
        for x0 in (-3.0, 2.4):
            for i in range(14): box((.03, .36, h), W, None, (x0, -.45-i*.8, z), bev=.02)
            box((.06, 6, .05), W, None, (x0, -5.9, 1.08), bev=.02); box((.05, 6, .12), W, None, (x0, -5.9, .12), bev=.02)
        for x in (-2.05, 1.85): box((.62, .03, h), W, None, (x, -.10, z), bev=.02); box((.66, .06, .05), W, None, (x, -.11, 1.08), bev=.02)
    for i in range(-12, 13):                        # Tapetenstreifen
        for x0 in (-2.995, 2.395): box((.008, .05, 3.2), P("#46604f", .8), None, (x0, -5.9+i*.45, 4.3), bev=0)
    # Laeufer
    box((.85, 3.2, .015), P("#7c2430", .95, noise=(60, 2), bump=.4), None, (.35, -4.2, .015), bev=.01)
    for x in (-1, 1): box((.05, 3.2, .018), P("#d9a441", .9), None, (.35+x*.72, -4.2, .016), bev=0)
    # Treppe
    n = 13
    for i in range(n):
        y, z = -3.0-i*.42, (i+1)*.27
        box((.78, .23, .03), D, None, (-2.22, y-.03, z), bev=.02); box((.76, .02, .12), W, None, (-2.22, y+.18, z-.14), bev=0)
        box((.45, .235, .012), P("#7c2430", .95), None, (-2.22, y-.03, z+.03), bev=.01)
        cyl(.032, .48, W, None, (-1.48, y, z+.48), bev=0)
    sx = [(-1.48, -2.8, 1.18), (-1.48, -3.0-(n-1)*.42, 1.18+(n-1)*.27+.05)]
    wire(sx, .06, D); box((.09, .09, .72), D, None, (-1.48, -2.72, .72), bev=.03); sphere(.12, D, None, (-1.48, -2.72, 1.52))
    box((.05, 2.8, .10), D, None, (-1.48, -5.6, 1.80), bev=0)
    box((2.0, 1.45, .1), D, None, (-1.1, -9.9, n*.27-.09), bev=0)      # Absatz oben
    for i in range(9): cyl(.032, .48, W, None, (-1.3+i*.4, -8.5, n*.27+.48), bev=0)
    box((1.8, .06, .05), D, None, (.4, -8.5, n*.27+1.0), bev=.02)
    # Uhr drei Uhr, Bilder, Kommode, Haken
    u = empty((2.38, -2.4, 3.0), (0, 0, -90)); cyl(.36, .05, D, u, (0, 0, 0), (90, 0, 0)); cyl(.30, .055, P("#f6efdc", .6), u, (0, -.01, 0), (90, 0, 0), bev=0)
    box((.018, .01, .12), P("#1a1a1a"), u, (.12, -.075, 0), (0, 90, 0), bev=0); box((.013, .01, .125), P("#1a1a1a"), u, (0, -.075, .125), bev=0)
    for y, z, s in ((-4.0, 2.9, .36), (-5.2, 3.1, .28), (-6.3, 2.85, .34)):
        box((.03, s, s*1.2), D, None, (2.38, y, z), bev=.02); box((.034, s*.85, s*1.02), P("#d9cba8", .8), None, (2.37, y, z), bev=0)
        for dy, zz, h in ((-.10, -.06, "#6b2f1c"), (.11, -.14, "#2b1d1c")): sphere(.10*s/.34, P("#f0b98f"), None, (2.34, y+dy, z+zz), s=(.2, 1, 1.1)); sphere(.11*s/.34, P(h), None, (2.345, y+dy, z+zz+.045), s=(.2, 1, .9))
    k = empty((2.05, -4.6, 0)); box((.34, .9, .62), D, k, (0, 0, .66), bev=.03); box((.38, .96, .04), D, k, (0, 0, 1.31), bev=.02)
    for z in (.42, .9): box((.02, .8, .19), P("#6e4229", .5), k, (-.35, 0, z), bev=.02); sphere(.04, P("#d9a441", .3, metal=1), k, (-.40, 0, z))
    cyl(.16, .02, P("#d9a441", .3, metal=1), k, (0, .5, 1.36)); cyl(.03, .22, P("#d9a441", .3, metal=1), k, (0, .5, 1.58)); cyl(.30, .20, P("#f2d9a0", .8, emit=.04), k, (0, .5, 1.95), r2=.19, bev=0)
    box((.03, .55, .05), D, None, (2.36, -1.25, 2.55), bev=.02)
    box((.12, .25, .55), P("#e0b23a", .7), None, (2.25, -1.45, 1.98), bev=.11); box((.13, .22, .62), P("#33405e", .8), None, (2.25, -.95, 1.92), bev=.11)
    for x, c in ((1.55, "#d2453c"), (1.85, "#d2453c")): box((.11, .23, .09), P(c), None, (x, -.45, .10), bev=.07); box((.12, .24, .025), P("#f4efe6"), None, (x, -.45, .03), bev=.02)
    return tuer()


def schloss(c, z):
    """Riegel an der Tür: gibt das bewegliche Teil zurück."""
    G, M = P("#d9a441", .3, metal=1), P("#c9ccd4", .25, metal=1)
    for x in (.42, .70):
        box((.05, .035, .075), G, c, (x, -.10, z), bev=.015)
    box((.06, .035, .085), G, c, (.92, -.10, z), bev=.015)
    r = empty((0, 0, 0), (0, 0, 0), c)
    r["frei"] = 1
    cyl(.034, .26, M, r, (.60, -.115, z), (0, 90, 0), bev=.01)
    cyl(.024, .06, M, r, (.52, -.17, z), (90, 0, 0), bev=.01)
    sphere(.036, M, r, (.52, -.235, z))
    return r


def schnee(n, x0, x1, y0, y1, h=6, seed=1):
    rng, m, L = np.random.default_rng(seed), mat("schnee", "#eef4ff", .9, emit=.35), []
    for _ in range(n):
        o = sphere(rng.uniform(.012, .028), m, None)
        o["frei"] = 1
        L.append((o, rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(0, h), rng.uniform(.55, 1.0), rng.uniform(0, 6)))

    def fr(t):
        for o, x, y, z, v, p in L:
            o.location = (x + .12 * math.sin(t * 1.7 + p), y + .05 * math.sin(t * 1.1 + p), (z - v * t) % h)
    return fr


def nebel(rows, col="#33497f", s=.5):
    """Nebelschleier in mehreren Ebenen quer zur Blickrichtung, nach oben dünner."""
    for y, a in rows:
        m = bpy.data.materials.new("n")
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        N.clear()
        out, mix = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeMixShader")
        leer, licht = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeEmission")
        licht.inputs[0].default_value, licht.inputs[1].default_value = (*rgb(col), 1), s
        geo, xyz, hoehe = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeMapRange")
        L.new(geo.outputs["Position"], xyz.inputs[0])
        L.new(xyz.outputs["Z"], hoehe.inputs[0])
        for i, v in enumerate((0, 8, a, 0), 1):
            hoehe.inputs[i].default_value = v
        L.new(hoehe.outputs[0], mix.inputs[0])
        L.new(leer.outputs[0], mix.inputs[1])
        L.new(licht.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs[0])
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40)
        q = meshob("nebel", bm, m, None, (0, y, 0), (90, 0, 0), smooth=False)
        q.visible_shadow = q.visible_diffuse = q.visible_glossy = False


def sonne(staerke, rz, rx, col):
    s = bpy.data.lights.new("sonne", "SUN")
    s.energy, s.angle, s.color = staerke, .05, rgb(col)
    link(bpy.data.objects.new("sonne", s)).rotation_euler = (R(rx), 0, R(rz))


def aussen(zeit):
    """Licht unter freiem Himmel."""
    dunkel = {"day": 0, "evening": .25, "night": .45}[zeit]
    stadt.HAEUSER = [(mix2(a, "#1c2a5a", dunkel), mix2(b, "#1c2a5a", dunkel * .8)) for a, b in HAEUSER]
    if zeit == "day":
        sonne(3.0, 35, 48, "#fff0d6")
    elif zeit == "evening":
        sonne(1.8, 60, 72, "#ff9a5a")
    else:
        sonne(1.1, 35, 55, "#8fa8ff")


def schein(zeit):
    """Farbe und Kraft des Nebels am Horizont."""
    return {"day": ("#cfe6fa", .95), "evening": ("#c98a8a", .5), "night": ("#33497f", .5)}[zeit]


def zimmer(wand, boden, x=2.7, y0=-5.6, y1=2.5, h=4.7, sockel="#efe6d6", dielen=True, streifen=None):
    """Geschlossener Raum. Vorn (kleines y) steht die Kamera, die Möbel stehen hinten und an den Seiten."""
    W, S, m = P(wand, .85, vary=(2, .05)), P(sockel, .6), (y0 + y1) / 2
    l = (y1 - y0) / 2
    box((x, .1, h / 2), W, None, (0, y1 + .1, h / 2), bev=0)
    box((x, .1, h / 2), W, None, (0, y0 - .1, h / 2), bev=0)
    for q in (-1, 1):
        box((.1, l, h / 2), W, None, (q * (x + .1), m, h / 2), bev=0)
        box((.03, l, .11), S, None, (q * (x - .03), m, .11), bev=.02)
    box((x, .03, .11), S, None, (0, y1 - .03, .11), bev=.02)
    box((x, l, .05), P("#e6dfd2", .85), None, (0, m, h + .05), bev=0)
    if dielen:
        n = int(2 * x / .3)
        for i in range(n):
            box((x / n - .006, l, .05), P(boden, .45, .2, vary=(5, .15)), None, (-x + (i + .5) * 2 * x / n, m, -.05), bev=.01)
    else:
        box((x, l, .05), P(mix2(boden, "#000000", .25), .5), None, (0, m, -.06), bev=0)
        n, k = int(2 * x / .62), int(2 * l / .62)
        for i in range(n):
            for j in range(k):
                box((x / n - .008, l / k - .008, .04), P(boden if (i + j) % 2 else mix2(boden, "#ffffff", .22), .3, .3), None,
                    (-x + (i + .5) * 2 * x / n, y0 + (j + .5) * 2 * l / k, -.04), bev=.008)
    if streifen:
        for i in range(int(2 * x / .5)):
            box((.05, .006, h / 2), P(streifen, .85), None, (-x + .25 + i * .5, y1 - .005, h / 2), bev=0)
    return (-x + .25, x - .25, y0 + .2, y1 - .25)


def fenster(zeit, x, z, y, w=.75, h=.85, vorhang=None):
    """Fenster in der Rückwand mit Himmel, nachts mit Mond."""
    W = P("#f6f1e6", .5)
    farbe, kraft = {"day": ("#bfe4ff", 2.6), "evening": ("#ff9d62", 1.6), "night": ("#22357a", .8)}[zeit]
    box((w + .09, .05, h + .09), W, None, (x, y - .03, z), bev=.03)
    box((w, .05, h), mat("himmel", farbe, .5, emit=kraft, emitcol=farbe), None, (x, y - .045, z), bev=0)
    if zeit == "night":
        cyl(.17, .01, mat("mond", "#fdf6d8", 1, emit=5), None, (x + w * .4, y - .10, z + h * .45), (90, 0, 0), bev=0)
    box((.03, .03, h), W, None, (x, y - .10, z), bev=.01)
    box((w, .03, .03), W, None, (x, y - .10, z), bev=.01)
    box((w + .16, .14, .04), W, None, (x, y - .14, z - h - .1), bev=.02)
    if vorhang:
        V = P(vorhang, .95)
        for q in (-1, 1):
            for i in range(4):
                box((.10, .06, h + .28), V, None, (x + q * (w + .02 + i * .11), y - .16 - .04 * (i % 2), z - .05), bev=.055)
        cyl(.025, w + .6, P("#d9a441", .3, metal=1), None, (x, y - .18, z + h + .26), (0, 90, 0), bev=0)


def lampe(loc, power, col="#ffb45e", schirm="#f2d9a0", h=.55):
    """Tischlampe mit Licht. Gibt das Licht zurück."""
    x, y, z = loc
    cyl(.13, .02, P("#d9a441", .3, metal=1), None, (x, y, z + .02))
    cyl(.025, h / 2, P("#d9a441", .3, metal=1), None, (x, y, z + h / 2))
    if power:
        cyl(.24, .16, mat("schirm", schirm, .8, emit=1.4, emitcol="#ffc070"), None, (x, y, z + h + .1), r2=.15, bev=0)
        return [punkt((x, y - .32, z + h + .15), power, col, .2)]
    cyl(.24, .16, P(schirm, .8), None, (x, y, z + h + .1), r2=.15, bev=0)
    return []


def innenlicht(zeit, r, x=0, warm=1.0):
    """Grundlicht im Zimmer, dazu Licht auf die Spielstelle. Gibt die Lampen zurück, die ausgehen können."""
    if zeit == "day":
        area((x, -2.2, 4.4), (x, 0, 1), 3.2, 170, "#fff1dc")
        area((r[0] + .2, -2.6, 3.0), (.3, 0, 1.4), 1.6, 120, "#dcecff")
        return []
    kalt = area((x + 1.2, 1.9, 4.3), (x, -1, 1), 1.6, 60 if zeit == "evening" else 95, "#7f9cff")
    kalt.data.energy *= 1
    area((-1.5, -4.6, 4.3), (0, 0, 1.4), 2.6, 46, "#5f7fdc")
    haupt = spot((r[1] - .4, -3.4, 3.6), (0, 0, 1.6), (430 if zeit == "evening" else 330) * warm, "#ffd2a0", 46, .8, .3)
    return [haupt]


def stuhl(p, loc=(0, 0, 0), farbe="#8a5a34"):
    H, e = P(farbe, .5, .1), empty(loc, (0, 0, 0), p)
    box((.36, .34, .045), H, e, (0, .06, .60), bev=.03)
    for x in (-.29, .29):
        box((.04, .04, .30), H, e, (x, -.22, .30), bev=.02)
        box((.04, .04, .72), H, e, (x, .36, .72), bev=.02)
    for z in (.95, 1.22):
        box((.30, .025, .07), H, e, (0, .36, z), bev=.02)
    return e


def bild(x, y, z, w, h, col, dreh=0):
    e = empty((x, y, z), (0, 0, dreh))
    box((w + .05, .03, h + .05), P("#5a3420", .5), e, bev=.02)
    box((w, .03, h), P(col, .7), e, (0, -.012, 0), bev=0)
    sphere(w * .34, P(mix2(col, "#ffffff", .5), .7), e, (w * .3, -.04, h * .3), s=(1, .05, 1))
    box((w * .9, .012, h * .3), P(mix2(col, "#1a2a3a", .45), .7), e, (0, -.04, -h * .6), bev=0)


def regal(loc, dreh=0, w=.75, h=2.6, seed=1, holz="#7a4a2c", art="buch"):
    e, H, rng = empty(loc, (0, 0, dreh)), P(holz, .5, .1), np.random.default_rng(seed)
    for x in (-1, 1):
        box((.04, .24, h / 2), H, e, (x * w, 0, h / 2), bev=.01)
    box((w, .02, h / 2), P(mix2(holz, "#000000", .3), .6), e, (0, .22, h / 2), bev=0)
    n = int(h / .6)
    for i in range(n + 1):
        box((w, .24, .03), H, e, (0, 0, .06 + i * (h - .1) / n), bev=.01)
    farben = ("#c9403e", "#3f7fd0", "#e8b030", "#4f9a58", "#8458c8", "#e8e4dc", "#e07a32", "#2f9a98")
    for i in range(n):
        x, z = -w + .08, .09 + i * (h - .1) / n
        while x < w - .14:
            b, k = (rng.uniform(.03, .06), rng.uniform(.15, .22)) if art == "buch" else (rng.uniform(.07, .13), rng.uniform(.11, .20))
            if rng.uniform() < .9:
                F = P(farben[rng.integers(8)], .6 if art == "buch" else .4)
                if art == "buch" or rng.uniform() < .6:
                    box((b, .15, k), F, e, (x + b, -.04, z + k), bev=.012)
                else:
                    cyl(b, k, F, e, (x + b, -.04, z + k), bev=.02)
            x += 2 * b + (.006 if art == "buch" else .03)


def baum(loc, s, dunkel, art=0):
    """Hoher Waldbaum: Stamm und drei Kegel aus runden Klumpen."""
    e = empty(loc, (0, 0, art * 47), None, s)
    cyl(.16, 1.5, P(mix2("#6a4a32", "#101828", dunkel), .85), e, (0, 0, 1.5), r2=.10)
    for i in range(4):
        cyl(1.05 - i * .22, .62, P(mix2(("#3f7a4a", "#357048")[(i + art) % 2], "#0f1c34", dunkel), .85), e, (0, 0, 1.7 + i * .78), r2=.12, bev=.06)


# ---------------------------------------------------------------- Die Orte

def hallway(zeit):
    """Hausflur mit Treppe. Gespielt wird mit Blick zur Haustür."""
    r, b, c = flur()
    if zeit == "day":
        area((-.3, -4.5, 7.3), (-.3, -4.5, 0), 5.0, 420, "#fff1dc")
        area((.3, -.3, 4.6), (.2, -3, 1.4), 1.4, 90, "#e6f0ff")
        L = []
    else:
        area((-.3, -4.5, 7.3), (-.3, -4.5, 0), 5.0, 330, "#5f7fdc")
        area((.6, -.25, 5.2), (0, -7, 2.0), 2.0, 170, "#7f9cff")
        L = [punkt((1.75, -4.1, 2.35), 150, "#ffb45e", .18), spot((1.5, -.4, 3.6), (.2, -2.9, 1.6), 240, "#ffd2a0", 46)]
        spot((-1.0, -.3, 3.2), (.2, -2.9, 1.8), 110, "#8fb0ff", 46)
    b["frei"] = 1
    o = Ort((-1.25, 2.2, -8.2, -.24), (.2, -2.9, 0), 180, tuer=b, lampen=L, tuerstelle=(.02, -.92), riegel=schloss(c, 1.93), weg="tief")
    o.griff = [x for x in bpy.data.objects if x.name.startswith("griff") and x.location.y < 0][0]
    o.griff["frei"] = 1
    return o


def vorplatz(zeit):
    """Straße vor dem Haus, so wie man sie von der Haustür aus sieht."""
    aussen(zeit)
    schneit = zeit == "night"
    box((40, 20, .05), mat("rasen", "#b9c8ec" if schneit else "#79b85a", .9, vary=(2, .08)), None, (0, 20, -.05), bev=0)
    box((1.0, 3, .06), P("#8f93a8" if schneit else "#cfc6b6", .9), None, (0, 3, -.02), bev=.03)
    box((40, 1.6, .05), P("#3c4460" if schneit else "#5d6474", .9), None, (0, 9, -.02), bev=0)
    for i, x in enumerate((-10.4, -5.0, .6, 6.0, 11.4)):
        stadt.haus((x, 14.5, 0), 0, i + 1, h=2.0 + .2 * (i % 2), nacht=False)
    for x in (-3.4, 3.6):
        stadt.laterne((x, 6.6, 0), zeit != "day")
    for x in (-4.6, 4.4):
        stadt.baum((x, 5.0, 0), .7)
    col, s = schein(zeit)
    nebel(((8, .12), (12.5, .25), (19, .9)) if zeit == "day" else ((8, .25), (12.5, .45), (19, .9)), col, s)
    return schnee(70, -4, 4, .7, 7, 5) if schneit else None


def porch(zeit):
    """Vor der Haustür. Figuren stehen draußen und schauen zur Tür."""
    fall = vorplatz(zeit)
    r, b, c = tuer(innen=False)
    b["frei"] = 1
    W = P(mix2("#d8b48a", "#1c2a5a", {"day": 0, "evening": .2, "night": .4}[zeit]), .7)
    for x in (-1, 1):
        box((2.0, .12, 3.0), W, None, (x * 3.25, -.05, 3.0), bev=0)
        for i in range(12):
            box((2.0, .13, .012), P("#6a5a4a", .8), None, (x * 3.25, -.05, .25 + i * .5), bev=0)
    box((1.26, .12, 1.1), W, None, (0, -.05, 5.0), bev=0)
    box((1.5, .7, .06), P("#9a4038", .6), None, (0, .55, 4.15), (-10, 0, 0), bev=.04)
    box((.7, .35, .02), P("#7a5a3a", .95, noise=(60, 2), bump=.4), None, (0, .75, .05), bev=.01)
    licht = [punkt((-1.25, .5, 3.2), 0 if zeit == "day" else 150, "#ffbe78", .15)]
    sphere(.12, mat("tuerlicht", "#fff2c4", .4, emit=.4 if zeit == "day" else 8, emitcol="#ffdf9a"), None, (-1.45, .2, 3.1))
    if zeit != "day":
        spot((2.4, 3.6, 3.8), (0, 1.0, 1.8), 260, "#8fb0ff", 42)
    return Ort((-3.0, 3.0, .16, 7.5), (0, 1.12, 0), 0, False, tuer=b, lampen=licht, schnee=fall, guckloch=True)


def street(zeit):
    """Straße mit Häusern, die Kamera schaut die Straße hinunter."""
    aussen(zeit)
    stadt.boden(2.0)
    if zeit == "night":
        box((60, 60, .1), mat("dunkelgras", "#3a5a52", .9), None, (0, 40, -.14), bev=0)
    for i in range(20):
        box((.07, .55, .02), P("#c9b04a", .8), None, (0, -8 + i * 2.6, .005), bev=0)
    for i in range(7):
        for x in (-1, 1):
            stadt.haus((x * 5.8, 2.5 + i * 5.2, 0), -x * 90, i * 2 + (x > 0) * 3, h=1.95 + .25 * ((i + (x > 0)) % 3), nacht=zeit != "day")
            if i % 2 == (x > 0):
                stadt.laterne((x * 2.7, 1.4 + i * 5.2, 0), zeit != "day")
            elif i < 4:
                stadt.baum((x * 2.9, 2.6 + i * 5.2, 0), .68)
    col, s = schein(zeit)
    nebel(((14, .06), (22, .15), (34, .8)) if zeit == "day" else ((9, .2), (15, .33), (22, .5), (36, .95)), col, s)
    L = []
    if zeit != "day":
        L = [spot((1.8, -3.2, 4.2), (0, 0, 1.5), 620, "#ffd2a0", 44)]
        spot((-2.2, 3.4, 4.0), (0, 0, 1.8), 340, "#7f9cff", 40)
    return Ort((-2.6, 2.6, -9, 9), drin=False, lampen=L, schnee=schnee(90, -4, 4, -4, 8, 6) if zeit == "night" else None, weg="tief")


def bedroom(zeit):
    r = zimmer("#6f86a8", "#8a5a3a", streifen="#65799a")
    fenster(zeit, .95, 2.35, 2.5, vorhang="#c9605a")
    H, W, D = P("#7a4a2c", .5, .1), P("#f1ece2", .85), P("#3f6fb0", .9, noise=(40, 2), bump=.15)
    box((.80, 1.25, .16), H, None, (-1.55, 1.15, .36), bev=.04)
    box((.84, .06, .62), H, None, (-1.55, 2.42, .85), bev=.05)
    box((.76, 1.2, .13), W, None, (-1.55, 1.13, .62), bev=.09)
    box((.50, .26, .10), W, None, (-1.55, 2.02, .83), (12, 0, 0), bev=.09)
    decke = empty((-1.55, .72, .80))
    box((.82, .82, .10), D, decke, (0, 0, 0), bev=.09)
    box((.30, .28, .34), H, None, (-.42, 2.15, .34), bev=.03)
    L = lampe((-.42, 2.15, .68), 0 if zeit == "day" else 70)
    box((.55, .30, 1.35), H, None, (2.1, 2.1, 1.35), bev=.03)
    for x in (-.27, .27):
        box((.25, .02, 1.25), P("#8d5836", .5), None, (2.1 + x, 1.79, 1.35), bev=.02)
        sphere(.035, P("#d9a441", .3, metal=1), None, (2.1 + x * .25, 1.74, 1.3))
    box((1.15, .9, .015), P("#d9b48a", .95), None, (.55, -.3, .015), bev=.01)
    bild(-1.55, 2.47, 2.7, .42, .32, "#5a9ab0")
    return Ort(r, (.45, -.1, 0), lampen=innenlicht(zeit, r) + L, bett=(-1.55, .62, .78), decke=decke)


def living(zeit):
    r = zimmer("#b98a6a", "#7a4a2c")
    fenster(zeit, -1.45, 2.5, 2.5, vorhang="#4a7a78")
    S = P("#4a7a78", .9, noise=(50, 2), bump=.12)
    box((1.15, .46, .20), S, None, (.55, 1.55, .40), bev=.09)
    box((1.15, .16, .46), S, None, (.55, 2.05, .92), bev=.10)
    for x in (-1, 1):
        box((.15, .50, .34), S, None, (.55 + x * 1.2, 1.55, .52), bev=.09)
        box((.28, .10, .26), P("#e8b030", .9), None, (.55 + x * .72, 1.80, .92), (-14, x * 12, 0), bev=.09)
    regal((2.42, .2, 0), -90, .8, 2.7, 3)
    box((1.4, 1.0, .015), P("#a8484a", .95, noise=(50, 2), bump=.3), None, (.2, .1, .015), bev=.01)
    bild(.55, 2.47, 2.75, .62, .42, "#d8a860")
    box((.26, .26, .30), P("#5a3420", .5), None, (-1.0, 1.9, .30), bev=.03)
    L = lampe((-1.0, 1.9, .6), 0 if zeit == "day" else 90)
    return Ort(r, (.25, -.1, 0), lampen=innenlicht(zeit, r) + L, sitz=(.55, 1.42, .60))


def kitchen(zeit):
    r = zimmer("#d9c48e", "#b8b2a4", dielen=False)
    fenster(zeit, .1, 2.55, 2.5, .7, .62)
    U, T = P("#4f8078", .5, .1), P("#e9e1d0", .35, .3)
    for i in range(5):
        x = -2.2 + i * .82
        box((.40, .36, .52), U, None, (x, 2.1, .55), bev=.02)
        box((.33, .02, .42), P("#5d9088", .5, .1), None, (x, 1.73, .55), bev=.02)
        box((.12, .03, .02), P("#d9a441", .3, metal=1), None, (x, 1.69, .86), bev=.01)
    box((2.1, .40, .045), T, None, (-.55, 2.08, 1.12), bev=.02)
    for x in (-2.0, -1.2, 1.4):
        box((.39, .22, .45), U, None, (x, 2.26, 2.75), bev=.02)
        box((.32, .02, .37), P("#5d9088", .5, .1), None, (x, 2.03, 2.75), bev=.02)
    K = P("#e4e7ea", .3, .4)
    box((.48, .45, 1.35), K, None, (2.12, 1.95, 1.36), bev=.09)
    box((.46, .015, .01), P("#8a9096"), None, (2.12, 1.50, 1.75), bev=0)
    for z, h in ((2.1, .22), (1.35, .30)):
        box((.02, .03, h), P("#9aa4ae", .25, metal=1), None, (1.76, 1.46, z), bev=.015)
    box((.42, .38, .05), P("#30323e", .3, .3), None, (-1.38, 2.05, 1.16), bev=.02)
    cyl(.17, .10, P("#c9403e", .35, .4), None, (-1.5, 1.95, 1.32))
    for i, c in enumerate(("#e8b030", "#c9403e", "#4f9a58")):
        cyl(.07, .12, P(c, .4, .3), None, (-.3 + i * .18, 2.2, 1.28), bev=.02)
    L = []
    if zeit != "day":
        cyl(.26, .13, mat("haenge", "#ffe0a0", .6, emit=1.8, emitcol="#ffc070"), None, (.1, .5, 3.7), r2=.10, bev=0)
        cyl(.012, .5, P("#30323e"), None, (.1, .5, 4.3), bev=0)
        L = [punkt((.1, .45, 3.35), 130, "#ffc27a", .2)]
    return Ort(r, (.1, -.2, 0), lampen=innenlicht(zeit, r, warm=.7) + L)


def office(zeit):
    r = zimmer("#93a5b0", "#8a8f9a", dielen=False)
    fenster(zeit, 1.35, 2.6, 2.5, .95, .75)
    H = P("#c9a377", .45, .15)
    box((1.1, .45, .04), H, None, (-1.1, 1.6, 1.12), bev=.02)
    for x in (-2.1, -.1):
        box((.04, .42, .54), P("#4a5060", .4), None, (x, 1.6, .55), bev=.01)
    box((.46, .03, .30), P("#23262f", .3, .3), None, (-1.1, 1.75, 1.66), bev=.03)
    box((.42, .01, .26), mat("schirm2", "#9fd4ff", .4, emit=1.1, emitcol="#9fd4ff"), None, (-1.1, 1.715, 1.66), bev=0)
    box((.05, .05, .12), P("#23262f", .3), None, (-1.1, 1.8, 1.27), bev=.01)
    for i in range(3):
        box((.20, .26, .02), P(("#f4efe4", "#e8dcc0", "#ffffff")[i], .9), None, (-.35 + .03 * i, 1.5, 1.18 + i * .035), (0, 0, i * 9), bev=0)
    cyl(.07, .09, P("#c9403e", .35, .4), None, (-1.75, 1.45, 1.25))
    box((.95, .03, .55), P("#f7f8fa", .3, .4), None, (-1.1, 2.44, 2.85), bev=.03)
    for i, c in enumerate(("#3f7fd0", "#c9403e", "#4f9a58")):
        box((.10, .01, .08 + .07 * i), P(c), None, (-1.5 + i * .3, 2.40, 2.58 + .07 * i), bev=0)
    regal((2.42, .4, 0), -90, .8, 2.5, 7)
    area((0, -1, 4.6), (0, -1, 0), 1.4, 60 if zeit == "day" else 22, "#eaf4ff")
    return Ort(r, (.35, -.1, 0), lampen=innenlicht(zeit, r))


def store(zeit):
    r = zimmer("#dfe3e0", "#c8ccd0", x=2.9, dielen=False)
    for i in range(4):
        for x in (-1, 1):
            regal((x * 2.35, 1.5 - i * 1.75, 0), -x * 90, .84, 2.7, 10 + i * 2 + x, "#8f98a4", "ware")
    regal((-.9, 2.25, 0), 0, .85, 2.7, 31, "#8f98a4", "ware")
    regal((.95, 2.25, 0), 0, .85, 2.7, 32, "#8f98a4", "ware")
    box((1.5, .03, .24), P("#c9403e", .5), None, (0, 2.0, 3.35), bev=.03)
    for i in range(3):
        box((.14, 1.0, .03), mat("roehre", "#f4faff", .5, emit=3 if zeit == "day" else 1.6), None, ((i - 1) * 1.5, -1.2, 4.66), bev=.02)
    L = [area((0, -1.4, 4.5), (0, -1, 0), 2.6, 230 if zeit == "day" else 90, "#eef6ff")]
    return Ort((-1.8, 1.8, -5.3, 1.7), (0, -.2, 0), lampen=L + (innenlicht(zeit, r, warm=.6) if zeit != "day" else []))


def _kleid(p, x, z, farbe, lang=.42):
    """Ein Kleidungsstück am Bügel, von der Seite gesehen."""
    F = P(farbe, .9)
    box((.045, .24, lang * .5), F, p, (x, 0, z - lang * .5 - .10), bev=.04)
    box((.04, .30, .09), F, p, (x, 0, z - .16), bev=.035)
    wire([(x, 0, z - .08), (x, 0, z + .03), (x, .04, z + .06)], .009, P("#c9ccd4", .3, metal=1), p)


def mall(zeit):
    """Kaufhaus: Kleiderständer, Spiegel, Podest und Schaufenster."""
    r = zimmer("#cdb9a4", "#a98d74", x=2.95, y0=-5.8, y1=3.2, h=4.7, sockel="#6a4a3a")
    M, rng = P("#c9ccd4", .25, metal=1), np.random.default_rng(3)
    T = ("#c9403e", "#e8b030", "#3f7fd0", "#f0e8dc", "#2f9a98", "#8458c8", "#30323e", "#e878a4")
    for x, y, d in ((-2.35, 1.2, 90), (2.35, 1.2, 90), (-2.4, -1.3, 90), (2.4, -1.3, 90), (-2.4, -3.6, 90), (2.4, -3.6, 90)):
        e = empty((x, y, 0), (0, 0, d))
        for q in (-1, 1):
            cyl(.03, .85, M, e, (q * .85, 0, .85), bev=0)
            box((.04, .30, .03), M, e, (q * .85, 0, .03), bev=.01)
        cyl(.022, .87, M, e, (0, 0, 1.68), (0, 90, 0), bev=0)
        c = T[int(rng.integers(8))]
        for i in range(11):
            c = T[int(rng.integers(8))] if i % 4 == 0 else c
            _kleid(e, -.72 + i * .145, 1.64, c, rng.uniform(.62, .95))
    for x in (-1.75, 1.75):                                            # Spiegel an der Rückwand
        box((.46, .04, 1.12), P("#d9a441", .35, metal=.8), None, (x, 3.14, 1.45), bev=.04)
        box((.40, .02, 1.05), P("#b8c8d4", .06, metal=1), None, (x, 3.09, 1.45), bev=0)
    box((1.15, .03, .30), P("#8a2f3a", .5), None, (0, 3.12, 3.55), bev=.04)
    text("MODE", .44, mat("reklame", "#ffe9b8", .4, emit=2.2, emitcol="#ffd890"), None, (0, 3.07, 3.55), (90, 0, 0), ext=.01)
    cyl(.70, .10, P("#efe6d8", .5, .2), None, (0, 2.35, .10), bev=.03)
    box((1.1, 1.7, .012), P("#7c2430", .95, noise=(60, 2), bump=.3), None, (0, -.6, .012), bev=.008)
    for x in (-1.5, 1.5):
        for y in (-3.4, -.6, 1.9):
            cyl(.17, .02, mat("strahler", "#fff6e0", .5, emit=5 if zeit == "day" else 1.2, emitcol="#ffe2b0"), None, (x, y, 4.68), bev=0)
    L = [area((0, -1.4, 4.5), (0, -1, 0), 2.6, 230 if zeit == "day" else 130, "#fff0da" if zeit == "day" else "#cfe0ff")]
    return Ort((-1.75, 1.75, -5.5, 2.4), (0, -.1, 0), lampen=L + (innenlicht(zeit, r, warm=.8) if zeit != "day" else []))


def corridor(zeit):
    """Langer Gang mit Türen: Schule, Krankenhaus, Hotel."""
    r = zimmer("#8fa79a", "#a9aeb0", x=1.75, y0=-6, y1=13, h=4.0, dielen=False)
    for i in range(7):
        for x in (-1, 1):
            y = -4.2 + i * 2.6 + (x > 0) * .4
            box((.04, .62, 1.38), P("#e6ddc8", .6), None, (x * 1.72, y, 1.38), bev=.02)
            box((.05, .53, 1.30), P("#5f7f9a", .5, .1), None, (x * 1.69, y, 1.30), bev=.02)
            sphere(.05, P("#d9a441", .3, metal=1), None, (x * 1.60, y - .38, 1.25))
            box((.02, .14, .08), P("#f4efe4", .7), None, (x * 1.63, y, 2.2), bev=.01)
    for x in (-1, 1):
        box((.02, 9.5, .06), P("#d8d0ba", .6), None, (x * 1.72, 3.5, 1.05), bev=.01)
    box((.62, .04, 1.4), P("#8a3a34", .5, .1), None, (0, 12.95, 1.4), bev=.03)
    box((.34, .02, .12), mat("ausgang", "#4fd07a", .5, emit=3, emitcol="#4fd07a"), None, (0, 12.9, 3.15), bev=.02)
    L, hell = [], zeit == "day"
    for i in range(5):
        y = -3.5 + i * 3.4
        an = hell or i % 2 == 0
        box((.42, .16, .03), mat("neon", "#f2fbff", .5, emit=(4 if hell else 2.4) if an else .05), None, (0, y, 3.95), bev=.02)
        if an:
            L.append(area((0, y, 3.8), (0, y, 0), .9, 85 if hell else 34, "#eaf6ff" if hell else "#bfe0e0"))
    if not hell:
        spot((1.2, -3.4, 3.2), (0, 0, 1.6), 190, "#ffd8b0", 46)
        nebel(((6, .25), (10, .5)), "#22383c", .35)
    return Ort((-1.45, 1.45, -5.6, 11), lampen=L, weg="tief")


def cellar(zeit):
    """Keller mit Ziegeln und einer Glühbirne, hier ist es immer dunkel."""
    r = zimmer("#6a5048", "#5a5a60", dielen=False, h=3.9, sockel="#4a3a36")
    for j in range(12):
        for i in range(8):
            box((.31, .02, .13), P(("#8a5a48", "#7c4e40", "#94644e")[(i * 3 + j) % 3], .9), None, (-2.4 + i * .68 + (j % 2) * .34, 2.49, .2 + j * .32), bev=.02)
    regal((-2.3, .6, 0), 90, .8, 2.3, 5, "#5a4030", "ware")
    for x, y, s, d in ((1.9, 1.9, .42, 8), (1.25, 2.05, .30, -12), (1.85, 1.85, .30, 20)):
        box((s, s * .8, s * .8), P("#b08a58", .9), None, (x, y, s * .8 + (.68 if d == 20 else 0)), (0, 0, d), bev=.02)
        box((s * .12, s * .81, s * .81), P("#d8c090", .8), None, (x, y, s * .8 + (.68 if d == 20 else 0)), (0, 0, d), bev=.01)
    cyl(.30, .75, P("#6f8a94", .35, metal=.6), None, (-1.2, 2.0, .75), bev=.05)
    for z in (.3, .75, 1.2):
        cyl(.31, .02, P("#4a5a64", .4, metal=.6), None, (-1.2, 2.0, z), bev=0)
    for i in range(3):
        cyl(.05, 4, P("#7a6a5a", .4, metal=.5), None, (-1.8 + i * .22, 0, 3.65), (90, 0, 0), bev=0)
    cyl(.012, .35, P("#1a1a1a"), None, (.25, .1, 3.6), bev=0)
    sphere(.09, mat("birne", "#fff0c0", .4, emit=14, emitcol="#ffd080"), None, (.25, .1, 3.2))
    area((-1.5, -4.6, 3.7), (0, 0, 1.4), 2.4, 42, "#5f7fdc")
    spot((-1.9, 1.6, 3.5), (0, 0, 1.7), 90, "#7f9cff", 50)
    return Ort(r, lampen=[punkt((.25, -.15, 3.1), 125, "#ffbe70", .08), spot((1.6, -3.2, 3.2), (0, 0, 1.7), 170, "#ffd2a0", 44)])


def restaurant(zeit):
    r = zimmer("#7a4a4a", "#6a4230", streifen="#704242")
    fenster(zeit, -1.3, 2.5, 2.5, .8, .8, "#b88a4a")
    T = P("#f4efe6", .85)
    L = []
    for x, y in ((1.5, 1.3), (-1.75, .9), (1.9, -1.2)):
        cyl(.55, .02, T, None, (x, y, 1.05), bev=.01)
        cyl(.56, .10, P("#c9403e", .9), None, (x, y, .96), r2=.55, bev=0)
        cyl(.05, .5, P("#3a2a24", .4), None, (x, y, .5))
        cyl(.05, .07, P("#ffffff", .3, .4), None, (x + .1, y - .1, 1.14))
        cyl(.17, .012, P("#ffffff", .3, .4), None, (x - .18, y + .1, 1.09), bev=.005)
        cyl(.03, .08, mat("kerze", "#ffe6b0", .5, emit=4, emitcol="#ffb45e"), None, (x + .12, y + .22, 1.15), bev=.01)
        stuhl(None, (x - .1, y + .75, 0), "#4a2e22")
    if zeit != "day":
        L = [punkt((1.5, 1.0, 1.7), 45, "#ffae5a", .1), punkt((-1.75, .6, 1.7), 45, "#ffae5a", .1)]
    for x in (.2, 1.5):
        cyl(.2, .12, mat("haenge", "#ffe0a0", .6, emit=1.6, emitcol="#ffc070"), None, (x, 1.2, 3.6), r2=.08, bev=0)
        cyl(.012, .5, P("#1a1a1a"), None, (x, 1.2, 4.2), bev=0)
    bild(1.3, 2.47, 2.4, .5, .36, "#b0885a")
    return Ort(r, (0, -.2, 0), lampen=innenlicht(zeit, r) + L)


def forest(zeit):
    aussen(zeit)
    d = {"day": 0, "evening": .3, "night": .42}[zeit]
    box((60, 60, .1), mat("waldboden", mix2("#6a7a48", "#101c34", d), .95, vary=(2, .2)), None, (0, 30, -.1), bev=0)
    pfad = P(mix2("#a08a62", "#141c30", d), .95)
    bm, reihen = bmesh.new(), []
    for i in range(120):
        y, m = -9 + i * .22, .30 * math.sin(i * .11)
        reihen.append([bm.verts.new((m + q * (.80 + .07 * math.sin(i * 1.3 + q) + .05 * math.sin(i * .7)), y, .012)) for q in (-1, 1)])
    for a, b in zip(reihen, reihen[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
    meshob("pfad", bm, pfad, None, smooth=False)
    rng = np.random.default_rng(5)
    for i in range(34):
        x = (1 if i % 2 else -1) * rng.uniform(3.6 if i < 9 else 2.3, 4.2 + i * .2)
        baum((x, -6 + i * .85, 0), rng.uniform(.95, 1.45), d, i)
    for i in range(16):
        x = (1 if i % 2 else -1) * rng.uniform(1.1, 2.4)
        sphere(rng.uniform(.15, .32), P(mix2("#4f8a4a" if i % 3 else "#8a8f98", "#101c34", d), .9), None, (x, -2 + i * .7, .08), s=(1.2, 1, .7))
    col, s = schein(zeit)
    nebel(((4.5, .15), (8, .3), (13, .5), (20, .9)) if zeit != "day" else ((9, .12), (15, .3), (23, .8)), col, s * .8)
    L = []
    if zeit != "day":
        L = [spot((1.6, -3.4, 3.8), (0, 0, 1.4), 520, "#ffd6a8", 50)]
        spot((-2.0, 3.0, 4.6), (0, 0, 1.6), 900, "#7f9cff", 44)
    return Ort((-1.7, 1.7, -7, 7), drin=False, lampen=L, weg="tief")


def park(zeit):
    aussen(zeit)
    d = {"day": 0, "evening": .25, "night": .55}[zeit]
    box((60, 60, .1), mat("wiese", mix2("#7cc258", "#14243c", d), .95, vary=(2, .12)), None, (0, 30, -.1), bev=0)
    box((60, .8, .02), P(mix2("#d8c49a", "#14243c", d), .95), None, (0, 0, -.005), bev=0)
    for x, y, s in ((-3.2, 4.5, 1.3), (2.9, 5.2, 1.5), (-1.4, 8.5, 1.6), (5.6, 8, 1.7), (-6, 8, 1.8), (.9, 11, 1.8), (3.4, 13, 2)):
        stadt.baum((x, y, 0), s)
    H = P("#8a5a34", .6)
    for i in range(3):
        box((.95, .07, .03), H, None, (.2, 1.45 + i * .17, .60), bev=.015)
        box((.95, .03, .07), H, None, (.2, 1.95, .82 + i * .18), bev=.015)
    for x in (-.6, 1.0):
        box((.04, .26, .30), P("#3a4358", .4), None, (x, 1.65, .30), bev=.01)
        box((.04, .04, .35), P("#3a4358", .4), None, (x, 1.99, .85), bev=.01)
    rng = np.random.default_rng(2)
    for i in range(60):
        x, y = rng.uniform(-5, 5), rng.uniform(1.1, 9)
        sphere(.055, P(("#ffffff", "#ffd84a", "#ff8fb0")[i % 3], .7), None, (x, y, .08))
    stadt.laterne((-1.6, 1.5, 0), zeit != "day")
    col, s = schein(zeit)
    nebel(((16, .15), (24, .8)) if zeit == "day" else ((8, .25), (14, .5), (24, .9)), col, s)
    L = []
    if zeit != "day":
        L = [spot((1.8, -3.4, 4.0), (0, 0, 1.5), 560, "#ffd2a0", 46)]
        spot((-2.2, 3.0, 4.2), (0, 0, 1.7), 330, "#7f9cff", 40)
    return Ort((-3.5, 3.5, -8, 6), drin=False, lampen=L, sitz=(.2, 1.42, .64))


ORTE = {f.__name__: f for f in (hallway, porch, street, bedroom, living, kitchen, office, store, mall, corridor, cellar, restaurant, forest, park)}
