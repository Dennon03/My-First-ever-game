"""Front Range Defense Command: a fenced military / government compound.

Front gate (south, -y) with guardhouse, barrier arm, jersey-barrier chicane and sandbags;
a hardened three-storey HQ at the back with a rooftop helipad, radar dome and comms mast;
a motor pool canopy with army trucks, vehicle garages, a watchtower and flagpoles.
Footprint 41 x 72 m (fits the pad the parking garage used to stand on)."""
import math

from kit import *

OLIVE = (0.33, 0.36, 0.24)


def jersey(x0, x1, y, group="Details"):
    """Concrete jersey barrier running along x, centred on y."""
    prof = [(y - 0.3, 0), (y + 0.3, 0), (y + 0.1, 0.3), (y + 0.08, 0.81), (y - 0.08, 0.81), (y - 0.1, 0.3)]
    extrude(group, prof, "x", x0, x1, M("concrete_plain"))
    collider(x0, y - 0.3, 0, x1, y + 0.3, 0.81)


def sandbags(x0, y0, x1, y1, rows=3, group="Details"):
    bag = mat("painted_metal", (0.55, 0.5, 0.38), rough=0.95)
    along_x = abs(x1 - x0) >= abs(y1 - y0)
    L = abs(x1 - x0) if along_x else abs(y1 - y0)
    for r in range(rows):
        off = 0.3 if r % 2 else 0.0
        n = int((L - off) / 0.6)
        for i in range(n):
            a = (min(x0, x1) if along_x else min(y0, y1)) + off + i * 0.6
            if along_x:
                box(group, a + 0.02, y0 - 0.2, r * 0.22, a + 0.58, y0 + 0.2, r * 0.22 + 0.2, bag)
            else:
                box(group, x0 - 0.2, a + 0.02, r * 0.22, x0 + 0.2, a + 0.58, r * 0.22 + 0.2, bag)
    if along_x:
        collider(min(x0, x1), y0 - 0.2, 0, max(x0, x1), y0 + 0.2, rows * 0.22)
    else:
        collider(x0 - 0.2, min(y0, y1), 0, x0 + 0.2, max(y0, y1), rows * 0.22)


def wheel(x0, x1, y, r=0.55, group="Details"):
    prof = [(y + r * math.cos(a), r + r * math.sin(a)) for a in [i * math.pi / 4 for i in range(8)]]
    extrude(group, prof, "x", x0, x1, mat(None, (0.05, 0.05, 0.05), rough=0.9, name="rubber"))


def truck(x, y, flip=False, group="Details"):
    """Army cargo truck pointing -y (or +y if flip), centred at (x, y)."""
    s = 1 if flip else -1
    olive = mat("painted_metal", OLIVE)
    canvas = mat("painted_metal", (0.4, 0.42, 0.3), rough=0.95)
    cab = y + s * 2.6
    box(group, x - 1.2, min(cab - s * 1.0, cab + s * 1.0), 0.9, x + 1.2, max(cab - s * 1.0, cab + s * 1.0), 2.7, olive)
    box(group, x - 1.15, min(cab + s * 1.0, cab + s * 1.05), 1.8, x + 1.15, max(cab + s * 1.0, cab + s * 1.05), 2.5, M("glass"))
    box(group, x - 1.25, y - 2.4 + (0 if flip else -0.0), 0.9, x + 1.25, y + 2.4, 1.5, olive)        # bed
    box(group, x - 1.2, y - 2.3, 1.5, x + 1.2, y + 2.3, 3.0, canvas)                                 # canvas cover
    box(group, x - 1.0, min(y - 3.6, y + 3.6), 0.5, x + 1.0, max(y - 3.6, y + 3.6), 0.9, M("metal_dark"))   # chassis
    for wy in (cab, y - 1.0, y + 1.6) if not flip else (cab, y + 1.0, y - 1.6):
        for wx in (x - 1.25, x + 0.95):
            wheel(wx, wx + 0.3, wy)
    collider(x - 1.25, y - 3.6, 0, x + 1.25, y + 3.6, 3.0)


