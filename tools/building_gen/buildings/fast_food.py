"""Burger Barn: a small fast-food restaurant with a barn-red pitched roof, big windows, a
drive-through window with a menu board - abandoned and half wrecked, and open to walk
into. Inside: a dining room with booths and fixed tables, the service counter, and the
kitchen (fryers, griddle, hood, prep tables, walk-in cooler, storage racks). Part of
the roof and ceiling over the dining room has fallen in onto a rubble heap; windows
are smashed or boarded; ceiling tiles hang loose.

The loose junk and litter to clean up, the grinder and the lights are added in the game
(scripts/salvage/store_zone.gd, store "fast_food"): keep the floor height (FZ) and the
open floor areas listed there in step with this file.
Front (-y) faces the street. Floor top FZ = 0.05; ceiling CZ = 3.0."""
from _interior import *
from _salvage import pipe_x

W, D, H = 18, 14, 3.8
T = 0.3
FZ, CZ = 0.05, 3.0
HOLE = (1.8, -5.4, 5.4, -1.2)          # fallen ceiling (x0, y0, x1, y1), on the 0.6 m grid


def build():
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    ix0, ix1, iy0, iy1 = x0 + T, x1 - T, y0 + T, y1 - T
    red = mat("painted_metal", (0.55, 0.14, 0.1))
    brick = mat("brick_tan")
    paint = mat("stucco_white", (1.0, 0.92, 0.74), name="ff_cream")
    wains = mat("painted_metal", (0.55, 0.13, 0.08), rough=0.5, name="ff_red_wainscot")
    dark, steel = M("metal_dark"), mat("painted_metal", (0.7, 0.72, 0.72), rough=0.35, metal=0.6, name="stainless")
    glass = mat(None, (0.05, 0.07, 0.07), rough=0.06, metal=0.6, name="dirty_glass")
    ply = mat("crate_wood", (0.85, 0.75, 0.6), name="plywood")
    vinyl = mat(None, (0.45, 0.07, 0.05), rough=0.55, name="booth_vinyl")
    laminate = mat(None, (0.55, 0.42, 0.28), rough=0.6, name="laminate")
    tile_m = mat("ceiling_tile")
    tile_back = mat(None, (0.5, 0.48, 0.44), rough=1.0, name="tile_back")
    dirt = mat(None, (0.28, 0.26, 0.22), rough=1.0, name="floor_dust")
    pink = mat(None, (0.82, 0.55, 0.52), rough=1.0, name="insulation")
    drywall = mat(None, (0.78, 0.76, 0.7), rough=0.95, name="drywall")
    shingle = mat("shingles", (1.4, 0.6, 0.5))
    timber = mat("crate_wood", (0.7, 0.6, 0.5), name="timber")

    # ---------------------------------------------------------------- shell
    win_front = [(-8, -1, 0.5, 2.9), (-1, 1, FZ, 2.6), (1, 8, 0.5, 2.9)]
    wall(x0, y0, x1, y0 + T, -1, H, brick, paint, "+y", win_front)
    wall(x0, y1 - T, x1, y1, -1, H, brick, paint, "-y")
    wall(x0, iy0, x0 + T, iy1, -1, H, brick, paint, "+x", [(-4, 4, 0.9, 2.9)])
    wall(x1 - T, iy0, x1, iy1, -1, H, brick, paint, "-x", [(-1, 1, 1.0, 2.2)])
    # Floors: checker tiles in the dining room, red quarry tiles in the kitchen.
    box("Interior", ix0, iy0, -0.3, ix1, 1.3, FZ, dark, sides={"top": mat("floor_checker")})
    box("Interior", ix0, 1.3, -0.3, ix1, iy1, FZ, dark, sides={"top": mat("floor_checker", (0.75, 0.42, 0.32), name="quarry")})
    box("Interior", -1, y0, -0.3, 1, iy0, FZ, dark, sides={"top": M("concrete")})
    collider(ix0, iy0, -0.3, ix1, iy1, FZ)
    collider(-1, y0, -0.3, 1, iy0, FZ)
    # Red wainscot below the windows.
    wz = 0.48
    for a, b in ((ix0, -1), (1, ix1)):
        box("Interior", a, iy0, FZ, b, iy0 + 0.02, wz, wains, sides={"-y": None})
    box("Interior", ix0, iy1 - 0.02, FZ, ix1, iy1, 0.9, wains, sides={"+y": None})
    box("Interior", ix0, iy0 + 0.02, FZ, ix0 + 0.02, iy1 - 0.02, 0.88, wains, sides={"-x": None})
    box("Interior", ix1 - 0.02, iy0 + 0.02, FZ, ix1, iy1 - 0.02, 0.98, wains, sides={"+x": None})

    # Front windows: mullions, then each bay glazed, smashed or boarded up.
    for x in (-8, -5.5, -3, -1, 1, 3, 5.5, 8):
        box("Details", x - 0.05, y0 - 0.04, 0.5 if abs(x) > 1 else FZ, x + 0.05, y0 + T + 0.02, 2.9, dark)
    for a, b in ((-8, -1), (1, 8)):
        box("Details", a, y0 - 0.06, 0.44, b, y0 + T + 0.04, 0.5, dark)              # sill
        box("Details", a, y0 - 0.04, 2.9, b, y0 + T + 0.02, 2.96, dark, bottom=True)  # head
    box("Details", -1, y0 - 0.04, 2.6, 1, y0 + T + 0.02, 2.9, dark, bottom=True)       # transom over the door
    bays = {(-8, -5.5): "smashed", (-5.5, -3): "boarded", (-3, -1): "glass", (1, 3): "glass",
            (3, 5.5): "smashed", (5.5, 8): "boarded"}
    for (a, b), kind in bays.items():
        bay(kind, a + 0.05, b - 0.05, y0 + 0.15, 0.5, 2.9, "y", glass, ply, seed=int(a * 7 + 50))
    # The entrance: one door leaf torn off and lying inside, the other hanging open.
    hx, hy = 0.95, y0 + 0.02
    th = math.radians(255)
    obox("Details", (hx + math.cos(th) * 0.47, hy + math.sin(th) * 0.47, FZ + 1.2), (0.95, 0.05, 2.3), dark, 75)
    obox("Details", (hx + math.cos(th) * 0.47, hy + math.sin(th) * 0.47, FZ + 1.3), (0.7, 0.055, 1.6), glass, 75)
    obox("Details", (-1.9, -4.9, FZ + 0.03), (0.95, 2.3, 0.05), dark, 24)
    obox("Details", (-1.9, -4.9, FZ + 0.06), (0.7, 1.6, 0.01), glass, 24)
    # Side windows over the booths.
    for y in (-4, -1.3, 1.3, 4):
        box("Details", x0 - 0.04, y - 0.05, 0.9, x0 + T + 0.02, y + 0.05, 2.9, dark)
    box("Details", x0 - 0.06, -4, 0.84, x0 + T + 0.04, 4, 0.9, dark)
    box("Details", x0 - 0.04, -4, 2.9, x0 + T + 0.02, 4, 2.96, dark, bottom=True)
    bay("glass", -3.95, -1.35, x0 + 0.15, 0.9, 2.9, "x", glass, ply, 3)
    bay("smashed", -1.25, 1.25, x0 + 0.15, 0.9, 2.9, "x", glass, ply, 4)
    bay("boarded", 1.35, 3.95, x0 + 0.15, 0.9, 2.9, "x", glass, ply, 5)
    # Drive-through window, its slider stuck half open; shelf under it inside.
    box("Details", x1 - T - 0.02, -1.05, 0.95, x1 + 0.15, 1.05, 1.0, dark)
    box("Details", x1 - T - 0.02, -1.05, 2.2, x1 + 0.15, 1.05, 2.25, dark, bottom=True)
    box("Details", x1 - 0.18, -1.0, 1.0, x1 - 0.16, 0.05, 2.2, glass)
    box("Details", x1 - 0.2, -0.02, 1.0, x1 - 0.14, 0.04, 2.2, dark)
    collider(x1 - 0.18, -1.0, 1.0, x1 - 0.16, 1.0, 2.2)
    box("Interior", ix1 - 0.7, -1.4, FZ, ix1, 1.4, 0.95, laminate, steel)
    collider(ix1 - 0.7, -1.4, FZ, ix1, 1.4, 0.95)
    # Back door, shut (inside face; the outside keeps its door).
    box("Interior", -4.55, iy1 - 0.05, FZ, -3.45, iy1, 2.2, mat("painted_metal", (0.35, 0.38, 0.4), name="steel_door"))
    box("Interior", -3.65, iy1 - 0.12, 1.0, -3.55, iy1 - 0.05, 1.08, steel)
    door(-4, y1, 1.0, 2.2, "+y")

    # ---------------------------------------------------------------- roof, broken open
    rise, over, t = 3.0, 0.4, 0.12
    def zr(y):
        return H + rise * (1 - abs(y) / (D / 2))
    def slope(xa, xb, ya, yb, m=None):
        prof = [(ya, zr(ya)), (yb, zr(yb)), (yb, zr(yb) + t), (ya, zr(ya) + t)]
        extrude("Roof", prof, "x", xa, xb, m or shingle, M("metal_dark"))
    ye = y0 - over
    ze = H - over * rise / (D / 2)
    slope_f = [(ye, ze), (0, H + rise), (0, H + rise + t), (ye, ze + t)]
    extrude("Roof", [(-q[0], q[1]) for q in slope_f], "x", x0 - over, x1 + over, shingle, M("metal_dark"))
    hx0, hy0, hx1, hy1 = HOLE[0] + 0.4, HOLE[1] - 0.2, HOLE[2] - 0.2, HOLE[3] + 0.1
    def zf(y):
        return ze + (y - ye) * (H + rise - ze) / (0 - ye)
    def fslope(xa, xb, ya, yb):
        prof = [(ya, zf(ya)), (yb, zf(yb)), (yb, zf(yb) + t), (ya, zf(ya) + t)]
        extrude("Roof", prof, "x", xa, xb, shingle, M("metal_dark"))
    fslope(x0 - over, hx0, ye, 0)
    fslope(hx1, x1 + over, ye, 0)
    fslope(hx0, hx1, ye, hy0)
    fslope(hx0, hx1, hy1, 0)
    # Boarded underside of the roof (seen through the holes in the ceiling).
    def under(xa, xb, ya, yb, zfn):
        face("Roof", [(xa, ya, zfn(ya) - 0.004), (xa, yb, zfn(yb) - 0.004), (xb, yb, zfn(yb) - 0.004), (xb, ya, zfn(ya) - 0.004)], timber)
    for c in ((x0, hx0, y0, 0), (hx1, x1, y0, 0), (hx0, hx1, y0, hy0), (hx0, hx1, hy1, 0)):
        under(c[0], c[1], c[2], c[3], zf)
    under(x0, x1, 0, y1, lambda y: H + rise * (1 - y / (D / 2)))
    for xa, xb in ((x0 - over, x1 + over),):
        face(None, [(xa, ye, ze + t), (xb, ye, ze + t), (xb, 0, H + rise + t), (xa, 0, H + rise + t)], None)
        face(None, [(xb, -ye, ze + t), (xa, -ye, ze + t), (xa, 0, H + rise + t), (xb, 0, H + rise + t)], None)
    # Gable ends, drawn from both sides (the attic shows through the hole).
    for x, s in ((x0, -1), (x1, 1)):
        tri = [(x, y0, H), (x, y1, H), (x, 0, H + rise)]
        face("Roof", tri if s > 0 else tri[::-1], red)
        face("Roof", tri[::-1] if s > 0 else tri, timber)
    # Rafters showing in the hole, one snapped and hanging into the room.
    ang = math.degrees(math.atan(rise / (D / 2)))
    for x in (2.6, 3.8):
        yc = (hy0 + hy1) / 2
        obox("Roof", (x, yc, zf(yc) - 0.12), (0.06, hy1 - hy0 + 0.6, 0.16), timber, 0, ang)
    obox("Roof", (5.0, -2.4, zf(-2.4) - 0.12), (0.06, 1.7, 0.16), timber, 0, ang)
    obox("Interior", (4.9, -3.9, 2.0), (0.06, 2.4, 0.16), timber, 8, ang + 38)
    # Jagged shingle flaps along the hole edges.
    rnd = random.Random(9)
    for i in range(7):
        x = hx0 + (hx1 - hx0) * (i + 0.5) / 7
        for y, d in ((hy0, 1), (hy1, -1)):
            L = rnd.uniform(0.15, 0.5)
            slab_tri("Roof", [(x - 0.25, y, zf(y) + t), (x + 0.25, y, zf(y) + t),
                              (x + rnd.uniform(-0.2, 0.2), y + d * L, zf(y) + t - rnd.uniform(0.05, 0.4))], shingle)

    # ---------------------------------------------------------------- ceiling and lights
    lit = [(-6.0, -4.8), (-6.0, -1.2), (-2.4, -1.2), (6.0, -4.8), (-3.0, 3.6), (0.6, 3.6), (4.2, 3.6)]
    dead = [(6.0, -1.2), (-6.6, 3.6)]
    hanging = [(-2.4, -4.8)]
    lamps = [(x, y, x + 0.6, y + 1.2) for x, y in lit + dead + hanging]
    drop_ceiling(ix0, iy0, ix1, iy1, CZ, tile_m, tile_back, holes=[HOLE], gone=0.1, hanging=0.4, seed=21, lamps=lamps)
    for x, y in lit:
        troffer(x, y, x + 0.6, y + 1.2, CZ, True)
    for x, y in dead:
        troffer(x, y, x + 0.6, y + 1.2, CZ, False)
    for x, y in hanging:
        troffer(x, y, x + 0.6, y + 1.2, CZ, False, hang=0.9)
    # Ceiling collision (keeps the camera in the room), open over the hole.
    for c in ((ix0, iy0, HOLE[0], iy1), (HOLE[2], iy0, ix1, iy1), (HOLE[0], iy0, HOLE[2], HOLE[1]),
              (HOLE[0], HOLE[3], HOLE[2], iy1)):
        collider(c[0], c[1], CZ, c[2], c[3], CZ + 0.05)
    # Torn edge of the ceiling: tiles snapped at the hole, the grid bent down.
    for x in (2.4, 3.6, 4.8):
        obox("Interior", (x, HOLE[1] + 0.25, CZ - 0.2), (0.6, 0.02, 0.55), tile_m, 0, 40)
    obox("Interior", (HOLE[0] + 0.25, -3.0, CZ - 0.25), (0.02, 0.6, 0.6), tile_m, 0, 0, -35)
    for y in (-4.8, -3.6, -2.4):
        obox("Interior", (HOLE[0] + 0.9, y, CZ - 0.35), (0.03, 0.03, 0.8), mat("painted_metal", (0.85, 0.85, 0.82), name="troffer"), 0, 0, 30)

    # ---------------------------------------------------------------- the heap under the hole
    rubble("Interior", 3.6, -3.3, FZ, 1.5, 34, 5, [tile_m, drywall, pink, shingle, timber], big=0.5)
    rubble("Interior", 3.3, -3.0, FZ, 0.8, 16, 6, [shingle, timber, drywall], big=0.6)
    dust_patch("Interior", 3.6, -3.3, FZ + 0.006, 2.4, dirt, 1, 14)
    for c, yaw in (((2.2, -1.6), 30), ((5.2, -4.9), -15), ((1.6, -4.4), 70)):
        obox("Interior", (c[0], c[1], FZ + 0.02), (0.6, 0.6, 0.016), tile_m, yaw)
    collider(2.7, -4.2, FZ, 4.5, -2.4, FZ + 0.45)
    dust_patch("Interior", -6.0, -6.0, FZ + 0.006, 0.9, dirt, 2)
    dust_patch("Interior", 6.4, 5.0, FZ + 0.006, 1.0, dirt, 3)

    # ---------------------------------------------------------------- dining room
    for yc in (-5.2, -2.6):
        booth(ix0, yc, vinyl, laminate, dark)
    # The third booth has lost its table; its bench is torn.
    box("Interior", ix0, -0.75, FZ, ix0 + 1.5, -0.25, 0.42, dark)
    obox("Interior", (ix0 + 0.75, -0.5, 0.47), (1.5, 0.5, 0.1), vinyl, 0, 0, 6)
    box("Interior", ix0, -0.25, FZ, ix0 + 1.5, -0.12, 1.1, vinyl)
    collider(ix0, -0.75, FZ, ix0 + 1.5, -0.12, 1.1)
    for x, y in ((-4.2, -4.6), (-4.2, -2.1), (-0.9, -2.1)):
        table(x, y, laminate, dark)
    # A table torn off its bolts, lying on its edge.
    obox("Interior", (-0.8, -4.6, FZ + 0.4), (0.8, 0.8, 0.04), laminate, 35, 80)
    obox("Interior", (-0.4, -4.1, FZ + 0.06), (0.1, 0.72, 0.1), dark, 35)
    # Bin cabinet by the door.
    box("Interior", -7.4, iy0 + 0.05, FZ, -6.4, iy0 + 0.65, 1.05, laminate, steel)
    box("Interior", -7.2, iy0 + 0.64, 0.6, -6.6, iy0 + 0.66, 0.85, M("dark"))
    collider(-7.4, iy0 + 0.05, FZ, -6.4, iy0 + 0.65, 1.05)

    # ---------------------------------------------------------------- service counter
    box("Interior", -5.4, 0.7, FZ, 4.2, 1.3, 1.0, red, steel)
    box("Interior", -5.45, 0.65, 1.0, 4.25, 1.35, 1.05, steel)
    box("Interior", -5.4, 0.69, FZ, 4.2, 0.7, 0.12, dark)
    collider(-5.45, 0.65, FZ, 4.25, 1.35, 1.05)
    register(-3.2, 1.0, 1.05, dark)
    register(0.4, 1.0, 1.05, dark)
    obox("Interior", (1.6, 0.25, FZ + 0.12), (0.36, 0.32, 0.22), dark, 40, 0, 95)       # knocked off
    # Menu board hanging over the counter, one panel fallen out.
    box("Interior", -4.0, 1.55, 2.3, 2.0, 1.62, 2.9, dark, bottom=True)
    cols = [(0.9, 0.7, 0.25), (0.75, 0.25, 0.15), (0.85, 0.8, 0.65)]
    for i, x in enumerate((-3.9, -2.4, -0.9, 0.6)):
        if i == 2:
            continue
        box("Interior", x, 1.53, 2.4, x + 1.3, 1.55, 2.82, mat(None, cols[i % 3], rough=0.6, name="menu_%d" % (i % 3)), sides={"+y": None})
    obox("Interior", (-0.3, 0.3, FZ + 0.02), (1.3, 0.42, 0.02), mat(None, cols[2], rough=0.6, name="menu_2"), -20)
    for x in (-3.8, 1.9):
        box("Interior", x - 0.01, 1.58, 2.9, x + 0.01, 1.6, CZ, dark)

    # ---------------------------------------------------------------- kitchen
    # Fryers, griddle and the hood over them, against the back wall.
    box("Interior", -1.2, iy1 - 0.8, FZ, 0.6, iy1, 0.95, steel)
    for x in (-1.05, -0.2):
        box("Interior", x, iy1 - 0.65, 0.951, x + 0.7, iy1 - 0.2, 0.952, M("dark"))
    box("Interior", 0.6, iy1 - 0.8, FZ, 2.6, iy1, 0.86, steel)
    box("Interior", 0.62, iy1 - 0.78, 0.86, 2.58, iy1 - 0.02, 0.9, mat(None, (0.05, 0.05, 0.05), rough=0.5, metal=0.6, name="griddle"))
    box("Interior", 0.6, iy1 - 0.05, 0.9, 2.6, iy1, 1.15, steel)
    box("Interior", -1.4, iy1 - 1.1, 2.15, 2.8, iy1, 2.75, steel, bottom=True)
    box("Interior", -0.6, iy1 - 0.6, 2.75, 2.0, iy1, CZ, steel)
    collider(-1.2, iy1 - 0.8, FZ, 2.6, iy1, 0.95)
    # Prep table and an island.
    prep_table(3.0, iy1 - 0.75, 5.2, iy1, steel)
    prep_table(-3.2, 3.1, -1.2, 3.9, steel)
    # Walk-in cooler in the back right corner, door ajar.
    cool = mat("painted_metal", (0.9, 0.9, 0.87), name="cooler_white")
    box("Interior", 5.8, 3.6, FZ, ix1, iy1, 2.8, cool)
    collider(5.8, 3.6, FZ, ix1, iy1, 2.8)
    box("Interior", 5.78, 4.4, FZ + 0.05, 5.8, 5.4, 2.2, M("dark"))
    obox("Interior", (5.45, 4.25, FZ + 1.12), (0.06, 1.0, 2.15), cool, -55)
    box("Interior", 5.75, 3.6, 2.8, ix1, iy1, CZ, cool)
    # Storage racks along the left wall with a few dead boxes.
    for yc in (2.6, 4.6):
        rack(ix0, yc - 0.9, ix0 + 0.6, yc + 0.9, dark, mat("cardboard"), seed=int(yc * 10))
    # A fallen shelf unit across the kitchen floor.
    obox("Interior", (-5.2, 5.3, FZ + 0.3), (1.8, 0.05, 0.6), dark, 12, 0, 0)
    obox("Interior", (-5.2, 5.6, FZ + 0.25), (1.8, 0.05, 0.6), dark, 12, 0, 0)

    # ---------------------------------------------------------------- outside
    flat_canopy(x1, -2, x1 + 1.4, 2, 2.8, 0.2, red)
    box("Details", x1 + 4.5, 6, -0.3, x1 + 4.8, 8.2, 2.4, M("metal_dark"))
    box("Details", x1 + 4.4, 6.1, 0.8, x1 + 4.45, 8.1, 2.3, mat("painted_metal", (0.9, 0.8, 0.5)))
    collider(x1 + 4.5, 6, 0, x1 + 4.8, 8.2, 2.4)
    box("Details", 2, y1 + 1, 0, 4, y1 + 2.4, 1.5, mat("painted_metal", (0.25, 0.4, 0.3)))   # dumpster
    collider(2, y1 + 1, 0, 4, y1 + 2.4, 1.5)
    return {"label": "Fast food"}


