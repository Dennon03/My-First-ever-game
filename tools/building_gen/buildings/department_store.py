"""Halverson's department store: two tall floors of brick with stone bands, display
windows, a recessed entrance under a canopy and a big name sign."""
from kit import *


def build():
    W, D, H = 50, 36, 13.0
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    brick, stone = mat("brick_red"), M("concrete")
    mass(x0, y0, x1, y1, H, brick)
    # Stone base, mid band and cornice.
    band(x0, y0, x1, y1, -0.5, 1.1, 0.1, stone)
    band(x0, y0, x1, y1, 6.2, 0.5, 0.12, stone)
    cornice(x0, y0, x1, y1, H, 0.5, 0.6, stone)
    parapet(x0, y0, x1, y1, H + 0.6, 0.6, 0.3, brick)
    roof_units(x0, y0, x1, y1, H + 0.6, 8, seed=31)
    # Upper floor: tall windows in stone frames.
    for face_y, key in ((y0, "-y"), (y1, "+y")):
        for x in range(int(x0) + 5, int(x1) - 3, 5):
            s = -1 if key == "-y" else 1
            box("Details", x - 1.2, min(face_y, face_y + s * 0.15), 7.3, x + 1.2, max(face_y, face_y + s * 0.15), 11.8, stone, sides={key: M("glass")})
    for face_x, key in ((x0, "-x"), (x1, "+x")):
        for y in range(int(y0) + 5, int(y1) - 3, 5):
            s = -1 if key == "-x" else 1
            box("Details", min(face_x, face_x + s * 0.15), y - 1.2, 7.3, max(face_x, face_x + s * 0.15), y + 1.2, 11.8, stone, sides={key: M("glass")})
    # Display windows on the ground floor front and sides.
    for a, b in [(-23, -9), (9, 23)]:
        box("Details", a, y0 - 0.15, 0.6, b, y0, 5.0, M("metal_dark"), sides={"-y": M("storefront")})
    box("Details", x0 - 0.15, -14, 0.6, x0, 6, 5.0, M("metal_dark"), sides={"-x": M("storefront")})
    box("Details", x1, -14, 0.6, x1 + 0.15, 6, 5.0, M("metal_dark"), sides={"+x": M("storefront")})
    # Entrance: recessed glazing, revolving-door drum, canopy and sign above.
    box("Details", -7, y0 - 0.1, 0, 7, y0 + 0.05, 5.2, M("metal_dark"), sides={"-y": M("storefront")})
    cyl("Details", 0, y0 - 1.2, 0, 3.0, 1.3, M("glass"), 16, M("metal_dark"))
    flat_canopy(-8, y0 - 4.5, 8, y0, 5.4, 0.6, M("metal_dark"), posts=[(-7.5, y0 - 4.2), (7.5, y0 - 4.2)])
    sign("halversons", 0, y0 - 0.2, 9.5, w=16, h=2.8)
    # Service yard at the back.
    for x in (-10, -4):
        box("Details", x - 2, y1, 0, x + 2, y1 + 0.1, 4.5, M("metal_dark"), sides={"+y": M("garage_door")})
    door(10, y1 + 0.02, 1.2, 2.4, "+y")
    return {"label": "Department store"}
