"""Stil Kinofilm: weiche Figuren mit Haut, einzelnen Haaren, Stoff und Filmlicht.
Aufruf: python kino.py --out /tmp/kino [--figur ben] [--stimmung froh] [--nur kopf,koerper,ort] [--scale .95]
        python kino.py --out /tmp/kino --nach ../cartoon/public/kino      # fertige Teile uebernehmen

Kopf und Koerper haben eigene Masse: Der Kopf ist etwa 1,25 hoch, sein Halspunkt liegt bei HALS."""
import argparse
import os
import shutil

import bpy
from mathutils import Vector
from PIL import Image, ImageChops, ImageEnhance, ImageFilter
from scipy.ndimage import gaussian_filter

from bau import *  # noqa: F401,F403
from bau import Clay, area, ball, block, box, empty, eyemat, link, mat, mix2, np, rgb, roll, rot, sphere, wire, world
from stimmung import MOODS
from teile import Atlas, clear

PPU, TURN = 420, 11
HC, HR = np.array([0, .06, .14]), np.array([.575, .575, .55])   # Mitte und Radien des Schaedels, darauf wachsen die Haare
HALS = -.64
ARM, FORE, BEIN = .44, .40, .50


# ---------------------------------------------------------------- Stoffe
def hautmat():
    m = mat("haut", None, .42, sss=.35, coat=.06, coatr=.4, noise=(70, 3), bump=.05)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Radius"].default_value = (1, .36, .2)
    b.inputs["Subsurface Scale"].default_value = .06
    return m


def haarmat(r=.32):
    m = bpy.data.materials.new("haar")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    h, a = N.new("ShaderNodeBsdfHairPrincipled"), N.new("ShaderNodeAttribute")
    h.parametrization, a.attribute_name = "COLOR", "Col"
    L.new(a.outputs["Color"], h.inputs["Color"])
    h.inputs["Roughness"].default_value, h.inputs["Radial Roughness"].default_value, h.inputs["Random Roughness"].default_value = r, .45, .2
    L.new(h.outputs[0], N["Material Output"].inputs[0])
    return m


def stoff(skala=90, b=.25, sheen=.06):
    return mat("stoff", None, .85, sheen=sheen, noise=(skala, 2), bump=b)


