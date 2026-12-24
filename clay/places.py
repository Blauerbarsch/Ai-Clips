"""Alle Orte des Szenenplans als Knete-Kulissen, 16:9, ohne Figuren.

Hochformat zeigt nur die Mitte (x von -1.4 bis 1.4), Querformat alles bis +-4.6. Figuren stehen um y = 0.
Wände sind hell und neutral, die Farbstimmung kommt beim Zusammensetzen.
"""
import json
import os

import bpy
import numpy as np
from mathutils import Vector

import basement
import kit
import materials
from basement import _put
from sculpt import Clay, ball, block, ring, roll, rot, tube

W, BACK = 5.2, 1.9
HIGH = 5.0                                                   # sichtbare Höhe in der Figurenebene
CREAM, WOOD, DARKWOOD, INKY = "#f3e8d2", "#c08a52", "#8a5a34", "#33303a"
STAR = "#fff6d8"


class Set:
    def __init__(self):
        self.mat = materials.clay("Kulisse", rough=.62, sss=0, print_scale=2.4, prints=.5, bump=.7)
        self.rng = np.random.default_rng(5)
        self.n = 0

    def add(self, c, loc=(0, 0, 0), R=(0, 0, 0), lumps=.010, dents=.012, size=.16):
        self.n += 1
        return _put(c.object("Kulisse", self.mat, lumps, dents, size, self.n), loc, R)

    def glow(self, color, strength, size, loc, R=(90, 0, 0)):
        bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=np.radians(R))
        o = bpy.context.object
        o.scale = (size[0], size[1], 1)
        o.data.materials.append(materials.glow(color, strength))
        return o

    def disc(self, x, z, r):
        """Dunkle Scheibe mit Sternen hinter einem Bullauge."""
        bpy.ops.mesh.primitive_circle_add(vertices=48, radius=r + .04, fill_type="NGON", location=(x, BACK - .14, z), rotation=(np.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(materials.glow("#1a2560", .7))
        m = materials.glow(STAR, 5)
        for i in range(9):
            a, q = i * 2.4, r * .85 * np.sqrt((i + .5) / 9)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=.022, location=(x + np.cos(a) * q, BACK - .15, z + np.sin(a) * q))
            bpy.context.object.data.materials.append(m)

    # ---- Raum ----
    def wall(self, color="#ece4d6", panel=None, hole=None):
        c = Clay((-W, BACK - .15, -.1), (W, BACK + .4, 5.4), .04, color)
        c.add(block((0, BACK + .15, 2.6), (W, .14, 2.7), .02))
        if hole:
            c.carve(hole)
        self.add(c, lumps=.018, dents=.020, size=.34)
        if panel:                                            # halbhohe Bretter
            c = Clay((-W, BACK - .2, -.1), (W, BACK + .1, 1.35), .022, panel)
            for i in range(26):
                c.add(block((-W + .2 + i * .4, BACK - .02, .58), (.19, .06, .62), .04), k=.008)
            c.add(block((0, BACK - .05, 1.22), (W, .10, .06), .04), k=.01)
            self.add(c, lumps=.008)
        else:
            c = Clay((-W, BACK - .2, -.1), (W, BACK + .1, .35), .022, CREAM)
            c.add(block((0, BACK - .03, .13), (W, .07, .15), .04))
            self.add(c, lumps=.012)

    def planks(self, a="#b98554", b="#a97646"):
        c = Clay((-W, -4.6, -.25), (W, BACK, .06), .03, a)
        for i in range(12):
            y, off = BACK - .28 - i * .56, self.rng.uniform(-1, 1)
            for k in range(-2, 3):
                c.add(block((k * 2.6 + off, y, -.10), (1.28, .265, .10), .04), (a, b)[self.rng.integers(2)], k=.006)
        self.add(c, lumps=.008, dents=.010, size=.25)

    def tiles(self, a="#f1e9d8", b="#7fb3a8", s=.62):
        c = Clay((-W, -4.6, -.25), (W, BACK, .06), .03, a)
        for iy in range(11):
            for ix in range(-9, 10):
                c.add(block((ix * s, BACK - .3 - iy * s, -.10), (s * .478, s * .46, .10), .045), (a, b)[(ix + iy) % 2], k=.008)
        self.add(c, lumps=.008, dents=.010, size=.2)

    def rug(self, color, edge, rx=1.5, ry=.85):
        c = Clay((-rx - .2, -ry - .2, -.05), (rx + .2, ry + .2, .12), .018, color)
        c.add(ball((0, 0, .0), (rx, ry, .05)), edge).add(ball((0, 0, .012), (rx * .86, ry * .82, .05)), color, k=.01)
        self.add(c, (0, -.35, 0), lumps=.006)

    # ---- Dinge ----
    def window(self, x, z, w=.62, h=.72, sky="#a9d4ee", power=1.0):
        c = Clay((-w - .25, -.2, -h - .25), (w + .25, .2, h + .25), .014, CREAM)
        for s in (-1, 1):
            c.add(block((s * w, 0, 0), (.07, .09, h + .07), .035), k=.01).add(block((0, 0, s * h), (w + .07, .09, .07), .035), k=.01)
        c.add(block((0, .02, 0), (.035, .06, h), .025), k=.01).add(block((0, .02, .05), (w, .06, .035), .025), k=.01)
        c.add(block((0, -.08, -h - .08), (w + .16, .14, .05), .03), k=.01)
        self.add(c, (x, BACK - .04, z), lumps=.006)
        self.glow(sky, power, (w * 2, h * 2), (x, BACK - .085, z))

    def picture(self, x, z, s=1.0, frame=DARKWOOD):
        c = Clay((-.55, -.12, -.45), (.55, .12, .45), .011, frame)
        c.add(block((0, 0, 0), (.46, .05, .36), .04)).add(block((0, -.03, 0), (.38, .04, .28), .02), "#bfe0e6", k=.004)
        c.add(ball((-.10, -.06, -.24), (.28, .03, .18)), "#7fb06a", k=.004).add(ball((.20, -.065, -.26), (.24, .03, .16)), "#5f9458", k=.004)
        c.add(ball((.20, -.07, .12), (.07, .02, .07)), "#ffd25a", k=.004)
        o = self.add(c, (x, BACK - .05, z), (0, 2, 0), lumps=.004)
        o.scale = (s,) * 3

    def plant(self, x, y=1.1, s=1.0, pot="#d9785a"):
        c = Clay((-.8, -.7, -.05), (.8, .7, 1.9), .016, pot)
        c.add(tube((0, 0, .22), .24, .22, .05)).add(ring((0, 0, .43), .24, .055), k=.02).add(tube((0, 0, .40), .20, .05, .02), "#5a4030", k=.01)
        for i in range(9):
            a, h = i * 2.4, .85 + .12 * (i % 4)
            e = np.array((np.cos(a) * (.30 + .03 * i), np.sin(a) * .34, .45 + h))
            m = np.array((np.cos(a) * .10, np.sin(a) * .1, .45 + h * .6))
            c.add(roll((0, 0, .42), m, .03), "#5f9458", k=.02).add(roll(m, e, .03, .11), ("#6fae5a", "#5b9a50")[i % 2], k=.03)
            c.add(roll(e, e + (np.cos(a) * .12, 0, -.12), .11, .02), ("#6fae5a", "#5b9a50")[i % 2], k=.03)
        self.add(c, (x, y, 0), lumps=.008).scale = (s,) * 3

    def shelf(self, x, w=.8, h=2.6):
        c = Clay((-w - .1, -.3, -.05), (w + .1, .3, h + .1), .016, WOOD)
        for s in (-1, 1):
            c.add(block((s * w, 0, h / 2), (.05, .24, h / 2), .03), k=.01)
        cols = ("#d9574a", "#3f7f9a", "#e8b23a", "#6fae5a", "#8a5a9a", "#efe3c8")
        for z in np.arange(.12, h, .62):
            c.add(block((0, 0, z), (w, .24, .045), .03), k=.01)
            u = -w + .16
            while u < w - .2 and z < h - .5:
                t, hh = self.rng.uniform(.045, .08), self.rng.uniform(.17, .24)
                if self.rng.random() < .82:
                    c.add(block((u, -.05, z + .05 + hh), (t, .15, hh), .02), cols[self.rng.integers(6)], k=.004)
                u += t * 2 + .03
        self.add(c, (x, 1.55, 0), lumps=.007)

    def lamp(self, x, y=1.2, power=2.2):
        c = Clay((-.5, -.5, -.05), (.5, .5, 2.6), .014, DARKWOOD)
        c.add(tube((0, 0, .04), .24, .05, .04)).add(roll((0, 0, .05), (0, 0, 1.75), .035), k=.03)
        self.add(c, (x, y, 0), lumps=.005)
        c = Clay((-.5, -.5, -.4), (.5, .5, .4), .014, "#f6d9a0")
        c.add(roll((0, 0, -.12), (0, 0, .16), .36, .22)).carve(roll((0, 0, -.5), (0, 0, -.10), .31, .22), k=.02)
        self.add(c, (x, y, 1.95), lumps=.006)
        self.point((x, y - .05, 1.85), power * 14, (1, .72, .38))

    def point(self, loc, energy, color, size=.15):
        l = bpy.data.lights.new("Licht", "POINT")
        l.energy, l.color, l.shadow_soft_size = energy, color, size
        o = bpy.data.objects.new("Licht", l)
        bpy.context.scene.collection.objects.link(o)
        o.location = loc

    def clock(self, x, z):
        c = Clay((-.4, -.12, -.4), (.4, .12, .4), .010, "#d9574a")
        c.add(tube((0, 0, 0), .32, .05, .04, rot(90))).add(tube((0, -.03, 0), .26, .04, .02, rot(90)), CREAM, k=.004)
        c.add(roll((0, -.08, 0), (0, -.08, .17), .02), INKY, k=.004).add(roll((0, -.08, 0), (.11, -.08, -.06), .02), INKY, k=.004)
        for i in range(12):
            a = i * np.pi / 6
            c.add(ball((np.sin(a) * .21, -.075, np.cos(a) * .21), .016), INKY, k=.003)
        self.add(c, (x, BACK - .05, z), lumps=.003, dents=.003)

    def door(self, x, color="#5f93a8", sign=False):
        c = Clay((-.85, -.2, -.05), (.85, .2, 3.15), .016, CREAM)
        c.add(block((0, .04, 1.5), (.78, .08, 1.55), .04)).add(block((0, 0, 1.44), (.62, .08, 1.42), .04), color, k=.006)
        for z, h in ((.82, .50), (2.12, .50)):
            c.carve(block((0, -.10, z), (.42, .04, h), .03), k=.02).add(block((0, -.06, z), (.36, .03, h - .06), .03), color, k=.02)
        c.add(ball((.47, -.13, 1.40), .06), "#e8b23a", k=.01)
        if sign:                                             # leeres Schild, der Text kommt beim Zusammensetzen
            c.add(block((0, -.12, 2.20), (.36, .03, .15), .03), CREAM, k=.004)
        self.add(c, (x, BACK - .16, 0), lumps=.007)

    def fridge(self, x):
        c = Clay((-.65, -.55, -.05), (.65, .5, 2.7), .018, "#8cc4be")
        c.add(block((0, 0, 1.3), (.54, .42, 1.28), .12)).carve(block((0, -.46, 1.78), (.6, .06, .014), .006), "#3f7f7d", k=.012)
        c.add(roll((-.38, -.50, 1.25), (-.38, -.50, 1.62), .04), CREAM, k=.02).add(roll((-.38, -.50, 1.95), (-.38, -.50, 2.25), .04), CREAM, k=.02)
        for p, col in (((.1, -.44, 2.2), "#ff6f61"), ((.28, -.44, 1.45), "#ffd23f"), ((-.02, -.44, 1.3), "#7a62c0")):
            c.add(ball(p, (.07, .03, .07)), col, k=.004)
        c.add(block((.20, -.43, 2.02), (.13, .012, .15), .01), "#fffaf0", k=.003)
        self.add(c, (x, 1.35, 0), lumps=.008)

    def counter(self, x0, x1):
        w, m = (x1 - x0) / 2, (x0 + x1) / 2
        c = Clay((-w - .1, -.5, -.05), (w + .1, .5, 1.6), .018, "#e9b05e")
        c.add(block((0, 0, .52), (w, .38, .52), .05)).add(block((0, -.03, 1.08), (w + .05, .43, .06), .04), "#f3ead8", k=.006)
        n = max(1, int(round(w / .42)))
        for i in range(n):
            u = -w + (i + .5) * 2 * w / n
            c.carve(block((u, -.40, .52), (w / n - .04, .04, .42), .03), k=.02).add(block((u, -.36, .52), (w / n - .08, .04, .38), .03), k=.02)
            c.add(ball((u + w / n - .16, -.42, .74), .035), DARKWOOD, k=.006)
        self.add(c, (m, 1.42, 0), lumps=.007)

    def pot(self, x):
        c = Clay((-.4, -.35, -.05), (.4, .35, .6), .011, "#d9574a")
        c.add(tube((0, 0, .17), .24, .17, .05)).add(tube((0, 0, .36), .25, .03, .025), "#b8433a", k=.006).add(ball((0, 0, .43), .045), INKY, k=.01)
        for s in (-1, 1):
            c.add(ring((s * .26, 0, .22), .06, .022, rot(0, 0, 0)), INKY, k=.01)
        self.add(c, (x, 1.35, 1.14), lumps=.004)

    def sofa(self, x, color="#c9675a"):
        c = Clay((-1.35, -.65, -.05), (1.35, .6, 1.6), .020, color)
        c.add(block((0, .25, .80), (1.10, .20, .58), .16)).add(block((0, -.05, .38), (1.10, .42, .22), .10), k=.04)
        for s in (-1, 1):
            c.add(block((s * 1.10, -.05, .52), (.17, .46, .40), .15), k=.03).add(roll((s * .95, -.35, .12), (s * .95, -.35, 0), .06), DARKWOOD, k=.01)
            c.add(block((s * .50, -.12, .62), (.47, .40, .12), .10), k=.02)
        c.add(block((-.62, .0, .98), (.24, .10, .24), .09, rot(-14, 12)), "#e8b23a", k=.01).add(block((.66, .0, .96), (.22, .10, .22), .09, rot(-14, -14)), "#5f93a8", k=.01)
        self.add(c, (x, 1.05, 0), lumps=.012)

    def desk(self, x, w=.95):
        c = Clay((-w - .1, -.55, -.05), (w + .1, .5, 1.95), .016, WOOD)
        c.add(block((0, 0, 1.02), (w, .42, .055), .04))
        for s in (-1, 1):
            c.add(block((s * (w - .1), 0, .5), (.07, .36, .5), .04), k=.02)
        c.add(block((w - .33, -.05, .70), (.22, .34, .26), .04), "#a97646", k=.01).add(ball((w - .33, -.41, .78), .03), CREAM, k=.004)
        c.add(block((-.15, .10, 1.52), (.36, .05, .25), .04), INKY, k=.01).add(block((-.15, .05, 1.52), (.31, .02, .20), .02), "#9fd8f2", k=.004)
        c.add(roll((-.15, .12, 1.08), (-.15, .12, 1.35), .05), INKY, k=.03).add(block((-.15, -.20, 1.09), (.28, .10, .02), .015), CREAM, k=.004)
        c.add(tube((.42, -.12, 1.16), .07, .09, .02), "#d9574a", k=.004)
        for i in range(4):
            c.add(block((.66, .1, 1.09 + i * .035), (.17, .13, .015), .01, rot(0, 0, i * 7 - 9)), "#fffaf0", k=.003)
        self.add(c, (x, 1.25, 0), lumps=.007)

    def board(self, x, z=2.75, w=.95, h=.60):
        c = Clay((-w - .15, -.12, -h - .2), (w + .15, .12, h + .15), .014, "#a9adb5")
        c.add(block((0, 0, 0), (w + .06, .05, h + .06), .04)).add(block((0, -.03, 0), (w, .04, h), .02), "#fbf8f0", k=.004)
        p = [(-.7, -.35), (-.4, -.05), (-.1, -.2), (.25, .22), (.6, .38)]
        for (a, b), (d, e) in zip(p, p[1:]):
            c.add(roll((a * w, -.075, b * h), (d * w, -.075, e * h), .022), "#d9574a", k=.004)
        for i in range(3):
            c.add(roll((-.75 * w, -.075, h * (.75 - i * .22)), (-.25 * w, -.075, h * (.75 - i * .22)), .016), "#3f7f9a", k=.003)
        c.add(block((0, -.08, -h - .06), (w * .6, .07, .025), .02), "#a9adb5", k=.006)
        self.add(c, (x, BACK - .05, z), lumps=.005)

    def table(self, x, y, w=2.1):
        c = Clay((-w - .1, -.6, -.05), (w + .1, .6, 1.1), .02, WOOD)
        c.add(ball((0, 0, .90), (w, .52, .07)))
        for s in (-1, 1):
            c.add(tube((s * w * .5, 0, .42), .12, .42, .05), DARKWOOD, k=.03).add(ball((s * w * .5, 0, .03), (.30, .26, .07)), DARKWOOD, k=.03)
        self.add(c, (x, y, 0), lumps=.007)

    def chair(self, x, y, color="#5f93a8"):
        c = Clay((-.4, -.4, -.05), (.4, .4, 1.8), .016, color)
        c.add(block((0, .22, 1.22), (.30, .07, .42), .07)).add(block((0, 0, .66), (.31, .29, .07), .06), k=.02)
        for sx in (-1, 1):
            for sy in (-1, 1):
                c.add(roll((sx * .24, sy * .2, .6), (sx * .27, sy * .24, .02), .035), INKY, k=.01)
        self.add(c, (x, y, 0), lumps=.006)

    # ---- draußen ----
    def ground(self, color="#8fbf5f", path=None):
        c = Clay((-W, -4.6, -.35), (W, 3.2, .12), .035, color)
        c.add(block((0, -.7, -.16), (W, 3.9, .16), .02))
        for i in range(60):
            c.add(ball((self.rng.uniform(-W, W), self.rng.uniform(-3.5, 1.9), -.01), (self.rng.uniform(.1, .3), .1, .03)), k=.06)
        if path:
            c.add(block((0, -2.2, -.05), (1.25, 2.6, .07), .04), path, k=.03)
        self.add(c, lumps=.016, dents=.02, size=.24)

    def sky(self, color, power=1.0):
        self.glow(color, power, (22, 12), (0, 6.5, 4))

    def house(self, x, wallc, roof, y=2.4, s=1.0):
        c = Clay((-1.1, -.8, -.05), (1.1, .8, 3.5), .024, wallc)
        c.add(block((0, 0, 1.05), (.82, .6, 1.08), .05))
        for i in range(8):                                   # Dach aus Lagen
            z, w = 2.08 + i * .13, 1.0 - i * .12
            c.add(block((0, -.02, z), (w, .72, .085), .05), roof, k=.01)
        c.add(block((.45, 0, 2.95), (.12, .14, .30), .03), "#a5614a", k=.01)
        c.add(block((-.28, -.60, .55), (.22, .05, .52), .03), DARKWOOD, k=.006).add(ball((-.13, -.67, .55), .03), "#ffd25a", k=.004)
        for u, z in ((.40, .85), (-.38, 1.62), (.40, 1.62)):
            c.add(block((u, -.60, z), (.22, .05, .24), .03), CREAM, k=.006).add(block((u, -.635, z), (.16, .03, .18), .02), "#9fd0ea", k=.004)
        self.add(c, (x, y, 0), lumps=.012).scale = (s,) * 3

    def tree(self, x, y=1.6, s=1.0):
        c = Clay((-1, -.9, -.05), (1, .9, 3.2), .024, "#6da855")
        c.add(roll((0, 0, 0), (.04, 0, 1.4), .15, .11), "#8a5a34")
        for i in range(26):
            a, z = i * 2.4, 1 - i / 13
            q = np.sqrt(max(0, 1 - z * z))
            c.add(ball((np.cos(a) * q * .55, np.sin(a) * q * .48, 2.1 + z * .62), self.rng.uniform(.24, .32)), ("#6da855", "#7fbb5f", "#5f9a4c")[i % 3], k=.03)
        self.add(c, (x, y, 0), lumps=.012).scale = (s,) * 3

    def cloud(self, x, z, s=1.0):
        c = Clay((-1, -.4, -.4), (1, .4, .6), .02, "#ffffff")
        for u, v, r in ((-.55, 0, .22), (-.25, .12, .30), (.12, .16, .36), (.48, .02, .24), (0, -.05, .28)):
            c.add(ball((u, 0, v), (r * 1.1, r * .8, r)), k=.06)
        self.add(c, (x, 3.4, z), lumps=.014).scale = (s,) * 3

    def fence(self, x0, x1, y=1.55):
        for x in np.arange(x0, x1, .30):
            c = Clay((-.15, -.1, -.05), (.15, .1, 1.05), .014, "#fbf5e6")
            c.add(block((0, 0, .42), (.10, .04, .44), .03)).add(roll((0, 0, .84), (0, 0, .92), .085, .03), k=.03)
            self.add(c, (x, y, 0), (0, self.rng.uniform(-3, 3), 0), lumps=.005)
        c = Clay((x0 - .2, -.1, .2), (x1, .1, .8), .02, "#fbf5e6")
        for z in (.32, .64):
            c.add(roll((x0 - .1, .05, z), (x1 - .2, .05, z), .045))
        self.add(c, (0, y, 0), lumps=.004)

    def balloon(self, x, z, color, y=1.0):
        c = Clay((-.4, -.4, -.6), (.4, .4, .5), .012, color)
        c.add(ball((0, 0, 0), (.29, .28, .35))).add(roll((0, 0, -.34), (0, 0, -.40), .02, .05), k=.02)
        self.add(c, (x, y, z), lumps=.004, dents=.005)
        c = Clay((-.2, -.1, -1.7), (.2, .1, 0), .012, CREAM)
        p = [(np.sin(i * .9) * .05, 0, -.40 - i * .15) for i in range(9)]
        for a, b in zip(p, p[1:]):
            c.add(roll(a, b, .013), k=.004)
        self.add(c, (x, y, z), lumps=0, dents=0)

    # ---- frühere Zeiten ----
    def hut(self, x, wallc="#efe2c4", y=2.2, s=1.0):
        """Fachwerkhütte mit Strohdach."""
        beam, straw = "#6b4630", "#dcb35a"
        c = Clay((-1.4, -.95, -.05), (1.4, .9, 3.3), .024, wallc)
        c.add(block((0, 0, .80), (.92, .6, .84), .05))
        for a, b in (((-.90, .05), (-.90, 1.55)), ((.90, .05), (.90, 1.55)), ((-.30, .05), (-.30, 1.55)), ((.34, .05), (.34, 1.55)),
                     ((-.90, .82), (-.30, .82)), ((-.88, .08), (-.32, .78)), ((.36, 1.50), (.88, .92)), ((.34, .55), (.90, .55))):
            c.add(roll((a[0], -.60, a[1]), (b[0], -.60, b[1]), .055), beam, k=.008)
        c.add(block((.02, -.60, .48), (.21, .05, .46), .04), "#8a5a3a", k=.006).add(ball((.15, -.67, .48), .03), "#2f2320", k=.004)
        c.add(block((.62, -.60, .98), (.15, .05, .15), .02), beam, k=.006).add(block((.62, -.635, .98), (.10, .03, .10), .02), "#ffd98a", k=.004)
        for i in range(9):                                   # Stroh in dicken Lagen, unten ausgefranst
            z, w = 1.52 + i * .15, 1.18 - i * .105
            n = max(3, int(w / .085))
            for j in range(n):
                u = (j - (n - 1) / 2) * 2 * w / n
                c.add(roll((u, -.76 + i * .05, z - .07 - self.rng.uniform(0, .06)), (u * .93, -.58 + i * .05, z + .16), .10, .085), (straw, "#cfa24a", "#e6c270")[(i + j * 2) % 3], k=.02)
            c.add(block((0, .02, z + .06), (w, .66 - i * .05, .10), .05), straw, k=.03)
        c.add(block((.50, .10, 2.80), (.15, .15, .34), .04), "#8d8d92", k=.01)
        self.add(c, (x, y, 0), lumps=.012).scale = (s,) * 3
        for i in range(3):                                   # Rauch
            c = Clay((-.35,) * 3, (.35,) * 3, .02, "#f4f4f2")
            c.add(ball((0, 0, 0), .13 + i * .05)).add(ball((.12, 0, .04), .10 + i * .04), k=.05)
            self.add(c, (x + (.52 + i * .10) * s, y + .1, (3.35 + i * .32) * s), lumps=.01)

    def castle(self, x, z=.6, y=4.6, color="#a9b0bb"):
        for dx, r in ((-2.4, 2.0), (0, 2.6), (2.6, 2.1)):
            c = Clay((-r - .1, -.9, -1.2), (r + .1, .9, 1.1), .035, "#93c573")
            c.add(ball((0, 0, -.5), (r, .8, 1.25)))
            self.add(c, (x + dx, y + .2, z - .3), lumps=.02, dents=.02, size=.3)
        c = Clay((-1.4, -.5, -.1), (1.4, .5, 2.2), .022, color)
        c.add(block((0, 0, .55), (.80, .25, .60), .04)).add(block((0, -.24, .30), (.22, .05, .32), .10), "#5d6673", k=.01)
        for i in range(5):
            c.add(block((-.56 + i * .28, 0, 1.20), (.09, .26, .10), .03), k=.01)
        for u, h, roof in ((-.88, 1.55, "#c9574a"), (.88, 1.55, "#c9574a")):
            c.add(tube((u, 0, h / 2), .28, h / 2, .03), k=.02).add(roll((u, 0, h + .02), (u, 0, h + .50), .34, .03), roof, k=.01)
            c.add(block((u, -.27, 1.1), (.06, .04, .13), .03), "#5d6673", k=.006)
        self.add(c, (x, y, z), lumps=.012)

    def stall(self, x, y=1.35, s=1.0, cloth="#d9534a"):
        """Marktstand mit gestreiftem Dach, Käse, Äpfeln, Krügen und Brot."""
        wood, dark = "#a8693f", "#6b4630"
        c = Clay((-1.5, -.75, -.05), (1.5, .75, 3.2), .022, wood)
        c.add(block((0, 0, .50), (1.15, .38, .50), .05)).add(block((0, -.04, 1.05), (1.26, .46, .07), .04), "#d29a5f", k=.006)
        for i in range(5):
            c.carve(roll((-.80 + i * .40, -.40, .08), (-.80 + i * .40, -.40, .92), .016), dark, k=.012)
        for u in (-1.16, 1.16):
            c.add(roll((u, .22, 0), (u, .22, 2.5), .06), dark, k=.01).add(roll((u, -.30, 1.1), (u, -.30, 2.3), .05), dark, k=.01)
        for i in range(9):                                   # Tuchstreifen, vorn mit runden Zipfeln
            u, col = -1.24 + i * .31, cloth if i % 2 else "#fbf3e0"
            c.add(roll((u, .34, 2.72), (u, -.46, 2.40), .155, .155), col, k=.006).add(ball((u, -.52, 2.26), (.15, .06, .17)), col, k=.006)
        self.add(c, (x, y, 0), lumps=.010).scale = (s,) * 3
        c = Clay((-1.3, -.6, 0), (1.3, .5, .75), .014, "#f2c14e")
        c.add(tube((-.86, -.10, .11), .26, .11, .04)).carve(block((-.72, -.34, .14), (.14, .16, .16), .01, rot(0, 0, 30)), "#fff0b8", k=.01)
        for i, (u, v, z) in enumerate(((-.42, -.2, .10), (-.22, -.24, .10), (-.02, -.2, .10), (-.32, -.12, .26), (-.12, -.12, .26), (-.32, .06, .10), (-.12, .04, .10))):
            c.add(ball((u, v, z), .115), "#d9534a" if i % 3 else "#8fbf4f", k=.006)
        for u, col, h in ((.34, "#c96f4a", .22), (.62, "#7f95b5", .27)):
            c.add(ball((u, -.05, h * .75), (.15, .15, h * .75)), col, k=.01).add(tube((u, -.05, h * 1.55), .075, h * .30, .02), col, k=.03).add(ring((u, -.05, h * 1.85), .075, .025), col, k=.01)
        for i in range(3):
            c.add(ball((.98 + (i - 1) * .06, -.22 + i * .12, .08 + i * .07), (.24, .10, .085), rot(0, 0, 12 * i)), "#c98d56", k=.008)
        self.add(c, (x, y, 1.12 * s), lumps=.005).scale = (s,) * 3

    def barrel(self, x, y=1.0, s=1.0):
        c = Clay((-.5, -.5, -.05), (.5, .5, 1.1), .014, "#a8693f")
        c.add(tube((0, 0, .5), .31, .5, .03)).add(ball((0, 0, .5), (.40, .40, .56)), k=.1).carve(tube((0, 0, 1.02), .27, .06, .01), "#6b4630", k=.01)
        for i in range(12):
            a = i * np.pi / 6
            c.carve(roll((np.cos(a) * .37, np.sin(a) * .37, .08), (np.cos(a) * .37, np.sin(a) * .37, .92), .010), "#6b4630", k=.02)
        for z, r in ((.24, .385), (.76, .385)):
            c.add(ring((0, 0, z), r, .035), "#565a68", k=.006)
        self.add(c, (x, y, 0), lumps=.006).scale = (s,) * 3

    def well(self, x, y=1.2, s=1.0):
        c = Clay((-.8, -.8, -.05), (.8, .8, 2.5), .020, "#9aa0a8")
        c.add(tube((0, 0, .35), .55, .36, .05)).carve(tube((0, 0, .60), .40, .25, .03), "#3f6f8a", k=.01)
        for k in range(3):
            for i in range(12):
                a = (i + k * .5) * np.pi / 6
                c.add(ball((np.cos(a) * .53, np.sin(a) * .53, .13 + k * .23), (.13, .13, .10)), ("#a7adb5", "#8f959e", "#b5b9bf")[(i + k) % 3], k=.012)
        for u in (-.52, .52):
            c.add(roll((u, 0, .5), (u, 0, 1.75), .06), "#8a5a3a", k=.01)
        c.add(roll((-.56, 0, 1.45), (.56, 0, 1.45), .05), "#8a5a3a", k=.01).add(roll((0, -.02, 1.42), (0, -.02, 1.0), .016), "#e6d3a4", k=.006).add(tube((0, -.02, .90), .13, .11, .02), "#a8693f", k=.006)
        for i in range(4):
            c.add(block((0, 0, 1.80 + i * .13), (.76 - i * .06, .56 - i * .15, .075), .04), "#c9574a", k=.012)
        self.add(c, (x, y, 0), lumps=.010).scale = (s,) * 3

    # ---- Weltraum ----
    def stars(self, n=170, color="#0b1030", y=6.5):
        self.sky(color, .5)
        m = materials.glow(STAR, 5)
        for i in range(n):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=self.rng.choice([.018, .028, .045]),
                                                 location=(self.rng.uniform(-8, 8), y - .4, self.rng.uniform(-1.5, 7)))
            bpy.context.object.data.materials.append(m)

    def world(self, x, z, r, a, b, y=4.5, ringc=None, loc_seed=0):
        c = Clay((-r * 2.1, -r * 1.3, -r * 1.3), (r * 2.1, r * 1.3, r * 1.3), r / 42, a)
        c.add(ball((0, 0, 0), r))
        g = np.random.default_rng(loc_seed)
        for i in range(12):
            d = g.normal(size=3)
            d[1] = -abs(d[1])
            c.paint(ball(d / np.linalg.norm(d) * r, r * g.uniform(.15, .4)), b, r * .05)
        if ringc:
            c.add(ring((0, 0, 0), r * 1.6, r * .11, rot(22, 14)), ringc, k=.01)
        self.add(c, (x, y, z), lumps=.012 * r, dents=.02 * r, size=.3 * r)

    def metal(self, color="#c3cad3", dark="#8d97a5", hole=None, n=9):
        """Wand aus Metallplatten mit Nieten."""
        c = Clay((-W, BACK - .2, -.1), (W, BACK + .3, 5.4), .034, dark)
        c.add(block((0, BACK + .12, 2.6), (W, .12, 2.7), .02))
        for ix in range(n):
            for iz in range(4):
                x = (ix - (n - 1) / 2) * 2 * W / n
                z = .7 + iz * 1.32
                c.add(block((x, BACK - .02, z), (W / n - .035, .06, .62), .05), k=.01)
                c.add(block((x, BACK - .03, z), (W / n - .05, .06, .605), .05), color, k=.006)
                for sx in (-1, 1):
                    for sz in (-1, 1):
                        c.add(ball((x + sx * (W / n - .15), BACK - .10, z + sz * .49), .035), dark, k=.006)
        if hole:
            c.carve(hole, dark, k=.02)
        self.add(c, lumps=.010, dents=.012, size=.26)

    def deck(self, a="#7d8794", b="#6d7683"):
        self.tiles(a, b, .84)

    def porthole(self, x, z, r):
        c = Clay((-r - .3, -.25, -r - .3), (r + .3, .25, r + .3), .016, "#e8b04a")
        c.add(ring((0, 0, 0), r + .06, .11, rot(90)))
        for i in range(12):
            a = i * np.pi / 6
            c.add(ball((np.cos(a) * (r + .06), -.10, np.sin(a) * (r + .06)), .035), "#a97a2c", k=.006)
        self.add(c, (x, BACK - .06, z), lumps=.006)

    def console(self, x, w=1.0, y=1.25):
        c = Clay((-w - .1, -.6, -.05), (w + .1, .5, 1.65), .016, "#dfe4ea")
        c.add(block((0, .08, .48), (w, .32, .50), .08)).add(block((0, -.02, 1.02), (w, .40, .07), .06, rot(24)), "#4a5568", k=.02)
        self.add(c, (x, y, 0), lumps=.007)
        cols = ("#ff5a4a", "#ffc93a", "#54d07a", "#4ab4ff", "#c07aff")
        for i in range(int(w * 9)):
            for j in range(2):
                u = -w + .16 + i * .215
                bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=.038, location=(x + u, y - .22 + j * .24, 1.03 + j * .107))
                bpy.ops.object.shade_smooth()
                bpy.context.object.data.materials.append(materials.glow(cols[self.rng.integers(5)], 2.2))

    def tubes(self, xs, z0=0, z1=5, color="#d98b4a"):
        for i, x in enumerate(xs):
            c = Clay((-.3, -.3, z0 - .1), (.3, .3, z1 + .1), .02, (color, "#7fa8b8", "#b8c0ca")[i % 3])
            c.add(roll((0, 0, z0), (0, 0, z1), .11))
            for z in np.arange(z0 + .5, z1, 1.1):
                c.add(tube((0, 0, z), .16, .06, .03), k=.01)
            self.add(c, (x, 1.62, 0), lumps=.008)

    def rock(self, x, y, s, color):
        c = Clay((-1, -1, -.2), (1, 1, 1.1), .024, color)
        for i in range(5):
            c.add(ball((self.rng.uniform(-.35, .35), self.rng.uniform(-.2, .2), self.rng.uniform(.1, .5)), self.rng.uniform(.25, .45, 3)), k=.08)
        self.add(c, (x, y, 0), lumps=.03, dents=.035, size=.3).scale = (s,) * 3


