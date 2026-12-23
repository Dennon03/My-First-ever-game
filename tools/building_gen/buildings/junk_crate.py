"""Junk: a weathered wooden supply crate. Origin = centre on the floor."""
from _salvage import *


def build():
    w = mat("crate_wood")
    dark = mat("crate_wood", (0.6, 0.55, 0.5), name="crate_wood_dark")
    X, Y, H = 0.32, 0.24, 0.45
    box("Details", -X, -Y, 0.0, X, Y, H, w, bottom=True)
    # Corner battens and a lid rim.
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = sorted((sx * X, sx * (X + 0.025)))
            c, d = sorted((sy * (Y - 0.06), sy * (Y + 0.025)))
            box("Details", a, c, 0.0, b, d, H, dark)
    box("Details", -X - 0.02, -Y - 0.02, H - 0.05, X + 0.02, Y + 0.02, H + 0.02, dark)
    # Stencil band.
    box("Details", -0.12, -Y - 0.003, 0.15, 0.12, -Y, 0.27, mat("painted_metal", (0.2, 0.22, 0.2), name="stencil"))
    return {"label": "Junk: wooden crate", "prop": True}