def bay(kind, a, b, y, z0, z1, axis, glass, ply, seed):
    """One window bay between mullions: "glass" (a dirty pane), "smashed" (shards left in
    the frame) or "boarded" (planks nailed across, gaps between)."""
    def B(p0, p1, q0, q1, r0, r1, m):
        if axis == "y":
            box("Details", p0, q0, r0, p1, q1, r1, m)
        else:
            box("Details", q0, p0, r0, q1, p1, r1, m)
    if kind == "glass":
        B(a, b, y - 0.01, y + 0.01, z0, z1, glass)
        collider(*((a, y - 0.02, z0, b, y + 0.02, z1) if axis == "y" else (y - 0.02, a, z0, y + 0.02, b, z1)))
    elif kind == "smashed":
        glass_shards(a, b, y, z0, z1, seed, glass, axis)
    else:
        rnd = random.Random(seed)
        z = z0 + 0.1
        while z < z1 - 0.2:
            h = rnd.uniform(0.22, 0.32)
            off = -0.17 if axis == "y" else -0.17
            yy = y + off
            c = ((a + b) / 2, yy, z + h / 2) if axis == "y" else (yy, (a + b) / 2, z + h / 2)
            size = (b - a + 0.3, 0.025, h) if axis == "y" else (0.025, b - a + 0.3, h)
            obox("Details", c, size, ply, 0, 0, rnd.uniform(-4, 4) if axis == "y" else 0)
            z += h + rnd.uniform(0.04, 0.16)
        collider(*((a, y - 0.2, z0, b, y - 0.14, z1) if axis == "y" else (y - 0.2, a, z0, y - 0.14, b, z1)))


