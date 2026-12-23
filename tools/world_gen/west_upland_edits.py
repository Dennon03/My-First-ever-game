"""Removes the long upland between the levelled plain and the western/southern mountains.

Runs on the terrain as it is after base_plain_edits.py. Every vertex of the upland that is
not part of the mountains (the big rock bodies) and not water is set to the plain's height;
the last FOOT_BLEND metres before the mountain rock ease back up to the natural ground.
The small rock outcrops on the upland itself are levelled too. New steep slopes are
painted like the range: rock on the faces, a brown dirt band along the foot.

Writes tools/world_gen/edits/west_upland.json + west_upland_heights.f32/_controls.u8:
    tools/texture_gen/.venv/Scripts/python tools/world_gen/west_upland_edits.py [--preview <png>]
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
MAPS = ROOT / "tools" / "city_gen" / "out" / "maps"
OUT = ROOT / "tools" / "world_gen" / "edits" / "west_upland.json"
N = 1280

SEED = (30.0, 330.0)             # a point on the levelled plain
BASE_Y = 12.95
ROCK = 2
ROCK_MIN = 0.35
MOUNTAIN_MIN = 3000              # rock bodies at least this many vertices are mountains
FOOT_BLEND = 40.0
MAX_CUT = 38.0                   # higher ground belongs to the mountains
WATER_KEEP, WATER_BLEND = 4.0, 12.0
EDGE_BLEND = 20.0                # fade at the box edges
EAST_X0, EAST_X1 = 40.0, 58.0    # stay clear of the flat-topped mountain's cliff ring
BOX = (-250, 60, 80, 620)        # x0, x1, z0, z1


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
    rock = rock_share >= ROCK_MIN
    # Mountains are broad: thin rock bands (the stripe along the upland's crest) drop out.
    rock = ndimage.binary_opening(rock, iterations=6)
    lab, n = ndimage.label(rock)
    sizes = ndimage.sum(rock, lab, range(1, n + 1))
    mountain = np.isin(lab, 1 + np.flatnonzero(sizes >= MOUNTAIN_MIN))
    mountain = ndimage.binary_dilation(mountain, iterations=2)
    water = (base == 3) | ((over == 3) & (blend > 0.5))
    zz, xx = np.mgrid[z0:z1, x0:x1]

    # Ground already up at mountain height (high valleys inside the range) is mountain too.
    free = ~mountain & ~water & (hz < BASE_Y + MAX_CUT)
    lab, _ = ndimage.label(free)
    si, sj = int(SEED[1]) - z0, int(SEED[0]) - x0
    upland = lab == lab[si, sj]

    wgt = upland.astype(np.float64)
    wgt *= ss(0, FOOT_BLEND, ndimage.distance_transform_edt(upland | water))   # to any kept ground
    wgt *= ss(WATER_KEEP, WATER_BLEND, ndimage.distance_transform_edt(~water))
    edge = np.minimum.reduce([xx - x0, x1 - 1 - xx, zz - z0, z1 - 1 - zz]).astype(float)
    wgt *= ss(0, EDGE_BLEND, edge)
    wgt *= 1 - ss(EAST_X0, EAST_X1, xx)
    new = hz + (BASE_Y - hz) * wgt
    change = new - hz
    edited = np.abs(change) > 1e-3
    out = np.where(edited, new, np.nan).astype(np.float32)
    path = OUT.parent / "west_upland_heights.f32"
    out.tofile(path)

    # Paint: rock on steep new faces, dirt along their foot; levelled outcrops become ground.
    gz, gx = np.gradient(new)
    slope = np.hypot(gx, gz)
    rock_w = ss(0.45, 0.8, slope)
    near_steep = ndimage.distance_transform_edt(slope < 0.45) < 4.0
    dirt_w = np.maximum(ss(0.12, 0.3, slope), near_steep * 0.85) * (1 - rock_w)
    flat_outcrop = edited & (rock_share > 0.05) & ~mountain & (rock_w < 0.05)
    paint = edited & ((rock_w > 0.05) | (dirt_w > 0.05) | flat_outcrop) & ~water
    new_base = np.where(flat_outcrop & (base == ROCK), 0, base)
    ctrl = np.full(hz.shape + (3,), 255, np.uint8)
    ctrl[..., 0] = new_base
    ctrl[..., 1] = np.where(rock_w >= dirt_w, ROCK, 1)
    w = np.maximum(rock_w, dirt_w)
    w = np.where(flat_outcrop & (dirt_w < 0.05), 0, w)
    ctrl[..., 2] = (np.clip(w, 0, 1) * 255).astype(np.uint8)
    ctrl[~paint] = 255
    cpath = OUT.parent / "west_upland_controls.u8"
    ctrl.tofile(cpath)
    OUT.write_text(json.dumps([{"op": "maps", "x": x0, "z": z0, "w": x1 - x0, "d": z1 - z0,
                                "heights": str(path).replace("\\", "/"),
                                "controls": str(cpath).replace("\\", "/")}], indent=1))
    print("painted %d vertices" % paint.sum())
    print("level area %.0f m2; changed %d vertices; largest raise %.2f m, largest cut %.2f m" % (
        (wgt > 0.999).sum(), edited.sum(), change.max(), -change.min()))

    if "--preview" in sys.argv:
        from PIL import Image
        img = np.zeros(hz.shape + (3,))
        img[...] = 0.35 + 0.5 * np.clip((hz - 8) / 60, 0, 1)[..., None]
        img[mountain] = [0.55, 0.5, 0.45]
        img[water] = [0.2, 0.5, 0.3]
        img = img * (1 - wgt[..., None] * 0.6) + np.array([0.9, 0.3, 0.2]) * wgt[..., None] * 0.6
        img[max(si - 3, 0):si + 3, max(sj - 3, 0):sj + 3] = [1, 1, 0]
        Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize(
            ((x1 - x0) * 2, (z1 - z0) * 2), Image.NEAREST).save(sys.argv[sys.argv.index("--preview") + 1])


main()
