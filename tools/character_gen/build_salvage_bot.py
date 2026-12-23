"""Builds the salvage bot: model, rig, baked textures, animations, .blend and .glb.

Run from the project folder (REPLACES salvage_bot.blend and salvage_bot.glb,
including any edits made by hand in Blender):
  "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup -P tools/character_gen/build_salvage_bot.py

The robot faces -Y in Blender, which is +Z in Godot. L is the robot's own left (+X).
Walk covers 1.17 m/s and Run 5 m/s at normal playback speed, without foot sliding
(the carry clips use the same gaits). Pickup (from the floor), PickupMid (from table
height) and PickupOverhead play once; the hands close on the item at 45%, 45% and 33%.
While carrying, Godot's arm IK puts the hands on the item (scripts/salvage/salvage_tool.gd).
"""
import bpy, math, os, random
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "assets", "characters", "salvage_bot")
TEX = 2048
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30

# --- Materials: painted metal with edge wear and grime, baked to textures later ---
def make_mat(name, color, metal, rough, under=None, stripes=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new

    def math_node(op, a, b=None, clamp=False):
        n = N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]

    def noise(scale, detail=6):
        n = N("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        L(coord.outputs["Object"], n.inputs["Vector"])
        return n.outputs["Fac"]

    def ramp(v, lo, hi):
        n = N("ShaderNodeMapRange"); n.clamp = True
        n.inputs["From Min"].default_value = lo; n.inputs["From Max"].default_value = hi
        L(v, n.inputs["Value"])
        return n.outputs["Result"]

    def mix(f, a, b):
        n = N("ShaderNodeMix"); n.data_type = "RGBA"
        L(f, n.inputs[0])
        for sock, v in ((n.inputs[6], a), (n.inputs[7], b)):
            if hasattr(v, "links"): L(v, sock)
            else: sock.default_value = (*v, 1)
        return n.outputs[2]

    coord = N("ShaderNodeTexCoord")
    geo = N("ShaderNodeNewGeometry")
    bev = N("ShaderNodeBevel"); bev.samples = 8; bev.inputs["Radius"].default_value = 0.012
    dot = N("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L(bev.outputs["Normal"], dot.inputs[0]); L(geo.outputs["Normal"], dot.inputs[1])
    edge = math_node("SUBTRACT", 1.0, dot.outputs["Value"])
    ao = N("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.10
    grime = ramp(math_node("ADD", math_node("SUBTRACT", 1.0, ao.outputs["AO"]),
                 math_node("MULTIPLY", noise(9), 0.5)), 0.45, 0.95)
    # Chips = noise threshold that gets easier to pass near edges.
    chips = ramp(math_node("ADD", noise(22, 9), math_node("MULTIPLY", edge, 1.6)), 0.64, 0.67)
    rust = ramp(noise(6, 8), 0.50, 0.62)
    tone = ramp(noise(3, 3), 0.3, 0.7)
    base = mix(tone, tuple(c * 0.72 for c in color), color)
    if stripes:
        w = N("ShaderNodeTexWave"); w.bands_direction = "DIAGONAL"
        w.inputs["Scale"].default_value = 5.0
        L(coord.outputs["Object"], w.inputs["Vector"])
        base = mix(ramp(w.outputs["Fac"], 0.48, 0.52), (0.025, 0.025, 0.025), base)
    if under:
        bare = mix(rust, under, (0.16, 0.055, 0.018))
        col = mix(chips, base, bare)
        metal_out = math_node("MULTIPLY", chips, math_node("SUBTRACT", 0.85, math_node("MULTIPLY", rust, 0.7)))
        metal_out = math_node("ADD", metal_out, metal, True)
    elif metal > 0.5:
        rf = math_node("MULTIPLY", rust, 0.75)
        col = mix(rf, base, (0.17, 0.065, 0.025))
        metal_out = math_node("SUBTRACT", metal, math_node("MULTIPLY", rf, 0.7))
    else:
        col = base
        metal_out = math_node("ADD", metal, 0.0)
    col = mix(math_node("MULTIPLY", grime, 0.75), col, (0.035, 0.026, 0.017))
    rough_out = math_node("ADD", rough, math_node("ADD",
        math_node("MULTIPLY", grime, 0.25), math_node("MULTIPLY", math_node("SUBTRACT", noise(30), 0.5), 0.3)), True)
    orm = N("ShaderNodeCombineColor")
    ao2 = math_node("POWER", ao.outputs["AO"], 0.8)
    for i, v in enumerate((ao2, rough_out, metal_out)): L(v, orm.inputs[i])
    emit = N("ShaderNodeEmission"); out = N("ShaderNodeOutputMaterial")
    L(emit.outputs[0], out.inputs[0])
    m["_bake"] = True
    BAKE[name] = (m, emit, col, orm.outputs[0])
    return m

BAKE = {}
STEEL = (0.36, 0.34, 0.31)
make_mat("orange", (0.50, 0.135, 0.028), 0.0, 0.55, STEEL)
make_mat("teal", (0.075, 0.20, 0.19), 0.0, 0.55, STEEL)
make_mat("cream", (0.48, 0.42, 0.29), 0.0, 0.6, STEEL)
make_mat("hazard", (0.62, 0.36, 0.03), 0.0, 0.55, STEEL, stripes=True)
make_mat("steel", (0.34, 0.33, 0.31), 0.85, 0.42)
make_mat("dark", (0.085, 0.085, 0.09), 0.6, 0.5)
make_mat("rubber", (0.022, 0.022, 0.024), 0.0, 0.8)
make_mat("glass", (0.012, 0.012, 0.014), 0.2, 0.08)

def glow_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[c * 0.25 for c in color], 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    b.inputs["Roughness"].default_value = 0.3
    return m
GLOW = {"eye": glow_mat("EyeGlow", (1.0, 0.27, 0.02), 1.8),
        "light": glow_mat("LampGlow", (1.0, 0.06, 0.015), 1.8)}
MATS = {k: v[0] for k, v in BAKE.items()} | GLOW

# --- Part builders. Every part is rigidly weighted to one bone. ---
PARTS = []
def finish(o, mat, bone, bevel, seg=2):
    o.data.materials.clear(); o.data.materials.append(MATS[mat])
    if bevel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = seg
        b.limit_method = "ANGLE"; b.angle_limit = math.radians(40)
        bpy.ops.object.modifier_apply(modifier="b")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    for mod in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=mod.name)
    o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1.0, "REPLACE")
    PARTS.append(o)
    return o

def box(c, s, mat, bone, bevel=0.012, top=(1, 1), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    for v in o.data.vertices:
        t = top if v.co.z > 0 else (1, 1)
        v.co = Vector((v.co.x * s[0] * t[0], v.co.y * s[1] * t[1], v.co.z * s[2]))
    o.location = c; o.rotation_euler = [math.radians(a) for a in rot]
    return finish(o, mat, bone, bevel)

def cyl(a, b, r, mat, bone, bevel=0.006, n=24, r2=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    o = bpy.context.object
    o.location = (a + b) / 2
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return finish(o, mat, bone, bevel)

def ball(c, r, mat, bone, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=r)
    o = bpy.context.object; o.location = c; o.scale = scale
    return finish(o, mat, bone, 0)

def ring(c, axis, R, r, mat, bone):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=32, minor_segments=8)
    o = bpy.context.object; o.location = c
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector(axis).to_track_quat("Z", "Y")
    return finish(o, mat, bone, 0)

def tube(pts, r, mat, bone):
    cu = bpy.data.curves.new("tube", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 2; cu.resolution_u = 8
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for p, co in zip(sp.bezier_points, pts):
        p.co = co; p.handle_left_type = p.handle_right_type = "AUTO"
    o = bpy.data.objects.new("tube", cu); scene.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")
    return finish(bpy.context.object, mat, bone, 0)

def bolts(pts, axis, bone, r=0.009):
    ax = Vector(axis).normalized()
    for p in pts:
        p = Vector(p); cyl(p - ax * 0.004, p + ax * 0.007, r, "steel", bone, 0.002, 6)

# --- Pelvis and torso ---
box((0, 0, 0.93), (0.27, 0.19, 0.12), "dark", "hips", 0.02)
box((0, -0.095, 0.915), (0.13, 0.04, 0.15), "hazard", "hips", 0.01, rot=(0, 0, 0))
box((0, 0.10, 0.925), (0.16, 0.035, 0.12), "steel", "hips")
for s in (1, -1):
    cyl((s * 0.10, 0, 0.92), (s * 0.20, 0, 0.92), 0.066, "steel", "hips")
for z, r in ((0.995, 0.088), (1.025, 0.095), (1.055, 0.10)):
    cyl((0, 0, z - 0.011), (0, 0, z + 0.011), r, "rubber", "spine", 0.008)
cyl((0, 0, 0.96), (0, 0, 1.10), 0.07, "dark", "spine")
box((0, 0, 1.245), (0.31, 0.24, 0.32), "orange", "spine", 0.03, top=(1.32, 1.08))
box((-0.085, -0.134, 1.30), (0.17, 0.03, 0.15), "teal", "spine", 0.008, rot=(-2, 0, 0))   # patched plate
bolts([(-0.155, -0.152, 1.36), (-0.015, -0.152, 1.36), (-0.155, -0.150, 1.24), (-0.015, -0.150, 1.24)], (0, -1, 0), "spine")
cyl((0.10, -0.10, 1.295), (0.10, -0.142, 1.295), 0.062, "dark", "spine")                   # power gauge
ring((0.10, -0.142, 1.295), (0, 1, 0), 0.057, 0.010, "steel", "spine")
cyl((0.10, -0.13, 1.295), (0.10, -0.146, 1.295), 0.036, "eye", "spine", 0.003)
for a in (0, 60, 120):
    d = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a)))) * 0.052
    c = Vector((0.10, -0.149, 1.295)); cyl(c - d, c + d, 0.005, "dark", "spine", 0, 6)
