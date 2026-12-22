"""Plans the city: which building goes on which pad, parking lots, driveways and lights.

Reads the live terrain (exported by tools/world_gen/export_maps.gd, so hand edits count)
and the building sizes in tools/building_gen/footprints.json. Writes to tools/city_gen/out/:
    city_layout.json   buildings, parking stripes and light poles for build_city.gd
    terrain_edits.json lot and driveway asphalt + driveway grading, for edit_area.gd
    plan.png           map of the plan to check by eye

Every pad is surrounded by streets. Each site says which street the building FACES
(N, S, E or W) and where it sits on the pad; lots fill the space in front (or at the side
or back) and driveways cross the verge to the nearest street pavement.

Run from the project folder (see tools/city_gen/README.md for the whole sequence):
    tools/texture_gen/.venv/Scripts/python tools/city_gen/plan_city.py
"""
import json
import math
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
MAPS = OUT / "maps"
FOOT = json.load(open(ROOT / "tools" / "building_gen" / "footprints.json"))
SIZE, HALF = 1280, 640
ASPHALT, CONCRETE = 4, 5

MARGIN = 4.0          # metres kept clear inside a pad edge (the pad's bevel and curb)
STALL_W, STALL_D, AISLE = 2.7, 5.5, 7.0
DRIVE_W = 7.0         # two-way driveway
WALK = 2.5            # sidewalk between a building front and its lot

# -------------------------------------------------------------------- sites
# pad: any world (x, z) point inside the pad.  face: the street the fronts face.
# items: buildings; u = "left" / "center" / "right" / metres from the usable left edge
#        (left = your left when standing in the street looking at the pad),
#        v = "back" / "front" / metres from the usable front edge.
# lots: "front" (between each building and the front street), "side" (beside the
#       buildings, full depth), "back" (behind), "apron" (whole usable pad paved, no stalls),
#       or ("local", building index, x0, y0, x1, y1) in that building's own metres.
# drives: (side, position): side = front/back/left/right of the pad; position in metres
#         along that edge from the usable left/front corner, or "lot" = centre of the
#         first lot touching that side, or a fraction 0..1 of the edge.
SITES = [
    dict(pad=(259, -398), face="W", items=[("grocery_store", "center", "back")], lots=["front"], drives=[("front", 0.25), ("front", 0.75)]),
    dict(pad=(337, -398), face="W", items=[("strip_mall", "center", "back")], lots=["front"], drives=[("front", 0.3), ("front", 0.7)]),
    dict(pad=(422, -380), face="S", items=[("department_store", "center", "back")], lots=["front"], drives=[("front", 0.25), ("front", 0.75)]),
    dict(pad=(505, -380), face="S", items=[("gas_station", "center", "back")], lots=["apron"], drives=[("front", 0.2), ("front", 0.8), ("right", 0.5)]),
    dict(pad=(510, -276), face="W", items=[("medical_center", "left", "back")], lots=["front", "side"], drives=[("front", 0.3), ("front", 0.85)]),
    dict(pad=(268, -299), face="S", items=[("motel", "center", "back")], lots=["front"], drives=[("front", 0.35), ("front", 0.8)]),
    dict(pad=(356, -299), face="S", items=[("bank", "center", "back")], lots=["front"], drives=[("front", 0.3), ("front", 0.75)]),
    dict(pad=(426, -299), face="S", items=[("office_tower", "left", 8.0)], lots=["side"], drives=[("front", "lot")]),
    dict(pad=(160, -236), face="E", items=[("hardware_store", "center", "back")], lots=["front"], drives=[("front", 0.25), ("front", 0.75)]),
    dict(pad=(268, -233), face="S", items=[("main_street_shops", "center", "front")], lots=["back"], drives=[("back", 0.6), ("left", "lot")]),
    dict(pad=(355, -233), face="S", items=[("office_tower_b", "center", "center")], lots=[], drives=[]),
    dict(pad=(425, -232), face="S", items=[("city_hall", "center", "back")], lots=[], drives=[]),
    dict(pad=(496, -167), face="S", margin=1.5, items=[("military_base", "center", "center")], lots=["apron"], drives=[("front", 0.5)]),
    dict(pad=(273, -158), face="S", items=[("shopping_center", "center", "back")],
         lots=[("local", 0, -40.0, -45.0, 15.5, -13.5)], drives=[("front", "lot"), ("left", "lot")]),
    dict(pad=(397, -167), face="S", items=[("office_midrise", "left", "back")], lots=["side"], drives=[("front", "lot")]),
    dict(pad=(364, -84), face="W", items=[("apartments", "center", "back")], lots=["front"], drives=[("front", 0.3), ("front", 0.7)]),
    dict(pad=(429, -84), face="E", items=[("pharmacy", 0.0, "back"), ("diner", 44.0, "back")], lots=["front"],
         drives=[("front", 19.0), ("front", 60.0)]),
    dict(pad=(409, 0), face="S", items=[("fire_station", 0.0, "back"), ("police_station", "right", "back")], lots=["apron_front"],
         drives=[("front", 15.0), ("front", 56.0)]),
    dict(pad=(409, 65), face="W", items=[("movie_theater", "center", "back")], lots=["front"], drives=[("front", 0.25), ("front", 0.75)]),
    dict(pad=(268, 136), face="N", items=[("warehouse", "left", "back")], lots=["apron_front", "side"], drives=[("front", 0.3), ("front", "lot")]),
    dict(pad=(358, 141), face="W", items=[("auto_repair", 0.0, "back"), ("fast_food", 29.0, "back")], lots=["front"],
         drives=[("front", 14.0), ("front", 44.0)]),
]

