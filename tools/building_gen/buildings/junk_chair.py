"""Junk: a folding metal chair. Origin = centre on the floor, seat front facing -Y."""
from _salvage import *


def build():
    frame = mat("painted_metal", (0.32, 0.3, 0.27), name="chair_frame")
    seat = mat("painted_metal", (0.55, 0.42, 0.3), name="chair_seat")
    # Legs: front pair and back pair, slightly splayed.
    for s in (-1, 1):
        tube("Details", [(s * 0.2, -0.22, 0.0), (s * 0.19, 0.12, 0.85)], 0.012, frame, 6)    # back leg / upright
        tube("Details", [(s * 0.2, 0.18, 0.0), (s * 0.19, -0.18, 0.45)], 0.012, frame, 6)    # front leg
    box("Details", -0.21, -0.2, 0.44, 0.21, 0.18, 0.47, seat, bottom=True)
    # Backrest panel between the uprights.
    face("Details", [(-0.19, 0.07, 0.62), (0.19, 0.07, 0.62), (0.19, 0.11, 0.82), (-0.19, 0.11, 0.82)], seat)
    face("Details", [(-0.19, 0.07, 0.62), (0.19, 0.07, 0.62), (0.19, 0.11, 0.82), (-0.19, 0.11, 0.82)][::-1], frame)
    tube("Details", [(-0.2, 0.0, 0.12), (0.2, 0.0, 0.12)], 0.01, frame, 6)
    return {"label": "Junk: folding chair", "prop": True}
