"""Erzeugt Sprecher-Spur (Kokoro) + prozedurale SFX + Musikbett fürs Cartoon-Beispiel."""
import json, sys, os
import numpy as np, soundfile as sf
BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, BASE)
from rvf.tts import narrate, SR
from rvf.subs import word_times

OUT = os.path.join(BASE, "cartoon", "public")
lines = [
    "My coworker kept stealing my lunch from the office fridge.",
    "So I labeled it: extremely spicy, do not eat.",
    "He laughed. And ate it anyway.",
    "It was ghost pepper curry.",
    "He cried through the entire meeting.",
    "HR told me I can't weaponize food.",
    "Now he brings his own lunch.",
    "Worth it.",
]
voice = {"engine": "kokoro", "voice": "af_heart", "speed": 1.35}
audio, tl = narrate(lines, voice, os.path.join(BASE, "models"), [0.25, 0.35, 0.35, 0.7, 0.45, 0.4, 0.3, 1.4])
sf.write(f"{OUT}/voice.wav", audio, SR)
words = [dict(s=round(a, 3), e=round(b, 3), w=w) for a, b, w, _ in word_times(tl)]
json.dump({"lines": [dict(s=round(a, 3), e=round(b, 3), t=t) for a, b, t in tl], "words": words,
           "dur": len(audio) / SR}, open(f"{OUT}/timeline.json", "w"), indent=1)
print("dur", len(audio) / SR)

rng = np.random.default_rng(3)
def env(n, a=0.005, r=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a)
    if r: e *= np.exp(-t / r)
    return e
def save(name, x, g=0.8):
    x = x / (np.max(np.abs(x)) or 1) * g
    sf.write(f"{OUT}/sfx_{name}.wav", x.astype(np.float32), SR)
def lp(x, k):  # einfacher Tiefpass
    return np.convolve(x, np.ones(k) / k, mode="same")

n = int(0.45 * SR); t = np.arange(n) / SR
# whoosh: gefiltertes Rauschen, Lautstärke-Bogen
w = rng.standard_normal(n); w = lp(w, 6) - lp(w, 60)
save("whoosh", w * np.sin(np.pi * t / t[-1]) ** 2, 0.5)
# pop: schneller Pitch-Abfall
n = int(0.12 * SR); t = np.arange(n) / SR
f = 900 * np.exp(-t * 30) + 250
save("pop", np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.04), 0.7)
# slap: Rauschimpuls + Körper
n = int(0.18 * SR); t = np.arange(n) / SR
save("slap", (rng.standard_normal(n) * 0.8 + np.sin(2 * np.pi * 180 * t)) * env(n, 0.0005, 0.025), 0.8)
# boing: Feder mit Vibrato
n = int(0.6 * SR); t = np.arange(n) / SR
f = 220 + 160 * np.exp(-t * 4) * np.sin(2 * np.pi * 14 * t) + 120 * t
save("boing", np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.25), 0.6)
# scratch: Plattenkratzer
n = int(0.5 * SR); t = np.arange(n) / SR
mod = np.sin(2 * np.pi * (3 + 6 * t) * t)
s = rng.standard_normal(n); s = lp(s, 3)
save("scratch", s * (0.5 + 0.5 * np.abs(mod)) * np.sin(2 * np.pi * 400 * t * (1 + mod)) * env(n, 0.003), 0.6)
# sizzle/flame
n = int(1.2 * SR); t = np.arange(n) / SR
z = rng.standard_normal(n) - lp(rng.standard_normal(n), 4)
save("sizzle", z * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)) * np.minimum(1, t / 0.05) * np.minimum(1, (t[-1] - t) / 0.3), 0.35)
# ding: Glocke
n = int(1.4 * SR); t = np.arange(n) / SR
d = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in [(1320, 1, 3), (2640, .5, 5), (3960, .25, 8), (1760, .3, 4)])
save("ding", d * env(n, 0.001), 0.5)
# boom (dramatischer Tiefschlag)
n = int(1.0 * SR); t = np.arange(n) / SR
f = 90 * np.exp(-t * 3) + 38
save("boom", (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.2 * lp(rng.standard_normal(n), 40)) * env(n, 0.002, 0.35), 0.9)
# sob: weinerlicher Pitch-Bogen (wah-wah)
n = int(1.4 * SR); t = np.arange(n) / SR
f = 330 * (1 - 0.25 * t / t[-1]) * (1 + 0.04 * np.sin(2 * np.pi * 6 * t))
saw = sum(np.sin(2 * np.pi * k * np.cumsum(f) / SR) / k for k in range(1, 7))
save("wahwah", lp(saw, 8) * (0.5 + 0.5 * np.abs(np.sin(np.pi * 3.4 * t))) * np.minimum(1, (t[-1] - t) / 0.2), 0.45)
# confetti/pling-arpeggio
n = int(0.9 * SR); out = np.zeros(n)
for i, f in enumerate([784, 988, 1175, 1568]):
    o = int(i * 0.07 * SR); m = n - o; tt = np.arange(m) / SR
    out[o:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 6)
save("tada", out, 0.45)

# Musikbett: lockerer Pluck-Loop, 120 BPM, 16 s
bpm = 120; beat = 60 / bpm; L = int(16.5 * SR); mus = np.zeros(L)
def pluck(f, dur=0.25):
    m = int(dur * SR); tt = np.arange(m) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 12)
chords = [[262, 330, 392], [220, 262, 330], [175, 220, 262], [196, 247, 294]]
notes = [0, 2, 1, 2, 0, 2, 1, 2]
for bar in range(int(16.5 / (4 * beat)) + 1):
    ch = chords[bar % 4]
    for i, ni in enumerate(notes):
        o = int((bar * 4 * beat + i * beat / 2) * SR)
        p = pluck(ch[ni] * 2)
        if o + len(p) < L: mus[o:o + len(p)] += 0.35 * p
    for b in range(4):  # Bass + leichter Kick
        o = int((bar * 4 + b) * beat * SR)
        m = int(0.3 * SR); tt = np.arange(m) / SR
        bs = np.sin(2 * np.pi * ch[0] / 2 * tt) * np.exp(-tt * 5) * 0.5
        kk = np.sin(2 * np.pi * (60 + 80 * np.exp(-tt * 40)) * tt) * np.exp(-tt * 18) * 0.6
        if o + m < L: mus[o:o + m] += bs + kk
sf.write(f"{OUT}/music.wav", (mus / np.max(np.abs(mus)) * 0.7).astype(np.float32), SR)
print("ok")
