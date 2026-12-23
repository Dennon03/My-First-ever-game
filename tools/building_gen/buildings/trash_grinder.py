"""Trash grinder: the depot's compactor for medium and large junk. Items go into the open
hopper on top, two shredder rollers in the throat (Godot spins them) chew them up, and
when enough has gone in a strapped 0.8 m cube is pushed out onto the tray at the front.

Origin = centre of the footprint on the floor; front (-Y, Godot +Z) faces into the room.
Godot adds (scripts/salvage/grinder.gd): rollers, the fill gauge, dust, the cube.
  hopper throat centre  (0, 0.15, 1.40)      rollers along x at y 0.0 / 0.3
  gauge window          x 0.55..0.9, z 0.45..1.25 on the front face (y = -0.6)
  cube exit             tray top z 0.32, centre (0, -1.0)
"""
from _salvage import *

BX, BY0, BY1 = 1.0, -0.6, 0.9      # body half width, front, back
BZ0, BZ1 = 0.25, 1.35              # body bottom, top (= hopper throat)
RIM = 1.9                          # hopper rim height


def build():
    k = mats()
    yel, steel, dark, galv, chev, tread, rubber, void = (k[n] for n in ("yel", "steel", "dark", "galv", "chev", "tread", "rubber", "void"))
    grey = mat("painted_metal", (0.42, 0.45, 0.47), name="machine_grey")

    # Plinth and body.
    box("Details", -1.25, -1.05, 0.0, 1.25, 1.05, BZ0, steel)
    box("Details", -BX, BY0, BZ0, BX, BY1, BZ1, yel)
    box("Details", -BX - 0.01, BY0 - 0.01, BZ1 - 0.16, BX + 0.01, BY1 + 0.01, BZ1, chev, top=yel)
    # Ribs on the sides.
    for y in (-0.3, 0.3):
        for s in (-1, 1):
            a, b = sorted((s * BX, s * (BX + 0.05)))
            box("Details", a, y - 0.04, BZ0, b, y + 0.04, BZ1 - 0.16, yel)

    # Hopper: four sloped walls from the throat out to the rim, yellow outside, dark inside.
    ti = (-0.72, -0.4, 0.72, 0.7)          # throat rectangle (x0, y0, x1, y1)
    ri = (-1.15, -0.8, 1.15, 1.05)         # rim rectangle
    tz, rz = BZ1, RIM
    T = [(ti[0], ti[1]), (ti[2], ti[1]), (ti[2], ti[3]), (ti[0], ti[3])]
    R = [(ri[0], ri[1]), (ri[2], ri[1]), (ri[2], ri[3]), (ri[0], ri[3])]
    for i in range(4):
        j = (i + 1) % 4
        quad = [(T[i][0], T[i][1], tz), (T[j][0], T[j][1], tz), (R[j][0], R[j][1], rz), (R[i][0], R[i][1], rz)]
        face("Details", quad, dark)                       # inside (faces up/in)
        face("Details", quad[::-1], yel)                  # outside
    # Throat floor (dark void below the rollers) and a rim lip with chevrons.
    face("Details", [(ti[0], ti[1], tz - 0.3), (ti[2], ti[1], tz - 0.3), (ti[2], ti[3], tz - 0.3), (ti[0], ti[3], tz - 0.3)], void)
    for i in range(4):
        j = (i + 1) % 4
        x0, y0 = R[i]; x1, y1 = R[j]
        if y0 == y1:
            box("Details", min(x0, x1) - 0.05, y0 - 0.05, rz, max(x0, x1) + 0.05, y0 + 0.05, rz + 0.08, chev, bottom=True)
        else:
            box("Details", x0 - 0.05, min(y0, y1) - 0.05, rz, x0 + 0.05, max(y0, y1) + 0.05, rz + 0.08, chev, bottom=True)
    # Roller bearing blocks either side of the throat.
    for s in (-1, 1):
        box("Details", s * 0.72 - 0.06, -0.15, tz - 0.25, s * 0.72 + 0.06, 0.45, tz + 0.05, steel)
    # Hopper braces down to the body.
    for s in (-1, 1):
        for y in (ri[1] + 0.15, ri[3] - 0.15):
            tube("Details", [(s * 1.1, y, rz - 0.05), (s * (BX - 0.02), y * 0.8, BZ1 - 0.1)], 0.035, steel)

    # Cube exit: dark mouth with a guillotine gate frame, tray out front with side lips.
    box("Details", -0.55, BY0 - 0.06, BZ0, -0.47, BY0, 1.25, steel)
    box("Details", 0.47, BY0 - 0.06, BZ0, 0.55, BY0, 1.25, steel)
    box("Details", -0.55, BY0 - 0.06, 1.17, 0.55, BY0, 1.27, steel)
    face("Details", [(-0.47, BY0 - 0.005, BZ0 + 0.07), (0.47, BY0 - 0.005, BZ0 + 0.07), (0.47, BY0 - 0.005, 1.17),
                     (-0.47, BY0 - 0.005, 1.17)], void)
    box("Details", -0.6, -1.45, BZ0, 0.6, BY0, 0.32, steel, sides={"top": tread})
    for s in (-1, 1):
        a, b = sorted((s * 0.6, s * 0.66))
        box("Details", a, -1.45, BZ0, b, BY0, 0.48, yel)

    # Fill gauge window (Godot draws the level inside it).
    box("Details", 0.5, BY0 - 0.04, 0.4, 0.95, BY0, 1.3, steel)
    face("Details", [(0.55, BY0 - 0.041, 0.45), (0.9, BY0 - 0.041, 0.45), (0.9, BY0 - 0.041, 1.25), (0.55, BY0 - 0.041, 1.25)], void)

    # Drive motor on the right side, belt guard, junction box.
    pipe_y("Details", BX + 0.22, 0.72, -0.35, 0.55, 0.2, grey, 14)
    box("Details", BX + 0.02, -0.25, BZ0, BX + 0.42, 0.45, 0.5, steel)                 # motor saddle
    box("Details", BX, 0.55, 0.45, BX + 0.24, 0.85, 1.25, yel)                         # belt guard
    for k2 in range(5):
        y = -0.3 + k2 * 0.18
        box("Details", BX + 0.4, y, 0.62, BX + 0.43, y + 0.05, 0.82, grey)              # cooling fins
    # Control pedestal on the left, with a red stop button and a lamp.
    box("Details", -1.25, -1.0, BZ0, -1.05, -0.7, 1.45, steel)
    box("Details", -1.27, -1.02, 1.1, -1.03, -0.68, 1.45, grey)
    cyl("Details", -1.15, -1.03, 1.3, 1.34, 0.04, mat(None, (0.8, 0.05, 0.03), rough=0.4, name="stop_red"), 10)
    box("Details", -1.2, -1.04, 1.16, -1.1, -1.02, 1.22, mat(None, (0.2, 1.0, 0.3), emit=(0.2, 1.0, 0.3), name="run_green"))
    # Feed pipe for the hydraulics along the back.
    pipe_x("Details", BY1 + 0.08, 0.5, -BX, BX, 0.05, galv)

    collider(-1.25, -1.05, 0.0, 1.25, 1.05, BZ1)
    collider(-1.2, -0.85, BZ1, 1.2, 1.1, RIM + 0.08)
    collider(-0.66, -1.45, 0.0, 0.66, BY0, 0.32)
    return {"label": "Trash grinder", "prop": True}
