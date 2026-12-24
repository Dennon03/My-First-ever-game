"""Gear & Gasket Auto: a block-built repair shop with three service bays and a small office
- abandoned, half wrecked and open to walk into. The middle bay door was torn open (the
way in); the right one is jammed half open, the left one shut. Inside: a rusted car up
on a lift, an empty lift, an engine hoist, the workbench wall, a tyre rack; the back
left corner of the roof has caved in onto a rubble heap. The office (behind the shop
window on the right) has the counter, a desk, a vending machine and a door through to
the shop.

The loose junk and litter, the grinder and the lights are added in the game
(scripts/salvage/store_zone.gd, store "auto_repair"): keep the floor height (FZ) and the
open floor areas listed there in step with this file.
Front (-y) faces the street. Floor top FZ = 0.05; the shop is open to the roof deck,
the office has a ceiling at OZ = 2.8."""
from _interior import *
from _salvage import pipe_x, pipe_y

W, D, H = 26, 14, 5.6
T = 0.3
FZ, OZ = 0.05, 2.8
PX = 6.2                                  # partition between the shop and the office
HOLE = (-12.4, 2.0, -8.0, 6.4)            # caved-in roof (x0, y0, x1, y1)


def build():
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    ix0, ix1, iy0, iy1 = x0 + T, x1 - T, y0 + T, y1 - T
    block, blue = M("concrete_plain"), mat("painted_metal", (0.2, 0.3, 0.45))
    inside = mat("concrete_plain", (0.85, 0.86, 0.84), name="block_inside")
    office = mat("stucco_white", (0.95, 0.9, 0.76), name="office_paint")
    dark, steel = M("metal_dark"), mat("painted_metal", (0.7, 0.72, 0.72), rough=0.35, metal=0.6, name="stainless")
    glass = mat(None, (0.05, 0.07, 0.07), rough=0.06, metal=0.6, name="dirty_glass")
    yel = mat("painted_metal", (0.9, 0.66, 0.1), rough=0.6, name="lift_yellow")
    red = mat("painted_metal", (0.7, 0.1, 0.07), rough=0.5, name="chest_red")
    rubber = mat(None, (0.05, 0.05, 0.05), rough=0.9, name="rubber")
    deck = mat("metal_siding", (0.6, 0.6, 0.58), name="roof_deck")
    oil = mat(None, (0.04, 0.035, 0.03), rough=0.25, name="oil_stain")
    dirt = mat(None, (0.3, 0.28, 0.24), rough=1.0, name="floor_dust")
    pink = mat(None, (0.82, 0.55, 0.52), rough=1.0, name="insulation")
    gravel = M("gravel")
    garage = M("garage_door")

    # ---------------------------------------------------------------- shell
    bays = [(-10.1, -5.9), (-4.6, -0.4), (0.9, 5.1)]
    holes = [(a, b, FZ, 4.4) for a, b in bays] + [(7.0, 10.4, 0.9, 2.8), (10.8, 11.9, FZ, 2.3)]
    wall(x0, y0, x1, y0 + T, -1, H, block, inside, "+y", holes)
    wall(x0, y1 - T, x1, y1, -1, H, block, inside, "-y")
    wall(x0, iy0, x0 + T, iy1, -1, H, block, inside, "+x")
    wall(x1 - T, iy0, x1, iy1, -1, H, block, office, "-x")
    wall(PX, iy0, PX + 0.2, iy1, FZ, H, inside, office, "+x", [(3.0, 4.1, FZ, 2.2)])
    box("Walls", x0, y0 - 0.3, H - 0.4, x1, y0 + 0.1, H + 1.4, blue, M("metal_dark"), bottom=True)
    collider(x0, y0 - 0.3, H - 0.4, x1, y0 + 0.1, H + 1.4)
    # Floor slab, the door sills, oil stains and dust.
    box("Interior", ix0, iy0, -0.3, ix1, iy1, FZ, dark, sides={"top": M("concrete")})
    collider(ix0, iy0, -0.3, ix1, iy1, FZ)
    for a, b in bays + [(10.8, 11.9)]:
        box("Interior", a, y0, -0.3, b, iy0, FZ, dark, sides={"top": M("concrete")})
        collider(a, y0, -0.3, b, iy0, FZ)
    for i, (x, y, r) in enumerate([(-8.0, -1.0, 1.1), (-2.4, 0.5, 0.8), (-1.6, 3.2, 0.5), (3.0, -0.6, 0.9),
                                   (-5.0, 4.6, 0.6), (1.0, 2.6, 0.4)]):
        dust_patch("Interior", x, y, FZ + 0.004, r, oil, 30 + i, 12)
    dust_patch("Interior", -10.4, 4.4, FZ + 0.006, 2.6, dirt, 40, 14)
    dust_patch("Interior", 9.5, 0.0, FZ + 0.004, 1.6, dirt, 41, 12)
    for x in (-8.0, -2.5, 3.0):                                     # floor drains
        box("Interior", x - 0.3, 1.8, FZ, x + 0.3, 2.0, FZ + 0.008, dark)

    # ---------------------------------------------------------------- bay doors
    # Left: shut. (Both faces of the roller door, its housing inside.)
    a, b = bays[0]
    box("Details", a, y0 + 0.08, FZ, b, y0 + 0.14, 4.4, garage, sides={"+y": garage})
    collider(a, y0 + 0.08, FZ, b, y0 + 0.14, 4.4)
    # Middle: torn open, the curtain hanging crooked from its drum.
    a, b = bays[1]
    obox("Details", ((a + b) / 2, y0 + 0.2, 4.05), (b - a + 0.1, 0.06, 0.9), garage, 0, 0, -9)
    obox("Details", (a + 0.5, y0 + 0.25, 2.9), (0.9, 0.05, 1.6), garage, 6, -8, -14)
    # Right: jammed a metre off the floor.
    a, b = bays[2]
    box("Details", a, y0 + 0.08, 1.05, b, y0 + 0.14, 4.4, garage, sides={"+y": garage}, bottom=True)
    collider(a, y0 + 0.08, 1.05, b, y0 + 0.14, 4.4)
    for a, b in bays:
        pipe_x("Details", iy0 + 0.3, 4.75, a - 0.1, b + 0.1, 0.28, dark)
        for x in (a - 0.12, b + 0.04):
            box("Details", x, iy0, FZ, x + 0.08, iy0 + 0.12, 4.4, dark)
    # Office shop window (one pane smashed) and door.
    for x in (7.0, 8.7, 10.4):
        box("Details", x - 0.05, y0 - 0.04, 0.9, x + 0.05, iy0 + 0.02, 2.8, dark)
    box("Details", 7.0, y0 - 0.06, 0.84, 10.4, iy0 + 0.04, 0.9, dark)
    box("Details", 7.0, y0 - 0.04, 2.8, 10.4, iy0 + 0.02, 2.86, dark, bottom=True)
    box("Details", 7.05, y0 + 0.14, 0.9, 8.65, y0 + 0.16, 2.8, glass)
    collider(7.0, y0 + 0.12, 0.9, 8.7, y0 + 0.18, 2.8)
    glass_shards(8.75, 10.35, y0 + 0.15, 0.9, 2.8, 77, glass)
    for x in (10.75, 11.9):
        box("Details", x, y0 - 0.04, FZ, x + 0.05, iy0 + 0.02, 2.3, dark)
    obox("Details", (11.85 - 0.1, y0 - 0.5, FZ + 1.12), (0.05, 1.0, 2.15), dark, -15)   # door swung out

    # ---------------------------------------------------------------- roof, caved in at the back left
    hx0, hy0, hx1, hy1 = HOLE
    rt = 0.25
    for c in ((x0, y0, hx1, hy0), (hx1, y0, x1, y1), (x0, hy1, hx1, y1), (x0, hy0, hx0, hy1)):
        box("Roof", c[0], c[1], H, c[2], c[3], H + rt, deck, M("roof"), bottom=True)
        collider(c[0], c[1], H, c[2], c[3], H + rt)
    hvac(2.0, 1.0, H + rt)
    hvac(9.0, -2.0, H + rt, 3.0, 2.0)
    # Joists under the deck; the ones over the hole are bent down or gone.
    for x in (-10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5):
        if x == -10.5:
            joist(x, iy0, hy0 + 0.6, dark)
            obox("Details", (x, hy0 + 1.6, H - 1.1), (0.12, 2.2, 0.4), dark, 4, -38)
            joist(x, hy1 - 0.1, iy1, dark)
        else:
            joist(x, iy0, iy1, dark)
    # A roof sheet hanging from the edge of the hole to the floor; torn deck flaps.
    obox("Details", (-10.3, 3.3, 2.85), (3.4, 6.0, 0.05), deck, 6, -64, 4)
    obox("Details", (-10.3, 3.3, 2.85), (3.3, 5.9, 0.05), M("roof"), 6, -64, 4)
    rnd = random.Random(12)
    for i in range(6):
        x = hx0 + (hx1 - hx0) * (i + 0.5) / 6
        L = rnd.uniform(0.3, 0.9)
        slab_tri("Details", [(x - 0.35, hy1, H), (x + 0.35, hy1, H), (x + rnd.uniform(-0.3, 0.3), hy1 - L * 0.5, H - L)], deck)
    rubble("Interior", -10.6, 4.6, FZ, 1.9, 44, 7, [M("concrete_plain"), gravel, deck, pink, M("roof")], big=0.6)
    rubble("Interior", -10.8, 5.0, FZ, 1.0, 18, 8, [M("concrete_plain"), deck], big=0.75)
    collider(-11.8, 3.6, FZ, -9.4, 5.9, FZ + 0.5)

    # ---------------------------------------------------------------- lifts and the car
    lift(-8.0, -1.0, 1.75, dark, yel)
    car(-8.0, -1.0, 1.75 + 0.12, mat("painted_metal", (0.32, 0.48, 0.48), rough=0.7, name="car_teal"), glass, dark, rubber)
    collider(-9.0, -3.3, 1.8, -7.0, 1.3, 3.2)
    lift(3.0, -0.6, 0.25, dark, yel)
    # Engine hoist in the open bay.
    hoist(-1.2, 3.0, yel, dark)

    # ---------------------------------------------------------------- back wall: bench, board, chest
    box("Interior", -6.5, iy1 - 0.7, 0.85, 3.5, iy1, 0.92, mat("crate_wood", (0.7, 0.6, 0.5), name="bench_top"), bottom=True)
    box("Interior", -6.45, iy1 - 0.65, 0.12, 3.45, iy1 - 0.05, 0.16, dark, bottom=True)
    for x in (-6.45, -1.5, 3.38):
        box("Interior", x, iy1 - 0.66, FZ, x + 0.07, iy1 - 0.05, 0.85, dark)
    collider(-6.5, iy1 - 0.7, FZ, 3.5, iy1, 0.92)
    board = mat(None, (0.35, 0.26, 0.17), rough=0.85, name="pegboard")
    box("Interior", -6.0, iy1 - 0.03, 1.2, 3.0, iy1, 2.4, board)
    rnd = random.Random(31)
    for i in range(22):
        x, z = rnd.uniform(-5.8, 2.7), rnd.uniform(1.3, 2.2)
        if rnd.random() < 0.3:
            continue
        w, h = rnd.choice(((0.04, 0.3), (0.05, 0.25), (0.15, 0.04), (0.03, 0.4), (0.2, 0.08)))
        box("Interior", x, iy1 - 0.06, z, x + w, iy1 - 0.03, z + h, rnd.choice((dark, red, steel)))
    box("Interior", -4.0, iy1 - 0.55, 0.92, -3.6, iy1 - 0.25, 1.1, dark)                  # vise
    # The tool chest has toppled onto its back.
    obox("Interior", (4.6, 5.1, FZ + 0.33), (1.1, 1.3, 0.6), red, 18, 90)
    collider(4.0, 4.4, FZ, 5.2, 5.8, FZ + 0.66)
    # Tyre rack on the left wall, in the front corner.
    tyre_rack(ix0, -6.4, -2.6, dark, rubber)
    # A stack of tyres and drums by the jammed door.
    for i in range(4):
        cyl("Interior", 5.4, -5.6, FZ + i * 0.24, FZ + i * 0.24 + 0.23, 0.34, rubber, 12)
    collider(5.06, -5.94, FZ, 5.74, -5.26, FZ + 0.96)

    # ---------------------------------------------------------------- shop lights (strip lamps on chains)
    for x, y, state in ((-8.5, -4.0, "lit"), (-2.5, -1.0, "lit"), (3.0, -4.0, "lit"), (-2.5, 4.2, "lit"),
                        (3.0, 2.5, "dead"), (-6.0, 1.5, "fallen")):
        strip_lamp(x, y, state, dark)

    # ---------------------------------------------------------------- office
    oc = mat("ceiling_tile")
    lamps = [(8.4, -4.8, 9.0, -3.6), (8.4, 1.2, 9.0, 2.4), (10.8, -1.2, 11.4, 0.0)]
    drop_ceiling(PX + 0.2, iy0, ix1, iy1, OZ, oc, mat(None, (0.5, 0.48, 0.44), rough=1.0, name="tile_back"),
                 holes=[(10.8, 2.4, 12.0, 4.8)], gone=0.12, hanging=0.4, seed=44, lamps=lamps)
    troffer(*lamps[0], OZ, True)
    troffer(*lamps[1], OZ, True)
    troffer(*lamps[2], OZ, False, hang=0.8)
    for c in ((PX + 0.2, iy0, ix1, 2.4), (PX + 0.2, 4.8, ix1, iy1), (PX + 0.2, 2.4, 10.8, 4.8)):
        collider(c[0], c[1], OZ, c[2], c[3], OZ + 0.05)
    rubble("Interior", 11.4, 3.6, FZ, 0.8, 14, 9, [oc, mat(None, (0.78, 0.76, 0.7), rough=0.95, name="drywall"), pink], big=0.4)
    # Counter, its till, and a desk with an old monitor behind it.
    lam = mat(None, (0.55, 0.42, 0.28), rough=0.6, name="laminate")
    box("Interior", PX + 0.2, -3.3, FZ, 10.2, -2.7, 1.05, lam, mat(None, (0.3, 0.3, 0.28), rough=0.5, name="counter_top"))
    collider(PX + 0.2, -3.3, FZ, 10.2, -2.7, 1.05)
    box("Interior", 8.6, -3.15, 1.05, 9.0, -2.85, 1.17, dark)
    box("Interior", 8.0, 1.0, 0.72, 9.8, 1.8, 0.76, lam, bottom=True)
    for x in (8.05, 9.7):
        box("Interior", x, 1.05, FZ, x + 0.05, 1.75, 0.72, dark)
    box("Interior", 8.6, 1.3, 0.76, 9.0, 1.7, 1.1, mat(None, (0.75, 0.72, 0.62), rough=0.6, name="crt"))
    box("Interior", 8.65, 1.29, 0.82, 8.95, 1.3, 1.05, M("glass"))
    collider(8.0, 1.0, FZ, 9.8, 1.8, 0.76)
    # Filing cabinet face down, a vending machine against the partition.
    obox("Interior", (11.6, 0.8, FZ + 0.25), (0.5, 0.65, 1.3), mat("painted_metal", (0.45, 0.48, 0.45), name="cabinet_grey"), 70, 90)
    collider(10.9, 0.3, FZ, 12.3, 1.3, FZ + 0.5)
    box("Interior", PX + 0.2, -6.5, FZ, PX + 1.0, -5.5, 1.9, red)
    box("Interior", PX + 1.0, -6.4, 0.9, PX + 1.01, -5.65, 1.8, glass)
    collider(PX + 0.2, -6.5, FZ, PX + 1.0, -5.5, 1.9)
    return {"label": "Auto repair"}


