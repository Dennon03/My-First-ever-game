"""Generate seamless, Terrain3D-ready post-apocalyptic ground textures.

Output (assets/textures/terrain/):
    <name>_alb_ht.png   RGB = albedo (sRGB),        A = height (mean ~0.5)
    <name>_nrm_rgh.png  RGB = normal (OpenGL, +Y),  A = roughness

All noise is truly periodic (FFT spectral noise + wrapped Worley cells),
so every texture tiles with no seams.

Usage (from this folder):
    python -m venv .venv
    .venv\\Scripts\\python -m pip install -r requirements.txt
    .venv\\Scripts\\python generate_wasteland_textures.py

Tweak the palettes / thresholds in each gen_* function and re-run.
Godot re-imports the PNGs automatically when its window regains focus.
"""
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 1024
OUT = Path(__file__).resolve().parents[2] / "assets" / "textures" / "terrain"

# Pixel coordinate grids in 0..1 (shared by all Worley calls).
_V, _U = np.meshgrid(np.arange(SIZE) / SIZE, np.arange(SIZE) / SIZE, indexing="ij")


# ------------------------------------------------------------------ noise

def spectral(seed, lo, hi, beta=2.0, angle=None, stretch=1.0):
    """Periodic band-limited fBm via FFT. lo/hi = feature counts across the tile.

    angle/stretch make the noise anisotropic (streaks along `angle` radians).
    Returns floats normalised to 0..1.
    """
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(SIZE) * SIZE
    fy, fx = np.meshgrid(f, f, indexing="ij")
    if angle is not None:
        c, s = np.cos(angle), np.sin(angle)
        ax, ay = fx * c + fy * s, -fx * s + fy * c
        fx, fy = ax * stretch, ay
    r = np.sqrt(fx * fx + fy * fy)
    amp = np.where((r >= lo) & (r <= hi), 1.0 / np.maximum(r, 1e-6) ** (beta / 2), 0.0)
    phase = np.exp(2j * np.pi * rng.random((SIZE, SIZE)))
    n = np.real(np.fft.ifft2(amp * phase))
    return _norm(n)


def worley(seed, cells, warp=None, warp_amt=0.0):
    """Periodic Worley noise on a cells x cells grid.

    Returns (f1, f2, cell_id_rand) with distances in cell units.
    warp: optional (wu, wv) arrays in 0..1 to domain-warp the lookup.
    """
    rng = np.random.default_rng(seed)
    pts = rng.random((cells, cells, 2))
    rnd = rng.random((cells, cells))
    u, v = _U, _V
    if warp is not None:
        u = u + (warp[0] - 0.5) * warp_amt
        v = v + (warp[1] - 0.5) * warp_amt
    gu, gv = u * cells, v * cells
    cu, cv = np.floor(gu).astype(int), np.floor(gv).astype(int)
    f1 = np.full(gu.shape, 9.0)
    f2 = np.full(gu.shape, 9.0)
    ids = np.zeros(gu.shape)
    for dv in (-1, 0, 1):
        for du in (-1, 0, 1):
            nu, nv = cu + du, cv + dv
            wu, wv = nu % cells, nv % cells
            px = nu + pts[wv, wu, 0]
            py = nv + pts[wv, wu, 1]
            d = np.sqrt((px - gu) ** 2 + (py - gv) ** 2)
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            ids = np.where(closer, rnd[wv, wu], ids)
            f1 = np.where(closer, d, f1)
    return f1, f2, ids


def _norm(a):
    a = a - a.min()
    return a / max(a.max(), 1e-9)


def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def col(rgb):
    return np.array(rgb, dtype=np.float64)


def mix(a, b, t):
    """Lerp colour arrays a->b by mask t (H,W)."""
    t = t[..., None] if np.ndim(t) == 2 else t
    return a + (b - a) * t


# ------------------------------------------------------------------ output

