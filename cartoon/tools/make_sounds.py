"""Erzeugt die Comic-Geräusche sfx_*.wav und die Hintergrundmusik music.wav (rein gerechnet, keine fremden Aufnahmen):
python cartoon/tools/make_sounds.py

Alle Geräusche sind weich (kein harter Anschlag, kaum Höhen) und auf dieselbe gehörte Lautstärke gebracht.
Wann welches Geräusch kommt, steht in cartoon/src/sound.ts."""
import os

import numpy as np
import soundfile as sf

SR = 24000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public")
rng = np.random.default_rng(3)


def time(sec):
    return np.arange(int(sec * SR)) / SR


def tone(freq):
    """Sinus mit veränderlicher Tonhöhe"""
    return np.sin(2 * np.pi * np.cumsum(freq) / SR)


def band(x, lo, hi):
    """Weicher Bandpass"""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(np.fft.rfft(x) / (1 + (f / hi) ** 4) * (1 - 1 / (1 + (f / max(lo, 1)) ** 4)), len(x))


def heard(x):
    """Gehörte Lautstärke der lautesten 50 ms (A-Bewertung) in dB"""
    f2 = np.fft.rfftfreq(len(x), 1 / SR) ** 2
    a = 1.2589 * 12194 ** 2 * f2 ** 2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
    y = np.fft.irfft(np.fft.rfft(x) * a, len(x)) ** 2
    return 10 * np.log10(np.convolve(y, np.ones(1200) / 1200).max())


def save(name, x, level=-20.0):
    """level = gehörte Lautstärke, tiefe Töne dürfen dafür höchstens bis 0,8 ausschlagen"""
    a, b = int(0.004 * SR), int(0.03 * SR)
    x = band(x, 40, 5000)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.linspace(1, 0, b)
    x *= 10 ** ((level - heard(x)) / 20)
    sf.write(os.path.join(OUT, f"sfx_{name}.wav"), (x * min(1, 0.8 / np.abs(x).max())).astype(np.float32), SR, subtype="PCM_16")


def mallet(f, sec, decay):
    """Holzstab-Ton wie bei einer Marimba: Grundton, dazu kurz ein leiser Oberton"""
    t = time(sec)
    return np.sin(2 * np.pi * f * t) * np.exp(-t * decay) + 0.18 * np.sin(2 * np.pi * 3.9 * f * t) * np.exp(-t * decay * 4)


def notes(sec, *hits):
    """hits: (Zeitpunkt, Ton)"""
    out = np.zeros(int(sec * SR))
    for at, x in hits:
        i = int(at * SR)
        out[i:i + len(x)] += x[:len(out) - i]
    return out


t = time(0.11)   # etwas erscheint: Wassertropfen
save("pop", tone(330 + 330 * (t / t[-1]) ** 1.5) * np.exp(-t * 28), -22)
t = time(0.2)    # Klatsch: gedämpft, mit Körper
save("slap", band(rng.standard_normal(len(t)), 350, 1800) * np.exp(-t * 45) + 0.8 * tone(130 + 90 * np.exp(-t * 50)) * np.exp(-t * 22))
t = time(0.42)   # Boing: Ton federt nach
save("boing", tone(250 + 90 * np.exp(-t * 7) * np.sin(2 * np.pi * 9 * t) + 60 * t) * np.exp(-t * 8), -21)
save("scratch", notes(0.55, (0, mallet(392, 0.3, 11)), (0.13, mallet(277.2, 0.42, 8))))   # Schreck: zwei Töne nach unten
t = time(0.9)    # Zischen: weich ein- und ausgeblendet
save("sizzle", band(rng.standard_normal(len(t)), 900, 3200) * np.sin(np.pi * t / t[-1]) ** 1.5 * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * t)), -25)
t = time(1.3)    # Ding: kleine, runde Glocke
save("ding", sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in ((784, 1, 4), (1568, .22, 7), (2352, .06, 12))), -22)
t = time(0.9)    # Bumm: tiefer Schlag
save("boom", tone(48 + 75 * np.exp(-t * 14)) * np.exp(-t * 5) + 0.25 * band(rng.standard_normal(len(t)), 60, 350) * np.exp(-t * 9), -22)


