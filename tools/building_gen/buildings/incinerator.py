"""Incinerator: burns trash cubes for money. A squat heat-blued steel furnace with a
firebrick-lined feed mouth at the front, a peep window, an ash drawer, a gas feed and a
flue that goes up through the depot roof.

Origin = centre of the footprint on the depot floor; front (-Y, Godot +Z) faces the room.
Godot adds (scripts/salvage/incinerator.gd): the sliding feed door, the fire glow behind
the mouth, flames, chimney smoke. The peep window uses the "fire_glow" material, which
Godot brightens while burning.
  feed mouth   x -0.5..0.5, z 0.7..1.6, front face y = -0.8 (lining recessed to y -0.55)
  loading lip  top z 0.7, y -1.05..-0.8
  flue top     (0, 0.45, FLUE_TOP)
"""
from _salvage import *

ROOF = 7.6          # depot roof top above its floor (home_base_1: RZ - FLOOR)
FLUE_TOP = ROOF + 1.7
BX, BY0, BY1, BZ0, BZ1 = 1.2, -0.8, 1.0, 0.2, 2.3


def build():
    k = mats()
    steel, dark, galv, chev, tread, void, yel = (k[n] for n in ("steel", "dark", "galv", "chev", "tread", "void", "yel"))
    blued = mat("painted_metal", (0.17, 0.16, 0.17), name="heat_blued")
    brick = mat("brick_red", (0.55, 0.42, 0.36), name="firebrick")
    soot = mat(None, (0.05, 0.045, 0.04), rough=1.0, name="soot")
    glow = mat(None, (1.0, 0.45, 0.1), emit=(1.0, 0.35, 0.05), name="fire_glow")
    conc = M("concrete_plain")
    gas = mat("painted_metal", (0.85, 0.7, 0.1), name="gas_yellow")

    box("Details", -1.35, -1.1, 0.0, 1.35, 1.15, BZ0, conc)                       # plinth
    # Body, with the front split around the feed mouth.
    box("Details", -BX, BY0, BZ0, BX, BY1, BZ1, blued, sides={"-y": None})
    mx0, mx1, mz0, mz1 = -0.5, 0.5, 0.7, 1.6
    for (x0, x1, z0, z1) in ((-BX, mx0, BZ0, BZ1), (mx1, BX, BZ0, BZ1), (mx0, mx1, BZ0, mz0), (mx0, mx1, mz1, BZ1)):
        face("Details", [(x0, BY0, z0), (x1, BY0, z0), (x1, BY0, z1), (x0, BY0, z1)], blued)
    # Firebrick lining of the mouth (recessed), soot around the opening.
    LY = -0.55
    face("Details", [(mx0, LY, mz0), (mx1, LY, mz0), (mx1, LY, mz1), (mx0, LY, mz1)], soot)          # back (Godot glows it)
    face("Details", [(mx0, BY0, mz0), (mx1, BY0, mz0), (mx1, LY, mz0), (mx0, LY, mz0)], brick)        # floor
    face("Details", [(mx0, LY, mz1), (mx1, LY, mz1), (mx1, BY0, mz1), (mx0, BY0, mz1)], brick)        # roof
    face("Details", [(mx0, LY, mz0), (mx0, LY, mz1), (mx0, BY0, mz1), (mx0, BY0, mz0)], brick)        # left
    face("Details", [(mx1, BY0, mz0), (mx1, BY0, mz1), (mx1, LY, mz1), (mx1, LY, mz0)], brick)        # right
    # Heavy mouth frame with door guide rails running up the face (the door slides up).
    box("Details", mx0 - 0.14, BY0 - 0.08, mz0 - 0.1, mx0, BY0, mz1 + 0.7, steel)
    box("Details", mx1, BY0 - 0.08, mz0 - 0.1, mx1 + 0.14, BY0, mz1 + 0.7, steel)
    box("Details", mx0 - 0.14, BY0 - 0.08, mz1 + 0.7, mx1 + 0.14, BY0, mz1 + 0.82, steel)
    # Loading lip (the cube is set here, then the ram pushes it in).
    box("Details", -0.6, -1.08, 0.2, 0.6, BY0, 0.7, steel, sides={"top": tread})
    box("Details", -0.6, -1.09, 0.45, 0.6, -1.08, 0.55, chev)
    # Rivet bands and corner angles.
    for z in (0.5, 1.9):
        box("Details", -BX - 0.02, BY0 - 0.02, z, BX + 0.02, BY1 + 0.02, z + 0.06, steel, sides={"-y": None})
        for (x0, x1) in ((-BX - 0.02, mx0 - 0.14), (mx1 + 0.14, BX + 0.02)):
            box("Details", x0, BY0 - 0.02, z, x1, BY0, z + 0.06, steel)
    for sx in (-1, 1):
        for sy in (BY0, BY1):
            a, b = sorted((sx * BX, sx * (BX + 0.05)))
            c, d = sorted((sy, sy + (0.05 if sy > 0 else -0.05)))
            box("Details", a, c, BZ0, b, d, BZ1 + 0.05, steel)
    # Top cap and the flue collar.
    box("Details", -BX - 0.06, BY0 - 0.06, BZ1, BX + 0.06, BY1 + 0.06, BZ1 + 0.14, steel)
    # Peep window (round, glowing) above the mouth, ash drawer below.
    pts = [(0.13 * math.cos(a), 0.13 * math.sin(a)) for a in [i * 2 * math.pi / 14 for i in range(14)]]
    extrude("Details", [(p[0], 1.98 + p[1]) for p in pts], "y", BY0 - 0.05, BY0, steel)
    face("Details", [(0.09 * math.cos(a), BY0 - 0.051, 1.98 + 0.09 * math.sin(a)) for a in [-i * 2 * math.pi / 14 for i in range(14)]], glow)
    box("Details", -0.45, BY0 - 0.05, 0.26, 0.45, BY0, 0.6, steel)
    box("Details", -0.15, BY0 - 0.1, 0.4, 0.15, BY0 - 0.05, 0.46, galv)           # drawer handle
    # Temperature gauge on the left side, gas burner feed on the right.
    box("Details", -BX - 0.05, -0.2, 1.4, -BX, 0.2, 1.8, steel)
    extrude("Details", [(0.14 * math.cos(a), 1.6 + 0.14 * math.sin(a)) for a in [i * 2 * math.pi / 14 for i in range(14)]],
            "x", -BX - 0.09, -BX - 0.05, galv)
    tube("Details", [(BX, 0.4, 0.45), (BX + 0.25, 0.4, 0.45), (BX + 0.25, 0.4, 0.15), (BX + 0.25, 0.95, 0.15)], 0.04, gas)
    box("Details", BX + 0.15, 0.3, 0.55, BX + 0.35, 0.5, 0.75, gas)              # burner valve
    box("Details", BX + 0.22, 0.38, 0.75, BX + 0.28, 0.42, 0.95, dark)            # valve stem
    box("Details", BX + 0.1, 0.32, 0.93, BX + 0.4, 0.48, 0.96, mat(None, (0.8, 0.05, 0.03), rough=0.4, name="stop_red"))

    # Flue: through the roof with a collar, bands, a rain cap on top.
    fy = 0.45
    cyl("Details", 0.0, fy, BZ1 + 0.14, BZ1 + 0.6, 0.38, steel, 16)               # breech
    cyl("Details", 0.0, fy, BZ1 + 0.6, FLUE_TOP, 0.28, blued, 16)
    for z in [BZ1 + 1.6 + i * 1.6 for i in range(3)]:
        cyl("Details", 0.0, fy, z, z + 0.08, 0.3, steel, 16)
    cyl("Details", 0.0, fy, ROOF - 0.2, ROOF + 0.25, 0.42, galv, 16)              # roof collar
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        box("Details", 0.3 * math.cos(a) - 0.02, fy + 0.3 * math.sin(a) - 0.02, FLUE_TOP,
            0.3 * math.cos(a) + 0.02, fy + 0.3 * math.sin(a) + 0.02, FLUE_TOP + 0.3, steel)
    cone("Details", (0, fy, FLUE_TOP + 0.3), (0, 0, 1), 0.25, 0.5, 0.05, steel, 16)
    # Ceiling brace from the flue to the roof truss.
    tube("Details", [(0.0, fy + 0.28, 5.2), (0.0, 1.35, 5.2)], 0.03, steel)

    collider(-1.35, -1.1, 0.0, 1.35, 1.15, BZ0)
    collider(-BX - 0.05, BY0 - 0.08, BZ0, BX + 0.05, BY1 + 0.05, BZ1 + 0.6)
    collider(-0.6, -1.08, 0.0, 0.6, BY0, 0.7)
    return {"label": "Incinerator", "prop": True}
