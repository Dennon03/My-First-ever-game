"""Fire Station 7: a two-storey brick station with three apparatus bays, a hose-drying
tower, crew quarters above and a flagpole."""
from kit import *


def build():
    W, D = 30, 22
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    brick, stone = mat("brick_red"), M("concrete")
    H = 8.4
    mass(x0, y0, x1, y1, H, mat("brick_red_win"), sides={"-y": brick})
    cornice(x0, y0, x1, y1, H, 0.4, 0.5, stone)
    parapet(x0, y0, x1, y1, H + 0.5, 0.8, 0.3, brick, M("concrete_plain"))
    band(x0, y0, x1, y1, 5.0, 0.35, 0.1, stone)
    # Apparatus bays: roll-up doors in stone surrounds, with an apron in front.
    for i, x in enumerate((-10.5, -4.5, 1.5)):
        box("Details", x - 2.4, y0 - 0.2, 0, x + 2.4, y0, 4.9, stone, sides={"-y": None})
        box("Details", x - 2.0, y0 - 0.1, 0, x + 2.0, y0, 4.5, M("metal_dark"), sides={"-y": M("garage_door")})
    box("Details", x0, y0 - 10, -0.4, 5, y0, 0.12, M("concrete_plain"))
    collider(x0, y0 - 10, -0.4, 5, y0, 0.12)
    # Office entrance and windows on the right of the front.
    door(9, y0, 1.6, 2.6)
    for x in (6.5, 11.5):
        box("Details", x - 0.9, y0 - 0.08, 1.0, x + 0.9, y0, 3.6, M("metal_white"), sides={"-y": M("glass")})
    for x in range(int(x0) + 3, int(x1), 4):       # second floor windows
        box("Details", x - 0.8, y0 - 0.08, 5.8, x + 0.8, y0, 7.8, M("metal_white"), sides={"-y": M("glass")})
    sign("fire_station", -4.5, y0 - 0.2, 5.2 + 0.0, w=9, h=0.9, depth=0.05)
    # Hose tower at the back corner.
    mass(x1 - 6, y1 - 6, x1, y1, 16, brick)
    cornice(x1 - 6, y1 - 6, x1, y1, 16, 0.3, 0.5, stone)
    extrude("Roof", [(x1 - 6.4, 16.5), (x1 + 0.4, 16.5), (x1 - 3, 18.5)], "y", y1 - 6.4, y1 + 0.4, mat("painted_metal", (0.35, 0.2, 0.15)))
    # Flagpole and a hydrant.
    cyl("Details", x1 + 3, y0 - 4, -0.5, 11, 0.1, M("metal"), 8)
    box("Details", x1 + 3.1, y0 - 4.02, 9.2, x1 + 5.4, y0 - 3.98, 10.8, mat("painted_metal", (0.6, 0.15, 0.15)))
    cyl("Details", x0 - 1.5, y0 - 3, -0.2, 0.8, 0.2, mat("painted_metal", (0.8, 0.15, 0.1)), 8)
    box("Details", -10, y1, 0, -6, y1 + 0.1, 4.5, M("metal_dark"), sides={"+y": M("garage_door")})
    return {"label": "Fire station"}
