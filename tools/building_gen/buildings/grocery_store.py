"""Fresh Mart: a neighbourhood supermarket. 48 x 34 m box, entry vestibule with a raised
sign tower, covered walk along the front, loading docks at the back."""
from kit import *


def build():
    W, D, H = 48, 34, 7.0
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    stucco, brick = mat("stucco_beige"), mat("brick_tan")
    mass(x0, y0, x1, y1, H, brick, sides={"-y": stucco})
    parapet(x0, y0, x1, y1, H, 0.9, 0.3, stucco, M("metal_dark"))
    roof_units(x0, y0, x1, y1, H, 7, seed=11)

    # Shop windows either side of the entry.
    for a, b in [(-22, -8), (8, 22)]:
        box("Details", a, y0 - 0.12, 0, b, y0, 3.4, M("metal_dark"), sides={"-y": M("storefront")})

    # Entry vestibule with a sign tower above it.
    vx0, vx1, vy = -7, 7, y0 - 3
    mass(vx0, vy, vx1, y0, 4.6, stucco)
    box("Details", -5, vy - 0.12, 0, 5, vy, 3.4, M("metal_dark"), sides={"-y": M("storefront")})
    box("Walls", -9, vy - 0.4, 4.6, 9, vy + 0.5, 10.5, mat("stucco_sage"), M("metal_dark"))
    collider(-9, vy - 0.4, 4.6, 9, vy + 0.5, 10.5)
    sign("fresh_mart", 0, vy - 0.4, 8.0)
    cornice(-9, vy - 0.4, 9, vy + 0.5, 10.5, 0.25, 0.3, M("metal_dark"))

    # Covered walk along the rest of the front.
    for a, b in [(x0, vx0), (vx1, x1)]:
        posts = [(x, y0 - 2.6) for x in range(int(a) + 2, int(b), 6)]
        flat_canopy(a, y0 - 3, b, y0, 3.9, 0.45, M("metal_white"), posts=posts)
    awning(-22, -8, y0 - 3, 3.85, 0.01, 0.0)  # thin red trim on the canopy edge
    awning(8, 22, y0 - 3, 3.85, 0.01, 0.0)

    # Loading docks at the back.
    box("Details", -16, y1, -1, 0, y1 + 3.5, 1.2, M("concrete_plain"))
    collider(-16, y1, -1, 0, y1 + 3.5, 1.2)
    for x in (-13, -7, -1):
        box("Details", x - 2, y1, 1.2, x + 2, y1 + 0.1, 5.5, M("metal_dark"), sides={"+y": M("garage_door")})
        box("Details", x - 2.4, y1, 5.5, x + 2.4, y1 + 0.8, 5.7, M("metal_dark"), bottom=True)
    door(8, y1 + 0.02, 1.1, 2.3, "+y")
    box("Details", 12, y1, -0.5, 16, y1 + 2.2, 1.8, mat("painted_metal", (0.25, 0.4, 0.3)))   # compactor
    return {"label": "Grocery store"}