def none(s):
    s.wall("#ece4d6")
    s.planks("#cfa678", "#c2986a")
    s.rug("#e6d3b2", "#c98f62")
    s.picture(.95, 3.05, 1.05), s.plant(-1.42, 1.35, .9), s.plant(3.3, s=1.15), s.shelf(-3.4), s.picture(2.4, 2.8)


def kitchen(s):
    s.wall("#efe6d6")
    s.tiles("#f3ead8", "#8cbcb0")
    c = Clay((-W, 1.7, 1.1), (W, 1.95, 2.0), .02, "#fbf4e4")          # Fliesenspiegel
    for ix in range(-13, 14):
        for iz in range(2):
            c.add(block((ix * .40 + .2 * iz, 1.88, 1.36 + iz * .40), (.187, .05, .187), .035), ("#fbf4e4", "#fbf4e4", "#f0b98a")[s.rng.integers(3)], k=.006)
    s.add(c, lumps=.005)
    s.counter(-4.9, .55), s.fridge(1.18), s.counter(1.85, 4.9)
    s.window(-.55, 3.05, .55, .55), s.pot(-1.0), s.clock(1.2, 3.6)
    c = Clay((-.5, -.2, -.1), (.5, .2, .6), .012, "#f6efe2")
    c.add(block((0, 0, .22), (.24, .15, .20), .07)).add(block((0, 0, .42), (.17, .05, .04), .02), "#c98a4a", k=.01).add(roll((.24, -.08, .28), (.24, -.08, .18), .03), INKY, k=.006)
    s.add(c, (.05, 1.35, 1.14), lumps=.004)
    s.plant(-3.3, 1.3, .6), s.pot(2.7), s.picture(-2.8, 3.1), s.picture(3.3, 3.1)


