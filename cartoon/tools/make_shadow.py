"""Erzeugt Klang und Filmkorn für den Stil „Schatten-Horror“. Alles wird hier berechnet, nichts stammt aus fremden Quellen."""
import os

import numpy as np
import soundfile as sf
from PIL import Image

SR = 24000
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "shadow")
rng = np.random.default_rng(13)


def t_(s):
    return np.arange(int(s * SR)) / SR


def noise(n, lo, hi):
    f = np.fft.rfftfreq(n, 1 / SR)
    x = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * ((f > lo) & (f < hi)) / np.sqrt(np.maximum(f, 20)), n)
    return x / np.abs(x).max()


def save(name, x, peak):
    x = x / np.abs(x).max() * peak
    k = min(len(x) // 4, 120)
    if name != "music":
        x[-k:] *= np.linspace(1, 0, k)
    sf.write(os.path.join(OUT, name + ".wav"), x.astype(np.float32), SR, subtype="PCM_16")


# Musik: tiefer Klangteppich, alle Töne passen genau in die Schleife, dazu Herzschlag und ferne Glocke
L = 24
t = t_(L)
fit = lambda f: round(f * L) / L  # noqa: E731
m = sum(a * np.sin(2 * np.pi * fit(f) * t + p) * (0.7 + 0.3 * np.sin(2 * np.pi * k / L * t + p))
        for f, a, p, k in [(55, 1, 0, 1), (55.4, .8, 1, 2), (82.4, .45, 2, 3), (110.3, .3, 3, 2), (116.5, .22, 4, 1), (164.8, .1, 5, 3), (233.1, .05, 1, 2)])
m += 0.5 * noise(len(t), 60, 420) * (0.5 + 0.5 * np.sin(2 * np.pi * 2 / L * t))
for beat in np.arange(0, L, 2.0):
    for d, a in ((0, 1.5), (0.28, 1.0)):
        i = int((beat + d) * SR)
        q = t_(0.3)
        m[i:i + len(q)] += a * np.sin(2 * np.pi * (48 + 30 * np.exp(-q * 30)) * q) * np.exp(-q * 14)
for at, f in ((5, 622.3), (13, 587.3), (19, 659.3)):
    q = t_(4)
    i = int(at * SR)
    m[i:i + len(q)] += 0.35 * sum(np.sin(2 * np.pi * f * r * q) * np.exp(-q * d) / (j + 1) for j, (r, d) in enumerate([(1, 1.1), (2.76, 2), (5.4, 4)]))
save("music", np.tanh(m * 0.5), 0.42)  # leiser als die Geräusche, weil sie dichter ist als die übliche Musik

q = t_(0.75)   # Schnitt: Hauch
save("whoosh", noise(len(q), 200, 3800) * np.sin(np.pi * q / 0.75) ** 3, 0.55)
q = t_(0.16)   # etwas erscheint: dumpfes Klopfen
save("pop", np.sin(2 * np.pi * (95 + 90 * np.exp(-q * 60)) * q) * np.exp(-q * 30) + 0.2 * noise(len(q), 300, 2500) * np.exp(-q * 60), 0.7)
q = t_(1.3)    # Schreckmoment: schiefer Streicherakkord
sting = sum(np.sign(np.sin(2 * np.pi * f * q + 2.2 * np.sin(2 * np.pi * 6.5 * q))) for f in (466, 494, 523, 740, 784)) * np.minimum(1, q * 40) * np.exp(-q * 3.2)
S = np.fft.rfft(sting)
sting = np.fft.irfft(S / (1 + (np.fft.rfftfreq(len(q), 1 / SR) / 1500) ** 2), len(q))
save("sting", sting + 2.2 * np.sin(2 * np.pi * (42 + 60 * np.exp(-q * 18)) * q) * np.exp(-q * 5), 0.75)
q = t_(1.1)    # tiefer Schlag
save("boom", np.sin(2 * np.pi * (36 + 70 * np.exp(-q * 16)) * q) * np.exp(-q * 4) + 0.3 * noise(len(q), 40, 700) * np.exp(-q * 9), 0.85)
q = t_(0.9)    # knarrende Tür
ph = 2 * np.pi * np.cumsum(70 + 55 * np.sin(np.pi * q / 0.9) + 12 * np.sin(2 * np.pi * 5 * q)) / SR
creak = np.sign(np.sin(ph)) * np.exp(-((ph / (2 * np.pi)) % 1) * 9)
C = np.fft.rfft(creak)
f = np.fft.rfftfreq(len(q), 1 / SR)
save("creak", np.fft.irfft(C * (np.exp(-((f - 900) / 380) ** 2) + 0.6 * np.exp(-((f - 1900) / 500) ** 2)), len(q)) * np.sin(np.pi * q / 0.9) ** 0.6, 0.55)

g = rng.integers(0, 256, (256, 256))   # Filmkorn als Kachel
im = np.zeros((256, 256, 4), np.uint8)
im[..., :3] = np.where(g[..., None] > 127, 255, 0)
im[..., 3] = (np.abs(g - 128) * 0.26).astype(np.uint8)
Image.fromarray(im).quantize(24).save(os.path.join(OUT, "grain.png"))
