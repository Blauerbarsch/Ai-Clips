"""Knete formen: weiche 3D-Körper aus Distanzfeldern.

Teile werden wie echte Knete aneinandergedrückt (weiche Übergänge), eingedrückt
(carve) und bemalt (paint). Danach bekommt die Oberfläche Daumendellen und Beulen.
Koordinaten: x rechts, -y zur Kamera, z oben.
"""
import bpy
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes


def rgb(hexcode):
    """'#rrggbb' (sRGB) -> lineare Farbe."""
    c = np.array([int(hexcode[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def rot(rx=0, ry=0, rz=0):
    """Drehmatrix aus Winkeln in Grad (erst x, dann y, dann z)."""
    a, b, c = np.radians([rx, ry, rz])
    X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


# ---- Grundformen: liefern (Distanzfunktion, Mitte, Reichweite) ----

def ball(c, r, R=None, bend=0.0):
    """Ellipsoid. bend biegt es entlang x nach oben (Lächeln) oder unten."""
    c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3)

    def f(p):
        q = p - c
        if R is not None:
            q = q @ R
        if bend:
            q = q.copy()
            q[..., 2] -= bend * q[..., 0] ** 2
        k0 = np.linalg.norm(q / r, axis=-1)
        k1 = np.linalg.norm(q / r ** 2, axis=-1) + 1e-6
        return k0 * (k0 - 1) / k1
    return f, c, r.max() + abs(bend) * r[0] ** 2


def roll(a, b, ra, rb=None):
    """Gerollte Wurst von a nach b, Dicke ra -> rb."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    rb = ra if rb is None else rb
    ab = b - a

    def f(p):
        t = np.clip(((p - a) @ ab) / (ab @ ab + 1e-9), 0, 1)
        return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
    return f, (a + b) / 2, np.linalg.norm(ab) / 2 + max(ra, rb)


def block(c, half, r=0.03, R=None):
    c, half = np.asarray(c, float), np.asarray(half, float)

    def f(p):
        q = p - c
        if R is not None:
            q = q @ R
        q = np.abs(q) - (half - r)
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
    return f, c, np.linalg.norm(half)


def ring(c, R0, r, R=None, squash=1.0):
    """Liegender Ring (Achse z); squash staucht ihn in y."""
    c = np.asarray(c, float)

    def f(p):
        q = p - c
        if R is not None:
            q = q @ R
        m = np.hypot(q[..., 0], q[..., 1] / squash) - R0
        return np.hypot(m, q[..., 2]) - r
    return f, c, R0 + r


def tube(c, R0, h, r=0.03, R=None):
    """Zylinder (Achse z) mit runden Kanten, h = halbe Höhe."""
    c = np.asarray(c, float)

    def f(p):
        q = p - c
        if R is not None:
            q = q @ R
        a = np.hypot(q[..., 0], q[..., 1]) - (R0 - r)
        b = np.abs(q[..., 2]) - (h - r)
        return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r
    return f, c, np.hypot(R0, h)


def _noise(p, scale, seed):
    g = np.random.default_rng(seed).uniform(-1, 1, (24, 24, 24))
    return map_coordinates(g, (p * scale + 100).T, order=2, mode="grid-wrap")


class Clay:
    def __init__(self, lo, hi, voxel, color):
        self.lo, self.v = np.asarray(lo, float), voxel
        n = np.ceil((np.asarray(hi, float) - self.lo) / voxel).astype(int) + 1
        self.d = np.full(n, 1.0, np.float32)
        self.c = np.empty((*n, 3), np.float32)
        self.base = rgb(color)
        self.c[:] = self.base

    def _window(self, prim, pad):
        f, c, reach = prim
        a = np.maximum(((c - reach - pad - self.lo) / self.v).astype(int), 0)
        b = np.minimum(((c + reach + pad - self.lo) / self.v).astype(int) + 2, self.d.shape)
        if (b <= a).any():
            return None, None
        s = tuple(slice(i, j) for i, j in zip(a, b))
        g = np.stack(np.meshgrid(*[np.arange(i, j) for i, j in zip(a, b)], indexing="ij"), -1)
        return s, f(g * self.v + self.lo).astype(np.float32)

    def add(self, prim, color=None, k=0.05):
        s, n = self._window(prim, k + 3 * self.v)
        if s is None:
            return self
        d = self.d[s].copy()
        h = np.clip(0.5 + 0.5 * (d - n) / k, 0, 1)
        self.d[s] = d + (n - d) * h - k * h * (1 - h)
        col = self.base if color is None else rgb(color)
        m = np.clip(0.5 + (d - n) / (3 * self.v), 0, 1)[..., None]
        self.c[s] += (col - self.c[s]) * m
        return self

    def carve(self, prim, color=None, k=0.02):
        s, n = self._window(prim, k + 3 * self.v)
        if s is None:
            return self
        d = self.d[s]
        h = np.clip(0.5 - 0.5 * (d + n) / k, 0, 1)
        self.d[s] = d + (-n - d) * h + k * h * (1 - h)
        if color is not None:
            m = np.clip(0.8 - n / (2.5 * self.v), 0, 1)[..., None]
            self.c[s] += (rgb(color) - self.c[s]) * m
        return self

    def paint(self, prim, color, soft=0.1, strength=1.0):
        s, n = self._window(prim, soft)
        if s is None:
            return self
        m = (strength * np.clip(0.5 - n / soft, 0, 1))[..., None]
        self.c[s] += (rgb(color) - self.c[s]) * m
        return self

    def object(self, name, mat, lumps=0.012, dents=0.012, dent_size=0.16, seed=0, parent=None):
        """Netz bauen. lumps = weiche Beulen, dents = Daumendellen."""
        d = np.pad(self.d, 1, constant_values=1.0)
        v, faces, nrm, _ = marching_cubes(d, 0.0)
        v -= 1
        col = np.stack([map_coordinates(self.c[..., i], v.T, order=1, mode="nearest") for i in range(3)], -1)
        p = v * self.v + self.lo
        off = lumps * (_noise(p, 2.6, seed) + 0.5 * _noise(p, 6.5, seed + 1))
        if dents:
            rng = np.random.default_rng(seed + 7)
            span = np.ptp(p, axis=0) + dent_size
            n = int(np.clip(np.prod(span) / dent_size ** 3 * 1.2, 8, 60000))
            pts = p.min(0) - dent_size / 2 + rng.random((n, 3)) * span
            f1 = cKDTree(pts).query(p, k=2)[0]
            off += dents * (np.clip((f1[:, 0] / dent_size) ** 2 * 1.6, 0, 1) - 0.5)
        p = p + nrm * off[:, None]
        me = bpy.data.meshes.new(name)
        me.from_pydata(p, [], faces[:, ::-1])
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        sm = ob.modifiers.new("glatt", "SMOOTH")
        sm.factor, sm.iterations = 0.5, 3
        ob.parent = parent
        return ob
