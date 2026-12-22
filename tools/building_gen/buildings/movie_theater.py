"""Plains Cinema: a windowless auditorium box with a glazed lobby across the front, a
projecting marquee with letter boards, and a tall vertical blade sign."""
from kit import *


def build():
    W, D, H = 40, 34, 12.0
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    brown, stucco = mat("brick_brown"), mat("stucco_sage")
    mass(x0, y0 + 6, x1, y1, H, brown)
    parapet(x0, y0 + 6, x1, y1, H, 0.8, 0.3, brown, M("concrete_plain"))
    roof_units(x0, y0 + 6, x1, y1, H, 4, seed=131)
    # Lobby: lower glazed block across the front.
    mass(x0, y0, x1, y0 + 6, 7.5, stucco, sides={"-y": None})
    box("Walls", x0, y0, -1, -12, y0 + 0.3, 7.5, stucco)
    box("Walls", 12, y0, -1, x1, y0 + 0.3, 7.5, stucco)
    box("Walls", -12, y0, -1, 12, y0 + 0.3, 7.5, M("metal_dark"), sides={"-y": M("glass_curtain")}, fit_from=0)
    cornice(x0, y0, x1, y0 + 6, 7.5, 0.3, 0.5, mat("painted_metal", (0.6, 0.15, 0.15)))
    for x in (-6, 0, 6):
        door(x, y0, 2.4, 2.8)
    # Marquee: deep canopy with letter boards on its three faces and bulb strips.
    mz = 4.2
    box("Details", -13, y0 - 5, mz, 13, y0, mz + 2.0, mat("painted_metal", (0.6, 0.15, 0.15)), M("roof"), bottom=True)
    collider(-13, y0 - 5, mz, 13, y0, mz + 2.0)
    sign("marquee", 0, y0 - 5, mz + 1.0, w=24, h=1.6, depth=0.06)
    for x in (-13, 13):
        s = -1 if x < 0 else 1
        sign("marquee", x, y0 - 2.5, mz + 1.0, w=4.6, h=1.6, facing="-x" if x < 0 else "+x", depth=0.06)
    for y in (y0 - 5.02,):
        box("Details", -13, y - 0.05, mz - 0.12, 13, y, mz, M("light"))
    sign("cinema", 0, y0 - 0.02, mz + 3.4 + 0.2, w=12, h=1.4, depth=0.1)
    # Vertical blade sign at the corner.
    bx = x1 - 2
    box("Signs", bx - 0.3, y0 - 1.6, 7.5, bx + 0.3, y0 + 0.4, 18.5, mat("painted_metal", (0.12, 0.12, 0.14)),
        sides={"-x": sign_mat("cinema"), "+x": sign_mat("cinema")}, bottom=True)
    collider(bx - 0.3, y0 - 1.6, 7.5, bx + 0.3, y0 + 0.4, 18.5)
    for x in (-12, 12):
        door(x, y1, 1.6, 2.4, "+y")
    return {"label": "Movie theater"}