def office(s):
    s.wall("#e6e8e6")
    s.planks("#a9a39a", "#9d968c")
    s.board(-.45), s.clock(1.15, 3.45), s.desk(1.05, .62), s.plant(-1.32, 1.3, .85)
    s.shelf(-2.9), s.desk(3.4), s.window(3.4, 3.0, .8, .65), s.plant(4.6, 1.2)


def meeting(s):
    s.wall("#e9e4da", "#b98a5c")
    s.planks("#8f8a86", "#86807b")
    s.board(0, 2.85, 1.05, .65), s.clock(-1.75, 3.4), s.plant(1.95, 1.4)
    for x in (-2.9, -1.0, 1.0, 2.9):
        s.chair(x, 1.45)
    s.table(0, .95, 3.4)
    s.plant(-4.3, 1.4, 1.1), s.window(3.4, 3.0, .7, .65)


def door(s):
    s.wall("#ebe3d5", "#c9b08c")
    s.planks("#a9805a", "#9c744f")
    s.door(.1, sign=True), s.picture(-1.28, 2.6, .8), s.plant(1.38, 1.35, .75)
    s.lamp(-2.9), s.picture(2.8, 2.7), s.door(4.1, "#c9675a")


def home(s):
    s.wall("#efe5d4")
    s.planks()
    s.rug("#e9d9b8", "#c9675a", 1.7, .8)
    s.sofa(-.15), s.picture(-.75, 2.65, 1.05), s.window(.75, 2.95, .5, .62), s.lamp(1.42, 1.35)
    s.shelf(-2.9), s.plant(2.7, 1.2, 1.1), s.picture(3.9, 2.8, 1.1), s.desk(4.1)


