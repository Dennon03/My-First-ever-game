"""Junk: an old CRT television. Origin = centre on the floor, screen facing -Y."""
from _salvage import *


def build():
    case = mat("painted_metal", (0.2, 0.19, 0.18), rough=0.7, name="tv_case")
    glass = mat(None, (0.06, 0.08, 0.08), rough=0.1, metal=0.2, name="crt_glass")
    box("Details", -0.27, -0.24, 0.0, 0.27, 0.06, 0.44, case, bottom=True)
    # Tapered back.
    a, b = (-0.27, 0.06), (0.27, 0.06)
    back = [(-0.16, 0.3, 0.08), (0.16, 0.3, 0.08), (0.16, 0.3, 0.34), (-0.16, 0.3, 0.34)]
    front = [(-0.27, 0.06, 0.0), (0.27, 0.06, 0.0), (0.27, 0.06, 0.44), (-0.27, 0.06, 0.44)]
    for i in range(4):
        j = (i + 1) % 4
        face("Details", [front[i], front[j], back[j], back[i]][::-1], case)
    face("Details", back, case)
    # Screen bulge and knobs.
    face("Details", [(-0.21, -0.245, 0.08), (0.17, -0.245, 0.08), (0.17, -0.245, 0.38), (-0.21, -0.245, 0.38)], glass)
    for z in (0.3, 0.2):
        cyl("Details", 0.22, -0.24, z, z + 0.03, 0.02, mat("painted_metal", (0.6, 0.6, 0.6), name="knob"), 8)
    return {"label": "Junk: CRT TV", "prop": True}
