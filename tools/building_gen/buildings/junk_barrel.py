"""Junk: a rusty 200 litre drum. Origin = centre on the floor."""
from _salvage import *


def build():
    drum = mat("painted_metal", (0.42, 0.3, 0.2), name="drum_rust")
    band = mat("painted_metal", (0.3, 0.22, 0.15), name="drum_band")
    cyl("Details", 0.0, 0.0, 0.0, 0.88, 0.29, drum, 16)
    for z in (0.28, 0.58):
        cyl("Details", 0.0, 0.0, z, z + 0.03, 0.295, band, 16)
    ring_flat("Details", 0.0, 0.0, 0.86, 0.9, 0.295, 0.27, band, 16)
    return {"label": "Junk: drum", "prop": True}
