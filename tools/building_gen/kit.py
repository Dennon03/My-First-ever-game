"""Building kit for Blender: textured boxes and extrusions, UVs mapped in metres.

Conventions (Blender, Z up): the building's FRONT faces -Y (that is +Z in Godot).
Origin = centre of the footprint at ground level (z = 0). Walls run 1 m below
ground so uneven pads never show a gap.

Geometry is collected into a few named groups (one Blender object each, e.g.
"Walls", "Roof", "Details", "Signs"); finish() builds the objects, a
"Collision-colonly" object for Godot, saves the .blend and exports the glTF.
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
TEX = os.path.join(ROOT, "assets", "buildings", "textures")
OUT = os.path.join(ROOT, "assets", "buildings")
BLEND = os.path.join(HERE, "blend")
SIZES = json.load(open(os.path.join(TEX, "sizes.json")))

# How a texture lines up on a face: tile size comes from sizes.json.
#   "world": repeats every tile size, anchored to world position (seamless across parts)
#   "fit":   whole steps of the tile across each face (windows end at bay and floor lines);
#            step = fraction of the sheet that may be used (0.5 = one bay of a 2-bay sheet)
#   "stretch": exactly once across the face (signs)
FIT = {"_win": (0.5, 0.5), "concrete_ribbon": (0.5, 0.5), "glass_curtain": (0.25, 0.5),
       "storefront": (0.5, 1.0), "garage_door": (1.0, 1.0)}

UP = Vector((0, 0, 1))
_parts = {}          # group -> {"bm": BMesh, "mats": [Material]}
_colliders = []      # (x0, y0, z0, x1, y1, z1)
_collide_polys = []  # extra collision polygons (ramps, sloped roofs)
_mats = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _parts.clear()
    _colliders.clear()
    _collide_polys.clear()
    _mats.clear()


# ------------------------------------------------------------------ materials

def _image(name, non_color=False):
    path = os.path.join(TEX, name + ".png")
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    return img


def mat(tex=None, color=None, rough=0.8, metal=0.0, emit=None, name=None, cutout=False):
    """Material from a shared texture (optionally tinted by color) or a flat colour.
    cutout=True: the texture's alpha cuts holes (glTF alphaMode MASK), double-sided."""
    key = name or (tex or "flat") + ("" if color is None else "_%02x%02x%02x" % tuple(int(c * 255) for c in color[:3]))
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if tex:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = _image(tex)
        if t.image is None:
            raise FileNotFoundError(tex)
        t.location = (-700, 300)
        if color is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1.0
            nt.links.new(t.outputs["Color"], mix.inputs[6])
            mix.inputs[7].default_value = (*color[:3], 1)
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if cutout:
            rnd = nt.nodes.new("ShaderNodeMath"); rnd.operation = "ROUND"
            nt.links.new(t.outputs["Alpha"], rnd.inputs[0])
            nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
            m.use_backface_culling = False
        n_img = _image(tex + "_n", True)
        if n_img:
            tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = n_img; tn.location = (-700, -200)
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (-300, -200)
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        rm_img = _image(tex + "_rm", True)
        if rm_img:
            tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = rm_img; tr.location = (-700, 0)
            sep = nt.nodes.new("ShaderNodeSeparateColor"); sep.location = (-400, 0)
            nt.links.new(tr.outputs["Color"], sep.inputs["Color"])
            nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
            nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
        m["tile"] = SIZES[tex]
        mode = "stretch" if tex.startswith("signs/") else "world"
        for k, step in FIT.items():
            if (k.startswith("_") and tex.endswith(k)) or tex == k:
                mode = "fit"
                m["step"] = step
        m["mode"] = mode
    else:
        bsdf.inputs["Base Color"].default_value = (*(color or (0.7, 0.7, 0.7))[:3], 1)
        m["tile"] = [1, 1]
        m["mode"] = "world"
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit[:3], 1)
        bsdf.inputs["Emission Strength"].default_value = 1.0
    _mats[key] = m
    return m


