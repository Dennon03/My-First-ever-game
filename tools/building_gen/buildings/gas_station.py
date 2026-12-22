"""Prairie Fuel gas station: canopy over four pump islands in front, Quik Stop
convenience store behind it, price sign on a pylon, air pump and ice chest."""
from kit import *


def build():
    yellow, red = mat("painted_metal", (0.92, 0.75, 0.15)), mat("painted_metal", (0.7, 0.12, 0.1))
    # Convenience store at the back (front faces -y toward the pumps).
    sx0, sx1, sy0, sy1 = -10, 10, 4, 16
    mass(sx0, sy0, sx1, sy1, 4.6, mat("brick_red"), sides={"-y": mat("stucco_white")})
    box("Walls", sx0, sy0 - 0.4, 3.6, sx1, sy0 + 0.2, 5.6, red, M("metal_dark"), bottom=True)
    sign("quik_stop", 0, sy0 - 0.4, 4.6, w=7, h=1.2)
    box("Details", sx0 + 1, sy0 - 0.12, 0, sx1 - 1, sy0, 3.5, M("metal_dark"), sides={"-y": M("storefront")})
    box("Details", sx0, sy0 - 3, -0.4, sx1, sy0, 0.15, M("concrete_plain"))           # sidewalk
    collider(sx0, sy0 - 3, -0.4, sx1, sy0, 0.15)
    hvac(-4, 10, 4.6); hvac(4, 12, 4.6, 1.6, 1.2)
    box("Details", sx1, 6, 0, sx1 + 1.4, 8.5, 1.8, mat("painted_metal", (0.85, 0.85, 0.9)))   # ice chest
    door(0, sy1, 1.0, 2.2, "+y")

    # Canopy with yellow fascia, on four columns.
    cx0, cx1, cy0, cy1 = -12, 12, -14, -2
    box("Details", cx0, cy0, 5.2, cx1, cy1, 6.2, yellow, M("roof"), bottom=False)
    face("Details", [(cx0, cy1, 5.2), (cx1, cy1, 5.2), (cx1, cy0, 5.2), (cx0, cy0, 5.2)], M("metal_white"))
    collider(cx0, cy0, 5.2, cx1, cy1, 6.2)
    sign("prairie_fuel", 0, cy0, 5.7, w=8, h=0.9)
    for x in (-6, 6):
        # Pump island: curb, two pumps, a column up to the canopy.
        box("Details", x - 1, cy0 + 2, -0.3, x + 1, cy1 - 2, 0.25, M("concrete_plain"))
        collider(x - 1, cy0 + 2, -0.3, x + 1, cy1 - 2, 0.25)
        box("Details", x - 0.35, -8.35, 0, x + 0.35, -7.65, 5.2, M("metal"))
        for y in (-10.5, -5.5):
            box("Details", x - 0.5, y - 0.4, 0.25, x + 0.5, y + 0.4, 2.0, M("metal_white"))
            box("Details", x - 0.55, y - 0.45, 1.6, x + 0.55, y + 0.45, 2.1, red)
            collider(x - 0.5, y - 0.4, 0.25, x + 0.5, y + 0.4, 2.1)
        bollards([(x, cy0 + 1.6), (x, cy1 - 1.6)])

    # Price sign on a pylon by the corner.
    px, py = cx1 + 1, cy0 - 1
    box("Details", px - 0.3, py - 0.3, -0.5, px + 0.3, py + 0.3, 7.0, M("metal_dark"))
    box("Signs", px - 2, py - 0.3, 7.0, px + 2, py + 0.3, 9.0, yellow, sides={"-y": sign_mat("prairie_fuel"), "+y": sign_mat("prairie_fuel")}, bottom=True)
    box("Signs", px - 1.8, py - 0.32, 4.6, px + 1.8, py + 0.32, 7.0, mat("painted_metal", (0.1, 0.1, 0.1)), bottom=True)
    collider(px - 0.3, py - 0.3, 0, px + 0.3, py + 0.3, 7.0)
    # Air pump.
    box("Details", sx0 - 2, sy0 + 1, 0, sx0 - 1.4, sy0 + 1.6, 1.4, red)
    return {"label": "Gas station"}
