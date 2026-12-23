"""Junk: an empty fuel jerrycan. Origin = centre on the floor."""
from _salvage import *


def build():
    can = mat("painted_metal", (0.35, 0.38, 0.22), name="jerrycan_green")
    box("Details", -0.09, -0.18, 0.0, 0.09, 0.18, 0.44, can, bottom=True)
    for x in (-0.09, 0.09):
        box("Details", x - 0.005, -0.12, 0.08, x + 0.005, 0.12, 0.36, can)            # stamped X panels
    for y in (-0.08, 0.0, 0.08):
        box("Details", -0.03, y - 0.015, 0.44, 0.03, y + 0.015, 0.5, can)              # three handles
    box("Details", -0.03, -0.1, 0.48, 0.03, 0.1, 0.51, can)
    cyl("Details", 0.0, -0.15, 0.44, 0.5, 0.025, mat("painted_metal", (0.5, 0.5, 0.48), name="spout"), 8)
    return {"label": "Junk: jerrycan", "prop": True}
