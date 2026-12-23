"""Junk: a camping cooler box. Origin = centre on the floor."""
from _salvage import *


def build():
    body = mat("painted_metal", (0.85, 0.85, 0.8), rough=0.6, name="cooler_white")
    lid = mat("painted_metal", (0.2, 0.4, 0.65), name="cooler_blue")
    box("Details", -0.3, -0.19, 0.0, 0.3, 0.19, 0.32, body, bottom=True)
    box("Details", -0.31, -0.2, 0.32, 0.31, 0.2, 0.4, lid)
    for s in (-1, 1):
        a, b = sorted((s * 0.3, s * 0.33))
        box("Details", a, -0.06, 0.22, b, 0.06, 0.27, lid)                            # handles
    return {"label": "Junk: cooler", "prop": True}
