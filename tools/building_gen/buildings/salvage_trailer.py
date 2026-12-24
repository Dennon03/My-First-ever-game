"""A single-axle trailer for the work truck: a tread-plate flatbed carrying a field
grinder (the game puts a trash grinder on the back half, salvage_trailer.gd), a tray
for two small cubes between the grinder and the backpack mount, with a
mount for the bot's vacuum backpack and wand across the front, an A-frame drawbar with
a coupler that drops onto the truck's tow ball, and a jockey wheel. No wheels here: the
game instances salvage_truck_wheel either side of the axle.
Origin = the middle of the axle on the ground; front (drawbar) faces -y."""
from _salvage import *
from _interior import obox

BED_Z = 0.62
BY0, BY1 = -1.5, 1.1            # bed front / rear (the grinder's part)
RY = BY1
COUPLER_Y = -2.9


def build():
    m = mats()
    galv, dark, rust, rubber, tread = m["galv"], m["dark"], m["rust"], m["rubber"], m["tread"]
    paint = mat("painted_metal", (0.42, 0.55, 0.6), rough=0.65, name="truck_blue")
    yel = mat("painted_metal", (0.92, 0.68, 0.08), name="safety_yellow")
    red = mat(None, (0.6, 0.05, 0.04), rough=0.3, emit=(0.25, 0.0, 0.0), name="truck_taillamp")
    amber = mat(None, (1.0, 0.55, 0.05), rough=0.3, name="amber_lens")

    # Frame, axle and bed.
    for s in (-1, 1):
        box("Details", s * 0.9 - 0.05, BY0, 0.4, s * 0.9 + 0.05, RY, 0.52, dark, bottom=True)
    for y in (BY0 + 0.05, -0.6, 0.4, BY1 - 0.05):
        box("Details", -0.9, y - 0.04, 0.42, 0.9, y + 0.04, 0.52, dark, bottom=True)
    pipe_x("Details", 0.0, 0.36, -1.05, 1.05, 0.05, dark, 8)
    for s in (-1, 1):                                                     # leaf springs
        box("Details", s * 0.9 - 0.04, -0.5, 0.34, s * 0.9 + 0.04, 0.5, 0.4, dark, bottom=True)
    box("Details", -1.0, BY0, 0.52, 1.0, RY, BED_Z, paint, tread, bottom=True)
    # Low sides and a rear rail.
    for s in (-1, 1):
        a, b = sorted((s * 1.0, s * 0.96))
        box("Details", a, BY0 + 0.05, BED_Z, b, BY1, 0.86, paint)
    box("Details", -1.0, BY1 - 0.04, BED_Z, 1.0, BY1, 0.86, paint, bottom=True)
    # The cube tray behind the grinder (between it and the backpack board): two pockets
    # with low steel lips, a small cube in each.
    TY0, TY1 = -1.34, -0.76
    for y0, y1 in ((TY0, TY0 + 0.04), (TY1 - 0.04, TY1)):
        box("Details", -0.7, y0, BED_Z, 0.7, y1, BED_Z + 0.09, galv, bottom=True)
    for x in (-0.7, -0.02, 0.66):
        box("Details", x, TY0, BED_Z, x + 0.04, TY1, BED_Z + 0.09, galv)
    for s in (-1, 1):
        box("Details", s * 0.45 - 0.16, TY0 + 0.06, BED_Z + 0.001, s * 0.45 + 0.16, TY1 - 0.06, BED_Z + 0.004, yel)
    # Fenders over the wheels.
    for s in (-1, 1):
        a, b = sorted((s * 1.0, s * 1.3))
        box("Details", a, -0.48, 0.8, b, 0.48, 0.84, paint, bottom=True)
        for y0, y1 in ((-0.52, -0.48), (0.48, 0.52)):
            box("Details", a, y0, 0.55, b, y1, 0.84, paint)
    # Tie-down eyes for the grinder.
    for x in (-0.85, 0.85):
        for y in (-0.9, 0.9):
            ring_flat("Details", x, y, BED_Z, BED_Z + 0.03, 0.05, 0.03, yel, 8)
    # Tail lamps, plate, mudflaps.
    for s in (-1, 1):
        box("Details", s * 0.78 - 0.1, RY, 0.46, s * 0.78 + 0.1, RY + 0.04, 0.58, red)
        box("Details", s * 1.15 - 0.13, 0.54, 0.12, s * 1.15 + 0.13, 0.56, 0.55, rubber)
        box("Details", s * 0.97 - 0.03, BY0 + 0.1, 0.62, s * 0.97 + 0.03, BY0 + 0.2, 0.72, amber)
    box("Details", -0.2, RY, 0.44, 0.2, RY + 0.01, 0.56, mat(None, (0.85, 0.83, 0.75), rough=0.6, name="plate_blank"))

    # A-frame drawbar, coupler and safety chains.
    for s in (-1, 1):
        a = (s * 0.62, BY0, 0.47)
        b = (s * 0.06, COUPLER_Y + 0.2, 0.47)
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.47)
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        obox("Details", c, (L, 0.08, 0.1), dark, ang)
    box("Details", -0.07, COUPLER_Y - 0.06, 0.42, 0.07, COUPLER_Y + 0.25, 0.56, yel)
    box("Details", -0.05, COUPLER_Y - 0.08, 0.5, 0.05, COUPLER_Y + 0.05, 0.6, dark)
    tube("Details", [(0.06, COUPLER_Y + 0.25, 0.44), (0.12, COUPLER_Y + 0.05, 0.32), (0.05, COUPLER_Y - 0.05, 0.42)], 0.012, galv, 6)
    tube("Details", [(-0.06, COUPLER_Y + 0.25, 0.44), (-0.12, COUPLER_Y + 0.05, 0.32), (-0.05, COUPLER_Y - 0.05, 0.42)], 0.012, galv, 6)
    # Jockey wheel on the drawbar.
    jy = COUPLER_Y + 0.6
    cyl("Details", 0.22, jy, 0.18, 0.78, 0.04, galv, 8)
    box("Details", 0.17, jy - 0.03, 0.6, 0.22, jy + 0.03, 0.5, galv)
    cyl("Details", 0.22, jy, 0.78, 0.82, 0.07, dark, 8)
    pipe_x("Details", jy, 0.1, 0.18, 0.26, 0.1, rubber, 10)

    # Backpack mount across the front (as on the depot wall: vacuum_rack.gd). The board
    # faces forward (-y); the ledge and the wand hooks stick out towards the truck.
    BF = BY0
    board = mat("painted_metal", (0.24, 0.27, 0.29), name="rack_board")
    box("Details", -0.72, BF, 0.32, 0.72, BF + 0.04, 1.68, board)
    for (a, b, c, d) in ((-0.78, -0.72, 0.26, 1.74), (0.72, 0.78, 0.26, 1.74), (-0.78, 0.78, 0.26, 0.32), (-0.78, 0.78, 1.68, 1.74)):
        box("Details", a, BF - 0.005, c, b, BF + 0.05, d, yel)
    for s in (-1, 1):
        box("Details", s * 0.68 - 0.04, BF + 0.04, BED_Z, s * 0.68 + 0.04, BF + 0.12, 1.68, dark)      # stays
    box("Details", -0.44, BF - 0.3, 0.86, -0.08, BF, 0.91, galv, bottom=True)                    # ledge
    for x in (-0.2, -0.5):
        box("Details", x - 0.015, BF - 0.24, 0.8, x + 0.015, BF, 0.86, galv, bottom=True)
        box("Details", x - 0.015, BF - 0.06, 0.65, x + 0.015, BF, 0.8, galv, bottom=True)
    for z in (0.82, 1.25):                                                                       # wand hooks
        box("Details", 0.37, BF - 0.21, z, 0.43, BF, z + 0.03, dark, bottom=True)
        box("Details", 0.37, BF - 0.21, z, 0.43, BF - 0.18, z + 0.09, dark, bottom=True)
    box("Details", -0.15, BF + 0.04, 1.68, 0.15, BF + 0.1, 1.73, dark)                            # lamp
    box("Details", -0.12, BF + 0.035, 1.69, 0.12, BF + 0.04, 1.72, mat(None, (0.2, 0.9, 1.0), emit=(0.15, 0.75, 0.9), name="terminal_cyan"))
    return {"label": "Salvage trailer", "prop": True}
