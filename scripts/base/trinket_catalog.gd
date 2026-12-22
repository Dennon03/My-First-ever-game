## Every trinket the bot can find: its name, a short note and a small model built from
## primitive meshes (real-world size in metres, resting on y = 0).
## To add a trinket: add an entry to ITEMS and a branch in make_model(), then place a
## TrinketPickup with that id in the world.
extends RefCounted

const ITEMS := {
	"pocket_watch": {"name": "Pocket Watch", "note": "Stopped at 4:17. Still pretty."},
	"tin_rocket": {"name": "Tin Rocket", "note": "Somebody's toy. It never got to fly."},
	"old_key": {"name": "Old Key", "note": "Opens something, somewhere."},
	"teacup": {"name": "Teacup", "note": "Not a single chip in it."},
	"snow_globe": {"name": "Snow Globe", "note": "A little world where it still snows."},
	"harmonica": {"name": "Harmonica", "note": "Makes a sound when the wind blows through it."},
	"light_bulb": {"name": "Light Bulb", "note": "The filament is still whole."},
}


static func display_name(id: String) -> String:
	return ITEMS.get(id, {}).get("name", id.capitalize())


static func note(id: String) -> String:
	return ITEMS.get(id, {}).get("note", "")


static func make_model(id: String) -> Node3D:
	var root := Node3D.new()
	root.name = id
	match id:
		"pocket_watch":
			var brass := _mat(Color(0.83, 0.65, 0.3), 0.9, 0.3)
			_add(root, _cyl(0.045, 0.045, 0.016), brass, Vector3(0, 0.047, 0), Vector3(90, 0, 0))
			_add(root, _cyl(0.039, 0.039, 0.004), _mat(Color(0.95, 0.93, 0.86)), Vector3(0, 0.047, 0.008), Vector3(90, 0, 0))
			_add(root, _box(0.003, 0.028, 0.002), _mat(Color(0.1, 0.1, 0.1)), Vector3(0.006, 0.058, 0.011), Vector3(0, 0, -25))
			_add(root, _box(0.003, 0.02, 0.002), _mat(Color(0.1, 0.1, 0.1)), Vector3(-0.004, 0.044, 0.011), Vector3(0, 0, 120))
			_add(root, _cyl(0.007, 0.007, 0.01), brass, Vector3(0, 0.097, 0))
			_add(root, _torus(0.008, 0.013), brass, Vector3(0, 0.112, 0), Vector3(90, 0, 0))
		"tin_rocket":
			var red := _mat(Color(0.8, 0.15, 0.12), 0.6, 0.35)
			var silver := _mat(Color(0.8, 0.8, 0.82), 0.9, 0.25)
			_add(root, _cyl(0.03, 0.03, 0.14), red, Vector3(0, 0.1, 0))
			_add(root, _cyl(0.0, 0.03, 0.06), silver, Vector3(0, 0.2, 0))
			_add(root, _sphere(0.013), _mat(Color(0.3, 0.6, 0.9), 0.2, 0.1), Vector3(0, 0.13, 0.024))
			for i in 3:
				var a := TAU * i / 3.0
				_add(root, _box(0.005, 0.06, 0.045), silver,
						Vector3(sin(a) * 0.04, 0.045, cos(a) * 0.04), Vector3(0, rad_to_deg(a), 0))
		"old_key":
			var iron := _mat(Color(0.45, 0.4, 0.33), 0.8, 0.55)
			_add(root, _torus(0.012, 0.022), iron, Vector3(-0.055, 0.005, 0))
			_add(root, _cyl(0.0055, 0.0055, 0.085), iron, Vector3(0.008, 0.006, 0), Vector3(0, 0, 90))
			_add(root, _box(0.008, 0.008, 0.022), iron, Vector3(0.04, 0.006, 0.012))
			_add(root, _box(0.006, 0.008, 0.014), iron, Vector3(0.028, 0.006, 0.008))
		"teacup":
			var china := _mat(Color(0.93, 0.94, 0.97), 0.0, 0.2)
			_add(root, _cyl(0.065, 0.05, 0.008), china, Vector3(0, 0.004, 0))
			_add(root, _cyl(0.042, 0.028, 0.05), china, Vector3(0, 0.033, 0))
			_add(root, _cyl(0.0425, 0.0425, 0.006), _mat(Color(0.25, 0.45, 0.75)), Vector3(0, 0.05, 0))
			_add(root, _cyl(0.038, 0.038, 0.002), _mat(Color(0.35, 0.2, 0.1)), Vector3(0, 0.052, 0))
			_add(root, _torus(0.009, 0.015), china, Vector3(0.045, 0.035, 0), Vector3(90, 0, 0))
		"snow_globe":
			_add(root, _cyl(0.045, 0.055, 0.03), _mat(Color(0.35, 0.2, 0.1)), Vector3(0, 0.015, 0))
			_add(root, _cyl(0.04, 0.04, 0.006), _mat(Color(0.97, 0.97, 1.0)), Vector3(0, 0.034, 0))
			_add(root, _cyl(0.0, 0.018, 0.045), _mat(Color(0.15, 0.4, 0.2)), Vector3(0, 0.06, 0))
			var glass := _mat(Color(0.8, 0.9, 1.0, 0.25), 0.0, 0.05)
			glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			_add(root, _sphere(0.05), glass, Vector3(0, 0.072, 0))
		"harmonica":
			var steel := _mat(Color(0.78, 0.78, 0.8), 0.9, 0.25)
			_add(root, _box(0.1, 0.022, 0.026), steel, Vector3(0, 0.013, 0))
			_add(root, _box(0.092, 0.01, 0.002), _mat(Color(0.05, 0.05, 0.05)), Vector3(0, 0.013, 0.0131))
			for i in 11:
				_add(root, _box(0.0015, 0.011, 0.003), steel, Vector3(-0.046 + i * 0.0092, 0.013, 0.0135))
		"light_bulb":
			var glass := _mat(Color(1.0, 0.97, 0.85, 0.45), 0.0, 0.05)
			glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			_add(root, _sphere(0.006), _mat(Color(0.1, 0.1, 0.1)), Vector3(0, 0.004, 0))
			_add(root, _cyl(0.012, 0.012, 0.025), _mat(Color(0.75, 0.75, 0.72), 0.9, 0.3), Vector3(0, 0.018, 0))
			_add(root, _cyl(0.019, 0.012, 0.02), glass, Vector3(0, 0.04, 0))
			_add(root, _sphere(0.032), glass, Vector3(0, 0.072, 0))
			var glow := _mat(Color(1.0, 0.8, 0.4))
			glow.emission_enabled = true
			glow.emission = Color(1.0, 0.7, 0.3)
			_add(root, _box(0.012, 0.012, 0.002), glow, Vector3(0, 0.072, 0))
		_:
			_add(root, _box(0.06, 0.06, 0.06), _mat(Color(1, 0, 1)), Vector3(0, 0.03, 0))
	return root


static func _add(parent: Node3D, mesh: Mesh, m: Material, pos: Vector3, rot_deg := Vector3.ZERO) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)


static func _mat(c: Color, metal := 0.0, rough := 0.6) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.metallic = metal
	m.roughness = rough
	return m


static func _cyl(top: float, bottom: float, h: float) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.top_radius = top
	m.bottom_radius = bottom
	m.height = h
	m.radial_segments = 20
	m.rings = 1
	return m


static func _box(x: float, y: float, z: float) -> BoxMesh:
	var m := BoxMesh.new()
	m.size = Vector3(x, y, z)
	return m


static func _sphere(r: float) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = r
	m.height = r * 2
	m.radial_segments = 20
	m.rings = 10
	return m


static func _torus(inner: float, outer: float) -> TorusMesh:
	var m := TorusMesh.new()
	m.inner_radius = inner
	m.outer_radius = outer
	m.rings = 20
	m.ring_segments = 8
	return m
