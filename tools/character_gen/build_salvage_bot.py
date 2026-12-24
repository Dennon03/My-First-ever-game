"""Builds the player: a robot scientist left behind in the wasteland - once-white armour,
now grimy, chipped to rust and patched with salvage (a hazard-striped knee cap,
tape, a bolted plate), tarnished brass accents
(pens in a breast pocket, an ID badge, a belt of sample vials and a wrist computer),
a visor helmet and a scientist's goggles up on top (files keep the salvage_bot
name). Model, rig, baked textures, animations,
.blend and .glb.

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
def make_mat(name, color, metal, rough, under=None, stripes=False, dirt=0.75):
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

    def noise(scale, detail=6, stretch=None):
        n = N("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        v = coord.outputs["Object"]
        if stretch:                                   # e.g. (1, 1, 0.06): long vertical streaks
            mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch
            L(v, mp.inputs["Vector"]); v = mp.outputs["Vector"]
        L(v, n.inputs["Vector"])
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
        # Rust run-off: long vertical streaks, only in patches.
        streaks = math_node("MULTIPLY", ramp(noise(26, 3, (1, 1, 0.07)), 0.56, 0.74), ramp(noise(2.5, 2), 0.42, 0.62))
        base = mix(math_node("MULTIPLY", streaks, 0.55), base, (0.21, 0.1, 0.035))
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
    col = mix(math_node("MULTIPLY", grime, dirt), col, (0.035, 0.026, 0.017))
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
make_mat("steel", (0.34, 0.33, 0.31), 0.85, 0.42)
make_mat("dark", (0.085, 0.085, 0.09), 0.6, 0.5)
make_mat("rubber", (0.022, 0.022, 0.024), 0.0, 0.8)
make_mat("glass", (0.012, 0.012, 0.014), 0.2, 0.08)
make_mat("lens", (0.02, 0.06, 0.07), 0.3, 0.06)
make_mat("shell", (0.6, 0.57, 0.5), 0.0, 0.45, STEEL, dirt=1.0)   # worn white armour, chipped to rusty steel
make_mat("gold", (0.48, 0.35, 0.15), 0.3, 0.55, STEEL)     # tarnished brass accents
make_mat("tape", (0.3, 0.3, 0.28), 0.0, 0.85)              # duct-tape repairs
make_mat("rustplate", (0.3, 0.15, 0.06), 0.4, 0.8)         # salvaged patch plate
make_mat("hazard", (0.62, 0.46, 0.05), 0.0, 0.6, STEEL, stripes=True)  # scavenged knee cap
make_mat("paper", (0.9, 0.9, 0.86), 0.0, 0.7)              # ID card
make_mat("blue", (0.05, 0.16, 0.5), 0.0, 0.45)             # badge header, pen
make_mat("red", (0.55, 0.05, 0.04), 0.0, 0.45)             # pen
make_mat("leather", (0.16, 0.1, 0.06), 0.0, 0.65)          # sample belt
make_mat("vial_g", (0.25, 0.85, 0.2), 0.0, 0.15)           # sample liquids
make_mat("vial_p", (0.5, 0.15, 0.8), 0.0, 0.15)

def glow_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[c * 0.25 for c in color], 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    b.inputs["Roughness"].default_value = 0.3
    return m
GLOW = {"eye": glow_mat("EyeGlow", (0.25, 0.85, 1.0), 2.2),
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
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=r)
    o = bpy.context.object; o.location = c; o.scale = scale
    return finish(o, mat, bone, 0)

def ring(c, axis, R, r, mat, bone):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=32, minor_segments=8)
    o = bpy.context.object; o.location = c
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector(axis).to_track_quat("Z", "Y")
    return finish(o, mat, bone, 0)

def tube(pts, r, mat, bone, cyclic=False):
    cu = bpy.data.curves.new("tube", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 2; cu.resolution_u = 8
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    sp.use_cyclic_u = cyclic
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

# --- Futuristic humanoid: glossy white armour shells with gold accent stripes over dark
# mechanical joints, a sensor-cluster head (scientist's goggles pushed up on top) and a
# glowing chest light. Every part is rigid on one bone. ---
# --- Pelvis ---
box((0, 0, 0.94), (0.28, 0.19, 0.12), "shell", "hips", 0.035, top=(1.05, 1.0))
box((0, -0.097, 0.95), (0.08, 0.006, 0.06), "gold", "hips", 0.003, top=(1.5, 1))
for s_ in (1, -1):
    cyl((s_ * 0.1, 0, 0.92), (s_ * 0.19, 0, 0.92), 0.058, "dark", "hips", 0.004)             # hip joint
# --- Torso: mechanical abdomen, armoured chest, chest light ---
cyl((0, 0, 0.97), (0, 0, 1.12), 0.085, "dark", "spine", 0.004, 24)                          # abdomen
for z in (1.0, 1.04, 1.08):
    cyl((0, 0, z - 0.006), (0, 0, z + 0.006), 0.091, "steel", "spine", 0.003, 24)
box((0, 0, 1.275), (0.30, 0.20, 0.33), "shell", "spine", 0.06, top=(1.35, 1.08))            # chest
box((0, 0.004, 1.448), (0.36, 0.17, 0.035), "dark", "spine", 0.014)                         # yoke
for s_ in (1, -1):
    box((s_ * 0.048, -0.106, 1.322), (0.012, 0.006, 0.17), "gold", "spine", 0.002, rot=(0, s_ * -22, 0))
cyl((0, -0.098, 1.32), (0, -0.112, 1.32), 0.04, "steel", "spine", 0.003, 28)               # chest light
cyl((0, -0.108, 1.32), (0, -0.116, 1.32), 0.03, "eye", "spine", 0.002, 28)
box((0, 0.105, 1.26), (0.2, 0.012, 0.22), "dark", "spine", 0.006)                          # back plate
# Rusty plate bolted over a hole low on the chest (robot's right).
box((-0.095, -0.104, 1.175), (0.075, 0.006, 0.058), "rustplate", "spine", 0.002, rot=(0, 6, 0))
for (bx, bz) in ((-0.124, 1.152), (-0.066, 1.152), (-0.124, 1.198), (-0.066, 1.198)):
    cyl((bx, -0.106, bz), (bx, -0.111, bz), 0.005, "steel", "spine", 0.001, 8)
# Scientist kit: a breast pocket of pens (robot's right), a clipped-on ID badge (left),
# a sample belt with test-tube vials and a pouch.
box((-0.115, -0.110, 1.320), (0.066, 0.01, 0.072), "shell", "spine", 0.004)                  # pocket
box((-0.115, -0.116, 1.354), (0.066, 0.004, 0.006), "gold", "spine", 0.001)                # pocket hem
for (px, pm) in ((-0.132, "blue"), (-0.117, "red"), (-0.102, "dark")):
    cyl((px, -0.108, 1.33), (px, -0.108, 1.382), 0.0055, pm, "spine", 0.001, 12)           # pen
    cyl((px, -0.108, 1.382), (px, -0.108, 1.39), 0.0045, "steel", "spine", 0.001, 12)
    box((px, -0.115, 1.365), (0.003, 0.003, 0.03), "steel", "spine", 0.0)                   # pen clip
box((0.112, -0.107, 1.355), (0.014, 0.012, 0.012), "steel", "spine", 0.002)                # badge clip
box((0.112, -0.112, 1.305), (0.054, 0.004, 0.08), "paper", "spine", 0.003, rot=(0, -4, 0)) # ID card
box((0.112, -0.115, 1.332), (0.054, 0.002, 0.022), "blue", "spine", 0.0, rot=(0, -4, 0))   # card header
box((0.098, -0.115, 1.300), (0.02, 0.002, 0.024), "dark", "spine", 0.0, rot=(0, -4, 0))     # photo
for i in range(3):
    box((0.124, -0.115, 1.307 - i * 0.007), (0.018, 0.002, 0.003), "dark", "spine", 0.0, rot=(0, -4, 0))
for i in range(7):
    box((0.096 + i * 0.005, -0.115, 1.277), (0.0025 if i % 2 else 0.0015, 0.002, 0.012), "dark", "spine", 0.0)  # barcode
cyl((0, 0, 0.996), (0, 0, 1.032), 0.097, "leather", "spine", 0.002, 32)                    # sample belt
cyl((0, -0.096, 1.006), (0, -0.104, 1.006), 0.018, "gold", "spine", 0.002, 20)             # buckle
a_ = math.radians(42)
t_ = Vector((math.cos(a_), -math.sin(a_), 0)); o_ = Vector((-math.sin(a_), -math.cos(a_), 0))
hc = o_ * 0.104 + Vector((0, 0, 1.014))
box(hc, (0.066, 0.016, 0.03), "dark", "spine", 0.004, rot=(0, 0, -42))                     # vial holder
for i, vm in enumerate(("vial_g", "eye", "vial_p")):
    v = hc + t_ * (i - 1) * 0.02 + o_ * 0.004
    cyl(v + Vector((0, 0, -0.012)), v + Vector((0, 0, 0.07)), 0.0075, vm, "spine", 0.002, 12)   # vial
    cyl(v + Vector((0, 0, 0.068)), v + Vector((0, 0, 0.08)), 0.0085, "steel", "spine", 0.002, 12)
pc = Vector((math.sin(a_), -math.cos(a_), 0)) * 0.108 + Vector((0, 0, 1.0))
box(pc, (0.05, 0.026, 0.05), "leather", "spine", 0.008, rot=(0, 0, 42))                    # pouch
box(pc + Vector((math.sin(a_), -math.cos(a_), 0)) * 0.012 + Vector((0, 0, 0.02)),
    (0.052, 0.008, 0.018), "leather", "spine", 0.004, rot=(0, 0, 42))                        # flap
# --- Head: a smooth, elongated white helmet with a wraparound black glass visor, a white
# jaw piece jutting out below it, big round ear sensors with a camera lens in the middle,
# and a slim exposed mechanical neck with orange and black cables; goggles up on top. ---
cyl((0, 0.005, 1.42), (0, 0.005, 1.54), 0.02, "dark", "head", 0.003)                         # neck spine
for s_ in (1, -1):
    box((s_ * 0.026, 0.012, 1.49), (0.012, 0.028, 0.1), "dark", "head", 0.003)            # neck strut
    cyl((s_ * 0.034, 0.012, 1.505), (s_ * 0.022, 0.012, 1.505), 0.01, "steel", "head", 0.002)
cyl((0, 0.005, 1.432), (0, 0.005, 1.442), 0.032, "steel", "head", 0.002)                   # neck collar
for k, (a, m) in enumerate(((0.4, "orange"), (1.0, "orange"), (2.3, "rubber"), (3.6, "orange"),
                            (4.6, "rubber"), (5.4, "orange"))):
    cyl((0.036 * math.cos(a), 0.036 * math.sin(a) + 0.005, 1.425),
        (0.024 * math.cos(a + 0.5), 0.024 * math.sin(a + 0.5) + 0.005, 1.54),
        0.0045, m, "head", 0.0, 8)                                                           # neck cables
HZ = 1.615
# Motorcycle-style helmet: a round dome, fuller at the back and sides, a chin bar with
# vents under a visor shield that stands proud of the shell, visor pivots on the sides
# (with small sensor lenses), a brow vent, a rear spoiler and a rubber trim round the
# bottom edge.
ball((0, 0.01, HZ + 0.012), 0.122, "shell", "head", (0.88, 1.08, 1.0))                     # dome
ball((0, 0.028, HZ - 0.035), 0.104, "shell", "head", (0.92, 1.0, 0.85))                    # lower back and sides
ball((0, -0.035, HZ), 0.11, "glass", "head", (0.92, 1.0, 0.62))                            # visor shield
ball((0, -0.04, HZ - 0.066), 0.08, "shell", "head", (0.95, 1.3, 0.5))                      # chin bar
for i in (-1, 0, 1):
    box((i * 0.02, -0.14, HZ - 0.066), (0.009, 0.012, 0.022), "dark", "head", 0.002)       # chin vents
tube([Vector((0.062 * math.sin(t), 0.028 - 0.066 * math.cos(t), HZ - 0.105)) for t in [k * math.tau / 24 for k in range(24)]],
     0.008, "rubber", "head", cyclic=True)                                                   # bottom trim
for s_ in (1, -1):
    cyl((s_ * 0.098, -0.005, HZ + 0.006), (s_ * 0.11, -0.005, HZ + 0.006), 0.03, "dark", "head", 0.004, 24)  # visor pivot
    cyl((s_ * 0.108, -0.005, HZ + 0.006), (s_ * 0.114, -0.005, HZ + 0.006), 0.014, "steel", "head", 0.002, 16)
    cyl((s_ * 0.113, -0.005, HZ + 0.006), (s_ * 0.116, -0.005, HZ + 0.006), 0.008, "lens", "head", 0.0, 16)
box((0, -0.057, HZ + 0.118), (0.045, 0.02, 0.01), "dark", "head", 0.003, rot=(33, 0, 0))     # brow vent
box((0, 0.11, HZ + 0.085), (0.07, 0.035, 0.014), "shell", "head", 0.006, rot=(-40, 0, 0))   # rear spoiler
# Goggles pushed up onto the forehead, the strap running all the way round the helmet
# (higher at the front than the back), hugging the shell.
HC, HA = Vector((0, 0.01, HZ + 0.012)), Vector((0.122 * 0.88, 0.122 * 1.08, 0.122))  # helmet dome ellipsoid
def on_helmet(th, z, off):
    f = math.sqrt(max(0.0, 1 - ((z - HC.z) / HA.z) ** 2))
    return Vector(((HA.x * f + off) * math.sin(th), HC.y - (HA.y * f + off) * math.cos(th), z))
strap = [on_helmet(k * math.tau / 24, HZ + 0.075 + 0.014 * math.cos(k * math.tau / 24), 0.004) for k in range(24)]
tube(strap, 0.0065, "rubber", "head", cyclic=True)
for s_ in (1, -1):
    th = s_ * math.radians(27)
    c = on_helmet(th, HZ + 0.075 + 0.014 * math.cos(th), 0.006)
    d = Vector(((c.x - HC.x) / HA.x ** 2, (c.y - HC.y) / HA.y ** 2, (c.z - HC.z) / HA.z ** 2)).normalized()
    cyl(c - d * 0.004, c + d * 0.02, 0.02, "steel", "head", 0.004, 20)                     # goggle frame
    cyl(c + d * 0.016, c + d * 0.022, 0.0155, "lens", "head", 0.0, 20)                     # goggle lens
bc = on_helmet(0.0, HZ + 0.089, 0.012)
box(bc, (0.03, 0.008, 0.008), "steel", "head", 0.002)                                       # goggle bridge
# Head lamp on the left side under the ear sensor, on a bracket, shining forward; the beam
# and the lit lens are added in Godot (scripts/salvage/head_lamp.gd, toggled with F).
box((0.099, 0.0, HZ - 0.045), (0.02, 0.02, 0.016), "steel", "head", 0.003)                 # bracket
cyl((0.114, 0.02, HZ - 0.045), (0.114, -0.056, HZ - 0.045), 0.017, "dark", "head", 0.003, 20)   # lamp body
cyl((0.114, -0.052, HZ - 0.045), (0.114, -0.06, HZ - 0.045), 0.02, "steel", "head", 0.002, 20)  # bezel
cyl((0.114, -0.058, HZ - 0.045), (0.114, -0.0605, HZ - 0.045), 0.014, "glass", "head", 0.0, 20) # lens
# --- Arms: shoulder pods with gold caps, armoured upper arms and bulky forearms over
# dark joints, dark mechanical hands (hang straight down at rest) ---
SX = 0.23
for s, n in ((1, "L"), (-1, "R")):
    x = s * SX
    ua, fa, ha = "upper_arm_" + n, "forearm_" + n, "hand_" + n
    ball((x, 0, 1.37), 0.07, "shell", ua, (1.05, 1.0, 0.95))                               # shoulder pod
    cyl((x + s * 0.062, 0, 1.37), (x + s * 0.076, 0, 1.37), 0.045, "gold", ua, 0.003, 24)  # gold cap
    cyl((x, 0, 1.33), (x, 0, 1.1), 0.045, "shell", ua, 0.006, 20, 0.04)                    # upper arm
    if s == 1:                                                                               # taped-up crack
        for z in (1.27, 1.245, 1.22):
            cyl((x, 0, z), (x, 0, z - 0.02), 0.0465, "tape", ua, 0.002, 20)
    box((x + s * 0.04, 0, 1.22), (0.008, 0.04, 0.1), "gold", ua, 0.002)
    ball((x, 0, 1.085), 0.04, "dark", ua)                                                    # elbow
    cyl((x - 0.045, 0, 1.085), (x + 0.045, 0, 1.085), 0.026, "steel", ua, 0.003)
    cyl((x, 0, 1.07), (x, 0, 0.86), 0.056, "shell", fa, 0.008, 20, 0.046)                  # forearm
    box((x + s * 0.047, -0.01, 0.97), (0.01, 0.055, 0.09), "gold", fa, 0.003)
    cyl((x, 0, 0.866), (x, 0, 0.846), 0.048, "gold", fa, 0.003, 20)                        # wrist ring
    cyl((x, 0, 0.85), (x, 0, 0.815), 0.026, "steel", fa, 0.003)                             # wrist
    if s == 1:                                                                               # wrist computer
        box((x, -0.054, 0.935), (0.052, 0.014, 0.078), "dark", fa, 0.005)
        box((x, -0.0615, 0.94), (0.04, 0.002, 0.052), "eye", fa, 0.0)
        box((x, -0.0615, 0.905), (0.03, 0.002, 0.006), "light", fa, 0.0)
    box((x, -0.004, 0.77), (0.03, 0.084, 0.085), "dark", ha, 0.012)                         # palm
    box((x + s * 0.016, -0.004, 0.775), (0.004, 0.06, 0.05), "steel", ha, 0.002)            # back plate
    for i in range(4):
        fy = -0.03 + i * 0.02
        ln = (0.040, 0.046, 0.044, 0.036)[i]
        box((x, fy, 0.727 - ln / 2), (0.017, 0.016, ln), "dark", ha, 0.006)
        box((x - s * 0.005, fy, 0.727 - ln - 0.014), (0.015, 0.015, 0.03), "dark", ha, 0.006, rot=(0, s * 14, 0))
        box((x, fy, 0.727 - ln - 0.001), (0.0175, 0.0165, 0.004), "steel", ha, 0.0)         # knuckle
    box((x - s * 0.016, -0.05, 0.75), (0.016, 0.018, 0.05), "dark", ha, 0.006, rot=(0, s * 22, -s * 10))  # thumb
# --- Legs: armoured thighs and shins with gold strips, dark knees, white boots ---
LX, HIP, KNEE, ANK = 0.135, 0.92, 0.52, 0.12
for s, n in ((1, "L"), (-1, "R")):
    x = s * LX
    th, sh, ft = "thigh_" + n, "shin_" + n, "foot_" + n
    cyl((x, 0, 0.93), (x, 0, 0.55), 0.072, "shell", th, 0.008, 20, 0.056)                  # thigh
    box((x + s * 0.066, -0.01, 0.75), (0.008, 0.05, 0.2), "gold", th, 0.002)
    ball((x, 0, KNEE), 0.05, "dark", th)                                                     # knee
    cyl((x - 0.058, 0, KNEE), (x + 0.058, 0, KNEE), 0.032, "steel", th, 0.003)
    box((x, -0.052, KNEE + 0.01), (0.07, 0.03, 0.075), "hazard" if s == 1 else "shell", sh, 0.012)  # knee cap (left one scavenged)
    cyl((x, 0, 0.5), (x, 0, 0.165), 0.06, "shell", sh, 0.008, 20, 0.048)                   # shin
    box((x, -0.058, 0.34), (0.018, 0.008, 0.2), "gold", sh, 0.002, rot=(4, 0, 0))
    cyl((x, 0, 0.17), (x, 0, 0.1), 0.03, "dark", sh, 0.003)                                # ankle
    box((x, -0.04, 0.062), (0.11, 0.28, 0.10), "shell", ft, 0.035, top=(0.85, 0.65))       # boot
    box((x, -0.04, 0.012), (0.115, 0.29, 0.024), "dark", ft, 0.008)                         # sole
    box((x, -0.075, 0.1), (0.012, 0.12, 0.012), "gold", ft, 0.002, rot=(-14, 0, 0))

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
