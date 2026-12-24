"""Junk: a chunk of broken concrete block with bent rebar sticking out (from the caved-in
roofs and walls of the abandoned shops). Origin = centre on the floor."""
from _salvage import *
from _interior import obox


def build():
    c = mat("concrete_plain", (0.85, 0.83, 0.8), name="rubble_concrete")
    raw = mat("concrete", (0.7, 0.68, 0.64), name="rubble_broken")
    rust = mat("painted_metal", (0.45, 0.28, 0.16), name="rust")
    obox("Details", (0.0, 0.0, 0.14), (0.5, 0.36, 0.28), c, 0, 0, 0)
    obox("Details", (0.18, 0.06, 0.24), (0.26, 0.3, 0.16), raw, 20, 14, -10)
    obox("Details", (-0.17, -0.05, 0.2), (0.22, 0.3, 0.2), raw, -15, -8, 12)
    obox("Details", (0.02, 0.1, 0.3), (0.24, 0.16, 0.1), raw, 35, 0, 6)
    tube("Details", [(-0.1, 0.12, 0.2), (-0.12, 0.25, 0.32), (-0.05, 0.33, 0.45)], 0.012, rust, 6)
    tube("Details", [(0.15, -0.1, 0.22), (0.3, -0.16, 0.3), (0.36, -0.12, 0.42)], 0.012, rust, 6)
    return {"label": "Junk: rubble", "prop": True}
