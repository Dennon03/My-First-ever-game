"""The bot's vacuum backpack: a compactor tank on its back, an intake port low on its right
side (Godot draws the hose from it to the hand-held wand, vacuum_wand.py) and a hatch
underneath that drops the finished small cubes.

Origin = the middle of the face that sits against the bot's back. +Y points away from
the bot (behind it), -Y forward. Godot attaches it to the spine bone
(scripts/salvage/backpack.gd) and draws the fill level in the window on the back.
  hose outlet    (-0.245, 0.1, -0.42)  facing down
  fill window    x -0.05..0.05, z -0.2..0.14 on the back face (y = 0.27)
  cube hatch     underneath, z -0.33
"""
from _salvage import *


def build():
    k = mats()
    steel, dark, galv, chev, rubber, olive = (k[n] for n in ("steel", "dark", "galv", "chev", "rubber", "olive"))
    void = k["void"]

    # Tank: box body with a rounded top.
    box("Details", -0.2, 0.0, -0.3, 0.2, 0.26, 0.2, olive, bottom=False)
    extrude("Details", [(0.13 + 0.13 * math.cos(a), 0.2 + 0.11 * math.sin(a)) for a in [i * math.pi / 8 for i in range(9)]],
            "x", -0.2, 0.2, olive)
    # Mounting plate against the back and two clamp brackets.
    box("Details", -0.17, -0.03, -0.25, 0.17, 0.0, 0.25, steel)
    for z in (-0.18, 0.14):
        box("Details", -0.22, -0.02, z, 0.22, 0.05, z + 0.05, steel)
    # Reinforcing bands and side vents.
    for z in (-0.12, 0.08):
        box("Details", -0.205, -0.005, z, 0.205, 0.265, z + 0.03, steel, bottom=True)
    for s in (-1, 1):
        for i in range(4):
            z = -0.05 + i * 0.05
            a, b = sorted((s * 0.2, s * 0.205))
            box("Details", a, 0.06, z, b, 0.2, z + 0.02, dark)
    # Fill window on the back face (Godot draws the level), chevron hatch underneath.
    box("Details", -0.07, 0.26, -0.22, 0.07, 0.275, 0.16, steel)
    face("Details", [(-0.05, 0.2755, -0.2), (0.05, 0.2755, -0.2), (0.05, 0.2755, 0.14), (-0.05, 0.2755, 0.14)], void)
    box("Details", -0.17, 0.02, -0.33, 0.17, 0.24, -0.3, chev, bottom=True)
    # Compactor ram cylinder down the left side.
    cyl("Details", 0.21, 0.13, -0.25, 0.15, 0.035, galv, 10)
    cyl("Details", 0.21, 0.13, 0.15, 0.2, 0.045, steel, 10)
    # Intake port low on the right side: a stub out of the tank, an elbow turning down and
    # a ribbed cuff the hose plugs into.
    pipe_x("Details", 0.1, -0.2, -0.245, -0.19, 0.045, steel, 12)
    cyl("Details", -0.245, 0.1, -0.36, -0.155, 0.05, steel, 12)
    cyl("Details", -0.245, 0.1, -0.42, -0.36, 0.058, galv, 12)
    for z in (-0.405, -0.375):
        cyl("Details", -0.245, 0.1, z, z + 0.012, 0.064, dark, 12)
    box("Details", -0.255, 0.07, -0.14, -0.2, 0.13, -0.1, steel)                 # clamp
    return {"label": "Vacuum backpack", "prop": True}
