"""Junk: a cardboard box with its flaps open. Origin = centre on the floor."""
from _salvage import *


def build():
    c = mat("cardboard")
    inside = mat("cardboard", (0.55, 0.5, 0.45), name="cardboard_in")
    X, Y, H = 0.25, 0.2, 0.36
    box("Details", -X, -Y, 0.0, X, Y, H, c, sides={"top": None}, bottom=True)
    for q in ([(-X, -Y, 0.01), (X, -Y, 0.01), (X, Y, 0.01), (-X, Y, 0.01)],):
        face("Details", q, inside)
    # Inner walls so the open top shows the inside.
    e = 0.004
    face("Details", [(-X + e, -Y + e, 0.01), (X - e, -Y + e, 0.01), (X - e, -Y + e, H), (-X + e, -Y + e, H)][::-1], inside)
    face("Details", [(-X + e, Y - e, 0.01), (X - e, Y - e, 0.01), (X - e, Y - e, H), (-X + e, Y - e, H)], inside)
    face("Details", [(-X + e, -Y + e, 0.01), (-X + e, Y - e, 0.01), (-X + e, Y - e, H), (-X + e, -Y + e, H)], inside)
    face("Details", [(X - e, -Y + e, 0.01), (X - e, Y - e, 0.01), (X - e, Y - e, H), (X - e, -Y + e, H)][::-1], inside)
    # Flaps, folded out at different angles (both sides drawn).
    for q in ([(-X, -Y, H), (X, -Y, H), (X, -Y - 0.15, H + 0.12), (-X, -Y - 0.17, H + 0.1)],
              [(X, Y, H), (-X, Y, H), (-X, Y + 0.19, H + 0.04), (X, Y + 0.18, H + 0.06)],
              [(-X, Y, H), (-X, -Y, H), (-X - 0.1, -Y, H + 0.2), (-X - 0.12, Y, H + 0.18)],
              [(X, -Y, H), (X, Y, H), (X + 0.2, Y, H - 0.05), (X + 0.2, -Y, H - 0.06)]):
        face("Details", q, c)
        face("Details", q[::-1], inside)
    return {"label": "Junk: cardboard box", "prop": True}
