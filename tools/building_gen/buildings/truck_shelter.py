"""A run-down lean-to of rusty corrugated tin beside the depot's apron, only ever meant to
keep the rain off the equipment: a concrete slab and a tin roof on steel posts, nothing
else. Two bays: the truck's (centred on the origin) and the trailer's to its right (+x),
open on every side. One sheet has lifted at the edge and a purlin sags.
Placed by worlds/colorado/home_base.tscn; the truck and trailer park on it facing out (-y).
Origin = centre of the truck bay on the ground; the front faces -y."""
from _salvage import *
from _interior import obox

XL, XM, XR = -2.7, 2.7, 6.1   # left side, the post between the bays, right side
Y = 3.0                       # half depth
ZF, ZB = 3.8, 3.35            # eaves height at the front and the back


def zr(y):
    return ZF + (ZB - ZF) * (y + Y) / (2 * Y)


def build():
    m = mats()
    tin = mat("metal_siding", (0.75, 0.62, 0.5), rough=0.8, name="tin_rusty")
    tin2 = mat("metal_siding", (0.62, 0.64, 0.62), rough=0.7, name="tin_galv")
    tin3 = mat("metal_siding", (0.6, 0.42, 0.3), rough=0.85, name="tin_rotten")
    post = mat("painted_metal", (0.3, 0.28, 0.25), rough=0.8, name="shelter_post")

    # Concrete slab.
    box("Details", XL - 0.2, -Y - 0.3, -0.3, XR + 0.2, Y + 0.1, 0.04, M("concrete_plain"), bottom=True)
    collider(XL - 0.2, -Y - 0.3, -0.3, XR + 0.2, Y + 0.1, 0.04)

    # Posts (square steel tube) and beams. Each bay is clear front and back.
    for x in (XL, XM, XR):
        for y in (-Y, Y):
            box("Details", x - 0.06, y - 0.06, 0.04, x + 0.06, y + 0.06, zr(y), post)
            collider(x - 0.07, y - 0.07, 0, x + 0.07, y + 0.07, zr(y))
    for y in (-Y, Y):
        box("Details", XL - 0.1, y - 0.07, zr(y) - 0.18, XR + 0.1, y + 0.07, zr(y), post, bottom=True)
    for x in (XL, XM, XR):
        prof = [(-Y, ZF - 0.16), (Y, ZB - 0.16), (Y, ZB), (-Y, ZF)]
        extrude("Details", prof, "x", x - 0.05, x + 0.05, post)
    # Purlins across (one sagging over the trailer bay), then the tin sheets.
    for i in range(5):
        y = -Y + i * (2 * Y) / 4
        if i == 2:
            box("Details", XL - 0.1, y - 0.04, zr(y), XM, y + 0.04, zr(y) + 0.08, post, bottom=True)
            obox("Details", ((XM + XR) / 2, y, zr(y) - 0.05), (XR - XM + 0.2, 0.08, 0.08), post, 0, 0, 3)
            continue
        box("Details", XL - 0.1, y - 0.04, zr(y), XR + 0.1, y + 0.04, zr(y) + 0.08, post, bottom=True)
    n = 10
    w = (XR - XL + 0.6) / n
    for i in range(n):
        x0 = XL - 0.3 + i * w
        lift = 0.14 if i == n - 1 else (0.06 if i == 3 else 0.0)
        mm = (tin, tin2, tin, tin3)[i % 4]
        y0, y1 = -Y - 0.4, Y + 0.3
        z0, z1 = zr(y0) + 0.09, zr(y1) + 0.09
        top = [(x0, y0, z0 + lift), (x0 + w + 0.04, y0, z0 + lift * 0.6), (x0 + w + 0.04, y1, z1), (x0, y1, z1)]
        face("Details", top, mm)
        face("Details", top[::-1], mm)
        face(None, top, None)
    # The roof is solid from the beams up (in slices following its slope), so a bot jumping
    # off the truck bumps its head instead of ending up inside it.
    k = 6
    for i in range(k):
        y0 = -Y - 0.4 + i * (2 * Y + 0.7) / k
        y1 = y0 + (2 * Y + 0.7) / k
        collider(XL - 0.3, y0, zr(min(y1, Y)) - 0.18, XR + 0.3, y1, zr(max(y0, -Y)) + 0.25)
    return {"label": "Truck shelter", "prop": True}
