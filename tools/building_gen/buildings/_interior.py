"""Shared pieces for buildings you can walk into (the abandoned shops near the depot):
walls with real openings, tilted boxes for wreckage, rubble piles, a suspended ceiling
with tiles missing, and broken glass. Not a model itself (build.py skips "_" names).

Groups: "Walls" (shell), "Interior" (fit-out), "Details", "Lamps" (light faces the game
switches on and off: keep only lamp faces in it), "Roof"."""
import math
import random

from kit import *
from mathutils import Matrix, Vector

OPP = {"-y": "+y", "+y": "-y", "-x": "+x", "+x": "-x"}


def wall(x0, y0, x1, y1, z0, z1, m_out, m_in, inner, holes=(), cap=None, group="Walls", collide=True):
    """A wall slab with rectangular openings. inner = the side facing into the room
    ("+y", "-y", "+x" or "-x"); holes = (a0, a1, h0, h1): along-wall range (x for a wall
    along x, y for one along y) and height range. Reveals take the inside material."""
    along_x = abs(x1 - x0) >= abs(y1 - y0)
    a_lo, a_hi = (min(x0, x1), max(x0, x1)) if along_x else (min(y0, y1), max(y0, y1))
    cuts = sorted({a_lo, a_hi, *[max(a_lo, min(a_hi, v)) for h in holes for v in h[:2]]})
    for p, q in zip(cuts, cuts[1:]):
        if q - p < 1e-4:
            continue
        mid = (p + q) / 2
        spans = sorted((h[2], h[3]) for h in holes if h[0] <= mid <= h[1])
        z = z0
        pieces = []
        for h0, h1 in spans:
            if h0 > z:
                pieces.append((z, h0))
            z = max(z, h1)
        if z < z1:
            pieces.append((z, z1))
        for za, zb in pieces:
            sides = {inner: m_in, OPP[inner]: m_out}
            ends = ("-x", "+x") if along_x else ("-y", "+y")
            for e in ends:
                sides[e] = m_in
            bx = (p, min(y0, y1), za, q, max(y0, y1), zb) if along_x else (min(x0, x1), p, za, max(x0, x1), q, zb)
            box(group, *bx, m_out, cap or m_in, bottom=za > z0 + 1e-4, sides=sides,
                fit_from=0.0 if za < 0 else None)
            if collide:
                collider(*bx)


def obox(group, c, size, m, yaw=0.0, pitch=0.0, roll=0.0, collide=False):
    """Box of size (sx, sy, sz) centred on c, turned yaw (about z), then pitch (about x)
    and roll (about y), all in degrees. collide=True adds the turned box to collision."""
    R = Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "X") \
        @ Matrix.Rotation(math.radians(roll), 3, "Y")
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    cv = Vector(c)
    v = [cv + R @ Vector((x, y, z)) for z in (-sz, sz) for y in (-sy, sy) for x in (-sx, sx)]
    quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    for q in quads:
        pts = [v[i] for i in q]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[1])
        out = sum(pts, Vector()) / 4 - cv
        if n.dot(out) < 0:
            pts = pts[::-1]
        face(group, [tuple(p) for p in pts], m)
        if collide:
            face(None, [tuple(p) for p in pts], None)


def slab_tri(group, pts, m, thick=0.0):
    """A flat shard, drawn from both sides (broken glass, torn sheet)."""
    face(group, pts, m)
    face(group, pts[::-1], m)


def rubble(group, cx, cy, z, r, n, seed, mats, big=0.35):
    """A heap of broken pieces around (cx, cy) on the floor at z: chunks of random size
    and tilt, the bigger ones in the middle. mats = list of materials to pick from."""
    rnd = random.Random(seed)
    for i in range(n):
        a = rnd.random() * math.tau
        d = math.sqrt(rnd.random()) * r
        k = 1.0 - d / r * 0.6
        s = (big * (0.4 + rnd.random() * 0.8) * k, big * (0.3 + rnd.random() * 0.7) * k,
             big * (0.15 + rnd.random() * 0.35) * k)
        h = z + s[2] * 0.35 + (r - d) / r * big * 0.6 * rnd.random()
        obox(group, (cx + math.cos(a) * d, cy + math.sin(a) * d, h), s, rnd.choice(mats),
             rnd.uniform(0, 360), rnd.uniform(-35, 35), rnd.uniform(-35, 35))


def dust_patch(group, cx, cy, z, r, m, seed, pts=10):
    """A flat irregular blot on the floor (dust, oil, water): a fan of points."""
    rnd = random.Random(seed)
    ring = []
    for i in range(pts):
        a = i / pts * math.tau
        rr = r * (0.65 + rnd.random() * 0.45)
        ring.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr, z))
    face(group, ring, m)


