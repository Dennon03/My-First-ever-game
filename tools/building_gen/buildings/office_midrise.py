"""Blue Spruce Offices: a five-storey office block with ribbon windows, a glass
stair/lobby core on the front and an entrance canopy."""
from kit import *


def build():
    W, D, FL, N = 50, 20, 3.6, 5
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    H = N * FL
    mass(x0, y0, x1, y1, H, mat("concrete_ribbon"))
    cornice(x0, y0, x1, y1, H, 0.4, 0.6, M("concrete"))
    parapet(x0, y0, x1, y1, H + 0.6, 0.8, 0.3, M("concrete"))
    roof_units(x0, y0, x1, y1, H + 0.6, 5, seed=101)
    # Glass lobby core projecting from the front, a storey taller.
    mass(-6, y0 - 3, 6, y0, H + FL, M("glass_curtain"))
    cornice(-6, y0 - 3, 6, y0, H + FL, 0.2, 0.4, M("metal_dark"))
    door(0, y0 - 3, 3.0, 2.8)
    flat_canopy(-5, y0 - 7, 5, y0 - 3, 3.5, 0.35, mat("painted_metal", (0.2, 0.35, 0.35)),
                posts=[(-4.6, y0 - 6.6), (4.6, y0 - 6.6)])
    sign("blue_spruce", 0, y0 - 7, 4.25, w=8, h=0.6, depth=0.05)
    # Side stair tower, back door.
    mass(x1, -4, x1 + 5, 4, H + 2, M("concrete"))
    door(x1 + 5, 0, 1.2, 2.3, "+x")
    door(-12, y1, 1.2, 2.3, "+y")
    return {"label": "Office building"}
