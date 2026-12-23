## A bit of litter for the backpack vacuum: a can, bottle, wrapper, paper, cup, tin,
## battery or rag. Purely visual (no collision); built from primitive meshes, with the
## materials shared between all litter.
class_name SmallTrash
extends Node3D

var id := ""
var kind := "can"
var sucking := false

static var _mats := {}


func setup(p_id: String, p_kind: String) -> SmallTrash:
	id = p_id
	kind = p_kind
	name = "Litter_" + id
	return self


func _ready() -> void:
	add_to_group("small_trash")
	var r := RandomNumberGenerator.new()
	r.seed = hash(id)
	match kind:
		"can":
			var c: String = ["can_red", "can_silver", "can_blue", "can_green"][r.randi() % 4]
			var crushed := r.randf() < 0.4
			var m := _cyl(0.033, 0.033, 0.12, c)
			if crushed:
				m.scale = Vector3(1.15, 0.35, 1.15)
				m.position.y = 0.021
			else:
				m.rotation.z = PI / 2
				m.position.y = 0.033
		"bottle":
			var c: String = ["glass_green", "glass_brown", "glass_clear"][r.randi() % 3]
			var body := _cyl(0.035, 0.035, 0.18, c)
			var neck := _cyl(0.013, 0.03, 0.07, c)
			neck.position.y = 0.125
			neck.reparent(body, false)
			body.rotation.z = PI / 2
			body.position.y = 0.035
		"wrapper":
			var m := _box(Vector3(0.14, 0.012, 0.09), ["wrap_yellow", "wrap_red", "wrap_blue", "wrap_white"][r.randi() % 4])
			m.position.y = 0.01
			m.rotation = Vector3(r.randf_range(-0.2, 0.2), 0, r.randf_range(-0.2, 0.2))
		"paper":
			if r.randf() < 0.5:
				var m := _sphere(0.045, "paper")
				m.scale = Vector3(1.0, 0.8, 1.1)
				m.position.y = 0.035
			else:
				var m := _box(Vector3(0.21, 0.003, 0.297), "paper")
				m.position.y = 0.004
				m.rotation = Vector3(r.randf_range(-0.05, 0.05), 0, r.randf_range(-0.08, 0.08))
		"cup":
			var m := _cyl(0.045, 0.032, 0.1, "foam")
			m.rotation.z = PI / 2
			m.position.y = 0.04
		"tin":
			var m := _cyl(0.042, 0.042, 0.065, "tin")
			if r.randf() < 0.5:
				m.position.y = 0.0325
			else:
				m.rotation.z = PI / 2
				m.position.y = 0.042
		"battery":
			var m := _cyl(0.013, 0.013, 0.05, "battery")
			m.rotation.z = PI / 2
			m.position.y = 0.013
		"rag":
			var m := _box(Vector3(0.26, 0.015, 0.2), ["rag_grey", "rag_blue", "rag_brown"][r.randi() % 3])
			m.position.y = 0.008
			m.rotation = Vector3(r.randf_range(-0.1, 0.1), 0, r.randf_range(-0.1, 0.1))
	rotation.y = r.randf() * TAU


func _cyl(r_top: float, r_bot: float, h: float, mat: String) -> MeshInstance3D:
	var c := CylinderMesh.new()
	c.top_radius = r_top
	c.bottom_radius = r_bot
	c.height = h
	c.radial_segments = 10
	c.rings = 1
	return _add(c, mat)


func _box(size: Vector3, mat: String) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = size
	return _add(b, mat)


func _sphere(r: float, mat: String) -> MeshInstance3D:
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2
	s.radial_segments = 8
	s.rings = 4
	return _add(s, mat)


func _add(mesh: Mesh, mat: String) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = material(mat)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi


static func material(key: String) -> StandardMaterial3D:
	if _mats.has(key):
		return _mats[key]
	var specs := {
		"can_red": [Color(0.7, 0.1, 0.08), 0.35, 0.8], "can_silver": [Color(0.72, 0.72, 0.7), 0.3, 0.9],
		"can_blue": [Color(0.15, 0.3, 0.65), 0.35, 0.8], "can_green": [Color(0.2, 0.5, 0.2), 0.35, 0.8],
		"glass_green": [Color(0.2, 0.45, 0.25, 0.75), 0.1, 0.0], "glass_brown": [Color(0.4, 0.22, 0.08, 0.8), 0.1, 0.0],
		"glass_clear": [Color(0.75, 0.8, 0.8, 0.5), 0.1, 0.0],
		"wrap_yellow": [Color(0.9, 0.75, 0.1), 0.4, 0.3], "wrap_red": [Color(0.8, 0.15, 0.1), 0.4, 0.3],
		"wrap_blue": [Color(0.2, 0.35, 0.8), 0.4, 0.3], "wrap_white": [Color(0.85, 0.85, 0.8), 0.4, 0.3],
		"paper": [Color(0.82, 0.8, 0.72), 0.9, 0.0], "foam": [Color(0.9, 0.9, 0.86), 0.8, 0.0],
		"tin": [Color(0.6, 0.6, 0.58), 0.4, 0.85], "battery": [Color(0.12, 0.12, 0.12), 0.5, 0.4],
		"rag_grey": [Color(0.4, 0.4, 0.38), 1.0, 0.0], "rag_blue": [Color(0.2, 0.28, 0.4), 1.0, 0.0],
		"rag_brown": [Color(0.38, 0.28, 0.2), 1.0, 0.0],
	}
	var s: Array = specs.get(key, [Color.MAGENTA, 0.5, 0.0])
	var m := StandardMaterial3D.new()
	m.albedo_color = s[0]
	m.roughness = s[1]
	m.metallic = s[2]
	if s[0].a < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mats[key] = m
	return m
