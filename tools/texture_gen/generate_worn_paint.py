"""Generates worn_paint (+ _rm, _n) in assets/buildings/textures/: tileable off-white paint
that has sat out in the wasteland for years - mottled and grimy, chipped down to rusty or
bare steel, with rust streaks running down from the chips. Used by the bot's vacuum
(tools/building_gen/buildings/salvage_backpack.py, vacuum_wand.py); tint it with mat()'s
color for other paint colours. Image top = up (streaks run down).

Run: tools/texture_gen/.venv/Scripts/python tools/texture_gen/generate_worn_paint.py
"""
import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "buildings", "textures")
N = 512
SIZE_M = 0.8                       # metres one tile covers
rng = np.random.default_rng(7)


def noise(scale, aniso=(1.0, 1.0)):
    """Tileable band-limited noise in 0..1 (FFT-filtered white noise)."""
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f * aniso[0], f * aniso[1], indexing="ij")
    k = np.sqrt(fx ** 2 + fy ** 2) * N / scale
    amp = np.exp(-k ** 2) * (k > 0)
    n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * amp))
    n = (n - n.mean()) / (n.std() + 1e-9)
    return np.clip(0.5 + n * 0.18, 0, 1)


def blur(a, r):
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f, f, indexing="ij")
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-(fx ** 2 + fy ** 2) * (np.pi * r) ** 2 * 2)))


def lerp(a, b, t):
    return a + (b - a) * t[..., None]


paint = np.array((0.80, 0.78, 0.72))
grime_c = np.array((0.36, 0.32, 0.25))
rust_c = np.array((0.40, 0.20, 0.08))
steel_c = np.array((0.30, 0.29, 0.28))
streak_c = np.array((0.47, 0.30, 0.16))

mottle = noise(6) * 0.6 + noise(20) * 0.4
grime = np.clip((noise(9) * 0.6 + noise(40) * 0.4 - 0.42) * 2.2, 0, 1) ** 1.5
chip_field = noise(16) * 0.6 + noise(55) * 0.4 + noise(4) * 0.25
chips = (chip_field > 0.85).astype(float)
chip_edge = np.clip((chip_field - 0.81) / 0.04, 0, 1) * (1 - chips)
rusty = noise(14) > 0.45

# Rust streaks: run each rusty chip down the image, fading, a little wavy.
src = chips * rusty
streak = np.zeros_like(src)
acc = src.copy()
for i in range(1, 140):
    acc = np.roll(acc, 1, axis=0) * 0.985
    streak = np.maximum(streak, acc)
streak *= noise(60, (0.15, 1.0)) * 1.4
streak = np.clip(blur(streak, 1.5), 0, 1) * (1 - chips)

col = paint * (0.9 + mottle[..., None] * 0.2)
col = lerp(col, grime_c, grime * 0.55)
col = lerp(col, streak_c, np.clip(streak, 0, 1) * 0.45)
col = lerp(col, col * 0.7, chip_edge * 0.6)
bare = np.where(rusty[..., None], rust_c * (0.8 + noise(70)[..., None] * 0.4), steel_c)
col = lerp(col, bare, chips)
col = np.clip(col, 0, 1)

rough = np.clip(0.5 + grime * 0.25 + streak * 0.2 + chips * np.where(rusty, 0.38, -0.1), 0, 1)
metal = chips * np.where(rusty, 0.1, 0.8)
height = -chips * 0.6 - chip_edge * 0.2 + mottle * 0.05
height = blur(height, 1.0)
gy, gx = np.gradient(height)
s = 6.0
nrm = np.stack([-gx * s, gy * s, np.ones_like(gx)], -1)
nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)


def save(name, arr):
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))


save("worn_paint", col)
save("worn_paint_rm", np.stack([np.ones_like(rough), rough, metal], -1))
save("worn_paint_n", nrm * 0.5 + 0.5)

sizes_path = os.path.join(OUT, "sizes.json")
sizes = json.load(open(sizes_path))
if sizes.get("worn_paint") != [SIZE_M, SIZE_M]:
    sizes["worn_paint"] = [SIZE_M, SIZE_M]
    json.dump(sizes, open(sizes_path, "w"), indent=1)
print("wrote worn_paint (+_rm, _n)")