def joist(x, y0, y1, m):
    """A steel I-beam under the roof deck, running front to back."""
    box("Details", x - 0.08, y0, H - 0.06, x + 0.08, y1, H, m, bottom=True)
    box("Details", x - 0.01, y0, H - 0.44, x + 0.01, y1, H - 0.06, m)
    box("Details", x - 0.08, y0, H - 0.5, x + 0.08, y1, H - 0.44, m, bottom=True)


def lift(x, y, z, dark, yel):
    """A two-post car lift: posts either side of the bay, arms at height z."""
    for sx in (-1, 1):
        px = x + sx * 1.6
        box("Interior", px - 0.18, y - 0.2, FZ, px + 0.18, y + 0.2, 3.7, yel)
        box("Interior", px - 0.3, y - 0.3, FZ, px + 0.3, y + 0.3, FZ + 0.03, dark)
        collider(px - 0.2, y - 0.22, FZ, px + 0.2, y + 0.22, 3.7)
        for sy in (-1, 1):
            obox("Interior", (px - sx * 0.6, y + sy * 0.45, z), (1.2, 0.1, 0.08), dark, sx * sy * 25)
    box("Interior", x - 1.8, y - 0.12, 3.7, x + 1.8, y + 0.12, 3.82, yel, bottom=True)


