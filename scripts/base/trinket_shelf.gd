## The trinket shelf in the home base. Shows every trinket in BaseState.shelf on the slot
## markers below this node (in child order), and takes carried trinkets with E.
## Slots past BaseState.shelf_capacity() stay empty until the base is upgraded.
extends Node3D

const Catalog := preload("res://scripts/base/trinket_catalog.gd")

@export var interact_radius := 2.6
## Trinkets on the shelf are shown a bit larger than life so they read from the doorway.
@export var display_scale := 2.6

var _slots: Array[Node3D] = []
var _shown: Array[Node3D] = []


func _ready() -> void:
	add_to_group("interactable")
	for c in get_children():
		if c is Marker3D:
			_slots.append(c)
	BaseState.changed.connect(_refresh)
	_refresh()


func _refresh() -> void:
	for n in _shown:
		n.queue_free()
	_shown.clear()
	var count := mini(BaseState.shelf.size(), mini(_slots.size(), BaseState.shelf_capacity()))
	for i in count:
		var id: String = BaseState.shelf[i]
		var model := Catalog.make_model(id)
		model.scale = Vector3.ONE * display_scale
		model.rotation.y = deg_to_rad(float(id.hash() % 50) - 25.0)   # a little casual
		_slots[i].add_child(model)
		_shown.append(model)


func get_prompt() -> String:
	var cap := BaseState.shelf_capacity()
	var n := BaseState.carried.size()
	if n > 0:
		if BaseState.free_slots() == 0:
			return "Shelf full (%d/%d). Upgrade the base for more room." % [BaseState.shelf.size(), cap]
		return "[E] Put %d trinket%s on the shelf" % [n, "" if n == 1 else "s"]
	if BaseState.shelf.is_empty():
		return "Trinket shelf (0/%d). Find things worth keeping out there." % cap
	var names := PackedStringArray()
	for id in BaseState.shelf:
		names.append(Catalog.display_name(id))
	return "Trinket shelf (%d/%d): %s" % [BaseState.shelf.size(), cap, ", ".join(names)]


func interact() -> String:
	var placed := BaseState.place_carried()
	if placed.is_empty():
		return ""
	var names := PackedStringArray()
	for id in placed:
		names.append(Catalog.display_name(id))
	var msg := "Placed on the shelf: %s  (%d/%d)" % [", ".join(names), BaseState.shelf.size(), BaseState.shelf_capacity()]
	if not BaseState.carried.is_empty():
		msg += "\nNo room for %d more. The shelf grows when the base is upgraded." % BaseState.carried.size()
	return msg
