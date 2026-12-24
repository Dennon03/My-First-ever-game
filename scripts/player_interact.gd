## Lets the bot use things nearby: E interacts with the best node in the "interactable"
## group within its interact_radius - the nearest, favouring what the bot faces.
## An interactable has `interact_radius`, `get_prompt() -> String` (shown on screen;
## empty hides it) and `interact() -> String` (a message to show, or ""), and may have
## `can_target() -> bool` to rule itself out (e.g. junk while the bot's hands are full).
## F9 wipes the save (home base and salvage) and restarts the scene (for testing).
extends Node

const HUD := preload("res://scripts/ui/hud.gd")

var _hud: CanvasLayer
var _target: Node3D

@onready var _player: CharacterBody3D = get_parent()


func _ready() -> void:
	_hud = HUD.new()
	add_child(_hud)


func _physics_process(_delta: float) -> void:
	_target = null
	var prompt := ""
	var tool_busy := SalvageTool.find(self) != null and SalvageTool.find(self).busy
	if _player.accepts_input() and not tool_busy:
		var me := _player.global_position + Vector3(0, 0.9, 0)
		var fwd: Vector3 = _player.facing()
		var best := INF
		for n in get_tree().get_nodes_in_group("interactable"):
			var to: Vector3 = (n as Node3D).global_position - me
			var d := to.length()
			if d >= float(n.interact_radius):
				continue
			if n.has_method("can_target") and not n.can_target():
				continue
			var flat := Vector3(to.x, 0, to.z)
			var ahead := fwd.dot(flat.normalized()) if flat.length() > 0.05 else 1.0
			var score := d * (1.6 - 0.6 * ahead)     # things behind count as further away
			if score < best:
				best = score
				_target = n
				prompt = n.get_prompt()        # may be empty: E still works
		if prompt == "":
			var tool := SalvageTool.find(self)
			if tool and tool.held:
				prompt = "Q  Set down"
			elif tool and tool.cart:
				prompt = "Q  Let go of the cart"
	if _player.vehicle and _player.vehicle.has_method("drive_prompt"):
		prompt = _player.vehicle.drive_prompt()
	_hud.set_prompt(prompt)


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	var tool := SalvageTool.find(self)
	if tool and tool.busy:
		return
	if event.physical_keycode == KEY_E and _target and is_instance_valid(_target):
		var msg: String = _target.interact()
		if msg != "":
			_hud.toast(msg)
		get_viewport().set_input_as_handled()
	elif event.keycode == KEY_F9:
		BaseState.reset()
		Salvage.reset()
		get_tree().reload_current_scene()
