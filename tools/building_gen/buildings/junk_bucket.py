"""Junk: a plastic paint bucket with a wire handle. Origin = centre on the floor."""
from _salvage import *


def build():
    b = mat("painted_metal", (0.8, 0.8, 0.75), rough=0.7, name="bucket_white")
    ring_flat("Details", 0.0, 0.0, 0.0, 0.32, 0.15, 0.14, b, 14, inner=mat("painted_metal", (0.45, 0.4, 0.35), name="bucket_in"))
    cyl("Details", 0.0, 0.0, 0.0, 0.02, 0.14, b, 14)
    tube("Details", [(-0.15, 0.0, 0.26), (-0.1, 0.0, 0.42), (0.1, 0.0, 0.42), (0.15, 0.0, 0.26)], 0.006, M("metal_dark"), 6)
    return {"label": "Junk: bucket", "prop": True}
