"""Aspen Court Apartments: a four-storey brick apartment block with stacked balconies,
two entrance porches, a pitched roof and a name sign."""
from kit import *


def build():
    W, D, FL, N = 60, 16, 3.0, 4
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    H = N * FL
    mass(x0, y0, x1, y1, H, mat("brick_brown_win"))
    band(x0, y0, x1, y1, -0.5, 1.0, 0.1, M("concrete"))
    gable(x0, x1, y0, y1, H, 3.2, M("shingles"), mat("brick_brown"))
    # Balconies on the upper floors: slab, railing and a door behind each.
    for f in range(1, N):
        z = f * FL
        for x in range(int(x0) + 6, int(x1) - 3, 9):
            box("Details", x - 2, y0 - 1.5, z - 0.2, x + 2, y0, z, M("concrete_plain"), bottom=True)
            railing(x - 2, y0 - 1.45, x + 2, y0 - 1.45, z, 1.0, spacing=0.5)
            railing(x - 1.95, y0 - 1.5, x - 1.95, y0, z, 1.0, spacing=0.5)
            railing(x + 1.95, y0 - 1.5, x + 1.95, y0, z, 1.0, spacing=0.5)
            box("Details", x - 0.6, y0 - 0.05, z, x + 0.6, y0, z + 2.2, M("metal_white"), sides={"-y": M("glass")})
    # Entrance porches with gabled roofs.
    for ex in (-15, 15):
        box("Details", ex - 2.5, y0 - 3, -0.3, ex + 2.5, y0, 0.3, M("concrete_plain"))
        collider(ex - 2.5, y0 - 3, -0.3, ex + 2.5, y0, 0.3)
        door(ex, y0, 1.8, 2.5)
        for px in (ex - 2.2, ex + 2.2):
            cyl("Details", px, y0 - 2.7, 0.3, 3.0, 0.15, M("metal_white"), 8)
        extrude("Details", [(y0 - 3.2, 3.0), (y0, 3.0), (y0, 4.4)], "x", ex - 2.7, ex + 2.7, M("shingles"))
    sign("aspen_court", 0, y0, 2.0, w=10, h=0.85, depth=0.1)
    for x in (-20, 0, 20):
        door(x, y1, 1.1, 2.3, "+y")
    return {"label": "Apartments"}