# Common materials, created on first use.
def M(name):
    table = {
        "concrete": lambda: mat("concrete"),
        "concrete_plain": lambda: mat("concrete_plain"),
        "roof": lambda: mat("roof", rough=0.9),
        "gravel": lambda: mat("roof_gravel", rough=0.95),
        "shingles": lambda: mat("shingles", rough=0.9),
        "metal": lambda: mat("painted_metal", (0.75, 0.76, 0.76)),
        "metal_dark": lambda: mat("painted_metal", (0.22, 0.23, 0.24)),
        "metal_white": lambda: mat("painted_metal", (0.95, 0.95, 0.93)),
        "glass": lambda: mat(None, (0.08, 0.11, 0.12), rough=0.05, metal=0.3, name="dark_glass"),
        "dark": lambda: mat(None, (0.03, 0.03, 0.03), rough=1.0, name="void"),
        "storefront": lambda: mat("storefront"),
        "garage_door": lambda: mat("garage_door"),
        "glass_curtain": lambda: mat("glass_curtain"),
        "light": lambda: mat(None, (1.0, 0.95, 0.8), rough=0.4, emit=(1.0, 0.9, 0.7), name="lamp"),
        "chainlink": lambda: mat("chainlink", rough=0.5, metal=0.7, cutout=True),
    }
    return table[name]()


def sign_mat(name):
    return mat("signs/" + name, rough=0.6)


# ------------------------------------------------------------------ geometry core

def _part(group):
    if group not in _parts:
        _parts[group] = {"bm": bmesh.new(), "mats": []}
    return _parts[group]


def face(group, pts, m, frame=None):
    """Add a polygon (list of 3D points, counter-clockwise seen from outside).
    group None = collision only."""
    if group is None:
        _collide_polys.append([tuple(q) for q in pts])
        return None
    p = _part(group)
    bm = p["bm"]
    if m not in p["mats"]:
        p["mats"].append(m)
    verts = [bm.verts.new(Vector(q)) for q in pts]
    f = bm.faces.new(verts)
    f.material_index = p["mats"].index(m)
    _uv(bm, f, m, frame)
    return f


def _uv(bm, f, m, frame):
    uv = bm.loops.layers.uv.verify()
    pts = [l.vert.co for l in f.loops]
    n = (pts[1] - pts[0]).cross(pts[2] - pts[1])
    if n.length < 1e-9:
        n = Vector((0, 0, 1))
    n.normalize()
    if abs(n.z) > 0.98:
        right, upv = Vector((1, 0, 0)), Vector((0, 1, 0))
    else:
        right = (-n).cross(UP).normalized()
        upv = n.cross(right).normalized()
    us = [q.dot(right) for q in pts]
    vs = [q.dot(upv) for q in pts]
    tw, th = m.get("tile", [1, 1])
    mode = m.get("mode", "world")
    if frame is not None:            # explicit rectangle on the face: (u0, v0, u1, v1) in metres
        u0, v0, u1, v1 = frame
    else:
        u0, v0, u1, v1 = min(us), min(vs), max(us), max(vs)
    for l, u, v in zip(f.loops, us, vs):
        if mode == "stretch":
            l[uv].uv = ((u - u0) / max(u1 - u0, 1e-6), (v - v0) / max(v1 - v0, 1e-6))
        elif mode == "fit":
            su, sv = m["step"]
            nu = max(round((u1 - u0) / (tw * su)), 1) * su
            nv = max(round((v1 - v0) / (th * sv)), 1) * sv
            l[uv].uv = ((u - u0) / max(u1 - u0, 1e-6) * nu, (v - v0) / max(v1 - v0, 1e-6) * nv)
        else:
            l[uv].uv = (u / tw, v / th)


def box(group, x0, y0, z0, x1, y1, z1, side, top=None, bottom=False, sides=None, fit_from=None):
    """Axis-aligned box. side = wall material, top = roof material (default side).
    sides: per-face overrides {"-y": mat, "+y": .., "-x": .., "+x": .., "top": ..}.
    fit_from: z where "fit" textures start (default z0) - e.g. 0 so windows ignore the
    part buried in the ground."""
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    sides = sides or {}
    top = sides.get("top", top or side)
    a, b, c, d = (x0, y0), (x1, y0), (x1, y1), (x0, y1)
    zf = z0 if fit_from is None else fit_from
    walls = [("-y", a, b), ("+x", b, c), ("+y", c, d), ("-x", d, a)]
    for key, p, q in walls:
        m = sides.get(key, side)
        if m is None:
            continue
        pts = [(p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)]
        fr = None
        if m.get("mode") == "fit" and zf != z0:
            f = face(group, pts, m)
            _refit(f, group, m, zf, z1)
            continue
        face(group, pts, m, fr)
    if top is not None:
        face(group, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top)
    if bottom:
        face(group, [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], side)