for i in range(4):
    box((0, -0.122, 1.205 - i * 0.032), (0.19, 0.028, 0.014), "dark", "spine", 0.004)      # vents
box((0, 0, 1.412), (0.30, 0.20, 0.035), "steel", "spine", 0.012)
box((0.03, -0.01, 1.425), (0.10, 0.205, 0.03), "hazard", "spine", 0.006)
# --- Backpack ---
box((0, 0.20, 1.27), (0.30, 0.16, 0.30), "cream", "spine", 0.025)
box((0, 0.285, 1.31), (0.20, 0.02, 0.15), "dark", "spine", 0.006)
for i in range(4): box((0, 0.297, 1.355 - i * 0.03), (0.17, 0.014, 0.012), "steel", "spine", 0.003)
for s, m in ((1, "teal"), (-1, "orange")):
    cyl((s * 0.095, 0.235, 1.03), (s * 0.095, 0.235, 1.155), 0.062, m, "spine", 0.02)
    ring((s * 0.095, 0.235, 1.10), (0, 0, 1), 0.062, 0.007, "steel", "spine")
cyl((-0.10, 0.19, 1.40), (-0.10, 0.19, 1.52), 0.030, "steel", "spine")                     # exhaust
cyl((-0.10, 0.19, 1.515), (-0.10, 0.19, 1.535), 0.036, "dark", "spine")
tube([(0.12, 0.16, 1.40), (0.17, 0.10, 1.50), (0.10, 0.05, 1.47), (0.06, 0.03, 1.43)], 0.013, "rubber", "spine")
tube([(0.14, 0.22, 1.18), (0.205, 0.12, 1.11), (0.15, 0.02, 1.10)], 0.014, "rubber", "spine")
cyl((-0.15, 0.07, 1.455), (0.15, 0.07, 1.455), 0.016, "dark", "spine")                     # roll bar
cyl((0.10, 0.22, 1.41), (0.10, 0.22, 1.46), 0.022, "dark", "spine")
cyl((0.10, 0.22, 1.45), (0.10, 0.25, 1.90), 0.006, "steel", "antenna", 0, 8, 0.003)
ball((0.10, 0.25, 1.90), 0.015, "light", "antenna")
# --- Head ---
cyl((0, 0, 1.40), (0, 0, 1.52), 0.048, "rubber", "head")
for z in (1.445, 1.475): ring((0, 0, z), (0, 0, 1), 0.05, 0.010, "dark", "head")
box((0, 0, 1.635), (0.30, 0.25, 0.25), "cream", "head", 0.035, top=(0.88, 0.88))
box((0, -0.105, 1.63), (0.26, 0.06, 0.19), "dark", "head", 0.02)
box((0, 0.0, 1.765), (0.22, 0.19, 0.03), "orange", "head", 0.01)
box((0, -0.125, 1.728), (0.27, 0.10, 0.025), "orange", "head", 0.008, rot=(10, 0, 0))      # brow
box((0, -0.10, 1.525), (0.20, 0.07, 0.045), "steel", "head", 0.012)                        # jaw
for i in range(5): box((-0.06 + i * 0.03, -0.137, 1.525), (0.012, 0.012, 0.028), "dark", "head", 0.002)
EX, EZ = 0.025, 1.632
cyl((EX, -0.10, EZ), (EX, -0.175, EZ), 0.082, "steel", "head")
ring((EX, -0.175, EZ), (0, 1, 0), 0.072, 0.011, "dark", "head")
cyl((EX, -0.16, EZ), (EX, -0.178, EZ), 0.063, "glass", "head", 0.003)
ball((EX, -0.172, EZ), 0.047, "eye", "head", (1, 0.45, 1))
cyl((-0.095, -0.12, 1.655), (-0.095, -0.15, 1.655), 0.024, "steel", "head")                # small sensor
ball((-0.095, -0.148, 1.655), 0.015, "light", "head", (1, 0.6, 1))
cyl((0.12, 0, 1.63), (0.172, 0, 1.63), 0.06, "steel", "head"); cyl((0.16, 0, 1.63), (0.182, 0, 1.63), 0.035, "dark", "head")
cyl((-0.12, 0, 1.63), (-0.165, 0, 1.63), 0.06, "orange", "head"); cyl((-0.15, 0, 1.63), (-0.176, 0, 1.63), 0.035, "dark", "head")
box((0.10, 0.02, 1.71), (0.09, 0.13, 0.025), "teal", "head", 0.005, rot=(0, 64, 0))        # welded patch
tube([(-0.12, 0.09, 1.58), (-0.15, 0.14, 1.51), (-0.09, 0.12, 1.43)], 0.012, "rubber", "head")
# --- Arms (hang straight down at rest) ---
SX = 0.285
for s, n in ((1, "L"), (-1, "R")):
    x = s * SX
    ua, fa, ha = "upper_arm_" + n, "forearm_" + n, "hand_" + n
    cyl((s * 0.16, 0, 1.355), (s * 0.25, 0, 1.355), 0.052, "dark", "spine")
    ball((x, 0, 1.355), 0.078, "steel", ua)
    cyl((x, 0, 1.34), (x, 0, 1.10), 0.038, "dark", ua)
    if n == "R":   # oversized salvaged pauldron on one side only
        box((x - 0.025, 0, 1.385), (0.19, 0.22, 0.13), "orange", ua, 0.03, top=(0.72, 0.8))
        box((x - 0.112, 0, 1.335), (0.02, 0.16, 0.10), "hazard", ua, 0.006)
        bolts([(x - 0.124, sy * 0.06, 1.36) for sy in (1, -1)], (-1, 0, 0), ua)
    else:
        box((x + 0.02, 0, 1.385), (0.14, 0.16, 0.085), "teal", ua, 0.025, top=(0.7, 0.8))
    box((x, 0, 1.215), (0.092, 0.10, 0.13), "teal" if n == "L" else "cream", ua, 0.018)
    cyl((x - 0.052, 0, 1.085), (x + 0.052, 0, 1.085), 0.052, "steel", ua)
    cyl((x, 0, 1.08), (x, 0, 0.83), 0.034, "dark", fa)
    if n == "R":
        box((x, 0, 0.945), (0.13, 0.14, 0.19), "orange", fa, 0.022, top=(0.85, 0.85))
        box((x - 0.07, 0, 0.945), (0.02, 0.075, 0.13), "steel", fa, 0.005)
    else:
        box((x, 0, 0.945), (0.105, 0.115, 0.18), "cream", fa, 0.02, top=(0.85, 0.85))
        cyl((x + 0.02, -0.06, 0.88), (x + 0.02, -0.06, 1.01), 0.018, "steel", fa)
    tube([(x, 0.045, 1.16), (x, 0.085, 1.085), (x, 0.06, 1.0)], 0.011, "rubber", fa)
    ring((x, 0, 0.835), (0, 0, 1), 0.042, 0.012, "rubber", fa)
    box((x, -0.005, 0.775), (0.062, 0.105, 0.09), "dark", ha, 0.015)
    for i in range(3):
        fy = -0.045 + i * 0.038
        box((x, fy, 0.71), (0.034, 0.030, 0.065), "steel", ha, 0.008)
        box((x - s * 0.012, fy, 0.66), (0.030, 0.027, 0.055), "dark", ha, 0.008, rot=(0, s * 18, 0))
    box((x - s * 0.035, -0.055, 0.745), (0.03, 0.032, 0.08), "steel", ha, 0.008, rot=(0, s * 22, 0))