def booth(x0, yc, vinyl, top, dark):
    """A booth against the wall at x0: a table between two benches (backs outermost)."""
    for s in (-1, 1):
        ya, yb = sorted((yc + s * 0.6, yc + s * 1.1))
        box("Interior", x0, ya, FZ, x0 + 1.5, yb, 0.4, dark)
        box("Interior", x0, ya, 0.4, x0 + 1.5, yb, 0.5, vinyl)
        yb0, yb1 = sorted((yc + s * 1.0, yc + s * 1.15))
        box("Interior", x0, yb0, 0.5, x0 + 1.5, yb1, 1.15, vinyl)
        collider(x0, min(ya, yb0), FZ, x0 + 1.5, max(yb, yb1), 1.15)
    box("Interior", x0, yc - 0.4, 0.72, x0 + 1.15, yc + 0.4, 0.76, top, bottom=True)
    box("Interior", x0 + 0.5, yc - 0.06, FZ, x0 + 0.62, yc + 0.06, 0.72, dark)
    collider(x0, yc - 0.4, FZ, x0 + 1.15, yc + 0.4, 0.76)


def table(x, y, top, dark):
    box("Interior", x - 0.4, y - 0.4, 0.72, x + 0.4, y + 0.4, 0.76, top, bottom=True)
    box("Interior", x - 0.05, y - 0.05, FZ, x + 0.05, y + 0.05, 0.72, dark)
    box("Interior", x - 0.25, y - 0.25, FZ, x + 0.25, y + 0.25, FZ + 0.03, dark)
    collider(x - 0.4, y - 0.4, FZ, x + 0.4, y + 0.4, 0.76)


