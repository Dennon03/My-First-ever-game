"""The depot's little work truck: a small cab-over flatbed of the kind European towns used
for odd jobs, left behind for the bot. Faded blue cab with rust, galvanised drop-side
bed for four large trash cubes (2 x 2), and a cage rack on each side for three small
cubes; a tow ball at the back for the trailer (salvage_trailer.py). No wheels here: salvage_truck_wheel is instanced four times by the game
(scripts/salvage/salvage_truck.gd, which also has the cube slots - keep them in step).
Origin = centre of the footprint on the ground; front faces -y."""
from _salvage import *
from _interior import obox

WR = 0.36                    # wheel radius
FY, RY, TX = -1.35, 0.95, 0.78   # front / rear axle y, wheel centre x
BED_Z = 0.9                  # top of the bed floor
CAB_Y0, CAB_Y1 = -2.15, -0.85
BED_Y0, BED_Y1 = -0.75, 1.55


def build():
    m = mats()
    cab = mat("painted_metal", (0.42, 0.55, 0.6), rough=0.65, name="truck_blue")
    cab_dark = mat("painted_metal", (0.3, 0.4, 0.44), rough=0.7, name="truck_blue_dark")
    galv, dark, rust, rubber = m["galv"], m["dark"], m["rust"], m["rubber"]
    glass = mat(None, (0.06, 0.08, 0.09), rough=0.08, metal=0.5, name="truck_glass")
    lamp = mat(None, (0.9, 0.9, 0.8), rough=0.2, emit=(0.4, 0.4, 0.35), name="truck_headlamp")
    red = mat(None, (0.6, 0.05, 0.04), rough=0.3, emit=(0.25, 0.0, 0.0), name="truck_taillamp")
    amber = mat(None, (1.0, 0.55, 0.05), rough=0.3, name="amber_lens")
    tread = m["tread"]

    # ---------------------------------------------------------------- chassis
    for s in (-1, 1):
        box("Details", s * 0.5 - 0.06, -2.0, 0.42, s * 0.5 + 0.06, BED_Y1 - 0.05, 0.6, dark, bottom=True)
    for y in (-1.8, -0.3, 0.6, 1.4):
        box("Details", -0.5, y - 0.05, 0.45, 0.5, y + 0.05, 0.58, dark, bottom=True)
    for y in (FY, RY):                                              # axles
        pipe_x("Details", y, WR, -TX + 0.1, TX - 0.1, 0.05, dark, 8)
    # Fuel tank and a toolbox under the bed.
    pipe_x("Details", 0.1, 0.42, -0.95, -0.55, 0.16, dark, 10)
    box("Details", 0.55, -0.55, 0.3, 0.92, 0.35, 0.62, galv, bottom=True)

    # ---------------------------------------------------------------- cab
    prof = [(CAB_Y0, 0.8), (CAB_Y1, 0.8), (CAB_Y1, 2.05), (-1.9, 2.05), (-2.08, 1.88), (CAB_Y0, 1.35)]
    extrude("Details", prof, "x", -0.86, 0.86, cab)
    box("Details", -0.86, CAB_Y0, 0.45, 0.86, CAB_Y0 + 0.3, 0.8, cab_dark, bottom=True)   # front apron
    # Windscreen on the sloped face, split by a pillar.
    for xa, xb in ((-0.8, -0.03), (0.03, 0.8)):
        pts = [(xa, CAB_Y0 - 0.004, 1.4), (xb, CAB_Y0 - 0.004, 1.4), (xb, -2.08 - 0.004, 1.84), (xa, -2.08 - 0.004, 1.84)]
        face("Details", pts, glass)
    # Side windows and door seams; mirrors.
    for s in (-1, 1):
        x = s * 0.861
        pts = [(x, -1.98, 1.35), (x, -1.05, 1.35), (x, -1.05, 1.92), (x, -1.85, 1.92)]
        face("Details", pts if s > 0 else pts[::-1], glass)
        for y in (-1.97, -1.0):
            box("Details", x - 0.006, y - 0.01, 0.85, x + 0.006, y + 0.01, 1.95, dark)
        box("Details", x - 0.006, -1.97, 0.85, x + 0.006, -1.0, 0.87, dark)
        box("Details", x + s * 0.01 - 0.02, -1.25, 1.12, x + s * 0.01 + 0.02, -1.1, 1.16, dark)     # handle
        obox("Details", (s * 0.97, -2.02, 1.6), (0.22, 0.03, 0.03), dark, 0)
        box("Details", s * 1.06 - 0.03, -2.06, 1.42, s * 1.06 + 0.03, -1.98, 1.72, dark)            # mirror
    # Grille, headlamps, bumper, number plate blank, indicators.
    box("Details", -0.48, CAB_Y0 - 0.02, 0.85, 0.48, CAB_Y0, 1.2, dark)
    for i in range(5):
        box("Details", -0.46, CAB_Y0 - 0.03, 0.9 + i * 0.06, 0.46, CAB_Y0 - 0.02, 0.92 + i * 0.06, galv)
    for s in (-1, 1):
        box("Details", s * 0.66 - 0.13, CAB_Y0 - 0.03, 0.9, s * 0.66 + 0.13, CAB_Y0, 1.12, lamp)
        box("Details", s * 0.66 - 0.15, CAB_Y0 - 0.025, 0.88, s * 0.66 + 0.15, CAB_Y0 - 0.005, 1.14, galv)
        box("Details", s * 0.8 - 0.05, CAB_Y0 - 0.03, 0.62, s * 0.8 + 0.05, CAB_Y0, 0.7, amber)
    box("Details", -0.92, CAB_Y0 - 0.12, 0.45, 0.92, CAB_Y0 + 0.02, 0.62, dark, bottom=True)
    box("Details", -0.22, CAB_Y0 - 0.13, 0.48, 0.22, CAB_Y0 - 0.12, 0.6, mat(None, (0.85, 0.83, 0.75), rough=0.6, name="plate_blank"))
    # Rust: round the wheel arch, the sill and a bloom under the windscreen.
    for x0, y0, z0, x1, y1, z1 in ((0.861, -1.75, 0.8, 0.866, -1.35, 0.95), (-0.866, -1.9, 0.8, -0.861, -1.5, 0.9),
                                   (0.861, -1.0, 0.8, 0.866, -0.88, 1.2), (-0.3, CAB_Y0 - 0.006, 1.22, 0.25, CAB_Y0 - 0.002, 1.34)):
        box("Details", x0, y0, z0, x1, y1, z1, rust)
    # Front wheel arches (the cab sits over the wheels).
    for s in (-1, 1):
        box("Details", s * TX - 0.16, FY - 0.45, 0.78, s * TX + 0.16, FY + 0.45, 0.82, dark, bottom=True)
    # Roof: beacon on a little bar.
    box("Details", -0.5, -1.55, 2.05, 0.5, -1.45, 2.1, dark)
    cyl("Details", 0.0, -1.5, 2.1, 2.24, 0.09, amber, 12)
    cyl("Details", 0.0, -1.5, 2.24, 2.27, 0.06, dark, 12)
    # Back window of the cab.
    box("Details", -0.8, CAB_Y1, 1.3, 0.8, CAB_Y1 + 0.004, 1.85, glass)

    # ---------------------------------------------------------------- bed
    box("Details", -0.95, BED_Y0, 0.62, 0.95, BED_Y1, BED_Z, galv, tread, bottom=True)
    # Headboard: a frame with bars, guarding the cab window.
    box("Details", -0.95, BED_Y0, BED_Z, 0.95, BED_Y0 + 0.05, 1.05, galv)
    box("Details", -0.95, BED_Y0, 1.85, 0.95, BED_Y0 + 0.05, 1.9, galv, bottom=True)
    for x in (-0.93, -0.5, -0.15, 0.15, 0.5, 0.88):
        box("Details", x, BED_Y0, 1.05, x + 0.05, BED_Y0 + 0.05, 1.85, galv)
    # Drop sides and the tailgate.
    for s in (-1, 1):
        box("Details", s * 0.95 - (0.04 if s > 0 else 0), BED_Y0 + 0.05, BED_Z, s * 0.95 + (0.0 if s > 0 else 0.04), BED_Y1, 1.22, galv, bottom=True)
        for y in (0.1, 0.9):
            box("Details", s * 0.955 - 0.01, y - 0.03, BED_Z, s * 0.955 + 0.01, y + 0.03, 1.22, dark)
    box("Details", -0.95, BED_Y1 - 0.04, BED_Z, 0.95, BED_Y1, 1.22, galv, bottom=True)
    # Tail lamps, mudflaps.
    for s in (-1, 1):
        box("Details", s * 0.78 - 0.1, BED_Y1, 0.66, s * 0.78 + 0.1, BED_Y1 + 0.04, 0.8, red)
        box("Details", s * TX - 0.14, RY + 0.5, 0.15, s * TX + 0.14, RY + 0.52, 0.6, rubber)
        box("Details", s * TX - 0.18, RY - 0.48, 0.75, s * TX + 0.18, RY + 0.52, 0.79, dark, bottom=True)   # rear fender

    # ---------------------------------------------------------------- side racks (3 small cubes a side)
    for s in (-1, 1):
        xi, xo = s * 0.99, s * 1.45
        a, b = sorted((xi, xo))
        box("Details", a, -0.65, 0.9, b, 1.15, 0.95, dark, bottom=True)                 # shelf
        lip = (xo - s * 0.03, xo) if s > 0 else (xo, xo - s * 0.03)
        box("Details", min(lip), -0.65, 0.95, max(lip), 1.15, 1.05, dark)              # outer lip
        for y in (-0.68, -0.1, 0.5, 1.12):                                           # dividers
            box("Details", a, y, 0.95, b, y + 0.03, 1.2, dark)
        for y in (-0.5, 0.95):          # brackets: a plate on the bed side, a bearer under the shelf, a brace
            box("Details", min(s * 0.95, s * 0.965), y - 0.06, 0.6, max(s * 0.95, s * 0.965), y + 0.06, 0.92, dark)
            box("Details", min(s * 0.96, xo - s * 0.02), y - 0.02, 0.86, max(s * 0.96, xo - s * 0.02), y + 0.02, 0.9, dark, bottom=True)
            tube("Details", [(s * 0.965, y, 0.64), (xo - s * 0.06, y, 0.88)], 0.018, dark, 6)
    # ---------------------------------------------------------------- tow hitch (rear)
    box("Details", -0.06, BED_Y1 - 0.1, 0.44, 0.06, 1.85, 0.53, dark, bottom=True)
    box("Details", -0.5, BED_Y1 - 0.06, 0.42, 0.5, BED_Y1 + 0.04, 0.55, dark, bottom=True)
    cyl("Details", 0.0, 1.85, 0.53, 0.57, 0.03, galv, 8)
    cyl("Details", 0.0, 1.85, 0.57, 0.63, 0.045, galv, 10)
    return {"label": "Salvage truck", "prop": True}
