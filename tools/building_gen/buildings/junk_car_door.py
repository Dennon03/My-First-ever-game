"""Junk: a rusted car door lying flat, its window gone. Origin = centre on the floor."""
from _salvage import *


def build():
    paint = mat("painted_metal", (0.32, 0.48, 0.48), rough=0.7, name="car_teal")
    rust = mat("painted_metal", (0.45, 0.28, 0.16), name="rust")
    dark = M("metal_dark")
    L, Wd, T = 1.1, 0.62, 0.09
    box("Details", -L / 2, -Wd / 2, 0.0, L / 2, Wd / 2, T, paint, bottom=True)
    box("Details", -L / 2 + 0.15, -Wd / 2 + 0.1, T, L / 2 - 0.1, -Wd / 2 + 0.12, T + 0.005, rust)   # rust seam
    # The empty window frame.
    F = 0.04
    pts = [(-L / 2 + 0.05, Wd / 2), (L / 2 - 0.05, Wd / 2), (L / 2 - 0.25, Wd / 2 + 0.42), (-L / 2 + 0.12, Wd / 2 + 0.42)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if ay == by == Wd / 2:
            continue
        cx, cy = (ax + bx) / 2, (ay + by) / 2
        import math
        ang = math.degrees(math.atan2(by - ay, bx - ax))
        from _interior import obox
        obox("Details", (cx, cy, 0.03), (math.hypot(bx - ax, by - ay) + F, F, 0.03), dark, ang)
    box("Details", 0.25, -0.05, T, 0.38, 0.0, T + 0.03, dark)           # handle
    return {"label": "Junk: car door", "prop": True}
