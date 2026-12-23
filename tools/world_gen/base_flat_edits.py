"""Levels the ground around the home base for future expansion.

Everything within FLAT metres of the depot is set to the depot's ground height, then
blended back into the natural terrain over BLEND metres. Kept out of it:
  * the river and the lake (and a strip along their banks, so the water stays put),
  * the bridge approaches (bridge_v2_edits.py),
  * the flat-topped mountain to the south-west (a future building site) and the ridge
    to the west: both are well outside FLAT + BLEND.

Writes one "maps" edit (tools/world_gen/edits/base_flat.json + base_flat_heights.f32):
    tools/texture_gen/.venv/Scripts/python tools/world_gen/base_flat_edits.py
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
MAPS = ROOT / "tools" / "city_gen" / "out" / "maps"
OUT = ROOT / "tools" / "world_gen" / "edits" / "base_flat.json"
N = 1280

BASE = (185.0, 330.0)
BASE_Y = 12.95
FLAT = 55.0            # level ground out to here
BLEND = 15.0           # then ease back into the terrain
WATER_KEEP = 4.0       # no change this close to water
WATER_BLEND = 12.0     # full effect from this far from water
BRIDGE_SW_FOOT = (149.45, 251.30)   # SW end of the bridge ramp (bridge_v2_edits.py)
BRIDGE_KEEP = 20.0


def main():
    h = np.fromfile(MAPS / "height.f32", np.float32).reshape(N, N)
    t = np.fromfile(MAPS / "texture.u8", np.uint8).reshape(N, N, 3)
    r = FLAT + BLEND + 1
    x0, z0 = int(BASE[0] - r), int(BASE[1] - r)
    w = d = int(2 * r) + 1
    sl = np.s_[z0 + 640:z0 + 640 + d, x0 + 640:x0 + 640 + w]
    hz = h[sl].astype(np.float64)
    zz, xx = np.mgrid[z0:z0 + d, x0:x0 + w]

    def ss(e0, e1, v):
        k = np.clip((v - e0) / (e1 - e0), 0, 1)
        return k * k * (3 - 2 * k)

    dist = np.hypot(xx - BASE[0], zz - BASE[1])
    wgt = 1 - ss(FLAT, FLAT + BLEND, dist)
    water = t[..., 0] == 3
    wd = ndimage.distance_transform_edt(~water)[sl]
    wgt *= ss(WATER_KEEP, WATER_BLEND, wd)
    wgt *= ss(BRIDGE_KEEP * 0.6, BRIDGE_KEEP, np.hypot(xx - BRIDGE_SW_FOOT[0], zz - BRIDGE_SW_FOOT[1]))
    new = hz + (BASE_Y - hz) * wgt
    change = new - hz
    out = np.where(np.abs(change) > 1e-3, new, np.nan).astype(np.float32)
    path = OUT.parent / "base_flat_heights.f32"
    out.tofile(path)
    OUT.write_text(json.dumps([{"op": "maps", "x": x0, "z": z0, "w": w, "d": d,
                                "heights": str(path).replace("\\", "/")}], indent=1))
    flat = wgt > 0.999
    print("level area %.0f m2 at %.2f; changed %d vertices" % (flat.sum(), BASE_Y, np.isfinite(out).sum()))
    print("largest raise %.2f m, largest cut %.2f m" % (change.max(), -change.min()))


main()