# --- Legs ---
LX, HIP, KNEE, ANK = 0.135, 0.92, 0.52, 0.12
for s, n in ((1, "L"), (-1, "R")):
    x = s * LX
    th, sh, ft = "thigh_" + n, "shin_" + n, "foot_" + n
    cyl((x, 0, 0.91), (x, 0, KNEE), 0.044, "dark", th)
    cyl((x + s * 0.058, 0, 0.92), (x + s * 0.085, 0, 0.92), 0.05, "dark", th)
    box((x, -0.005, 0.74), (0.135, 0.145, 0.22), "orange" if n == "L" else "cream", th, 0.025, top=(1.1, 1.1))
    if n == "R":
        box((x - 0.078, 0, 0.74), (0.02, 0.09, 0.15), "teal", th, 0.006)
        bolts([(x - 0.09, 0, z) for z in (0.69, 0.79)], (-1, 0, 0), th)
    else:
        box((x + 0.085, 0.0, 0.72), (0.05, 0.11, 0.13), "dark", th, 0.012)                 # tool pouch
        box((x + 0.087, 0.0, 0.775), (0.056, 0.116, 0.03), "steel", th, 0.008)
    cyl((x - 0.062, 0, KNEE), (x + 0.062, 0, KNEE), 0.058, "steel", th)
    box((x, -0.062, KNEE), (0.10, 0.035, 0.12), "hazard" if n == "L" else "steel", sh, 0.012)
    cyl((x, 0, KNEE), (x, 0, ANK), 0.038, "dark", sh)
    box((x, 0.0, 0.32), (0.135, 0.15, 0.24), "orange" if n == "R" else "steel", sh, 0.025, top=(0.85, 0.88))
    box((x, -0.076, 0.31), (0.07, 0.02, 0.17), "cream" if n == "R" else "orange", sh, 0.006)
    cyl((x, 0.085, 0.20), (x, 0.085, 0.36), 0.020, "steel", sh)                            # piston
    cyl((x, 0.085, 0.34), (x, 0.06, 0.46), 0.011, "steel", sh, 0.002)
    ring((x, 0, 0.175), (0, 0, 1), 0.058, 0.016, "rubber", sh)
    cyl((x - 0.07, 0, ANK), (x + 0.07, 0, ANK), 0.046, "steel", ft)
    box((x, -0.02, 0.085), (0.155, 0.20, 0.11), "dark", ft, 0.02, top=(0.85, 0.8))
    box((x, -0.135, 0.075), (0.165, 0.15, 0.09), "orange" if n == "L" else "teal", ft, 0.03, top=(0.9, 0.75))
    box((x, 0.085, 0.075), (0.14, 0.05, 0.085), "steel", ft, 0.012)
    box((x, -0.05, 0.018), (0.175, 0.34, 0.036), "rubber", ft, 0.008)
    for i in range(5): box((x, -0.185 + i * 0.066, 0.012), (0.185, 0.03, 0.024), "rubber", ft, 0.004)

