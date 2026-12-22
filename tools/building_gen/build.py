"""Builds city buildings in Blender: one .blend per building plus a glTF for Godot.

Each building is a script in tools/building_gen/buildings/<name>.py with a build()
function that uses kit.py. Output:
    tools/building_gen/blend/<name>.blend        (open this to detail the building by hand)
    assets/buildings/<name>/<name>.gltf + .bin    (what Godot uses; textures are shared
                                                   in assets/buildings/textures/)
    tools/building_gen/footprints.json            (sizes, read by the city planner)
    tools/building_gen/previews/<name>.png        (with --preview)

An existing .blend is never overwritten (it may hold hand edits) unless --force is given.
To re-export a .blend you edited by hand, use export_blend.py.

Run from the project folder:
  "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup -P tools/building_gen/build.py -- all [--force] [--preview]
  ... -P tools/building_gen/build.py -- grocery_store motel --force --preview
"""
import importlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "buildings"))
import bpy  # noqa: E402
import kit  # noqa: E402

FOOTPRINTS = os.path.join(HERE, "footprints.json")


def render_preview(name, info):
    """Three-quarter view of the front, rendered with Eevee."""
    from mathutils import Vector
    scene = bpy.context.scene
    (x0, y0), (x1, y1), h = info["min"], info["max"], info["height"]
    size = max(x1 - x0, y1 - y0, h)
    ground = bpy.data.meshes.new("PreviewGround")
    ground.from_pydata([(-500, -500, -0.02), (500, -500, -0.02), (500, 500, -0.02), (-500, 500, -0.02)], [], [(0, 1, 2, 3)])
    gm = bpy.data.materials.new("PreviewGround"); gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.33, 0.28, 1)
    ground.materials.append(gm)
    g = bpy.data.objects.new("PreviewGround", ground); scene.collection.objects.link(g)
    sun = bpy.data.objects.new("PreviewSun", bpy.data.lights.new("PreviewSun", "SUN"))
    sun.data.energy = 4.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    cam.data.lens = 35
    centre = Vector(((x0 + x1) / 2, (y0 + y1) / 2, h * 0.35))
    cam.location = centre + Vector((-0.75, -1.25, 0.6)).normalized() * size * 1.55
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    world = bpy.data.worlds.new("PreviewWorld"); scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.55, 0.5, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 900, 560
    os.makedirs(os.path.join(HERE, "previews"), exist_ok=True)
    scene.render.filepath = os.path.join(HERE, "previews", name + ".png")
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    force, preview = "--force" in args, "--preview" in args
    names = [a for a in args if not a.startswith("--")]
    available = sorted(f[:-3] for f in os.listdir(os.path.join(HERE, "buildings")) if f.endswith(".py") and not f.startswith("_"))
    if not names or names == ["all"]:
        names = available
    unknown = [n for n in names if n not in available]
    if unknown:
        raise SystemExit("Unknown building(s): %s. Available: %s" % (unknown, available))
    footprints = json.load(open(FOOTPRINTS)) if os.path.exists(FOOTPRINTS) else {}
    for name in names:
        if os.path.exists(os.path.join(kit.BLEND, name + ".blend")) and not force:
            print("SKIP %s: blend/%s.blend exists (may hold hand edits). Use --force to rebuild." % (name, name))
            continue
        kit.reset()
        meta = importlib.import_module(name).build() or {}
        info = kit.finish(name, meta)
        footprints[name] = info
        print("BUILT %s  %.1f x %.1f m, %.1f m tall" % (name, info["max"][0] - info["min"][0], info["max"][1] - info["min"][1], info["height"]))
        if preview:
            render_preview(name, info)
        json.dump(footprints, open(FOOTPRINTS, "w"), indent=1, sort_keys=True)


main()
