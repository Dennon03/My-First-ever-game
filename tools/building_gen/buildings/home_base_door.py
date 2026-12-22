"""The blast door of Reclamation Depot 07 (home_base_1): one armoured leaf that is hinged
at the sill, falls outward from the top and lands on the apron as a ramp.

Origin = the hinge line: the bottom edge of the leaf's inner face. Closed, the leaf
stands up from the origin (z 0..L) with its inner face on y = 0 and its armour facing
out (-y, Godot +z). Godot turns it about x (scripts/base/bay_door.gd); open, the inner
face is the ramp: tread plate with traction bars and side curbs.
The tip is bevelled on the outside so the lip lies flat on the ground.
Blender (x, y, z) = Godot (x, z, -y).
"""
from kit import *

HW = 3.5        # half width
L = 5.5         # length (height when closed)
T = 0.35        # thickness


def build():
    armour = mat("painted_metal", (0.30, 0.33, 0.30), name="door_armour")
    steel = mat("painted_metal", (0.20, 0.23, 0.25), name="frame_steel")
    tread = mat("tread_plate")
    chev = mat("hazard_chevron")
    yel = mat("painted_metal", (0.92, 0.68, 0.08), name="safety_yellow")
    rubber = mat(None, (0.03, 0.03, 0.03), rough=0.9, name="rubber")
    galv = mat("painted_metal", (0.62, 0.64, 0.63), name="galvanised")

    # The slab: inner face y = 0, armour face y = -T, bevelled tip.
    prof = [(0.0, 0.0), (0.0, L), (-0.05, L), (-T, L - 0.6), (-T, 0.0)]
    extrude("Door", prof, "x", -HW, HW, armour)
    # Inner face (the ramp surface when open) in tread plate.
    face("Door", [(-HW + 0.2, 0.001, 0.15), (HW - 0.2, 0.001, 0.15), (HW - 0.2, 0.001, L - 0.1),
                  (-HW + 0.2, 0.001, L - 0.1)][::-1], tread)
    # Traction bars across the ramp and raised side curbs.
    for k in range(10):
        z = 0.5 + k * 0.5
        box("Door", -HW + 0.4, 0.0, z, HW - 0.4, 0.03, z + 0.06, yel if k % 3 == 0 else steel)
    for s in (-1, 1):
        a, b = sorted((s * (HW - 0.2), s * HW))
        box("Door", a, 0.0, 0.0, b, 0.12, L - 0.05, yel)
    # Seal: rubber gasket around the inner face edge.
    box("Door", -HW, 0.0, L - 0.08, HW, 0.02, L - 0.02, rubber)

    # Armour face: perimeter frame, horizontal ribs, vertical stiffeners, chevron band.
    out = -T
    def plate(x0, x1, z0, z1, d, m):
        box("Door", x0, out - d, z0, x1, out, z1, m, bottom=True)
    plate(-HW, -HW + 0.25, 0.0, L - 0.65, 0.1, steel)
    plate(HW - 0.25, HW, 0.0, L - 0.65, 0.1, steel)
    for z in (1.15, 2.3, 3.45):
        plate(-HW + 0.25, HW - 0.25, z - 0.1, z + 0.1, 0.08, steel)
    for x in (-1.2, 1.2):
        plate(x - 0.1, x + 0.1, 0.25, L - 0.7, 0.07, steel)
    box("Door", -HW, out - 0.1, 0.0, HW, out, 0.25, chev, bottom=True)
    box("Door", -HW, out - 0.1, 4.3, HW, out, 4.6, chev, bottom=True)
    # Stencilled bay number.
    face("Door", [(-0.75, out - 0.081, 1.6), (0.75, out - 0.081, 1.6), (0.75, out - 0.081, 3.1),
                  (-0.75, out - 0.081, 3.1)], sign_mat("bay_07"))
    # Cable lugs near the top (Godot runs the winch cables to these).
    for s in (-1, 1):
        x = s * 3.2
        box("Door", x - 0.08, out - 0.2, 4.65, x + 0.08, out, 4.95, galv, bottom=True)
        cyl("Door", x, out - 0.14, 4.95, 5.0, 0.06, galv, 8)
    # Hinge barrels along the sill edge (centred on the hinge line).
    for x0, x1 in ((-3.4, -2.6), (-1.6, -0.8), (0.8, 1.6), (2.6, 3.4)):
        extrude("Door", [(-0.12 + 0.11 * math.cos(a), 0.06 + 0.11 * math.sin(a))
                         for a in [i * 2 * math.pi / 10 for i in range(10)]], "x", x0, x1, steel)
    return {"label": "Home base blast door", "prop": True}