def build():
    W, D = 41, 72
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    olive = mat("painted_metal", OLIVE)
    concrete = M("concrete")

    # Perimeter fence with a gate gap in the front.
    fx0, fx1, fy0, fy1 = x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5
    fence(fx0, fy0, -4.5, fy0)
    fence(4.5, fy0, fx1, fy0)
    fence(fx0, fy1, fx1, fy1)
    fence(fx0, fy0, fx0, fy1)
    fence(fx1, fy0, fx1, fy1)
    for x in (-4.5, 4.5):                                   # gate posts
        box("Details", x - 0.3, fy0 - 0.3, -0.3, x + 0.3, fy0 + 0.3, 3.2, concrete)
        collider(x - 0.3, fy0 - 0.3, 0, x + 0.3, fy0 + 0.3, 3.2)
    sign("restricted", -12.5, fy0 - 0.06, 1.6, w=6, h=0.9, depth=0.04)
    sign("restricted", 12.5, fy0 - 0.06, 1.6, w=6, h=0.9, depth=0.04)

    # Guardhouse, barrier arm, chicane and sandbags at the gate.
    gx0, gx1, gy0, gy1 = 5.5, 10, fy0 + 1, fy0 + 5
    mass(gx0, gy0, gx1, gy1, 3.0, M("concrete_plain"))
    box("Walls", gx0 - 0.4, gy0 - 0.4, 3.0, gx1 + 0.4, gy1 + 0.4, 3.4, olive, M("roof"), bottom=True)
    for key, (a, b, c, d) in {"-y": (gx0 + 0.6, gy0 - 0.05, gx1 - 0.6, gy0), "-x": (gx0 - 0.05, gy0 + 0.6, gx0, gy1 - 0.6)}.items():
        box("Details", a, b, 1.1, c, d, 2.4, M("metal_dark"), sides={key: M("glass")})
    door(gx1 - 1.2, gy1, 0.9, 2.1, "+y")
    box("Details", 4.4, fy0 + 0.6, 0.9, 4.8, fy0 + 1.0, 1.3, M("metal_dark"))
    box("Details", -4.2, fy0 + 0.72, 1.0, 4.4, fy0 + 0.88, 1.15, mat("painted_metal", (0.85, 0.15, 0.1)))
    jersey(-5.0, 0.5, fy0 + 8)
    jersey(-0.5, 5.0, fy0 + 13)
    sandbags(gx0 - 1.5, gy0 - 1.2, gx1 + 0.5, gy0 - 1.2)
    sandbags(-10, fy0 + 3, -6, fy0 + 3)

    # Headquarters: hardened concrete, slit windows, blast wall and canopy at the entrance.
    hx0, hx1, hy0, hy1 = -17, 17, 7, 33
    H = 11.4
    mass(hx0, hy0, hx1, hy1, H, mat("concrete_win"))
    band(hx0, hy0, hx1, hy1, -0.5, 1.2, 0.15, concrete)
    cornice(hx0, hy0, hx1, hy1, H, 0.4, 0.7, olive)
    parapet(hx0, hy0, hx1, hy1, H + 0.7, 1.0, 0.35, concrete)
    door(0, hy0, 2.6, 2.8)
    flat_canopy(-5, hy0 - 4, 5, hy0, 3.4, 0.6, concrete, posts=[(-4.6, hy0 - 3.6), (4.6, hy0 - 3.6)])
    box("Walls", -6, hy0 - 7.5, -0.5, 6, hy0 - 6.9, 2.4, concrete, M("concrete_plain"))      # blast wall
    collider(-6, hy0 - 7.5, -0.5, 6, hy0 - 6.9, 2.4)
    sign("defense_command", 0, hy0, 8.6, w=14, h=1.3, depth=0.12)
    for x in (-8.5, 8.5):                                    # flagpoles
        cyl("Details", x, hy0 - 5, -0.5, 11, 0.1, M("metal"), 8)
        box("Details", x + 0.1, hy0 - 5.02, 9.2, x + 2.5, hy0 - 4.98, 10.8, olive if x < 0 else mat("painted_metal", (0.2, 0.25, 0.5)))

    # Roof: helipad (square ring + H), radar dome, comms mast, plant.
    rz = H + 0.7
    pad = mat("painted_metal", (0.9, 0.75, 0.15))
    white = M("metal_white")
    cx, cy = -4, 20
    box("Roof", cx - 6, cy - 6, rz, cx + 6, cy + 6, rz + 0.25, M("concrete_plain"))
    for a, b, c, d in [(cx - 5.5, cy - 5.5, cx + 5.5, cy - 5.1), (cx - 5.5, cy + 5.1, cx + 5.5, cy + 5.5),
                       (cx - 5.5, cy - 5.1, cx - 5.1, cy + 5.1), (cx + 5.1, cy - 5.1, cx + 5.5, cy + 5.1)]:
        box("Roof", a, b, rz + 0.25, c, d, rz + 0.27, pad)
    for a, b, c, d in [(cx - 2.0, cy - 2.5, cx - 1.3, cy + 2.5), (cx + 1.3, cy - 2.5, cx + 2.0, cy + 2.5), (cx - 1.3, cy - 0.35, cx + 1.3, cy + 0.35)]:
        box("Roof", a, b, rz + 0.25, c, d, rz + 0.27, white)
    collider(cx - 6, cy - 6, rz, cx + 6, cy + 6, rz + 0.25)
    dx, dy, r = 11, 27, 2.6                                  # radome on a drum
    cyl("Roof", dx, dy, rz, rz + 1.2, r * 0.8, concrete, 16)
    for i in range(6):
        a0, a1 = math.pi / 2 * i / 6, math.pi / 2 * (i + 1) / 6
        cyl("Roof", dx, dy, rz + 1.2 + r * math.sin(a0), rz + 1.2 + r * math.sin(a1), r * math.cos(a1 * 0.5 + a0 * 0.5), white, 16)
    collider(dx - r, dy - r, rz, dx + r, dy + r, rz + 1.2 + r)
    mx, my = 13, 11                                          # lattice comms mast
    for ox, oy in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
        box("Roof", mx + ox - 0.05, my + oy - 0.05, rz, mx + ox + 0.05, my + oy + 0.05, rz + 16, M("metal"))
    for z in range(int(rz) + 2, int(rz) + 16, 2):
        box("Roof", mx - 0.55, my - 0.55, z, mx + 0.55, my + 0.55, z + 0.06, M("metal"), sides={"top": None})
    cyl("Roof", mx, my, rz + 16, rz + 19, 0.05, M("metal"), 6)
    hvac(10, 17, rz); hvac(-14, 28, rz, 3, 2)

    # Motor pool: canopy with trucks, and a garage block with three bays.
    flat_canopy(-18.5, -18, -3, -4, 5.0, 0.4, olive, posts=[(-18, -17.5), (-3.5, -17.5), (-18, -4.5), (-3.5, -4.5)])
    truck(-14.5, -11)
    truck(-7, -11, flip=True)
    mass(3, -20, 18.5, -4, 6.0, M("concrete_plain"))
    parapet(3, -20, 18.5, -4, 6.0, 0.6, 0.3, M("concrete_plain"), olive)
    for x in (6, 10.75, 15.5):
        box("Details", x - 2, -20.1, 0, x + 2, -20, 4.5, M("metal_dark"), sides={"-y": M("garage_door")})
    truck(14, -26, flip=False)

    # Watchtower in the front-left corner.
    tx, ty = fx0 + 2.5, fy0 + 2.5
    for ox, oy in ((-1.3, -1.3), (1.3, -1.3), (1.3, 1.3), (-1.3, 1.3)):
        box("Details", tx + ox - 0.12, ty + oy - 0.12, -0.3, tx + ox + 0.12, ty + oy + 0.12, 6.0, olive)
    box("Details", tx - 1.6, ty - 1.6, 6.0, tx + 1.6, ty + 1.6, 6.25, M("concrete_plain"), bottom=True)
    for a, b, c, d in [(tx - 1.6, ty - 1.6, tx + 1.6, ty - 1.45), (tx - 1.6, ty + 1.45, tx + 1.6, ty + 1.6),
                       (tx - 1.6, ty - 1.45, tx - 1.45, ty + 1.45), (tx + 1.45, ty - 1.45, tx + 1.6, ty + 1.45)]:
        box("Details", a, b, 6.25, c, d, 7.3, olive)
    for ox, oy in ((-1.5, -1.5), (1.5, -1.5), (1.5, 1.5), (-1.5, 1.5)):
        box("Details", tx + ox - 0.06, ty + oy - 0.06, 7.3, tx + ox + 0.06, ty + oy + 0.06, 8.6, olive)
    box("Details", tx - 1.9, ty - 1.9, 8.6, tx + 1.9, ty + 1.9, 8.8, olive, bottom=True)
    collider(tx - 1.6, ty - 1.6, 0, tx + 1.6, ty + 1.6, 8.8)

    # Fuel tank and generator by the HQ.
    for i, yy in enumerate((0.5, 3.0)):
        cyl("Details", -15.5, yy, -0.2, 2.2, 1.0, olive, 12)
    box("Details", 12, 1, -0.3, 16, 4, 2.4, olive)
    collider(12, 1, -0.3, 16, 4, 2.4)
    collider(-16.5, -0.5, 0, -14.5, 4, 2.2)
    return {"label": "Military / government compound"}
