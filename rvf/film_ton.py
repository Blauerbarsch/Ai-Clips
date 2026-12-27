"""Ton für den Stil „Film“: Geräusche passend zu den Handlungen, dazu ein leiser Klangteppich. Alles wird hier berechnet, nur bei
lustigen und warmen Storys läuft die Musik aus cartoon/public/music.wav mit."""
import os

import numpy as np
import soundfile as sf

SR = 48000
PI2 = 2 * np.pi


def _band(x, lo=None, hi=None):
    """Weicher Filter über das Spektrum (wie ein Hoch- und Tiefpass zweiter Ordnung)."""
    X, f = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    if lo:
        X *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi:
        X *= 1 / np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(X, len(x))


def _falten(x, ir):
    n = len(x) + len(ir)
    return np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)


class Klang:
    def __init__(self, seconds, seed=3):
        self.n, self.rng = int(seconds * SR), np.random.default_rng(seed)
        self.mix, self.t = np.zeros((self.n, 2)), np.arange(self.n) / SR

    def add(self, x, at, g=1.0, pan=0.0):
        i = max(0, int(at * SR))
        x = x[:max(0, self.n - i)]
        self.mix[i:i + len(x), 0] += x * g * (1 - max(0, pan))
        self.mix[i:i + len(x), 1] += x * g * (1 + min(0, pan))

    def rausch(self, sec, lo=None, hi=None):
        return _band(self.rng.normal(0, 1, max(8, int(sec * SR))), lo, hi)

    def hall(self, x, sec=1.0, wet=.3, hi=3500):
        ir = self.rausch(sec, 150, hi) * np.exp(-np.arange(int(sec * SR)) / SR * 6 / sec)
        ir /= np.sqrt((ir ** 2).sum())
        return np.pad(x, (0, len(ir))) * (1 - wet * .4) + _falten(x, ir) * wet

    # ---- einzelne Geräusche
    def klopf(self, g=1.0):
        u = np.arange(int(.22 * SR)) / SR
        x = np.sin(PI2 * 92 * u) * np.exp(-u * 26) + .5 * np.sin(PI2 * 213 * u) * np.exp(-u * 45) + .25 * np.sin(PI2 * 480 * u) * np.exp(-u * 80)
        return (x + self.rausch(.22, 300, 2500)[:len(u)] * np.exp(-u * 160) * .8) * g

    def schritt(self, hart=True):
        u = np.arange(int(.12 * SR)) / SR
        return (np.sin(PI2 * (95 if hart else 70) * u) * np.exp(-u * 55) * .7 + self.rausch(.12, 250, 2600 if hart else 900)[:len(u)] * np.exp(-u * 70)) * .8

    def knarz(self, d=.5, f0=110):
        u = np.arange(int(d * SR)) / SR
        ph = np.cumsum(f0 * (1 + .6 * np.sin(np.pi * u / d) + .05 * np.sin(u * 40))) / SR
        saw = (ph % 1) ** 8
        return _band(saw - saw.mean(), 350, 2600) * np.sin(np.pi * u / d) ** .7

    def metall(self, d=.28):
        n = int(d * SR)
        u, k = np.arange(n) / SR, int(d * .7 * SR)
        x, v = self.rausch(d, 1800, 6500)[:n] * np.minimum(u / .2, 1) * .3 * (u < d * .7), np.arange(n - k) / SR
        x[k:] += sum(np.sin(PI2 * f * v) * np.exp(-v * e) for f, e in ((1240, 60), (2310, 80), (3720, 90), (190, 40)))
        return x

    def herz(self):
        u = np.arange(int(.6 * SR)) / SR
        return sum(g * np.where(u > q, np.sin(PI2 * 52 * (u - q)) * np.exp(-(u - q) * 17), 0) for q, g in ((0, 1), (.23, .7)))

    def glocke(self, f, d=2.2):
        u = np.arange(int(d * SR)) / SR
        return (np.sin(PI2 * f * u) + .35 * np.sin(PI2 * f * 2.76 * u) * np.exp(-u * 5) + .12 * np.sin(PI2 * f * 5.4 * u) * np.exp(-u * 9)) * np.exp(-u * 2.6)

    def schlag(self):
        """Dumpfer Schlag für den Schreck."""
        u = np.arange(int(1.1 * SR)) / SR
        return np.sin(PI2 * (46 * u + 1.6 * (1 - np.exp(-u * 22)))) * np.exp(-u * 4.2) + self.rausch(1.1, 60, 900)[:len(u)] * np.exp(-u * 16) * .8

    def donner(self):
        u = np.arange(int(2.6 * SR)) / SR
        return self.rausch(2.6, 30, 260)[:len(u)] * np.minimum(u / .04, 1) * np.exp(-u * 1.5) * (1 + .6 * np.sin(u * 13)) * 2.2

    def papier(self):
        u = np.arange(int(.22 * SR)) / SR
        return self.rausch(.22, 1500, 7000)[:len(u)] * np.sin(np.pi * u / .22) ** 2 * (.5 + .5 * np.sin(u * 190)) * .5

    def summen(self):
        u = np.arange(int(.9 * SR)) / SR
        return _band(np.sign(np.sin(PI2 * 165 * u)), 120, 900) * ((u % .5) < .34) * .5


