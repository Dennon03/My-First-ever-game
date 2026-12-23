## Edits small areas of a finished world. Only regions that actually change are saved.
##
## Save and close the scene in the Godot editor first; reload the project afterwards.
##   Godot_console.exe --headless --path . --script res://tools/world_gen/edit_area.gd -- --edits=<file.json> [--apply]
## Without --apply it only reports what would change.
##
## The JSON file is a list of edits, applied in order. Coordinates are Godot world metres:
##   {"op": "raise",   "x": 0, "z": 0, "radius": 20, "amount": 1.5}      (negative lowers)
##   {"op": "flatten", "x": 0, "z": 0, "radius": 20, "height": 10}
##   {"op": "smooth",  "x": 0, "z": 0, "radius": 20, "strength": 1.0}
##   {"op": "paint",   "x": 0, "z": 0, "radius": 20, "texture": "grass"}
##   {"op": "ramp",    "x": 0, "z": 0, "half_x": 4, "half_z": 10, "axis": "z", "h0": 10.2, "h1": 10.5}
##       (straight grade: h0 at the low end of the axis, h1 at the high end; driveways)
##   {"op": "maps",    "x": -100, "z": -200, "w": 300, "d": 400, "heights": "<file.f32>", "textures": "<file.u8>"}
##       (writes precomputed maps over a w x d block of vertices starting at (x, z), row-major
##       by z: float32 heights, NaN = keep; texture ids as bytes, 255 = keep; "textures" is
##       optional. "controls" instead gives 3 bytes per vertex: base id, overlay id, blend
##       0-255 (base 255 = keep), as export_maps.gd writes them. Paths are absolute or
##       res://. Ignores slab protection.)
## Use "half_x" and "half_z" instead of "radius" for a rectangle. "falloff" (metres, default
## 8 for height edits) softens the edge inward. Building slabs are never touched unless an
## edit sets "allow_slabs": true.
extends SceneTree

const WORLD := "res://worlds/colorado/"
const ASSETS := "res://assets/textures/terrain/wasteland_terrain_assets.tres"
const TEXTURES := {"grass": 0, "dirt": 1, "rock": 2, "sludge": 3, "asphalt": 4, "concrete": 5}
const OPS := ["raise", "flatten", "smooth", "paint", "ramp", "maps"]

var data: Terrain3DData
var slabs: Array = []
var before := {}   # Vector2i -> [height, control base, overlay, blend] of every touched vertex


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var edits_path := ""
	var apply := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--edits="):
			edits_path = a.trim_prefix("--edits=")
		elif a == "--apply":
			apply = true
	var edits = JSON.parse_string(FileAccess.get_file_as_string(edits_path))
	if not edits is Array or edits.is_empty():
		_fail("Pass -- --edits=<file.json> containing a list of edits")
		return
	for e in edits:   # validate everything before changing anything
		var problem := _problem(e)
		if problem != "":
			_fail("%s in edit %s" % [problem, e])
			return
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(WORLD + "slabs.json"))
	if not parsed is Array:
		_fail("Can't read slabs.json, so slabs can't be protected")
		return
	slabs = parsed

	var terrain := Terrain3D.new()
	terrain.assets = load(ASSETS)
	root.add_child(terrain)
	await process_frame
	terrain.data_directory = WORLD + "terrain_data"
	data = terrain.data
	if data.get_region_count() == 0:
		_fail("No terrain loaded")
		return

	for e: Dictionary in edits:
		_apply_edit(e)

	var regions := {}
	var changed := 0
	for c: Vector2i in before:
		if before[c] != _state(_pos(c)):
			changed += 1
			regions[data.get_region_location(_pos(c))] = true
	print("%d vertices changed in %d of %d regions: %s" % [changed, regions.size(), data.get_region_count(), regions.keys()])
	if apply:
		for loc: Vector2i in regions:
			data.set_region_modified(loc, true)
			data.save_region(loc, WORLD + "terrain_data", false)
		print("Saved.")
	else:
		print("Dry run, nothing saved. Add --apply to save.")
	quit()


func _fail(message: String) -> void:
	printerr("edit_area: ", message)
	quit(1)


func _problem(e) -> String:
	if not e is Dictionary or not e.get("op") in OPS:
		return "Unknown op"
	if e.op == "maps":
		if not (e.has("x") and e.has("z") and e.has("w") and e.has("d") and e.has("heights")):
			return "A maps edit needs x, z, w, d and heights"
		var n := int(e.w) * int(e.d)
		if FileAccess.get_file_as_bytes(e.heights).size() != n * 4:
			return "heights file is not w * d float32 values"
		if e.has("textures") and FileAccess.get_file_as_bytes(e.textures).size() != n:
			return "textures file is not w * d bytes"
		return ""
	if not (e.has("x") and e.has("z") and (e.has("radius") or (e.has("half_x") and e.has("half_z")))):
		return "Missing position or size"
	var needs: String = {"raise": "amount", "flatten": "height", "paint": "texture", "ramp": "h1"}.get(e.op, "op")
	if not e.has(needs):
		return "Missing " + needs
	if e.op == "ramp" and not (e.has("h0") and e.get("axis") in ["x", "z"] and e.has("half_x")):
		return "A ramp needs h0, h1, axis x or z, and half_x / half_z"
	if e.op == "paint" and not TEXTURES.has(e.texture):
		return "Unknown texture"
	return ""


