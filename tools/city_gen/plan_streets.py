"""Plans the road markings of the city from the painted street network.

The streets are traced from the asphalt on the pre-city maps (out/maps_before_city, so
parking lots and driveways don't count). Each street's centre line and width are measured
from its two pavement edges as painted now (driveways are outvoted by the median), so
every marking sits centred on the actual road. Writes:
    out/streets.json       read by build_streets.gd
    out/streets_plan.png   a picture to check the result

    tools/texture_gen/.venv/Scripts/python tools/city_gen/plan_streets.py

US conventions, right-hand traffic:
  * main streets (WIDE and wider): double yellow centre line, white edge lines
  * side streets: broken yellow centre line (3 m dashes, 9 m gaps)
  * every approach to an intersection: a continental crosswalk (bars centred across the
    road) and a stop bar across the approaching lane
Lane lines are a little worn: a few pieces are gone (crosswalks and stop bars are whole).
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage.morphology import skeletonize

OUT = Path(__file__).resolve().parent / "out"
N, HALF = 1280, 640
ASPHALT = 4
WIDE = 9.5             # streets at least this wide are main streets
LINE = 0.15            # width of lane and stall lines
XWALK_GAP = 1.0        # from the cross street's edge to the crosswalk
XWALK_LEN = 3.0        # crosswalk width (along the street)
BAR_W, BAR_PITCH = 0.6, 1.2
STOP_GAP = 1.2         # crosswalk to stop bar
STOP_W = 0.5
WEAR = 0.04            # share of paint pieces worn away

rng = np.random.default_rng(1207)


def top_texture(folder):
    t = np.fromfile(OUT / folder / "texture.u8", np.uint8).reshape(N, N, 3)
    return np.where(t[..., 2] >= 128, t[..., 1], t[..., 0])


BEFORE = top_texture("maps_before_city")
NOW = top_texture("maps")


def is_road(x, z):
    """Asphalt as painted now (edges are measured on what the player sees)."""
    i, j = int(round(z)) + HALF, int(round(x)) + HALF
    return 0 <= i < N and 0 <= j < N and NOW[i, j] == ASPHALT


def runs(line):
    d = np.diff(np.concatenate([[0], line.astype(np.int8), [0]]))
    return list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0] - 1))


class Street:
    """A straight street: axis "x" runs east-west at z = c, axis "z" north-south at x = c."""

    def __init__(self, axis, c, a0, a1):
        self.axis, self.c, self.a0, self.a1 = axis, float(c), float(a0), float(a1)
        self.stops = []        # (position along, half width of the cross street or None)

    def point(self, s, l):
        return (s, self.c + l) if self.axis == "x" else (self.c + l, s)

    def section(self, s):
        """The run of asphalt vertices across the street at whole-metre position s:
        (centre, width), the edges lying halfway to the first vertex off the asphalt."""
        x, z = self.point(round(s), 0)
        if not is_road(x, z):
            return None
        lo = hi = 0
        while lo > -12 and is_road(*self.point(round(s), lo - 1)):
            lo -= 1
        while hi < 12 and is_road(*self.point(round(s), hi + 1)):
            hi += 1
        return self.c + (lo + hi) / 2, hi - lo + 1


def find_streets():
    road = BEFORE == ASPHALT
    labels, n = ndi.label(road)                       # drop stray specks of asphalt paint
    sizes = ndi.sum(road, labels, range(1, n + 1))
    road = np.isin(labels, 1 + np.nonzero(sizes >= 2000)[0])
    sk = skeletonize(road)
    raw = []
    for i in range(N):
        raw += [["x", i - HALF, a - HALF, b - HALF] for a, b in runs(sk[i]) if b - a >= 8]
        raw += [["z", i - HALF, a - HALF, b - HALF] for a, b in runs(sk[:, i]) if b - a >= 8]
    merged = True                                     # join pieces of the same street
    while merged:
        merged = False
        for i in range(len(raw)):
            for j in range(i + 1, len(raw)):
                p, q = raw[i], raw[j]
                if p[0] == q[0] and abs(p[1] - q[1]) <= 2 and p[2] <= q[3] + 5 and q[2] <= p[3] + 5:
                    lp, lq = p[3] - p[2], q[3] - q[2]
                    raw[i] = [p[0], (p[1] * lp + q[1] * lq) / (lp + lq), min(p[2], q[2]), max(p[3], q[3])]
                    del raw[j]
                    merged = True
                    break
            if merged:
                break
    streets = []
    for axis, c, a0, a1 in raw:
        if a1 - a0 < 15:
            continue
        st = Street(axis, round(c), a0, a1)
        # Re-centre on the measured pavement edges (samples widened by driveways ignored).
        secs = [st.section(s) for s in np.arange(a0 + 4, a1 - 4, 1.0)]
        secs = np.array([q for q in secs if q is not None and q[1] < 14])
        if len(secs) == 0:
            continue
        keep = np.abs(secs[:, 1] - np.median(secs[:, 1])) < 0.6
        st.c = float(np.median(secs[keep, 0]))
        st.w = float(np.median(secs[keep, 1]))
        streets.append(st)
    for h in (s for s in streets if s.axis == "x"):
        for v in (s for s in streets if s.axis == "z"):
            if h.a0 - 6 <= v.c <= h.a1 + 6 and v.a0 - 6 <= h.c <= v.a1 + 6:
                h.stops.append((v.c, v.w / 2))
                v.stops.append((h.c, h.w / 2))
    for st in streets:
        st.stops.sort()
        if not st.stops or st.stops[0][0] > st.a0 + 6:
            st.stops.insert(0, (st.a0, None))           # dead end
        if st.stops[-1][0] < st.a1 - 6:
            st.stops.append((st.a1, None))
    return streets


def main():
    streets = find_streets()
    lines = []        # [x0, z0, x1, z1, width, "white"|"yellow"]

    def line(st, s0, l0, s1, l1, width, color, worn=True):
        if worn and rng.random() < WEAR:
            return
        a, b = st.point(s0, l0), st.point(s1, l1)
        lines.append([round(a[0], 3), round(a[1], 3), round(b[0], 3), round(b[1], 3), width, color])

    def along(st, s0, s1, l, dash, gap, color):
        s = s0
        while s < s1 - 0.5:
            line(st, s, l, min(s + dash, s1), l, LINE, color)
            s += dash + gap

    for st in streets:
        hw = st.w / 2
        bars = int((st.w - 0.6) // BAR_PITCH)
        for (sa, cha), (sb, chb) in zip(st.stops, st.stops[1:]):
            a_edge = sa + (cha if cha is not None else 0.0)
            b_edge = sb - (chb if chb is not None else 0.0)
            if b_edge - a_edge < 8:
                continue

            def approach(edge, toward):
                """Crosswalk and stop bar at one end. toward = -1 at the A end, +1 at B."""
                back = -toward                         # from the intersection along this street
                for i in range(bars):
                    l = (i - (bars - 1) / 2) * BAR_PITCH
                    line(st, edge + back * XWALK_GAP, l, edge + back * (XWALK_GAP + XWALK_LEN), l, BAR_W, "white", worn=False)
                # Right-hand traffic: the stop bar covers the lane on the driver's right.
                d = (toward, 0.0) if st.axis == "x" else (0.0, toward)
                right = (-d[1], d[0])
                normal = (0.0, 1.0) if st.axis == "x" else (1.0, 0.0)
                side = 1 if right[0] * normal[0] + right[1] * normal[1] > 0 else -1
                s_stop = edge + back * (XWALK_GAP + XWALK_LEN + STOP_GAP + STOP_W / 2)
                line(st, s_stop, side * 0.3, s_stop, side * (hw - 0.35), STOP_W, "white", worn=False)
                return s_stop + back * STOP_W / 2

            m0 = approach(a_edge, -1) if cha is not None else a_edge + 1.0
            m1 = approach(b_edge, 1) if chb is not None else b_edge - 1.0
            if m1 - m0 < 3:
                continue
            if st.w >= WIDE:
                for l in (-0.15, 0.15):
                    along(st, m0, m1, l, 6.0, 0.0, "yellow")
                for l in (-(hw - 0.4), hw - 0.4):
                    along(st, m0, m1, l, 6.0, 0.0, "white")
            else:
                along(st, m0 + 1.5, m1, 0.0, 3.0, 9.0, "yellow")

    layout = {"lines": lines, "streets": [{"axis": s.axis, "c": s.c, "w": s.w, "a0": s.a0, "a1": s.a1} for s in streets]}
    (OUT / "streets.json").write_text(json.dumps(layout, indent=1))
    print("%d streets (%d main), %d paint lines" % (len(streets), sum(s.w >= WIDE for s in streets), len(lines)))
    draw(layout)


def draw(layout, x0=90, z0=-450, x1=570, z1=190, scale=2, path=None):
    now = top_texture("maps")
    px = np.full(((z1 - z0), (x1 - x0), 3), (60, 66, 50), np.uint8)
    sub = now[z0 + HALF:z1 + HALF, x0 + HALF:x1 + HALF]
    px[sub == ASPHALT] = (45, 45, 48)
    px[sub == 5] = (150, 148, 140)
    img = Image.fromarray(px).resize(((x1 - x0) * scale, (z1 - z0) * scale), Image.NEAREST)
    d = ImageDraw.Draw(img)
    P = lambda x, z: ((x - x0 + 0.5) * scale, (z - z0 + 0.5) * scale)   # pixel centres = vertices
    for a, b, c, e, w, col in layout["lines"]:
        d.line([P(a, b), P(c, e)], fill=(240, 240, 235) if col == "white" else (240, 190, 40), width=max(1, round(w * scale)))
    img.save(path or OUT / "streets_plan.png")


if __name__ == "__main__":
    main()
