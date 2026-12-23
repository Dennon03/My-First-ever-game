"""Home base, level 1: Reclamation Depot 07, the salvage bot's sealed service hangar.

Left behind by the humans so one cleanup unit could keep working the ruined city: a
hardened industrial hangar on a raised concrete podium (the floor sits FLOOR above the
ground, out of the toxic sludge), precast concrete lower walls, insulated cladding
above, an exposed steel frame and a flat roof crowded with air filtration plant.

The front is one big armoured blast door. It is a separate model (home_base_door.py)
hinged at the sill: its top falls outward and it lands on the apron as a ramp. This
script builds the opening, the steel frame it seals against, the winch housings that
lower it and the apron it lands on; Godot animates it (scripts/base/bay_door.gd).

Inside: the charging dock (where the bot spawns), a workbench with the upgrade
terminal, racking, an overhead crane, the air duct and high-bay lights.

Godot places the spawn point, the door and its panels
(worlds/colorado/home_base.tscn): if those move here, move them there too.
Blender (x, y, z) = Godot (x, z, -y).
"""
from kit import *

FLOOR = 1.2                  # floor level above the ground (top of the podium)
X = 9.0                      # half width (outside of the walls)
Y0, Y1 = -7.85, 7.85         # front and back wall faces
WT = 0.35                    # wall thickness
LOW = FLOOR + 2.6            # top of the concrete lower walls
RZ = FLOOR + 7.6             # roof top
DW = 3.4                     # half width of the door opening
DH = FLOOR + 5.2             # top of the door opening
HINGE_Y = -8.0               # hinge line of the door leaf (its inner face, closed)
JF = -8.7                    # front face of the door frame
LEAF = 3.5                   # half width of the leaf
OPEN_DROP = FLOOR - 0.02     # how far the open leaf's lip falls (lands on the apron)


def ibeam(group, x, y, z0, z1, w, d, m, along_x=True):
    """Vertical I-beam: flanges w wide (along x if along_x), d deep."""
    tf, tw = 0.035, 0.025
    hw, hd = w / 2, d / 2
    prof = [(-hw, -hd), (hw, -hd), (hw, -hd + tf), (tw / 2, -hd + tf), (tw / 2, hd - tf), (hw, hd - tf),
            (hw, hd), (-hw, hd), (-hw, hd - tf), (-tw / 2, hd - tf), (-tw / 2, -hd + tf), (-hw, -hd + tf)]
    if not along_x:
        prof = [(q, p) for p, q in prof]
    extrude(group, [(x + p, y + q) for p, q in prof], "z", z0, z1, m)


def beam_x(group, y, z, x0, x1, w, d, m):
    """Horizontal I-beam along x (d deep in z, w wide in y)."""
    tf, tw = 0.03, 0.02
    hw, hd = w / 2, d / 2
    prof = [(-hw, -hd), (hw, -hd), (hw, -hd + tf), (tw / 2, -hd + tf), (tw / 2, hd - tf), (hw, hd - tf),
            (hw, hd), (-hw, hd), (-hw, hd - tf), (-tw / 2, hd - tf), (-tw / 2, -hd + tf), (-hw, -hd + tf)]
    extrude(group, [(y + p, z + q) for p, q in prof], "x", x0, x1, m)


def beam_y(group, x, z, y0, y1, w, d, m):
    tf, tw = 0.03, 0.02
    hw, hd = w / 2, d / 2
    prof = [(-hw, -hd), (hw, -hd), (hw, -hd + tf), (tw / 2, -hd + tf), (tw / 2, hd - tf), (hw, hd - tf),
            (hw, hd), (-hw, hd), (-hw, hd - tf), (-tw / 2, hd - tf), (-tw / 2, -hd + tf), (-hw, -hd + tf)]
    extrude(group, [(x + p, z + q) for p, q in prof], "y", y0, y1, m)


def pipe_x(group, y, z, x0, x1, r, m, seg=10):
    extrude(group, [(y + r * math.cos(a), z + r * math.sin(a)) for a in [i * 2 * math.pi / seg for i in range(seg)]],
            "x", x0, x1, m)


def pipe_y(group, x, z, y0, y1, r, m, seg=10):
    extrude(group, [(x + r * math.cos(a), z + r * math.sin(a)) for a in [i * 2 * math.pi / seg for i in range(seg)]],
            "y", y0, y1, m)


def tube(group, pts, r, m, seg=8):
    """Round cable through a list of 3D points (a polyline), with a ball at each bend."""
    from mathutils import Vector
    for p, q in zip(pts, pts[1:]):
        p, q = Vector(p), Vector(q)
        ax = (q - p).normalized()
        u = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized()
        v = ax.cross(u)
        ring = [[c + (u * math.cos(a) + v * math.sin(a)) * r for a in [i * 2 * math.pi / seg for i in range(seg)]]
                for c in (p, q)]
        for i in range(seg):
            j = (i + 1) % seg
            quad = [ring[0][i], ring[0][j], ring[1][j], ring[1][i]]
            n = (quad[1] - quad[0]).cross(quad[2] - quad[1])
            out = (quad[0] + quad[2]) / 2 - (p + q) / 2
            face(group, [tuple(c) for c in (quad if n.dot(out) > 0 else quad[::-1])], m)
    for c in pts[1:-1]:
        cyl(group, c[0], c[1], c[2] - r, c[2] + r, r * 1.05, m, seg)