SCHAUER = ("tense", "eerie", "sad")


def _handlung(k, s, drin):
    """Geräusche einer Einstellung."""
    t, d, acts, ev = s["t0"], s["dur"], [a["act"] for a in s["actors"]], s.get("event")
    for nr, act in enumerate(acts):
        g = .5 if nr else 1
        takt = {"walk": .39, "leave": .39, "run": .19, "flee": .19, "sneak": .62}.get(act)
        if takt:
            i, q = 0, .08
            while q < d - .05:
                k.add(k.hall(k.schritt(drin), .5, .22), t + q, {"sneak": .10}.get(act, .20) * g, (-.2, .2)[i % 2])
                i, q = i + 1, q + takt
        if act == "sneak" and drin:
            k.add(k.hall(k.knarz(.4, 100), .7, .35), t + d * .55, .05)
        if act == "knock":
            for i in range(3):
                k.add(k.hall(k.klopf(), .6, .3, 2000), t + .245 + i * .27, .34)
        if act == "open":
            k.add(k.metall(.22), t + .28 * d, .12)
            k.add(k.hall(k.knarz(max(.5, d * .5), 85), .9, .4), t + .30 * d + .3, .09)
        if act == "lock":
            k.add(k.metall(), t + .36, .20)
        if act in ("freeze", "wake", "fall"):
            k.add(k.hall(k.schlag(), 1, .3, 1200), t + {"freeze": .12, "wake": .30 * d, "fall": .78}[act], .30 * g)
        if act == "phone" and not nr:
            k.add(k.summen(), t, .05)
        if act in ("grab", "push"):
            k.add(k.klopf(), t + .45, .18)
    g = s.get("group") or {}
    if g.get("tags"):                                    # zu jeder Nummer ein leises Ticken, wie in gruppen.py
        for i in range(g["n"]):
            q = .20 + i * min(d * (.36 if g.get("extra") else .62), g["n"] * .16) / g["n"] + (.12 if i == g["n"] - 1 and g["n"] > 3 else 0)
            if q < d:
                k.add(k.glocke(1180 if i < g["n"] - 1 else 590, 1.4), t + q, .035 if i < g["n"] - 1 else .10)
    if ev == "knock":
        for i in range(3):
            k.add(k.hall(k.klopf(), 1.0, .4, 2200), t + .195 + i * .27, .50)
    elif ev == "handle":
        for q in (.25, .7, 1.15):
            if q < d:
                k.add(k.metall(.2), t + q, .14)
    elif ev == "door_opens":
        k.add(k.hall(k.knarz(max(.7, d * .8), 78), 1.1, .5), t + .2, .13)
    elif ev in ("lights_out", "flicker"):
        for q in (.45,) if ev == "lights_out" else (.2, .55, .8):
            k.add(k.metall(.16)[int(.11 * SR):], t + q, .22)
        if ev == "lights_out":
            k.add(k.schlag(), t + .5, .22)
    elif ev == "thunder":
        k.add(k.donner(), t + .34, .42)
    if s.get("thing") in ("note", "letter", "photo", "money") and "hold" in acts + ["read"] or "read" in acts:
        k.add(k.papier(), t + .05, .10)


