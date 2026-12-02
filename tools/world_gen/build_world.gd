## Builds a world scene from the maps made by a generate_*.py script.
##
## Creates: Terrain3D (heights + painted textures), toxic sludge surfaces
## (lakes, crater ponds, river ribbon), sky / fog / sun, and a starting camera.
##
## Pick the world with --preset (required, so a world isn't rebuilt by accident:
## rebuilding REPLACES that world's terrain, including any hand sculpting):
##   colorado  -> res://worlds/colorado/...      (maps from generate_colorado.py)
##
## Run from the project folder; don't have the target scene open in the editor:
##   Godot_v4.7.2-stable_win64_console.exe --headless --path . --script res://tools/world_gen/build_world.gd -- --preset=colorado
extends SceneTree

const ASSETS := "res://assets/textures/terrain/wasteland_terrain_assets.tres"
const WATER_MAT_PATH := "res://assets/materials/toxic_water.tres"
const PRESETS := {
	"colorado": {"maps": "res://tools/world_gen/out/colorado/"},
}


func _initialize() -> void:
	_build.call_deferred()


func _build() -> void:
	var preset := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--preset="):
			preset = a.trim_prefix("--preset=")
	if not PRESETS.has(preset):
		push_error("Pass -- --preset=<%s>" % "|".join(PRESETS.keys()))
		quit(1)
		return
	if FileAccess.file_exists("res://worlds/%s/LOCKED" % preset):
		printerr("This map is permanent (see worlds/%s/LOCKED). Use edit_area.gd instead." % preset)
		quit(1)
		return
	var cfg: Dictionary = PRESETS[preset]
	var maps: String = cfg.maps
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(maps + "world.json"))
	var scene_path: String = cfg.get("scene", info.get("scene", ""))
	var data_dir: String = cfg.get("data_dir", info.get("data_dir", ""))
	var size: int = info.size
	var half := size / 2.0

	var world := Node3D.new()
	world.name = "World"
	root.add_child(world)

	# --- Terrain ------------------------------------------------------------
	var terrain := Terrain3D.new()
	terrain.name = "Terrain3D"
	terrain.assets = load(ASSETS)
	world.add_child(terrain)
	await process_frame
	# World edges must align to region boundaries (set after entering the tree).
	terrain.change_region_size(int(info.get("region_size", 256)))
	print("Region size: ", terrain.region_size)

	terrain.material.world_background = Terrain3DMaterial.FLAT if info.get("world_background", "none") == "flat" else Terrain3DMaterial.NONE
	terrain.material.auto_shader_enabled = false

	var height_img := _load_raw(maps + "heightmap.r32", size)
	var control_img := _load_raw(maps + "control.r32", size)
	terrain.data.import_images([height_img, control_img, null], Vector3(-half, 0, -half), 0.0, 1.0)

	_clear_dir(data_dir)
	terrain.data_directory = data_dir
	terrain.data.save_directory(data_dir)
	print("Terrain regions saved: ", terrain.data.get_region_count())

	# --- Toxic sludge surfaces -------------------------------------------------
	var water_mat := _get_water_material()
	var lakes: Array = info.get("lakes", [])
	var n := 1
	for l: Dictionary in lakes:
		var lake := MeshInstance3D.new()
		lake.name = "ToxicLake" if lakes.size() == 1 else "ToxicLake%d" % n
		lake.mesh = _lake_mesh(l.strips)
		lake.material_override = water_mat
		lake.position = Vector3(0, float(l.level) + 0.3, 0)  # match river surface offset
		world.add_child(lake)
		n += 1

	var ponds := Node3D.new()
	ponds.name = "CraterPonds"
	world.add_child(ponds)
	n = 1
	for p: Dictionary in info.ponds:
		var disc := CylinderMesh.new()
		disc.top_radius = p.radius
		disc.bottom_radius = p.radius
		disc.height = 0.02
		disc.rings = 1
		disc.radial_segments = 48
		var pond := MeshInstance3D.new()
		pond.name = "Pond%d" % n
		pond.mesh = disc
		pond.material_override = water_mat
		pond.position = Vector3(p.x, p.level, p.z)
		ponds.add_child(pond)
		n += 1

	if info.has("river"):
		var river := MeshInstance3D.new()
		river.name = "ToxicRiver"
		river.mesh = _river_mesh(info.river)
		river.material_override = water_mat
		world.add_child(river)

	# --- Atmosphere ---------------------------------------------------------
	world.add_child(_make_environment(float(info.get("fog_density", 0.0035))))

	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.light_color = Color(1.0, 0.84, 0.62)
	sun.light_energy = 1.1
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 600.0
	sun.rotation_degrees = Vector3(-32, -140, 0)
	world.add_child(sun)

	var cam := Camera3D.new()
	cam.name = "OverviewCamera"
	cam.far = 3000.0
	var cam_pos := Vector3(-40, 55, 190)
	var cam_target := Vector3(60, 10, -120)
	if info.has("camera"):
		cam_pos = Vector3(info.camera.pos[0], info.camera.pos[1], info.camera.pos[2])
		cam_target = Vector3(info.camera.target[0], info.camera.target[1], info.camera.target[2])
	cam.transform = Transform3D(Basis.looking_at(cam_target - cam_pos), cam_pos)
	cam.set_script(load("res://scripts/fly_camera.gd"))  # WASD + mouse to explore when running
	world.add_child(cam)

	# --- Save scene -----------------------------------------------------------
	# Own only our nodes; Terrain3D's internal helper children must not be saved.
	for node in world.find_children("*", "", true, false):
		if not terrain.is_ancestor_of(node):
			node.owner = world
	# Carry over scenes placed by hand at the top level (the player, props, ...).
	# Off-tree, so their scripts don't run and alter what gets saved.
	root.remove_child(world)
	if ResourceLoader.exists(scene_path):
		var old: Node = (load(scene_path) as PackedScene).instantiate()
		for child in old.get_children():
			if child.scene_file_path != "":
				old.remove_child(child)
				child.owner = null
				world.add_child(child)
				child.owner = world
				print("Kept ", child.name)
		old.free()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(scene_path.get_base_dir()))
	var old_uid := ResourceLoader.get_resource_uid(scene_path)  # keep main-scene link
	var packed := PackedScene.new()
	packed.pack(world)
	var err := ResourceSaver.save(packed, scene_path)
	if old_uid != ResourceUID.INVALID_ID:
		ResourceSaver.set_uid(scene_path, old_uid)
	print("Saved ", scene_path, " -> ", error_string(err))
	quit()


