"""Colorado-style wasteland: Front Range on the west, developed plains on the east.

Layout (west -> east, 1 px = 1 m, north = -Z / top of the map):
    * Front Range: N-S mountain spine with a few "14er" peaks, west third.
    * Foothills: hogback ridges (steep west scarp, gentle east dip) + two mesas.
    * Toxic river: cuts a canyon out of the range, fills a reservoir, then runs
      east across the plains. Road bridges over it are destroyed (gaps).
    * Plains: N-S highway, curving country roads, and an irregular ruined city with
      building pads. The city stays on the river's north (left, facing downstream) bank.
    * Bomb craters: irregular, slightly oval bowls with uneven rims + ejecta.

Outputs to tools/world_gen/out/colorado/ (heightmap.r32, control.r32, world.json,
previews). Build the Godot scene with:
    Godot_console.exe --headless --path . --script res://tools/world_gen/build_world.gd -- --preset=colorado
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

# World scale. The layout was designed at S = 1 (640 m world); S = 2 doubles every
# distance (4x area). Mountains also get taller by HS.
S = 2
HS = 1.35
N = 768 * S
SEED = 21
OUT = Path(__file__).resolve().parent / "out" / "colorado"
SMOOTH = 6.0      # metres; higher = gentler mountains and hills
GRASS, DIRT, ROCK, SLUDGE, ASPHALT, CONCRETE = 0, 1, 2, 3, 4, 5

# The world is designed on a 768*S grid, then cropped to this window. Half-size must
# be a multiple of the region size so the edges align: 1280 / 2 = 640 = 5 x 128.
CROP_X0, CROP_Z0, CROP_N, REGION = 0, 64 * S, 640 * S, 128

Z, X = np.mgrid[0:N, 0:N].astype(np.float64)
U, V = X / N, Z / N


# ------------------------------------------------------------------ helpers

def fbm(lo, hi, beta=2.0, seed=0, angle=None, stretch=1.0):
    """Periodic band-limited noise in -1..1. angle=pi/2 + stretch>1 => N-S elongated."""
    r = np.random.default_rng(SEED * 1000 + seed)
    f = np.fft.fftfreq(N) * N
    fy, fx = np.meshgrid(f, f, indexing="ij")
    if angle is not None:
        c, s = np.cos(angle), np.sin(angle)
        fx, fy = (fx * c + fy * s) * stretch, -fx * s + fy * c
    rad = np.hypot(fx, fy)
    amp = np.where((rad >= lo) & (rad <= hi), 1 / np.maximum(rad, 1e-6) ** (beta / 2), 0)
    n = np.real(np.fft.ifft2(amp * np.exp(2j * np.pi * r.random((N, N)))))
    n -= n.mean()
    return n / np.abs(n).max()


def fbm_m(lo, hi, beta=2.0, seed=0, **kw):
    """Like fbm, but feature size stays fixed in metres when S changes."""
    return fbm(lo * S, hi * S, beta, seed, **kw)


def ridged(lo, hi, seed, **kw):
    return (1 - np.abs(fbm(lo, hi, 2.0, seed, **kw))) ** 2.2


def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, radius):
    """Gaussian blur with mirrored edges (no wrap-around between map sides)."""
    pad = N // 4
    p = np.pad(a, pad, mode="reflect")
    f = np.fft.fftfreq(p.shape[0])
    fy, fx = np.meshgrid(f, f, indexing="ij")
    g = np.exp(-(fx ** 2 + fy ** 2) * (np.pi * radius) ** 2 * 2)
    return np.real(np.fft.ifft2(np.fft.fft2(p) * g))[pad:-pad, pad:-pad]


def seg_dist(x0, z0, x1, z1):
    """Distance from every pixel to a line segment."""
    dx, dz = x1 - x0, z1 - z0
    t = np.clip(((X - x0) * dx + (Z - z0) * dz) / (dx * dx + dz * dz), 0, 1)
    return np.hypot(X - (x0 + t * dx), Z - (z0 + t * dz))


def catmull_rom(pts, step=1.0):
    pts = np.asarray(pts, float)
    p = np.vstack([pts[0], pts, pts[-1]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        n = max(int(np.linalg.norm(p2 - p1) / step), 1)
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return np.array(out)


def sample(a, x, z):
    xi = np.clip(np.round(x).astype(int), 0, N - 1)
    zi = np.clip(np.round(z).astype(int), 0, N - 1)
    return a[zi, xi]


# ------------------------------------------------------------------ terrain

def front_range():
    wob = fbm(1.5, 6, 2.2, 1) * 0.05
    spine = 0.17 + wob
    across = U - spine
    width = np.where(across < 0, 0.17, 0.12)          # steeper east front
    massif = np.exp(-(across / width) ** 2)
    ridges = ridged(2, 12, 2, angle=np.pi / 2, stretch=2.5) * 0.85 + ridged(6, 24, 3) * 0.15
    h = massif * (50 + ridges * 115) * HS
    # "14ers" along the spine.
    for pv, ht, rad in [(0.18, 55, 0.05), (0.52, 75, 0.06), (0.84, 50, 0.045)]:
        d = np.hypot((U - spine) / rad, (V - pv) / (rad * 1.4))
        h += np.exp(-d ** 2) * ht * HS * (0.6 + 0.4 * ridges)
    return h


def foothills(h):
    # Hogbacks: two parallel N-S ridges, broken by gaps.
    for k, (off, ht) in enumerate([(0.0, 30), (0.045, 17)]):
        crest = 0.39 + off + fbm(1, 6, 2, 6 + k) * 0.035
        t = (U - crest) * N                              # metres east of crest
        prof = np.where(t < 0, np.exp(-(t / (9 * S)) ** 2), np.exp(-(t / (40 * S)) ** 2))
        gaps = ss(-0.45, -0.1, fbm(2, 9, 2, 10 + k))
        h = h + prof * ht * (0.75 + 0.25 * fbm(4, 20, 2, 12 + k)) * gaps
    # Mesas (flat lava-capped tops, steep cliffs, talus aprons).
    edge_n = fbm(2, 10, 2, 14) * 0.7 + fbm(10, 40, 1.6, 15) * 0.3
    for cx, cz, r, top in [(345, 160, 50, 40), (372, 650, 36, 28)]:
        cx, cz, r = cx * S, cz * S, r * S
        d = np.hypot(X - cx, (Z - cz) * 0.75) / r + edge_n * 0.75
        cap = ss(1.04, 0.92, d)
        apron = ss(1.7, 1.0, d) * 0.3
        h = h + top * np.maximum(cap, apron)
    return h


def plains():
    return 17 - U * 11 + fbm(2, 10, 2.4, 4) * 3 + fbm_m(10, 40, 2.0, 5) * 0.2


# ------------------------------------------------------------------ river + reservoir

NORTH_BANK = None  # 1 north of the river (left bank facing downstream), 0 south of it
RIM = None  # 0..1 mask of the enclosing border ridges
# Reservoir: a flooded valley made of overlapping (x0, z0, x1, z1, radius) arms that
# follow the river, with side coves. Design pixels; the shoreline is noise-warped.
LAKE_ARMS = [
    (915, 1075, 965, 1108, 15),     # narrow inlet arm
    (965, 1108, 1020, 1112, 40),    # main basin
    (1020, 1112, 1078, 1136, 31),   # bends south toward the outlet
    (1030, 1100, 1056, 1066, 22),   # north-east cove
    (1056, 1066, 1102, 1060, 11),
    (985, 1125, 962, 1150, 24),     # south-west cove
    (962, 1150, 940, 1166, 11),
    (1078, 1136, 1120, 1152, 13),   # outlet arm
]
LAKE_SD = None


def lake_sd():
    """Approximate distance to the shoreline in metres (negative = in the lake)."""
    global LAKE_SD
    if LAKE_SD is None:
        d = [seg_dist(*a[:4]) - a[4] for a in LAKE_ARMS]
        k = 14.0                                       # smooth union of the arms
        sd = -k * np.log(sum(np.exp(-np.clip(q, -300, 300) / k) for q in d))
        LAKE_SD = sd + fbm_m(6, 20, 2.4, 30) * 17 + fbm_m(20, 60, 2.2, 33) * 3
    return LAKE_SD


def reservoir_d():
    return 0.75 + lake_sd() / 80          # 0.75 = shoreline, 1.0 = 20 m inland


def carve_river(h):
    ctrl = [(150, 345), (185, 372), (220, 400), (280, 430), (330, 445),
            (400, 500), (460, 545), (505, 560), (560, 580), (630, 560), (700, 600), (767, 610)]
    pts = catmull_rom([(x * S, z * S) for x, z in ctrl], 1.0)
    # Small meanders on the plains section.
    seg = np.diff(pts, axis=0, prepend=pts[:1])
    tang = seg / np.maximum(np.linalg.norm(seg, axis=1, keepdims=True), 1e-6)
    tang[0] = tang[1]
    normal = np.stack([-tang[:, 1], tang[:, 0]], 1)
    s = np.arange(len(pts), dtype=float)
    meander = (np.sin(s / (37 * S)) * 6 + np.sin(s / (13 * S) + 1.3) * 2) * S
    pts = pts + normal * (meander * ss(380 * S, 460 * S, pts[:, 0]))[:, None]

    width = (4 + 5 * ss(0, len(pts), s)) * 1.6
    h_raw = np.pad(sample(h, pts[:, 0], pts[:, 1]), 15 * S, mode="edge")
    h_along = np.convolve(h_raw, np.ones(30 * S + 1) / (30 * S + 1), mode="valid")
    # Descend at least 9% grade from the source so it cuts a canyon, not a ramp.
    grade_cap = (h_along[0] - 6) - np.cumsum(0.09 * ss(380 * S, 330 * S, pts[:, 0]))
    wl = np.minimum.accumulate(np.minimum(h_along - 3.0, grade_cap))
    # Limit grade to 6% (walk upstream from the mouth): the river cuts a deep canyon
    # into the range instead of running down the mountain face like a chute.
    for i in range(len(wl) - 2, -1, -1):
        wl[i] = min(wl[i], wl[i + 1] + 0.06)
    rd_along = sample(reservoir_d(), pts[:, 0], pts[:, 1])
    entry = int(np.argmax(rd_along < 0.75))
    res_level = float(wl[entry])
    # Flat across the lake, then an even descent from the outlet.
    inside = np.nonzero(rd_along < 0.75)[0]
    leave = int(inside[-1])
    wl[entry:leave + 1] = res_level
    for i in range(leave + 1, len(wl)):
        wl[i] = min(wl[i - 1], max(wl[i], wl[i - 1] - 0.03))

    global NORTH_BANK
    o = np.argsort(pts[:, 0])
    NORTH_BANK = (Z < np.interp(X, pts[o, 0], pts[o, 1])).astype(float)

    # Nearest river point per pixel (windowed rasterisation).
    best = np.full((N, N), 1e9)
    idx = np.zeros((N, N), int)
    R = 170 * S
    for i in range(0, len(pts), 3):
        px, pz = pts[i]
        x0, x1 = max(0, int(px - R)), min(N, int(px + R) + 1)
        z0, z1 = max(0, int(pz - R)), min(N, int(pz + R) + 1)
        d = np.hypot(X[z0:z1, x0:x1] - px, Z[z0:z1, x0:x1] - pz)
        m = d < best[z0:z1, x0:x1]
        best[z0:z1, x0:x1] = np.where(m, d, best[z0:z1, x0:x1])
        idx[z0:z1, x0:x1] = np.where(m, i, idx[z0:z1, x0:x1])

    wlp, wp = wl[idx], width[idx]
    # Banks: the ground beside the lake and river is never below the water.
    sd = lake_sd()
    h = np.maximum(h, (res_level + 1.5) * ss(75, 25, sd) + h * (1 - ss(75, 25, sd)))
    bank = ss(wp + 45, wp + 12, best)
    h = np.maximum(h, (wlp + 1.5) * bank + h * (1 - bank))
    wall_slope = 0.55 + 0.25 * (fbm(6, 30, 2, 31) * 0.5 + 0.5)
    off = np.maximum(best - wp, 0)
    erosion = fbm(4, 18, 2.2, 32) * np.minimum(off, 60 * S) * 0.15     # gullies + spurs on canyon walls
    canyon = wlp + 1.2 + 0.015 * np.maximum(off - 35 * S, 0) ** 2 + off * wall_slope + erosion * ss(0, 15, off)
    h = np.where(best < R, np.minimum(h, canyon), h)
    near = ss(R, R * 0.8, best) * ss(2, 10, off)      # smooth terracing on the walls
    h = h * (1 - near) + blur(h, 4) * near
    bed = wlp - 2.5 * (1 - (best / wp) ** 2)
    h = np.where(best < wp, np.minimum(h, bed), h)

    # Reservoir basin.
    rd = reservoir_d()
    land = np.maximum(sd, 0)             # shore steepens gradually so it has no visible cut line
    h = np.where(sd < 90, np.minimum(h, res_level + np.maximum(0.10 * sd, -8.0) + 0.006 * land ** 2), h)

    river = [{"x": float(pts[i, 0]), "z": float(pts[i, 1]), "y": float(wl[i]), "w": float(width[i])}
             for i in range(0, len(pts), 5) if rd_along[i] > 0.7]
    return h, best, wp, wlp, rd, res_level, river


# ------------------------------------------------------------------ development

HWY_X = 852                        # straight beside the city, bends away north of it
PLOT_MIN, PLOT_MAX = 64, 136      # shortest / longest city block side in metres
GREEN_SHARE = 0.2                 # share of blocks left as open green space
VERGE = 12                        # street centre line to slab: half road, side slant, ditch, grass strip
SLABS = []                        # filled in by develop(), saved to world.json
# City districts (x, z, radius): grows along the highway, reaches into the foothill
# gap to the west and tapers toward the lake. Everything stays north of the river.
DISTRICTS = [
    (990, 530, 165), (930, 420, 112), (1080, 440, 95), (1085, 620, 105),
    (930, 655, 115), (840, 560, 85), (895, 310, 66), (1000, 740, 90), (1045, 850, 72),
    (940, 890, 60),
]


def hwy_x(z):
    return HWY_X - 26 * ss(0, 230, 250 - np.asarray(z, float))


def city_coords():
    """Street-grid coordinates: a straight surveyed grid measured from the highway."""
    return X - HWY_X, Z


def city_density(river_side):
    """About 1 downtown, 0.5 at the ragged city limit, 0 in open country."""
    d = np.max([1.0 - 0.5 * np.hypot(X - x, Z - z) / r for x, z, r in DISTRICTS], axis=0)
    d = d + fbm_m(6, 24, 1.8, 72) * 0.13 + fbm_m(24, 70, 1.6, 73) * 0.05
    return d * river_side


def slab_shape(rng, turn, x0, z0, x1, z1):
    """Man-made slab outline for a block's usable area: (kind, [rectangles])."""
    w, d = x1 - x0, z1 - z0
    side = min(w, d)
    def centred(sw, sd):
        a, b = x0 + (w - sw) // 2, z0 + (d - sd) // 2
        return (a, b, a + sw, b + sd)
    if max(w, d) >= 2 * side + 8:             # long block: two equal squares
        if w > d:
            m = [x0, x1 - side]
            return "twin_square", [(a, z0, a + side, z1) for a in m]
        m = [z0, z1 - side]
        return "twin_square", [(x0, b, x1, b + side) for b in m]
    if side >= 38:                            # cycle the shapes so every kind appears
        kind = ("square", "L", "rectangle", "U", "square", "T")[turn % 6]
    else:
        kind = "square" if rng.random() < 0.6 else "rectangle"
    if kind == "square":
        return kind, [centred(side, side)]
    if kind == "rectangle":
        if w >= d:
            return kind, [centred(w, d if w > d + 8 else round(d * 0.65 / 2) * 2)]
        return kind, [centred(w, d)]
    t = round(side * 0.4 / 2) * 2              # arm thickness
    a, b, c, e = centred(side, side)
    flip = rng.random() < 0.5
    if kind == "L":
        return kind, [(a, b, a + t, e) if flip else (c - t, b, c, e), (a, e - t, c, e)]
    if kind == "T":
        mid = a + (side - t) // 2
        return kind, [(a, b, c, b + t) if flip else (a, e - t, c, e), (mid, b, mid + t, e)]
    t = round(side * 0.3 / 2) * 2
    return kind, [(a, b, a + t, e), (c - t, b, c, e), (a, b, c, b + t) if flip else (a, e - t, c, e)]