def outside(s):
    s.sky("#a6d6f2", 1.0)
    s.ground(path="#e6d2a4")
    s.house(-1.15, "#f0c98a", "#c9574a"), s.house(1.25, "#b9a3dc", "#5b4a86", s=.92), s.tree(.10, 2.6, .8)
    s.house(3.6, "#9fd0a8", "#8a5a34", s=1.05), s.house(-3.6, "#f0b0a0", "#3f7f9a"), s.tree(-4.75, 1.5, 1.05), s.tree(2.45, 1.7, .75)
    s.fence(-5.1, -.75), s.fence(.95, 5.2)
    s.cloud(-1.0, 4.25), s.cloud(.95, 3.95, .7), s.cloud(-3.6, 4.4, .9), s.cloud(3.5, 4.5, 1.1)
    c = Clay((-.5,) * 3, (.5,) * 3, .02, "#ffd25a")
    c.add(ball((0, 0, 0), .40))
    s.add(c, (.35, 4.4, 4.5), lumps=.012)


def party(s):
    s.wall("#f0e4e0")
    s.planks("#b98a62", "#ad7e56")
    cols = ("#ff5a5f", "#ffc531", "#36b5a2", "#5a8dee", "#ff8fc0")
    for k, (x0, x1, z) in enumerate(((-5, 0, 4.0), (0, 5, 4.0), (-2.6, 2.6, 3.55))):   # Wimpelketten
        n = 14
        p = [np.array((x0 + (x1 - x0) * t, 1.55 - .12 * k, z - np.sin(t * np.pi) * .45)) for t in np.linspace(0, 1, n)]
        c = Clay((x0 - .1, 1.2, z - .9), (x1 + .1, 1.75, z + .1), .016, CREAM)
        for i, (a, b) in enumerate(zip(p, p[1:])):
            c.add(roll(a, b, .016), CREAM, k=.004)
            m = (a + b) / 2
            for j in range(5):
                c.add(block(m - (0, 0, .05 + j * .05), (.13 - j * .026, .018, .03), .012), cols[(i + k) % 5], k=.006)
        s.add(c, lumps=.003, dents=.003)
    for x, z, i in ((-1.18, 2.7, 0), (-.78, 3.05, 3), (1.12, 2.85, 1), (.78, 2.4, 4), (-3.0, 2.9, 2), (-3.5, 2.5, 1), (3.1, 2.8, 0), (3.6, 3.1, 3), (4.4, 2.6, 2)):
        s.balloon(x, z, cols[i], 1.2)
    s.table(0, 1.35, 1.25)
    c = Clay((-.6, -.5, -.05), (.6, .5, 1.1), .012, "#f7d9e0")            # Torte
    c.add(tube((0, 0, .18), .42, .18, .05)).add(tube((0, 0, .46), .28, .13, .05), "#fff6ec", k=.01)
    for i in range(5):
        a = i * 1.257
        c.add(roll((np.cos(a) * .16, np.sin(a) * .16, .55), (np.cos(a) * .16, np.sin(a) * .16, .78), .022), cols[i], k=.004)
        c.add(ball((np.cos(a) * .16, np.sin(a) * .16, .83), (.025, .025, .05)), "#ffd25a", k=.004)
    s.add(c, (0, 1.30, .96), lumps=.005)
    s.table(-3.3, 1.2, 1.0), s.plant(4.6)


