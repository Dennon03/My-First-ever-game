"""City Hall: three storeys of tan brick and stone, a central pavilion with a columned
portico and pediment, broad steps, a clock cupola and two flagpoles."""
from kit import *


def build():
    W, D, FL = 40, 22, 3.8
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    stone, brick = M("concrete"), mat("brick_tan_win")
    H = 3 * FL
    mass(x0, y0, x1, y1, H, brick)
    band(x0, y0, x1, y1, -0.5, 1.5, 0.12, stone)          # rusticated base
    band(x0, y0, x1, y1, FL, 0.35, 0.1, stone)
    cornice(x0, y0, x1, y1, H, 0.6, 0.7, stone)
    parapet(x0, y0, x1, y1, H + 0.7, 0.9, 0.35, stone, M("concrete_plain"))
    # Central pavilion projecting forward, a storey taller.
    px0, px1, py0 = -9, 9, y0 - 3
    mass(px0, py0, px1, y0, H + FL, stone)
    cornice(px0, py0, px1, y0, H + FL, 0.5, 0.6, M("concrete_plain"))
    # Portico on a platform with steps.
    qy = py0 - 6
    box("Details", px0 - 1, qy, -0.5, px1 + 1, py0, 1.2, M("concrete_plain"))
    collider(px0 - 1, qy, -0.5, px1 + 1, py0, 1.2)
    stairs_up(px0 + 1, px1 - 1, qy, 1.2)
    for x in (-7.5, -4.5, -1.5, 1.5, 4.5, 7.5):
        cyl("Details", x, qy + 0.9, 1.2, 9.2, 0.55, M("concrete_plain"), 16)
        collider(x - 0.55, qy + 0.35, 1.2, x + 0.55, qy + 1.45, 9.2)
    box("Details", px0 - 0.5, qy, 9.2, px1 + 0.5, py0, 10.4, M("concrete_plain"), bottom=True)
    extrude("Details", [(px0 - 0.7, 10.4), (px1 + 0.7, 10.4), (0, 13.0)], "y", qy, py0, M("concrete_plain"))
    sign("city_hall", 0, qy, 9.8, w=8, h=0.9, depth=0.05)
    door(0, py0, 3.0, 3.8)
    for x in (-4.5, 4.5):
        box("Details", x - 1.0, py0 - 0.1, 2.0, x + 1.0, py0, 7.0, M("metal_dark"), sides={"-y": M("glass")})
    # Cupola with clock faces.
    ct = H + FL
    box("Roof", -3, -3, ct, 3, 3, ct + 4, stone, M("concrete_plain"))
    for key, (cx, cy) in {"-y": (0, -3), "+y": (0, 3), "-x": (-3, 0), "+x": (3, 0)}.items():
        s = -1 if key[0] == "-" else 1
        if key in ("-y", "+y"):
            box("Roof", cx - 1.1, min(cy, cy + s * 0.1), ct + 1.4, cx + 1.1, max(cy, cy + s * 0.1), ct + 3.6, M("metal_white"))
        else:
            box("Roof", min(cx, cx + s * 0.1), cy - 1.1, ct + 1.4, max(cx, cx + s * 0.1), cy + 1.1, ct + 3.6, M("metal_white"))
    extrude("Roof", [(-3.4, ct + 4), (3.4, ct + 4), (0, ct + 8)], "y", -3.4, 3.4, mat("painted_metal", (0.3, 0.45, 0.4)))
    collider(-3, -3, ct, 3, 3, ct + 4)
    # Flagpoles either side of the steps.
    for x in (px0 - 4, px1 + 4):
        cyl("Details", x, qy - 1, -0.5, 12, 0.1, M("metal"), 8)
        box("Details", x + 0.1, qy - 1.02, 10.0, x + 2.6, qy - 0.98, 11.6, mat("painted_metal", (0.6, 0.15, 0.15)))
    door(0, y1, 2.0, 2.6, "+y")
    return {"label": "City hall"}