def city_plots(rng, u0, v0, u1, v1, depth=0, sides=(4.0,) * 4):
    """Split a rectangle into plots of varied size. Returns (u0, v0, u1, v1, sides), where
    sides are the half-widths of the streets along the left, top, right, bottom edges."""
    w, d = u1 - u0, v1 - v0
    target = PLOT_MIN + (PLOT_MAX - PLOT_MIN) * rng.random() ** 1.3
    if max(w, d) < 2 * PLOT_MIN or (max(w, d) <= PLOT_MAX and max(w, d) < target * 1.35):
        return [(u0, v0, u1, v1, sides)]
    half = 4.0 if depth < 4 else 3.0
    along_u = w * rng.uniform(0.8, 1.25) > d
    size = w if along_u else d
    cut = np.clip(size * rng.uniform(0.32, 0.68), min(PLOT_MIN, size / 2), max(size - PLOT_MIN, size / 2))
    cut = round(cut / 4) * 4                  # everything lands on whole metres
    l, t, r, b = sides
    if along_u:
        return (city_plots(rng, u0, v0, u0 + cut, v1, depth + 1, (l, t, half, b))
                + city_plots(rng, u0 + cut, v0, u1, v1, depth + 1, (half, t, r, b)))
    return (city_plots(rng, u0, v0, u1, v0 + cut, depth + 1, (l, t, r, half))
            + city_plots(rng, u0, v0 + cut, u1, v1, depth + 1, (l, half, r, b)))


