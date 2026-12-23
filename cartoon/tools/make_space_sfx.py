"""Erzeugt die Weltraum-Geräusche sfx_*.wav (rein gerechnet, keine fremden Aufnahmen): python cartoon/tools/make_space_sfx.py"""
import os

import numpy as np
import soundfile as sf

SR = 24000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public")
rng = np.random.default_rng(11)


def time(sec):
    return np.arange(int(sec * SR)) / SR


def tone(freq):
    """Sinus mit veränderlicher Tonhöhe"""
    return np.sin(2 * np.pi * np.cumsum(freq) / SR)


def fade(t, start, end):
    return np.minimum(1, t / start) * np.minimum(1, (t[-1] - t) / end)


def noise(n, k):
    """Rauschen, je größer k, desto dumpfer"""
    return np.convolve(rng.standard_normal(n), np.ones(k) / k, mode="same")


def save(name, x, gain):
    sf.write(os.path.join(OUT, f"sfx_{name}.wav"), (x / np.max(np.abs(x)) * gain).astype(np.float32), SR)


t = time(0.42)   # Laser: zwei schnelle, fallende Töne
one = tone(2600 * np.exp(-t * 11) + 180) * np.exp(-t * 9)
two = np.roll(one, int(0.16 * SR)) * (t > 0.16)
save("laser", (one + 0.8 * two) * fade(t, 0.002, 0.03), 0.55)

t = time(1.1)   # Alarm: zwei Töne im Wechsel, weich verzerrt
f = np.where((t * 3.64).astype(int) % 2 == 0, 740.0, 555.0)
save("alarm", np.tanh(2.2 * tone(f)) * fade(t, 0.01, 0.2), 0.4)

t = time(0.5)   # Computer: drei kurze Pieptöne
beep = sum(np.sin(2 * np.pi * f * t) * ((t > a) & (t < a + 0.075)) for f, a in ((1180, 0.0), (1570, 0.12), (2090, 0.24)))
save("beep", np.convolve(beep, np.hanning(60) / 30, mode="same"), 0.42)

t = time(0.85)   # Luftschleuse: Zischen, dann ein dumpfer Schlag
air = (rng.standard_normal(len(t)) - noise(len(t), 5)) * np.exp(-t * 4.5) * np.minimum(1, t / 0.02)
thud = np.where(t > 0.5, np.sin(2 * np.pi * 85 * (t - 0.5)) * np.exp(-np.maximum(0, t - 0.5) * 16), 0)
save("hiss", (air * 0.5 + thud) * fade(t, 0.002, 0.05), 0.6)

t = time(1.2)   # Schiff startet: Ton und Rauschen steigen an und ziehen weg
up = (t / t[-1]) ** 2
save("warp", (tone(70 + 620 * up) + 0.5 * tone(105 + 930 * up) + 0.9 * noise(len(t), 9)) * np.sin(np.pi * t / t[-1]) ** 1.5, 0.6)

t = time(1.0)   # Teleporter: flirrende Tonleiter
arp = 620 * 2 ** (np.floor(t * 22) % 6 / 6 + t * 0.9)
save("beam", tone(arp) * (0.6 + 0.4 * np.sin(2 * np.pi * 17 * t)) * fade(t, 0.05, 0.35), 0.4)