YAW = {"S": 0.0, "W": -90.0, "E": 90.0, "N": 180.0}


# -------------------------------------------------------------------- terrain

def load_maps():
    """Heights from the live terrain; textures (which find the pads and streets) from the
    terrain as it was before the city, because painted lots would split the pads."""
    h = np.fromfile(MAPS / "height.f32", "<f4").reshape(SIZE, SIZE)
    tex = OUT / "maps_before_city" if (OUT / "maps_before_city").exists() else MAPS
    t = np.fromfile(tex / "texture.u8", np.uint8).reshape(SIZE, SIZE, 3)
    top = np.where(t[..., 2] >= 128, t[..., 1], t[..., 0])        # dominant texture
    return h, top


def H(h, x, z):
    return float(h[int(round(z)) + HALF, int(round(x)) + HALF])


def find_pad(top, x, z):
    """Flood-fill the concrete pad containing (x, z); returns its bounding box."""
    sx, sz = int(x) + HALF, int(z) + HALF
    if top[sz, sx] != CONCRETE:
        raise SystemExit("No concrete pad at (%s, %s)" % (x, z))
    seen = np.zeros(top.shape, bool)
    q = deque([(sz, sx)]); seen[sz, sx] = True
    z0 = z1 = sz; x0 = x1 = sx
    while q:
        a, b = q.popleft()
        z0, z1, x0, x1 = min(z0, a), max(z1, a), min(x0, b), max(x1, b)
        for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
            if not seen[c, d] and top[c, d] == CONCRETE:
                seen[c, d] = True; q.append((c, d))
    return x0 - HALF, z0 - HALF, x1 - HALF + 1, z1 - HALF + 1


# -------------------------------------------------------------------- site frame

