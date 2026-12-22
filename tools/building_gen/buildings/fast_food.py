"""Burger Barn: a small fast-food restaurant with a barn-red gambrel-ish pitched roof,
big windows, a drive-through lane window with a menu board, and a pole sign."""
from kit import *


def build():
    W, D, H = 18, 14, 3.8
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    red = mat("painted_metal", (0.55, 0.14, 0.1))
    mass(x0, y0, x1, y1, H, mat("brick_tan"), None)
    gable(x0, x1, y0, y1, H, 3.0, mat("shingles", (1.4, 0.6, 0.5)), red)
    # Windows and entry.
    box("Details", x0 + 1, y0 - 0.12, 0, x1 - 1, y0, 3.2, M("metal_dark"), sides={"-y": M("storefront")})
    box("Details", x0 - 0.12, -4, 0.9, x0, 4, 2.9, M("metal_dark"), sides={"-x": M("glass")})
    sign("burger_barn", 0, y0 - 0.3, H + 1.0, w=9, h=1.4, depth=0.12)
    # Drive-through window on the east side, menu board further along the lane.
    box("Details", x1, -1, 1.0, x1 + 0.15, 1, 2.2, M("metal_dark"), sides={"+x": M("glass")})
    flat_canopy(x1, -2, x1 + 1.4, 2, 2.8, 0.2, red)
    box("Details", x1 + 4.5, 6, -0.3, x1 + 4.8, 8.2, 2.4, M("metal_dark"))
    box("Details", x1 + 4.4, 6.1, 0.8, x1 + 4.45, 8.1, 2.3, mat("painted_metal", (0.9, 0.8, 0.5)))
    collider(x1 + 4.5, 6, 0, x1 + 4.8, 8.2, 2.4)
    # Pole sign at the front corner.
    px, py = x0 - 4, y0 - 5
    cyl("Details", px, py, -0.5, 7.5, 0.25, M("metal_dark"), 10)
    collider(px - 0.25, py - 0.25, 0, px + 0.25, py + 0.25, 7.5)
    box("Signs", px - 3, py - 0.35, 7.5, px + 3, py + 0.35, 9.6, red,
        sides={"-y": sign_mat("burger_barn"), "+y": sign_mat("burger_barn")}, bottom=True)
    door(-4, y1, 1.0, 2.2, "+y")
    box("Details", 2, y1 + 1, 0, 4, y1 + 2.4, 1.5, mat("painted_metal", (0.25, 0.4, 0.3)))   # dumpster
    collider(2, y1 + 1, 0, 4, y1 + 2.4, 1.5)
    return {"label": "Fast food"}
