## Lets the bot use things nearby: E interacts with the closest node in the
## "interactable" group that is within its interact_radius.
## An interactable has `interact_radius`, `get_prompt() -> String` (shown on screen;
## empty hides it) and `interact() -> String` (a message to show, or "").
## F9 wipes the home base save (for testing).
extends Node

const HUD := preload("res://scripts/ui/hud.gd")

var _hud: CanvasLayer
var _target: Node3D

@onready var _player: CharacterBody3D = get_parent()


func _ready() -> void:
	_hud = HUD.new()
	add_child(_hud)
	if BaseState.shelf.is_empty() and BaseState.carried.is_empty():
		_hud.toast("Depot 07 online. Clean up the city, and bring home anything worth keeping.", 7.0)


func _physics_process(_delta: float) -> void:
	_target = null
	var prompt := ""
	if _player.controlling:
		var me := _player.global_position + Vector3(0, 0.9, 0)
		var best := INF
		for n in get_tree().get_nodes_in_group("interactable"):
			var d: float = (n as Node3D).global_position.distance_to(me)
			if d < float(n.interact_radius) and d < best:
				var p: String = n.get_prompt()
				if p != "":
					best = d
					_target = n
					prompt = p
	_hud.set_prompt(prompt)


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	if event.physical_keycode == KEY_E and _target and is_instance_valid(_target):
		var msg: String = _target.interact()
		if msg != "":
			_hud.toast(msg)
		get_viewport().set_input_as_handled()
	elif event.keycode == KEY_F9:
		BaseState.reset()
		_hud.toast("Home base save wiped. Restart the scene to respawn the trinkets.")
