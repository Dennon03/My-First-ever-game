"""Terrain edits for the revamped depot (home_base_1 with the blast door): a bigger flat
pad than home_base_edits.py made, centred a little in front of the building because the
apron reaches about 19 m out of the door, and dirt around it.

Writes tools/world_gen/edits/home_base_v2.json for edit_area.gd:
    tools/texture_gen/.venv/Scripts/python tools/world_gen/home_base_v2_edits.py
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools" / "world_gen" / "edits" / "home_base_v2.json"

BASE = (185.0, 330.0)                    # as in home_base_edits.py and colorado.tscn
BASE_Y = 12.95
BASE_YAW = math.radians(-149.7)          # depot front (+Z) faces the bridge
AHEAD = 5.0                              # pad centre, metres in front of the base origin


def main():
    fx, fz = math.sin(BASE_YAW), math.cos(BASE_YAW)
    cx, cz = round(BASE[0] + fx * AHEAD, 2), round(BASE[1] + fz * AHEAD, 2)
    edits = [
        {"op": "flatten", "x": cx, "z": cz, "radius": 28, "falloff": 7, "height": BASE_Y},
        {"op": "paint", "x": cx, "z": cz, "radius": 24, "falloff": 4, "texture": "dirt"},
    ]
    OUT.write_text(json.dumps(edits, indent=1))
    print("wrote", OUT, edits)


if __name__ == "__main__":
    main()
