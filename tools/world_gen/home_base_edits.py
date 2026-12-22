"""Terrain edits for the home base (Reclamation Depot 07) and the river bridge.

Writes tools/world_gen/edits/home_base.json for edit_area.gd:
  * a flat pad for the depot,
  * graded approaches at both ends of the bridge (deck level DECK),
  * dirt tracks: city street -> bridge, bridge -> depot apron.
Reads the live terrain export (run export_maps.gd first).

    tools/texture_gen/.venv/Scripts/python tools/world_gen/home_base_edits.py
"""
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MAPS = ROOT / "tools" / "city_gen" / "out" / "maps"
OUT = ROOT / "tools" / "world_gen" / "edits" / "home_base.json"

# Placement (also used in worlds/colorado/colorado.tscn).
BASE = (185.0, 330.0)
BASE_Y = 12.95
BASE_YAW = math.radians(-149.7)          # depot front (+Z) faces the bridge
BRIDGE = (134.586, 211.873)              # river point 112, channel centre
BRIDGE_DIR = (-0.65186, 0.75834)         # along the deck, NE bank -> SW bank
DECK = 15.2
HALF = 17.0                              # half length of the bridge

N = 1280
H = np.fromfile(MAPS / "height.f32", np.float32).reshape(N, N)


def height(x, z):
    return float(H[int(round(z)) + 640, int(round(x)) + 640])


def along(d):
    return BRIDGE[0] + BRIDGE_DIR[0] * d, BRIDGE[1] + BRIDGE_DIR[1] * d


def polyline(points, step):
    out = []
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        n = max(int(math.hypot(bx - ax, bz - az) / step), 1)
        out += [(ax + (bx - ax) * i / n, az + (bz - az) * i / n) for i in range(n)]
    return out + [points[-1]]


def main():
    edits = []
    # Depot pad.
    edits.append({"op": "flatten", "x": BASE[0], "z": BASE[1], "radius": 15, "falloff": 4, "height": BASE_Y})
    edits.append({"op": "smooth", "x": BASE[0], "z": BASE[1], "radius": 19, "falloff": 4, "strength": 0.5})
    edits.append({"op": "paint", "x": BASE[0], "z": BASE[1], "radius": 12, "falloff": 3, "texture": "dirt"})

    # Bridge approaches: hold deck height at the ends, then blend into the terrain by
    # |d| = 30 m.
    # Smoothing first so it can't pull the ends off deck level again.
    for sign in (-1, 1):
        x, z = along(sign * (HALF + 9))
        edits.append({"op": "smooth", "x": round(x, 2), "z": round(z, 2), "radius": 7, "falloff": 4, "strength": 0.6})
    for sign in (-1, 1):
        far = height(*along(sign * 32))
        for i in range(-2, 16):
            d = sign * (HALF + i)
            t = min(max((abs(d) - HALF - 2) / 12, 0), 1)
            target = DECK - 0.3 if i < 0 else DECK - 0.03 + (far - DECK) * t   # under the deck: just below it
            x, z = along(d)
            edits.append({"op": "flatten", "x": round(x, 2), "z": round(z, 2), "radius": 4.5, "falloff": 2.0,
                          "height": round(target, 3)})

    # Dirt tracks.
    ne, sw = along(-HALF), along(HALF)
    fx, fz = math.sin(BASE_YAW), math.cos(BASE_YAW)
    apron = (BASE[0] + fx * 8, BASE[1] + fz * 8)
    to_city = [ne, (165.0, 190.0), (190.0, 180.0), (211.0, 173.0)]
    to_base = [sw, (128.0, 236.0), (140.0, 258.0), (155.0, 282.0), (169.0, 304.0), apron]
    for pts in (to_city, to_base):
        for x, z in polyline(pts, 1.5):
            edits.append({"op": "paint", "x": round(x, 2), "z": round(z, 2), "radius": 2.6, "falloff": 1.2,
                          "texture": "dirt"})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(edits, indent=1))
    print("%d edits -> %s" % (len(edits), OUT))
    print("bridge ends: NE %s, SW %s; depot apron %s" % (ne, sw, apron))


main()