def car(x, y, z, paint, glass, dark, rubber):
    """A rusted-out sedan with its wheels off, nose to the bay door (-y)."""
    body = [(-2.2, 0.12), (2.2, 0.12), (2.28, 0.48), (2.15, 0.72), (-2.1, 0.76), (-2.28, 0.48)]
    extrude("Interior", [(y + p, z + q) for p, q in body], "x", x - 0.86, x + 0.86, paint)
    cab = [(-0.85, 0.74), (1.25, 0.74), (0.9, 1.2), (-0.4, 1.2)]
    extrude("Interior", [(y + p, z + q) for p, q in cab], "x", x - 0.76, x + 0.76, glass)
    box("Interior", x - 0.72, y - 0.45, z + 1.2, x + 0.72, y + 0.95, z + 1.25, paint)
    for p in (-0.85, 1.25):
        box("Interior", x - 0.78, y + p - 0.05, z + 0.74, x - 0.72, y + p + 0.05, z + 1.2, paint)
        box("Interior", x + 0.72, y + p - 0.05, z + 0.74, x + 0.78, y + p + 0.05, z + 1.2, paint)
    for p in (-2.3, 2.3):
        box("Interior", x - 0.9, y + p - 0.06, z + 0.16, x + 0.9, y + p + 0.06, z + 0.36, dark)
    for p in (-1.45, 1.4):
        for s in (-1, 1):
            box("Interior", x + s * 0.86 - 0.01, y + p - 0.42, z + 0.12, x + s * 0.86 + 0.01, y + p + 0.42, z + 0.5, M("dark"))
            pipe_x("Interior", y + p, z + 0.18, x + s * 0.62 - 0.05, x + s * 0.62 + 0.05, 0.09, dark, 8)    # bare hubs
    for s in (-1, 1):
        box("Interior", x + s * 0.6 - 0.15, y - 2.29, z + 0.5, x + s * 0.6 + 0.15, y - 2.24, z + 0.62,
            mat(None, (0.7, 0.7, 0.62), rough=0.3, name="headlamp"))
    box("Interior", x - 0.7, y - 1.9, z + 0.73, x + 0.7, y - 1.0, z + 0.77, paint)
    rust = mat("painted_metal", (0.45, 0.28, 0.16), name="rust")
    for p, q, s in ((-1.9, -1.2, 1), (0.6, 1.7, -1), (1.6, 2.1, 1)):          # rust through the sills
        box("Interior", x + s * 0.861 - 0.004, y + p, z + 0.14, x + s * 0.861 + 0.004, y + q, z + 0.34, rust)
    box("Interior", x - 0.4, y - 1.6, z + 0.771, x + 0.25, y - 1.2, z + 0.775, rust)