func _pos(c: Vector2i) -> Vector3:
	return Vector3(c.x, 0, c.y)


func _state(p: Vector3) -> Array:
	return [data.get_height(p), data.get_control_base_id(p), data.get_control_overlay_id(p), data.get_control_blend(p)]


## 0 outside the shape, rising to 1 over "falloff" metres inside its edge.
func _weight(e: Dictionary, c: Vector2i) -> float:
	var inside: float
	if e.has("radius"):
		inside = float(e.radius) - Vector2(c.x - float(e.x), c.y - float(e.z)).length()
	else:
		inside = minf(float(e.half_x) - absf(c.x - float(e.x)), float(e.half_z) - absf(c.y - float(e.z)))
	if inside < 0.0:
		return 0.0
	var falloff := float(e.get("falloff", 0.0 if e.op == "paint" else 8.0))
	return 1.0 if falloff <= 0.0 else smoothstep(0.0, falloff, inside)


func _on_slab(c: Vector2i) -> bool:
	for s: Dictionary in slabs:
		for r: Array in s.rects:
			if c.x >= r[0] and c.x <= r[2] and c.y >= r[1] and c.y <= r[3]:
				return true
	return false


func _apply_maps(e: Dictionary) -> void:
	var hs := FileAccess.get_file_as_bytes(e.heights).to_float32_array()
	var ts := FileAccess.get_file_as_bytes(e.textures) if e.has("textures") else PackedByteArray()
	var cs := FileAccess.get_file_as_bytes(e.controls) if e.has("controls") else PackedByteArray()
	var w := int(e.w)
	for j in int(e.d):
		for i in w:
			var k := j * w + i
			var hv := hs[k]
			var tv := ts[k] if not ts.is_empty() else 255
			var cv := cs[k * 3] if not cs.is_empty() else 255
			if is_nan(hv) and tv == 255 and cv == 255:
				continue
			var c := Vector2i(int(e.x) + i, int(e.z) + j)
			var p := _pos(c)
			if not data.has_regionp(p):
				continue
			if not before.has(c):
				before[c] = _state(p)
			if not is_nan(hv):
				data.set_height(p, hv)
			if tv != 255:
				data.set_control_base_id(p, tv)
				data.set_control_blend(p, 0.0)
			if cv != 255:
				data.set_control_base_id(p, cv)
				data.set_control_overlay_id(p, cs[k * 3 + 1])
				data.set_control_blend(p, cs[k * 3 + 2] / 255.0)


func _apply_edit(e: Dictionary) -> void:
	if e.op == "maps":
		_apply_maps(e)
		return
	var hx := float(e.get("half_x", e.get("radius", 0)))
	var hz := float(e.get("half_z", e.get("radius", 0)))
	var heights := {}   # written after the loop so smoothing reads unmodified neighbours
	for x in range(floori(float(e.x) - hx), ceili(float(e.x) + hx) + 1):
		for z in range(floori(float(e.z) - hz), ceili(float(e.z) + hz) + 1):
			var c := Vector2i(x, z)
			var p := _pos(c)
			var w := _weight(e, c)
			if w <= 0.0 or not data.has_regionp(p) or (_on_slab(c) and not e.get("allow_slabs", false)):
				continue
			if not before.has(c):
				before[c] = _state(p)
			var h: float = data.get_height(p)
			match e.op:
				"raise":
					heights[c] = h + float(e.amount) * w
				"flatten":
					heights[c] = lerpf(h, float(e.height), w)
				"ramp":
					var along := (c.x - float(e.x)) / float(e.half_x) if e.axis == "x" else (c.y - float(e.z)) / float(e.half_z)
					var target := lerpf(float(e.h0), float(e.h1), clampf(along * 0.5 + 0.5, 0.0, 1.0))
					heights[c] = lerpf(h, target, w)
				"smooth":
					var sum := 0.0
					var n := 0
					for dx in range(-2, 3):
						for dz in range(-2, 3):
							var q := p + Vector3(dx, 0, dz)
							if data.has_regionp(q):
								sum += data.get_height(q)
								n += 1
					heights[c] = lerpf(h, sum / n, w * float(e.get("strength", 1.0)))
				"paint":
					var id: int = TEXTURES[e.texture]
					if w > 0.99:
						data.set_control_base_id(p, id)
						data.set_control_blend(p, 0.0)
					else:
						data.set_control_overlay_id(p, id)
						data.set_control_blend(p, w)
	for c: Vector2i in heights:
		data.set_height(_pos(c), heights[c])
