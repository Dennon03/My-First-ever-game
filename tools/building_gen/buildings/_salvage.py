"""Shared materials and shapes for the salvage-loop models (machines, cart, backpack,
trash cubes and the junk the depot's last residents left behind).
Not a model itself (build.py skips names starting with "_")."""
import math

from kit import *
from mathutils import Vector


def mats():
    return {
        "yel": mat("painted_metal", (0.92, 0.68, 0.08), name="safety_yellow"),
        "steel": mat("painted_metal", (0.20, 0.23, 0.25), name="frame_steel"),
        "dark": M("metal_dark"),
        "galv": mat("painted_metal", (0.62, 0.64, 0.63), name="galvanised"),
        "rust": mat("painted_metal", (0.45, 0.28, 0.16), name="rust"),
        "chev": mat("hazard_chevron"),
        "tread": mat("tread_plate"),
        "rubber": mat(None, (0.03, 0.03, 0.03), rough=0.9, name="rubber"),
        "void": M("dark"),
        "olive": mat("painted_metal", (0.30, 0.34, 0.26), name="olive_drab"),
    }


def pipe_x(group, y, z, x0, x1, r, m, seg=10):
    extrude(group, [(y + r * math.cos(a), z + r * math.sin(a)) for a in [i * 2 * math.pi / seg for i in range(seg)]],
            "x", x0, x1, m)


def pipe_y(group, x, z, y0, y1, r, m, seg=10):
    extrude(group, [(x + r * math.cos(a), z + r * math.sin(a)) for a in [i * 2 * math.pi / seg for i in range(seg)]],
            "y", y0, y1, m)


def tube(group, pts, r, m, seg=8):
    """Round hose through a polyline of 3D points, a ball at each bend."""
    for p, q in zip(pts, pts[1:]):
        p, q = Vector(p), Vector(q)
        ax = (q - p).normalized()
        u = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized()
        v = ax.cross(u)
        ring = [[c + (u * math.cos(a) + v * math.sin(a)) * r for a in [i * 2 * math.pi / seg for i in range(seg)]]
                for c in (p, q)]
        for i in range(seg):
            j = (i + 1) % seg
            quad = [ring[0][i], ring[0][j], ring[1][j], ring[1][i]]
            n = (quad[1] - quad[0]).cross(quad[2] - quad[1])
            out = (quad[0] + quad[2]) / 2 - (p + q) / 2
            face(group, [tuple(c) for c in (quad if n.dot(out) > 0 else quad[::-1])], m)
    for c in pts[1:-1]:
        cyl(group, c[0], c[1], c[2] - r, c[2] + r, r * 1.05, m, seg)


def cone(group, base, tip_dir, length, r0, r1, m, seg=12, cap=True):
    """Truncated cone from `base` along `tip_dir`, radius r0 -> r1. Open at the far end
    unless cap (a nozzle mouth stays open; the inside is drawn too)."""
    p = Vector(base)
    ax = Vector(tip_dir).normalized()
    q = p + ax * length
    u = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized()
    v = ax.cross(u)
    angs = [i * 2 * math.pi / seg for i in range(seg)]
    a = [p + (u * math.cos(t) + v * math.sin(t)) * r0 for t in angs]
    b = [q + (u * math.cos(t) + v * math.sin(t)) * r1 for t in angs]
    for i in range(seg):
        j = (i + 1) % seg
        quad = [a[i], a[j], b[j], b[i]]
        n = (quad[1] - quad[0]).cross(quad[2] - quad[1])
        out = (quad[0] + quad[2]) / 2 - (p + q) / 2
        quad = quad if n.dot(out) > 0 else quad[::-1]
        face(group, [tuple(c) for c in quad], m)
        face(group, [tuple(c) for c in quad[::-1]], m)          # inside of the mouth
    if cap:
        face(group, [tuple(c) for c in b], m)


def ring_flat(group, x, y, z0, z1, r_out, r_in, m, seg=16, inner=None):
    """Upright annulus (a tyre lying flat, a collar): outer wall, inner wall, top, bottom."""
    angs = [i * 2 * math.pi / seg for i in range(seg)]
    o = [(x + r_out * math.cos(t), y + r_out * math.sin(t)) for t in angs]
    n = [(x + r_in * math.cos(t), y + r_in * math.sin(t)) for t in angs]
    for i in range(seg):
        j = (i + 1) % seg
        face(group, [(o[i][0], o[i][1], z0), (o[j][0], o[j][1], z0), (o[j][0], o[j][1], z1), (o[i][0], o[i][1], z1)], m)
        face(group, [(n[j][0], n[j][1], z0), (n[i][0], n[i][1], z0), (n[i][0], n[i][1], z1), (n[j][0], n[j][1], z1)], inner or m)
        face(group, [(o[i][0], o[i][1], z1), (o[j][0], o[j][1], z1), (n[j][0], n[j][1], z1), (n[i][0], n[i][1], z1)], m)
        face(group, [(n[i][0], n[i][1], z0), (n[j][0], n[j][1], z0), (o[j][0], o[j][1], z0), (o[i][0], o[i][1], z0)], m)


def straps(group, h, m, count=1, w=0.04, out=0.008):
    """Steel strapping bands around a cube of half size h centred on the origin."""
    offs = [0.0] if count == 1 else [-h * 0.45, h * 0.45]
    for o in offs:
        # around x (over top, under bottom, down the +-y faces)
        box(group, o - w / 2, -h - out, -h - out, o + w / 2, h + out, h + out, m, bottom=True)
        # around y
        box(group, -h - out, o - w / 2, -h - out, h + out, o + w / 2, h + out, m, bottom=True)