def hoist(x, y, yel, dark):
    """A folding engine hoist: two legs, a mast and a boom with a chain and hook."""
    for s in (-1, 1):
        box("Interior", x + s * 0.35 - 0.05, y - 1.2, FZ, x + s * 0.35 + 0.05, y + 0.2, FZ + 0.1, yel)
    box("Interior", x - 0.4, y + 0.1, FZ, x + 0.4, y + 0.25, FZ + 0.1, yel)
    box("Interior", x - 0.06, y + 0.12, FZ + 0.1, x + 0.06, y + 0.24, 1.6, yel)
    obox("Interior", (x, y - 0.5, 1.75), (0.1, 1.5, 0.1), yel, 0, 18)
    box("Interior", x - 0.01, y - 1.16, 0.9, x + 0.01, y - 1.14, 1.95, dark)
    box("Interior", x - 0.05, y - 1.2, 0.82, x + 0.05, y - 1.1, 0.92, dark)
    collider(x - 0.45, y - 1.25, FZ, x + 0.45, y + 0.3, 1.7)


def tyre_rack(x0, ya, yb, dark, rubber):
    for y in (ya, yb):
        for x in (x0, x0 + 0.56):
            box("Interior", x, y, FZ, x + 0.04, y + 0.04, 1.9, dark)
    for z in (0.3, 1.1):
        box("Interior", x0, ya, z, x0 + 0.6, yb + 0.04, z + 0.04, dark, bottom=True)
        y = ya + 0.2
        i = 0
        while y < yb - 0.2:
            if (i * 7 + int(z * 10)) % 5 != 3:
                pipe_y("Interior", x0 + 0.3, z + 0.37, y, y + 0.21, 0.33, rubber, 12)
            y += 0.26
            i += 1
    collider(x0, ya, FZ, x0 + 0.6, yb + 0.04, 1.9)


def strip_lamp(x, y, state, dark):
    """A twin-tube strip lamp hung on chains from the joists. state: lit (in "Lamps"),
    dead, or fallen (one chain broken, hanging down)."""
    z = 4.2
    if state == "fallen":
        obox("Interior", (x, y + 0.65, z - 0.75), (0.24, 1.6, 0.1), dark, 0, -65)
        box("Interior", x - 0.005, y - 0.07, z, x + 0.005, y - 0.05, H - 0.5, dark)
        return
    box("Interior", x - 0.12, y - 0.8, z, x + 0.12, y + 0.8, z + 0.1, dark)
    face("Lamps" if state == "lit" else "Interior",
         [(x - 0.09, y - 0.76, z - 0.002), (x - 0.09, y + 0.76, z - 0.002), (x + 0.09, y + 0.76, z - 0.002), (x + 0.09, y - 0.76, z - 0.002)],
         M("light") if state == "lit" else mat(None, (0.55, 0.56, 0.55), rough=0.4, name="dead_diffuser"))
    for yy in (y - 0.6, y + 0.6):
        box("Interior", x - 0.005, yy - 0.005, z + 0.1, x + 0.005, yy + 0.005, H - 0.5, dark)