def keller(s):
    font = os.path.join(os.path.dirname(os.path.abspath(__file__)), "luckiest.ttf")
    basement.build(font, side=W)


def bridge(s):
    s.metal(hole=block((0, BACK, 2.95), (2.6, .5, .85), .3))
    s.deck()
    c = Clay((-2.95, 1.5, 1.85), (2.95, 2.1, 4.05), .024, "#e8b04a")
    for sx in (-1, 1):
        c.add(block((sx * 2.66, 1.82, 2.95), (.10, .12, .95), .06), k=.02).add(block((sx * .92, 1.86, 2.95), (.05, .08, .88), .04), k=.02)
    for z in (2.05, 3.85):
        c.add(block((0, 1.82, z), (2.75, .12, .10), .06), k=.02)
    s.add(c)
    s.stars(), s.world(.7, 3.6, .75, "#e0875a", "#f2c08a", ringc="#f0dca8"), s.world(-2.4, 3.5, .5, "#6fb0d8", "#7fc07a")
    s.console(-1.05, .55), s.console(1.05, .55), s.console(-3.4, 1.2), s.console(3.4, 1.2)


def corridor(s):
    s.metal("#d3d8de", "#98a2b0")
    s.deck("#87909d", "#747d8a")
    for x in (-4.4, -1.42, 1.42, 4.4):
        c = Clay((-.3, -.4, -.05), (.3, .3, 5.2), .024, "#e8b04a")
        c.add(block((0, 0, 2.5), (.16, .22, 2.6), .07)).add(block((0, -.2, 2.5), (.05, .04, 2.3), .02), "#6d7683", k=.008)
        s.add(c, (x, 1.6, 0))
    s.porthole(-2.9, 2.6, .62), s.disc(-2.9, 2.6, .62), s.porthole(2.9, 2.6, .62), s.disc(2.9, 2.6, .62)
    c = Clay((-1.1, -.25, -.05), (1.1, .2, 3.4), .02, "#5f93a8")         # Schiebetür
    c.add(block((0, 0, 1.55), (.95, .12, 1.6), .10), "#6d7683").add(block((-.42, -.06, 1.5), (.40, .10, 1.45), .06), k=.006).add(block((.42, -.06, 1.5), (.40, .10, 1.45), .06), k=.006)
    for z in (.6, .85):
        for sx in (-1, 1):
            c.add(block((sx * .42, -.15, z), (.38, .03, .06), .02), "#e8b04a", k=.004)
    c.add(block((0, -.17, 2.35), (.34, .03, .14), .03), CREAM, k=.004)
    s.add(c, (0, 1.72, 0), lumps=.007)
    for x in (-2.9, 0, 2.9):
        s.glow("#cfeaff", 5, (1.4, .10), (x, 1.35, 4.35), (60, 0, 0))