def build_roads():
    """Country roads as polylines [(points, width)]. All north of the river."""
    roads = []
    zs = np.arange(0, 881, 8.0)
    # Highway: turns east before the river and loops back up into the city.
    loop = [(853, 915), (864, 948), (890, 975), (950, 990), (1000, 974), (1040, 935), (1052, 880), (1060, 800)]
    ctrl = np.vstack([np.stack([hwy_x(zs), zs], 1), loop])
    roads.append((catmull_rom(ctrl, 8.0), 9))
    def east_x(z):
        return 576 * S + 20 * np.sin(z / 210 + 0.8)
    zs = np.arange(0, 512 * S * 0.75 + 1, 8.0)
    roads.append((np.stack([east_x(zs), zs], 1), 7))
    for k, z in enumerate((128 * S, 256 * S, 384 * S)):
        xs = np.linspace(1060 if k == 2 else float(hwy_x(z)), N - 1, 90)
        rz = z + 16 * np.sin((xs - xs[0]) / 120) * (0.6 + 0.4 * (-1) ** k)
        roads.append((np.stack([xs, rz], 1), 7))
    return roads


def road_profile(e, ditch):
    """Height above the graded line; e = metres outside the pavement edge (< 0 = on it).
    Crowned pavement on a raised bed, sloping to a ditch so rain drains off."""
    crown = 0.60 + 0.06 * np.clip(-e, 0, 4.5)
    side = 0.60 - (0.60 + ditch) * np.clip((e - 0.3) / 4.2, 0, 1)      # straight side slant
    back = -ditch * (1 - ss(4.5, 7.5, e))
    return np.where(e < 0, crown, np.where(e < 4.5, side, back))