# --- Join, unwrap, bake ---
bpy.ops.object.select_all(action="DESELECT")
for o in PARTS: o.select_set(True)
bpy.context.view_layer.objects.active = PARTS[0]
bpy.ops.object.join()
body = bpy.context.object
body.name = body.data.name = "SalvageBot"
scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
for l in list(body.data.uv_layers): body.data.uv_layers.remove(l)
body.data.uv_layers.new(name="UVMap")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0015)
bpy.ops.object.mode_set(mode="OBJECT")

scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices: d.use = d.type == "OPTIX"
    # AO/bevel nodes are supported on OptiX.
    if any(d.use for d in prefs.devices): scene.cycles.device = "GPU"
except Exception as e:
    print("GPU unavailable, baking on CPU:", e)
scene.cycles.samples = 16
if scene.world is None: scene.world = bpy.data.worlds.new("World")

def bake(name, which, colorspace):
    img = bpy.data.images.new(name, TEX, TEX)
    img.colorspace_settings.name = colorspace
    for m, emit, *outs in BAKE.values():
        nt = m.node_tree
        nt.links.new(outs[which], emit.inputs["Color"])
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.nodes.active = t
    dummy = bpy.data.images.get("_dummy") or bpy.data.images.new("_dummy", 16, 16)
    for m in GLOW.values():
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = dummy; m.node_tree.nodes.active = t
    bpy.ops.object.bake(type="EMIT", margin=8)
    for m in GLOW.values(): m.node_tree.nodes.remove(m.node_tree.nodes.active)
    img.pack()
    return img
