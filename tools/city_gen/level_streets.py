"""Levels the city: streets meet the raised blocks with no curb step, gutter dip, driveway
ramp or roadside ditch.

Every block keeps the level raise_plots.py gave it (buildings sit on it); the ground
between blocks (streets, sidewalk strips, ditches) becomes the smoothest surface joining
the blocks on either side (a Laplace solve). Past the city's outer streets it eases into
the natural ground ROOM metres out. The ragged strip of dirt/blended paint between the
asphalt and the sidewalks is repainted: asphalt next to the street, concrete next to the
sidewalk; grass seams inside the blocks become concrete.

Writes tools/city_gen/out/level/ (heights.f32, textures.u8, edits.json) for edit_area.gd:
    tools/texture_gen/.venv/Scripts/python tools/city_gen/level_streets.py
    Godot_console.exe --headless --path . --script res://tools/world_gen/edit_area.gd -- --edits=res://tools/city_gen/out/level/edits.json [--apply]
"""
import json
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

OUT = Path(__file__).resolve().parent / "out"
N, HALF = 1280, 640
ASPHALT, CONCRETE = 4, 5
ROOM = 14            # metres past the street asphalt that may be reshaped


def top_texture(folder):
    t = np.fromfile(OUT / folder / "texture.u8", np.uint8).reshape(N, N, 3)
    return t, np.where(t[..., 2] >= 128, t[..., 1], t[..., 0])


def main():
    h = np.fromfile(OUT / "maps" / "height.f32", np.float32).reshape(N, N).astype(np.float64)
    _, before = top_texture("maps_before_city")
    raw_now, now = top_texture("maps")
    street = before == ASPHALT
    labels, n = ndi.label(street)                         # drop stray specks of asphalt paint
    sizes = ndi.sum(street, labels, range(1, n + 1))
    street = np.isin(labels, 1 + np.nonzero(sizes >= 2000)[0])

    # Blocks: the flatten rectangles raise_plots.py wrote (rect and level).
    level = np.full((N, N), np.nan)
    for e in json.load(open(OUT / "raise_edits.json")):
        if e["op"] != "flatten":
            continue
        x0 = int(np.ceil(e["x"] - e["half_x"])) + HALF
        x1 = int(np.floor(e["x"] + e["half_x"])) + HALF
        z0 = int(np.ceil(e["z"] - e["half_z"])) + HALF
        z1 = int(np.floor(e["z"] + e["half_z"])) + HALF
        level[z0:z1 + 1, x0:x1 + 1] = e["height"]
    block = ~np.isnan(level)

    dist = ndi.distance_transform_edt(~street)
    free = (dist <= ROOM) & ~block                       # reshaped by the solve
    zs, xs = np.nonzero(free | block)
    z0, z1, x0, x1 = zs.min() - 2, zs.max() + 3, xs.min() - 2, xs.max() + 3
    win = (slice(z0, z1), slice(x0, x1))
    u = np.where(block, level, h)[win]
    f = free[win]
    # Start from the nearest fixed value, then relax (red-black Gauss-Seidel, over-relaxed).
    _, (iz, ix) = ndi.distance_transform_edt(f, return_indices=True)
    u[f] = u[iz[f], ix[f]]
    jj, ii = np.indices(u.shape)
    colours = [f & ((jj + ii) % 2 == k) for k in (0, 1)]
    for it in range(3000):
        biggest = 0.0
        for m in colours:
            avg = 0.25 * (np.roll(u, 1, 0) + np.roll(u, -1, 0) + np.roll(u, 1, 1) + np.roll(u, -1, 1))
            step = (avg - u)[m]
            u[m] += 1.9 * step
            biggest = max(biggest, float(np.abs(step).max()))
        if it % 500 == 499:
            print("  iteration %d, largest change %.6f m" % (it + 1, biggest))

    heights = np.full(u.shape, np.nan, np.float32)
    heights[f] = u[f]
    b = block[win]
    heights[b] = u[b]                                    # also flattens old driveway ramps
    # Clean the paint between the street and the sidewalks.
    tex = np.full(u.shape, 255, np.uint8)
    near_street = (dist[win] <= 2.0) & ~block[win]
    n_top, n_raw = now[win], raw_now[win]
    messy = near_street & ((n_top != ASPHALT) & (n_top != CONCRETE) | ((n_raw[..., 2] > 0) & (n_raw[..., 2] < 255)))
    walk = ndi.distance_transform_edt(now[win] != CONCRETE)
    tex[messy & (dist[win] <= 1.0)] = ASPHALT
    tex[messy & (dist[win] > 1.0) & (walk <= 1.5)] = CONCRETE
    tex[messy & (dist[win] > 1.0) & (walk > 1.5)] = ASPHALT
    # Grass seams left inside blocks along old pad edges become sidewalk concrete.
    tex[b & (n_top != ASPHALT) & (n_top != CONCRETE)] = CONCRETE

    old = h[win]
    change = np.where(f | b, u - old, 0)
    print("reshaped %d vertices, raised up to %.2f m, lowered up to %.2f m; repainted %d"
          % (int((f | b).sum()), float(change.max()), float(-change.min()), int((tex != 255).sum())))
    d = OUT / "level"
    d.mkdir(exist_ok=True)
    heights.tofile(d / "heights.f32")
    tex.tofile(d / "textures.u8")
    edit = {"op": "maps", "x": int(x0 - HALF), "z": int(z0 - HALF), "w": int(x1 - x0), "d": int(z1 - z0),
            "heights": str((d / "heights.f32").resolve()).replace("\\", "/"),
            "textures": str((d / "textures.u8").resolve()).replace("\\", "/")}
    (d / "edits.json").write_text(json.dumps([edit], indent=1))
    print("wrote", d / "edits.json")


if __name__ == "__main__":
    main()
