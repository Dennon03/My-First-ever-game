"""Junk: a two-burner camp stove with its lid up and a blackened pot on it.
Origin = centre on the floor."""
from _salvage import *


def build():
    body = mat("painted_metal", (0.25, 0.4, 0.3), name="stove_green")
    grate = mat("painted_metal", (0.12, 0.12, 0.12), name="grate")
    pot = mat("painted_metal", (0.15, 0.14, 0.13), name="pot_black")
    box("Details", -0.28, -0.15, 0.0, 0.28, 0.15, 0.1, body, bottom=True)
    face("Details", [(-0.28, 0.15, 0.1), (0.28, 0.15, 0.1), (0.28, 0.17, 0.4), (-0.28, 0.17, 0.4)], body)       # lid
    face("Details", [(-0.28, 0.15, 0.1), (0.28, 0.15, 0.1), (0.28, 0.17, 0.4), (-0.28, 0.17, 0.4)][::-1], grate)
    for x in (-0.13, 0.13):
        box("Details", x - 0.1, -0.1, 0.1, x + 0.1, 0.1, 0.11, grate)
    cyl("Details", 0.13, 0.0, 0.11, 0.24, 0.09, pot, 12)
    box("Details", 0.22, -0.01, 0.2, 0.34, 0.01, 0.22, pot)                         # pot handle
    return {"label": "Junk: camp stove", "prop": True}
