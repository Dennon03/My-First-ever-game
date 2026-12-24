"""A wheel of the salvage truck: worn tyre, dished steel rim and hub with lug nuts on the
outer face (+x). Origin = the hub centre; it spins about x. The game puts four on the
truck (scripts/salvage/salvage_truck.gd), turning the right-hand ones round."""
from _salvage import *

R, W = 0.36, 0.24


def build():
    m = mats()
    rubber = mat(None, (0.05, 0.05, 0.05), rough=0.92, name="tyre_rubber")
    rim = mat("painted_metal", (0.55, 0.56, 0.55), rough=0.5, name="wheel_rim")
    pipe_x("Details", 0.0, 0.0, -W / 2, W / 2, R, rubber, 20)
    # Tread blocks round the tyre.
    for i in range(20):
        a = i / 20 * math.tau
        for x0, x1 in ((-W / 2 + 0.01, -0.02), (0.02, W / 2 - 0.01)):
            off = 0.0 if x0 < 0 else math.pi / 20
            y, z = math.sin(a + off) * (R + 0.01), math.cos(a + off) * (R + 0.01)
            from _interior import obox
            obox("Details", (x0 / 2 + x1 / 2, y, z), (x1 - x0, 0.08, 0.03), rubber, 0, -math.degrees(a + off))
    # Rim dish, hub and five lug nuts (so the spin shows).
    pipe_x("Details", 0.0, 0.0, W / 2 - 0.02, W / 2 + 0.005, 0.24, rim, 16)
    pipe_x("Details", 0.0, 0.0, W / 2, W / 2 + 0.04, 0.09, m["dark"], 12)
    for i in range(5):
        a = i / 5 * math.tau
        pipe_x("Details", math.sin(a) * 0.15, math.cos(a) * 0.15, W / 2, W / 2 + 0.025, 0.018, m["galv"], 6)
    pipe_x("Details", 0.17, 0.0, W / 2 + 0.004, W / 2 + 0.006, 0.05, m["rust"], 8)
    return {"label": "Salvage truck wheel", "prop": True}
