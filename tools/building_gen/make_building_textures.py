"""Shared building textures and store signs for the city (seamless where they tile).

Output: assets/buildings/textures/
    <name>.png     albedo (sRGB)
    <name>_n.png   normal map (OpenGL, +Y up), only for textures with relief
    <name>_rm.png  G = roughness, B = metallic (glTF layout), only where they vary
and assets/buildings/textures/signs/<name>.png.

Every facade texture has a known size in metres (SIZES below, also written to
sizes.json) so the Blender kit can map windows onto whole floors and bays.
Facade sheets hold 2 bays x 2 floors, each window a little different.

Run from the project folder:
    tools/texture_gen/.venv/Scripts/python tools/building_gen/make_building_textures.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "buildings" / "textures"
PPM = 96                    # pixels per metre on facade sheets
SIZES = {}                  # name -> [width m, height m]


# ------------------------------------------------------------------ helpers

def noise(shape, seed, lo, hi, beta=2.0, stretch=(1.0, 1.0)):
    """Periodic band-limited noise in 0..1. lo/hi = features across the tile.
    stretch=(sy, sx) > 1 squashes features along that axis (streaks)."""
    h, w = shape
    r = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None] * h * stretch[0]
    fx = np.fft.fftfreq(w)[None, :] * w * stretch[1]
    rad = np.hypot(fx, fy)
    amp = np.where((rad >= lo) & (rad <= hi), 1 / np.maximum(rad, 1e-6) ** (beta / 2), 0)
    n = np.real(np.fft.ifft2(amp * np.exp(2j * np.pi * r.random((h, w)))))
    return (n - n.min()) / (np.ptp(n) + 1e-9)


def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def col(*c):
    return np.array(c, float) / 255


def grid(w_m, h_m, ppm=PPM):
    """Pixel grid in metres: x left->right, y bottom->top (image row 0 is the top)."""
    w, h = round(w_m * ppm), round(h_m * ppm)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    return x / ppm, (h - 1 - y) / ppm, (h, w)


def normal_from_height(ht, strength):
    gy, gx = np.gradient(ht)
    n = np.dstack([-gx * strength, gy * strength, np.ones_like(ht)])   # +Y up (OpenGL)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def write_png(img, path):
    """Write only when the bytes change. Rewriting many images in a burst can trip
    anti-ransomware tools (they suspend the process), and unchanged files keep Godot
    from re-importing them."""
    import io
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    data = buf.getvalue()
    path = Path(path)
    if path.exists() and path.read_bytes() == data:
        return
    path.write_bytes(data)


def save(name, albedo, height=None, strength=6.0, rough=None, metal=None, size=None):
    OUT.mkdir(parents=True, exist_ok=True)
    write_png(Image.fromarray((np.clip(albedo, 0, 1) * 255).astype(np.uint8)), OUT / f"{name}.png")
    if height is not None:
        n = normal_from_height(height, strength)
        write_png(Image.fromarray((n * 255).astype(np.uint8)), OUT / f"{name}_n.png")
    if rough is not None:
        rm = np.dstack([np.ones_like(rough), rough, metal if metal is not None else np.zeros_like(rough)])
        write_png(Image.fromarray((np.clip(rm, 0, 1) * 255).astype(np.uint8)), OUT / f"{name}_rm.png")
    if size:
        SIZES[name] = list(size)
    print("wrote", name)


def grime(shape, seed, amount=0.25):
    """Vertical rain streaks and blotches, 0 = clean .. 1 = dirty."""
    streak = noise(shape, seed, 2, 40, 1.4, stretch=(0.08, 1.0))
    blot = noise(shape, seed + 1, 2, 14, 2.0)
    return np.clip((ss(0.45, 0.85, streak) * 0.7 + ss(0.55, 0.9, blot) * 0.5) * amount * 2, 0, 1)


# ------------------------------------------------------------------ wall surfaces

def brick(x, y, shape, seed, base, mortar, w_m, h_m, var=0.10):
    courses = max(round(h_m / 0.077), 1)
    ch = h_m / courses
    per_row = max(round(w_m / 0.215), 1)
    bl = w_m / per_row
    course = np.floor(y / ch)
    xo = x + (course % 2) * bl / 2
    bx = np.floor(xo / bl) % per_row
    fx, fy = (xo % bl) / bl, (y % ch) / ch
    joint = np.minimum(np.minimum(fx, 1 - fx) * bl, np.minimum(fy, 1 - fy) * ch)
    is_mortar = joint < 0.006
    rng = np.random.default_rng(seed)
    table = rng.normal(0, 1, (courses + 1, per_row + 1))
    tone = table[course.astype(int) % courses, bx.astype(int)]
    fine = noise(shape, seed + 2, 20, 200, 1.0)
    alb = base[None, None] * (1 + var * tone[..., None] + (fine[..., None] - 0.5) * 0.25)
    alb = np.where(is_mortar[..., None], mortar[None, None] * (0.85 + fine[..., None] * 0.3), alb)
    ht = np.where(is_mortar, 0.0, 0.6 + fine * 0.3) - ss(0.012, 0.0, joint) * 0.3
    return alb, ht


def concrete(x, y, shape, seed, base, w_m, h_m, panel=(1.2, 2.4), ties=True):
    fine = noise(shape, seed, 30, 300, 1.0)
    mid = noise(shape, seed + 1, 2, 20, 2.0)
    alb = base[None, None] * (0.86 + fine[..., None] * 0.12 + mid[..., None] * 0.14)
    ht = fine * 0.3 + mid * 0.2
    if panel:
        pw = w_m / max(round(w_m / panel[0]), 1)
        ph = h_m / max(round(h_m / panel[1]), 1)
        dx = np.minimum(x % pw, pw - x % pw)
        dy = np.minimum(y % ph, ph - y % ph)
        seam = np.minimum(dx, dy) < 0.012
        alb = np.where(seam[..., None], alb * 0.7, alb)
        ht = np.where(seam, ht - 0.4, ht)
        if ties:
            tx = np.abs((x % pw) - pw / 2) % (pw / 2)
            hole = np.hypot(np.minimum(tx, pw / 2 - tx), (y % (ph / 3)) - ph / 6) < 0.018
            alb = np.where(hole[..., None], alb * 0.55, alb)
            ht = np.where(hole, ht - 0.5, ht)
    return alb, ht


def stucco(x, y, shape, seed, base):
    fine = noise(shape, seed, 60, 400, 0.6)
    mid = noise(shape, seed + 1, 4, 30, 1.8)
    alb = base[None, None] * (0.9 + fine[..., None] * 0.08 + mid[..., None] * 0.1)
    return alb, fine * 0.7 + mid * 0.3


# ------------------------------------------------------------------ windows

GLASS = col(52, 66, 72)


def glass(x, y, shape, x0, y0, x1, y1, style, seed):
    """Glass colour inside a window rect: sky reflection, blinds, broken or boarded."""
    t = np.clip((y - y0) / max(y1 - y0, 1e-6), 0, 1)
    refl = noise(shape, seed, 1, 6, 2.0, stretch=(0.3, 1.0))
    g = GLASS[None, None] * (0.75 + 0.6 * t[..., None] ** 2) + (refl[..., None] - 0.5) * 0.08
    if style == "blinds":
        drop = y0 + (y1 - y0) * 0.45
        slat = (np.sin(y * 2 * np.pi / 0.03) > 0.6)
        b = col(196, 186, 160) * (0.85 + 0.15 * slat[..., None])
        g = np.where((y > drop)[..., None], b, g)
    elif style == "broken":
        rng = np.random.default_rng(seed)
        cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        ang = np.arctan2(y - cy, x - cx)
        r = np.hypot(x - cx, y - cy) * (1 + 0.5 * np.sin(ang * 7 + seed))
        hole = r < (x1 - x0) * 0.3
        g = np.where(hole[..., None], col(14, 14, 14), g)
        crack = np.abs(np.sin(ang * 5 + seed)) < 0.04
        g = np.where((crack & ~hole)[..., None], g + 0.25, g)
    elif style == "boarded":
        board = np.floor((y - y0) / 0.22)
        tone = 0.85 + 0.15 * np.sin(board * 3.7 + seed)
        wood = col(124, 94, 62) * tone[..., None] * (0.85 + 0.3 * noise(shape, seed + 3, 30, 200, 1.0, (1, 0.1))[..., None])
        gap = ((y - y0) % 0.22) < 0.012
        g = np.where(gap[..., None], col(30, 24, 18), wood)
    elif style == "dark":
        g = g * 0.55
    return g


def punched_windows(alb, ht, rough, x, y, shape, bay_w, floor_h, win, frame, seed,
                    styles=("clear", "blinds", "dark", "broken"), sill=None, mullion=True):
    """Draw one window per bay on a 2x2 sheet. win = (x0, y0, x1, y1) inside a bay."""
    for k, (bx, fy) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]):
        x0, y0 = bx * bay_w + win[0], fy * floor_h + win[1]
        x1, y1 = bx * bay_w + win[2], fy * floor_h + win[3]
        fw = 0.06
        outer = (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
        inner = (x >= x0 + fw) & (x <= x1 - fw) & (y >= y0 + fw) & (y <= y1 - fw)
        g = glass(x, y, shape, x0, y0, x1, y1, styles[k % len(styles)], seed + k * 11)
        alb[:] = np.where(outer[..., None], frame[None, None], alb)
        alb[:] = np.where(inner[..., None], g, alb)
        if mullion and styles[k % len(styles)] in ("clear", "dark", "blinds"):
            mx = (np.abs(x - (x0 + x1) / 2) < 0.025) & inner
            my = (np.abs(y - (y0 + (y1 - y0) * 0.62)) < 0.025) & inner
            alb[:] = np.where((mx | my)[..., None], frame[None, None], alb)
        ht[:] = np.where(outer, 0.15, ht)
        ht[:] = np.where(inner, -0.4, ht)
        rough[:] = np.where(inner, 0.08 if styles[k % len(styles)] not in ("boarded",) else 0.85, rough)
        if sill is not None:
            s = (x >= x0 - 0.06) & (x <= x1 + 0.06) & (y >= y0 - 0.1) & (y < y0)
            alb[:] = np.where(s[..., None], sill[None, None] * (0.9 + 0.1 * noise(shape, seed + 7, 20, 100)[..., None]), alb)
            ht[:] = np.where(s, 0.9, ht)


def facade(name, w_m, h_m, wall, win, frame, seed, styles=None, sill=None, mullion=True, grime_amt=0.25):
    """2 bays x 2 floors sheet. wall(x, y, shape) -> (albedo, height)."""
    x, y, shape = grid(w_m * 2, h_m * 2)
    alb, ht = wall(x, y, shape)
    rough = np.full(shape, 0.85)
    punched_windows(alb, ht, rough, x, y, shape, w_m, h_m, win, frame, seed,
                    styles or ("clear", "blinds", "dark", "broken"), sill, mullion)
    alb *= (1 - grime(shape, seed + 50, grime_amt)[..., None] * 0.45)
    save(name, alb, ht, 5.0, rough, None, (w_m * 2, h_m * 2))


# ------------------------------------------------------------------ sheets

def walls():
    for name, base, mortar, seed in [("brick_red", col(140, 68, 52), col(176, 168, 152), 1),
                                     ("brick_tan", col(186, 156, 112), col(196, 190, 176), 2),
                                     ("brick_brown", col(102, 66, 50), col(150, 142, 128), 3)]:
        x, y, shape = grid(2, 2, 256)
        alb, ht = brick(x, y, shape, seed, base, mortar, 2, 2)
        alb *= 1 - grime(shape, seed + 9, 0.2)[..., None] * 0.4
        save(name, alb, ht, 4.0, None, None, (2, 2))
    x, y, shape = grid(4.8, 4.8, 128)
    alb, ht = concrete(x, y, shape, 4, col(168, 164, 156), 4.8, 4.8)
    alb *= 1 - grime(shape, 13, 0.3)[..., None] * 0.4
    save("concrete", alb, ht, 3.0, None, None, (4.8, 4.8))
    x, y, shape = grid(4, 4, 128)
    alb, ht = concrete(x, y, shape, 5, col(150, 148, 142), 4, 4, panel=None)
    save("concrete_plain", alb, ht, 2.0, None, None, (4, 4))
    for name, base, seed in [("stucco_beige", col(206, 190, 160), 6), ("stucco_white", col(214, 210, 198), 7),
                             ("stucco_sage", col(150, 160, 130), 8)]:
        x, y, shape = grid(3, 3, 170)
        alb, ht = stucco(x, y, shape, seed, base)
        alb *= 1 - grime(shape, seed + 20, 0.3)[..., None] * 0.45
        save(name, alb, ht, 2.5, None, None, (3, 3))

    # Corrugated metal siding, painted, with rust bleeding down from the top and fasteners.
    x, y, shape = grid(2, 2, 256)
    rib = 0.5 + 0.5 * np.cos(x * 2 * np.pi / 0.2)
    ht = rib ** 3
    rust = ss(0.55, 0.85, noise(shape, 30, 2, 30, 1.5, (0.15, 1.0))) * (0.4 + 0.6 * noise(shape, 31, 6, 40))
    paint = col(196, 196, 190) * (0.92 + 0.08 * rib[..., None])
    alb = paint * (1 - rust[..., None]) + col(120, 62, 30) * rust[..., None]
    rough = 0.45 + rust * 0.5
    save("metal_siding", alb, ht, 8.0, rough, (1 - rust) * 0.6, (2, 2))

    # Neutral painted metal (tinted per material in Blender).
    x, y, shape = grid(2, 2, 128)
    n = noise(shape, 32, 4, 60)
    scuff = ss(0.7, 0.9, noise(shape, 33, 10, 120, 1.2))
    alb = np.dstack([0.85 + 0.1 * n - 0.25 * scuff] * 3)
    save("painted_metal", alb, n * 0.2, 1.0, 0.45 + scuff * 0.4, 0.5 - scuff * 0.4, (2, 2))

    # Flat roof: grey membrane in strips with seams, patches and grit.
    x, y, shape = grid(6, 6, 85)
    seam = (x % 1.0) < 0.03
    grit = noise(shape, 40, 60, 260, 0.8)
    patch = ss(0.6, 0.75, noise(shape, 41, 1, 5))
    alb = np.dstack([0.46 + grit * 0.1 - patch * 0.05] * 3) * col(255, 250, 240)
    alb = np.where(seam[..., None], alb * 0.8, alb)
    save("roof", alb, grit * 0.5 + seam * 0.3, 2.0, None, None, (6, 6))

    # Gravel ballast roof.
    x, y, shape = grid(3, 3, 170)
    g = noise(shape, 42, 80, 400, 0.4)
    alb = col(150, 140, 125)[None, None] * (0.6 + 0.6 * g[..., None])
    save("roof_gravel", alb, g, 4.0, None, None, (3, 3))

    # Asphalt shingles for pitched roofs.
    x, y, shape = grid(2, 2, 256)
    row = np.floor(y / 0.14)
    tab = np.floor((x + (row % 2) * 0.17) / 0.34)
    rng = np.random.default_rng(43)
    tone = rng.normal(0, 1, (40, 40))[row.astype(int) % 40, tab.astype(int) % 40]
    edge = (y % 0.14) < 0.012
    g = noise(shape, 44, 60, 300, 0.6)
    alb = col(70, 62, 58)[None, None] * (1 + 0.12 * tone[..., None] + 0.2 * (g[..., None] - 0.5))
    alb = np.where(edge[..., None], alb * 0.6, alb)
    save("shingles", alb, g * 0.4 + (y % 0.14) / 0.14 * 0.5, 4.0, None, None, (2, 2))


def facades():
    brick_wall = lambda base, mortar, seed: (lambda x, y, s: brick(x, y, s, seed, base, mortar, 6, 7))
    facade("brick_red_win", 3.0, 3.5, brick_wall(col(140, 68, 52), col(176, 168, 152), 101),
           (0.75, 0.9, 2.25, 2.85), col(210, 206, 196), 102, sill=col(186, 180, 168))
    facade("brick_tan_win", 3.0, 3.5, brick_wall(col(186, 156, 112), col(196, 190, 176), 103),
           (0.6, 0.85, 2.4, 2.9), col(60, 62, 64), 104, sill=col(200, 196, 186))
    facade("brick_brown_win", 3.0, 3.5, brick_wall(col(102, 66, 50), col(150, 142, 128), 105),
           (0.7, 0.9, 2.3, 2.95), col(220, 216, 204), 106, styles=("boarded", "clear", "blinds", "dark"),
           sill=col(186, 180, 168))
    facade("stucco_win", 3.0, 3.0, lambda x, y, s: stucco(x, y, s, 107, col(206, 190, 160)),
           (0.8, 0.9, 2.2, 2.4), col(232, 230, 222), 108, styles=("blinds", "clear", "broken", "blinds"))
    facade("stucco_white_win", 3.0, 3.0, lambda x, y, s: stucco(x, y, s, 109, col(214, 210, 198)),
           (0.7, 0.8, 2.3, 2.4), col(90, 92, 96), 110, styles=("clear", "blinds", "dark", "boarded"))
    facade("concrete_win", 3.0, 3.6, lambda x, y, s: concrete(x, y, s, 111, col(176, 172, 164), 6, 7.2, (1.5, 1.8)),
           (0.5, 1.0, 2.5, 3.0), col(70, 72, 76), 112, mullion=True)
    # Ribbon windows: a continuous glass band on every floor.
    facade("concrete_ribbon", 3.0, 3.6, lambda x, y, s: concrete(x, y, s, 113, col(190, 186, 176), 6, 7.2, (3.0, 3.6), ties=False),
           (0.0, 1.1, 3.0, 3.1), col(56, 58, 62), 114, styles=("clear", "dark", "blinds", "clear"))

    # Glass curtain wall: 1.5 m modules, 3.6 m floors, opaque spandrel at each slab.
    x, y, shape = grid(6, 7.2)
    fy = y % 3.6
    fx = x % 1.5
    alb = np.zeros(shape + (3,))
    g = glass(x, y % 3.6, shape, 0, 0, 6, 3.6, "clear", 120)
    tint = np.floor(x / 1.5) + np.floor(y / 3.6) * 4
    g = g * (0.9 + 0.1 * np.sin(tint * 2.3))[..., None] * col(230, 255, 255)
    spandrel = fy < 0.95
    alb[:] = np.where(spandrel[..., None], col(46, 58, 62) * 1.1, g)
    broken = (np.floor(x / 1.5) == 2) & (np.floor(y / 3.6) == 1) & ~spandrel
    alb[:] = np.where(broken[..., None], col(16, 16, 16), alb)
    frame = (np.minimum(fx, 1.5 - fx) < 0.035) | (np.abs(fy - 0.95) < 0.035) | (fy > 3.6 - 0.035)
    alb[:] = np.where(frame[..., None], col(130, 136, 140), alb)
    ht = np.where(frame, 0.8, 0.0)
    rough = np.where(frame, 0.4, np.where(spandrel, 0.3, 0.06))
    metal = np.where(frame, 0.8, 0.0)
    alb *= (1 - grime(shape, 121, 0.2)[..., None] * 0.35)
    save("glass_curtain", alb, ht, 4.0, rough, metal, (6, 7.2))

    # Storefront, 8 m x 4 m: shop window | door with sidelights. Kick plate, transom.
    x, y, shape = grid(8, 4)
    alb = np.zeros(shape + (3,))
    interior = col(40, 38, 34) + noise(shape, 130, 4, 30)[..., None] * 0.12
    shelf = ((y % 0.45) < 0.04) & (y > 0.6) & (y < 2.2)
    interior = np.where(shelf[..., None], col(110, 100, 86), interior)
    g = interior * 0.6 + glass(x, y, shape, 0, 0, 8, 4, "clear", 131) * 0.6
    alb[:] = g
    frame_c = col(150, 152, 150)
    mod = x % 4
    vert = np.minimum(mod, 4 - mod) < 0.07
    vert |= (x > 4) & (np.abs(mod - 1.3) < 0.05) | (x > 4) & (np.abs(mod - 2.7) < 0.05)
    kick = y < 0.5
    transom = (y > 2.6) & (y < 2.68) | (y > 3.95)
    door = (x > 5.3) & (x < 6.7) & (y < 2.6)
    alb[:] = np.where(kick[..., None] & ~door[..., None], col(90, 92, 94), alb)
    alb[:] = np.where((vert | transom)[..., None], frame_c, alb)
    dframe = door & ((np.abs(x - 5.3) < 0.08) | (np.abs(x - 6.7) < 0.08) | (np.abs(x - 6.0) < 0.03) | (y > 2.52))
    alb[:] = np.where(dframe[..., None], frame_c, alb)
    handle = door & (np.abs(x - 6.0) < 0.15) & (np.abs(y - 1.1) < 0.2) & (np.abs(x - 6.0) > 0.06)
    alb[:] = np.where(handle[..., None], col(200, 200, 196), alb)
    ht = np.where(vert | transom | dframe, 0.8, np.where(kick & ~door, 0.4, 0.0))
    rough = np.where(vert | transom | dframe | (kick & ~door), 0.4, 0.07)
    alb *= (1 - grime(shape, 132, 0.25)[..., None] * 0.4)
    save("storefront", alb, ht, 4.0, rough, np.where(vert | transom | dframe, 0.7, 0.0), (8, 4))

    # Roll-up garage door with frame, 4 x 4.5 m.
    x, y, shape = grid(4, 4.5)
    slat = (y % 0.25) / 0.25
    ht = np.sin(slat * np.pi) * 0.6
    rust = ss(0.6, 0.85, noise(shape, 140, 2, 20, 1.6, (0.2, 1))) * ss(1.5, 0, y)
    alb = col(176, 178, 174)[None, None] * (0.85 + 0.15 * ht[..., None])
    alb = alb * (1 - rust[..., None]) + col(110, 60, 30) * rust[..., None]
    frame = (x < 0.15) | (x > 3.85) | (y > 4.3)
    alb = np.where(frame[..., None], col(90, 92, 94), alb)
    win = (y > 2.6) & (y < 2.9) & ((x % 0.8) > 0.15) & ((x % 0.8) < 0.65) & ~frame
    alb = np.where(win[..., None], col(30, 34, 36), alb)
    save("garage_door", alb, ht, 5.0, 0.4 + rust * 0.5, (1 - rust) * 0.5, (4, 4.5))

    # Chain-link fence: galvanised wire diamonds with alpha (cut out in the material).
    x, y, shape = grid(1, 1, 256)
    a, b = (x + y) % 0.06, (x - y) % 0.06
    wire = (np.minimum(a, 0.06 - a) < 0.005) | (np.minimum(b, 0.06 - b) < 0.005)
    rust = ss(0.6, 0.85, noise(shape, 160, 2, 12))
    rgb = col(150, 152, 150) * (1 - rust[..., None]) + col(110, 70, 40) * rust[..., None]
    rgba = np.dstack([rgb, wire.astype(float)])
    write_png(Image.fromarray((rgba * 255).astype(np.uint8), "RGBA"), OUT / "chainlink.png")
    SIZES["chainlink"] = [1, 1]
    print("wrote chainlink")

    # Awning fabric stripes (baked colours).
    for name, c in [("awning_red", col(150, 40, 36)), ("awning_green", col(40, 100, 60)),
                    ("awning_blue", col(40, 70, 130)), ("awning_tan", col(150, 120, 70))]:
        x, y, shape = grid(2, 2, 128)
        stripe = ((x % 0.5) < 0.25)[..., None]
        weave = noise(shape, 150, 60, 250, 0.5)[..., None]
        alb = np.where(stripe, c, col(220, 214, 196)) * (0.9 + 0.15 * weave)
        alb *= 1 - grime(shape, 151, 0.35)[..., None] * 0.5
        save(name, alb, weave[..., 0], 1.5, None, None, (2, 2))


# ------------------------------------------------------------------ depot (home base)

def depot():
    """Industrial surfaces for the home base: diamond tread plate (door ramp), hazard
    chevrons, insulated cladding panels and the epoxy shop floor."""
    # Diamond tread plate: raised lozenges in alternating 45 degree pairs, worn bright
    # where the bot drives, rust in the hollows.
    x, y, shape = grid(1, 1, 512)
    p = 0.04
    cx, cy = np.floor(x / p), np.floor(y / p)
    u, v = (x % p) / p - 0.5, (y % p) / p - 0.5
    flip = ((cx + cy) % 2 == 0)
    a = np.where(flip, (u + v), (u - v)) / np.sqrt(2)
    b = np.where(flip, (u - v), (u + v)) / np.sqrt(2)
    lz = 1 - np.hypot(a / 0.36, b / 0.09)
    bump = ss(0.0, 0.35, lz)
    wear = noise(shape, 200, 1, 8)
    rust = ss(0.55, 0.85, noise(shape, 201, 3, 40, 1.5)) * (1 - bump * 0.8)
    steel = col(120, 122, 120) * (0.85 + 0.15 * noise(shape, 202, 20, 200, 0.8))[..., None]
    alb = steel * (1 + bump[..., None] * (0.25 + 0.3 * wear[..., None]))
    alb = alb * (1 - rust[..., None]) + col(110, 60, 30) * rust[..., None]
    alb *= 1 - grime(shape, 203, 0.25)[..., None] * 0.35
    rough = 0.55 - bump * 0.25 + rust * 0.4
    save("tread_plate", alb, bump * 0.8 + noise(shape, 204, 30, 200, 0.6) * 0.1, 10.0,
         np.clip(rough, 0, 1), np.clip(0.85 - rust * 0.8, 0, 1), (1, 1))

    # Hazard chevrons: 45 degree yellow/black stripes, chipped to bare metal and dirty.
    x, y, shape = grid(1, 1, 256)
    stripe = ((x + y) / 0.2) % 1.0 < 0.5
    chip = ss(0.72, 0.8, noise(shape, 210, 8, 90, 1.2))
    dirt = grime(shape, 211, 0.35)
    alb = np.where(stripe[..., None], col(232, 176, 24), col(22, 22, 22))
    alb = alb * (1 - chip[..., None]) + col(110, 100, 90) * chip[..., None]
    alb *= 1 - dirt[..., None] * 0.45
    save("hazard_chevron", alb, -chip * 0.5, 3.0, 0.55 + chip * 0.2 + dirt * 0.2, chip * 0.7, (1, 1))

    # Insulated cladding: 1 m horizontal panels with shallow ribs, joint shadow lines,
    # fasteners and rust bleeding from them; grime streaks running down.
    x, y, shape = grid(4, 4, 128)
    panel = y % 1.0
    joint = np.minimum(panel, 1 - panel) < 0.012
    rib = 0.5 + 0.5 * np.cos((panel - 0.5) * 2 * np.pi / 0.25)
    fx = np.abs(((x + 0.25) % 0.5) - 0.25)
    fast = (np.hypot(fx, np.minimum(panel, 1 - panel) - 0.04) < 0.009)
    bleed = ss(0.02, 0.0, fx) * ss(0.0, 0.3, 1 - ((panel + 0.96) % 1.0)) * ss(0.4, 0.8, noise(shape, 220, 2, 30, 1.5, (0.1, 1)))
    streak = ss(0.5, 0.9, noise(shape, 221, 2, 40, 1.4, (0.08, 1.0))) * 0.45     # rain streaks only
    alb = np.ones(shape + (3,)) * (0.9 + 0.05 * rib[..., None]) * (0.94 + 0.08 * noise(shape, 222, 30, 200, 0.8))[..., None]
    alb = np.where(joint[..., None], alb * 0.45, alb)
    alb = np.where(fast[..., None], alb * 0.55, alb)
    alb = alb * (1 - bleed[..., None] * 0.8) + col(120, 60, 25) * bleed[..., None] * 0.8
    alb *= 1 - streak[..., None] * 0.5
    ht = rib * 0.25 - joint * 0.8 + fast * 0.5
    save("cladding", alb, ht, 4.0, 0.5 + streak * 0.3 + bleed * 0.2, 0.35 - bleed * 0.3, (4, 4))

    # Epoxy shop floor: saw-cut joints every 4 m, scuffs, tyre marks and oil stains.
    x, y, shape = grid(4, 4, 128)
    joint = np.minimum(np.minimum(x % 4, 4 - x % 4), np.minimum(y % 4, 4 - y % 4)) < 0.008
    fine = noise(shape, 230, 30, 250, 0.8)
    mott = noise(shape, 231, 1, 10)
    scuff = ss(0.65, 0.85, noise(shape, 232, 6, 60, 1.4, (1.0, 0.12)))
    oil = ss(0.86, 0.93, noise(shape, 233, 2, 14)) * 0.5
    alb = col(132, 140, 134)[None, None] * (0.88 + 0.1 * mott[..., None] + 0.06 * fine[..., None])
    alb *= 1 - scuff[..., None] * 0.18
    alb = alb * (1 - oil[..., None] * 0.6) + col(30, 28, 24) * oil[..., None] * 0.6
    alb = np.where(joint[..., None], alb * 0.5, alb)
    save("epoxy_floor", alb, fine * 0.1 - joint * 0.6, 2.0, 0.3 + scuff * 0.3 + fine * 0.1 - oil * 0.15, None, (4, 4))


# ------------------------------------------------------------------ salvage (trash, cubes, camp leftovers)

def salvage():
    """Surfaces for the salvage loop: cardboard, stained mattress ticking, weathered crate
    wood and the compacted-trash pattern of the cubes."""
    # Cardboard: faint flute ridges, a strip of packing tape, water stains and scuffs.
    x, y, shape = grid(1, 1, 256)
    flute = 0.5 + 0.5 * np.cos(y * 2 * np.pi / 0.008)
    tape = (np.abs(y - 0.5) < 0.03)
    stain = ss(0.68, 0.9, noise(shape, 300, 2, 12, 2.0))
    ring = ss(0.02, 0.0, np.abs(noise(shape, 301, 2, 8, 2.0) - 0.6))
    alb = col(168, 128, 82)[None, None] * (0.92 + 0.08 * noise(shape, 302, 20, 200, 0.8))[..., None]
    alb = np.where(tape[..., None], col(196, 170, 120) * 1.05, alb)
    alb = alb * (1 - stain[..., None] * 0.18) - ring[..., None] * 0.04
    alb *= 1 - grime(shape, 303, 0.3)[..., None] * 0.35
    save("cardboard", alb, flute * 0.15 + tape * 0.2, 2.0, 0.85 - tape * 0.4, None, (1, 1))

    # Mattress / sleeping bag ticking: quilted diamonds, yellowed stains, grime.
    x, y, shape = grid(2, 2, 128)
    d1, d2 = ((x + y) / 0.18) % 1.0, ((x - y) / 0.18) % 1.0
    seam = (np.minimum(d1, 1 - d1) < 0.05) | (np.minimum(d2, 1 - d2) < 0.05)
    puff = np.sin(d1 * np.pi) * np.sin(d2 * np.pi)
    stain = ss(0.6, 0.85, noise(shape, 310, 1, 8, 2.0))
    alb = col(214, 206, 186)[None, None] * (0.85 + 0.15 * puff[..., None])
    alb = np.where(seam[..., None], alb * 0.7, alb)
    alb = alb * (1 - stain[..., None] * 0.45) + col(150, 120, 60) * stain[..., None] * 0.3
    alb *= 1 - grime(shape, 311, 0.4)[..., None] * 0.4
    save("mattress", alb, puff * 0.6 - seam * 0.4, 3.0, None, None, (2, 2))

    # Crate wood: 15 cm boards with gaps, stretched grain, grey weathering.
    x, y, shape = grid(1, 1, 256)
    board = (y % 0.15) / 0.15
    gap = np.minimum(board, 1 - board) < 0.03
    grain = noise(shape, 320, 2, 80, 1.2, stretch=(4.0, 0.15))
    tone = np.floor(y / 0.15)
    shade = 0.85 + 0.15 * np.sin(tone * 12.9898) ** 2
    alb = col(150, 118, 80)[None, None] * (shade * (0.8 + 0.3 * grain))[..., None]
    alb = alb * 0.7 + col(120, 118, 110) * 0.3
    alb = np.where(gap[..., None], alb * 0.3, alb)
    alb *= 1 - grime(shape, 321, 0.3)[..., None] * 0.3
    save("crate_wood", alb, grain * 0.4 - gap * 1.0, 4.0, None, None, (1, 1))

    # Compacted trash: crushed fragments of metal, plastic, paper and cardboard pressed
    # into one block, dark creases between them.
    from scipy.spatial import cKDTree
    x, y, shape = grid(1, 1, 256)
    r = np.random.default_rng(330)
    pts = r.random((260, 2))
    pts = np.vstack([pts + [dx, dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1)])      # tileable
    pts[:, 1] *= 1.0
    tree = cKDTree(pts * [1.0, 1.8])                                                  # squashed flat
    dist, idx = tree.query(np.dstack([x, y * 1.8]).reshape(-1, 2), k=2)
    cell = (idx[:, 0] % 260).reshape(shape)
    edge = (dist[:, 1] - dist[:, 0]).reshape(shape)
    palette = np.array([col(120, 118, 112), col(150, 90, 50), col(60, 80, 110), col(170, 40, 30),
                        col(60, 100, 60), col(210, 205, 190), col(165, 125, 80), col(30, 30, 32),
                        col(200, 170, 40), col(140, 140, 150), col(95, 70, 50), col(180, 175, 160)])
    pick = r.integers(0, len(palette), 260)
    metalish = np.isin(pick, [0, 9]).astype(float)
    muted = palette * 0.6 + palette.mean(axis=1, keepdims=True) * 0.4         # faded, dirty
    alb = muted[pick][cell] * (0.65 + 0.3 * noise(shape, 331, 10, 120, 1.0))[..., None]
    crease = ss(0.012, 0.0, edge)
    alb *= 1 - crease[..., None] * 0.75
    alb *= 1 - grime(shape, 332, 0.4)[..., None] * 0.35
    ht = r.random(260)[cell] * 0.5 + noise(shape, 333, 20, 200, 0.8) * 0.3 - crease
    save("trash_cube", alb, ht, 6.0, np.clip(0.75 - metalish[cell] * 0.35, 0, 1), metalish[cell] * 0.7, (1, 1))


# ------------------------------------------------------------------ signs

FONTS = "C:/Windows/Fonts/"
SIGNS = {
    # name: (text, background, text colour, font, width m, height m)
    "fresh_mart": ("FRESH MART", (34, 110, 60), (245, 240, 220), "bahnschrift.ttf", 14, 2.2),
    "summit_hardware": ("SUMMIT HARDWARE", (210, 110, 30), (250, 250, 245), "impact.ttf", 18, 2.4),
    "front_range_bank": ("FRONT RANGE BANK", (24, 40, 80), (220, 190, 110), "georgiab.ttf", 12, 1.4),
    "mile_high_motel": ("MILE HIGH MOTEL", (180, 50, 40), (255, 236, 190), "trebucbd.ttf", 12, 1.8),
    "vacancy": ("NO VACANCY", (30, 30, 30), (220, 70, 60), "arialbd.ttf", 4, 0.8),
    "medical_center": ("PEAKVIEW MEDICAL CENTER", (240, 240, 236), (30, 80, 150), "segoeuib.ttf", 16, 1.6),
    "emergency": ("EMERGENCY", (200, 30, 30), (255, 255, 255), "arialbd.ttf", 7, 1.2),
    "city_hall": ("CITY HALL", (196, 190, 176), (60, 56, 50), "georgiab.ttf", 9, 1.2),
    "corner_drug": ("CORNER DRUG", (190, 30, 40), (255, 255, 255), "arialbd.ttf", 11, 1.8),
    "pharmacy": ("PHARMACY", (255, 255, 255), (190, 30, 40), "arialbd.ttf", 6, 1.0),
    "diner": ("ROCKY'S DINER", (60, 170, 170), (250, 240, 220), "trebucbd.ttf", 9, 1.6),
    "prairie_fuel": ("PRAIRIE FUEL", (240, 200, 40), (40, 40, 40), "impact.ttf", 10, 1.2),
    "quik_stop": ("QUIK STOP", (200, 40, 40), (255, 255, 255), "impact.ttf", 8, 1.4),
    "burger_barn": ("BURGER BARN", (150, 40, 30), (255, 210, 60), "impact.ttf", 9, 1.6),
    "cinema": ("PLAINS CINEMA", (30, 30, 34), (250, 220, 120), "bahnschrift.ttf", 14, 2.4),
    "marquee": ("NOW SHOWING  -  CLOSED FOREVER", (240, 236, 220), (30, 30, 30), "arialbd.ttf", 14, 1.6),
    "fire_station": ("FIRE STATION 7", (196, 190, 176), (150, 30, 30), "georgiab.ttf", 10, 1.1),
    "police": ("POLICE", (24, 40, 90), (255, 255, 255), "arialbd.ttf", 6, 1.1),
    "auto_repair": ("GEAR & GASKET AUTO", (40, 60, 90), (250, 250, 250), "impact.ttf", 14, 1.6),
    "halversons": ("HALVERSON'S", (130, 30, 50), (250, 246, 236), "georgiab.ttf", 14, 2.6),
    "summit_tower": ("SUMMIT TOWER", (60, 64, 68), (230, 230, 226), "segoeuib.ttf", 7, 0.9),
    "alpine_plaza": ("ALPINE PLAZA", (180, 176, 168), (40, 40, 44), "georgiab.ttf", 7, 0.9),
    "blue_spruce": ("BLUE SPRUCE OFFICES", (40, 70, 70), (240, 240, 236), "segoeuib.ttf", 10, 1.0),
    "aspen_court": ("ASPEN COURT APARTMENTS", (90, 110, 80), (245, 245, 235), "georgiab.ttf", 12, 1.0),
    "platte_logistics": ("PLATTE LOGISTICS", (30, 90, 140), (255, 255, 255), "impact.ttf", 16, 2.0),
    "mesa_center": ("MESA CENTER", (120, 60, 40), (250, 236, 200), "trebucbd.ttf", 6.4, 3.2),
    "parking": ("P", (30, 80, 160), (255, 255, 255), "arialbd.ttf", 2, 2.0),
    "garage_rates": ("PUBLIC PARKING", (30, 80, 160), (255, 255, 255), "arialbd.ttf", 10, 1.2),
    "defense_command": ("FRONT RANGE DEFENSE COMMAND", (52, 60, 40), (235, 232, 215), "arialbd.ttf", 14, 1.3),
    "restricted": ("RESTRICTED AREA - AUTHORIZED PERSONNEL ONLY", (190, 30, 30), (255, 255, 255), "arialbd.ttf", 6, 0.9),
    # Home base (the salvage bot's depot)
    "depot_07": ("RECLAMATION DEPOT 07", (58, 64, 68), (236, 186, 40), "arialbd.ttf", 7.2, 1.0),
    "blast_door": ("BLAST DOOR - KEEP CLEAR OF RAMP", (236, 186, 40), (25, 25, 25), "arialbd.ttf", 4.0, 0.5),
    "toxic_exterior": ("WARNING: EXTERIOR AIR TOXIC - SEAL DOOR AFTER USE", (170, 28, 24), (250, 246, 236), "arialbd.ttf", 5.0, 0.45),
    "unit_dock": ("SERVICE UNIT DOCK 01", (40, 46, 50), (236, 186, 40), "arialbd.ttf", 2.6, 0.42),
    "bay_07": ("07", (236, 186, 40), (25, 25, 25), "impact.ttf", 1.6, 1.6),
    "items_of_interest": ("ITEMS OF INTEREST", (40, 46, 50), (230, 230, 226), "arialbd.ttf", 3.2, 0.42),
    # Local shops (strip malls and main street).
    "nails": ("NAILS", (230, 150, 180), (255, 255, 255), "trebucbd.ttf", 5, 1.0),
    "pizza": ("PIZZA", (200, 50, 30), (255, 230, 150), "impact.ttf", 5, 1.0),
    "laundry": ("COIN LAUNDRY", (40, 120, 180), (255, 255, 255), "arialbd.ttf", 7, 1.0),
    "pawn": ("PAWN & GOLD", (30, 30, 30), (230, 190, 60), "impact.ttf", 7, 1.0),
    "video": ("VIDEO RENTAL", (60, 30, 110), (255, 220, 60), "impact.ttf", 7, 1.0),
    "thrift": ("THRIFT", (90, 140, 60), (255, 255, 240), "trebucbd.ttf", 5, 1.0),
    "liquor": ("LIQUOR", (150, 20, 30), (255, 255, 255), "impact.ttf", 5, 1.0),
    "donuts": ("DONUTS", (240, 130, 160), (110, 50, 30), "trebucbd.ttf", 5, 1.0),
    "tacos": ("TACOS", (240, 180, 30), (110, 30, 20), "impact.ttf", 5, 1.0),
    "barber": ("BARBER", (230, 230, 230), (30, 50, 120), "georgiab.ttf", 5, 1.0),
    "books": ("BOOKS", (70, 50, 40), (240, 220, 180), "georgiab.ttf", 5, 1.0),
    "phones": ("PHONE REPAIR", (20, 20, 24), (80, 200, 255), "segoeuib.ttf", 7, 1.0),
    "bakery": ("BAKERY", (240, 228, 200), (120, 70, 40), "georgiab.ttf", 5, 1.0),
    "cafe": ("CAFE", (40, 60, 50), (240, 230, 200), "georgiab.ttf", 4, 1.0),
    "flowers": ("FLOWERS", (240, 240, 236), (60, 120, 60), "trebucbd.ttf", 5, 1.0),
    "jewelry": ("JEWELRY", (20, 20, 20), (220, 190, 100), "georgiab.ttf", 5, 1.0),
    "shoes": ("SHOE REPAIR", (130, 70, 40), (250, 240, 220), "trebucbd.ttf", 6, 1.0),
    "tailor": ("TAILOR", (60, 60, 90), (240, 240, 240), "georgiab.ttf", 5, 1.0),
}


def make_sign(name, text, bg, fg, font, w_m, h_m, ppm=64):
    w, h = max(round(w_m * ppm), 32), max(round(h_m * ppm), 32)
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    border = max(2, h // 14)
    d.rectangle([border, border, w - 1 - border, h - 1 - border], outline=tuple(int(c * 0.75) for c in fg), width=max(1, border // 2))
    size = h
    while size > 6:
        f = ImageFont.truetype(FONTS + font, size)
        box = d.textbbox((0, 0), text, font=f)
        if box[2] - box[0] <= w - border * 6 and box[3] - box[1] <= h - border * 5:
            break
        size -= 2
    box = d.textbbox((0, 0), text, font=f)
    d.text(((w - (box[2] - box[0])) / 2 - box[0], (h - (box[3] - box[1])) / 2 - box[1]), text, font=f, fill=fg)
    a = np.asarray(img, float) / 255
    shape = a.shape[:2]
    # Weathering: sun fade, grime, a few dead letters, rust spots.
    seed = sum(map(ord, name)) * 7       # stable between runs (str hash is randomised)
    fade = noise(shape, seed, 1, 6) * 0.25
    a = a * (1 - fade[..., None]) + 0.6 * fade[..., None]
    a *= 1 - grime(shape, seed + 3, 0.3)[..., None] * 0.5
    spots = ss(0.8, 0.9, noise(shape, seed + 5, 10, 60))
    a = a * (1 - spots[..., None]) + col(100, 55, 30) * spots[..., None]
    (OUT / "signs").mkdir(parents=True, exist_ok=True)
    write_png(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), OUT / "signs" / f"{name}.png")
    SIZES["signs/" + name] = [w_m, h_m]


def import_settings():
    """Make Godot import every texture for 3D: VRAM-compressed, mipmapped (no moire on
    distant brick), normal maps flagged as such. Patches existing .import files or writes a
    minimal one that Godot completes on its next import."""
    want = {"compress/mode": "2", "mipmaps/generate": "true", "detect_3d/compress_to": "0"}
    for png in sorted(OUT.rglob("*.png")):
        params = dict(want, **{"compress/normal_map": "1" if png.stem.endswith("_n") else "0"})
        imp = png.with_name(png.name + ".import")
        if imp.exists():
            lines = imp.read_text().splitlines()
            new = [l.split("=")[0] + "=" + params[l.split("=")[0]] if l.split("=")[0] in params else l for l in lines]
            if new != lines:
                imp.write_text("\n".join(new) + "\n")
        else:
            imp.write_text('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n'
                           + "".join("%s=%s\n" % kv for kv in params.items()))


def main():
    walls()
    facades()
    depot()
    for name, spec in SIGNS.items():
        make_sign(name, *spec)
    print("signs:", len(SIGNS))
    text = json.dumps(SIZES, indent=1)
    if not (OUT / "sizes.json").exists() or (OUT / "sizes.json").read_text() != text:
        (OUT / "sizes.json").write_text(text)
    import_settings()


if __name__ == "__main__":
    main()