class Frame:
    """Pad-local coordinates: u along the front street (left to right as seen from it),
    v from the usable front edge toward the back. Building +x = U, building +y = V."""

    def __init__(self, box, face, margin):
        x0, z0, x1, z1 = box
        th = math.radians(YAW[face])
        self.U = np.array([math.cos(th), -math.sin(th)])
        self.V = np.array([-math.sin(th), -math.cos(th)])
        self.yaw = YAW[face]
        c = np.array([(x0 + x1) / 2, (z0 + z1) / 2])
        wx, wz = x1 - x0, z1 - z0
        full_u = wx if abs(self.U[0]) > 0.5 else wz
        full_v = wz if abs(self.U[0]) > 0.5 else wx
        self.PW, self.PD, self.m = full_u - 2 * margin, full_v - 2 * margin, margin
        self.A = c - self.U * self.PW / 2 - self.V * self.PD / 2

    def w(self, u, v):
        return self.A + u * self.U + v * self.V

    def rect(self, u0, v0, u1, v1):
        """World axis-aligned rect [x0, z0, x1, z1] of a local rect."""
        p, q = self.w(u0, v0), self.w(u1, v1)
        return [min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])]


def place(frame, name, u, v):
    f = FOOT[name]
    bx0, by0 = f["min"]; bx1, by1 = f["max"]
    w, d = bx1 - bx0, by1 - by0
    if u == "left":
        u = 0.0
    elif u == "right":
        u = frame.PW - w
    elif u == "center":
        u = (frame.PW - w) / 2
    if v == "back":
        v = frame.PD - d
    elif v == "front":
        v = 0.0
    elif v == "center":
        v = (frame.PD - d) / 2
    if u < -0.01 or v < -0.01 or u + w > frame.PW + 0.01 or v + d > frame.PD + 0.01:
        raise SystemExit("%s (%.1f x %.1f m) does not fit its pad (%.1f x %.1f usable) at u=%.1f v=%.1f"
                         % (name, w, d, frame.PW, frame.PD, u, v))
    origin = frame.w(u - bx0, v - by0)
    return {"name": name, "u0": u, "v0": v, "u1": u + w, "v1": v + d, "origin": origin, "bx0": bx0, "by0": by0}


# -------------------------------------------------------------------- lots