def engine(s):
    s.metal("#a9b0ba", "#737c8a")
    s.deck("#6d6a70", "#5f5c63")
    s.tubes((-4.6, -4.1, -1.35, 1.35, 4.1, 4.6))
    c = Clay((-1.1, -.9, -.05), (1.1, .8, 4.6), .024, "#8d97a5")          # Reaktor
    c.add(tube((0, 0, .35), .85, .36, .10)).add(tube((0, 0, 3.75), .85, .36, .10), k=.02)
    for i in range(6):
        a = i * np.pi / 3 + .26
        c.add(roll((np.cos(a) * .70, np.sin(a) * .60, .5), (np.cos(a) * .70, np.sin(a) * .60, 3.6), .055), "#e8b04a", k=.02)
    s.add(c, (0, 1.05, 0))
    for i, z in enumerate((1.15, 1.75, 2.35, 2.95)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=.40, location=(0, 1.05, z))
        bpy.context.object.scale = (1, .9, .8)
        bpy.ops.object.shade_smooth()
        bpy.context.object.data.materials.append(materials.glow("#ff9a3c" if i % 2 else "#ffc45a", 2.2))
    s.point((0, -.1, 2.1), 60, (1, .6, .25), .4)
    s.console(-2.75, .8), s.console(2.75, .8)


