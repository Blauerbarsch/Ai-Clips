"""Erzeugt die Papierstruktur für den Stil „Papierfiguren“ (nahtlose Kachel, reine Rechenarbeit, keine Fremdquelle)."""
import os

import numpy as np
from PIL import Image

N = 512
rng = np.random.default_rng(4)
fy, fx = np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N), indexing="ij")
r = np.hypot(fx, fy) + 1e-6


def noise(power, low, high):
    spec = np.fft.fft2(rng.standard_normal((N, N))) * r ** -power * (r > low) * (r < high)
    n = np.fft.ifft2(spec).real
    return n / n.std()


h = noise(1.7, 0.004, 0.22) + 0.22 * noise(0.4, 0.05, 0.5)
light = (np.roll(h, 1, 1) - h) + (np.roll(h, 1, 0) - h)
light = np.clip(light / light.std(), -3, 3)
a = np.where(light < 0, -light * 21, light * 17)
out = np.zeros((N, N, 4), np.uint8)
out[..., :3] = np.where(light[..., None] < 0, (52, 30, 40), (255, 252, 240))
out[..., 3] = a.clip(0, 255)
path = os.path.join(os.path.dirname(__file__), "..", "public", "paper", "grain.png")
Image.fromarray(out).quantize(48).save(path)
print(os.path.getsize(path) // 1024, "KB")
