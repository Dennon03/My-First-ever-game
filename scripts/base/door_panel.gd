## A control panel for the depot's blast door (bay_door.gd): press E to open or close it.
## The panel's screen and light show the door state (red sealed, amber cycling, green open).
extends Node3D

@export var door_path: NodePath
@export var interact_radius := 2.2

var _door: Node
var _screen: MeshInstance3D
var _light: OmniLight3D
var _blink := 0.0


func _ready() -> void:
	add_to_group("interactable")
	_door = get_node(door_path)
	_screen = MeshInstance3D.new()
	var q := BoxMesh.new()
	q.size = Vector3(0.32, 0.2, 0.02)
	_screen.mesh = q
	var m := StandardMaterial3D.new()
	m.emission_enabled = true
	m.emission_energy_multiplier = 2.5
	_screen.material_override = m
	add_child(_screen)
	_light = OmniLight3D.new()
	_light.position = Vector3(0, 0, 0.15)
	_light.light_energy = 0.5
	_light.omni_range = 1.6
	add_child(_light)


func _process(delta: float) -> void:
	var c: Color = _door.status_color()
	if _door.is_moving():
		_blink += delta * 4.0
		c = c * (0.55 + 0.45 * absf(sin(_blink)))
	var m := _screen.material_override as StandardMaterial3D
	m.albedo_color = c
	m.emission = c
	_light.light_color = c


func get_prompt() -> String:
	return _door.panel_prompt()


func interact() -> String:
	return _door.toggle()