def planet(s):
    s.stars(90, "#5a3f86")
    s.ground("#d08a5c")
    s.world(-.75, 3.9, .62, "#f0c87a", "#e09a5a", ringc="#e8dcc0"), s.world(1.15, 4.3, .30, "#8fd0c8", "#6fb0a8"), s.world(3.6, 3.6, .9, "#c07ab0", "#d8a0c8")
    for x, y, z, col in ((-1.35, 1.8, .85, "#b56a48"), (1.45, 1.6, .7, "#c27a52"), (-3.2, 2.0, 1.5, "#b56a48"), (3.4, 2.1, 1.35, "#a85f42"), (.3, 2.9, .9, "#c27a52"), (-4.6, 1.2, .8, "#c27a52"), (4.7, 1.1, .7, "#b56a48")):
        s.rock(x, y, z, col)
    for x, y, h in ((-.85, 1.4, 1.1), (.95, 1.9, 1.5), (-2.1, 1.2, .9), (2.3, 1.3, 1.2), (4.1, 1.7, 1.6)):   # Alien-Pflanzen
        c = Clay((-.5, -.4, -.05), (.5, .4, 1.9), .016, "#4ab09a")
        c.add(roll((0, 0, 0), (.06, 0, h * .8), .07, .05)).add(ball((.06, 0, h), (.24, .22, .22)), "#e86fa8", k=.03)
        for i in range(7):
            a = i * .9
            c.add(ball((.06 + np.cos(a) * .17, -.14, h + np.sin(a) * .13), .04), "#ffe08a", k=.006)
        s.add(c, (x, y, 0), lumps=.007)


