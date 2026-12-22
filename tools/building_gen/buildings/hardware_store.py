"""Summit Hardware: a big-box home improvement store in metal siding, stucco entry
towers, a fenced garden centre on the side and a lumber pickup canopy."""
from kit import *


def build():
    W, D, H = 56, 44, 9.0
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    siding = mat("metal_siding")
    orange = mat("painted_metal", (0.85, 0.42, 0.1))
    mass(x0, y0, x1, y1, H, siding, sides={"-y": mat("stucco_beige")})
    parapet(x0, y0, x1, y1, H, 0.8, 0.25, siding, M("metal_dark"))
    band(x0, y0, x1, y1, H - 1.0, 0.6, 0.05, orange)
    roof_units(x0, y0, x1, y1, H, 9, seed=81)
    # Entry/exit towers with glass and the big sign between them.
    for cx in (-16, 16):
        box("Walls", cx - 5, y0 - 2, -1, cx + 5, y0, 11.5, mat("stucco_beige"), M("metal_dark"))
        collider(cx - 5, y0 - 2, -1, cx + 5, y0, 11.5)
        box("Details", cx - 3.5, y0 - 2.12, 0, cx + 3.5, y0 - 2, 4.0, M("metal_dark"), sides={"-y": M("storefront")})
        box("Details", cx - 5.2, y0 - 2.2, 9.8, cx + 5.2, y0 + 0.1, 10.6, orange, bottom=True)
    sign("summit_hardware", 0, y0, 6.0, w=18, h=2.4)
    flat_canopy(-11, y0 - 3.5, 11, y0, 3.8, 0.4, orange, posts=[(x, y0 - 3.2) for x in (-10, -3.5, 3.5, 10)])
    # Garden centre: fenced yard on the west side with a shade roof.
    gx0, gx1, gy0, gy1 = x0 - 14, x0, y0 + 4, y1 - 8
    for a, b, c, d in [(gx0, gy0, gx1, gy0), (gx0, gy0, gx0, gy1), (gx0, gy1, gx1, gy1)]:
        railing(a, b, c, d, 0, 2.4, M("metal"), spacing=2.5)
    box("Details", gx0, gy0, -0.3, gx1, gy1, 0.1, M("concrete_plain"))
    flat_canopy(gx0 + 1, gy0 + 4, gx1, gy1 - 4, 4.0, 0.2, mat("painted_metal", (0.3, 0.5, 0.3)),
                posts=[(gx0 + 1.4, gy0 + 4.4), (gx0 + 1.4, gy1 - 4.4)])
    for i in range(6):   # planter tables
        x, y = gx0 + 3 + (i % 2) * 6, gy0 + 6 + (i // 2) * 7
        box("Details", x - 2, y - 0.6, 0, x + 2, y + 0.6, 0.9, mat("painted_metal", (0.2, 0.3, 0.2)))
    # Lumber pickup canopy on the east side with racks.
    flat_canopy(x1, y0 + 6, x1 + 12, y1 - 6, 6.0, 0.5, siding,
                posts=[(x1 + 11.5, y0 + 6.5), (x1 + 11.5, 0), (x1 + 11.5, y1 - 6.5)])
    for y in range(int(y0) + 9, int(y1) - 6, 5):
        box("Details", x1 + 1, y - 0.5, 0, x1 + 4, y + 0.5, 3.0, orange)
        box("Details", x1 + 1.1, y - 0.4, 0.3, x1 + 3.9, y + 0.4, 2.6, mat("painted_metal", (0.75, 0.62, 0.42)))
        collider(x1 + 1, y - 0.5, 0, x1 + 4, y + 0.5, 3.0)
    for x in (-18, -10, -2):
        box("Details", x - 2, y1, 0, x + 2, y1 + 0.1, 4.5, M("metal_dark"), sides={"+y": M("garage_door")})
    return {"label": "Hardware store"}
