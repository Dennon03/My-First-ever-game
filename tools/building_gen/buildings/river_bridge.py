"""Old steel truss road bridge over the toxic river, between the city and the home base.

The length runs along Y (front = -Y, like the buildings). Origin = centre of the deck
at road level, so Godot places it at deck height over the river. 34 m long, 6.8 m road,
two concrete piers in the channel, buried abutments and short approach ramps at both ends.
"""
from kit import *

L = 17.0          # half length
HW = 3.4          # half width of the road
PANEL = 3.4       # truss panel length
TOP = 3.7         # height of the top chord


def bar(y0, z0, y1, z1, x0, x1, m, t=0.18):
    """Straight steel bar in the (y, z) plane between two points, t thick vertically."""
    extrude("Truss", [(y0, z0), (y1, z1), (y1, z1 + t), (y0, z0 + t)], "x", x0, x1, m)


def build():
    steel = mat("painted_metal", (0.42, 0.26, 0.17))       # rust over old green paint
    steel_dark = mat("painted_metal", (0.30, 0.20, 0.14))
    road = mat("concrete_plain", (0.42, 0.41, 0.40))
    conc = M("concrete_plain")

    # Deck, curbs and the steel girders under its edges.
    box("Walls", -HW, -L, -0.7, HW, L, 0.0, conc, sides={"top": road})
    collider(-HW, -L, -0.7, HW, L, 0.0)
    for s in (-1, 1):
        a, b = sorted((s * (HW - 0.4), s * HW))
        box("Walls", a, -L, 0.0, b, L, 0.18, conc)
        collider(a, -L, 0.0, b, L, 0.18)
        g0, g1 = sorted((s * HW, s * (HW + 0.25)))
        box("Truss", g0, -L, -1.3, g1, L, 0.25, steel_dark)

    # A truss on each side: bottom chord, top chord, posts, diagonals and end posts.
    ends = L - PANEL
    n = int(round(2 * ends / PANEL))
    for s in (-1, 1):
        x0, x1 = sorted((s * (HW + 0.02), s * (HW + 0.24)))
        box("Truss", x0, -L, 0.18, x1, L, 0.42, steel)                           # bottom chord
        box("Truss", x0, -ends, TOP, x1, ends, TOP + 0.26, steel, bottom=True)   # top chord
        box("Truss", x0, -L, 0.95, x1, L, 1.05, steel_dark, bottom=True)          # guard rail
        for i in range(n + 1):
            y = -ends + i * PANEL
            box("Truss", x0, y - 0.1, 0.42, x1, y + 0.1, TOP, steel)
        bar(-L, 0.3, -ends, TOP, x0, x1, steel, 0.26)                            # end posts
        bar(ends, TOP, L, 0.3, x0, x1, steel, 0.26)
        for i in range(n):
            ya, yb = -ends + i * PANEL, -ends + (i + 1) * PANEL
            if i == 2 and s == 1:
                continue                                                         # one bar rusted away
            if ya + yb < 0:
                bar(ya, TOP - 0.1, yb, 0.42, x0 + 0.05, x1 - 0.05, steel_dark, 0.14)
            else:
                bar(ya, 0.42, yb, TOP - 0.1, x0 + 0.05, x1 - 0.05, steel_dark, 0.14)
        # Rails keep the bot on the deck.
        collider(x0, -L, 0.0, x1, L, 1.4)
    # Cross braces between the two top chords.
    for i in range(n + 1):
        y = -ends + i * PANEL
        box("Truss", -HW - 0.02, y - 0.08, TOP + 0.05, HW + 0.02, y + 0.08, TOP + 0.22, steel_dark, bottom=True)

    # Steel plates bolted over holes in the road.
    plate = mat("painted_metal", (0.32, 0.30, 0.28))
    for x, y, w, d in ((-1.2, -6.0, 1.6, 1.2), (1.4, 3.5, 1.2, 1.8), (-0.4, 11.0, 2.0, 1.0)):
        box("Details", x - w / 2, y - d / 2, 0.0, x + w / 2, y + d / 2, 0.025, plate)

    # Approach ramps: the road dips 1.2 m over 4.5 m past each end, so the bot rolls on and
    # off smoothly whatever the terrain does there (buried where the ground is higher).
    for s in (-1, 1):
        y_end, y_out = s * L, s * (L + 4.5)
        ramp(-HW, HW, y_end, y_out, 0.0, -1.2, thick=0.6, m=road)

    # Two piers in the channel and the abutments at both ends.
    for py in (-5.6, 5.6):
        box("Walls", -HW - 0.2, py - 0.6, -1.4, HW + 0.2, py + 0.6, -0.7, conc, bottom=True)
        for px in (-2.2, 2.2):
            cyl("Walls", px, py, -9.0, -1.4, 0.55, conc, 14)
        collider(-HW - 0.2, py - 0.6, -9.0, HW + 0.2, py + 0.6, -0.7)
    for s in (-1, 1):
        a, b = sorted((s * (L - 2.5), s * (L + 0.5)))
        box("Walls", -HW - 0.6, a, -6.0, HW + 0.6, b, -0.7, conc)
        collider(-HW - 0.6, a, -6.0, HW + 0.6, b, -0.7)
    return {"label": "River bridge", "prop": True}
