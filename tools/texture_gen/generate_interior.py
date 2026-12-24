"""Generates the interior textures of the abandoned shops (+ _rm, _n) in
assets/buildings/textures/:
  floor_checker - black and white vinyl tiles (0.3 m), scuffed, stained and cracked,
                  a few tiles missing down to the concrete. One sheet = 2.4 m.
  ceiling_tile  - a suspended ceiling: 0.6 m mineral tiles in a white T-bar grid,
                  with brown water stains. One sheet = 1.2 m (2 x 2 tiles), so tile
                  edges land on multiples of 0.6 m in world space.
Run: tools/texture_gen/.venv/Scripts/python tools/texture_gen/generate_interior.py
"""
import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "buildings", "textures")
N = 512
rng = np.random.default_rng(11)


def noise(scale, aniso=(1.0, 1.0)):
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


def normal_from(height, s):
    gy, gx = np.gradient(height)
    nrm = np.stack([-gx * s, gy * s, np.ones_like(gx)], -1)
    return nrm / np.linalg.norm(nrm, axis=-1, keepdims=True)


def save(name, col, rough, metal, height, s=6.0):
    def w(n, arr):
        Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, n + ".png"))
    w(name, col)
    w(name + "_rm", np.stack([np.ones_like(rough), rough, metal], -1))
    w(name + "_n", normal_from(blur(height, 0.8), s) * 0.5 + 0.5)


yy, xx = np.mgrid[0:N, 0:N]

# ---------------------------------------------------------------- floor_checker
T = N // 8                                   # 8 x 8 tiles of 0.3 m
ti, tj = yy // T, xx // T
checker = ((ti + tj) % 2).astype(float)      # 1 = black tile
lu, lv = (xx % T) / T, (yy % T) / T
grout = ((np.minimum(lu, 1 - lu) < 0.012) | (np.minimum(lv, 1 - lv) < 0.012)).astype(float)
tile_rand = rng.random((8, 8))
shade = tile_rand[ti, tj]
missing = (tile_rand[ti, tj] > 0.93).astype(float)

white = np.array((0.78, 0.76, 0.70))
black = np.array((0.07, 0.07, 0.07))
concrete = np.array((0.42, 0.40, 0.37))
stain_c = np.array((0.30, 0.24, 0.15))
col = lerp(np.broadcast_to(white, (N, N, 3)) * 1.0, np.broadcast_to(black, (N, N, 3)), checker)
col = col * (0.92 + shade[..., None] * 0.12)
grime = np.clip((noise(8) * 0.6 + noise(35) * 0.4 - 0.4) * 2.0, 0, 1)
col = lerp(col, stain_c, grime * 0.55)
scuff = np.clip((noise(90, (1.0, 0.2)) - 0.62) * 5, 0, 1)
col = lerp(col, col * 0.75 + 0.06, scuff * 0.5)
# Cracks: thin dark lines where a ridged noise crosses zero.
crack_n = noise(18) - 0.5
cracks = np.clip(1 - np.abs(crack_n) * 90, 0, 1) * (noise(10) > 0.7)
col = lerp(col, np.array((0.04, 0.035, 0.03)), cracks * 0.85)
col = lerp(col, np.array((0.18, 0.17, 0.16)), grout * 0.8)
conc = concrete * (0.8 + noise(60)[..., None] * 0.4)
col = lerp(col, conc, missing)
rough = np.clip(0.35 + grime * 0.35 + scuff * 0.2 + missing * 0.5 + grout * 0.3, 0, 1)
height = -grout * 0.5 - cracks * 0.6 - missing * 0.8 + noise(80) * 0.05
save("floor_checker", np.clip(col, 0, 1), rough, np.zeros_like(rough), height, 5.0)

# ---------------------------------------------------------------- ceiling_tile
T = N // 2                                   # 2 x 2 tiles of 0.6 m
lu, lv = (xx % T) / T, (yy % T) / T
edge = np.minimum(np.minimum(lu, 1 - lu), np.minimum(lv, 1 - lv))
bar = (edge < 0.016).astype(float)
bevel = np.clip((edge - 0.016) / 0.02, 0, 1)
tile = np.array((0.80, 0.79, 0.74))
col = tile * (0.88 + noise(120)[..., None] * 0.18)    # fissured mineral speckle
pits = (noise(200) > 0.72).astype(float)
col = lerp(col, col * 0.7, pits * 0.6)
col = col * (0.82 + 0.18 * bevel[..., None])
# Water stains: blotches with darker tide-mark rims.
st = noise(5) * 0.7 + noise(16) * 0.3
stain = np.clip((st - 0.63) * 6, 0, 1)
rim = np.clip(1 - np.abs(st - 0.65) * 60, 0, 1)
col = lerp(col, np.array((0.55, 0.44, 0.28)), stain * 0.55)
col = lerp(col, np.array((0.35, 0.25, 0.14)), rim * 0.6)
col = lerp(col, np.array((0.86, 0.86, 0.84)), bar)
rough = np.clip(0.9 - bar * 0.5, 0, 1)
metal = bar * 0.3
height = bevel * 0.5 - pits * 0.1
save("ceiling_tile", np.clip(col, 0, 1), rough, metal, height, 4.0)

sizes_path = os.path.join(OUT, "sizes.json")
sizes = json.load(open(sizes_path))
want = {"floor_checker": [2.4, 2.4], "ceiling_tile": [1.2, 1.2]}
if any(sizes.get(k) != v for k, v in want.items()):
    sizes.update(want)
    json.dump(sizes, open(sizes_path, "w"), indent=1)
print("wrote floor_checker, ceiling_tile")
