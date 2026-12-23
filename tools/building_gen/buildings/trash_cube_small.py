"""Small trash cube (backpack): compacted trash bound with steel straps. Origin = the cube's centre
(it is a physics body in Godot, scripts/salvage/trash_cube.gd)."""
from _salvage import *

H = 0.2


def build():
    k = mats()
    box("Details", -H, -H, -H, H, H, H, mat("trash_cube"), bottom=True)
    straps("Details", H, k["galv"], count=1)
    return {"label": "Small trash cube (backpack)", "prop": True}
