"""Alpine Plaza: a 12-storey concrete office tower with ribbon windows, rising from a
four-storey punched-window base, with a colonnade at the street."""
from kit import *


def build():
    W, D, FL = 26, 26, 3.6
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    stone = M("concrete")
    base_h = 4 * FL
    # Ground floor set back behind a colonnade.
    mass(x0, y0 + 3, x1, y1, FL, mat("concrete_win"), sides={"-y": M("storefront")})
    box("Walls", x0, y0, FL, x1, y1, base_h, mat("concrete_win"), M("roof"), fit_from=FL)
    collider(x0, y0, FL, x1, y1, base_h)
    for x in range(int(x0) + 1, int(x1), 4):
        box("Details", x - 0.4, y0, -0.5, x + 0.4, y0 + 0.8, FL, stone)
        collider(x - 0.4, y0, -0.5, x + 0.4, y0 + 0.8, FL)
    door(0, y0 + 2.95, 3.0, 2.8)
    sign("alpine_plaza", 0, y0 - 0.02, FL + 0.55, w=7, h=0.9, depth=0.08)
    cornice(x0, y0, x1, y1, base_h, 0.3, 0.5, stone)
    # Tower, inset 3 m, ribbon windows.
    t0, t1, ty0, ty1 = x0 + 3, x1 - 3, y0 + 3, y1 - 3
    top = base_h + 8 * FL
    box("Walls", t0, ty0, base_h, t1, ty1, top, mat("concrete_ribbon"), M("roof"))
    collider(t0, ty0, base_h, t1, ty1, top)
    for z in (base_h + 4 * FL,):
        band(t0, ty0, t1, ty1, z - 0.1, 0.3, 0.15, stone)
    cornice(t0, ty0, t1, ty1, top, 0.6, 0.8, stone)
    parapet(x0, y0, x1, y1, base_h + 0.5, 1.0, 0.3, stone)
    box("Roof", -4, -2, top + 0.8, 4, 5, top + 4.0, M("metal"), M("roof"))
    roof_units(t0, ty0, t1, ty1, top + 0.8, 2, seed=71)
    return {"label": "Office tower"}