def border_rim(h):
    """Rocky ridges along every edge of the crop window so the world is an enclosed
    valley that simply ends at its border (the river later cuts a gap through it)."""
    cx1, cz1 = CROP_X0 + CROP_N - 1, CROP_Z0 + CROP_N - 1
    edge = np.minimum(np.minimum(X - CROP_X0, cx1 - X), np.minimum(Z - CROP_Z0, cz1 - Z))
    wobble = fbm(3, 14, 2, 60) * 12
    rim = ss(68, 9, edge + wobble)
    h = np.maximum(h, h * (1 - rim) + (h + 20 + blur(ridged(3, 14, 61), 5) * 45) * rim)
    return h, rim


def develop(h, river_d, river_w, rd):
    rng = np.random.default_rng(SEED + 5)
    slope0 = np.hypot(*np.gradient(blur(h, 10)))
    # 1 where roads may run: north bank, clear of the water and the border ridges.
    ok = ss(2.6, 4.2, river_d / river_w) * NORTH_BANK * ss(1.1, 1.4, rd) * ss(0.35, 0.05, RIM)

    u, v = city_coords()
    city = city_density(ok * ss(0.40, 0.22, slope0))

    # Grade the city site: cut and fill to one gently sloping plane.
    site = city > 0.5
    A = np.stack([X[site], Z[site], np.ones(site.sum())], 1)
    plane = np.linalg.lstsq(A, h[site], rcond=None)[0]
    # Keep the natural fall direction but no steeper than 0.4 %.
    fall = min(1.0, 0.004 / max(np.hypot(plane[0], plane[1]), 1e-9))
    mid_x, mid_z = X[site].mean(), Z[site].mean()
    plane[2] += (1 - fall) * (plane[0] * mid_x + plane[1] * mid_z)
    plane[0] *= fall; plane[1] *= fall
    graded = plane[0] * X + plane[1] * Z + plane[2]
    level = ss(0.05, 0.75, blur((city > 0.40).astype(float), 28))
    level = level * ss(1.1, 1.8, rd) * ss(2.6, 6.0, river_d / river_w)
    h = h * (1 - level) + graded * level
    h_smooth = blur(h, 14)                # road grade line

    # e = distance outside the nearest pavement edge.
    e = np.full((N, N), 99.0)
    e_hwy = None
    for pts, w in build_roads():
        d = np.full((N, N), 99.0)
        for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
            bx0, bx1 = max(0, int(min(x0, x1)) - 30), min(N, int(max(x0, x1)) + 31)
            bz0, bz1 = max(0, int(min(z0, z1)) - 30), min(N, int(max(z0, z1)) + 31)
            if bx0 >= bx1 or bz0 >= bz1:
                continue
            sx, sz = X[bz0:bz1, bx0:bx1], Z[bz0:bz1, bx0:bx1]
            dx, dz = x1 - x0, z1 - z0
            t = np.clip(((sx - x0) * dx + (sz - z0) * dz) / max(dx * dx + dz * dz, 1e-9), 0, 1)
            win = (slice(bz0, bz1), slice(bx0, bx1))
            d[win] = np.minimum(d[win], np.hypot(sx - x0 - t * dx, sz - z0 - t * dz))
        if e_hwy is None:
            e_hwy = d - w / 2
        else:
            e = np.minimum(e, d - w / 2)

    # City blocks of varied size, with a street along every edge.
    cu, cv = u[site], v[site]
    snap = lambda q: float(round(q / 4) * 4)
    lo_v, hi_v = snap(cv.min() - 60), snap(cv.max() + 60)
    plots = (city_plots(rng, snap(cu.min() - 60), lo_v, 0.0, hi_v) + city_plots(rng, 0.0, lo_v, snap(cu.max() + 60), hi_v))
    zone = np.zeros((N, N), int)              # 1 = city block (green), 2 = concrete slab
    streets = np.full((N, N), 99.0)
    blocks = []
    in_town = [c for c in CRATERS if city[c[1], c[0]] > 0.55 and not c[4]]
    outside = [c for c in CRATERS if c not in in_town]
    for a, b, c, d, sides in plots:
        x0, z0, x1, z1 = int(a) + HWY_X, int(b), int(c) + HWY_X, int(d)
        if x0 < 0 or z0 < 0 or x1 >= N or z1 >= N:
            continue
        box = (slice(z0, z1), slice(x0, x1))
        if city[box].mean() < 0.53 or (ok[box] > 0.9).mean() < 0.97:
            continue
        # Stay clear of craters that aren't moved into a park.
        if any(np.hypot(max(x0 - q[0], 0, q[0] - x1), max(z0 - q[1], 0, q[1] - z1)) < q[2] * 2.2 + 8 for q in outside):
            continue
        zone[box] = 1
        blocks.append((x0, z0, x1, z1))
        win = (slice(max(z0 - 14, 0), z1 + 15), slice(max(x0 - 14, 0), x1 + 15))
        px, pz = X[win], Z[win]
        out_x = np.maximum(np.maximum(x0 - px, px - x1), 0)
        out_z = np.maximum(np.maximum(z0 - pz, pz - z1), 0)
        for side, dist in ((sides[0], np.hypot(px - x0, out_z)), (sides[2], np.hypot(px - x1, out_z)),
                           (sides[1], np.hypot(pz - z0, out_x)), (sides[3], np.hypot(pz - z1, out_x))):
            streets[win] = np.minimum(streets[win], dist - side)
    # Grade well past the outer streets, so both sides of them can slope down to a ditch.
    away = np.full((N, N), 999.0)
    for x0, z0, x1, z1 in blocks:
        away = np.minimum(away, np.hypot(np.maximum(np.maximum(x0 - X, X - x1), 0), np.maximum(np.maximum(z0 - Z, Z - z1), 0)))
    apron = ss(85, 24, away) * ss(1.1, 1.6, rd) * ss(2.6, 5.0, river_d / river_w) * ss(0.5, 0.1, RIM)
    h = h * (1 - apron) + graded * apron
    h_smooth = blur(h, 14)
    # Country roads end at the city's outer streets; only the highway passes it.
    inside = zone > 0
    e = np.where(inside, 99.0, e)
    e = np.minimum(e, np.where(inside & (X > HWY_X + 9), 99.0, e_hwy))
    e = np.minimum(e, streets)

    # Craters inside the city each get the nearest big block as a crater park.
    parks = set()
    for q in sorted(in_town, key=lambda t: -t[2]):
        free = [i for i in range(len(blocks)) if i not in parks]
        def score(i):
            x0, z0, x1, z1 = blocks[i]
            room = (min(x1 - x0, z1 - z0) / 2 - 14) / 1.95
            return np.hypot((x0 + x1) / 2 - q[0], (z0 + z1) / 2 - q[1]) + 8 * max(q[2] - room, 0)
        i = min(free, key=score)
        x0, z0, x1, z1 = blocks[i]
        room = (min(x1 - x0, z1 - z0) / 2 - 14) / 1.95
        r = min(q[2], room)
        outside.append(((x0 + x1) // 2, (z0 + z1) // 2, r, q[3] * r / q[2], False))
        parks.add(i)
    CRATERS[:] = outside
    crater_parks = len(parks)
    rest = [i for i in range(len(blocks)) if i not in parks]
    parks |= set(rng.choice(rest, round(GREEN_SHARE * len(rest)), replace=False).tolist())
    e = np.maximum(e, (0.85 - ok) * 25)                        # ends short of the river and ridges
    e = blur(np.minimum(e, 12), 1.0)                          # rounds corners and junctions
    # Drop street scraps that aren't connected to the highway.
    open_ = e < 0.5
    kept = open_ & (np.abs(X - hwy_x(Z)) < 4)
    count = 0
    while kept.sum() > count:
        count = kept.sum()
        for _ in range(12):
            g = kept.copy()
            g[1:] |= kept[:-1]; g[:-1] |= kept[1:]; g[:, 1:] |= kept[:, :-1]; g[:, :-1] |= kept[:, 1:]
            kept = g & open_
    reach = kept
    for _ in range(9):
        g = reach.copy()
        g[1:] |= reach[:-1]; g[:-1] |= reach[1:]; g[:, 1:] |= reach[:, :-1]; g[:, :-1] |= reach[:, 1:]
        reach = g
    e = np.where(reach, e, 12.0)
    built = ss(8.0, 4.0, e) * ss(0.4, 0.8, ok)
    edge_fade = ss(8.0, 7.5, e) * ss(0.4, 0.8, ok)
    h = np.where(zone > 0, h_smooth, h)
    h = h * (1 - built) + h_smooth * built + road_profile(e, 0.25) * edge_fade

    # Slabs: perfectly level, a step above the grass around them.
    SLABS.clear()
    turn = 0
    for i, (x0, z0, x1, z1) in enumerate(blocks):
        if i in parks:
            continue
        m = VERGE
        kind, rects = slab_shape(rng, turn, x0 + m, z0 + m, x1 - m, z1 - m)
        turn += kind != "twin_square"
        mask = np.zeros((N, N), bool)
        for a, b, c, d in rects:
            mask[b:d + 1, a:c + 1] = True
        y = float(h_smooth[mask].max()) + 0.25
        h[mask] = y
        zone[mask] = 2
        groups = [[q] for q in rects] if kind == "twin_square" else [rects]
        for g in groups:
            a, b = min(q[0] for q in g), min(q[1] for q in g)
            c, d = max(q[2] for q in g), max(q[3] for q in g)
            SLABS.append({"name": "Slab%02d" % (len(SLABS) + 1), "shape": "square" if kind == "twin_square" else str(kind),
                          "x": (a + c) / 2, "z": (b + d) / 2, "y": y, "width": c - a, "depth": d - b,
                          "rects": [list(map(float, q)) for q in g]})
    kinds = [q["shape"] for q in SLABS]
    print("CHECK blocks:", len(blocks), "| green:", len(parks), "of which crater parks:", crater_parks,
          "| slabs:", len(SLABS), {k: kinds.count(k) for k in sorted(set(kinds))})
    return h, e, zone


# ------------------------------------------------------------------ craters

CRATERS = [
    # x,    z,  radius, depth, pond?   (design pixels = metres, at S = 2)
    (1010, 530, 40, 9.0, False),   # direct hit on downtown
    (920, 440, 14, 4.0, False),    # smaller hits around town
    (1100, 630, 16, 4.5, False),
    (905, 610, 12, 3.5, False),
    (910, 800, 26, 7.0, True),     # pond
    (1120, 940, 26, 6.0, True),    # pond; clear of the river
    (1000, 1245, 24, 6.0, False),
    (800, 760, 16, 4.0, False),    # on the hogback toe
    (1180, 1260, 20, 5.0, False),
]


def carve_craters(h):
    lumps = fbm_m(20, 90, 1.5, 40)
    rough = fbm_m(30, 120, 1.2, 41)
    mask = np.zeros((N, N))
    ponds = []
    for k, (cx, cz, r, depth, pond) in enumerate(CRATERS):
        rr = np.random.default_rng(SEED + 100 + k)
        ang, el = rr.uniform(0, np.pi), rr.uniform(1.0, 1.3)       # oblique-impact oval
        dx, dz = X - cx, Z - cz
        ax = (dx * np.cos(ang) + dz * np.sin(ang)) / el
        az = -dx * np.sin(ang) + dz * np.cos(ang)
        th = np.arctan2(az, ax)
        rmod = 1 + sum(rr.uniform(0.04, 0.09) / n ** 0.9 * np.sin(n * th + rr.uniform(0, 6.28)) for n in range(2, 6))
        rimv = 1 + sum(rr.uniform(0.1, 0.25) * np.sin(n * th + rr.uniform(0, 6.28)) for n in range(1, 5))
        d = np.hypot(ax, az) / (r * rmod) + rough * 0.03
        win = np.hypot(dx, dz) < r * 1.5
        ground = float(np.median(h[win]))
        bowl = np.where(d < 1, -depth * (1 - np.clip(d, 0, 1) ** 2.4), 0)
        rim = 0.3 * depth * rimv * np.exp(-((d - 1) / 0.3) ** 2)
        ejecta = np.maximum(lumps, 0) * ss(2.5, 1.1, d) * (d > 1) * depth * 0.15
        flat = ss(1.7, 0.85, d)
        h = h * (1 - flat) + (ground + bowl + rim) * flat + ejecta
        mask = np.maximum(mask, ss(2.1, 0.7, d))
        if pond:
            ponds.append({"x": cx - N / 2, "z": cz - N / 2, "level": ground - depth * 0.45,
                          "radius": r * el * 1.15, "px": cx, "pz": cz})
    return h, mask, ponds


# ------------------------------------------------------------------ texturing

def texture(h, crater_mask, ponds, river_d, river_w, river_wl, rd, res_level,
            road, paved):
    gz, gx = np.gradient(h)
    slope = np.hypot(gx, gz)
    patch = fbm_m(4, 40, 1.8, 50) * 0.5 + 0.5
    streak = fbm_m(10, 80, 1.2, 51) * 0.5 + 0.5

    base = np.full((N, N), GRASS)
    over = np.full((N, N), DIRT)
    blend = ss(0.45, 0.8, patch) * 0.7
    blend = np.maximum(blend, ss(0.25, 0.55, slope) * 0.9)

    def put(m, b, o, bl):
        nonlocal base, over, blend
        base = np.where(m, b, base)
        over = np.where(m, o, over)
        blend = np.where(m, bl, blend)

    # City: clean grass in the blocks, concrete slabs.
    put(paved == 1, GRASS, DIRT, 0.25 * ss(0.5, 0.8, streak))
    put(paved == 2, CONCRETE, DIRT, np.zeros((N, N)))
    # Roads: both sides of each edge share a texture so the blend is continuous:
    # asphalt -> dirt shoulder -> whatever the ground is.
    ragged = road + (streak - 0.5) * 0.9
    shoulder = (ragged >= 1.2) & (ragged < 4.5)
    put(shoulder & (base == GRASS), DIRT, GRASS, ss(1.6, 4.5, ragged))
    put(ragged < 1.2, ASPHALT, DIRT, np.maximum(ss(-0.6, 1.2, ragged), 0.18 * ss(0.7, 0.9, streak)))
    # Craters.
    in_c = crater_mask > 0.5
    put(in_c, DIRT, GRASS, ss(0.9, 0.5, crater_mask) * 0.7 * ss(0.4, 0.7, streak))

    # Rock: steep or high.
    rocky = (slope > 0.65) | (h > 120 * HS + streak * 25)
    put(rocky, ROCK, DIRT, ss(1.1, 0.65, slope) * 0.6 * (h < 120 * HS))
    trans = ~rocky & (slope > 0.45)
    over = np.where(trans, ROCK, over)
    blend = np.where(trans, ss(0.45, 0.65, slope), blend)

    # Water: river, reservoir, crater ponds.
    level = np.full((N, N), -1e9)
    near_river = river_d < river_w * 3
    level = np.where(near_river, river_wl, level)
    level = np.where(rd < 0.95, res_level, level)
    for p in ponds:
        level = np.where(np.hypot(X - p["px"], Z - p["pz"]) < p["radius"] * 1.3, p["level"], level)
    above = h - level
    wet = above < 0.4
    put(wet, SLUDGE, DIRT, ss(0.0, 0.4, above) * 0.6)
    shore = ~wet & (above < 1.4)
    put(shore, DIRT, SLUDGE, ss(1.4, 0.4, above) * 0.8)

    b = np.clip(blend * 255, 0, 255).astype(np.uint32)
    ctrl = ((base.astype(np.uint32) & 0x1F) << 27) | ((over.astype(np.uint32) & 0x1F) << 22) | (b << 14)
    return ctrl, base, over, blend


# ------------------------------------------------------------------ main

def lake_strips(ox, oz, step=2):
    """Rectangles [x0, z0, x1, z1] covering the lake plus a few metres under its banks."""
    m = (lake_sd() < 8)[::step, ::step]
    out = []
    for r in np.nonzero(m.any(1))[0]:
        e = np.flatnonzero(np.diff(np.concatenate([[0], m[r].astype(int), [0]])))
        out += [[a * step - ox, r * step - oz, b * step - ox, (r + 1) * step - oz]
                for a, b in zip(e[::2].tolist(), e[1::2].tolist())]
    return [[float(q) for q in t] for t in out]


def main():
    if (OUT.parents[3] / "worlds" / "colorado" / "LOCKED").exists():
        raise SystemExit("The Colorado map is permanent (see worlds/colorado/LOCKED). Use edit_area.gd instead.")
    OUT.mkdir(parents=True, exist_ok=True)
    mtn = front_range()
    h = plains() + mtn
    h = foothills(h)
    h = blur(h, SMOOTH)              # rounds off ridges, hogbacks and mesa rims
    global RIM
    h, RIM = border_rim(h)
    h, river_d, river_w, river_wl, rd, res_level, river = carve_river(h)
    h, road, paved = develop(h, river_d, river_w, rd)      # paved: 1 = city green, 2 = slab
    intact = h.copy()
    h, crater_mask, ponds = carve_craters(h)
    protect = np.maximum((paved > 0) * ss(9.5, 7.5, road), paved == 2)     # city roads and slabs stay whole
    h = h * (1 - protect) + intact * protect
    crater_mask = crater_mask * (1 - protect)
    print("CHECK slab flatness (max-min m):", round(max(
        max(float(np.ptp(h[int(q[1]):int(q[3]) + 1, int(q[0]):int(q[2]) + 1])) for q in t["rects"]) for t in SLABS), 4))
    flags = road < 0
    print("CHECK road px inside a slab:", int((flags & (paved == 2)).sum()), "| road px in craters:", int((flags & (crater_mask > 0.5)).sum()))
    south = int(((road < 0) & (NORTH_BANK == 0)).sum())
    site = (paved > 0.5) & (crater_mask < 0.01)
    gz, gx = np.gradient(blur(h, 4))
    print("CHECK road px south of river:", south, "| nearest road to water (m):",
          round(float((river_d - river_w)[road < 0].min()), 1), "| city mean slope %:",
          round(float(np.hypot(gx, gz)[site].mean() * 100), 2))
    def med(lo, hi):
        m = (road >= lo) & (road < hi) & site
        return round(float(np.median((h - blur(h, 14))[m])), 2)
    print("CHECK city height vs surroundings: center", med(-5, -2.2), "edge", med(-0.6, 0), "ditch", med(4.0, 5.0))
    ctrl, base, over, blend = texture(h, crater_mask, ponds, river_d, river_w, river_wl, rd,
                                             res_level, road, paved)

    # Crop to the final world window.
    win = (slice(CROP_Z0, CROP_Z0 + CROP_N), slice(CROP_X0, CROP_X0 + CROP_N))
    h, ctrl, base, over, blend = h[win], ctrl[win], base[win], over[win], blend[win]
    ox, oz = CROP_X0 + CROP_N / 2, CROP_Z0 + CROP_N / 2      # world origin in design pixels
    river = [p for p in river if CROP_X0 <= p["x"] < CROP_X0 + CROP_N and CROP_Z0 <= p["z"] < CROP_Z0 + CROP_N]
    for p in ponds:
        p["x"], p["z"] = p["px"] - ox, p["pz"] - oz

    h.astype("<f4").tofile(OUT / "heightmap.r32")
    ctrl.astype("<u4").tofile(OUT / "control.r32")
    info = {
        "size": CROP_N,
        "region_size": REGION,
        "scene": "res://worlds/colorado/colorado.tscn",
        "data_dir": "res://worlds/colorado/terrain_data",
        "lakes": [{"level": res_level, "strips": lake_strips(ox, oz)}],
        "ponds": [{k: p[k] for k in ("x", "z", "level", "radius")} for p in ponds],
        "river": [{"x": p["x"] - ox, "z": p["z"] - oz, "y": p["y"], "w": p["w"]} for p in river],
        "world_background": "none",
        "fog_density": 0.0017,
        "camera": {"pos": [610 * S - ox, 110, 545 * S - oz], "target": [100 * S - ox, 80, 300 * S - oz]},
        "height_min": float(h.min()), "height_max": float(h.max()),
    }
    (OUT / "world.json").write_text(json.dumps(info, indent=1))
    # Building plots: centre, level height and outline (x0, z0, x1, z1) in world coordinates.
    slabs = [dict(t, x=t["x"] - ox, z=t["z"] - oz,
                  rects=[[q[0] - ox, q[1] - oz, q[2] - ox, q[3] - oz] for q in t["rects"]]) for t in SLABS]
    (OUT.parents[3] / "worlds" / "colorado" / "slabs.json").write_text(json.dumps(slabs, indent=1))

    gz, gx = np.gradient(h)
    shade = np.clip(0.6 + (gx - gz) * 0.8, 0, 1)
    hn = (h - h.min()) / (h.max() - h.min())
    Image.fromarray((np.dstack([hn * shade] * 3) * 255).astype(np.uint8)).save(OUT / "preview_height.png")
    pal = np.array([[150, 140, 50], [110, 85, 60], [130, 130, 130], [60, 110, 20], [45, 45, 48], [165, 163, 155]], float)
    tex = pal[base] * (1 - blend[..., None]) + pal[over] * blend[..., None]
    tex *= shade[..., None] * 0.8 + 0.4
    Image.fromarray(np.clip(tex, 0, 255).astype(np.uint8)).save(OUT / "preview_textures.png")
    print({k: v for k, v in info.items() if k not in ("river", "lakes")})
    print("river points:", len(river))


if __name__ == "__main__":
    main()