def stall_rows(u0, v0, u1, v1):
    """Fill a lot with parking rows, centred in the lot. Rows run along the longer side and
    come in double-loaded modules (row | aisle | row), so outer rows back onto the lot edge
    and inner rows back onto each other. Every stall is boxed: a line between stalls and a
    line along the back of each row. Returns stripe segments and light positions in local
    (u, v); lights stand on the back lines between rows, lined up with stall lines."""
    along_u = (u1 - u0) >= (v1 - v0)
    L0, L1 = (u0, u1) if along_u else (v0, v1)          # along the rows
    D0, D1 = (v0, v1) if along_u else (u0, u1)          # across the rows
    module = 2 * STALL_D + AISLE
    k = int((D1 - D0) // module)
    single = (D1 - D0) - k * module >= STALL_D + AISLE - 0.5
    used = k * module + (STALL_D + AISLE if single else 0.0)
    d = D0 + ((D1 - D0) - used) / 2
    bands = []                                          # (back edge, aisle edge) of each row
    for _ in range(k):
        bands += [(d, d + STALL_D), (d + module, d + STALL_D + AISLE)]
        d += module
    if single:
        bands.append((d, d + STALL_D))
    n = int((L1 - L0 - 2.0) / STALL_W)
    start = (L0 + L1 - n * STALL_W) / 2
    end = start + n * STALL_W
    segs = set()
    def seg(a, b, c, e):
        segs.add(tuple(round(q, 3) for q in ((a, b, c, e) if along_u else (b, a, e, c))))
    for back, aisle in bands:
        for i in range(n + 1):
            s = start + i * STALL_W
            seg(s, min(back, aisle), s, max(back, aisle))
        seg(start, back, end, back)                     # back line (shared rows: drawn once)
    # Lights: on back lines shared by two rows, or on the outer back lines of a lone module.
    backs = sorted(b for b, _ in bands)
    shared = sorted(set(b for b in backs if backs.count(b) > 1))
    lines = shared or sorted(set(backs))[:2]
    lights = []
    for e in lines:
        count = max(int((end - start) / 30), 1)
        for i in range(count):
            s = start + (i + 0.5) * (end - start) / count
            s = start + round((s - start) / STALL_W) * STALL_W
            lights.append((s, e) if along_u else (e, s))
    return [((a, b), (c, e)) for a, b, c, e in sorted(segs)], lights


def lots_for(frame, site, placed):
    """Lot rectangles in local coordinates: (u0, v0, u1, v1, stalls?)."""
    out = []
    left = min(p["u0"] for p in placed)
    right = max(p["u1"] for p in placed)
    front = min(p["v0"] for p in placed)
    back = max(p["v1"] for p in placed)
    for kind in site["lots"]:
        if kind == "front":
            full = (0.0, right) if "side" in site["lots"] else (0.0, frame.PW)
            for p in placed if len(placed) > 1 else [dict(u0=full[0], u1=full[1], v0=front)]:
                u0, u1 = p["u0"], p["u1"]
                if p["v0"] - WALK > STALL_D + 1:
                    out.append((u0, 0.0, u1, p["v0"] - WALK, True))
        elif kind == "side":
            if frame.PW - right - WALK > STALL_D + 4:
                out.append((right + WALK, 0.0, frame.PW, frame.PD, True))
        elif kind == "back":
            if frame.PD - back - WALK > STALL_D + 1:
                out.append((0.0, back + WALK, frame.PW, frame.PD, True))
        elif kind == "apron":
            out.append((0.0, 0.0, frame.PW, frame.PD, False))
        elif kind == "apron_front":
            for p in placed:
                if p["v0"] > 1:
                    out.append((p["u0"], 0.0, p["u1"], p["v0"], False))
        elif kind[0] == "local":
            _, i, x0, y0, x1, y1 = kind
            p = placed[i]
            u0, v0 = p["u0"] + (x0 - p["bx0"]), p["v0"] + (y0 - p["by0"])
            u1, v1 = p["u0"] + (x1 - p["bx0"]), p["v0"] + (y1 - p["by0"])
            out.append((u0, v0, u1, v1, True))
    return out


# -------------------------------------------------------------------- driveways

def to_pavement(h, top, p, d, limit=20):
    """March from world point p along unit vector d until street asphalt; returns the
    distance and the pavement height 1 m onto the asphalt."""
    for s in np.arange(0.0, limit, 0.5):
        q = p + d * s
        if top[int(round(q[1])) + HALF, int(round(q[0])) + HALF] == ASPHALT:
            r = q + d * 1.0
            return s, H(h, r[0], r[1])
    return None, None


def gap(q, side, frame):
    """Distance from a pad's usable edge to a lot rect (u0, v0, u1, v1, ...)."""
    return {"front": q[1], "back": frame.PD - q[3], "left": q[0], "right": frame.PW - q[2]}[side]


def drives_for(frame, site, lots, h, top):
    out = []
    edges = {"front": ((0, 0), (1, 0), (0, -1), frame.PW), "back": ((0, frame.PD), (1, 0), (0, 1), frame.PW),
             "left": ((0, 0), (0, 1), (-1, 0), frame.PD), "right": ((frame.PW, 0), (0, 1), (1, 0), frame.PD)}
    for side, pos in site["drives"]:
        (su, sv), (tu, tv), (nu, nv), length = edges[side]
        tang = (lambda q: (q[0], q[2])) if tu else (lambda q: (q[1], q[3]))
        if pos == "lot":
            if not lots:
                raise SystemExit("No lot for the %s drive at %s" % (side, site["pad"]))
            striped = [q for q in lots if q[4]] or lots
            q = min(striped, key=lambda q: gap(q, side, frame))
            pos = sum(tang(q)) / 2
        elif pos <= 1.0:
            pos = pos * length
        # The drive reaches inward to the nearest lot it lines up with.
        reach = [gap(q, side, frame) for q in lots if tang(q)[0] + DRIVE_W / 2 <= pos <= tang(q)[1] - DRIVE_W / 2]
        depth = min(reach) if reach else 0.0
        # Local centre line of the drive at the usable edge, then outward.
        cu, cv = su + tu * pos, sv + tv * pos
        n = nu * frame.U + nv * frame.V
        edge = frame.w(cu, cv) + n * frame.m                         # pad boundary
        dist, h_road = to_pavement(h, top, edge, n)
        if dist is None:
            raise SystemExit("No street found %s of the pad at %s" % (side, site["pad"]))
        inner = frame.w(cu, cv) - n * (depth + 1.0)                  # 1 m inside the lot
        h_in = H(h, inner[0], inner[1])
        outer = edge + n * (dist + 1.0)
        t = tu * frame.U + tv * frame.V
        a = inner - t * DRIVE_W / 2
        b = outer + t * DRIVE_W / 2
        out.append({"from": inner.tolist(), "to": outer.tolist(), "h_in": h_in, "h_road": h_road,
                    "rect": [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])],
                    "length": float(np.linalg.norm(outer - inner))})
    return out


