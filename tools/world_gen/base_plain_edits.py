"""Levels the whole lowland around the home base out to the foot of the mountains.

The foot is where the rock texture (the cliffs, with their brown rim) begins. Every
non-rock vertex connected to the depot, south of the river and west of the lake, is set
to the depot's ground height; the last FOOT_BLEND metres before the rock ease back up to
the natural ground, so the cliffs keep their base instead of becoming taller walls.
Where that ease-up comes out steep it is painted like the rest of the range: rock on the
steep faces with a brown dirt band along the foot.
Kept as they are:
  * the rock: the mountain range, and the cliff ring of the flat-topped mountain to the
    south-west with everything inside it (a future building site),
  * the river and the lake (a strip along their banks too),
  * the bridge approach (bridge_v2_edits.py),
  * ground east of EAST_X (no mountains there; eased back over EAST_BLEND), and west of
    the western rock band at WEST_X (the plain would leak through a gap in it).

Writes tools/world_gen/edits/base_plain.json + base_plain_heights.f32:
    tools/texture_gen/.venv/Scripts/python tools/world_gen/base_plain_edits.py [--preview]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
MAPS = ROOT / "tools" / "city_gen" / "out" / "maps"
OUT = ROOT / "tools" / "world_gen" / "edits" / "base_plain.json"
N = 1280

BASE = (185.0, 330.0)
BASE_Y = 12.95
ROCK = 2                         # terrain texture id
ROCK_MIN = 0.35                  # rock share that counts as mountain
FOOT_BLEND = 30.0                # ease up to the cliff foot over this distance
WATER_KEEP, WATER_BLEND = 4.0, 12.0
EAST_X, EAST_BLEND = 290.0, 30.0
WEST_X, WEST_BLEND = -95.0, 30.0   # the western rock band (it has a gap: don't run through it)
BOX = (-130, 340, 150, 600)      # x0, x1, z0, z1: the area considered (every blend ends inside)
BRIDGE_SW_FOOT = (149.45, 251.30)
BRIDGE_KEEP = 20.0


def ss(e0, e1, v):
    k = np.clip((v - e0) / (e1 - e0), 0, 1)
    return k * k * (3 - 2 * k)


def main():
    h = np.fromfile(MAPS / "height.f32", np.float32).reshape(N, N)
    t = np.fromfile(MAPS / "texture.u8", np.uint8).reshape(N, N, 3)
    x0, x1, z0, z1 = BOX
    sl = np.s_[z0 + 640:z1 + 640, x0 + 640:x1 + 640]
    hz = h[sl].astype(np.float64)
    base, over, blend = t[sl][..., 0], t[sl][..., 1], t[sl][..., 2] / 255.0
    rock_share = np.where(base == ROCK, 1 - blend, 0) + np.where(over == ROCK, blend, 0)
    rock = ndimage.binary_dilation(rock_share >= ROCK_MIN, iterations=2)
    water = (base == 3) | ((over == 3) & (blend > 0.5))
    zz, xx = np.mgrid[z0:z1, x0:x1]

    # The lowland: non-rock, non-water ground connected to the depot.
    free = ~rock & ~water
    lab, _ = ndimage.label(free)
    bi, bj = int(BASE[1]) - z0, int(BASE[0]) - x0
    plain = lab == lab[bi, bj]

    wgt = plain.astype(np.float64)
    wgt *= ss(0, FOOT_BLEND, ndimage.distance_transform_edt(~rock))
    wgt *= ss(WATER_KEEP, WATER_BLEND, ndimage.distance_transform_edt(~water))
    wgt *= 1 - ss(EAST_X, EAST_X + EAST_BLEND, xx)
    wgt *= ss(WEST_X, WEST_X + WEST_BLEND, xx)
    # On the west side the hills have no rock band, so the plain ends where the ground
    # starts to climb: follow the natural contour instead of a straight line.
    climb = ndimage.gaussian_filter(1 - ss(4.0, 13.0, hz - BASE_Y), 3.0)
    wgt *= climb + (1 - climb) * ss(-10.0, 40.0, xx)
    wgt *= ss(BRIDGE_KEEP * 0.6, BRIDGE_KEEP, np.hypot(xx - BRIDGE_SW_FOOT[0], zz - BRIDGE_SW_FOOT[1]))
    new = hz + (BASE_Y - hz) * wgt
    change = new - hz
    edited = np.abs(change) > 1e-3
    out = np.where(edited, new, np.nan).astype(np.float32)
    path = OUT.parent / "base_plain_heights.f32"
    out.tofile(path)

    # Paint the new slopes: rock overlay on steep faces, dirt along their foot.
    gz, gx = np.gradient(new)
    slope = np.hypot(gx, gz)
    rock_w = ss(0.45, 0.8, slope)
    near_steep = ndimage.distance_transform_edt(slope < 0.45) < 4.0
    dirt_w = np.maximum(ss(0.12, 0.3, slope), near_steep * 0.85) * (1 - rock_w)
    paint = edited & ((rock_w > 0.05) | (dirt_w > 0.05)) & ~water
    ctrl = np.full(hz.shape + (3,), 255, np.uint8)
    ctrl[..., 0] = np.where(paint, base, 255)
    ctrl[..., 1] = np.where(rock_w >= dirt_w, ROCK, 1)
    ctrl[..., 2] = (np.clip(np.maximum(rock_w, dirt_w), 0, 1) * 255).astype(np.uint8)
    ctrl[~paint] = 255
    cpath = OUT.parent / "base_plain_controls.u8"
    ctrl.tofile(cpath)
    OUT.write_text(json.dumps([{"op": "maps", "x": x0, "z": z0, "w": x1 - x0, "d": z1 - z0,
                                "heights": str(path).replace("\\", "/"),
                                "controls": str(cpath).replace("\\", "/")}], indent=1))
    print("painted %d vertices (rock / dirt foot)" % paint.sum())
    print("level area %.0f m2; changed %d vertices; largest raise %.2f m, largest cut %.2f m" % (
        (wgt > 0.999).sum(), np.isfinite(out).sum(), change.max(), -change.min()))

    if "--preview" in sys.argv:
        from PIL import Image
        img = np.zeros(hz.shape + (3,))
        img[...] = 0.35 + 0.5 * np.clip((hz - 8) / 40, 0, 1)[..., None]
        img[rock] = [0.55, 0.5, 0.45]
        img[water] = [0.2, 0.5, 0.3]
        img = img * (1 - wgt[..., None] * 0.6) + np.array([0.9, 0.3, 0.2]) * wgt[..., None] * 0.6
        img[max(bi - 3, 0):bi + 3, max(bj - 3, 0):bj + 3] = [1, 1, 0]
        Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize(
            ((x1 - x0) * 2, (z1 - z0) * 2), Image.NEAREST).save(sys.argv[sys.argv.index("--preview") + 1])


main()