func _load_raw(path: String, size: int) -> Image:
	var bytes := FileAccess.get_file_as_bytes(path)
	return Image.create_from_data(size, size, false, Image.FORMAT_RF, bytes)


func _clear_dir(dir_path: String) -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(dir_path))
	for f in DirAccess.get_files_at(dir_path):
		if f.begins_with("terrain3d") and f.ends_with(".res"):
			DirAccess.remove_absolute(dir_path.path_join(f))


func _get_water_material() -> ShaderMaterial:
	if ResourceLoader.exists(WATER_MAT_PATH):
		return load(WATER_MAT_PATH)
	var mat := ShaderMaterial.new()
	mat.shader = load("res://assets/shaders/toxic_water.gdshader")
	mat.set_shader_parameter("ripple_a", _noise_tex(1, 0.012, true))
	mat.set_shader_parameter("ripple_b", _noise_tex(2, 0.02, true))
	mat.set_shader_parameter("scum_noise", _noise_tex(3, 0.008, false))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(WATER_MAT_PATH.get_base_dir()))
	ResourceSaver.save(mat, WATER_MAT_PATH)
	return load(WATER_MAT_PATH)


## Flat water surface made of [x0, z0, x1, z1] rectangles, so it has the lake's own shape.
func _lake_mesh(strips: Array) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for r: Array in strips:
		var a := Vector3(r[0], 0, r[1])
		var b := Vector3(r[2], 0, r[1])
		var c := Vector3(r[2], 0, r[3])
		var d := Vector3(r[0], 0, r[3])
		for vtx in [a, b, c, a, c, d]:
			st.set_normal(Vector3.UP)
			st.add_vertex(vtx)
	return st.commit()


## Flat ribbon following the river centreline; splits where points jump (reservoir).
func _river_mesh(points: Array) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var strips: Array = [[]]
	for i in points.size():
		var p: Dictionary = points[i]
		var v := Vector3(p.x, p.y + 0.3, p.z)
		if not strips[-1].is_empty() and v.distance_to(strips[-1][-1].pos) > 12.0:
			strips.append([])
		strips[-1].append({"pos": v, "w": float(p.w) * 1.15})
	for strip: Array in strips:
		# Shared left/right edge per point (averaged direction) so segments join seamlessly.
		var edges: Array = []
		for i in strip.size():
			var prev: Vector3 = strip[max(i - 1, 0)].pos
			var next: Vector3 = strip[min(i + 1, strip.size() - 1)].pos
			var dir := Vector3(next.x - prev.x, 0, next.z - prev.z).normalized()
			var side := Vector3(-dir.z, 0, dir.x) * float(strip[i].w)
			edges.append([strip[i].pos - side, strip[i].pos + side])
		for i in range(strip.size() - 1):
			var a_l: Vector3 = edges[i][0]
			var a_r: Vector3 = edges[i][1]
			var b_l: Vector3 = edges[i + 1][0]
			var b_r: Vector3 = edges[i + 1][1]
			for vtx in [a_l, b_l, a_r, a_r, b_l, b_r]:
				st.set_normal(Vector3.UP)
				st.add_vertex(vtx)
	return st.commit()


func _noise_tex(seed: int, freq: float, normal: bool) -> NoiseTexture2D:
	var n := FastNoiseLite.new()
	n.seed = seed
	n.frequency = freq
	n.fractal_octaves = 4
	var t := NoiseTexture2D.new()
	t.width = 512
	t.height = 512
	t.seamless = true
	t.as_normal_map = normal
	t.bump_strength = 6.0
	t.noise = n
	return t


func _make_environment(fog_density: float) -> WorldEnvironment:
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.30, 0.33, 0.27)
	sky_mat.sky_horizon_color = Color(0.66, 0.60, 0.42)
	sky_mat.ground_horizon_color = Color(0.50, 0.46, 0.34)
	sky_mat.ground_bottom_color = Color(0.16, 0.14, 0.11)
	sky_mat.sun_angle_max = 20.0
	var sky := Sky.new()
	sky.sky_material = sky_mat

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.05
	env.glow_enabled = true
	env.glow_intensity = 0.6
	env.glow_bloom = 0.05
	# Sickly yellow-green haze over everything.
	env.fog_enabled = true
	env.fog_light_color = Color(0.58, 0.56, 0.38)
	env.fog_density = fog_density
	env.fog_sky_affect = 0.6
	env.fog_aerial_perspective = 0.4
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.85

	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	we.environment = env
	return we
