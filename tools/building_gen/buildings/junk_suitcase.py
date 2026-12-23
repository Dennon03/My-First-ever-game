"""Junk: an abandoned hard suitcase lying flat. Origin = centre on the floor."""
from _salvage import *


def build():
    shell = mat("painted_metal", (0.38, 0.45, 0.5), name="suitcase_shell")
    trim = mat("painted_metal", (0.12, 0.12, 0.13), name="suitcase_trim")
    box("Details", -0.36, -0.24, 0.0, 0.36, 0.24, 0.24, shell, bottom=True)
    box("Details", -0.365, -0.245, 0.115, 0.365, 0.245, 0.13, trim)                       # zip seam
    box("Details", -0.1, -0.27, 0.08, 0.1, -0.245, 0.16, trim)                            # handle
    for x in (-0.3, 0.3):
        box("Details", x - 0.03, -0.25, 0.04, x + 0.03, -0.24, 0.2, trim)
    return {"label": "Junk: suitcase", "prop": True}
