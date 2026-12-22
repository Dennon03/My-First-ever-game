"""Re-export a building .blend that was edited by hand, without rebuilding it.

    "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b tools/building_gen/blend/<name>.blend -P tools/building_gen/export_blend.py

Writes assets/buildings/<name>/<name>.gltf (Godot picks it up on focus, and the city
updates because it instances the glTF) and refreshes the size in footprints.json.

Rules for hand edits, so the export keeps working:
  * Front of the building faces -Y; origin at the footprint centre on the ground.
  * Use image textures from assets/buildings/textures/ (add new ones there).
  * Objects whose names end in "-colonly" become collision only (no mesh) in Godot.
If the footprint grew, re-run tools/city_gen/plan_city.py to check it still fits its pad.
"""
import json
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402

name = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
if not name:
    raise SystemExit("Open a building .blend (tools/building_gen/blend/<name>.blend)")
lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
for ob in bpy.context.scene.objects:
    if ob.type != "MESH" or ob.name.endswith("-colonly") or ob.name.startswith("Preview"):
        continue
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
for ob in [o for o in bpy.context.scene.objects if o.name.startswith("Preview")]:
    bpy.data.objects.remove(ob)          # left over from a --preview render
info = json.loads(bpy.context.scene.get("building", "{}"))
info.update({"name": name, "min": [lo.x, lo.y], "max": [hi.x, hi.y], "height": hi.z})
path = os.path.join(HERE, "footprints.json")
foot = json.load(open(path)) if os.path.exists(path) else {}
foot[name] = info
json.dump(foot, open(path, "w"), indent=1, sort_keys=True)
kit.export(name)
print("Re-exported %s: %.1f x %.1f m, %.1f m tall" % (name, hi.x - lo.x, hi.y - lo.y, hi.z))
