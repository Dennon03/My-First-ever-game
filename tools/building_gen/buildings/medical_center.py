"""Peakview Medical Center: a four-storey main block with a three-storey wing, glass
entrance atrium, emergency entrance under a drive-through canopy, rooftop plant."""
from kit import *


def build():
    walls = mat("concrete_win")
    # Main block along the front, wing back along +x side.
    mx0, mx1, my0, my1 = -26, 26, -20, 0
    mass(mx0, my0, mx1, my1, 14.4, walls)
    parapet(mx0, my0, mx1, my1, 14.4, 1.0, 0.3, M("concrete"))
    wx0, wx1, wy0, wy1 = 6, 26, 0, 20
    mass(wx0, wy0, wx1, wy1, 10.8, walls, sides={"-y": None})
    parapet(wx0, wy0, wx1, wy1, 10.8, 1.0, 0.3, M("concrete"))
    band(mx0, my0, mx1, my1, 3.4, 0.35, 0.1, mat("painted_metal", (0.25, 0.45, 0.65)))
    roof_units(mx0, my0, mx1, my1, 14.4, 6, seed=41)
    # Mechanical penthouse.
    box("Roof", -10, -14, 14.4, 2, -6, 18.0, M("metal"), M("roof"))
    collider(-10, -14, 14.4, 2, -6, 18.0)
    # Glass entrance atrium on the front.
    box("Walls", -9, my0 - 4, -0.5, 3, my0, 9.0, M("glass_curtain"), M("roof"))
    collider(-9, my0 - 4, -0.5, 3, my0, 9.0)
    cornice(-9, my0 - 4, 3, my0, 9.0, 0.2, 0.4, M("metal_dark"))
    door(-3, my0 - 4.02, 3.0, 2.8)
    flat_canopy(-7, my0 - 8, 1, my0 - 4, 3.6, 0.4, M("metal_white"), posts=[(-6.6, my0 - 7.6), (0.6, my0 - 7.6)])
    sign("medical_center", -3, my0 - 4.05, 7.6, w=11, h=1.1)
    # Emergency entrance on the east side of the wing, with ambulance canopy.
    ey = 10
    flat_canopy(wx1, ey - 6, wx1 + 9, ey + 6, 4.6, 0.6, mat("painted_metal", (0.75, 0.15, 0.15)),
                posts=[(wx1 + 8.5, ey - 5.5), (wx1 + 8.5, ey + 5.5)])
    sign("emergency", wx1 + 9, ey, 5.0, w=6, h=0.6, facing="+x", depth=0.1)
    door(wx1 + 0.02, ey, 3.0, 2.8, "+x")
    # Back doors and a generator.
    door(-15, my1, 1.2, 2.4, "+y")
    box("Details", -22, 3, -0.3, -16, 6, 2.6, mat("painted_metal", (0.3, 0.42, 0.3)))
    collider(-22, 3, -0.3, -16, 6, 2.6)
    return {"label": "Medical center"}