albedo = bake("salvage_bot_albedo", 0, "sRGB")
orm = bake("salvage_bot_orm", 1, "Non-Color")
print("BAKED")

final = bpy.data.materials.new("SalvageBotBody"); final.use_nodes = True
nt = final.node_tree; bsdf = nt.nodes["Principled BSDF"]
ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = albedo
to = nt.nodes.new("ShaderNodeTexImage"); to.image = orm
sep = nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(ta.outputs[0], bsdf.inputs["Base Color"])
nt.links.new(to.outputs[0], sep.inputs[0])
nt.links.new(sep.outputs[1], bsdf.inputs["Roughness"])
nt.links.new(sep.outputs[2], bsdf.inputs["Metallic"])
grp = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")  # exporter reads AO from here
grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
gn = nt.nodes.new("ShaderNodeGroup"); gn.node_tree = grp
nt.links.new(sep.outputs[0], gn.inputs[0])

new = [final, GLOW["eye"], GLOW["light"]]
old = [m for m in body.data.materials]
remap = [1 if m == GLOW["eye"] else 2 if m == GLOW["light"] else 0 for m in old]
idx = [remap[p.material_index] for p in body.data.polygons]
body.data.materials.clear()
for m in new: body.data.materials.append(m)
body.data.polygons.foreach_set("material_index", idx)
for m, *_ in BAKE.values(): bpy.data.materials.remove(m)
bpy.data.images.remove(bpy.data.images["_dummy"])

# --- Rig ---
arm = bpy.data.objects.new("Rig", bpy.data.armatures.new("Rig"))
scene.collection.objects.link(arm)
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
def bone(name, h, t, parent=None):
    b = arm.data.edit_bones.new(name); b.head, b.tail = h, t
    if parent: b.parent = arm.data.edit_bones[parent]
    b.use_deform = True
