"""Gear & Gasket Auto: a block-built repair shop with three service bays, a small office
with a shop window, a tyre stack and a sign on the parapet."""
from kit import *


def build():
    W, D, H = 26, 14, 5.6
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    block, blue = M("concrete_plain"), mat("painted_metal", (0.2, 0.3, 0.45))
    mass(x0, y0, x1, y1, H, block)
    box("Walls", x0, y0 - 0.3, H - 0.4, x1, y0 + 0.1, H + 1.4, blue, M("metal_dark"), bottom=True)
    collider(x0, y0 - 0.3, H - 0.4, x1, y0 + 0.1, H + 1.4)
    sign("auto_repair", 2, y0 - 0.3, H + 0.5, w=13, h=1.3, depth=0.06)
    roof_units(x0, y0, x1, y1, H, 2, seed=151)
    # Service bays.
    for x in (-8, -2.5, 3):
        box("Details", x - 2.1, y0 - 0.1, 0, x + 2.1, y0, 4.4, M("metal_dark"), sides={"-y": M("garage_door")})
    # Office with a shop window and door.
    box("Details", 7, y0 - 0.12, 0, 12, y0, 3.2, M("metal_dark"), sides={"-y": M("storefront")})
    # Tyre stack and an oil drum or two on the side.
    for i in range(5):
        cyl("Details", x1 + 1.2, y0 + 2, i * 0.25, i * 0.25 + 0.24, 0.35, mat(None, (0.05, 0.05, 0.05), rough=0.9, name="rubber"), 10)
    for dy in (0, 0.8):
        cyl("Details", x1 + 1.1, y0 + 4 + dy, 0, 0.9, 0.3, mat("painted_metal", (0.25, 0.35, 0.2)), 10)
    door(0, y1, 1.0, 2.2, "+y")
    return {"label": "Auto repair"}
