## Exports the live terrain (with all hand edits) to raw maps for planning tools.
##   Godot_console.exe --headless --path . --script res://tools/world_gen/export_maps.gd -- --out=<dir> [--data=<res dir>]
## Default <dir>: tools/city_gen/out/maps (what plan_city.py reads).
## --data reads another terrain_data folder instead (e.g. a backup, to restore from).
## Writes height.f32 (float32) and texture.u8 (base texture id, overlay id, blend 0-255),
## both <size> x <size> row-major (z rows, x columns), plus info.json with the origin.
extends SceneTree

const WORLD := "res://worlds/colorado/"
const ASSETS := "res://assets/textures/terrain/wasteland_terrain_assets.tres"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var out := ""
	var data_dir := WORLD + "terrain_data"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		elif a.begins_with("--data="):
			data_dir = a.trim_prefix("--data=")
	if out == "":
		out = ProjectSettings.globalize_path("res://tools/city_gen/out/maps")
	var terrain := Terrain3D.new()
	terrain.assets = load(ASSETS)
	root.add_child(terrain)
	await process_frame
	terrain.data_directory = data_dir
	var data := terrain.data
	var size := 1280
	var half := size / 2
	var heights := PackedFloat32Array()
	heights.resize(size * size)
	var tex := PackedByteArray()
	tex.resize(size * size * 3)
	for z in size:
		for x in size:
			var p := Vector3(x - half, 0, z - half)
			var i := z * size + x
			heights[i] = data.get_height(p) if data.has_regionp(p) else NAN
			tex[i * 3] = data.get_control_base_id(p)
			tex[i * 3 + 1] = data.get_control_overlay_id(p)
			tex[i * 3 + 2] = int(data.get_control_blend(p) * 255.0)
	DirAccess.make_dir_recursive_absolute(out)
	var f := FileAccess.open(out.path_join("height.f32"), FileAccess.WRITE)
	f.store_buffer(heights.to_byte_array())
	f.close()
	f = FileAccess.open(out.path_join("texture.u8"), FileAccess.WRITE)
	f.store_buffer(tex)
	f.close()
	f = FileAccess.open(out.path_join("info.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify({"size": size, "origin_x": -half, "origin_z": -half}))
	f.close()
	print("Exported ", size, "x", size, " to ", out)
	quit()
