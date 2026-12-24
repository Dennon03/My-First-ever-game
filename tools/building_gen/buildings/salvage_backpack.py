"""The bot's vacuum backpack, styled to match the bot and just as weathered: a compactor tank
in worn, chipped and rust-streaked white paint with brass-painted bands, dark machinery, a
cyan status strip, a rusty patch plate bolted over an old hole, an intake port low on its
right side with tape round it (Godot draws the hose from it to the hand-held wand, vacuum_wand.py) and a hatch underneath
that drops the finished small cubes (Godot draws the two hatch flaps and swings them open,
scripts/salvage/backpack.gd).

Origin = the middle of the face that sits against the bot's back. +Y points away from
the bot (behind it), -Y forward. Godot attaches it to the spine bone
(scripts/salvage/backpack.gd) and draws the fill level in the window on the back.
  hose outlet    (-0.245, 0.1, -0.42)  facing down
  fill window    x -0.05..0.05, z -0.2..0.14 on the back face (y = 0.27)
  cube hatch     opening x -0.15..0.15, y 0.03..0.23 underneath, z -0.335
"""
from _salvage import *


def build():
    k = mats()
    void = k["void"]
    shell = mat("worn_paint", name="worn_white")
    gold = mat("worn_paint", (1.0, 0.74, 0.34), name="worn_brass")
    dark = M("metal_dark")
    steel = k["galv"]
    cyan = mat(None, (0.25, 0.85, 1.0), emit=(0.25, 0.85, 1.0), name="bot_cyan")
    tape = mat(None, (0.33, 0.33, 0.31), rough=0.85, name="duct_tape")

    # Tank: white box body with a rounded top.
    box("Details", -0.2, 0.0, -0.3, 0.2, 0.26, 0.2, shell, bottom=False)
    extrude("Details", [(0.13 + 0.13 * math.cos(a), 0.2 + 0.11 * math.sin(a)) for a in [i * math.pi / 8 for i in range(9)]],
            "x", -0.2, 0.2, shell)
    # Dark mounting plate against the back and two clamp brackets.
    box("Details", -0.17, -0.03, -0.25, 0.17, 0.0, 0.25, dark)
    for z in (-0.18, 0.14):
        box("Details", -0.215, -0.02, z, 0.215, 0.04, z + 0.04, dark)
    # Thin gold bands round the tank, dark side vents.
    for z in (-0.12, 0.08):
        box("Details", -0.204, -0.004, z, 0.204, 0.264, z + 0.016, gold, bottom=True)
    for s in (-1, 1):
        for i in range(4):
            z = -0.05 + i * 0.05
            a, b = sorted((s * 0.2, s * 0.205))
            box("Details", a, 0.07, z, b, 0.19, z + 0.018, dark)
    # Fill window on the back face (Godot draws the level) in a dark bezel, a cyan status
    # strip above it and a gold maker's plate below.
    box("Details", -0.07, 0.26, -0.22, 0.07, 0.272, 0.16, dark)
    face("Details", [(-0.05, 0.2725, -0.2), (0.05, 0.2725, -0.2), (0.05, 0.2725, 0.14), (-0.05, 0.2725, 0.14)], void)
    box("Details", -0.12, 0.255, 0.22, 0.12, 0.272, 0.235, cyan)
    box("Details", -0.04, 0.26, -0.27, 0.04, 0.268, -0.24, gold)
    # Hatch underneath: a dark frame round a black opening (the flaps are Godot's), gold lips.
    box("Details", -0.18, 0.005, -0.33, 0.18, 0.255, -0.3, dark, bottom=True)
    face("Details", [(-0.15, 0.03, -0.3305), (-0.15, 0.23, -0.3305), (0.15, 0.23, -0.3305), (0.15, 0.03, -0.3305)], void)
    for q in ((-0.18, 0.005, 0.18, 0.015), (-0.18, 0.245, 0.18, 0.255)):
        box("Details", q[0], q[1], -0.336, q[2], q[3], -0.33, gold, bottom=True)
    # Compactor ram down the left side: steel rod, dark cylinder, gold collar.
    cyl("Details", 0.21, 0.13, -0.25, 0.15, 0.035, steel, 12)
    cyl("Details", 0.21, 0.13, 0.15, 0.2, 0.045, dark, 12)
    cyl("Details", 0.21, 0.13, 0.135, 0.15, 0.05, gold, 12)
    # Intake port low on the right side: a stub out of the tank, an elbow turning down and
    # a ribbed cuff the hose plugs into.
    pipe_x("Details", 0.1, -0.2, -0.245, -0.19, 0.045, dark, 12)
    cyl("Details", -0.245, 0.1, -0.36, -0.155, 0.05, dark, 12)
    cyl("Details", -0.245, 0.1, -0.42, -0.36, 0.058, steel, 12)
    for z in (-0.405, -0.375):
        cyl("Details", -0.245, 0.1, z, z + 0.012, 0.064, gold, 12)
    box("Details", -0.255, 0.07, -0.14, -0.2, 0.13, -0.1, dark)                  # clamp
    for z in (-0.3, -0.27):
        cyl("Details", -0.245, 0.1, z, z + 0.022, 0.053, tape, 12)              # tape repair
    # Rusty patch plate bolted over an old hole, low on the back and on the left side.
    box("Details", 0.08, 0.26, -0.27, 0.175, 0.268, -0.165, k["rust"])
    for (bx, bz) in ((0.09, -0.26), (0.165, -0.26), (0.09, -0.175), (0.165, -0.175)):
        pipe_y("Details", bx, bz, 0.268, 0.273, 0.006, dark, 6)
    box("Details", 0.2, 0.15, -0.28, 0.206, 0.24, -0.2, k["rust"])
    return {"label": "Vacuum backpack", "prop": True}
