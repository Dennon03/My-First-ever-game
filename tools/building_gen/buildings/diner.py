"""Rocky's Diner: a stainless-steel roadside diner with rounded ends, a band of windows,
a glass entry vestibule and a pole sign."""
from kit import *


def build():
    L, R, H = 14, 5, 4.2                      # straight length, end radius, height
    steel = mat("painted_metal", (0.85, 0.87, 0.9))
    teal = mat("painted_metal", (0.25, 0.65, 0.65))
    # Body: box between two half-cylinders.
    box("Walls", -L / 2, -R, -0.6, L / 2, R, H, steel, M("roof"), sides={"-x": None, "+x": None})
    collider(-L / 2 - R, -R, -0.6, L / 2 + R, R, H)
    for cx, a0 in ((-L / 2, 90), (L / 2, -90)):
        import math
        seg = 10
        pts = [(cx + R * math.cos(math.radians(a0 + 180 * i / seg)), R * math.sin(math.radians(a0 + 180 * i / seg))) for i in range(seg + 1)]
        for i in range(seg):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            face("Walls", [(ax, ay, -0.6), (bx, by, -0.6), (bx, by, H), (ax, ay, H)], steel)
        face("Walls", [(p[0], p[1], H) for p in pts], M("roof"))
        # Window band and teal stripes follow the curve.
        for i in range(seg):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            for z0, z1, m in ((1.2, 2.6, M("glass")), (0.5, 0.8, teal), (3.2, 3.5, teal)):
                k = 1.03
                face("Details", [(cx + (ax - cx) * k, ay * k, z0), (cx + (bx - cx) * k, by * k, z0),
                                 (cx + (bx - cx) * k, by * k, z1), (cx + (ax - cx) * k, ay * k, z1)], m)
    for y, key in ((-R, "-y"), (R, "+y")):
        s = -1 if key == "-y" else 1
        box("Details", -L / 2, min(y, y + s * 0.15), 1.2, L / 2, max(y, y + s * 0.15), 2.6, M("metal_dark"), sides={key: M("glass")})
        box("Details", -L / 2, min(y, y + s * 0.15), 0.5, L / 2, max(y, y + s * 0.15), 0.8, teal)
        box("Details", -L / 2, min(y, y + s * 0.15), 3.2, L / 2, max(y, y + s * 0.15), 3.5, teal)
    # Entry vestibule at the front.
    box("Walls", -2, -R - 2.5, -0.6, 2, -R, 3.4, M("metal_dark"), M("roof"), sides={"-y": M("storefront")}, fit_from=0)
    collider(-2, -R - 2.5, -0.6, 2, -R, 3.4)
    sign("diner", 0, -R - 0.15, H + 0.8, w=8, h=1.4)
    box("Details", -4.2, -R - 0.15, H - 0.2, 4.2, -R + 0.3, H + 0.1, steel)
    # Pole sign.
    box("Details", L / 2 + R + 3, -R - 4, -0.5, L / 2 + R + 3.4, -R - 3.6, 6.5, M("metal_dark"))
    box("Signs", L / 2 + R + 3.2 - 3, -R - 4.2, 6.5, L / 2 + R + 3.2 + 3, -R - 3.4, 8.5, teal,
        sides={"-y": sign_mat("diner"), "+y": sign_mat("diner")}, bottom=True)
    collider(L / 2 + R + 3, -R - 4, 0, L / 2 + R + 3.4, -R - 3.6, 8.5)
    hvac(-3, 1, H); hvac(3, 1, H, 1.6, 1.2)
    door(4, R, 1.0, 2.2, "+y")
    return {"label": "Diner"}