def space(s):
    s.stars(260)
    s.world(-.85, 3.7, .80, "#5fa8d8", "#7fc07a"), s.world(1.05, 4.2, .42, "#e0875a", "#f2c08a", ringc="#f0dca8"), s.world(-3.7, 2.0, .7, "#b07ad0", "#d0a0e0"), s.world(3.7, 3.0, 1.1, "#e8b86a", "#d08a4a")
    c = Clay((-W, -4.6, -.6), (W, 2.3, .2), .04, "#b9bdc6")              # Mondboden
    c.add(ball((0, -.9, -.62), (7.5, 3.6, .66)))
    for i in range(16):
        x, y, r = s.rng.uniform(-4.6, 4.6), s.rng.uniform(-2.6, 1.6), s.rng.uniform(.15, .38)
        if abs(x) < .9 and abs(y) < .7:
            continue
        c.add(ring((x, y, -.03), r, .07, squash=.8), k=.08).carve(ball((x, y, .06), (r * .8, r * .65, .12)), "#9a9eaa", k=.06)
    s.add(c, lumps=.02, dents=.025, size=.3)


def station(s):
    s.metal("#e4e7ea", "#aab3bf", hole=tube((0, BACK, 2.9), 1.12, .5, .05, rot(90)))
    s.deck("#b8c0ca", "#a3acb8")
    s.stars(150), s.world(.25, 3.1, .85, "#5fa8d8", "#7fc07a", y=4.6)
    s.porthole(0, 2.9, 1.10)
    for x in (-1.32, 1.32):
        s.plant(x, 1.35, .72, "#e8b04a")
    s.console(-3.2, 1.0), s.console(3.2, 1.0), s.tubes((-4.8, 4.8))
    for x in (-3.2, 3.2):
        s.porthole(x, 3.0, .5), s.disc(x, 3.0, .5)


def village(s):
    s.sky("#a9dcf2", 1.0)
    s.ground(path="#dcc094")
    s.castle(.12, 1.35), s.hut(-1.25), s.hut(1.45, "#e3cfa9", s=.95), s.well(.12, 1.7, .62)
    s.hut(-4.1, "#e3cfa9", y=2.8, s=1.05), s.hut(4.3, y=2.8, s=1.05), s.tree(-2.72, 2.0, .85), s.tree(2.95, 1.9, .9)
    s.barrel(2.15, 1.2, .62), s.fence(-5.1, -2.3), s.fence(2.6, 5.2)
    s.cloud(-1.5, 4.4, .8), s.cloud(1.6, 4.3, .7), s.cloud(-3.9, 4.3, .9), s.cloud(3.8, 4.5)


def market(s):
    s.sky("#a9dcf2", 1.0)
    s.ground("#cfae7c")
    s.castle(-2.5, 1.2), s.hut(-1.55, y=2.6, s=.95), s.hut(1.75, "#e3cfa9", y=2.6, s=.95), s.stall(0, 1.35, .92)
    s.barrel(-1.42, .95, .72), s.barrel(1.45, 1.0, .72), s.stall(-3.3, 1.5, .95, "#4f8fb5"), s.stall(3.4, 1.5, .95, "#5fa05a")
    s.hut(4.9, y=2.7), s.hut(-5.0, "#e3cfa9", y=2.7)
    s.cloud(-.9, 4.5, .8), s.cloud(1.5, 4.4, .8), s.cloud(3.9, 4.5)


PLACES = dict(none=none, home=home, office=office, party=party, outside=outside, meeting=meeting, door=door, kitchen=kitchen,
              keller=keller, bridge=bridge, corridor=corridor, engine=engine, planet=planet, space=space, station=station, village=village, market=market)
OPEN_AIR = {"outside", "planet", "space", "village", "market"}


def _light(loc, energy, color, size, target=(0, .6, 1.6)):
    l = bpy.data.lights.new("Licht", "AREA")
    l.energy, l.color, l.shape, l.size = energy, color, "DISK", size
    o = bpy.data.objects.new("Licht", l)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def render(a):
    out = os.path.join(a.out, "kulissen")
    os.makedirs(out, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    for name, make in PLACES.items():
        path = os.path.join(out, name + ".png")
        if (only and name not in only) or os.path.exists(path):
            continue
        sc = kit.studio(a.samples)
        for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
            bpy.data.objects.remove(o)
        make(Set())
        dark = name in ("space", "planet", "engine")
        _light((-3.4, -5.2, 5.6), 620 if not dark else 420, (1, .92, .80), 2.0)
        _light((4.6, -5.0, 3.4), 210, (.88, .93, 1), 3.4)
        _light((0, -1.0, 5.6), 120, (1, .95, .88), 3.0, (0, 1.2, .5))
        cam = sc.camera.data
        cam.sensor_fit = "VERTICAL"
        cam.lens = 36 * 11 / HIGH
        cam.dof.use_dof, cam.dof.focus_distance, cam.dof.aperture_fstop = True, 11, .55
        sc.render.film_transparent = False
        sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 5, 3
        sc.view_settings.exposure = 0
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.16, .17, .20, 1) if name not in OPEN_AIR else (.24, .28, .36, 1)
        sc.render.use_border = False
        sc.render.resolution_x, sc.render.resolution_y = int(2560 * a.scale), int(1440 * a.scale)
        sc.render.filepath = path
        bpy.context.view_layer.update()
        json.dump({"floorY": kit.project((0, 0, 0))[1], "unit": 1 / HIGH}, open(os.path.join(out, name + ".json"), "w"))
        bpy.ops.render.render(write_still=True)
