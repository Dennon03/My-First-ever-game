"""Moves the river bridge closer to the depot and smooths the roads to it.

1. Restores the terrain the first bridge (home_base_edits.py) graded and painted, from a
   map export of the backup taken before it (tools/city_gen/out/maps_before_home_base,
   made with export_maps.gd --data=...). Pixels the street leveling or the depot pad
   changed since then are left alone.
2. Grades approaches for the new crossing (river point 118, turned 20 degrees toward
   the depot so the road needs less of a turn).
3. Paints the roads as smooth curves: bridge -> depot apron (arriving straight on the
   door axis) and bridge -> the city street at (211, 173).

Writes tools/world_gen/edits/bridge_v2.json (+ the restore maps next to it):
    tools/texture_gen/.venv/Scripts/python tools/world_gen/bridge_v2_edits.py
Then dry-run / apply it with edit_area.gd and re-export the maps.
"""
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
NOW = ROOT / "tools" / "city_gen" / "out" / "maps"
BEFORE = ROOT / "tools" / "city_gen" / "out" / "maps_before_home_base"
LEVEL = ROOT / "tools" / "city_gen" / "out" / "level" / "edits.json"
OLD_EDITS = ROOT / "tools" / "world_gen" / "edits" / "home_base.json"
OUT = ROOT / "tools" / "world_gen" / "edits" / "bridge_v2.json"
N = 1280

BASE = (185.0, 330.0)
BASE_YAW = math.radians(-149.7)
PAD_V2 = (182.48, 325.68)                # home_base_v2.json pad centre
CITY_END = (211.0, 173.0)                # where the road meets the city street
CITY_DIR = (0.949, -0.316)               # heading into the street there
HALF = 17.0                              # bridge half length (river_bridge.py L)
RAMP = 4.5                               # model approach ramp past each end
SKEW = math.radians(-20)                 # turn the crossing toward the depot
RIVER_POINT = 118


def load(d):
    h = np.fromfile(d / "height.f32", np.float32).reshape(N, N)
    t = np.fromfile(d / "texture.u8", np.uint8).reshape(N, N, 3)
    return h, t


def disc(mask, x, z, r):
    j0, j1 = int(z - r) + 640, int(z + r) + 642
    i0, i1 = int(x - r) + 640, int(x + r) + 642
    zz, xx = np.mgrid[j0:j1, i0:i1]
    mask[j0:j1, i0:i1] |= (xx - 640 - x) ** 2 + (zz - 640 - z) ** 2 <= r * r


