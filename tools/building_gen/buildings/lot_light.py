"""Parking lot light: a 9 m steel pole on a concrete base with two shoebox lamp heads.
Placed many times by the city builder, so it stays low-poly."""
from kit import *


def build():
    box("Details", -0.35, -0.35, -0.5, 0.35, 0.35, 0.6, M("concrete_plain"))
    box("Details", -0.1, -0.1, 0.6, 0.1, 0.1, 9.0, M("metal_dark"))
    for s in (-1, 1):
        box("Details", min(0, s * 1.2), -0.06, 8.7, max(0, s * 1.2), 0.06, 8.8, M("metal_dark"), bottom=True)
        box("Details", s * 1.2 - 0.45, -0.3, 8.55, s * 1.2 + 0.45, 0.3, 8.85, M("metal_dark"), sides={"top": M("metal_dark")}, bottom=False)
        face("Details", [(s * 1.2 - 0.4, 0.25, 8.54), (s * 1.2 + 0.4, 0.25, 8.54), (s * 1.2 + 0.4, -0.25, 8.54), (s * 1.2 - 0.4, -0.25, 8.54)], M("light"))
    collider(-0.35, -0.35, 0, 0.35, 0.35, 9.0)
    return {"label": "Lot light", "prop": True}