# -------------------------------------------------------------------- main

def main():
    h, top = load_maps()
    layout = {"buildings": [], "stripes": [], "lights": [], "lots": [], "drives": []}
    edits = []
    plan_items = []
    for site in SITES:
        box = find_pad(top, *site["pad"])
        frame = Frame(box, site["face"], site.get("margin", MARGIN))
        placed = [place(frame, n, u, v) for n, u, v in site["items"]]
        for a in placed:
            for b in placed:
                if a is not b and a["u0"] < b["u1"] - 0.01 and b["u0"] < a["u1"] - 0.01:
                    if a["v0"] < b["v1"] and b["v0"] < a["v1"]:
                        raise SystemExit("%s overlaps %s" % (a["name"], b["name"]))
        lots = lots_for(frame, site, placed)
        for u0, v0, u1, v1, stalls in lots:
            for p in placed:
                if site["lots"] and not any(isinstance(k, tuple) for k in site["lots"]) and stalls:
                    if u0 < p["u1"] - 0.01 and p["u0"] < u1 - 0.01 and v0 < p["v1"] - 0.01 and p["v0"] < v1 - 0.01:
                        raise SystemExit("Lot overlaps %s" % p["name"])
        for p in placed:
            r = frame.rect(p["u0"], p["v0"], p["u1"], p["v1"])
            ys = h[int(r[1]) + HALF:int(r[3]) + HALF, int(r[0]) + HALF:int(r[2]) + HALF]
            y = float(np.percentile(ys, 90))
            layout["buildings"].append({"name": p["name"], "scene": "res://assets/buildings/%s/%s.gltf" % (p["name"], p["name"]),
                                        "x": float(p["origin"][0]), "y": y, "z": float(p["origin"][1]),
                                        "yaw": frame.yaw, "footprint": r})
            plan_items.append(("b", r, p["name"]))
        for u0, v0, u1, v1, stalls in lots:
            r = frame.rect(u0, v0, u1, v1)
            layout["lots"].append(r)
            plan_items.append(("lot", r, ""))
            edits.append({"op": "paint", "x": (r[0] + r[2]) / 2, "z": (r[1] + r[3]) / 2, "half_x": (r[2] - r[0]) / 2,
                          "half_z": (r[3] - r[1]) / 2, "texture": "asphalt", "allow_slabs": True})
            if stalls:
                stripes, lights = stall_rows(u0, v0, u1, v1)
                for (a, b), (c, d) in stripes:
                    p, q = frame.w(a, b), frame.w(c, d)
                    layout["stripes"].append([float(p[0]), float(p[1]), float(q[0]), float(q[1])])
                for a, b in lights:
                    p = frame.w(a, b)
                    layout["lights"].append([float(p[0]), float(p[1])])
        for d in drives_for(frame, site, lots, h, top):
            layout["drives"].append(d)
            r = d["rect"]
            cx, cz, hx, hz = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2, (r[2] - r[0]) / 2, (r[3] - r[1]) / 2
            along_x = abs(d["to"][0] - d["from"][0]) > abs(d["to"][1] - d["from"][1])
            ax = 0 if along_x else 1
            h0, h1 = (d["h_in"], d["h_road"]) if d["from"][ax] < d["to"][ax] else (d["h_road"], d["h_in"])
            edits.append({"op": "ramp", "x": cx, "z": cz, "half_x": hx, "half_z": hz, "axis": "x" if along_x else "z",
                          "h0": h0, "h1": h1, "falloff": 1.5, "allow_slabs": True})
            edits.append({"op": "paint", "x": cx, "z": cz, "half_x": hx, "half_z": hz, "texture": "asphalt", "allow_slabs": True})
            plan_items.append(("drive", r, ""))
            print("  drive %s -> street: %.1f m, %.2f -> %.2f m" % (site["items"][0][0], d["length"], d["h_in"], d["h_road"]))
        print("%-18s pad %s face %s  usable %.0f x %.0f, %d lot(s), %d drive(s)" % (
            "+".join(n for n, _, _ in site["items"]), box, site["face"], frame.PW, frame.PD, len(lots), len(site["drives"])))

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "city_layout.json").write_text(json.dumps(layout, indent=1))
    (OUT / "terrain_edits.json").write_text(json.dumps(edits, indent=1))
    print("buildings %d, stripes %d, lights %d, lots %d, drives %d, terrain edits %d" % (
        len(layout["buildings"]), len(layout["stripes"]), len(layout["lights"]), len(layout["lots"]), len(layout["drives"]), len(edits)))
    draw_plan(h, top, plan_items, layout)