def bezier(p0, t0, p3, t3, step=1.5):
    k = math.dist(p0, p3) * 0.4
    p1 = (p0[0] + t0[0] * k, p0[1] + t0[1] * k)
    p2 = (p3[0] - t3[0] * k, p3[1] - t3[1] * k)
    n = max(int(math.dist(p0, p3) * 1.3 / step), 2)
    out = []
    for i in range(n + 1):
        u = i / n
        a, b, c, d = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def main():
    h_now, t_now = load(NOW)
    h_old, t_old = load(BEFORE)

    # --- 1. restore what the first bridge changed ------------------------------
    hmask = np.zeros((N, N), bool)
    tmask = np.zeros((N, N), bool)
    for e in json.loads(OLD_EDITS.read_text()):
        if math.dist((e["x"], e["z"]), BASE) < 40:
            continue                                     # the depot pad: keep
        if e["op"] in ("flatten", "smooth"):
            disc(hmask, e["x"], e["z"], e["radius"] + 1)
        elif e["op"] == "paint":
            disc(tmask, e["x"], e["z"], e["radius"] + 1)
    keep = np.zeros((N, N), bool)
    disc(keep, PAD_V2[0], PAD_V2[1], 36)                 # depot pad v2 (and its dirt)
    disc(keep, CITY_END[0], CITY_END[1], 14)             # where the track meets the street
    lv = json.loads(LEVEL.read_text())
    for e in lv:                                         # the street leveling block
        if e["op"] == "maps":
            w, d = int(e["w"]), int(e["d"])
            hs = np.fromfile(e["heights"].replace("res://", str(ROOT) + "/"), np.float32).reshape(d, w)
            ts = np.fromfile(e["textures"].replace("res://", str(ROOT) + "/"), np.uint8).reshape(d, w)
            j0, i0 = int(e["z"]) + 640, int(e["x"]) + 640
            keep[j0:j0 + d, i0:i0 + w] |= ~np.isnan(hs) | (ts != 255)
    hmask &= ~keep & (np.abs(h_now - h_old) > 1e-4)
    tmask &= ~keep & np.any(t_now != t_old, axis=2)
    h_fix = h_now.copy()
    h_fix[hmask] = h_old[hmask]
    any_mask = hmask | tmask
    js, is_ = np.nonzero(any_mask)
    j0, j1, i0, i1 = js.min(), js.max() + 1, is_.min(), is_.max() + 1
    heights = np.where(hmask, h_old, np.nan)[j0:j1, i0:i1].astype(np.float32)
    controls = np.where(tmask[..., None], t_old, 255)[j0:j1, i0:i1].astype(np.uint8)
    out_dir = OUT.parent
    heights.tofile(out_dir / "bridge_v2_restore_heights.f32")
    controls.tofile(out_dir / "bridge_v2_restore_controls.u8")
    edits = [{"op": "maps", "x": int(i0) - 640, "z": int(j0) - 640, "w": int(i1 - i0), "d": int(j1 - j0),
              "heights": str(out_dir / "bridge_v2_restore_heights.f32").replace("\\", "/"),
              "controls": str(out_dir / "bridge_v2_restore_controls.u8").replace("\\", "/")}]
    print("restore: %d height px, %d texture px, block %dx%d" % (hmask.sum(), tmask.sum(), i1 - i0, j1 - j0))

    def height(x, z):
        return float(h_fix[int(round(z)) + 640, int(round(x)) + 640])

    # --- 2. the new crossing -----------------------------------------------------
    river = json.loads((ROOT / "tools/world_gen/out/colorado/world.json").read_text())["river"]
    p, q = river[RIVER_POINT], river[RIVER_POINT + 1]
    rx, rz = q["x"] - p["x"], q["z"] - p["z"]
    n = math.hypot(rx, rz)
    px, pz = -rz / n, rx / n                                   # across the river, NE -> SW
    dx = px * math.cos(SKEW) - pz * math.sin(SKEW)
    dz = px * math.sin(SKEW) + pz * math.cos(SKEW)
    cx, cz = p["x"], p["z"]

    def along(d):
        return cx + dx * d, cz + dz * d

    foot = [height(*along(s * (HALF + RAMP))) for s in (-1, 1)]
    deck = round(max(foot) + 1.0, 2)                           # ramps dip 1.2 m to the feet
    for s in (-1, 1):
        x, z = along(s * (HALF + 9))
        edits.append({"op": "smooth", "x": round(x, 2), "z": round(z, 2), "radius": 7, "falloff": 4, "strength": 0.6})
    for s in (-1, 1):
        far = height(*along(s * 32))
        for i in range(-2, 16):
            d = s * (HALF + i)
            t = min(max((abs(d) - HALF - 2) / 12, 0), 1)
            target = deck - 0.3 if i < 0 else deck - 0.03 + (far - deck) * t
            x, z = along(d)
            edits.append({"op": "flatten", "x": round(x, 2), "z": round(z, 2), "radius": 4.5, "falloff": 2.0,
                          "height": round(target, 3)})

    # --- 3. roads -----------------------------------------------------------------
    fx, fz = math.sin(BASE_YAW), math.cos(BASE_YAW)           # depot front (+Z) in the world
    apron = (BASE[0] + fx * 24, BASE[1] + fz * 24)            # just past the apron's edge
    sw_foot = along(HALF + RAMP)
    ne_foot = along(-(HALF + RAMP))
    to_base = bezier(sw_foot, (dx, dz), apron, (-fx, -fz))
    to_city = bezier(ne_foot, (-dx, -dz), CITY_END, CITY_DIR)
    for x, z in to_base + to_city:
        edits.append({"op": "paint", "x": round(x, 2), "z": round(z, 2), "radius": 2.6, "falloff": 1.2,
                      "texture": "dirt"})

    def max_turn(pts):
        worst = 0.0
        for a, b, c in zip(pts, pts[1:], pts[2:]):
            u = (b[0] - a[0], b[1] - a[1]); v = (c[0] - b[0], c[1] - b[1])
            ang = abs(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])))
            worst = max(worst, ang / max(math.dist(a, b), 1e-6))
        return worst

    OUT.write_text(json.dumps(edits, indent=1))
    yaw = math.atan2(dx, dz)
    print("%d edits -> %s" % (len(edits), OUT))
    print("bridge: position (%.3f, %.2f, %.3f)  rotation_y %.4f  dir (%.4f, %.4f)" % (cx, deck, cz, yaw, dx, dz))
    print("ramp feet heights NE %.2f SW %.2f; road lengths: to depot %.0f m, to city %.0f m" % (
        foot[0], foot[1], sum(math.dist(a, b) for a, b in zip(to_base, to_base[1:])),
        sum(math.dist(a, b) for a, b in zip(to_city, to_city[1:]))))
    print("sharpest bend: to depot %.1f deg/m, to city %.1f deg/m" % (max_turn(to_base), max_turn(to_city)))


main()
