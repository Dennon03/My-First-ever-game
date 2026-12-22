## A trinket lying out in the world. Glows, slowly spins and has a faint light beam so it
## can be spotted from a distance. Press E nearby to pick it up (see player_interact.gd).
## Snaps itself onto the terrain, so it can be placed anywhere at any height.
extends Node3D

const Catalog := preload("res://scripts/base/trinket_catalog.gd")

@export var trinket_id := "pocket_watch"
## Height above the ground the trinket floats at.
@export var hover := 0.7
@export var interact_radius := 2.2

var _model: Node3D
var _t := randf() * TAU


func _ready() -> void:
	if BaseState.is_found(trinket_id):
		queue_free()
		return
	add_to_group("interactable")
	var terrain := get_tree().root.find_child("Terrain3D", true, false)
	if terrain:
		var h: float = terrain.data.get_height(global_position)
		if not is_nan(h):
			global_position.y = h
	_model = Catalog.make_model(trinket_id)
	_model.scale = Vector3.ONE * 2.6
	add_child(_model)

	var light := OmniLight3D.new()
	light.light_color = Color(1.0, 0.85, 0.5)
	light.light_energy = 1.5
	light.omni_range = 3.5
	light.position.y = hover + 0.3
	add_child(light)

	var beam := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = 0.02
	mesh.bottom_radius = 0.08
	mesh.height = 14.0
	mesh.radial_segments = 8
	mesh.cap_top = false
	mesh.cap_bottom = false
	beam.mesh = mesh
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = Color(1.0, 0.8, 0.4, 0.35)
	beam.material_override = m
	beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	beam.position.y = 7.0
	add_child(beam)


func _process(delta: float) -> void:
	if _model:
		_t += delta
		_model.position.y = hover + sin(_t * 2.0) * 0.08
		_model.rotation.y += delta * 0.8


func get_prompt() -> String:
	return "[E] Pick up %s" % Catalog.display_name(trinket_id)


func interact() -> String:
	BaseState.collect(trinket_id)
	queue_free()
	var msg := "Found: %s. %s" % [Catalog.display_name(trinket_id), Catalog.note(trinket_id)]
	return msg + "\nTake it home to the shelf."