def sigh(f, sec):
    q = time(sec)
    p = f * (1 - 0.06 * q / sec) * (1 + 0.012 * np.sin(2 * np.pi * 5 * q))
    return sum(tone(p * k) / k ** 1.8 for k in range(1, 5)) * np.sin(np.pi * q / sec) ** 0.7


save("wahwah", notes(1.0, (0, sigh(294, 0.38)), (0.42, sigh(233, 0.56))), -22)   # traurig: zwei gedämpfte Töne
save("tada", notes(1.1, *[(i * 0.085, mallet(f, 0.8, 5)) for i, f in enumerate((523.3, 659.3, 784, 1046.5))]), -21)

# Musik: ruhiger Beat mit warmem E-Piano, 16 Takte. Alles, was über das Ende hinausklingt, läuft am Anfang weiter,
# deshalb hört man die Schleife nicht.
BEAT = 60 / 86
BARS = 16
mus = np.zeros(int(round(BARS * 4 * BEAT * SR)))


def add(at, x, gain):
    np.add.at(mus, (int(at * SR) + np.arange(len(x))) % len(mus), x * gain)


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def piano(midi, sec):
    q = time(sec)
    f = hz(midi)
    x = np.sin(2 * np.pi * f * q + 0.7 * np.exp(-q * 5) * np.sin(2 * np.pi * f * q)) * np.exp(-q * 1.3)
    return x * np.minimum(1, q / 0.012) * np.minimum(1, (sec - q) / 0.25)


CHORDS = [(41, (57, 60, 64, 67)), (40, (55, 59, 62, 67)), (38, (57, 60, 64, 65)), (43, (53, 59, 62, 64)),    # F  Em  Dm  G
          (41, (57, 60, 64, 67)), (40, (55, 59, 62, 67)), (45, (55, 60, 64, 67)), (36, (55, 59, 64, 67))]    # F  Em  Am  C
MELODY = {2: ((1.5, 76), (2.5, 74)), 3: ((0, 71),), 6: ((1, 72), (2, 76), (3, 74)), 7: ((0, 67),), 9: ((2.5, 79),), 10: ((0, 77), (1.5, 76)),
          11: ((0, 74),), 13: ((1.5, 74), (2.5, 76)), 14: ((0, 72),), 15: ((1, 71), (2, 67))}
for bar in range(BARS):
    root, chord = CHORDS[bar % 8]
    t0 = bar * 4 * BEAT
    for at, length, gain in ((0, 2.4, 0.16), (2.5, 1.5, 0.10)):
        for k, m in enumerate(chord):
            add(t0 + at * BEAT + k * 0.014, piano(m, length * BEAT), gain)
    for at, gain in ((0, 0.42), (2.5, 0.28)):   # Bass
        q = time(1.3 * BEAT)
        add(t0 + at * BEAT, (np.sin(2 * np.pi * hz(root) * q) + 0.25 * np.sin(4 * np.pi * hz(root) * q))
            * np.minimum(1, q / 0.015) * np.exp(-q * 2) * np.minimum(1, (q[-1] - q) / 0.1), gain)
    for at in (0, 2):   # weiche Trommel
        q = time(0.3)
        add(t0 + at * BEAT, tone(46 + 50 * np.exp(-q * 30)) * np.exp(-q * 13) * np.minimum(1, q / 0.004), 0.4)
    for at in (1, 3):   # Besen
        q = time(0.16)
        add(t0 + at * BEAT, band(rng.standard_normal(len(q)), 500, 2600) * np.minimum(1, q / 0.012) * np.exp(-q * 22), 0.10)
    for at, m in MELODY.get(bar, ()):
        add(t0 + at * BEAT, piano(m, 1.8 * BEAT), 0.13)
mus = np.tanh(band(mus, 35, 3500) * 0.9)
sf.write(os.path.join(OUT, "music.wav"), (mus / np.abs(mus).max() * 0.7).astype(np.float32), SR, subtype="PCM_16")
