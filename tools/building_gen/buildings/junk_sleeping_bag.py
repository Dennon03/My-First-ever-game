"""Junk: a rolled-up sleeping bag with two ties. Origin = centre on the floor."""
from _salvage import *


def build():
    bag = mat("mattress", (0.35, 0.45, 0.3), name="sleeping_bag")
    tie = mat(None, (0.1, 0.1, 0.1), rough=0.9, name="tie_strap")
    pipe_x("Details", 0.0, 0.15, -0.3, 0.3, 0.15, bag, 12)
    for x in (-0.15, 0.15):
        pipe_x("Details", 0.0, 0.15, x - 0.02, x + 0.02, 0.155, tie, 12)
    # Spiral end showing.
    return {"label": "Junk: sleeping bag", "prop": True}
