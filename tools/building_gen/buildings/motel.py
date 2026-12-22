"""Mile High Motel: two storeys of rooms opening onto an outdoor walkway, stairs at both
ends, office at the west end and a tall roadside sign."""
from kit import *


def build():
    W, D, F = 60, 10, 3.0
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    stucco = mat("stucco_win")
    mass(x0, y0, x1, y1, 2 * F, mat("stucco_beige"), sides={"+y": stucco})
    gable(x0, x1, y0, y1, 2 * F, 2.2, M("shingles"), mat("stucco_beige"))
    # Rooms: door + window per room on both floors.
    rooms = 14
    for f in range(2):
        z = f * F + (0.15 if f == 0 else 0.3)
        for i in range(rooms):
            cx = x0 + 2.4 + i * (W - 4.8) / (rooms - 1)
            box("Details", cx - 0.5, y0 - 0.08, z, cx + 0.5, y0, z + 2.2, mat("painted_metal", (0.55, 0.2, 0.15)))
            box("Details", cx + 0.9, y0 - 0.06, z + 0.9, cx + 2.0, y0, z + 2.0, M("metal_white"), sides={"-y": M("glass")})
    # Upper walkway with railing, roof overhang above, posts.
    wx0, wx1 = x0 - 1.6, x1 + 1.6
    box("Details", wx0, y0 - 2.2, F, wx1, y0, F + 0.3, M("concrete_plain"), bottom=True)
    collider(wx0, y0 - 2.2, F, wx1, y0, F + 0.3)
    railing(wx0, y0 - 2.15, wx1, y0 - 2.15, F + 0.3)
    for x in range(int(x0), int(x1) + 1, 5):
        box("Details", x - 0.12, y0 - 2.2, 0, x + 0.12, y0 - 1.96, 2 * F, M("metal_white"))
    box("Details", x0, y0 - 2.4, 2 * F - 0.1, x1, y0, 2 * F + 0.1, M("metal_white"), bottom=True)
    # Stairs along both ends, climbing toward the front onto the walkway.
    for sx in (x0 - 1.5, x1 + 0.1):
        ramp(sx, sx + 1.4, y1 + 3, y0, 0.0, F + 0.3, 0.25, M("concrete_plain"))
    # Office at the west end.
    mass(x0 - 10, y0 - 2, x0 - 1.6, y1, 3.6, mat("stucco_beige"))
    box("Details", x0 - 9.5, y0 - 2.12, 0, x0 - 2.5, y0 - 2, 3.0, M("metal_dark"), sides={"-y": M("storefront")})
    box("Walls", x0 - 10.3, y0 - 2.3, 3.6, x0 - 1.3, y1 + 0.3, 4.2, mat("painted_metal", (0.55, 0.2, 0.15)), M("roof"), bottom=True)
    sign("vacancy", x0 - 6, y0 - 2.3, 2.9, w=3.2, h=0.6)
    # Roadside sign on two poles.
    px = x0 - 6
    py = y0 - 12
    for dx in (-2.5, 2.5):
        box("Details", px + dx - 0.2, py - 0.2, -0.5, px + dx + 0.2, py + 0.2, 7.2, M("metal_dark"))
        collider(px + dx - 0.2, py - 0.2, 0, px + dx + 0.2, py + 0.2, 7.2)
    box("Signs", px - 6.5, py - 0.3, 7.2, px + 6.5, py + 0.3, 9.4, mat("painted_metal", (0.7, 0.2, 0.15)),
        sides={"-y": sign_mat("mile_high_motel"), "+y": sign_mat("mile_high_motel")}, bottom=True)
    sign("vacancy", px, py - 0.3, 6.5, w=4, h=0.8)
    # Ice and vending machines under the stairs.
    box("Details", x1 + 2, y0 + 1, 0, x1 + 3, y0 + 2, 1.9, mat("painted_metal", (0.15, 0.35, 0.7)))
    return {"label": "Motel"}