def write(name, albedo, height, rough, normal_strength, ao=None, center=True):
    if center:
        height = height - height.mean() + 0.5
    height = np.clip(height, 0, 1)

    # Normal from height with wrap-around (seamless). OpenGL: +Y = up the image.
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 * normal_strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 * normal_strength
    n = np.stack([-dx, dy, np.ones_like(height)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if ao is not None:  # Terrain3D reads AO from normal-vector length.
        n *= (np.sqrt(np.clip(ao, 0, 1)) * 0.5 + 0.5)[..., None]

    alb = np.dstack([np.clip(albedo, 0, 1), height])
    nrm = np.dstack([n * 0.5 + 0.5, np.clip(rough, 0, 1)])
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((alb * 255 + 0.5).astype(np.uint8), "RGBA").save(OUT / f"{name}_alb_ht.png")
    Image.fromarray((nrm * 255 + 0.5).astype(np.uint8), "RGBA").save(OUT / f"{name}_nrm_rgh.png")
    print("wrote", name)


def cavity_ao(height, radius_lo=8, radius_hi=128):
    """Cheap AO: darker where pixels sit below their blurred neighbourhood."""
    f = np.fft.fft2(height)
    fr = np.fft.fftfreq(SIZE) * SIZE
    fy, fx = np.meshgrid(fr, fr, indexing="ij")
    r = np.sqrt(fx * fx + fy * fy)
    blur = np.real(np.fft.ifft2(f * (r < radius_lo)))
    return np.clip(1.0 - np.maximum(blur - height, 0) * 4.0, 0, 1)


# ------------------------------------------------------------------ grass

def gen_irradiated_grass():
    """Sickly, patchy, half-dead grass. Dense blades in many directions, yellowed
    and dried-out patches and rare mutated neon clumps."""
    rng = np.random.default_rng(100)

    # Blades: many anisotropic high-frequency layers at random angles, max-combined.
    blades = np.zeros((SIZE, SIZE))
    for k in range(6):
        layer = spectral(110 + k, 90, 260, beta=1.0, angle=rng.uniform(0, np.pi), stretch=5.0)
        blades = np.maximum(blades, layer)
    blades = ss(0.35, 0.95, blades)

    clumps = 1.0 - ss(0.0, 0.9, worley(120, 22)[0])          # grass tufts
    health = spectral(130, 2, 10, beta=2.5)                   # alive vs dying areas
    dryness = spectral(131, 6, 40, beta=2.0)
    mf1, _, mid = worley(160, 14)

    sick = col([0.35, 0.38, 0.10])
    olive = col([0.40, 0.40, 0.14])
    dead = col([0.52, 0.45, 0.22])
    dirt = col([0.22, 0.18, 0.13])
    toxic = col([0.50, 0.80, 0.05])

    g = mix(sick, olive, ss(0.3, 0.7, dryness))
    g = mix(g, dead, ss(0.32, 0.62, health) * 0.9)
    blade_h = blades * 0.75 + clumps * 0.25
    # Gaps between blades show dark soil.
    alb = mix(dirt, g * (0.75 + 0.45 * blades[..., None]), ss(0.05, 0.45, blade_h))
    height = blade_h * 0.8 + 0.1
    rough = np.full((SIZE, SIZE), 0.86) + (1 - blades) * 0.08

    # Rare mutated clumps (about 1 in 12 cells), glowing neon green.
    m = (mid > 0.92) * (1.0 - ss(0.05, 0.45, mf1)) * ss(0.2, 0.6, blades)
    alb = mix(alb, toxic * (0.75 + 0.4 * blades[..., None]), m * 0.9)
    rough -= m * 0.25
    height += m * 0.1

    write("irradiated_grass", alb, height, rough, normal_strength=10.0, ao=cavity_ao(height))


# ------------------------------------------------------------------ dirt

def gen_scorched_dirt():
    """Blast-baked soil: ashy brown, cracked into plates, rust oxidation, scattered
    pebbles, and rare green trinitite (radioactive blast glass)."""
    base = spectral(200, 2, 40, beta=2.2)
    grain = spectral(201, 120, 450, beta=0.6)
    rust = spectral(202, 4, 24, beta=2.2)
    warp = (spectral(203, 2, 10), spectral(204, 2, 10))

    # Crack plates: warped Worley edges (f2 - f1 small = on an edge).
    f1, f2, _ = worley(210, 9, warp, 0.05)
    big_crack = 1 - ss(0.0, 0.06, f2 - f1)
    f1b, f2b, _ = worley(211, 26, warp, 0.03)
    fine_crack = (1 - ss(0.0, 0.05, f2b - f1b)) * 0.55
    crack = np.maximum(big_crack, fine_crack)

    # Pebbles: small dense Worley cells, only some cells get a stone.
    pf1, _, pid = worley(220, 84)  # more, smaller cells -> more, smaller pebbles
    pf1 = pf1 + (spectral(221, 120, 420, beta=1.0) - 0.5) * 0.2  # irregular shapes
    peb = (1 - ss(0.18, 0.26, pf1)) * (pid > 0.5)
    peb_shadow = (1 - ss(0.22, 0.34, pf1)) * (pid > 0.5) * (1 - peb)
    glass = peb * (pid > 0.992)
    stone = peb - glass

    soil = col([0.32, 0.27, 0.22])
    dry = col([0.45, 0.40, 0.34])
    rust_c = col([0.47, 0.28, 0.14])
    char = col([0.16, 0.13, 0.10])
    stone_c = col([0.42, 0.40, 0.38])
    glass_c = col([0.20, 0.50, 0.15])

    alb = mix(soil, dry, ss(0.3, 0.75, base))
    alb = mix(alb, rust_c, ss(0.6, 0.8, rust) * 0.5)
    alb = alb * (0.82 + 0.3 * grain[..., None])
    height = 0.35 + base * 0.25 + grain * 0.08
    rough = np.full((SIZE, SIZE), 0.92)

    # Plates curl up slightly at their edges near cracks.
    height += ss(0.04, 0.12, f2 - f1) * 0.06
    alb = mix(alb, char, crack * 0.6)
    height -= crack * 0.35

    alb = alb * (1 - peb_shadow[..., None] * 0.45)
    stone_var = mix(stone_c, rust_c * 0.8, ss(0.55, 0.75, pid * 7.3 % 1.0))
    alb = mix(alb, stone_var * (0.55 + 0.7 * grain[..., None]), stone)
    alb = mix(alb, glass_c * (0.8 + 0.4 * grain[..., None]), glass)
    height += peb * 0.22
    rough = rough - stone * 0.15 - glass * 0.72

    write("scorched_dirt", alb, height, rough, normal_strength=12.0, ao=cavity_ao(height))


# ------------------------------------------------------------------ sludge

def gen_toxic_sludge():
    """Toxic shallows / shoreline goo: murky green-brown glossy liquid, oily
    swirls, yellow scum rafts. Heights stay low so neighbours win height blends."""
    warp = (spectral(300, 2, 8), spectral(301, 2, 8))
    swirl = spectral(302, 2, 14, beta=2.5)
    ripple = spectral(303, 12, 60, beta=1.5)
    sf1, sf2, _ = worley(310, 12, warp, 0.15)
    scum = ss(0.55, 0.85, spectral(311, 6, 30)) * (1 - ss(0.0, 0.1, sf2 - sf1) * 0.6)
    fine = spectral(312, 150, 400, beta=0.5)
    sheen = spectral(313, 3, 16, beta=2.0)

    deep = col([0.06, 0.09, 0.04])
    murk = col([0.16, 0.22, 0.05])
    scum_c = col([0.42, 0.43, 0.15])
    oil = col([0.20, 0.14, 0.20])

    alb = mix(deep, murk, ss(0.25, 0.75, swirl))
    alb = mix(alb, oil, ss(0.72, 0.85, sheen) * 0.35)  # faint oily film
    alb = mix(alb, scum_c * (0.8 + 0.4 * fine[..., None]), scum)
    height = 0.38 + ripple * 0.06 + scum * 0.12
    rough = 0.08 + scum * 0.55

    write("toxic_sludge", alb, height, rough, normal_strength=4.0, center=False)


# ------------------------------------------------------------------ asphalt

def gen_broken_asphalt():
    """Bombed-out, irradiated asphalt: sun-bleached tarmac with exposed
    aggregate, alligator cracking, long fractures, potholes pooled with toxic
    sludge, sickly weeds pushing up through the cracks and faded paint flecks."""
    warp = (spectral(400, 2, 10), spectral(401, 2, 10))
    wear = spectral(402, 2, 12, beta=2.4)                  # bleached vs fresh areas
    grain = spectral(403, 200, 500, beta=0.3)
    af1, _, aid = worley(404, 150)                          # aggregate stones
    stones = (1 - ss(0.22, 0.36, af1)) * (aid > 0.62)

    # Cracks: long fractures + alligator blocks in fatigued zones.
    f1, f2, _ = worley(410, 5, warp, 0.05)
    long_crack = (1 - ss(0.0, 0.018, f2 - f1)) * 0.8
    g1, g2, _ = worley(411, 18, warp, 0.06)
    fatigue = ss(0.3, 0.55, spectral(412, 2, 8, beta=2.5))
    gator = (1 - ss(0.0, 0.08, g2 - g1)) * fatigue
    h1, h2, _ = worley(413, 42, warp, 0.03)
    hair = (1 - ss(0.0, 0.06, h2 - h1)) * 0.7 * ss(0.3, 0.6, fatigue + wear * 0.3)
    crack = np.clip(np.maximum(np.maximum(long_crack, gator), hair), 0, 1)
    crack_wide = 1 - ss(0.0, 0.025, np.minimum(f2 - f1, (g2 - g1) + (1 - fatigue)))

    # Potholes: a few irregular blasted-out holes.
    pf1, _, pid = worley(420, 4, warp, 0.25)
    pf1 = pf1 + (spectral(421, 12, 50) - 0.5) * 0.12
    hole_rim = (pid > 0.5) * 1.0
    pothole = (1 - ss(0.18, 0.24, pf1)) * hole_rim
    lip = ss(0.30, 0.24, pf1) * (1 - pothole) * hole_rim
    puddle = (1 - ss(0.0, 0.13, pf1)) * hole_rim

    weeds_n = spectral(430, 60, 220, beta=1.0)
    paint_n = spectral(450, 8, 60, beta=1.6)

    tar = col([0.11, 0.11, 0.115])
    bleached = col([0.30, 0.29, 0.27])
    stone_c = col([0.42, 0.40, 0.37])
    dirt = col([0.06, 0.05, 0.04])
    gravel = col([0.33, 0.31, 0.28])
    weed = col([0.38, 0.40, 0.10])
    toxic = col([0.30, 0.62, 0.06])
    sludge = col([0.07, 0.11, 0.04])
    paint = col([0.62, 0.52, 0.18])

    alb = mix(tar, bleached, ss(-0.1, 0.8, wear) * 0.85)
    alb = alb * (0.85 + 0.25 * grain[..., None])
    alb = mix(alb, stone_c * (0.8 + 0.4 * grain[..., None]), stones * (0.2 + 0.35 * ss(0.2, 0.8, wear)))
    height = 0.55 + stones * 0.06 + grain * 0.03
    rough = 0.82 + grain * 0.08

    # Faded paint flecks (remnants of old markings, broken up).
    flecks = ss(0.84, 0.88, paint_n) * (1 - crack) * ss(0.3, 0.6, grain)
    alb = mix(alb, paint * (0.7 + 0.3 * wear[..., None]), flecks * 0.7)
    rough -= flecks * 0.15

    # Cracks filled with dirt; weeds and green toxic seep in the wider ones.
    alb = mix(alb, dirt, crack * 0.95)
    height -= crack * 0.3
    # Broken edges: slightly lighter, raised slab edges right beside cracks.
    edge = ss(0.0, 0.5, crack) * (1 - ss(0.5, 1.0, crack))
    alb = alb * (1 + edge[..., None] * 0.25)
    height += edge * 0.04
    weeds = crack_wide * ss(0.55, 0.75, weeds_n)
    alb = mix(alb, weed * (0.7 + 0.5 * grain[..., None]), weeds * 0.85)
    height += weeds * 0.15
    seep = crack * ss(0.8, 0.9, weeds_n) * (1 - weeds)
    alb = mix(alb, toxic, seep * 0.7)
    rough -= seep * 0.4

    # Potholes: broken lip, gravel bowl, sludge puddle in the bottom.
    alb = alb * (1 - lip[..., None] * 0.25)
    height += lip * 0.05
    alb = mix(alb, gravel * (0.7 + 0.5 * grain[..., None]), pothole)
    height = height * (1 - pothole) + (0.2 + grain * 0.08) * pothole
    alb = mix(alb, sludge, puddle * 0.95)
    height = height * (1 - puddle) + 0.12 * puddle
    rough = rough * (1 - puddle) + 0.08 * puddle

    write("broken_asphalt", alb, height, rough, normal_strength=10.0, ao=cavity_ao(height))


# ------------------------------------------------------------------ concrete

def gen_city_concrete():
    """Weathered concrete as one continuous pour (no joints): trowel mottling, fine
    aggregate, long cracks with chipped edges and patches of hairline crazing."""
    chip = spectral(501, 30, 160, beta=1.4)
    grain = spectral(502, 200, 500, beta=0.2)
    mottle = spectral(503, 2, 40, beta=2.2)
    af1, _, aid = worley(504, 170)
    specks = (1 - ss(0.15, 0.3, af1)) * (aid > 0.7)
    warp = (spectral(505, 3, 40, beta=3.2), spectral(506, 3, 40, beta=3.2))
    f1, f2, _ = worley(507, 4, warp, 0.10)
    run = ss(0.36, 0.5, spectral(509, 2, 6, beta=2.0))          # cracks fade in and out
    crack = (1 - ss(0.0, 0.016, f2 - f1)) * run
    chipped = (1 - ss(0.0, 0.05, f2 - f1 + (chip - 0.5) * 0.07)) * run * (1 - crack)
    g1, g2, _ = worley(508, 16, warp, 0.04)
    hair = (1 - ss(0.0, 0.03, g2 - g1)) * ss(0.56, 0.72, spectral(510, 2, 8, beta=2.2))

    alb = mix(col([0.42, 0.41, 0.385]), col([0.54, 0.53, 0.50]), mottle)
    alb = alb * (0.90 + 0.18 * grain[..., None])
    alb = mix(alb, col([0.36, 0.35, 0.33]), specks * 0.45)
    alb = mix(alb, col([0.36, 0.35, 0.32]), chipped * 0.5)
    alb = mix(alb, col([0.15, 0.145, 0.13]), np.maximum(crack * 0.85, hair * 0.5))
    height = 0.55 + grain * 0.03 + mottle * 0.03 - chipped * 0.04 - crack * 0.14 - hair * 0.05
    rough = 0.82 + grain * 0.08
    write("city_concrete", alb, height, rough, normal_strength=7.0, ao=cavity_ao(height))


if __name__ == "__main__":
    gen_irradiated_grass()
    gen_scorched_dirt()
    gen_toxic_sludge()
    gen_broken_asphalt()
    gen_city_concrete()
    print("Textures written to", OUT)