bone("root", (0, 0, 0), (0, 0, 0.15))
bone("hips", (0, 0, 0.92), (0, 0, 1.0), "root")
bone("spine", (0, 0, 1.0), (0, 0, 1.42), "hips")
bone("head", (0, 0, 1.44), (0, 0, 1.76), "spine")
bone("antenna", (0.10, 0.22, 1.45), (0.10, 0.25, 1.90), "spine")
for s, n in ((1, "L"), (-1, "R")):
    x, l = s * SX, s * LX
    bone("upper_arm_" + n, (x, 0, 1.355), (x, 0, 1.085), "spine")
    bone("forearm_" + n, (x, 0, 1.085), (x, 0, 0.83), "upper_arm_" + n)
    bone("hand_" + n, (x, 0, 0.83), (x, 0, 0.65), "forearm_" + n)
    bone("thigh_" + n, (l, 0, HIP), (l, 0, KNEE), "hips")
    bone("shin_" + n, (l, 0, KNEE), (l, 0, ANK), "thigh_" + n)
    bone("foot_" + n, (l, 0, ANK), (l, -0.18, 0.04), "shin_" + n)
bpy.ops.object.mode_set(mode="OBJECT")
body.parent = arm
body.modifiers.new("Armature", "ARMATURE").object = arm

# --- Animation. Angles in degrees; "fwd" swings a limb toward the robot's front. ---
PB = arm.pose.bones
for p in PB: p.rotation_mode = "QUATERNION"
def rot(name, fwd=0, yaw=0, roll=0):
    """Rotate about the model's own axes, independent of bone roll."""
    q = (Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((0, 1, 0), math.radians(roll))
         @ Quaternion((1, 0, 0), math.radians(-fwd)))
    r = arm.data.bones[name].matrix_local.to_quaternion()
    PB[name].rotation_quaternion = r.inverted() @ q @ r
def move(name, v):
    PB[name].location = arm.data.bones[name].matrix_local.to_3x3().inverted() @ Vector(v)

def leg(n, f, lift, pitch, hip_z):
    """2-bone IK: ankle f metres ahead of the hip, sole's lowest point at height lift."""
    p = math.radians(pitch)
    low = min(d * math.sin(p) - ANK * math.cos(p) for d in (-0.12, 0.215))
    dz = hip_z - (lift - low)
    T = HIP - KNEE; S = KNEE - ANK
    d = min(math.hypot(f, dz), (T + S) * 0.9995)
    inner = math.acos(max(-1, min(1, (T * T + d * d - S * S) / (2 * T * d))))
    a = math.atan2(f, dz) + inner
    knee = math.acos(max(-1, min(1, (d * d - T * T - S * S) / (2 * T * S))))
    rot("thigh_" + n, math.degrees(a)); rot("shin_" + n, -math.degrees(knee))
    rot("foot_" + n, pitch - math.degrees(a - knee))

def smooth(t):
    t = min(1.0, max(0.0, t))           # clamped: an unclamped cubic runs away past 1
    return t * t * (3 - 2 * t)
def arm_pose(n, fwd, elbow, out=6):
    s = 1 if n == "L" else -1
    rot("upper_arm_" + n, fwd, 0, -s * out); rot("forearm_" + n, elbow); rot("hand_" + n, 0)

def gait(ph, stance, front, back, lift, toe_off, heel, hip_z):
    for n, o in (("L", 0.0), ("R", 0.5)):
        t = (ph + o) % 1
        if t < stance:
            u = t / stance
            f = front + (back - front) * u
            pitch = heel * max(0, 1 - u / 0.2) - toe_off * smooth(max(0, (u - 0.6) / 0.4))
            leg(n, f, 0, pitch, hip_z)
        else:
            u = (t - stance) / (1 - stance)
            f = back + (front - back) * smooth(u)
            pitch = -toe_off * (1 - smooth(min(1, u / 0.6))) + heel * smooth(max(0, (u - 0.5) / 0.5))
            leg(n, f, lift * math.sin(math.pi * u) ** 1.0, pitch, hip_z)

def walk(ph):
    c = math.cos(2 * math.pi * ph); b = math.cos(4 * math.pi * ph)
    z = 0.875 - 0.010 * b
    move("hips", (0, 0, z - HIP))
    gait(ph, 0.6, 0.26, -0.30, 0.07, 28, 14, z)
    rot("spine", -4, c * 5, c * 1.5); rot("head", 3 + b * 1.5, -c * 5)
    rot("antenna", b * 6)
    arm_pose("L", -c * 22 - 2, 18 - c * 8); arm_pose("R", c * 22 - 2, 18 + c * 8)

def run(ph):
    c = math.cos(2 * math.pi * (ph - 0.03)); b = math.cos(4 * math.pi * (ph - 0.15))
    z = 0.83 - 0.028 * b
    move("hips", (0, 0, z - HIP))
    gait(ph, 0.3, 0.31, -0.49, 0.26, 48, 8, z)
    rot("spine", -14 + b * 2, c * 11, c * 2); rot("head", 11 - b * 2, -c * 10)
    rot("antenna", 12 + b * 10)
    arm_pose("L", -c * 46 - 8, 72 - c * 14, 10); arm_pose("R", c * 46 - 8, 72 + c * 14, 10)