def register(x, y, z, dark):
    box("Interior", x - 0.2, y - 0.18, z, x + 0.2, y + 0.18, z + 0.12, dark)
    obox("Interior", (x, y + 0.05, z + 0.3), (0.32, 0.03, 0.22), dark, 0, -15)
    obox("Interior", (x, y + 0.035, z + 0.3), (0.26, 0.01, 0.16), M("glass"), 0, -15)
    box("Interior", x - 0.02, y + 0.03, z + 0.12, x + 0.02, y + 0.07, z + 0.22, dark)


def prep_table(x0, y0, x1, y1, steel):
    box("Interior", x0, y0, 0.86, x1, y1, 0.9, steel, bottom=True)
    box("Interior", x0 + 0.05, y0 + 0.05, 0.2, x1 - 0.05, y1 - 0.05, 0.22, steel, bottom=True)
    for x in (x0 + 0.05, x1 - 0.1):
        for y in (y0 + 0.05, y1 - 0.1):
            box("Interior", x, y, FZ, x + 0.05, y + 0.05, 0.86, steel)
    collider(x0, y0, FZ, x1, y1, 0.9)


def rack(x0, y0, x1, y1, m, box_m, seed):
    rnd = random.Random(seed)
    for x in (x0, x1 - 0.04):
        for y in (y0, y1 - 0.04):
            box("Interior", x, y, FZ, x + 0.04, y + 0.04, 2.0, m)
    for z in (0.3, 0.9, 1.5, 1.98):
        box("Interior", x0, y0, z, x1, y1, z + 0.025, m, bottom=True)
        if z < 1.9:
            y = y0 + 0.1
            while y < y1 - 0.45:
                if rnd.random() < 0.6:
                    h = rnd.uniform(0.2, 0.4)
                    box("Interior", x0 + 0.05, y, z + 0.025, x0 + 0.5, y + 0.4, z + 0.025 + h, box_m)
                y += 0.45
    collider(x0, y0, FZ, x1, y1, 2.0)
