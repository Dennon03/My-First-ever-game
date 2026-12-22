"""Strip mall of six local stores under one roof: storefronts, awnings, raised fascia
with a sign per tenant, service doors at the back."""
from kit import *

TENANTS = [("pizza", "awning_red"), ("nails", "awning_tan"), ("laundry", "awning_blue"),
           ("pawn", None), ("donuts", "awning_red"), ("tacos", "awning_green")]


def build():
    bay = 11.0
    W, D, H = bay * len(TENANTS), 16.0, 5.0
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    wall, fascia = mat("stucco_white"), mat("stucco_beige")
    mass(x0, y0, x1, y1, H, mat("brick_tan"), sides={"-y": wall})
    parapet(x0, y0, x1, y1, H, 0.6, 0.25, wall)
    roof_units(x0, y0, x1, y1, H, 6, seed=21)
    # Fascia band across the front, a step taller over every other store.
    for i, (name, awn) in enumerate(TENANTS):
        a, b = x0 + i * bay, x0 + (i + 1) * bay
        top = 7.2 if i % 2 == 0 else 6.6
        box("Walls", a, y0 - 0.6, 3.9, b, y0 + 0.3, top, fascia, M("metal_dark"), bottom=True)
        collider(a, y0 - 0.6, 3.9, b, y0 + 0.3, top)
        sign(name, (a + b) / 2, y0 - 0.6, (3.9 + top) / 2, w=bay * 0.62, h=min(1.2, top - 4.4))
        box("Details", a + 0.4, y0 - 0.12, 0, b - 0.4, y0, 3.8, M("metal_dark"), sides={"-y": M("storefront")})
        if awn:
            awning(a + 0.8, b - 0.8, y0 - 0.6, 3.8, 1.4, 0.5, mat(awn))
        box("Details", b - 0.2, y0 - 0.7, 0, b + 0.2, y1, H + 0.6 if i < len(TENANTS) - 1 else 0.01, mat("brick_tan"))
        door(a + bay / 2, y1, 1.1, 2.3, "+y")
        box("Details", a + 1.5, y1, 2.6, a + 2.3, y1 + 0.5, 3.0, M("metal"))          # rear vent
    # Sidewalk in front.
    box("Details", x0, y0 - 3.5, -0.4, x1, y0, 0.15, M("concrete_plain"))
    collider(x0, y0 - 3.5, -0.4, x1, y0, 0.15)
    return {"label": "Strip mall"}
