"""Mesa Shopping Center: an L-shaped plaza around a parking court in its inside corner.
The long wing fronts -y, the short wing at the east end fronts -x. Covered arcade along
both fronts, local stores with their own signs, and a tall pylon sign at the court."""
from kit import *

LONG = [("thrift", "awning_green"), ("video", None), ("phones", "awning_blue"), ("barber", "awning_red"), ("books", "awning_tan")]
SHORT = [("liquor", "awning_red"), ("laundry", "awning_blue"), ("pizza", None)]


def stores(names, a0, length, front):
    """Storefronts with a sign on the arcade fascia, along a -y facing front at plane y."""
    bay = length / len(names)
    for i, (name, awn) in enumerate(names):
        a, b = a0 + i * bay, a0 + (i + 1) * bay
        box("Details", a + 0.5, front - 0.12, 0, b - 0.5, front, 3.6, M("metal_dark"), sides={"-y": M("storefront")})
        sign(name, (a + b) / 2, front - 4.3, 4.9, w=bay * 0.55, h=0.9, depth=0.1)


def build():
    tile, roofc = mat("stucco_beige"), mat("painted_metal", (0.55, 0.28, 0.18))
    # Long wing: x -40..20, y -9..9 ; front at y = -9.
    lx0, lx1, ly0, ly1 = -40, 20, -9, 9
    mass(lx0, ly0, lx1, ly1, 5.5, mat("brick_tan"), sides={"-y": tile})
    parapet(lx0, ly0, lx1, ly1, 5.5, 0.6, 0.25, tile)
    stores(LONG, lx0, lx1 - lx0, ly0)
    # Short wing: x 20..38, y -45..9 ; its front at x = 20 faces the court (x < 20, y < -9).
    sx0, sx1, sy0, sy1 = 20, 38, -45, 9
    mass(sx0, sy0, sx1, sy1, 5.5, mat("brick_tan"), sides={"-x": tile})
    parapet(sx0, sy0, sx1, sy1, 5.5, 0.6, 0.25, tile)
    # Short wing storefronts face -x, onto the court.
    bay = (ly0 - sy0) / len(SHORT)
    for i, (name, awn) in enumerate(SHORT):
        a, b = sy0 + i * bay, sy0 + (i + 1) * bay
        box("Details", sx0 - 0.12, a + 0.5, 0, sx0, b - 0.5, 3.6, M("metal_dark"), sides={"-x": M("storefront")})
        sign(name, sx0 - 4.3, (a + b) / 2, 4.9, w=bay * 0.55, h=0.9, facing="-x", depth=0.1)
    roof_units(lx0, ly0, lx1, ly1, 5.5, 5, seed=91)
    roof_units(sx0, sy0, sx1, ly0, 5.5, 3, seed=92)
    # Arcade: mansard-style canopy on posts along both fronts.
    def arcade_x(x0, x1, y):
        flat_canopy(x0, y - 4, x1, y, 3.9, 0.3, M("metal_white"), posts=[(x, y - 3.7) for x in range(int(x0) + 2, int(x1), 6)])
        extrude("Details", [(y - 4.3, 4.2), (y - 3.3, 5.6), (y, 5.6), (y, 4.2)], "x", x0, x1, roofc)
    def arcade_y(y0, y1, x):
        flat_canopy(x - 4, y0, x, y1, 3.9, 0.3, M("metal_white"), posts=[(x - 3.7, y) for y in range(int(y0) + 2, int(y1), 6)])
        extrude("Details", [(x - 4.3, 4.2), (x, 4.2), (x, 5.6), (x - 3.3, 5.6)], "y", y0, y1, roofc)
    arcade_x(lx0, sx0, ly0)
    arcade_y(sy0, ly0 - 4, sx0)
    # Back doors.
    for x in range(int(lx0) + 6, int(lx1), 12):
        door(x, ly1, 1.1, 2.3, "+y")
    for y in range(int(sy0) + 6, int(sy1) - 6, 12):
        door(sx1, y, 1.1, 2.3, "+x")
    # Pylon sign beside the west end of the long wing, by the court entrance.
    px, py = lx0 - 4.5, ly0 - 1.5
    for dx in (-2.2, 2.2):
        box("Details", px + dx - 0.3, py - 0.3, -0.5, px + dx + 0.3, py + 0.3, 8.0, roofc)
        collider(px + dx - 0.3, py - 0.3, -0.5, px + dx + 0.3, py + 0.3, 8.0)
    box("Signs", px - 3.2, py - 0.4, 8.0, px + 3.2, py + 0.4, 11.2, roofc,
        sides={"-y": sign_mat("mesa_center"), "+y": sign_mat("mesa_center")}, bottom=True)
    box("Signs", px - 3.5, py - 0.6, 11.2, px + 3.5, py + 0.6, 11.7, M("metal_dark"), bottom=True)
    collider(px - 3.2, py - 0.4, 8.0, px + 3.2, py + 0.4, 11.7)
    return {"label": "Shopping center"}