def _refit(f, group, m, zf, z1):
    """Re-map a fit face so the pattern starts at height zf (below it just continues)."""
    bm = _part(group)["bm"]
    uv = bm.loops.layers.uv.verify()
    pts = [l.vert.co for l in f.loops]
    n = (pts[1] - pts[0]).cross(pts[2] - pts[1]).normalized()
    right = (-n).cross(UP).normalized()
    us = [q.dot(right) for q in pts]
    u0, u1 = min(us), max(us)
    tw, th = m["tile"]
    su, sv = m["step"]
    nu = max(round((u1 - u0) / (tw * su)), 1) * su
    nv = max(round((z1 - zf) / (th * sv)), 1) * sv
    for l, u in zip(f.loops, us):
        l[uv].uv = ((u - u0) / max(u1 - u0, 1e-6) * nu, (l.vert.co.z - zf) / max(z1 - zf, 1e-6) * nv)


def mass(x0, y0, x1, y1, z1, wall, roof=None, z0=-1.0, group="Walls", sides=None, collide=True):
    """A building volume from below ground to z1, windows fitted from ground level up."""
    box(group, x0, y0, z0, x1, y1, z1, wall, roof or M("roof"), sides=sides, fit_from=max(z0, 0.0))
    if collide:
        collider(x0, y0, z0, x1, y1, z1)


def extrude(group, profile, axis, a0, a1, m, cap=None, collide=False):
    """Extrude a 2D profile along axis 'x', 'y' or 'z' from a0 to a1.
    For 'x' the profile is (y, z); for 'y' it is (x, z); for 'z' it is (x, y).
    collide=True also adds the solid to the collision shape."""
    if collide:
        extrude(None, profile, axis, a0, a1, None)
    def p3(q, a):
        if axis == "x":
            return (a, q[0], q[1])
        if axis == "y":
            return (q[0], a, q[1])
        return (q[0], q[1], a)
    a0, a1 = min(a0, a1), max(a0, a1)
    area = sum(profile[i][0] * profile[(i + 1) % len(profile)][1] - profile[(i + 1) % len(profile)][0] * profile[i][1]
               for i in range(len(profile)))
    if area < 0:
        profile = profile[::-1]
    n = len(profile)
    flip = axis == "y"           # the (x, z) plane faces -y, so windings reverse
    for i in range(n):
        q, r = profile[i], profile[(i + 1) % n]
        pts = [p3(q, a0), p3(r, a0), p3(r, a1), p3(q, a1)]
        face(group, pts[::-1] if flip else pts, m)
    capm = cap or m
    start = [p3(q, a0) for q in profile]
    end = [p3(q, a1) for q in profile]
    face(group, start if flip else start[::-1], capm)
    face(group, end[::-1] if flip else end, capm)


