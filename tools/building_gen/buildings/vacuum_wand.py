"""The vacuum's hand-held wand, worn like the bot and its pack: a tube in chipped white
paint with a tape repair, a pistol grip, a flared intake mouth at
the front and a hose cuff at the back. Godot puts it in the bot's right hand and draws
the hose from its back end to the backpack (scripts/salvage/vacuum_wand.gd).

Origin = the middle of the grip (where the hand closes). The tube points -Y (forward,
+Z in Godot) and runs above the grip.
  mouth      (0, -0.66, 0.05)  facing -Y
  hose cuff  (0,  0.2,  0.05)  facing +Y
"""
from _salvage import *

TUBE_Z = 0.05      # tube axis above the grip


def build():
    k = mats()
    dark, galv, rubber = (k[n] for n in ("dark", "galv", "rubber"))
    paint = mat("worn_paint", name="worn_white")
    steel = M("metal_dark")
    yel = mat("worn_paint", (1.0, 0.74, 0.34), name="worn_brass")
    tape = mat(None, (0.33, 0.33, 0.31), rough=0.85, name="duct_tape")
    z = TUBE_Z
    # Main tube and a collar in front of the grip.
    pipe_y("Details", 0.0, z, -0.5, 0.14, 0.032, paint, 12)
    pipe_y("Details", 0.0, z, -0.34, -0.27, 0.035, tape, 12)                      # tape repair
    pipe_y("Details", 0.0, z, -0.1, -0.05, 0.04, steel, 12)
    # Flared intake mouth with a yellow lip.
    cone("Details", (0, -0.5, z), (0, -1, 0), 0.12, 0.034, 0.075, steel, 14, cap=False)
    cone("Details", (0, -0.62, z), (0, -1, 0), 0.04, 0.075, 0.082, yel, 14, cap=False)
    # Hose cuff at the back (the hose plugs in here).
    pipe_y("Details", 0.0, z, 0.12, 0.2, 0.045, steel, 12)
    for y in (0.135, 0.17):
        pipe_y("Details", 0.0, z, y, y + 0.012, 0.05, dark, 12)
    # Pistol grip under the tube, a trigger guard and a small switch box on top.
    box("Details", -0.022, -0.03, -0.11, 0.022, 0.035, z - 0.02, rubber, bottom=True)
    box("Details", -0.008, -0.075, -0.06, 0.008, -0.03, -0.045, steel, bottom=True)
    box("Details", -0.008, -0.075, -0.06, 0.008, -0.062, z - 0.025, steel, bottom=True)
    box("Details", -0.025, -0.02, z + 0.025, 0.025, 0.07, z + 0.055, steel)
    box("Details", -0.01, 0.0, z + 0.055, 0.01, 0.02, z + 0.065, yel)
    return {"label": "Vacuum wand", "prop": True}
