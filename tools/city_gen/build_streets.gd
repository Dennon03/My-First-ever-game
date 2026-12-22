## Builds res://worlds/colorado/streets.tscn from tools/city_gen/out/streets.json
## (made by plan_streets.py): the road markings, draped on the terrain.
##
## Run after plan_streets.py, with the Godot editor closed:
##   Godot_console.exe --headless --path . --script res://tools/city_gen/build_streets.gd
## colorado.tscn instances streets.tscn as "Streets".
extends SceneTree

const WORLD := "res://worlds/colorado/"
const ASSETS := "res://assets/textures/terrain/wasteland_terrain_assets.tres"
const LAYOUT := "res://tools/city_gen/out/streets.json"
const OUT := "res://worlds/colorado/streets.tscn"
const MARKINGS := "res://worlds/colorado/streets_markings.res"
const PAINT_LIFT := 0.03
const COLORS := {"white": Color(0.82, 0.81, 0.75), "yellow": Color(0.86, 0.64, 0.14)}

var data: Terrain3DData


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var layout = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT))
	if not layout is Dictionary:
		_fail("Can't read " + LAYOUT + " (run plan_streets.py first)")
		return
	var terrain := Terrain3D.new()
	terrain.assets = load(ASSETS)
	root.add_child(terrain)
	await process_frame
	terrain.data_directory = WORLD + "terrain_data"
	data = terrain.data

	# One mesh, a surface per paint colour; each line split into 1 m pieces on the ground.
	var mesh := ArrayMesh.new()
	for color_name: String in COLORS:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var n := 0
		for l: Array in layout.lines:
			if l[5] == color_name:
				_stripe(st, Vector2(l[0], l[1]), Vector2(l[2], l[3]), l[4])
				n += 1
		if n == 0:
			continue
		st.commit(mesh)
		var paint := StandardMaterial3D.new()
		paint.albedo_color = COLORS[color_name]
		paint.roughness = 0.9
		mesh.surface_set_material(mesh.get_surface_count() - 1, paint)
	ResourceSaver.save(mesh, MARKINGS)

	var streets := Node3D.new()
	streets.name = "Streets"
	var markings := MeshInstance3D.new()
	markings.name = "RoadMarkings"
	markings.mesh = load(MARKINGS)
	markings.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	streets.add_child(markings)
	markings.owner = streets

	var packed := PackedScene.new()
	packed.pack(streets)
	var old_uid := ResourceLoader.get_resource_uid(OUT) if ResourceLoader.exists(OUT) else ResourceUID.INVALID_ID
	var err := ResourceSaver.save(packed, OUT)
	if old_uid != ResourceUID.INVALID_ID:
		ResourceSaver.set_uid(OUT, old_uid)
	print("Saved %s: %d paint lines -> %s" % [OUT, layout.lines.size(), error_string(err)])
	streets.free()
	quit()


func _stripe(st: SurfaceTool, a: Vector2, b: Vector2, width: float) -> void:
	var dir := (b - a).normalized()
	var side := Vector2(-dir.y, dir.x) * width * 0.5
	var pieces := maxi(ceili(a.distance_to(b)), 1)
	for i in pieces:
		var p := a.lerp(b, float(i) / pieces)
		var q := a.lerp(b, float(i + 1) / pieces)
		var v := [_paint(p - side), _paint(q - side), _paint(q + side), _paint(p + side)]
		# Front faces are clockwise seen from above; pick the winding that faces up.
		var up := ((v[1] - v[0]) as Vector3).cross(v[2] - v[0]).y > 0.0
		for k in ([0, 2, 1, 0, 3, 2] if up else [0, 1, 2, 0, 2, 3]):
			st.set_normal(Vector3.UP)
			st.add_vertex(v[k])


func _paint(p: Vector2) -> Vector3:
	return Vector3(p.x, data.get_height(Vector3(p.x, 0, p.y)) + PAINT_LIFT, p.y)


func _fail(message: String) -> void:
	printerr("build_streets: ", message)
	quit(1)
