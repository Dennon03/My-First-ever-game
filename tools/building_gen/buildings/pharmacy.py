"""Corner Drug: a one-storey brick pharmacy with a corner entrance tower and a
drive-through prescription window under a canopy on the side."""
from kit import *


def build():
    W, D, H = 30, 24, 6.0
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    brick, red = mat("brick_red"), mat("painted_metal", (0.65, 0.12, 0.12))
    mass(x0, y0, x1, y1, H, brick)
    band(x0, y0, x1, y1, H - 1.4, 1.0, 0.08, mat("stucco_white"))
    parapet(x0, y0, x1, y1, H, 0.7, 0.3, brick, M("concrete_plain"))
    roof_units(x0, y0, x1, y1, H, 3, seed=111)
    # Corner entrance tower at the front-left.
    mass(x0 - 1, y0 - 1, x0 + 8, y0 + 8, 9.0, mat("stucco_white"))
    box("Walls", x0 - 1.3, y0 - 1.3, 9.0, x0 + 8.3, y0 + 8.3, 9.6, red, M("roof"))
    box("Details", x0 + 0.5, y0 - 1.12, 0, x0 + 7, y0 - 1, 3.6, M("metal_dark"), sides={"-y": M("storefront")})
    sign("corner_drug", x0 + 3.5, y0 - 1, 7.3, w=8, h=1.4)
    sign("pharmacy", x0 - 1, y0 + 3.5, 7.3, w=6, h=1.0, facing="-x")
    # Shop windows along the front.
    box("Details", x0 + 10, y0 - 0.12, 0, x1 - 2, y0, 3.4, M("metal_dark"), sides={"-y": M("storefront")})
    # Drive-through on the east side.
    flat_canopy(x1, -4, x1 + 7, 6, 4.0, 0.5, red, posts=[(x1 + 6.6, -3.6), (x1 + 6.6, 5.6)])
    box("Details", x1, 0, 1.0, x1 + 0.15, 2, 2.2, M("metal_dark"), sides={"+x": M("glass")})
    box("Details", x1 + 0.1, -0.3, 1.0, x1 + 0.6, 2.3, 1.1, M("metal"))
    door(4, y1, 1.2, 2.4, "+y")
    return {"label": "Pharmacy"}
