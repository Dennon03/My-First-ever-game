"""Junk: a stained single mattress somebody slept on, with a pillow and a crumpled
blanket. Origin = centre on the floor. Too big for the cart: carried to the grinder."""
from _salvage import *


def build():
    tick = mat("mattress")
    blanket = mat("mattress", (0.45, 0.32, 0.3), name="blanket_red")
    pil = mat("mattress", (0.95, 0.93, 0.85), name="pillow")
    # Mattress with rounded long edges.
    r = 0.06
    prof = [(-0.45 + r, 0.0), (0.45 - r, 0.0), (0.45, r), (0.45, 0.2 - r), (0.45 - r, 0.2), (-0.45 + r, 0.2), (-0.45, 0.2 - r), (-0.45, r)]
    extrude("Details", [(p[0], p[1]) for p in prof], "x", -0.95, 0.95, tick)
    # Pillow at the head end.
    box("Details", 0.55, -0.3, 0.2, 0.9, 0.3, 0.32, pil)
    # Blanket: a slumped sheet over the foot half, hanging over one side.
    face("Details", [(-0.9, -0.46, 0.215), (0.2, -0.46, 0.215), (0.25, 0.4, 0.24), (-0.85, 0.46, 0.215)], blanket)
    face("Details", [(-0.9, -0.46, 0.215), (-0.85, -0.47, 0.05), (0.15, -0.5, 0.02), (0.2, -0.46, 0.215)][::-1], blanket)
    face("Details", [(-0.5, -0.1, 0.24), (-0.2, -0.15, 0.3), (0.0, 0.2, 0.27), (-0.4, 0.25, 0.25)], blanket)
    return {"label": "Junk: mattress", "prop": True}