def drop_ceiling(x0, y0, x1, y1, z, tile_m, back_m, holes=(), gone=0.0, hanging=0.0, seed=1,
                 lamps=(), group="Interior"):
    """Suspended ceiling at height z over a rectangle, built tile by tile on the world
    0.6 m grid (so it lines up with the ceiling_tile texture). Tiles are left out inside
    holes (x0, y0, x1, y1) and at random (gone = fraction); some of the missing ones hang
    down at an angle (hanging = fraction of the missing). lamps = (x0, y0, x1, y1)
    troffers: their tiles are left for the lamp fittings."""
    rnd = random.Random(seed)
    G = 0.6
    i0, i1 = math.floor(x0 / G), math.ceil(x1 / G)
    j0, j1 = math.floor(y0 / G), math.ceil(y1 / G)

    def inside(px, py, rects):
        return any(r[0] - 1e-4 <= px <= r[2] + 1e-4 and r[1] - 1e-4 <= py <= r[3] + 1e-4 for r in rects)

    for i in range(i0, i1):
        for j in range(j0, j1):
            ax, bx = max(x0, i * G), min(x1, (i + 1) * G)
            ay, by = max(y0, j * G), min(y1, (j + 1) * G)
            if bx - ax < 1e-3 or by - ay < 1e-3:
                continue
            cx, cy = (ax + bx) / 2, (ay + by) / 2
            if inside(cx, cy, lamps):
                continue
            if inside(cx, cy, holes):
                continue
            if rnd.random() < gone:
                if rnd.random() < hanging:
                    # One edge still on the grid, the tile swung down.
                    obox(group, (cx, cy - 0.15, z - 0.22), (bx - ax - 0.02, 0.02, 0.55), tile_m,
                         rnd.choice((0, 90, 180, 270)), rnd.uniform(-20, 20))
                continue
            face(group, [(ax, ay, z), (ax, by, z), (bx, by, z), (bx, ay, z)], tile_m)   # faces down
            face(group, [(ax, ay, z + 0.015), (bx, ay, z + 0.015), (bx, by, z + 0.015), (ax, by, z + 0.015)], back_m)


def troffer(x0, y0, x1, y1, z, lit=True, hang=0.0):
    """A recessed fluorescent fitting filling a gap in the ceiling grid. Lit fittings go
    in the "Lamps" group (switched by the game); dead ones are grey. hang > 0: it has come
    loose at one end and hangs down by that many metres."""
    frame = mat("painted_metal", (0.85, 0.85, 0.82), name="troffer")
    diffuser = M("light") if lit else mat(None, (0.55, 0.56, 0.55), rough=0.4, name="dead_diffuser")
    if hang <= 0.0:
        box("Interior", x0, y0, z, x1, y1, z + 0.12, frame, bottom=False)
        face("Lamps" if lit else "Interior", [(x0 + 0.05, y0 + 0.05, z - 0.003), (x0 + 0.05, y1 - 0.05, z - 0.003),
                                              (x1 - 0.05, y1 - 0.05, z - 0.003), (x1 - 0.05, y0 + 0.05, z - 0.003)], diffuser)
        return
    L = max(x1 - x0, y1 - y0)
    along_x = (x1 - x0) >= (y1 - y0)
    ang = math.degrees(math.asin(min(hang / L, 0.95)))
    c = ((x0 + x1) / 2, (y0 + y1) / 2, z - hang / 2)
    size = (x1 - x0, y1 - y0, 0.1)
    if along_x:
        obox("Interior", c, size, frame, 0, 0, ang)
    else:
        obox("Interior", c, size, frame, 0, ang, 0)


def glass_shards(x0, x1, y, z0, z1, seed, m, facing="y"):
    """Jagged teeth of glass left in an empty window frame (a wall along x at y, or
    along y at x = y when facing == "x")."""
    rnd = random.Random(seed)

    def P(a, b):
        return (a, y, b) if facing == "y" else (y, a, b)

    # Bottom teeth.
    a = x0
    while a < x1 - 0.05:
        w = rnd.uniform(0.15, 0.45)
        b = min(a + w, x1)
        slab_tri("Details", [P(a, z0), P(b, z0), P(rnd.uniform(a, b), z0 + rnd.uniform(0.1, 0.5))], m)
        a = b + rnd.uniform(0.0, 0.3)
    # Top teeth.
    a = x0
    while a < x1 - 0.05:
        w = rnd.uniform(0.2, 0.6)
        b = min(a + w, x1)
        slab_tri("Details", [P(b, z1), P(a, z1), P(rnd.uniform(a, b), z1 - rnd.uniform(0.15, 0.7))], m)
        a = b + rnd.uniform(0.1, 0.5)
    # A side spike.
    s = rnd.choice((x0, x1))
    d = 0.35 if s == x0 else -0.35
    zm = (z0 + z1) / 2
    slab_tri("Details", [P(s, zm - 0.5), P(s, zm + 0.4), P(s + d, zm + rnd.uniform(-0.2, 0.2))], m)
