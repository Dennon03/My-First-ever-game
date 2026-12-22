"""Raises every building block to street level, so plots sit a curb above the streets
instead of in a dip behind the ditches.

For each pad in plan_city.SITES:
  * measure the crown height of the streets on all four sides and the distance from the
    pad edge to each street's pavement (on the pre-city maps, so painted lots don't count)
  * flatten the whole block, out to 0.5 m short of the pavement, to the median crown + CURB
  * paint the strip between the old pad edge and the street (the old verge and ditch) as a
    concrete sidewalk
  * re-pave each driveway and give it a short ramp (curb cut) down to the street
Writes tools/city_gen/out/raise_edits.json for edit_area.gd.

    tools/texture_gen/.venv/Scripts/python tools/city_gen/raise_plots.py
"""
import json

import numpy as np

import plan_city as pc

CURB = 0.12          # block surface above the street crown
CUT = 4.0            # length of a driveway's ramp down to the street (m)


def side_info(h, top, box):
    """Per side: (distance from pad edge to pavement, crown heights seen)."""
    x0, z0, x1, z1 = box
    sides = {"N": ((1, 0), (x0, z0 - 1), (0, -1), x1 - x0), "S": ((1, 0), (x0, z1), (0, 1), x1 - x0),
             "W": ((0, 1), (x0 - 1, z0), (-1, 0), z1 - z0), "E": ((0, 1), (x1, z0), (1, 0), z1 - z0)}
    out = {}
    for k, ((tx, tz), (sx, sz), (nx, nz), length) in sides.items():
        dists, crowns = [], []
        for s in np.arange(8, length - 8, 3.0):
            px, pz = sx + tx * s, sz + tz * s
            for d in range(0, 25):
                qx, qz = px + nx * d, pz + nz * d
                if top[int(qz) + pc.HALF, int(qx) + pc.HALF] == pc.ASPHALT:
                    dists.append(d)
                    crowns.append(max(pc.H(h, qx + nx * e, qz + nz * e) for e in range(0, 9)))
                    break
        if not dists:
            raise SystemExit("No street on the %s side of pad %s" % (k, box))
        out[k] = (float(np.median(dists)), crowns)
    return out


def main():
    h = np.fromfile(pc.OUT / "maps_before_city" / "height.f32", "<f4").reshape(pc.SIZE, pc.SIZE)
    t = np.fromfile(pc.OUT / "maps_before_city" / "texture.u8", np.uint8).reshape(pc.SIZE, pc.SIZE, 3)
    top = np.where(t[..., 2] >= 128, t[..., 1], t[..., 0])
    layout = json.load(open(pc.OUT / "city_layout.json"))
    flat, paint, blocks = [], [], []
    for site in pc.SITES:
        box = pc.find_pad(top, *site["pad"])
        info = side_info(h, top, box)
        crowns = sum((c for _, c in info.values()), [])
        level = float(np.median(crowns)) + CURB
        x0, z0, x1, z1 = box
        r = [x0 - info["W"][0] + 0.5, z0 - info["N"][0] + 0.5, x1 + info["E"][0] - 0.5, z1 + info["S"][0] - 0.5]
        old = float(np.median(h[z0 + pc.HALF:z1 + pc.HALF, x0 + pc.HALF:x1 + pc.HALF]))
        blocks.append((r, level))
        print("%-22s level %.2f (was %.2f, raise %+.2f)  block %s" % (site["items"][0][0], level, old, level - old, [round(v, 1) for v in r]))
        cx, cz, hx, hz = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2, (r[2] - r[0]) / 2, (r[3] - r[1]) / 2
        flat.append({"op": "flatten", "x": cx, "z": cz, "half_x": hx, "half_z": hz, "height": level, "falloff": 0, "allow_slabs": True})
        # Sidewalk: the ring between the old pad edge and the street.
        for a, b, c, d in [(r[0], r[1], r[2], z0), (r[0], z1, r[2], r[3]), (r[0], z0, x0, z1), (x1, z0, r[2], z1)]:
            if c - a > 0.5 and d - b > 0.5:
                paint.append({"op": "paint", "x": (a + c) / 2, "z": (b + d) / 2, "half_x": (c - a) / 2, "half_z": (d - b) / 2,
                              "texture": "concrete", "allow_slabs": True})
    drives = []
    for d in layout["drives"]:
        f, to = np.array(d["from"]), np.array(d["to"])
        level = next(lv for r, lv in blocks if r[0] - 1 <= f[0] <= r[2] + 1 and r[1] - 1 <= f[1] <= r[3] + 1)
        r = d["rect"]
        drives.append({"op": "paint", "x": (r[0] + r[2]) / 2, "z": (r[1] + r[3]) / 2, "half_x": (r[2] - r[0]) / 2,
                       "half_z": (r[3] - r[1]) / 2, "texture": "asphalt", "allow_slabs": True})
        n = (to - f) / np.linalg.norm(to - f)
        c = to - n * CUT / 2
        along_x = abs(n[0]) > abs(n[1])
        hx, hz = (CUT / 2, pc.DRIVE_W / 2) if along_x else (pc.DRIVE_W / 2, CUT / 2)
        hi, lo = level, d["h_road"]
        ax = 0 if along_x else 1
        h0, h1 = (hi, lo) if n[ax] > 0 else (lo, hi)       # h0 at the low-coordinate end
        drives.append({"op": "ramp", "x": float(c[0]), "z": float(c[1]), "half_x": hx, "half_z": hz,
                       "axis": "x" if along_x else "z", "h0": h0, "h1": h1, "falloff": 0.8, "allow_slabs": True})
    edits = flat + paint + drives
    (pc.OUT / "raise_edits.json").write_text(json.dumps(edits, indent=1))
    print("edits:", len(edits))


if __name__ == "__main__":
    main()