def idle(ph):
    a = math.sin(2 * math.pi * ph)
    z = 0.895 + 0.005 * a
    move("hips", (0, 0, z - HIP))
    leg("L", 0.03, 0, 0, z); leg("R", -0.03, 0, 0, z)
    look = smooth(max(0, min(1, (ph - 0.25) / 0.1))) - 2 * smooth(max(0, min(1, (ph - 0.5) / 0.12))) \
        + smooth(max(0, min(1, (ph - 0.78) / 0.1)))
    rot("spine", -2 + a, 0); rot("head", 2 - a, look * 16, look * 3)
    rot("antenna", math.sin(4 * math.pi * ph) * 2)
    arm_pose("L", 1 + a * 1.5, 12); arm_pose("R", 1 - a * 1.5, 14, 9)

def jump(ph):   # airborne pose, looped with a little sway
    a = math.sin(2 * math.pi * ph)
    move("hips", (0, 0, -0.02))
    leg("L", 0.22, 0.30, -12, 0.90); leg("R", -0.16, 0.16, -35, 0.90)
    rot("spine", -8 + a); rot("head", 6 - a); rot("antenna", -8 + a * 5)
    arm_pose("L", -20 + a * 4, 40, 32); arm_pose("R", 28 - a * 4, 50, 32)

# --- Carrying (scripts/salvage/salvage_tool.gd). The held item sits between the hands. ---
# HOLD: both arms forward with elbows bent, hands at chest height in front of the body.
# OVERHEAD: arms straight up, hands above the head (beds and tables ride up there).
HOLD = (62, 58, 16)          # upper arm fwd, elbow, out
OVERHEAD = (168, 18, 15)
REACH = (2, 12, 14)          # hands down in front of the feet, at the bottom of a crouch
REST = (1, 12, 6)

def hold_arms(pose, bob=0.0):
    for n in ("L", "R"):
        arm_pose(n, pose[0] + bob, pose[1] - bob * 0.5, pose[2])

def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))

def carry_idle(ph):
    a = math.sin(2 * math.pi * ph)
    z = 0.89 + 0.004 * a
    move("hips", (0, 0, z - HIP))
    leg("L", 0.04, 0, 0, z); leg("R", -0.04, 0, 0, z)
    rot("spine", 4 + a * 0.6); rot("head", -2 - a * 0.5)          # leans back a little under the load
    rot("antenna", math.sin(4 * math.pi * ph) * 2)
    hold_arms(HOLD, a * 1.2)

def carry_walk(ph):
    c = math.cos(2 * math.pi * ph); b = math.cos(4 * math.pi * ph)
    z = 0.87 - 0.012 * b
    move("hips", (0, 0, z - HIP))
    gait(ph, 0.6, 0.26, -0.30, 0.07, 28, 14, z)
    rot("spine", 3, c * 2.5, c * 2); rot("head", -1 + b * 1.2, -c * 2)
    rot("antenna", b * 6)
    hold_arms(HOLD, b * 2.5)

def carry_run(ph):
    c = math.cos(2 * math.pi * (ph - 0.03)); b = math.cos(4 * math.pi * (ph - 0.15))
    z = 0.835 - 0.022 * b
    move("hips", (0, 0, z - HIP))
    gait(ph, 0.3, 0.31, -0.49, 0.22, 48, 8, z)
    rot("spine", -6 + b * 1.5, c * 4, c * 2); rot("head", 6 - b * 1.5, -c * 4)
    rot("antenna", 12 + b * 10)
    hold_arms(HOLD, b * 4)

def overhead_idle(ph):
    a = math.sin(2 * math.pi * ph)
    z = 0.875 + 0.004 * a                                         # knees a bit bent under the weight
    move("hips", (0, 0, z - HIP))
    leg("L", 0.06, 0, 0, z); leg("R", -0.06, 0, 0, z)
    rot("spine", 2 + a * 0.5); rot("head", 6)                     # looks up at the load a little
    rot("antenna", -6 + math.sin(4 * math.pi * ph) * 2)
    hold_arms(OVERHEAD, a * 1.5)

def overhead_walk(ph):
    c = math.cos(2 * math.pi * ph); b = math.cos(4 * math.pi * ph)
    z = 0.86 - 0.014 * b
    move("hips", (0, 0, z - HIP))
    gait(ph, 0.62, 0.24, -0.28, 0.06, 24, 12, z)
    rot("spine", 2, c * 2, c * 3); rot("head", 5 + b * 1.5, -c * 2)
    rot("antenna", -6 + b * 6)
    hold_arms(OVERHEAD, c * 3)

def crouch(d, z_rest=0.895, depth=0.33):
    """Feet planted, hips lowered by d (0..1 of depth), body leaning over the item."""
    z = z_rest - depth * d
    move("hips", (0, 0, z - HIP))
    leg("L", 0.09, 0, 0, z); leg("R", -0.07, 0, 0, z)
    rot("spine", -34 * d); rot("head", -6 * d)
    rot("antenna", 10 * d)

