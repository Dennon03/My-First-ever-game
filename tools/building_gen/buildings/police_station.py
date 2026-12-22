"""Police station: a two-storey concrete building with a glass entrance, canopy, a
fenced sally port at the back and a communications mast."""
from kit import *


def build():
    W, D, FL = 28, 20, 3.8
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    H = 2 * FL
    mass(x0, y0, x1, y1, H, mat("concrete_win"))
    cornice(x0, y0, x1, y1, H, 0.5, 0.6, mat("painted_metal", (0.15, 0.2, 0.35)))
    parapet(x0, y0, x1, y1, H + 0.6, 0.8, 0.3, M("concrete"))
    roof_units(x0, y0, x1, y1, H + 0.6, 2, seed=121)
    # Entrance block.
    mass(-5, y0 - 2.5, 5, y0, 6.0, M("concrete"))
    box("Details", -3.5, y0 - 2.62, 0, 3.5, y0 - 2.5, 3.6, M("metal_dark"), sides={"-y": M("storefront")})
    flat_canopy(-6, y0 - 6, 6, y0 - 2.5, 3.8, 0.45, mat("painted_metal", (0.15, 0.2, 0.35)), posts=[(-5.6, y0 - 5.6), (5.6, y0 - 5.6)])
    sign("police", 0, y0 - 2.5, 4.9, w=5, h=0.9)
    bollards([(x, y0 - 7) for x in (-5, -2.5, 0, 2.5, 5)])
    # Sally port: walled yard with a gate at the back.
    yy = y1 + 12
    for a, b, c, d in [(x0, y1, x0 + 0.3, yy), (x1 - 0.3, y1, x1, yy), (x0, yy - 0.3, -3, yy)]:
        box("Walls", a, b, -0.5, c, d, 3.0, M("concrete"), M("concrete_plain"))
        collider(a, b, -0.5, c, d, 3.0)
    railing(-3, yy - 0.15, x1 - 0.3, yy - 0.15, 0, 2.6, M("metal"), spacing=0.4)
    for x in (-8, 0, 8):
        box("Details", x - 2, y1, 0, x + 2, y1 + 0.1, 4.0, M("metal_dark"), sides={"+y": M("garage_door")})
    # Radio mast on the roof.
    cyl("Roof", x1 - 3, y1 - 3, H + 0.6, H + 14, 0.12, M("metal"), 6)
    for z in range(int(H) + 2, int(H) + 14, 3):
        box("Roof", x1 - 3.6, y1 - 3.02, z, x1 - 2.4, y1 - 2.98, z + 0.06, M("metal"))
    return {"label": "Police station"}