def cyl(group, x, y, z0, z1, r, m, seg=12, cap=None):
    pts = [(x + r * math.cos(2 * math.pi * i / seg), y + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    for i in range(seg):
        a, b = pts[i], pts[(i + 1) % seg]
        face(group, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], m)
    face(group, [(p[0], p[1], z1) for p in pts], cap or m)


def ramp(x0, x1, y0, y1, z0, z1, thick=0.3, m=None, group="Walls"):
    """Walkable slab rising from (y0, z0) to (y1, z1) between x0 and x1, with collision."""
    prof = [(y0, z0), (y1, z1), (y1, z1 - thick), (y0, z0 - thick)]
    extrude(group, prof, "x", x0, x1, m or M("concrete_plain"), collide=True)


def gable(x0, x1, y0, y1, z, rise, roof, end, group="Roof", over=0.4):
    """Pitched roof with its ridge along x; end = material of the triangular gables."""
    ym = (y0 + y1) / 2
    extrude(group, [(y0, z), (y1, z), (ym, z + rise)], "x", x0, x1, end)
    t = 0.12
    for s in (-1, 1):   # roof planes overhang the walls
        ye = y0 - over if s < 0 else y1 + over
        ze = z - over * rise / (ym - y0)
        prof = [(ye, ze), (ym, z + rise), (ym, z + rise + t), (ye, ze + t)]
        extrude(group, prof, "x", x0 - over, x1 + over, roof, M("metal_dark"))
    face(None, [(x0, y0, z), (x1, y0, z), (x1, ym, z + rise), (x0, ym, z + rise)], None)
    face(None, [(x1, y1, z), (x0, y1, z), (x0, ym, z + rise), (x1, ym, z + rise)], None)


def railing(x0, y0, x1, y1, z, h=1.0, m=None, group="Details", spacing=1.5):
    """Straight railing from (x0, y0) to (x1, y1) at floor height z."""
    m = m or M("metal_dark")
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(int(L / spacing), 1)
    t = 0.05
    for i in range(n + 1):
        px, py = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        box(group, px - t, py - t, z, px + t, py + t, z + h, m)
    if abs(x1 - x0) >= abs(y1 - y0):
        box(group, x0, y0 - t, z + h - 0.06, x1, y0 + t, z + h + 0.02, m, bottom=True)
        box(group, x0, y0 - t / 2, z + 0.45, x1, y0 + t / 2, z + 0.5, m, bottom=True)
        collider(x0, y0 - t, z, x1, y0 + t, z + h)
    else:
        box(group, x0 - t, y0, z + h - 0.06, x0 + t, y1, z + h + 0.02, m, bottom=True)
        box(group, x0 - t / 2, y0, z + 0.45, x0 + t / 2, y1, z + 0.5, m, bottom=True)
        collider(x0 - t, y0, z, x0 + t, y1, z + h)


def fence(x0, y0, x1, y1, h=2.4, barbed=True, group="Details"):
    """Chain-link fence along a straight line, posts every 3 m, optional barbed wire on top."""
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(int(L / 3), 1)
    post = M("metal")
    for i in range(n + 1):
        px, py = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        box(group, px - 0.04, py - 0.04, -0.3, px + 0.04, py + 0.04, h + (0.5 if barbed else 0), post)
    t = 0.01
    if abs(x1 - x0) >= abs(y1 - y0):
        a, b = min(x0, x1), max(x0, x1)
        box(group, a, y0 - t, 0.05, b, y0 + t, h, M("chainlink"), sides={"top": None})
        box(group, a, y0 - 0.02, h - 0.04, b, y0 + 0.02, h, post, bottom=True)
        if barbed:
            for k in range(3):
                box(group, a, y0 - 0.12 * k - 0.01, h + 0.15 * (k + 1), b, y0 - 0.12 * k + 0.01, h + 0.15 * (k + 1) + 0.02, M("metal_dark"))
        collider(a, y0 - 0.05, 0, b, y0 + 0.05, h)
    else:
        a, b = min(y0, y1), max(y0, y1)
        box(group, x0 - t, a, 0.05, x0 + t, b, h, M("chainlink"), sides={"top": None})
        box(group, x0 - 0.02, a, h - 0.04, x0 + 0.02, b, h, post, bottom=True)
        if barbed:
            for k in range(3):
                box(group, x0 - 0.12 * k - 0.01, a, h + 0.15 * (k + 1), x0 - 0.12 * k + 0.01, b, h + 0.15 * (k + 1) + 0.02, M("metal_dark"))
        collider(x0 - 0.05, a, 0, x0 + 0.05, b, h)


def collider(x0, y0, z0, x1, y1, z1):
    _colliders.append((min(x0, x1), min(y0, y1), z0, max(x0, x1), max(y0, y1), z1))


# ------------------------------------------------------------------ architecture helpers

def parapet(x0, y0, x1, y1, z, h=1.0, t=0.3, wall=None, cap=None, group="Walls"):
    """Low wall around a flat roof, with a metal or concrete cap."""
    cap = cap or M("concrete_plain")
    for a in [(x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t), (x1 - t, y0 + t, x1, y1 - t)]:
        box(group, a[0], a[1], z, a[2], a[3], z + h, wall, cap)


def ring(x0, y0, x1, y1, z, h, out, m, group="Details", inset=0.3):
    """Hollow rectangular ring hugging a volume's walls: sticks out by `out`, reaches
    `inset` into the wall, so it never covers the roof inside."""
    a0, b0, a1, b1 = x0 - out, y0 - out, x1 + out, y1 + out
    i0, j0, i1, j1 = x0 + inset, y0 + inset, x1 - inset, y1 - inset
    for q in [(a0, b0, a1, j0), (a0, j1, a1, b1), (a0, j0, i0, j1), (i1, j0, a1, j1)]:
        box(group, q[0], q[1], z, q[2], q[3], z + h, m, bottom=True)


def cornice(x0, y0, x1, y1, z, out=0.35, h=0.45, m=None, group="Details"):
    ring(x0, y0, x1, y1, z, h, out, m or M("concrete_plain"), group)


def band(x0, y0, x1, y1, z, h=0.3, out=0.08, m=None, group="Details"):
    """Thin horizontal band (string course) around a volume."""
    ring(x0, y0, x1, y1, z, h, out, m or M("concrete_plain"), group)


def awning(x0, x1, y, z, depth=1.6, drop=0.7, m=None, group="Details"):
    """Sloped shop awning on a -Y facing wall at plane y, top edge at height z."""
    m = m or mat("awning_red")
    t = 0.06
    prof = [(y, z), (y - depth, z - drop), (y - depth, z - drop - 0.35), (y - depth + t, z - drop - 0.35),
            (y - depth + t, z - drop + t), (y, z - t)]
    extrude(group, prof, "x", x0, x1, m)


def flat_canopy(x0, y0, x1, y1, z, thick=0.5, m=None, under=None, group="Details", posts=None, post_r=0.18):
    m = m or M("metal_white")
    box(group, x0, y0, z, x1, y1, z + thick, m, sides={"top": M("roof")}, bottom=False)
    face(group, [(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)], under or m)
    for px, py in posts or []:
        cyl(group, px, py, -0.5, z, post_r, M("metal"))
        collider(px - post_r, py - post_r, 0, px + post_r, py + post_r, z)


def sign(name, x, y, z, w=None, h=None, facing="-y", depth=0.18, group="Signs", back=None):
    """Sign board centred on (x, z) with its face on the plane y (for -y/+y) or x (for -x/+x).
    Sized from sizes.json when w/h are omitted."""
    sw, sh = SIZES["signs/" + name]
    w, h = w or sw, h or sh
    sm = sign_mat(name)
    back = back or M("metal_dark")
    if facing in ("-y", "+y"):
        s = -1 if facing == "-y" else 1
        yf, yb = y + s * depth, y
        box(group, x - w / 2, min(yf, yb), z - h / 2, x + w / 2, max(yf, yb), z + h / 2, back,
            sides={facing: sm}, bottom=True)
    else:
        s = -1 if facing == "-x" else 1
        xf, xb = x + s * depth, x
        box(group, min(xf, xb), y - w / 2, z - h / 2, max(xf, xb), y + w / 2, z + h / 2, back,
            sides={facing: sm}, bottom=True)


def door(x, y, w=2.0, h=2.6, facing="-y", group="Details"):
    """Glass door with a metal frame, standing slightly proud of a wall plane."""
    fm, g = M("metal_dark"), M("glass")
    s = -1 if facing in ("-y", "-x") else 1
    if facing in ("-y", "+y"):
        box(group, x - w / 2 - 0.1, min(y, y + s * 0.08), 0, x + w / 2 + 0.1, max(y, y + s * 0.08), h + 0.1, fm, sides={facing: g})
    else:
        box(group, min(x, x + s * 0.08), y - w / 2 - 0.1, 0, max(x, x + s * 0.08), y + w / 2 + 0.1, h + 0.1, fm, sides={facing: g})


def hvac(x, y, z, w=2.4, d=1.6, h=1.2, group="Roof"):
    box(group, x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h, M("metal"))
    cyl(group, x + w / 4, y, z + h, z + h + 0.15, min(w, d) * 0.3, M("metal_dark"), 10)


def roof_units(x0, y0, x1, y1, z, count, seed=1, group="Roof"):
    """Scatter rooftop AC units inside a roof rectangle (deterministic)."""
    import random
    r = random.Random(seed)
    for _ in range(count):
        w, d = r.choice([(2.4, 1.6), (3.0, 2.0), (1.6, 1.2)])
        x = r.uniform(x0 + 2 + w / 2, x1 - 2 - w / 2)
        y = r.uniform(y0 + 2 + d / 2, y1 - 2 - d / 2)
        hvac(x, y, z, w, d, 1.1, group)


def stairs_up(x0, x1, y_front, z_top, step=0.17, tread=0.32, m=None, group="Details"):
    """Steps rising toward +Y, ending at plane y_front and height z_top."""
    m = m or M("concrete_plain")
    n = max(round(z_top / step), 1)
    for i in range(n):
        box(group, x0, y_front - (n - i) * tread, -0.3, x1, y_front, (i + 1) * z_top / n, m)


def bollards(points, r=0.15, h=0.9, group="Details"):
    for x, y in points:
        cyl(group, x, y, -0.2, h, r, mat("painted_metal", (0.85, 0.7, 0.1)), 8)


# ------------------------------------------------------------------ finish

def finish(name, meta=None):
    """Build objects, collision, save .blend and export assets/buildings/<name>/<name>.gltf."""
    objs = []
    for group, p in _parts.items():
        me = bpy.data.meshes.new(group)
        bm = p["bm"]
        bm.to_mesh(me)
        bm.free()
        for m in p["mats"]:
            me.materials.append(m)
        ob = bpy.data.objects.new(group, me)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    if _colliders or _collide_polys:
        bm = bmesh.new()
        for poly in _collide_polys:
            bm.faces.new([bm.verts.new(q) for q in poly])
        for x0, y0, z0, x1, y1, z1 in _colliders:
            v = [bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
            for q in [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]:
                bm.faces.new([v[i] for i in q])
        me = bpy.data.meshes.new("Collision")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("Collision-colonly", me)
        ob.display_type = "WIRE"
        ob.hide_render = True
        bpy.context.scene.collection.objects.link(ob)
    _parts.clear()
    _colliders.clear()
    _collide_polys.clear()

    # Footprint and height of the visible building (for the city planner).
    lo = Vector((1e9, 1e9, 1e9)); hi = -lo
    for ob in objs:
        for v in ob.data.vertices:
            lo = Vector(map(min, lo, v.co)); hi = Vector(map(max, hi, v.co))
    info = {"name": name, "min": [lo.x, lo.y], "max": [hi.x, hi.y], "height": hi.z}
    info.update(meta or {})
    bpy.context.scene["building"] = json.dumps(info)

    os.makedirs(BLEND, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, name + ".blend"), compress=True, relative_remap=True)
    export(name)
    return info


def export(name):
    """Export the open scene to assets/buildings/<name>/<name>.gltf. The glTF points at the
    shared textures in assets/buildings/textures/ (the exporter's own copies go to a
    temporary folder that is removed, so the shared files are never rewritten)."""
    import shutil
    out_dir = os.path.join(OUT, name)
    os.makedirs(out_dir, exist_ok=True)
    tmp = "_tex_export"
    path = os.path.join(out_dir, name + ".gltf")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLTF_SEPARATE",
        export_texture_dir=tmp, export_image_format="AUTO", export_apply=True,
        export_yup=True, export_materials="EXPORT", export_cameras=False, export_lights=False,
        export_animations=False, export_extras=False)
    shutil.rmtree(os.path.join(out_dir, tmp), ignore_errors=True)
    shared = {}
    for dirpath, _, files in os.walk(TEX):
        for f in files:
            shared[f] = os.path.relpath(os.path.join(dirpath, f), out_dir).replace(os.sep, "/")
    doc = json.load(open(path))
    for img in doc.get("images", []):
        base = os.path.basename(img.get("uri", ""))
        if base not in shared:
            raise FileNotFoundError("Texture %s is not in assets/buildings/textures" % base)
        img["uri"] = shared[base]
    json.dump(doc, open(path, "w"), indent=1)
    print("exported", name)