def pickup(ph):
    """Crouch, grab at GRAB, stand up with the item at the chest (played backwards to set
    something down)."""
    down = smooth(min(1, ph / 0.42)); up = smooth(max(0, (ph - 0.5) / 0.5))
    crouch(down - up)
    if ph < 0.5:
        hold_arms(mix(REST, REACH, down))
    else:
        hold_arms(mix(REACH, HOLD, up))

def pickup_mid(ph):
    """Picking something up from table height: a small knee bend and a lean, no crouch."""
    down = smooth(min(1, ph / 0.42)); up = smooth(max(0, (ph - 0.5) / 0.5))
    d = down - up
    z = 0.895 - 0.1 * d
    move("hips", (0, 0, z - HIP))
    leg("L", 0.07, 0, 0, z); leg("R", -0.05, 0, 0, z)
    rot("spine", -30 * d); rot("head", 6 * d)
    rot("antenna", 5 * d)
    if ph < 0.5:
        hold_arms(mix(REST, (55, 20, 14), down))
    else:
        hold_arms(mix((55, 20, 14), HOLD, up))

def pickup_overhead(ph):
    """Crouch and grab, stand up with it at the chest, then press it up over the head."""
    down = smooth(min(1, ph / 0.3)); up = smooth(max(0, (ph - 0.36) / 0.26))
    press = smooth(max(0, (ph - 0.62) / 0.3))
    dip = math.sin(math.pi * max(0, min(1, (ph - 0.58) / 0.2))) * 0.12     # knee dip to push it up
    crouch(down - up + dip)
    if ph < 0.36:
        hold_arms(mix(REST, REACH, down))
    elif ph < 0.62:
        hold_arms(mix(REACH, HOLD, up))
    else:
        hold_arms(mix(HOLD, OVERHEAD, press))
        rot("head", 6 * press)

arm.animation_data_create()
CLIPS = (("Idle", idle, 150, True), ("Walk", walk, 24, True), ("Run", run, 16, True), ("Jump", jump, 20, True),
         ("CarryIdle", carry_idle, 120, True), ("CarryWalk", carry_walk, 24, True), ("CarryRun", carry_run, 16, True),
         ("OverheadIdle", overhead_idle, 120, True), ("OverheadWalk", overhead_walk, 24, True),
         ("Pickup", pickup, 21, False), ("PickupMid", pickup_mid, 18, False),
         ("PickupOverhead", pickup_overhead, 39, False))
for name, fn, frames, loop in CLIPS:
    act = bpy.data.actions.new(name + ("-loop" if loop else "")); act.use_fake_user = True
    arm.animation_data.action = act
    for f in range(frames + 1):
        for p in PB: p.rotation_quaternion = (1, 0, 0, 0); p.location = (0, 0, 0)
        fn((f / frames) % 1 if loop else f / frames)
        for p in PB:
            p.keyframe_insert("rotation_quaternion", frame=f)
            if p.name == "hips": p.keyframe_insert("location", frame=f)
    act.use_frame_range = True; act.frame_start, act.frame_end = 0, frames; act.use_cyclic = loop
arm.animation_data.action = bpy.data.actions["Idle-loop"]
scene.frame_start, scene.frame_end = 0, 150
scene.frame_set(0)

# --- Export, then add a viewing setup and save the .blend ---
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True); body.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "salvage_bot.glb"), export_format="GLB",
    use_selection=True, export_animations=True, export_animation_mode="ACTIONS",
    export_force_sampling=True, export_optimize_animation_size=False, export_yup=True)
body.data.calc_loop_triangles()
print("TRIS", len(body.data.loop_triangles), "SIZE", tuple(round(d, 3) for d in body.dimensions))

def light(name, rot_deg, energy, color):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
    l.data.energy, l.data.color = energy, color; l.data.angle = 0.1
    l.rotation_euler = [math.radians(a) for a in rot_deg]; scene.collection.objects.link(l)
light("Key", (55, 0, 35), 3.5, (1, 0.87, 0.7)); light("Rim", (60, 0, 200), 2.5, (0.7, 0.85, 1)); light("Fill", (70, 0, -50), 1.0, (1, 1, 1))
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.16, 0.15, 0.13, 1)
bpy.ops.mesh.primitive_plane_add(size=12)
fl = bpy.context.object; fl.name = "PreviewFloor"
fm = bpy.data.materials.new("PreviewFloor"); fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.16, 0.14, 0.11, 1); fl.data.materials.append(fm)
cam = bpy.data.objects.new("PreviewCamera", bpy.data.cameras.new("PreviewCamera"))
scene.collection.objects.link(cam); scene.camera = cam; cam.data.lens = 55
cam.location = (1.7, -3.6, 1.45)
cam.rotation_euler = (Vector((0, 0, 0.95)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x, scene.render.resolution_y = 800, 1000
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "salvage_bot.blend"), compress=True)
print("DONE")
