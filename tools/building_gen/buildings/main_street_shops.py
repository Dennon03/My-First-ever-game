"""Main Street row: seven old two- and three-storey shop buildings side by side, each
with its own facade, storefront, awning, cornice and sign; apartments or offices above."""
from kit import *

# (width, floors, upper facade texture, cornice/trim tint, sign, awning)
SHOPS = [
    (12, 2, "brick_red_win", (0.85, 0.82, 0.75), "bakery", "awning_red"),
    (10, 3, "brick_tan_win", (0.35, 0.3, 0.28), "cafe", "awning_green"),
    (11, 2, "stucco_win", (0.55, 0.35, 0.25), "flowers", "awning_green"),
    (13, 3, "brick_brown_win", (0.85, 0.82, 0.75), "jewelry", None),
    (10, 2, "brick_red_win", (0.3, 0.35, 0.4), "shoes", "awning_tan"),
    (12, 3, "stucco_white_win", (0.4, 0.45, 0.5), "tailor", "awning_blue"),
    (12, 2, "brick_tan_win", (0.55, 0.2, 0.15), "books", "awning_red"),
]


def build():
    D, G, F = 14, 4.2, 3.5        # depth, ground floor height, upper floor height
    W = sum(s[0] for s in SHOPS)
    x = -W / 2
    y0, y1 = -D / 2, D / 2
    for i, (w, floors, tex, trim, name, awn) in enumerate(SHOPS):
        a, b = x, x + w
        top = G + (floors - 1) * F
        trim_m = mat("painted_metal", trim)
        upper = mat(tex)
        plain = mat(tex.replace("_win", "") if not tex.startswith("stucco") else "stucco_beige")
        # Ground floor: storefront between brick piers; upper floors with windows.
        box("Walls", a, y0, -1, b, y1, G, plain, None, sides={"top": None, "-y": None})
        box("Details", a + 0.6, y0 - 0.02, 0.5, b - 0.6, y0 + 0.1, G - 0.5, trim_m, sides={"-y": M("storefront")})
        box("Details", a + 0.6, y0 - 0.06, 0, b - 0.6, y0 + 0.1, 0.5, trim_m)
        box("Walls", a, y0 + 0.1, -1, a + 0.6, y0 + 0.11, G, plain)  # pier faces
        box("Walls", a, y0, -1, a + 0.6, y0 + 0.1, G, plain, sides={"top": None})
        box("Walls", b - 0.6, y0, -1, b, y0 + 0.1, G, plain, sides={"top": None})
        box("Walls", a + 0.6, y0, G - 0.5, b - 0.6, y0 + 0.1, G, trim_m, sides={"top": None})
        box("Walls", a, y0, G, b, y1, top, upper, M("roof"), fit_from=G)
        collider(a, y0, -1, b, y1, top)
        # Sign band, awning, cornice and parapet; heights vary so the row reads as separate buildings.
        sign(name, (a + b) / 2, y0, G - 0.25 + 0.0, w=min(w * 0.55, 5.5), h=0.7, depth=0.12)
        if awn:
            awning(a + 0.8, b - 0.8, y0, G - 0.65, 1.5, 0.6, mat(awn))
        ph = 0.9 + (i % 3) * 0.45
        box("Walls", a, y0, top, b, y0 + 0.35, top + ph, plain, trim_m)
        box("Walls", a, y1 - 0.3, top, b, y1, top + 0.8, plain, trim_m)
        cornice(a, y0, b, y0 + 0.35, top + ph - 0.45, 0.35, 0.45, trim_m)
        band(a, y0, b, y0 + 0.2, G, 0.25, 0.1, trim_m)
        hvac((a + b) / 2, y1 - 4, top, 1.8, 1.2, 1.0)
        door((a + b) / 2, y1, 1.1, 2.3, "+y")
        x = b
    # Sidewalk with street trees' planters and lamps along the front.
    box("Details", -W / 2, y0 - 4, -0.4, W / 2, y0, 0.15, M("concrete_plain"))
    collider(-W / 2, y0 - 4, -0.4, W / 2, y0, 0.15)
    for px in range(int(-W / 2) + 6, int(W / 2), 12):
        box("Details", px - 0.8, y0 - 3.4, 0.15, px + 0.8, y0 - 1.8, 0.6, M("concrete"))
        cyl("Details", px + 3, y0 - 3.4, 0.15, 4.2, 0.08, M("metal_dark"), 8)
        cyl("Details", px + 3, y0 - 3.4, 4.2, 4.7, 0.25, M("light"), 8)
    return {"label": "Main street shops"}
