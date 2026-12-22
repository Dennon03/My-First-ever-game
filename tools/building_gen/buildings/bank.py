"""Front Range Bank: a stone bank hall with a columned portico, tall windows, and a
two-lane drive-through canopy on the east side."""
from kit import *


def build():
    W, D, H = 24, 18, 7.5
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    stone = M("concrete")
    mass(x0, y0, x1, y1, H, stone)
    cornice(x0, y0, x1, y1, H, 0.45, 0.6, M("concrete_plain"))
    parapet(x0, y0, x1, y1, H + 0.6, 0.8, 0.3, stone, M("concrete_plain"))
    roof_units(x0, y0, x1, y1, H + 0.6, 2, seed=51)
    # Tall windows on all sides.
    for x in (-8, -4, 4, 8):
        for yy, key in ((y0, "-y"), (y1, "+y")):
            s = -1 if key == "-y" else 1
            box("Details", x - 0.9, min(yy, yy + s * 0.1), 1.0, x + 0.9, max(yy, yy + s * 0.1), 5.8, M("metal_dark"), sides={key: M("glass")})
    for y in (-4, 0, 4):
        box("Details", x0 - 0.1, y - 0.9, 1.0, x0, y + 0.9, 5.8, M("metal_dark"), sides={"-x": M("glass")})
    # Portico: platform, steps, six columns, entablature and pediment.
    py0 = y0 - 4.5
    box("Details", -9, py0, -0.5, 9, y0, 0.7, M("concrete_plain"))
    collider(-9, py0, -0.5, 9, y0, 0.7)
    stairs_up(-6, 6, py0, 0.7)
    for x in (-7.5, -4.5, -1.5, 1.5, 4.5, 7.5):
        cyl("Details", x, py0 + 0.8, 0.7, 6.6, 0.45, M("concrete_plain"), 14)
        collider(x - 0.45, py0 + 0.35, 0.7, x + 0.45, py0 + 1.25, 6.6)
    box("Details", -9, py0, 6.6, 9, y0, 7.6, M("concrete_plain"), bottom=True)
    extrude("Details", [(-9.2, 7.6), (9.2, 7.6), (0, 9.4)], "y", py0, y0, M("concrete_plain"))
    sign("front_range_bank", 0, py0, 7.1, w=10, h=0.8, depth=0.05)
    door(0, y0, 2.4, 3.6)
    # Drive-through canopy over two lanes on the east side.
    flat_canopy(x1, -6, x1 + 9, 6, 4.2, 0.5, stone, posts=[(x1 + 4.5, -5.5), (x1 + 8.6, -5.5), (x1 + 4.5, 5.5), (x1 + 8.6, 5.5)])
    box("Details", x1 + 3.8, -2, -0.3, x1 + 5.2, 2, 0.2, M("concrete_plain"))
    box("Details", x1 + 4.1, -0.6, 0.2, x1 + 4.9, 0.6, 1.6, mat("painted_metal", (0.2, 0.3, 0.5)))  # tube station
    collider(x1 + 3.8, -2, -0.3, x1 + 5.2, 2, 1.6)
    box("Details", x1, -1.2, 1.0, x1 + 0.1, 1.2, 2.2, M("metal_dark"), sides={"+x": M("glass")})  # teller window
    door(-6, y1, 1.2, 2.4, "+y")
    return {"label": "Bank"}