def _teppich(k, shots, mood, ende):
    """Dunkler Grundton mit Wind draußen, Herzschlag, wenn jemand Angst hat, und Spieluhr bei unheimlichen Storys."""
    T, S = k.t, shots
    an = [(0, 0), (1.0, .026 if mood == "sad" else .038), (max(1.1, ende * .7), .050 if mood != "sad" else .03), (max(1.2, ende - .5), .075 if mood != "sad" else .03), (ende, 0)]
    dr = sum(np.sin(PI2 * f * T + p) * a for f, p, a in ((55, 0, 1), (55.35, 1, .8), (82.6, 2, .35), (110.4, .5, .3)) + (((116.6, 1.2, .16),) if mood == "eerie" else ()))
    k.add(dr * (1 + .15 * np.sin(T * 1.3)) * np.interp(T, *zip(*an)), 0)
    wind = k.rausch(k.n / SR, 180, 700)[:k.n]
    wind *= (1 + .6 * np.sin(T * .9) * np.sin(T * .37 + 1)) / np.abs(wind).max()
    laut = np.zeros(k.n)
    for s in S:
        frei = s["place"] in ("porch", "street", "forest", "park") or s["camera"] == "peephole"
        laut[int(s["t0"] * SR):int((s["t0"] + s["dur"]) * SR)] = (.15 if s["time"] != "day" else .07) if frei else .02
    weich = np.interp(T, T[::480], np.convolve(laut[::480], np.ones(7) / 7, "same")) if k.n > 4800 else laut
    k.add(wind * weich, 0)
    for s in S:
        if any(a["feel"] in ("scared", "shocked") for a in s["actors"][:1]):
            q = s["t0"]
            while q < s["t0"] + s["dur"] - .3:
                k.add(k.herz(), q, .13)
                q += .78
    if mood == "eerie":
        for i, f in enumerate((659.3, 622.3, 493.9, 440.0, 659.3, 622.3, 466.2) * 3):
            if .5 + i * 1.45 < ende * .55:
                k.add(k.hall(k.glocke(f), 1.6, .5), .5 + i * 1.45, .018, (-.4, .4)[i % 2])
    if S and mood != "sad":                                            # Anstieg vor der letzten Einstellung
        n = int(1.6 * SR)
        k.add(k.rausch(1.6, 400, 5000)[:n] * (np.arange(n) / n) ** 3, S[-1]["t0"] - 1.5, .09)
        k.add(k.hall(k.schlag(), 1.2, .4, 1200), S[-1]["t0"], .22)


def mischen(ziel, stimme, sr, shots, mood, ende, musik=None, musik_laut=.12):
    """stimme = Mono-Spur (sr) über die ganze Länge. Schreibt eine Stereo-Datei mit Stimme, Geräuschen und Teppich."""
    k = Klang(ende)
    v = np.interp(np.arange(k.n) * sr / SR, np.arange(len(stimme)), stimme, right=0)
    laut = np.abs(v) > .02
    v *= .15 / max(1e-4, np.sqrt((v[laut] ** 2).mean()) if laut.any() else 1)
    for s in shots:
        _handlung(k, s, s["place"] not in ("porch", "street", "forest", "park"))
    if mood in SCHAUER:
        _teppich(k, shots, mood, ende)
    if mood not in SCHAUER and musik and os.path.exists(musik) and musik_laut:
        m, r = sf.read(musik)
        m = m.mean(1) if m.ndim > 1 else m
        m = np.interp(np.arange(int(len(m) * SR / r)) * r / SR, np.arange(len(m)), m)
        m = np.tile(m, k.n // len(m) + 1)[:k.n] * np.interp(k.t, [0, .3, max(.4, ende - .8), ende], [0, 1, 1, 0])
        k.add(m, 0, musik_laut)
    fein = v[::48]
    huelle = np.interp(k.t, np.arange(len(fein)) * 48 / SR, np.convolve(np.abs(fein), np.ones(120) / 120, "same"))
    mix = k.mix * (1 - .45 * np.clip(huelle / .06, 0, 1))[:, None] + v[:, None]
    sf.write(ziel, (np.tanh(mix * 1.25) * .92).astype(np.float32), SR)