def lamp_face(group, x0, y0, x1, y1, z):
    """Downward-facing emissive panel."""
    face(group, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)][::-1], M("light"))


def build():
    conc = M("concrete")
    conc_p = M("concrete_plain")
    clad = mat("cladding", (0.56, 0.60, 0.58), name="clad_ext")
    clad_in = mat("cladding", (0.66, 0.68, 0.66), name="clad_in")
    steel = mat("painted_metal", (0.20, 0.23, 0.25), name="frame_steel")
    dark = M("metal_dark")
    yel = mat("painted_metal", (0.92, 0.68, 0.08), name="safety_yellow")
    chev = mat("hazard_chevron")
    tread = mat("tread_plate")
    epoxy = mat("epoxy_floor")
    rust = mat("painted_metal", (0.45, 0.28, 0.16), name="rust")
    galv = mat("painted_metal", (0.62, 0.64, 0.63), name="galvanised")
    rubber = mat(None, (0.03, 0.03, 0.03), rough=0.9, name="rubber")
    glow = mat(None, (0.3, 1.0, 0.55), emit=(0.3, 1.0, 0.55), name="charge_glow")
    screen = mat(None, (0.08, 0.45, 0.38), emit=(0.05, 0.35, 0.3), name="terminal_screen")
    amber = mat(None, (1.0, 0.55, 0.05), rough=0.3, name="amber_lens")

    xi0, xi1, yi0, yi1 = -X + WT, X - WT, Y0 + WT, Y1 - WT       # inside faces

    # --- podium and floor -------------------------------------------------------
    box("Walls", -X - 0.35, Y0, -1.0, X + 0.35, Y1 + 0.35, FLOOR, conc, conc_p)
    collider(-X - 0.35, Y0, -1.0, X + 0.35, Y1 + 0.35, FLOOR)
    face("Details", [(xi0, yi0, FLOOR + 0.004), (xi1, yi0, FLOOR + 0.004), (xi1, yi1, FLOOR + 0.004),
                     (xi0, yi1, FLOOR + 0.004)], epoxy)
    # Steel sill across the doorway: the leaf hinges on its front edge.
    box("Details", -DW, HINGE_Y, FLOOR - 0.14, DW, yi0, FLOOR + 0.006, steel, sides={"top": tread})
    collider(-DW, HINGE_Y, FLOOR - 0.14, DW, yi0, FLOOR)
    # Floor markings: chevron band inside the door, yellow walkway lines.
    box("Details", -DW, yi0, FLOOR, DW, yi0 + 0.6, FLOOR + 0.008, chev)
    for s in (-1, 1):
        box("Details", s * DW - 0.06, yi0 + 0.6, FLOOR, s * DW + 0.06, yi1 - 1.2, FLOOR + 0.007, yel)
    box("Details", -DW, yi1 - 1.32, FLOOR, DW, yi1 - 1.2, FLOOR + 0.007, yel)

    # --- walls ------------------------------------------------------------------
    def wall(x0, y0, x1, y1, inner, z0=-1.0, z1=RZ - 0.4):
        lo = min(LOW, z1)
        box("Walls", x0, y0, z0, x1, y1, lo, conc, conc_p, sides={inner: conc})
        if z1 > LOW:
            box("Walls", x0, y0, max(LOW, z0), x1, y1, z1, clad, sides={inner: clad_in}, bottom=z0 > LOW)
        collider(x0, y0, z0, x1, y1, z1)
    wall(-X, Y0, -DW, yi0, "+y")
    wall(DW, Y0, X, yi0, "+y")
    box("Walls", -DW, Y0, DH, DW, yi0, RZ - 0.4, clad, sides={"+y": clad_in}, bottom=True)
    collider(-DW, Y0, DH, DW, yi0, RZ - 0.4)
    wall(-X, yi1, X, Y1, "-y")
    wall(-X, yi0, xi0, yi1, "+x")
    wall(xi1, yi0, X, yi1, "-x")
    # Rubber seal around the opening, where the leaf presses against the wall.
    for s in (-1, 1):
        a, b = sorted((s * DW, s * (DW + 0.18)))
        box("Details", a, Y0 - 0.03, FLOOR, b, Y0, DH + 0.15, rubber)
    box("Details", -DW - 0.18, Y0 - 0.03, DH, DW + 0.18, Y0, DH + 0.18, rubber)

    # Steel band between concrete and cladding; louvred vents high on the side walls.
    z = LOW - 0.1                       # (in pieces: it must not cross the door opening)
    for a in ((-X - 0.06, Y1 - 0.3, X + 0.06, Y1 + 0.06), (-X - 0.06, Y0 - 0.06, -X + 0.3, Y1 - 0.3),
              (X - 0.3, Y0 - 0.06, X + 0.06, Y1 - 0.3), (-X + 0.3, Y0 - 0.06, -LEAF - 0.05, Y0 + 0.3),
              (LEAF + 0.05, Y0 - 0.06, X - 0.3, Y0 + 0.3)):
        box("Details", a[0], a[1], z, a[2], a[3], z + 0.2, steel, bottom=True)
    for s in (-1, 1):
        xf = s * X
        for vy in (-3.0, 3.0):
            a, b = sorted((xf, xf + s * 0.12))
            box("Details", a, vy - 0.9, FLOOR + 5.0, b, vy + 0.9, FLOOR + 6.0, steel)
            for k in range(6):
                z = FLOOR + 5.1 + k * 0.15
                a2, b2 = sorted((xf + s * 0.12, xf + s * 0.2))
                box("Details", a2, vy - 0.85, z, b2, vy + 0.85, z + 0.05, dark, bottom=True)

    # --- exposed steel frame ----------------------------------------------------
    for x in (-X, -6.2, 6.2, X):
        ibeam("Details", x, Y0 - 0.15, 0.0, RZ + 0.8, 0.32, 0.3, steel)
        ibeam("Details", x, Y1 + 0.15, 0.0, RZ + 0.8, 0.32, 0.3, steel)
    for y in (-4.0, 0.0, 4.0):
        for s in (-1, 1):
            ibeam("Details", s * (X + 0.15), y, 0.0, RZ + 0.8, 0.32, 0.3, steel, along_x=False)
    # Diagonal bracing on the side walls (flat straps).
    for s in (-1, 1):
        xf = s * (X + 0.04)
        for ya, yb in ((-4.0, 0.0), (0.0, 4.0)):
            for za, zb in ((LOW, RZ - 0.2), (RZ - 0.2, LOW)):
                n = 10
                for i in range(n):
                    t0, t1 = i / n, (i + 1) / n
                    y_a, y_b = ya + (yb - ya) * t0, ya + (yb - ya) * t1
                    z_a = za + (zb - za) * (t0 + t1) / 2
                    a, b = sorted((xf, xf + s * 0.03))
                    box("Details", a, min(y_a, y_b), z_a - 0.06, b, max(y_a, y_b), z_a + 0.06, steel, bottom=True)

    # --- roof ---------------------------------------------------------------------
    box("Roof", -X, Y0, RZ - 0.4, X, Y1, RZ, steel, M("roof"))
    collider(-X, Y0, RZ - 0.4, X, Y1, RZ)
    deck = mat("metal_siding", (0.42, 0.44, 0.44), name="roof_deck")
    face("Details", [(xi0, yi1, RZ - 0.41), (xi1, yi1, RZ - 0.41), (xi1, yi0, RZ - 0.41), (xi0, yi0, RZ - 0.41)], deck)
    parapet(-X, Y0, X, Y1, RZ, 0.8, 0.25, clad, galv, group="Roof")
    # Roof trusses inside (bottom chord, posts, top chord) every 3.5 m.
    for y in (-5.25, -1.75, 1.75, 5.25):
        beam_x("Details", y, RZ - 1.3, xi0, xi1, 0.2, 0.3, steel)
        for k in range(9):
            x = xi0 + 0.3 + k * (xi1 - xi0 - 0.6) / 8
            box("Details", x - 0.04, y - 0.04, RZ - 1.15, x + 0.04, y + 0.04, RZ - 0.42, steel)
    # Air filtration units with fans, stacks, solar array, mast with a beacon.
    for fx, fy in ((-4.5, 3.0), (0.0, 3.0)):
        box("Roof", fx - 1.7, fy - 1.4, RZ, fx + 1.7, fy + 1.4, RZ + 1.6, galv)
        box("Roof", fx - 1.72, fy - 1.42, RZ + 0.3, fx + 1.72, fy + 1.42, RZ + 0.36, steel, bottom=True)
        for gx in (-0.8, 0.8):
            cyl("Roof", fx + gx, fy, RZ + 1.6, RZ + 1.9, 0.65, steel, 16, cap=dark)
            box("Roof", fx + gx - 0.6, fy - 0.03, RZ + 1.9, fx + gx + 0.6, fy + 0.03, RZ + 1.93, galv)
            box("Roof", fx + gx - 0.03, fy - 0.6, RZ + 1.9, fx + gx + 0.03, fy + 0.6, RZ + 1.93, galv)
        box("Roof", fx - 1.4, fy - 1.42, RZ + 0.5, fx + 1.4, fy - 1.44, RZ + 1.4, dark)      # intake grille
    collider(-6.2, 1.6, RZ, 1.7, 4.4, RZ + 1.9)
    for sx, sy, h in ((5.4, 4.6, 4.2), (6.6, 4.6, 3.4)):
        cyl("Roof", sx, sy, RZ, RZ + h, 0.32, rust, 14)
        cyl("Roof", sx, sy, RZ + h, RZ + h + 0.12, 0.4, dark, 14)
        for k in range(3):
            cyl("Roof", sx, sy, RZ + 1.0 + k * 1.1, RZ + 1.06 + k * 1.1, 0.36, steel, 14)
    for i in range(4):
        px = -6.5 + i * 2.2
        prof = [(-5.8, RZ + 0.5), (-3.6, RZ + 1.2), (-3.6, RZ + 1.26), (-5.8, RZ + 0.56)]
        extrude("Roof", prof, "x", px, px + 2.0, steel)
        face("Roof", [(px + 0.05, -5.75, RZ + 0.565), (px + 1.95, -5.75, RZ + 0.565),
                      (px + 1.95, -3.65, RZ + 1.265), (px + 0.05, -3.65, RZ + 1.265)],
             mat(None, (0.05, 0.08, 0.18), rough=0.15, metal=0.4, name="solar_cell"))
        for py, pz in ((-5.6, 0.55), (-3.8, 1.2)):
            box("Roof", px + 0.9, py - 0.05, RZ, px + 1.0, py + 0.05, RZ + pz, steel)
    box("Roof", 6.8, -6.6, RZ, 7.0, -6.4, RZ + 6.0, galv)
    for k in range(4):
        z = RZ + 2.0 + k * 1.1
        box("Roof", 6.5 + k * 0.05, -6.52, z, 7.3 - k * 0.05, -6.48, z + 0.04, galv, bottom=True)
    box("Roof", 6.82, -6.62, RZ + 6.0, 6.98, -6.38, RZ + 6.16,
        mat(None, (1.0, 0.1, 0.05), emit=(1.0, 0.1, 0.05), name="beacon"))
    # Cable tray across the roof.
    for x0, x1 in ((-7.5, 7.5),):
        box("Roof", x0, -1.2, RZ + 0.3, x1, -0.9, RZ + 0.32, galv)
        for x in range(-7, 8, 2):
            box("Roof", x - 0.03, -1.2, RZ, x + 0.03, -0.9, RZ + 0.3, galv)

    # --- the door opening: frame, header, winches ------------------------------
    for s in (-1, 1):
        a, b = sorted((s * (LEAF + 0.05), s * (LEAF + 0.85)))
        box("Details", a, JF, 0.0, b, Y0, DH + 1.2, steel, sides={"-y": chev})
        collider(a, JF, 0.0, b, Y0, DH + 1.2)
        # Bolt housings on the jamb face (the bolts themselves move in Godot).
        for z in (FLOOR + 0.8, FLOOR + 2.6, FLOOR + 4.4):
            c, d = sorted((s * (LEAF + 0.1), s * (LEAF + 0.6)))
            box("Details", c, JF - 0.12, z - 0.18, d, JF, z + 0.18, dark, bottom=True)
        # Hydraulic damper beside the jamb.
        cyl("Details", s * (LEAF + 1.15), JF + 0.35, 0.0, FLOOR + 3.8, 0.12, galv, 10)
        cyl("Details", s * (LEAF + 1.15), JF + 0.35, FLOOR + 3.8, FLOOR + 5.6, 0.07, M("metal"), 10)
        # Amber warning beacon on top of the frame.
        cyl("Details", s * (LEAF + 0.45), JF + 0.4, DH + 1.2, DH + 1.3, 0.16, dark, 12)
        cyl("Details", s * (LEAF + 0.45), JF + 0.4, DH + 1.3, DH + 1.55, 0.12, amber, 12)
    box("Details", -LEAF - 0.05, JF, DH + 0.35, LEAF + 0.05, Y0, DH + 1.2, steel, sides={"-y": chev}, bottom=True)
    collider(-LEAF - 0.05, JF, DH + 0.35, LEAF + 0.05, Y0, DH + 1.2)
    # Winch housings in front of the header, open underneath (Godot spins the drums).
    for s in (-1, 1):
        a, b = sorted((s * 2.6, s * 3.8))
        box("Details", a, JF - 0.55, DH + 0.45, b, JF, DH + 1.15, dark)
        cyl("Details", s * 3.75, JF - 0.28, DH + 0.45, DH + 0.5, 0.05, galv, 8)
    # Floodlights on the frame, looking down at the apron.
    for x in (-2.2, 2.2):
        box("Details", x - 0.35, JF - 0.45, DH + 1.2, x + 0.35, JF, DH + 1.45, dark)
        face("Details", [(x - 0.3, JF - 0.42, DH + 1.195), (x + 0.3, JF - 0.42, DH + 1.195),
                         (x + 0.3, JF - 0.03, DH + 1.195), (x - 0.3, JF - 0.03, DH + 1.195)][::-1], M("light"))

    # --- apron and approach -----------------------------------------------------
    AY = -19.0
    box("Walls", -7.5, AY, -0.4, 7.5, Y0, 0.02, conc, conc_p)
    collider(-7.5, AY, -0.4, 7.5, Y0, 0.02)
    box("Details", -LEAF, -13.9, 0.02, LEAF, -12.6, 0.025, chev)             # where the lip lands
    for s in (-1, 1):
        box("Details", s * (LEAF + 0.25) - 0.07, AY + 0.5, 0.02, s * (LEAF + 0.25) + 0.07, -12.6, 0.026, yel)
        box("Details", s * (LEAF + 0.25) - 0.07, -12.6, 0.02, s * (LEAF + 0.25) + 0.07, JF, 0.026, chev)
    # Floodlight masts at the apron corners.
    for s in (-1, 1):
        mx, my = s * 6.8, -17.6
        cyl("Details", mx, my, 0.0, 0.3, 0.35, conc_p, 12)
        cyl("Details", mx, my, 0.3, 7.5, 0.1, galv, 10)
        box("Details", mx - 0.7, my - 0.08, 7.4, mx + 0.7, my + 0.08, 7.5, galv)
        for lx in (-0.5, 0.5):
            box("Details", mx + lx - 0.22, my - 0.1, 7.15, mx + lx + 0.22, my + 0.3, 7.4, dark)
            face("Details", [(mx + lx - 0.18, my - 0.06, 7.145), (mx + lx + 0.18, my - 0.06, 7.145),
                             (mx + lx + 0.18, my + 0.26, 7.145), (mx + lx - 0.18, my + 0.26, 7.145)][::-1], M("light"))
        collider(mx - 0.35, my - 0.35, 0, mx + 0.35, my + 0.35, 7.5)
    # Jersey barriers along the sides of the apron.
    jb = conc_p
    for s in (-1, 1):
        for i in range(3):
            y = AY + 1.0 + i * 3.1
            x = s * 7.9
            prof = [(x - 0.3, 0.0), (x + 0.3, 0.0), (x + 0.3, 0.08), (x + 0.12, 0.25), (x + 0.1, 0.8),
                    (x - 0.1, 0.8), (x - 0.12, 0.25), (x - 0.3, 0.08)]
            extrude("Details", prof, "y", y, y + 3.0, jb, collide=True)
    # Outside control pedestal (the panel itself is lit in Godot).
    px, py = -5.2, -9.4
    box("Details", px - 0.2, py - 0.15, 0.0, px + 0.2, py + 0.15, 1.05, steel)
    extrude("Details", [(py - 0.25, 1.05), (py + 0.2, 1.05), (py + 0.2, 1.55), (py - 0.05, 1.55), (py - 0.25, 1.3)],
            "x", px - 0.3, px + 0.3, yel)
    collider(px - 0.3, py - 0.25, 0, px + 0.3, py + 0.2, 1.55)
    bollards([(px - 0.6, py - 0.7), (px + 0.6, py - 0.7), (5.2, -9.7), (6.2, -9.7)], r=0.14, h=1.0)
    # Conduit from the pedestal into the podium.
    box("Details", px - 0.06, py + 0.15, 0.0, px + 0.06, Y0, 0.1, galv)

    # --- side plant: generator (left, behind the charging bay), air scrubbers (right) --
    sx = X + 1.9
    box("Details", sx - 1.2, -5.5, 0.0, sx + 1.2, 3.5, 0.3, steel, conc_p)     # skid
    for i, py_ in enumerate((-4.2, -1.5, 1.2)):
        cyl("Details", sx, py_, 0.3, 3.6, 0.85, galv, 20)
        cyl("Details", sx, py_, 3.6, 3.9, 0.55, steel, 20)
        for z in (1.0, 2.2, 3.3):
            cyl("Details", sx, py_, z, z + 0.08, 0.88, steel, 20)
        pipe_x("Details", py_, 3.2, X, sx - 0.8, 0.16, rust)
        box("Details", sx - 0.1, py_ - 0.87, 1.4, sx + 0.5, py_ - 0.85, 1.9, mat("painted_metal", (0.8, 0.8, 0.78), name="label_plate"))
    pipe_y("Details", sx, 4.05, -4.2, 1.2, 0.2, steel)
    collider(sx - 1.2, -5.5, 0, sx + 1.2, 3.5, 3.9)
    # Diesel generator in a shipping container: radiator on the far side, exhaust stack
    # (Godot puts smoke on it), a junction box and the power cable into the wall.
    gx0, gx1, gy0, gy1 = -X - 3.3, -X - 0.8, -1.0, 5.1
    box("Details", gx0, gy0, 0.0, gx1, gy1, 2.6, mat("metal_siding", (0.32, 0.42, 0.36), name="container"),
        sides={"top": steel})
    for cx_ in (gx0, gx1):
        for cy_ in (gy0, gy1):
            box("Details", cx_ - 0.08, cy_ - 0.08, 0.0, cx_ + 0.08, cy_ + 0.08, 2.62, dark)
    box("Details", gx0 - 0.04, gy0 + 0.6, 0.6, gx0, gy0 + 2.4, 2.1, dark)          # radiator grille
    for k in range(8):
        box("Details", gx0 - 0.08, gy0 + 0.6, 0.7 + k * 0.18, gx0 - 0.04, gy0 + 2.4, 0.74 + k * 0.18, steel, bottom=True)
    cyl("Details", gx0 + 1.2, gy1 - 0.8, 2.6, 4.6, 0.14, rust, 10)
    cyl("Details", gx0 + 1.2, gy1 - 0.8, 4.6, 4.7, 0.18, dark, 10)
    collider(gx0, gy0, 0, gx1, gy1, 2.6)
    # Junction box on the container with a "running" lamp, cable across to the wall gland.
    PY = 3.9                                                         # cable line (Blender y)
    box("Details", gx1, PY - 0.3, 1.0, gx1 + 0.18, PY + 0.3, 1.6, yel)
    box("Details", gx1 + 0.18, PY + 0.12, 1.42, gx1 + 0.2, PY + 0.22, 1.52,
        mat(None, (0.3, 1.0, 0.45), emit=(0.3, 1.0, 0.45), name="run_lamp"))
    box("Details", -X - 0.16, PY - 0.16, FLOOR + 0.35, -X, PY + 0.16, FLOOR + 0.65, dark)    # wall gland
    tube("Details", [(gx1 + 0.18, PY, 1.1), (gx1 + 0.3, PY, 0.95), (-X - 0.45, PY, 1.15),
                     (-X - 0.3, PY, FLOOR + 0.5), (-X - 0.16, PY, FLOOR + 0.5)], 0.045, rubber)

    # Caged ladder up the back wall.
    lx0, lx1 = 4.6, 5.2
    for lx in (lx0, lx1):
        box("Details", lx - 0.03, Y1 + 0.2, 0.0, lx + 0.03, Y1 + 0.26, RZ + 1.2, yel)
    for k in range(int((RZ + 1.0) / 0.3)):
        box("Details", lx0, Y1 + 0.21, 0.3 + k * 0.3, lx1, Y1 + 0.25, 0.33 + k * 0.3, yel, bottom=True)
    for k in range(int((RZ - 2.4) / 0.8) + 1):
        z = 2.4 + k * 0.8
        for a, b, c, d in ((lx0 - 0.05, Y1 + 0.25, lx0 - 0.02, Y1 + 0.95), (lx1 + 0.02, Y1 + 0.25, lx1 + 0.05, Y1 + 0.95),
                           (lx0 - 0.05, Y1 + 0.92, lx1 + 0.05, Y1 + 0.95)):
            box("Details", a, b, z, c, d, z + 0.05, yel, bottom=True)
    # Drums and a spill pallet beside the scrubbers.
    drum_m = mat("painted_metal", (0.2, 0.32, 0.5), name="drum_blue")
    drum_y = mat("painted_metal", (0.75, 0.55, 0.1), name="drum_yellow")
    for x, y, m in ((-10.0, -7.0, drum_m), (-10.65, -6.6, drum_y), (-10.1, -6.3, drum_m)):
        cyl("Details", x, y, 0.0, 0.9, 0.3, m, 14)
        cyl("Details", x, y, 0.9, 0.92, 0.24, dark, 14)
    collider(-11.0, -7.35, 0, -9.7, -6.0, 0.92)

    # --- inside -------------------------------------------------------------------
    # Charging bay against the left wall (the bot spawns here, nosed in for the night):
    # two power towers, a back panel holding the status screen (Godot draws the screen,
    # scripts/base/charging_station.gd), a header with a work light, and in front of it
    # a square standing pad with a charging pad under each foot. Power comes by cord from a wall
    # socket fed by the generator outside.
    cy = 1.5                                   # bay centre line (Blender y)
    bx = xi0 + 0.2                             # front of the back panel
    cab = mat("painted_metal", (0.30, 0.34, 0.36), name="cabinet")
    trim = mat("painted_metal", (0.12, 0.13, 0.14), name="cabinet_trim")
    box("Details", xi0, cy - 1.6, FLOOR, bx, cy + 1.6, FLOOR + 3.4, trim)               # back panel
    collider(xi0, cy - 1.6, FLOOR, bx, cy + 1.6, FLOOR + 3.4)
    for s in (-1, 1):
        t0, t1 = sorted((cy + s * 1.0, cy + s * 1.6))
        box("Details", bx, t0, FLOOR, xi0 + 0.95, t1, FLOOR + 2.9, cab)                   # power tower
        collider(bx, t0, FLOOR, xi0 + 0.95, t1, FLOOR + 2.9)
        face_y = cy + s * 1.0                                                              # inner face
        a, b = sorted((face_y, face_y - s * 0.02))
        box("Details", bx + 0.1, a, FLOOR + 0.3, xi0 + 0.85, b, FLOOR + 2.6, trim)         # inner bezel
        a, b = sorted((face_y - s * 0.02, face_y - s * 0.03))
        box("Details", xi0 + 0.55, a, FLOOR + 0.5, xi0 + 0.62, b, FLOOR + 2.4, glow)       # light strip
        # Front: breaker door with vents and a hazard plate at the bottom.
        f = xi0 + 0.95
        box("Details", f, t0 + 0.06, FLOOR + 0.9, f + 0.02, t1 - 0.06, FLOOR + 2.7, trim)
        for k in range(6):
            z = FLOOR + 1.9 + k * 0.12
            box("Details", f + 0.02, t0 + 0.12, z, f + 0.04, t1 - 0.12, z + 0.04, cab, bottom=True)
        box("Details", f, t0, FLOOR, f + 0.02, t1, FLOOR + 0.3, chev)
        box("Details", f + 0.02, t0 + 0.2, FLOOR + 1.3, f + 0.05, t0 + 0.34, FLOOR + 1.6,
            mat(None, (1.0, 0.75, 0.2), emit=(1.0, 0.6, 0.1), name="indicator_amber"))
        # Heavy cables from the tower top into the wall conduit.
        for k, dz in enumerate((0.0, 0.14)):
            yy = cy + s * (1.3 + 0.12 * k)
            box("Details", xi0, yy - 0.05, FLOOR + 2.9, xi0 + 0.1, yy + 0.05, RZ - 1.4, galv)
    # Header over the bay with a downlight.
    box("Details", xi0, cy - 1.6, FLOOR + 2.9, xi0 + 1.5, cy + 1.6, FLOOR + 3.4, cab, bottom=True)
    box("Details", xi0 + 1.5, cy - 1.6, FLOOR + 2.9, xi0 + 1.52, cy + 1.6, FLOOR + 3.4, chev)
    lamp_face("Details", xi0 + 0.5, cy - 0.8, xi0 + 1.4, cy + 0.8, FLOOR + 2.895)
    collider(xi0, cy - 1.6, FLOOR + 2.9, xi0 + 1.5, cy + 1.6, FLOOR + 3.4)
    # Screen bezel on the back panel (the screen itself is drawn by Godot).
    box("Details", bx, cy - 0.85, FLOOR + 1.75, bx + 0.08, cy + 0.85, FLOOR + 2.75, trim)
    box("Details", bx + 0.08, cy - 0.85, FLOOR + 1.68, bx + 0.12, cy + 0.85, FLOOR + 1.75, yel, bottom=True)
    # Wall socket (fed through the wall from the generator outside) and the bay's power
    # cord: out of the tower side, along the floor in a loose loop, up into the socket.
    box("Details", xi0, PY - 0.22, FLOOR + 0.3, xi0 + 0.14, PY + 0.22, FLOOR + 0.75, yel)
    box("Details", xi0 + 0.14, PY - 0.12, FLOOR + 0.38, xi0 + 0.26, PY + 0.12, FLOOR + 0.6, trim)      # plug
    tube("Details", [(xi0 + 0.6, cy + 1.6, FLOOR + 0.35), (xi0 + 0.65, cy + 1.85, FLOOR + 0.06),
                     (xi0 + 1.05, cy + 2.2, FLOOR + 0.06), (xi0 + 0.85, cy + 2.75, FLOOR + 0.06),
                     (xi0 + 0.45, cy + 2.65, FLOOR + 0.06), (xi0 + 0.36, PY, FLOOR + 0.2),
                     (xi0 + 0.26, PY, FLOOR + 0.49)], 0.04, rubber)
    # Standing pad: a free-standing square plate in front of the station (not joined to
    # it), hazard border, and a charging pad under each foot.
    rx, R = xi0 + 2.1, 0.8                     # pad centre (the bot stands here), half size
    box("Details", rx - R, cy - R, FLOOR, rx + R, cy + R, FLOOR + 0.03, steel, sides={"top": tread})
    for q in ((rx - R, cy - R, rx + R, cy - R + 0.1), (rx - R, cy + R - 0.1, rx + R, cy + R),
              (rx - R, cy - R + 0.1, rx - R + 0.1, cy + R - 0.1), (rx + R - 0.1, cy - R + 0.1, rx + R, cy + R - 0.1)):
        box("Details", q[0], q[1], FLOOR + 0.03, q[2], q[3], FLOOR + 0.035, chev)
    for s in (-1, 1):
        # Charging pad under each foot: dark plate, glowing rim, three contact bars.
        px0, px1 = rx - 0.25, rx + 0.25
        a, b = sorted((cy + s * 0.05, cy + s * 0.31))
        box("Details", px0, a, FLOOR + 0.03, px1, b, FLOOR + 0.045, trim)
        for q in ((px0, a, px0 + 0.025, b), (px1 - 0.025, a, px1, b),
                  (px0, a, px1, a + 0.025), (px0, b - 0.025, px1, b)):
            box("Details", q[0], q[1], FLOOR + 0.045, q[2], q[3], FLOOR + 0.05, glow)
        for k in range(3):
            x = px0 + 0.1 + k * 0.13
            box("Details", x, a + 0.05, FLOOR + 0.045, x + 0.05, b - 0.05, FLOOR + 0.052, galv)

    # Inside door control box next to the opening (lit in Godot).
    box("Details", -4.9, yi0, FLOOR + 0.9, -4.3, yi0 + 0.18, FLOOR + 1.7, yel)
    box("Details", -4.6, yi0, FLOOR + 1.7, -4.55, yi0 + 0.08, RZ - 1.4, galv)                 # conduit up
    # Decon spray bar over the doorway inside (Godot vents mist from it on sealing).
    pipe_x("Details", yi0 + 0.25, DH + 0.15, -DW, DW, 0.06, galv)
    for k in range(9):
        x = -DW + 0.4 + k * (2 * DW - 0.8) / 8
        box("Details", x - 0.03, yi0 + 0.22, DH + 0.02, x + 0.03, yi0 + 0.28, DH + 0.1, dark)

    # Workbench with the upgrade terminal on the right wall, pegboard, lockers.
    bx0, bx1, by0, by1 = xi1 - 0.85, xi1, -2.2, 1.0
    box("Details", bx0, by0, FLOOR + 0.88, bx1, by1, FLOOR + 0.95, mat("painted_metal", (0.55, 0.52, 0.48), name="bench_top"),
        bottom=True)
    for lx in (bx0 + 0.05, bx1 - 0.1):
        for ly in (by0 + 0.05, by1 - 0.1):
            box("Details", lx, ly, FLOOR, lx + 0.05, ly + 0.05, FLOOR + 0.88, dark)
    box("Details", bx0 + 0.05, by0 + 0.05, FLOOR + 0.3, bx1 - 0.05, by1 - 0.05, FLOOR + 0.33, dark)
    collider(bx0, by0, FLOOR, bx1, by1, FLOOR + 0.95)
    box("Details", bx1 - 0.45, -0.6, FLOOR + 0.95, bx1 - 0.05, 0.4, FLOOR + 1.7, dark, sides={"-x": screen})
    box("Details", xi1 - 0.03, by0, FLOOR + 1.2, xi1, by1, FLOOR + 2.4,
        mat("painted_metal", (0.42, 0.36, 0.28), name="pegboard"))
    for k in range(7):
        ty = by0 + 0.3 + k * 0.4
        box("Details", xi1 - 0.08, ty - 0.03, FLOOR + 1.5 + (k % 3) * 0.25, xi1 - 0.03, ty + 0.03,
            FLOOR + 1.8 + (k % 3) * 0.25, rust if k % 2 else galv)
    box("Details", bx0 + 0.15, -1.9, FLOOR + 0.95, bx0 + 0.5, -1.6, FLOOR + 1.1, mat("painted_metal", (0.7, 0.15, 0.1), name="toolbox"))
    for i in range(4):
        ly = by1 + 0.3 + i * 0.62
        box("Details", xi1 - 0.6, ly, FLOOR, xi1, ly + 0.6, FLOOR + 2.0, mat("painted_metal", (0.3, 0.38, 0.34), name="locker"))
        box("Details", xi1 - 0.61, ly + 0.08, FLOOR + 1.6, xi1 - 0.6, ly + 0.52, FLOOR + 1.75, dark)
    collider(xi1 - 0.6, by1 + 0.3, FLOOR, xi1, by1 + 2.8, FLOOR + 2.0)
    # Pallet racking with crates in the back right corner.
    rx0, rx1, ry0, ry1 = 4.2, xi1, yi1 - 1.1, yi1
    for x in (rx0, (rx0 + rx1) / 2, rx1 - 0.08):
        for y in (ry0, ry1 - 0.08):
            box("Details", x, y, FLOOR, x + 0.08, y + 0.08, FLOOR + 4.2, mat("painted_metal", (0.15, 0.3, 0.55), name="rack_blue"))
    for z in (0.15, 1.5, 2.85, 4.1):
        box("Details", rx0, ry0, FLOOR + z, rx1, ry0 + 0.1, FLOOR + z + 0.12, mat("painted_metal", (0.9, 0.45, 0.1), name="rack_beam"))
        box("Details", rx0, ry1 - 0.1, FLOOR + z, rx1, ry1, FLOOR + z + 0.12, mat("painted_metal", (0.9, 0.45, 0.1), name="rack_beam"))
    import random
    r = random.Random(7)
    for z in (0.27, 1.62, 2.97):
        x = rx0 + 0.15
        while x < rx1 - 0.9:
            w = r.uniform(0.6, 1.1)
            h = r.uniform(0.4, 0.9)
            m = r.choice([mat("painted_metal", (0.3, 0.38, 0.3), name="crate_green"), galv, drum_m])
            box("Details", x, ry0 + 0.1, FLOOR + z, x + w, ry1 - 0.1, FLOOR + z + h, m)
            x += w + 0.15
    collider(rx0, ry0, FLOOR, rx1, ry1, FLOOR + 4.3)
    # Scrap bins by the left wall (sorted salvage).
    for i, by in enumerate((-5.6, -3.7)):
        m = mat("painted_metal", (0.85, 0.55, 0.1), name="bin_orange") if i == 0 else mat("painted_metal", (0.25, 0.45, 0.3), name="bin_green")
        box("Details", xi0, by - 0.85, FLOOR, xi0 + 1.3, by + 0.85, FLOOR + 1.1, m)
        box("Details", xi0 + 0.05, by - 0.8, FLOOR + 1.1, xi0 + 1.25, by + 0.8, FLOOR + 1.12, M("dark"))
        collider(xi0, by - 0.85, FLOOR, xi0 + 1.3, by + 0.85, FLOOR + 1.1)
    # Fire extinguisher and first-aid box by the door.
    cyl("Details", 4.3, yi0 + 0.15, FLOOR + 0.5, FLOOR + 1.1, 0.09, mat("painted_metal", (0.75, 0.1, 0.08), name="extinguisher"), 10)
    box("Details", 4.0, yi0, FLOOR + 1.3, 4.6, yi0 + 0.04, FLOOR + 1.9, mat("painted_metal", (0.75, 0.1, 0.08), name="extinguisher"))

    # Overhead crane: runway beams along the side walls, bridge girder, hoist.
    CZ = RZ - 1.9
    for s in (-1, 1):
        beam_y("Details", s * (xi1 - 0.35), CZ, yi0 + 0.3, yi1 - 0.3, 0.22, 0.4, steel)
        for y in (-5.25, -1.75, 1.75, 5.25):
            a, b = sorted((s * (xi1 - 0.45), s * xi1))
            box("Details", a, y - 0.1, CZ - 0.7, b, y + 0.1, CZ - 0.2, steel, bottom=True)     # wall bracket
    beam_x("Details", 2.5, CZ + 0.45, -xi1 + 0.2, xi1 - 0.2, 0.35, 0.5, yel)
    box("Details", 0.6, 2.25, CZ - 0.15, 1.3, 2.75, CZ + 0.2, dark)                    # hoist
    for k in range(12):
        z = CZ - 0.2 - k * 0.15
        box("Details", 0.93, 2.47, z - 0.12, 0.97, 2.53, z, galv)
    box("Details", 0.85, 2.4, CZ - 2.1, 1.05, 2.6, CZ - 1.9, yel)                     # hook block

    # Ventilation duct along the ceiling from the roof units.
    pipe_y("Details", -5.2, RZ - 0.95, yi0 + 1.0, yi1 - 0.2, 0.42, galv, 14)
    for y in (-4.5, -1.0, 2.5):
        box("Details", -5.55, y - 0.25, RZ - 1.5, -4.85, y + 0.25, RZ - 1.35, dark)
    # High-bay lights hanging from the trusses (Godot adds the light).
    for x in (-4.0, 0.0, 4.0):
        for y in (-3.5, 3.5):
            cyl("Details", x, y, RZ - 2.1, RZ - 1.9, 0.4, dark, 14)
            cyl("Details", x, y, RZ - 2.11, RZ - 2.1, 0.33, M("light"), 14)
            box("Details", x - 0.01, y - 0.01, RZ - 1.9, x + 0.01, y + 0.01, RZ - 1.3, dark)
    # Pipework along the back wall.
    pipe_x("Details", yi1 - 0.15, FLOOR + 4.2, xi0, 3.8, 0.08, rust)
    pipe_x("Details", yi1 - 0.15, FLOOR + 4.45, xi0, 3.8, 0.05, galv)
    return {"label": "Home base (level 1)", "prop": True}
