"""Platte Logistics: a metal-clad distribution warehouse with a row of truck docks on the
front, a two-storey office at one corner, and a fenced trailer yard edge."""
from kit import *


def build():
    W, D, H = 60, 36, 10.0
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    siding, blue = mat("metal_siding"), mat("painted_metal", (0.2, 0.4, 0.6))
    mass(x0, y0, x1, y1, H, siding)
    band(x0, y0, x1, y1, H - 1.2, 0.8, 0.05, blue)
    roof_units(x0, y0, x1, y1, H, 4, seed=141)
    sign("platte_logistics", 8, y0 - 0.02, 7.6, w=16, h=2.0, depth=0.08)
    # Truck docks: raised doors with bumpers and seals, a dock apron below.
    for x in range(int(x0) + 16, int(x1) - 2, 6):
        box("Details", x - 1.8, y0 - 0.12, 1.2, x + 1.8, y0, 5.2, M("metal_dark"), sides={"-y": M("garage_door")})
        box("Details", x - 2.1, y0 - 0.6, 1.2, x - 1.8, y0, 5.4, M("metal_dark"))
        box("Details", x + 1.8, y0 - 0.6, 1.2, x + 2.1, y0, 5.4, M("metal_dark"))
        box("Details", x - 2.1, y0 - 0.6, 5.2, x + 2.1, y0, 5.5, M("metal_dark"), bottom=True)
        for bx in (x - 1.4, x + 1.4):
            box("Details", bx - 0.2, y0 - 0.35, 0.6, bx + 0.2, y0, 1.1, mat(None, (0.05, 0.05, 0.05), rough=0.9, name="rubber"))
    # Office at the front-left corner.
    ox0, ox1, oy0, oy1 = x0 - 0.01, x0 + 14, y0 - 4, y0 + 8
    mass(ox0, oy0, ox1, oy1, 7.2, mat("concrete_win"))
    parapet(ox0, oy0, ox1, oy1, 7.2, 0.8, 0.3, M("concrete"))
    door(x0 + 7, oy0, 2.0, 2.6)
    flat_canopy(x0 + 4, oy0 - 3, x0 + 10, oy0, 3.4, 0.35, blue, posts=[(x0 + 4.4, oy0 - 2.6), (x0 + 9.6, oy0 - 2.6)])
    # Ground-level drive-in door on the east side and back doors.
    box("Details", x1, -2, 0, x1 + 0.12, 3, 5.0, M("metal_dark"), sides={"+x": M("garage_door")})
    for x in (-15, 0, 15):
        door(x, y1, 1.2, 2.4, "+y")
    return {"label": "Warehouse"}
