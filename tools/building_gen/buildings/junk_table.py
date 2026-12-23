"""Junk: a folding table the survivors ate at. Origin = centre on the floor."""
from _salvage import *


def build():
    top = mat("painted_metal", (0.55, 0.52, 0.45), name="table_top")
    leg = mat("painted_metal", (0.25, 0.25, 0.25), name="table_leg")
    box("Details", -0.6, -0.35, 0.7, 0.6, 0.35, 0.74, top, bottom=True)
    for sx in (-1, 1):
        tube("Details", [(sx * 0.5, -0.28, 0.0), (sx * 0.5, -0.28, 0.7)], 0.015, leg, 6)
        tube("Details", [(sx * 0.5, 0.28, 0.0), (sx * 0.5, 0.28, 0.7)], 0.015, leg, 6)
        tube("Details", [(sx * 0.5, -0.28, 0.2), (sx * 0.5, 0.28, 0.2)], 0.01, leg, 6)
    return {"label": "Junk: folding table", "prop": True}
