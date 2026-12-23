"""Junk: a bald car tyre lying flat. Origin = centre on the floor."""
from _salvage import *


def build():
    rub = mat(None, (0.05, 0.05, 0.05), rough=0.95, name="tyre_rubber")
    ring_flat("Details", 0.0, 0.0, 0.0, 0.2, 0.33, 0.2, rub, 18)
    ring_flat("Details", 0.0, 0.0, 0.03, 0.17, 0.335, 0.31, mat(None, (0.08, 0.08, 0.075), rough=0.8, name="tread_band"), 18)
    return {"label": "Junk: tyre", "prop": True}