def draw_plan(h, top, items, layout):
    x0, x1, z0, z1 = 100, 600, -470, 200
    pal = {0: (150, 140, 50), 1: (110, 85, 60), 2: (130, 130, 130), 3: (60, 110, 20), 4: (50, 50, 54), 5: (190, 188, 180)}
    sub = top[z0 + HALF:z1 + HALF, x0 + HALF:x1 + HALF]
    img = np.zeros(sub.shape + (3,), np.uint8)
    for k, c in pal.items():
        img[sub == k] = c
    S = 2
    im = Image.fromarray(img).resize(((x1 - x0) * S, (z1 - z0) * S), Image.NEAREST)
    d = ImageDraw.Draw(im)
    P = lambda x, z: ((x - x0) * S, (z - z0) * S)
    for kind, r, name in items:
        col = {"b": (200, 60, 40), "lot": (40, 40, 44), "drive": (20, 20, 20)}[kind]
        d.rectangle([P(r[0], r[1]), P(r[2], r[3])], fill=col if kind != "b" else None, outline=col if kind == "b" else None, width=2)
    for x, z, a, b in layout["stripes"]:
        d.line([P(x, z), P(a, b)], fill=(230, 230, 220), width=1)
    for x, z in layout["lights"]:
        d.ellipse([P(x - 1, z - 1), P(x + 1, z + 1)], fill=(255, 220, 60))
    for b in layout["buildings"]:
        r = b["footprint"]
        d.text(P(r[0] + 1, r[1] + 1), b["name"], fill=(255, 255, 255))
        ox, oz = b["x"], b["z"]
        th = math.radians(b["yaw"])
        fx, fz = math.sin(th) * 8, math.cos(th) * 8        # front direction (+Z rotated)
        d.line([P(ox, oz), P(ox + fx, oz + fz)], fill=(255, 255, 0), width=2)
    im.save(OUT / "plan.png")


if __name__ == "__main__":
    main()
