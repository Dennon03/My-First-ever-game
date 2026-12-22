## Builds res://worlds/colorado/city.tscn from tools/city_gen/out/city_layout.json:
## every building (instanced from its glTF, so re-exporting a building updates the city),
## parking stripes draped on the terrain, and lot light poles.
##
## Run after plan_city.py (and after the terrain edits, so stripes sit on the final ground):
##   Godot_console.exe --headless --path . --script res://tools/city_gen/build_city.gd
## Then reload the project in the editor. colorado.tscn instances city.tscn as "City".
extends SceneTree

const WORLD := "res://worlds/colorado/"
const ASSETS := "res://assets/textures/terrain/wasteland_terrain_assets.tres"
const LAYOUT := "res://tools/city_gen/out/city_layout.json"
const LIGHT := "res://assets/buildings/lot_light/lot_light.gltf"
const OUT := "res://worlds/colorado/city.tscn"
const STRIPES := "res://worlds/colorado/city_parking_stripes.res"

var data: Terrain3DData


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var layout = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT))
	if not layout is Dictionary:
		_fail("Can't read " + LAYOUT + " (run plan_city.py first)")
		return
	var terrain := Terrain3D.new()
	terrain.assets = load(ASSETS)
	root.add_child(terrain)
	await process_frame
	terrain.data_directory = WORLD + "terrain_data"
	data = terrain.data

	var city := Node3D.new()
	city.name = "City"
	var buildings := Node3D.new()
	buildings.name = "Buildings"
	city.add_child(buildings)
	var counts := {}
	for b: Dictionary in layout.buildings:
		var scene: PackedScene = load(b.scene)
		if scene == null:
			_fail("Can't load " + b.scene + " (open the project once so Godot imports it)")
			return
		var inst := scene.instantiate()
		counts[b.name] = counts.get(b.name, 0) + 1
		inst.name = _pascal(b.name) + ("" if counts[b.name] == 1 else str(counts[b.name]))
		inst.position = Vector3(b.x, b.y, b.z)
		inst.rotation_degrees.y = b.yaw
		buildings.add_child(inst)

	# Parking stripes: one mesh, each line split into short pieces that follow the ground.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s: Array in layout.stripes:
		_stripe(st, Vector2(s[0], s[1]), Vector2(s[2], s[3]), 0.15)
	var mesh := st.commit()
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.82, 0.8, 0.72)
	paint.roughness = 0.9
	mesh.surface_set_material(0, paint)
	ResourceSaver.save(mesh, STRIPES)
	var stripes := MeshInstance3D.new()
	stripes.name = "ParkingStripes"
	stripes.mesh = load(STRIPES)
	stripes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	city.add_child(stripes)

	var lights := Node3D.new()
	lights.name = "LotLights"
	city.add_child(lights)
	var light_scene: PackedScene = load(LIGHT)
	var n := 0
	for p: Array in layout.lights:
		var l := light_scene.instantiate()
		n += 1
		l.name = "LotLight%d" % n
		l.position = Vector3(p[0], data.get_height(Vector3(p[0], 0, p[1])), p[1])
		lights.add_child(l)

	for node in city.find_children("*", "", true, false):
		if node.get_parent() == city or node.get_parent() in [buildings, lights]:
			node.owner = city
	var packed := PackedScene.new()
	packed.pack(city)
	var old_uid := ResourceLoader.get_resource_uid(OUT) if ResourceLoader.exists(OUT) else ResourceUID.INVALID_ID
	var err := ResourceSaver.save(packed, OUT)
	if old_uid != ResourceUID.INVALID_ID:
		ResourceSaver.set_uid(OUT, old_uid)
	print("Saved %s: %d buildings, %d stripes, %d lights -> %s" % [OUT, layout.buildings.size(), layout.stripes.size(), n, error_string(err)])
	city.free()
	quit()


func _stripe(st: SurfaceTool, a: Vector2, b: Vector2, width: float) -> void:
	var dir := (b - a).normalized()
	var side := Vector2(-dir.y, dir.x) * width * 0.5
	var pieces := maxi(ceili(a.distance_to(b)), 1)
	for i in pieces:
		var p := a.lerp(b, float(i) / pieces)
		var q := a.lerp(b, float(i + 1) / pieces)
		var v := [_on_ground(p - side), _on_ground(q - side), _on_ground(q + side), _on_ground(p + side)]
		for k in [0, 1, 2, 0, 2, 3]:   # clockwise seen from above = front face in Godot
			st.set_normal(Vector3.UP)
			st.add_vertex(v[k])


func _on_ground(p: Vector2) -> Vector3:
	return Vector3(p.x, data.get_height(Vector3(p.x, 0, p.y)) + 0.04, p.y)


func _pascal(s: String) -> String:
	var out := ""
	for part in s.split("_"):
		out += part.capitalize()
	return out


func _fail(message: String) -> void:
	printerr("build_city: ", message)
	quit(1)