def augmat(iris, pup=.938):
    """Iris mit feinen Strahlen."""
    m = eyemat(iris, pup=pup, ir=.755, white="#fbf7f2")
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket

    def math(op, a, c=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        L.new(a, n.inputs[0])
        if isinstance(c, (int, float)):
            n.inputs[1].default_value = c
        elif c is not None:
            L.new(c, n.inputs[1])
        return n.outputs[0]
    s = N.new("ShaderNodeSeparateXYZ")
    v = N.new("ShaderNodeVectorMath")
    v.operation = "NORMALIZE"
    L.new(N.new("ShaderNodeTexCoord").outputs["Object"], v.inputs[0])
    L.new(v.outputs[0], s.inputs[0])
    c, n, r = N.new("ShaderNodeCombineXYZ"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMapRange")
    L.new(math("ARCTAN2", s.outputs[0], s.outputs[2]), c.inputs[0])
    n.inputs["Scale"].default_value = 9
    L.new(c.outputs[0], n.inputs["Vector"])
    L.new(n.outputs[0], r.inputs[0])
    for i, w in enumerate((.35, .65, .55, 1.7)):
        r.inputs[i + 1].default_value = w
    u, h = N.new("ShaderNodeMix"), N.new("ShaderNodeHueSaturation")
    u.data_type = "FLOAT"
    u.inputs[2].default_value = 1
    L.new(math("LESS_THAN", s.outputs[1], -.755), u.inputs[0])
    L.new(r.outputs[0], u.inputs[3])
    L.new(src, h.inputs["Color"])
    L.new(u.outputs[0], h.inputs["Value"])
    L.new(h.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .05
    return m


# ---------------------------------------------------------------- Haare
def strang(paths, n, farben, parent, dick=.0016, seed=0, flach=.5, wirr=.012, spitze=.12, wurzel=.6, rauh=.32):
    """Straehnen: je Pfad (Punkte, Radius) n Haare, die zur Spitze zusammenlaufen."""
    rng, k = np.random.default_rng(seed), len(paths[0][0])
    s, XX, CC = np.linspace(0, 1, k), [], []
    for P, r in paths:
        P = np.asarray(P, float)
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        U = P - HC
        U -= (U * T).sum(1)[:, None] * T
        U /= np.linalg.norm(U, axis=1)[:, None] + 1e-9
        B = np.cross(T, U)
        a, q = rng.uniform(0, 6.283, n), np.sqrt(rng.random(n))
        u, v, pr = q * np.cos(a), q * np.sin(a), r * np.interp(s, [0, .35, .75, 1], [wurzel, 1, .7, spitze])
        W = rng.normal(0, wirr, (n, 2, 1)) * s[None, None] ** 2
        L = rng.uniform(.88, 1.0, n)[:, None] * s[None] * (k - 1)
        i = np.clip(L.astype(int), 0, k - 2)
        f = (L - i)[..., None]
        X = P[None] + (u[:, None] * pr[None] + W[:, 0])[..., None] * B[None] + (v[:, None] * pr[None] * flach + W[:, 1])[..., None] * U[None]
        XX.append(np.take_along_axis(X, i[..., None], 1) * (1 - f) + np.take_along_axis(X, i[..., None] + 1, 1) * f)
        c = rgb(farben[rng.integers(len(farben))]) * rng.uniform(.75, 1.25)
        CC.append(np.clip(c * rng.uniform(.75, 1.3, (n, 1)), 0, 1))
    X, C = np.concatenate(XX), np.concatenate(CC)
    N_ = len(X)
    h = bpy.data.hair_curves.new("haar")
    h.add_curves([k] * N_)
    h.attributes["position"].data.foreach_set("vector", X.astype(np.float32).ravel())
    r = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", (dick * np.tile(1 - .7 * s ** 2, N_)).astype(np.float32))
    a = h.attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[np.repeat(C, k, 0), np.ones(N_ * k)].astype(np.float32).ravel())
    h.materials.append(haarmat(rauh))
    return link(bpy.data.objects.new("haar", h), parent)


def zmin(dy, t):
    return np.interp(dy, *t)


def wurzeln(n, t):
    """Gleichmaessig verteilte Richtungen, an denen Haare wachsen; t = Haaransatz (vorn .. hinten, Hoehe)."""
    i = np.arange(n) + .5
    z, a = 1 - 2 * i / n, np.pi * (1 + 5 ** .5) * i
    D = np.c_[np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z]
    return D[D[:, 2] > zmin(D[:, 1], t)]


def pfad(d, flow, L, lift, k=12, start=1.0, frei=None):
    """Haar entlang des Schaedels; unterhalb von frei haengt es gerade herunter."""
    p = HC + HR * d * start
    P = [p]
    for i in range(1, k):
        if frei is not None and p[2] < frei:
            p = p + np.array((p[0] * .06, 0, -1)) * L / (k - 1)
        else:
            q = (p - HC) / HR
            nn = q / HR
            nn /= np.linalg.norm(nn)
            f = flow(p)
            f = f - (f @ nn) * nn
            f /= np.linalg.norm(f) + 1e-9
            p = p + f * L / (k - 1)
            q = (p - HC) / HR
            p = HC + HR * q / np.linalg.norm(q) * (start + lift(i / (k - 1)))
        P.append(p)
    return np.array(P)


VOLL = ([-1, -.7, -.3, .0, .2, 1], [.80, .72, .48, .12, -.15, -.5])   # Haaransatz mit hoher Stirn
ENG = ([-1, -.7, -.3, .0, .2, 1], [.66, .58, .38, .06, -.2, -.6])


def frisur(f, K):
    art, H, r = f["frisur"], f["haar"], np.random.default_rng(f.get("seed", 2))
    if art in ("wuschel", "kurz"):
        KR, kurz = np.array((-.10, .24, .66)), art == "kurz"
        PF = []
        for d in wurzeln(560 if not kurz else 760, f["ansatz"]):
            w, vorn = r.normal(0, .22 if not kurz else .12, 3), max(0, -d[1])

            def flow(p):
                v = (p[1] < 0) * np.array((.75, -.25, 0)) * min(1, max(0, (.1 - p[1]) * 2.2))
                q = p - KR
                return q / (np.linalg.norm(q) + .05) + v + w
            ln = r.uniform(.22, .33) - .04 * vorn if not kurz else r.uniform(.15, .2)
            h, u = (r.uniform(.05, .12) + .12 * max(0, d[2]), r.uniform(0, .16)) if not kurz else (r.uniform(.04, .07) + .10 * max(0, d[2]) * vorn, .02)
            PF.append((pfad(d, flow, ln, lambda s: h * np.sin(min(s * 1.9, 1.57)) + u * s ** 3), r.uniform(.045, .065)))
        strang(PF, 150, H, K, .002, 1, .55, .02)
    if art == "dutt":
        DU = np.array((0, .22, .72))
        PF = []
        for d in wurzeln(1300, f["ansatz"]):
            w, p, h = r.normal(0, .05, 3), HC + HR * d, r.uniform(.075, .105)
            ln = min(np.linalg.norm(DU - p) * .95, .62)
            PF.append((pfad(d, lambda q: DU - q + w, ln * r.uniform(.9, 1.05), lambda s: h * np.sin(min(s * 2.6, 1.57)), start=.965), r.uniform(.026, .042)))
        strang(PF, 75, H, K, .0019, 1, .7, .010, .8, .55)
        B = []
        for i in range(26):
            a, t, q, R = i * .62, np.linspace(0, 4.2, 12), np.radians(-28 + i * 4.4), .25
            B.append((np.c_[R * np.cos(q) * np.cos(a + t), .24 + R * np.cos(q) * np.sin(a + t), .86 + R * .85 * np.sin(q + .16 * np.sin(t * 1.5))], .075))
        strang(B, 420, H, K, .002, 5, .8, .006, .7)
        for a in range(2):
            wire([(-.36 + a * .25, .22, 1.1 - a * .42), (.42 - a * .1, .18, .66 + a * .42)], .017, mat("nadel", "#e23e6d", .2, coat=1), K)
    if art == "lang":
        PF = []
        for d in wurzeln(900, f["ansatz"]):
            w = r.normal(0, .05, 3)

            def flow(p):   # Seitenscheitel, dann nach unten
                s = 1 if p[0] > -.14 else -1
                return np.array((s * 1.1 * max(0, p[2] - .1), .75 * max(0, .25 - p[1]), -.55 - max(0, .5 - p[2]))) + w
            h, ln = r.uniform(.09, .14), r.uniform(1.15, 1.35)
            PF.append((pfad(d, flow, ln, lambda s: h * np.sin(min(s * 5, 1.57)), k=18, start=.97, frei=.02), r.uniform(.035, .055)))
        strang(PF, 110, H, K, .0021, 1, .7, .012, .5, .7)
    if art == "locken":
        PF = []
        for d in wurzeln(620, f["ansatz"]):
            p, t = HC + HR * d * .97, np.linspace(0, 1, 26)
            a = np.cross(d, (0.1, .2, 1))
            a /= np.linalg.norm(a)
            b, o, R, ln = np.cross(d, a), r.uniform(0, 6.3), r.uniform(.028, .042), r.uniform(.24, .34)
            q = o + t * 15
            PF.append((p + d[None] * (t * ln)[:, None] + (np.sin(t * 3.1) ** .5 * R)[:, None] * (np.cos(q)[:, None] * a + np.sin(q)[:, None] * b), .02))
        strang(PF, 90, H, K, .0022, 1, .9, .006, .7, .8, rauh=.4)
    if art == "kranz":
        PF = []
        for d in wurzeln(900, ([-1, -.3, -.1, .15, 1], [2, 2, -.2, -.32, -.5])):
            if d[2] > .30 + r.uniform(-.05, .08):
                continue
            w, h = r.normal(0, .2, 3), r.uniform(.05, .10)
            PF.append((pfad(d, lambda p: np.array((p[0] * .3, .8, -.5)) + w, .20, lambda s: h * np.sin(min(s * 2, 1.57))), .05))
        strang(PF, 130, H, K, .002, 1, .6, .02)
    if art == "tuch":
        c = Clay((-.85, -.75, -1.05), (.85, .85, .9), .012, f["tuch"])
        c.add(ball((0, .10, .12), (.66, .64, .63))).add(roll((0, .08, -.35), (0, .08, -.60), .42, .36), k=.2)
        c.carve(ball((0, -.62, -.02), (.455, .52, .50)), k=.05)
        for z, s in ((-.52, .37), (-.62, .39), (-.72, .41)):   # Falten am Hals
            c.add(roll((-s, -.16, z + .08), (0, -.36, z), .055), k=.05).add(roll((0, -.36, z), (s, -.16, z + .05), .055), k=.05)
        c.object("tuch", stoff(120, .2, .7), .012, .0, parent=K)
    if art == "fuehler":
        G = mat("fuehler", f["skin"], .4, sss=.2)
        for x in (-1, 1):
            wire([(x * .20, .02, .62), (x * .26, .0, .82), (x * .38, -.04, .96)], .028, G, K, taper=[1, .8, .7])
            sphere(.085, mat("kugel", "#ffd23a", .25, coat=1, sss=.2), K, (x * .39, -.05, 1.02))


# ---------------------------------------------------------------- Kopf
# je Mund drei Stufen: halbe Breite, halbe Hoehe der Oeffnung, Biegung (> 0 lacht)
MUND = {
    "ruhig": ((.115, 0, .9), (.11, .035, .6), (.12, .075, .4)),
    "froh": ((.155, 0, 1.7), (.16, .055, 1.4), (.165, .095, 1.1)),
    "lacht": ((.185, .095, 1.4), (.19, .115, 1.3), (.20, .14, 1.1)),
    "wuetend": ((.12, 0, -2.0), (.125, .045, -1.5), (.14, .09, -1.1)),
    "tobt": ((.17, .085, -.9), (.175, .11, -.8), (.185, .14, -.6)),
    "ernst": ((.105, 0, -.4), (.105, .035, -.3), (.12, .07, 0)),
    "angst": ((.13, .025, -1.8), (.14, .055, -1.5), (.145, .09, -1.1)),
    "traurig": ((.115, 0, -2.6), (.12, .04, -2.1), (.13, .075, -1.6)),
    "schock": ((.075, .08, 0), (.085, .105, 0), (.10, .135, 0)),
}


def schaedel(f):
    """Alles am Kopf, was bei jeder Stimmung gleich ist."""
    S = f["skin"]
    c, rot_ = Clay((-.75, -.85, -.98), (.75, .8, .8), f.get("voxel", .0105), S), mix2(S, f.get("rot", "#e8453a"), .42)
    c.add(ball((0, .05, .13), (.555, .555, .535))).add(ball((0, -.07, -.27), f.get("kiefer", (.45, .42, .35))), k=.2)
    w, nz, hell = f.get("backe", 1), f.get("nase", 1), f.get("ohr", 1)
    for x in (-1, 1):
        c.add(ball((x * .26, -.29, -.23), (.19 * w, .17 * w, .165 * w)), k=.10)
        if hell:
            c.add(ball((x * .565, .07, -.04), (.06, .125, .165), rot(0, x * 10, x * -22)), k=.03)
            c.carve(ball((x * .615, .02, -.03), (.035, .07, .105), rot(0, x * 10, x * -22)), k=.03)
    c.add(ball((0, -.34, -.50), (.19, .12, .10)), k=.14)
    c.add(roll((0, -.46, .06), (0, -.55, -.09), .045, .055), k=.08).add(ball((0, -.60, -.12), np.array((.083, .078, .068)) * nz), k=.05)
    for x in (-1, 1):
        c.add(ball((x * .062 * nz, -.565, -.137), np.array((.045, .05, .04)) * nz), k=.03)
        c.carve(ball((x * .036 * nz, -.60, -.183 * (.5 + .5 * nz)), .016 * nz), mix2(S, "#5a1a14", .7), k=.015)
    c.add(roll((0, .04, -.45), (0, .06, HALS), .15, .15), k=.09)
    for x in (-1, 1):
        c.paint(ball((x * .33, -.38, -.20), (.17, .25, .13)), rot_, .16, f.get("rouge", .5))
        c.paint(ball((x * .60, .05, -.03), (.1, .18, .2)), rot_, .12, .4)
    c.paint(ball((0, -.62, -.12), (.09, .09, .07)), rot_, .09, .45)
    r = np.random.default_rng(4)
    for _ in range(f.get("sommer", 0)):
        x, z = r.uniform(-.36, .36), -.10 + r.uniform(-.07, .05)
        c.paint(ball((x, -.5, z), (.009, .3, .009)), mix2(S, "#8a4420", .6), .008, .75)
    for a, b, rr in f.get("falten", ()):
        c.carve(roll(a, b, rr), mix2(S, "#a04a3a", .3), k=.03)
    if f["frisur"] in ("wuschel", "kurz", "dutt", "lang", "locken"):   # Kopfhaut unter den Haaren dunkler
        def grenze(p):
            q = (p - HC) / HR
            q = q / (np.linalg.norm(q, axis=-1)[..., None] + 1e-9)
            return (zmin(q[..., 1], f["ansatz"]) - q[..., 2]) * .55 + .02
        c.paint((grenze, HC, .9), mix2(f["haar"][0], "#000000", .2), .05)
    return c


def auge(c, f, m, i, x, p, er, K, zu, kneif):
    """Lider aus der Haut, Augapfel, Lidstrich und Wimpern."""
    S = f["skin"]
    lid = m["lid"][i] if isinstance(m["lid"], tuple) else m["lid"]
    low, D = m.get("low", 0), mat("wimper", f.get("wimper", "#1c0f0a"), .5)
    c.add(ball(p, er * 1.10), mix2(S, "#c8604a", f.get("lidrot", .12)), k=.045)
    wl = f.get("wl", 0)
    if zu or kneif:   # geschlossen: ein Bogen, beim Lachen nach oben
        rr, pts = er * 1.11, []
        for t in np.linspace(-1, 1, 15):
            X, Z = t * er * .9, (er * (.30 - .52 * t * t) if kneif else er * (-.42 + .36 * t * t))
            pts.append((p[0] + X, p[1] - np.sqrt(max(rr ** 2 - X * X - Z * Z, 1e-4)) - .002, p[2] + Z))
        wire(pts, .0125, D, K, taper=[.4] + [1] * 13 + [.4])
        return
    w, auf = er * .93, er * max(.18, .97 - lid * .92 - low * .5)
    ti, off = -m["tilt"] * .75 * x, er * (low * .32 - lid * .36)
    c.carve(ball((p[0], p[1] - .2, p[2] + off), (w, .36, auf), rot(0, ti, 0)), mix2(S, "#b04a3c", .45), k=.012)
    g = m["gaze"]
    sphere(er, augmat(f["iris"], {"klein": .955, "gross": .91}.get(m.get("pup"), .938)), K, p, (-g[1], 0, g[0] - TURN * .6 - x * 2))
    R, rr, pts, TT = rot(0, ti, 0), er * 1.105, [], np.linspace(np.pi * .99, np.pi * .01, 19)
    for t in TT:
        v = R @ np.array((w * np.cos(t), 0, auf * np.sin(t)))
        v[2] += off
        pts.append((p[0] + v[0], p[1] - np.sqrt(max(rr ** 2 - v[0] ** 2 - v[2] ** 2, 1e-4)) + .004, p[2] + v[2]))
    wire(pts, .0085, D, K, taper=[.3] + [1] * 17 + [.4])
    for j in range(1, 18):
        if wl <= 0 or np.cos(TT[j]) * x < -.25:
            continue
        a, dx = np.array(pts[j]), np.cos(TT[j])
        q = wl * (1 + .5 * abs(dx))
        wire([a, a + q * np.array((dx * .45, -.75, .15)), a + q * np.array((dx * .85, -1.15, .75))], .0045, D, K, taper=[1, .7, .1])


def mund(c, f, m, stufe, K):
    S = f["skin"]
    w, h, bieg = MUND[m["mund"]][stufe]
    lip, z0, dl = mix2(S, f.get("lippe", "#d0484a"), .45), -.345 - h * .28, f.get("dl", .7)

    def tief(x):   # Gesicht woelbt sich nach hinten
        return -.50 + .30 * x * x
    if h < .02:
        M = [np.array((x * w, tief(x * w), z0 + bieg * (x * w) ** 2)) for x in np.linspace(-1, 1, 15)]
        for a, b, x in zip(M, M[1:], np.linspace(-1, 1, 15)):
            t, u = 1 - .75 * abs(x + .07) ** 2, np.array((0, 0, .020))
            c.add(roll(a + u, b + u, .022 * t * dl + .004), lip, k=.03).add(roll(a - u * 1.15, b - u * 1.15, .027 * t * dl + .004), lip, k=.03)
        for a, b in zip(M, M[1:]):
            c.carve(roll(a + (0, -.02, 0), b + (0, -.02, 0), .0065), "#6a1a1a", k=.012)
        for s, q in ((-1, M[0]), (1, M[-1])):
            c.carve(ball(q + np.array((s * .012, -.02, 0)), (.014, .03, .018)), mix2(S, "#8a2a20", .5), k=.03)
        return
    c.add(ball((0, -.33, -.49 - h * .32), (.17, .13, .10 + h * .2)), k=.14)   # Kinn geht mit
    T = np.linspace(0, 2 * np.pi, 25)
    rand = [np.array((w * np.cos(t), tief(w * np.cos(t)) + .004, z0 + h * np.sin(t) * (1 - .2 * np.cos(t) ** 2) + bieg * (w * np.cos(t)) ** 2)) for t in T]
    for a, b in zip(rand, rand[1:]):
        c.add(roll(a, b, .021 * dl + .006), lip, k=.022)
    c.carve(ball((0, -.50, z0), (w, .22, h), bend=bieg), "#3a0a10", k=.012)
    c.carve(ball((0, -.36, z0), (w * 1.05, .10, h * 1.02), bend=bieg), "#3a0a10", k=.01)
    zahn, zunge = mat("zahn", "#fffaf0", .2, coat=.6, sss=.1), mat("zunge", "#e8607a", .4, coat=.4, sss=.2)
    if h > .045:
        n = 13
        X = np.linspace(-w * .86, w * .86, n)
        oben = [z0 + bieg * x * x + h * np.sqrt(max(0, 1 - (x / w) ** 2)) for x in X]
        wire([(x, tief(x) + .055, z - h * .16) for x, z in zip(X, oben)], h * .30, zahn, K, taper=[.5] + [1] * (n - 2) + [.5])
    sphere(1, zunge, K, (0, -.40, z0 - h * .78), s=(w * .62, .09, h * .46))


def brauen(f, m, E, er, K):
    aussen, innen = m["brow"]
    PB = []
    for x, e in zip((-1, 1), E):
        i, a = innen * 1.05 - .01, aussen * .95 - .03
        i, a = min(i, .125), min(a, .115)   # sonst verschwinden sie in den Haaren
        mi = (a + i) / 2 + .035
        Q = [np.array((e[0] - x * er * .75, -.515, e[2] + er + i)), np.array((e[0] + x * er * .15, -.52, e[2] + er + mi)), np.array((e[0] + x * er * 1.12, -.40, e[2] + er + a))]
        t = np.linspace(0, 1, 8)[:, None]
        G = (1 - t) ** 2 * Q[0] + 2 * t * (1 - t) * (2 * Q[1] - .5 * (Q[0] + Q[2])) + t ** 2 * Q[2]
        for j in range(5):
            v = G.copy()
            v[:, 2] += (j - 2) * .008 * np.linspace(1, .3, 8)
            PB.append((v, .017 * f.get("bd", 1)))
    strang(PB, 160, f.get("bhaar", f["haar"]), K, .0019, 3, .7, .006, .18, .2, rauh=.4)


_S = {}


def kopf(f, mn, stufe, zu=False):
    m = MOODS[mn]
    K = empty((0, 0, 0), (0, 0, TURN))
    if f["name"] not in _S:
        _S.clear()
        _S[f["name"]] = schaedel(f)
    b = _S[f["name"]]
    c = Clay.__new__(Clay)
    c.lo, c.v, c.base, c.d, c.c = b.lo, b.v, b.base, b.d.copy(), b.c.copy()
    if mn in ("tobt", "wuetend"):   # Wut steigt ins Gesicht, der Rand bleibt hautfarben
        c.paint(ball((0, -.50, -.05), (.34, .5, .34)), mix2(f["skin"], "#e0202a", .55), .30, .8 if mn == "tobt" else .4)
    er = f.get("er", .185)
    E = [(x * f.get("abst", .205), -.375, .07) for x in (-1, 1)]
    for i, (x, p) in enumerate(zip((-1, 1), E)):
        auge(c, f, m, i, x, p, er, K, zu, mn == "lacht")
    mund(c, f, m, stufe, K)
    c.object("kopf", hautmat(), 0, 0, parent=K)
    if f["frisur"] != "fuehler":
        brauen(f, m, E, er, K)
    frisur(f, K)
    if f.get("brille"):
        go = mat("gold", f["brille"], .16, metal=1)
        B = empty((0, -.655, -.045), (-9, 0, 0), K)
        for x in (-1, 1):
            T = np.linspace(0, 2 * np.pi, 28, endpoint=False)
            wire([(x * .205 + .165 * np.cos(t) * (1 + .05 * x * np.cos(t)), .045 * np.cos(t) * x, .135 * np.sin(t)) for t in T], .0125, go, B, cyc=True)
            wire([(x * .37, .04, .02), (x * .50, .16, .05), (x * .575, .62, .10)], .0095, go, B)
        wire([(-.045, 0, .03), (0, -.025, .055), (.045, 0, .03)], .011, go, B)
    if f.get("bart"):
        r, PF = np.random.default_rng(6), []
        for i in range(90):
            x = r.uniform(-1, 1)
            PF.append((np.array([(x * .10 + np.sign(x) * .16 * s, -.565 + .05 * abs(x) + .07 * s, -.225 + .012 * r.normal() - .05 * s ** 1.5 * (1 + abs(x))) for s in np.linspace(0, 1, 8)]), .022))
        strang(PF, 90, f["haar"], K, .002, 8, .8, .010)
    if f.get("perlen"):
        for x in (-1, 1):
            sphere(.046, mat("perle", "#fff4e8", .15, coat=1, sss=.1), K, (x * .560, -.02, -.215))


# ---------------------------------------------------------------- Koerper: Halspunkt, Schulter, Ellbogen, Huefte und Knie liegen je bei (0, 0, 0)
def streifen(c, f, lo, hi):
    if f.get("top2"):
        for z in np.arange(lo, hi, .155):
            c.paint(block((0, 0, z), (2, 2, .026), .005), f["top2"], .012)


def koerper(f, e):
    c = Clay((-.75, -.5, -1.25), (.75, .5, .2), .011, f["top"])
    c.add(ball((0, .02, -.34), (.40, .27, .34))).add(ball((0, 0, -.72), (f.get("bauch", .35), f.get("bauch", .35) * .82, .34)), k=.2)
    c.add(roll((-.27, .02, -.17), (.27, .02, -.17), .145), k=.10)
    streifen(c, f, -1.0, -.2)
    c.add(ball((0, 0, -.96), (.335, .26, .17)), f["hose"], k=.03)
    if f.get("einsatz"):
        c.paint(ball((0, -.3, -.42), (.17, .4, .52)), f["einsatz"], .012)
    c.carve(ball((0, -.10, .02), (.22, .25, .20)), k=.03)
    c.add(roll((0, .02, -.10), (0, .02, -.25), .155, .18), f["skin"], k=.015)
    c.object("koerper", stoff(110, .3), .012, .006, .22, parent=e)
    if f.get("perlen"):
        for i in range(15):
            a = np.pi * (1.06 + .88 * i / 14)
            sphere(.034, mat("perle", "#fff4e8", .15, coat=1, sss=.1), e, (.24 * np.cos(a), -.03 + .27 * np.sin(a), -.13 + .13 * np.sin(a)))
    elif not f.get("top2"):
        for z in (-.42, -.60, -.78):
            sphere(.026, mat("knopf", "#fff4dc", .3, coat=1), e, (0, -.30, z), s=(1, .4, 1))


def oberarm(f, e):
    c = Clay((-.3, -.3, -.75), (.3, .3, .3), .009, f["top"])
    c.add(roll((0, 0, 0), (0, 0, -ARM), .135, .115))
    streifen(c, f, -.55, .2)
    c.object("arm", stoff(110, .3), .010, .005, .2, parent=e)


def unterarm(f, e):
    c = Clay((-.3, -.3, -.7), (.3, .3, .3), .009, f["top"])
    c.add(roll((0, 0, 0), (0, 0, -FORE * .74), .118, .108)).add(roll((0, 0, -FORE * .76), (0, 0, -FORE * .80), .112), f.get("top2") or mix2(f["top"], "#ffffff", .25), k=.01)
    streifen(c, f, -.22, .2)
    c.object("arm", stoff(110, .3), .008, .004, .2, parent=e)


def hand(f, art, e):
    """Handflaeche nach innen, Daumen zur Koerpermitte vorn."""
    c = Clay((-.3, -.35, -.95), (.3, .3, -.2), .0075, f["skin"])
    z = -FORE - .03
    c.add(roll((0, 0, z + .10), (0, 0, z), .062, .07)).add(ball((0, 0, z - .08), (.098, .075, .105)), k=.04)

    def finger(P, r):
        P = [np.array(p, float) for p in P]
        for a, b in zip(P, P[1:]):
            c.add(roll(a, b, r, r * .94), k=.013)
        c.paint(ball(P[-1], (.045, .045, .045)), mix2(f["skin"], "#e8453a", .4), .05, .5)
    for i, x in enumerate((-.072, -.024, .024, .072)):
        ln = (.115, .145, .15, .125)[i]
        if art == "offen":
            finger([(x, 0, z - .14), (x * 1.18, -.018, z - .14 - ln * .55), (x * 1.22, -.055, z - .14 - ln)], .0315)
        elif art == "zeigen" and i == 2:
            finger([(x, -.01, z - .14), (x, -.015, z - .23), (x, -.02, z - .33)], .033)
        else:
            finger([(x, -.02, z - .14), (x, -.09, z - .165), (x, -.125, z - .11), (x, -.09, z - .065)], .034)
    if art == "offen":
        finger([(.07, -.03, z - .04), (.135, -.06, z - .09), (.155, -.085, z - .155)], .034)
    else:
        finger([(.075, -.03, z - .03), (.09, -.10, z - .06), (.03, -.155, z - .09)], .035)
    c.object("hand", hautmat(), 0, 0, parent=e)


def schenkel(f, e):
    c = Clay((-.3, -.3, -.8), (.3, .3, .3), .009, f["hose"])
    c.add(roll((0, 0, 0), (0, 0, -BEIN), .172, .138))
    c.object("bein", stoff(70, .3), .010, .005, .2, parent=e)


def wade(f, e):
    c = Clay((-.35, -.5, -.85), (.35, .35, .3), .009, f["hose"])
    c.add(roll((0, 0, 0), (0, 0, -BEIN + .10), .138, .125)).add(roll((0, 0, -BEIN + .09), (0, 0, -BEIN + .07), .138), mix2(f["hose"], "#ffffff", .15), k=.01)
    c.object("bein", stoff(70, .3), .010, .005, .2, parent=e)
    c = Clay((-.35, -.6, -.85), (.35, .35, -.2), .009, f["schuh"])
    c.add(ball((.02, -.10, -BEIN - .03), (.135, .235, .11))).add(ball((0, .04, -BEIN + .03), (.12, .13, .11)), k=.06)
    c.carve(block((0, 0, -BEIN - .35), (1, 1, .235), .01), k=.02)
    c.add(block((.02, -.09, -BEIN - .10), (.13, .225, .028), .028), f.get("sohle", "#f7f4ec"), k=.008)
    c.object("schuh", mat("schuh", None, .4, coat=.3), 0, 0, parent=e)


def fa(*x):
    return [((s * a[0], a[1], a[2]), (s * b[0], b[1], b[2]), r) for a, b, r in x for s in (-1, 1)]


NASOLABIAL = ((.13, -.62, -.17), (.235, -.52, -.345), .010)
FIGUREN = {
    "ben": dict(skin="#f6b98e", frisur="wuschel", haar=["#7a3416", "#8f4420", "#a4552a"], bhaar=["#6a2c12", "#7a3416"], ansatz=VOLL, iris="#4f9a5a", er=.192, abst=.21, backe=1.1,
                rouge=.6, sommer=30, wimper="#5a2a18", lippe="#e0705a", bd=1.25, top="#4f86c8", top2="#dfeefc", hose="#3b4a6b", schuh="#e2473c"),
    "oma": dict(skin="#f0b896", frisur="dutt", haar=["#e4e0e8", "#cfcad8", "#f2eff4"], bhaar=["#a8a2b0", "#8f8a9a"], ansatz=ENG, iris="#4a86c8", er=.170, abst=.20, backe=1.08, rouge=.75,
                nase=1.18, kiefer=(.43, .40, .31), wl=.045, lidrot=.3, lippe="#c81e3c", brille="#e8a83a", perlen=True, top="#8a3f8f", einsatz="#fff0dc", hose="#5a4a72", schuh="#5a3040", bauch=.38,
                falten=fa(NASOLABIAL, ((.47, -.36, .06), (.52, -.27, .075), .007), ((.47, -.36, .01), (.52, -.27, -.01), .007)) + [((-.17, -.505, .47), (.2, -.505, .488), .0075)]),
    "lena": dict(skin="#e9a77f", frisur="lang", haar=["#3a2018", "#4a2a1c", "#2e1812"], ansatz=ENG, iris="#7a4a22", er=.190, abst=.205, nase=.82, kiefer=(.42, .40, .34), wl=.055, lippe="#d8405a",
                 rouge=.5, top="#f2b233", hose="#3a5f86", schuh="#f4f0e8", sohle="#e2473c", bd=.85),
    "kiki": dict(skin="#8a5232", frisur="locken", haar=["#1c1210", "#2a1a14", "#241612"], ansatz=ENG, iris="#5a3216", er=.196, abst=.21, nase=1.05, backe=1.1, wl=.05, lippe="#a83248", rot="#c03a30",
                 rouge=.35, top="#e8508a", top2="#ffd9e6", hose="#5b4fb0", schuh="#ffcf3a"),
    "paul": dict(skin="#d99a6c", frisur="kurz", haar=["#1e1614", "#2a1e1a", "#181210"], ansatz=VOLL, iris="#3f2a18", er=.175, abst=.20, nase=1.2, kiefer=(.48, .43, .37), lippe="#c06a55", bd=1.5,
                 bart=True, rouge=.3, top="#3f9b6c", hose="#4a4238", schuh="#6a4a30", bauch=.40),
    "rolf": dict(skin="#f2b08a", frisur="kranz", haar=["#d8d4d0", "#c4bfba", "#eceae6"], bhaar=["#c0bab4", "#a8a29c"], ansatz=VOLL, iris="#5a86a0", er=.165, abst=.195, nase=1.4, kiefer=(.48, .43, .37),
                 rouge=.8, bart=True, bd=1.6, lippe="#d06a58", top="#c8563a", einsatz="#f4ead6", hose="#5a6470", schuh="#4a3428", bauch=.44,
                 falten=fa(NASOLABIAL) + [((-.17, -.505, z), (.2, -.505, z + .018), .0075) for z in (.47, .535)]),
    "nour": dict(skin="#d9a077", frisur="tuch", tuch="#2f9d95", haar=["#2a1a14"], ansatz=ENG, iris="#5a3a1c", er=.188, abst=.205, nase=.9, wl=.055, lippe="#c84058", rouge=.45, ohr=0, bd=.9,
                 top="#2f6f8f", hose="#28445c", schuh="#e9c46a"),
    "zorp": dict(skin="#6cc24a", frisur="fuehler", haar=["#3a7a2a"], ansatz=VOLL, iris="#7a3ab8", er=.215, abst=.225, nase=.55, lippe="#3f7a34", rot="#2f8a3a", rouge=.5, kiefer=(.43, .40, .34), ohr=0,
                 wimper="#1f4a1a", top="#7a5ae0", top2="#b9a6ff", hose="#3a3470", schuh="#ff9a3c"),
}

GESICHT, MUNDFELD, AUGEN = (-.50, -.68, .60, .58), (-.27, -.68, .37, -.14), (-.46, -.17, .52, .30)   # Bildausschnitte (x0, z0, x1, z1)


def leeren():
    """Filmlicht: warmes Hauptlicht von links, kuehle Kante von hinten rechts."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    clear()
    world("#8a94b8", .55)
    area((-3.2, -5.2, 2.6), (0, 0, 0), 2.2, 430, "#ffe2bd")
    area((5.0, -2.2, .2), (0, 0, -.1), 3.0, 130, "#a9c0ff")
    area((2.6, 3.0, 2.2), (0, 0, .1), 1.6, 260, "#bcd2ff")
    area((-2.8, 2.6, 1.2), (0, 0, 0), 1.4, 120, "#ffb87a")
    sc = bpy.context.scene
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Punchy", .85


def weicher_rand(datei, r):
    b = Image.open(datei).convert("RGBA")
    m = Image.new("L", b.size, 0)
    m.paste(255, (r, r, b.width - r, b.height - r))
    b.putalpha(ImageChops.multiply(b.getchannel("A"), m.filter(ImageFilter.BoxBlur(r // 2))))
    b.save(datei, quality=86, method=6)


GELENK = {"unterarm": (.11, -.07), "wade": (.13, -.08), "hand_offen": (-.385, -.415), "hand_faust": (-.385, -.415), "hand_zeigen": (-.385, -.415),
          "koerper": (-1.14, -1.03)}   # von hier (durchsichtig) bis hier (deckend): so geht ein Teil weich in das darunter ueber


def weiches_gelenk(A, n, teil):
    datei, (leer, voll) = os.path.join(A.out, n, teil + ".webp"), GELENK[teil]
    b = np.array(Image.open(datei).convert("RGBA"))
    z = (A.m[f"{n}/{teil}"][3] * A.scale - np.arange(len(b))) / (PPU * A.scale)
    t = np.clip((z - leer) / (voll - leer), 0, 1)
    b[..., 3] = (b[..., 3] * (t * t * (3 - 2 * t))[:, None]).astype(np.uint8)
    Image.fromarray(b).save(datei, quality=90, method=6)


def ruecken_frei(A, n):
    """Lange Haare fallen hinter die Schultern: Im Kopfbild enden sie am Hals, der Rest liegt als eigenes Teil
    „hinten“ hinter dem Koerper und bewegt sich mit dem Kopf."""
    k = PPU * A.scale
    g, m = Image.open(os.path.join(A.out, n, "kopf.webp")).convert("RGBA"), A.m[f"{n}/kopf"]
    oben = round((m[3] - .30 * PPU) * A.scale)
    g.crop((0, oben, g.width, g.height)).save(os.path.join(A.out, n, "hinten.webp"), quality=86, method=6)
    A.m[f"{n}/hinten"] = [m[0], round((g.height - oben) / A.scale, 1), m[2], round(m[3] - oben / A.scale, 1)]
    A.save()
    for name in [x for x in A.m if x.startswith(n + "/") and x[-1] in "012"]:
        datei = os.path.join(A.out, name + ".webp")
        b = Image.open(datei).convert("RGBA")
        py = A.m[name][3] * A.scale
        m = Image.new("L", b.size, 255)
        m.paste(0, (0, round(py - .02 * k), b.width, b.height))
        b.putalpha(ImageChops.darker(b.getchannel("A"), m.filter(ImageFilter.GaussianBlur(.018 * k))))
        b.save(datei, quality=90, method=6)


def einsetzen(A, basis, neu, ziel):
    """Nur ein Ausschnitt wurde neu gerechnet: mit weichem Rand in das Grundbild setzen."""
    bild, stueck = (Image.open(os.path.join(A.out, n + ".webp")).convert("RGBA") for n in (basis, neu))
    k, m = A.m[basis], A.m.pop(neu)
    ecke = (round((k[2] - m[2]) * A.scale), round((k[3] - m[3]) * A.scale))
    r = round(.035 * PPU * A.scale)
    maske, weich, voll = Image.new("L", stueck.size, 0), Image.new("L", bild.size, 0), bild.copy()
    maske.paste(255, (r, r, stueck.width - r, stueck.height - r))
    weich.paste(maske.filter(ImageFilter.BoxBlur(r // 2)), ecke)
    voll.paste(stueck, ecke)
    Image.composite(voll, bild, weich).save(os.path.join(A.out, ziel + ".webp"), quality=86, method=6)
    os.remove(os.path.join(A.out, neu + ".webp"))
    A.m[ziel] = list(k)
    A.save()
    print(ziel, flush=True)


# ---------------------------------------------------------------- Kulissen: Raeume mit Tiefe und unscharfem Hintergrund, Breite fuer 16:9
WAND = {"kitchen": ("#5f8fae", "#e9e2d2"), "office": ("#8a9a72", "#d9cfb8"), "meeting": ("#7a86a8", "#d8d6d2"), "door": ("#b8704a", "#e6d2b4"),
        "home": ("#b4604c", "#e2c09a"), "party": ("#8a5aa0", "#f0c8d8")}


def glatter_rand(im, r):
    """Die Unschaerfe laesst den Rand zum durchsichtigen Himmel koernig: Rand weichzeichnen, Farbe vorher nach aussen ziehen."""
    b = np.asarray(im.convert("RGBA")).astype(np.float32) / 255
    a = b[..., 3:]

    def weich(x, q):
        return gaussian_filter(x, (q, q, 0))
    farbe = weich(b[..., :3] * a, r * 1.6) / np.maximum(weich(a, r * 1.6), .004)
    fest = weich((a > .995).astype(np.float32), r * .5)
    aus = np.concatenate([b[..., :3] * fest + np.clip(farbe, 0, 1) * (1 - fest), weich(a, r)], -1)
    return Image.fromarray((np.clip(aus, 0, 1) * 255).astype(np.uint8))


def kulisse(A, name):
    if not A.todo("ort/" + name):
        return
    import raeume
    import stadt
    from puppen import stoff as bastelstoff
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stadt._M.clear()
    sc, draussen, nacht = bpy.context.scene, name in ("outside", "nacht"), name == "nacht"
    if draussen:
        stadt.strasse(nacht)
        world("#24346e" if nacht else "#a8c4f0", .5 if nacht else .75)
        s = bpy.data.lights.new("sonne", "SUN")
        s.energy, s.angle, s.color = (.5, .1, rgb("#8aa6ff")) if nacht else (5.5, .06, rgb("#ffc890"))
        link(bpy.data.objects.new("sonne", s), None, (0, 0, 9), (54, 8, -34))
        if nacht:
            for x in (-1, 1):
                for i in range(3):
                    area((x * 2.7, 1.2 + i * 11, 3.6), (0, 2 + i * 11, 0), .6, 260, "#ffb45e")
        ort, ziel, brenn, scharf = (.2, -5.8, 1.7), (0, 6, 1.35), 33, 4.2
    else:
        S = bastelstoff()
        getattr(raeume, name)(S)
        oben, unten = WAND[name]
        box((14, .1, 5), S(oben), None, (0, 1.75, 4.9), bev=0)
        box((14, .06, .95), S(unten), None, (0, 1.68, .9), bev=.01)
        box((14, .09, .05), S(unten, "glanz"), None, (0, 1.64, 1.9), bev=.02)
        for i in range(-22, 23):
            box((.02, .04, .8), S(mix2(unten, "#5a4030", .25)), None, (i * .62, 1.62, .95), bev=0)
        box((14, 6, .08), S("#8a5f42", "glanz"), None, (0, -4.3, -.075), bev=0)
        for i in range(-20, 21):
            box((.012, 6, .01), S("#5f3f2c"), None, (i * .7, -4.3, .0), bev=0)
        world("#6a78a8", .35)
        area((-5.5, -4.5, 5.5), (.5, 1.5, 1.6), 1.6, 900, "#ffd09a")
        area((5.5, -4.5, 3), (0, 1.5, 1), 3, 160, "#9db8ff")
        area((1.6, .2, 5.6), (1.2, 1.4, 2.2), .8, 170, "#ffb060")
        ort, ziel, brenn, scharf = (0, -9.2, 2.5), (0, 1.6, 2.5), 32, 6.5
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Punchy", .6
    c = bpy.data.cameras.new("K")
    o = link(bpy.data.objects.new("K", c), None, ort)
    sc.camera = o
    o.rotation_euler = (Vector(ziel) - Vector(ort)).to_track_quat("-Z", "Y").to_euler()
    c.sensor_fit, c.sensor_height, c.lens, c.clip_end = "VERTICAL", 36, brenn, 300
    c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, scharf, .32
    r, q = sc.render, sc.cycles
    r.resolution_x, r.resolution_y, r.film_transparent, r.engine = round(3414 * A.scale), round(1920 * A.scale), draussen, "CYCLES"
    r.image_settings.color_mode = "RGBA"
    q.samples, q.use_denoising, q.adaptive_threshold, q.max_bounces, q.diffuse_bounces, q.glossy_bounces = 28, True, .04, 5, 3, 2
    r.filepath = tmp = os.path.join(A.out, "_ort.png")
    bpy.ops.render.render(write_still=True)
    ziel = os.path.join(A.out, "ort", name + ".webp")
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    im = Image.open(tmp)
    (glatter_rand(im, 3.5 * A.scale / .5) if draussen else im).save(ziel, quality=84, method=6)
    os.remove(tmp)
    A.m["ort/" + name] = [3414, 1920, 1707, 0]
    A.save()
    print("ort/" + name, flush=True)


def ausliefern(A, ziel):
    """Fertige Teile in den Stil kopieren, dabei Farben etwas waermer und kraeftiger machen."""
    B = Atlas(ziel)
    for n, masse in A.m.items():
        if n.endswith(("/kopf", "/stueck")):
            continue
        im, datei = Image.open(os.path.join(A.out, n + ".webp")), os.path.join(ziel, n + ".webp")
        os.makedirs(os.path.dirname(datei), exist_ok=True)
        if not n.startswith("ort/"):
            im = im.convert("RGBA")
            c = ImageEnhance.Brightness(ImageEnhance.Color(im.convert("RGB")).enhance(1.16)).enhance(1.10)
            c.putalpha(im.getchannel("A"))
            im = c
        im.save(datei, quality=86, method=4)
        B.m[n] = masse
    B.save()


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--figur", default=",".join(FIGUREN))
    a.add_argument("--stimmung", default=",".join(MOODS))
    a.add_argument("--nur", default="kopf,koerper")
    a.add_argument("--scale", type=float, default=1)
    a.add_argument("--neu", action="store_true")
    a.add_argument("--nach", help="fertige Teile aus --out in diesen Ordner uebernehmen, nichts rechnen")
    a = a.parse_args()
    A = Atlas(a.out, a.scale, a.neu)
    if a.nach:
        return ausliefern(A, a.nach)
    if "ort" in a.nur:
        for n in (*WAND, "outside", "nacht"):
            kulisse(A, n)
    for n in a.figur.split(","):
        f = {**FIGUREN[n], "name": n}

        def mach(name, feld, bau, crop=True, samples=32):
            if A.todo(name):
                leeren()
                bau()
                A.shoot(name, feld, (0, HALS) if name.startswith(f"{n}/") and not crop or "kopf" in name else (0, 0), PPU, samples=samples, crop=crop)

        def dreh():
            return empty((0, 0, 0), (0, 0, TURN))
        if "koerper" in a.nur:
            neu = [t for t in GELENK if A.todo(f"{n}/{t}")]
            mach(f"{n}/koerper", (-.7, -1.25, .7, .2), lambda: koerper(f, dreh()))
            mach(f"{n}/oberarm", (-.3, -.7, .3, .25), lambda: oberarm(f, dreh()))
            mach(f"{n}/unterarm", (-.3, -.6, .3, .25), lambda: unterarm(f, dreh()))
            mach(f"{n}/schenkel", (-.3, -.75, .3, .25), lambda: schenkel(f, dreh()))
            mach(f"{n}/wade", (-.4, -.75, .4, .25), lambda: wade(f, dreh()))
            for k in ("offen", "faust", "zeigen"):
                mach(f"{n}/hand_{k}", (-.3, -.9, .3, -.2), lambda: hand(f, k, dreh()))
            for t in neu:
                weiches_gelenk(A, n, t)
        if "kopf" in a.nur:
            rand = (-.95, -1.35 if f["frisur"] == "lang" else -1.08, .95, 1.25 if f["frisur"] in ("dutt", "fuehler") else 1.0)
            mach(f"{n}/kopf", rand, lambda: kopf(f, "ruhig", 0))
            for mn in filter(None, a.stimmung.split(",")):
                for i in range(3):
                    ziel = f"{n}/{mn}{i}"
                    if ziel.endswith("/ruhig0"):   # das Grundbild selbst
                        shutil.copy(os.path.join(A.out, n, "kopf.webp"), os.path.join(A.out, ziel + ".webp"))
                        A.m[ziel] = A.m[f"{n}/kopf"]
                    elif A.todo(ziel):
                        feld = GESICHT if i == 0 else MUNDFELD
                        mach(f"{n}/stueck", feld, lambda: kopf(f, mn, i), crop=False, samples=20)
                        einsetzen(A, f"{n}/{mn}0" if i else f"{n}/kopf", f"{n}/stueck", ziel)
            if A.todo(f"{n}/blink"):
                mach(f"{n}/blink", AUGEN, lambda: kopf(f, "ruhig", 0, True), crop=False)
                if f["frisur"] == "lang":
                    ruecken_frei(A, n)
                weicher_rand(os.path.join(A.out, n, "blink.webp"), round(.05 * PPU * A.scale))


if __name__ == "__main__":
    main()
