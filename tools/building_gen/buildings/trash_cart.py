"""Trash cart: a steel tub on four casters with a push bar at the back. The bot loads
medium junk into it and pushes it to the grinder.

Origin = centre of the footprint on the ground. Front -Y (Godot +Z, the way it is pushed);
the push bar is at the back (+Y, Godot -Z) where the bot stands.
Godot (scripts/salvage/cart.gd) stacks the loaded items inside the tub:
  tub inside  x -0.5..0.5, y -0.7..0.7, floor z 0.36, rim z 1.0
  push bar    y 0.92, z 1.12
"""
from _salvage import *

TX, TY0, TY1, TZ0, TZ1, W = 0.55, -0.75, 0.75, 0.32, 1.0, 0.04


def build():
    k = mats()
    yel, steel, dark, galv, chev, rubber = (k[n] for n in ("yel", "steel", "dark", "galv", "chev", "rubber"))
    blue = mat("painted_metal", (0.18, 0.32, 0.52), name="cart_blue")
    inside = mat("painted_metal", (0.13, 0.20, 0.30), name="cart_blue_in")

    # Tub: floor and four walls (outside blue, inside darker), a rolled rim.
    box("Details", -TX, TY0, TZ0, TX, TY1, TZ0 + 0.04, steel, top=inside, bottom=True)
    for (x0, y0, x1, y1) in ((-TX, TY0, TX, TY0 + W), (-TX, TY1 - W, TX, TY1), (-TX, TY0, -TX + W, TY1), (TX - W, TY0, TX, TY1)):
        box("Details", x0, y0, TZ0, x1, y1, TZ1, blue, top=galv)
    face("Details", [(-TX + W, TY0 + W, TZ0 + 0.04), (TX - W, TY0 + W, TZ0 + 0.04), (TX - W, TY0 + W, TZ1), (-TX + W, TY0 + W, TZ1)][::-1], inside)
    face("Details", [(-TX + W, TY1 - W, TZ0 + 0.04), (TX - W, TY1 - W, TZ0 + 0.04), (TX - W, TY1 - W, TZ1), (-TX + W, TY1 - W, TZ1)], inside)
    face("Details", [(-TX + W, TY0 + W, TZ0 + 0.04), (-TX + W, TY1 - W, TZ0 + 0.04), (-TX + W, TY1 - W, TZ1), (-TX + W, TY0 + W, TZ1)][::-1], inside)
    face("Details", [(TX - W, TY0 + W, TZ0 + 0.04), (TX - W, TY1 - W, TZ0 + 0.04), (TX - W, TY1 - W, TZ1), (TX - W, TY0 + W, TZ1)], inside)
    pipe_x("Details", TY0 - 0.01, TZ1, -TX - 0.01, TX + 0.01, 0.03, galv)
    pipe_x("Details", TY1 + 0.01, TZ1, -TX - 0.01, TX + 0.01, 0.03, galv)
    pipe_y("Details", -TX - 0.01, TZ1, TY0, TY1, 0.03, galv)
    pipe_y("Details", TX + 0.01, TZ1, TY0, TY1, 0.03, galv)
    # Ribs and a chevron band on the front.
    for x in (-0.3, 0.0, 0.3):
        box("Details", x - 0.03, TY0 - 0.03, TZ0, x + 0.03, TY0, TZ1 - 0.05, blue)
    box("Details", -TX, TY0 - 0.035, TZ1 - 0.22, TX, TY0 - 0.03, TZ1 - 0.1, chev)
    for s in (-1, 1):
        a, b = sorted((s * TX, s * (TX + 0.03)))
        box("Details", a, -0.4, TZ0, b, 0.4, TZ0 + 0.06, blue)

    # Chassis rails and casters (swivel fork, rubber wheel).
    for s in (-1, 1):
        box("Details", s * 0.42 - 0.04, TY0 + 0.05, 0.24, s * 0.42 + 0.04, TY1 - 0.05, TZ0, steel, bottom=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.42, sy * 0.58
            box("Details", x - 0.07, y - 0.07, 0.22, x + 0.07, y + 0.07, 0.24, steel, bottom=True)   # plate
            box("Details", x - 0.045, y - 0.03, 0.1, x - 0.035, y + 0.03, 0.22, steel)
            box("Details", x + 0.035, y - 0.03, 0.1, x + 0.045, y + 0.03, 0.22, steel)
            pipe_x("Details", y, 0.1, x - 0.03, x + 0.03, 0.1, rubber, 12)
            pipe_x("Details", y, 0.1, x - 0.032, x + 0.032, 0.035, galv, 8)

    # Push bar: two uprights from the back wall, padded grip.
    for s in (-1, 1):
        tube("Details", [(s * 0.45, TY1, 0.55), (s * 0.45, TY1 + 0.12, 0.8), (s * 0.45, 0.92, 1.12)], 0.025, steel)
    pipe_x("Details", 0.92, 1.12, -0.47, 0.47, 0.025, steel)
    pipe_x("Details", 0.92, 1.12, -0.3, 0.3, 0.035, rubber)
    return {"label": "Trash cart", "prop": True}
