"""Summit Tower: a 16-storey glass office tower with a stone podium lobby, recessed
entrance, setback crown and rooftop mechanical penthouse."""
from kit import *


def build():
    W, D, FL, N = 30, 30, 3.6, 16
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    stone, metal = M("concrete"), M("metal_dark")
    lobby = 5.4
    # Podium lobby: stone piers with glass between, entrance recessed under the tower.
    mass(x0, y0, x1, y1, lobby, stone, sides={"-y": None})
    box("Walls", -9, y0 + 3, -1, 9, y0 + 3.2, lobby, metal, sides={"-y": M("storefront")}, fit_from=0)
    box("Walls", x0, y0, -1, -9, y0 + 3.2, lobby, stone)
    box("Walls", 9, y0, -1, x1, y0 + 3.2, lobby, stone)
    for x in (-6, 0, 6):
        box("Details", x - 0.6, y0, 0, x + 0.6, y0 + 1.2, lobby, stone)
        collider(x - 0.6, y0, 0, x + 0.6, y0 + 1.2, lobby)
    door(0, y0 + 2.95, 3.6, 3.0)
    sign("summit_tower", 0, y0 - 0.02, lobby + 0.7, w=8, h=1.0, depth=0.1)
    band(x0, y0, x1, y1, lobby, 0.6, 0.25, stone)
    # Tower shaft: glass curtain wall on every side.
    top = lobby + 0.6 + (N - 2) * FL
    box("Walls", x0, y0, lobby + 0.6, x1, y1, top, M("glass_curtain"), M("roof"))
    collider(x0, y0, lobby, x1, y1, top)
    for x in (x0, x1):        # metal corner fins
        for y in (y0, y1):
            box("Details", x - 0.25, y - 0.25, lobby + 0.6, x + 0.25, y + 0.25, top + 0.4, metal)
    # Setback crown: two more floors, inset 3 m.
    c0, c1, cy0, cy1 = x0 + 3, x1 - 3, y0 + 3, y1 - 3
    box("Walls", c0, cy0, top, c1, cy1, top + 2 * FL, M("glass_curtain"), M("roof"))
    collider(c0, cy0, top, c1, cy1, top + 2 * FL)
    parapet(x0, y0, x1, y1, top, 1.1, 0.3, metal, metal)
    # Penthouse, antenna.
    ptop = top + 2 * FL
    box("Roof", -5, -4, ptop, 5, 6, ptop + 4, M("metal"), M("roof"))
    parapet(c0, cy0, c1, cy1, ptop, 1.1, 0.3, metal, metal)
    cyl("Roof", 0, 1, ptop + 4, ptop + 16, 0.25, metal, 8)
    roof_units(c0, cy0, c1, cy1 - 8, ptop, 2, seed=61)
    door(8, y1, 1.2, 2.4, "+y")
    return {"label": "Office tower"}
