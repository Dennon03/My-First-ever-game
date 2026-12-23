## The trash cart. E grabs the push bar and the cart rolls along in front of the bot
## (Q lets go). Holding junk, E loads it into the tub (not bulky things); pushed up to the
## grinder, E tips the whole load in. Model: tools/building_gen/buildings/trash_cart.py.
class_name TrashCart
extends CharacterBody3D

const MODEL := "res://assets/buildings/trash_cart/trash_cart.gltf"
const CAPACITY := 10                 # grinder units
const PUSH_DISTANCE := 1.3           # cart centre ahead of the bot
const SLOTS := [Vector3(-0.24, 0, 0.42), Vector3(0.24, 0, 0.42), Vector3(-0.24, 0, 0.0),
		Vector3(0.24, 0, 0.0), Vector3(-0.24, 0, -0.42), Vector3(0.24, 0, -0.42)]
const FLOOR_Y := 0.36

var interact_radius := 2.0
var items: Array[JunkItem] = []
var pusher: Node3D = null            # the bot while it holds the push bar

var _contents: Node3D
var _gravity := 20.0
var _rattle := 0.0


func _ready() -> void:
	add_to_group("trash_cart")
	add_to_group("interactable")
	var model := (load(MODEL) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	add_child(model)
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1.16, 0.9, 1.56)
	shape.shape = box
	shape.position = Vector3(0, 0.55, 0)
	add_child(shape)
	_contents = Node3D.new()
	_contents.name = "Contents"
	add_child(_contents)
	floor_snap_length = 0.4
	floor_max_angle = 0.8


func used_units() -> int:
	var u := 0
	for it in items:
		u += it.units
	return u


func can_take(item: JunkItem) -> bool:
	return not item.bulky and used_units() + item.units <= CAPACITY


func can_target() -> bool:
	var tool := SalvageTool.find(self)
	if tool == null:
		return false
	if pusher:
		return false                         # Q lets go; E is for the grinder
	return tool.hands_free() or tool.held is JunkItem


func get_prompt() -> String:
	var tool := SalvageTool.find(self)
	if tool and tool.held is JunkItem:
		var item := tool.held as JunkItem
		if item.bulky:
			return "Too big for the cart - take it to the grinder"
		if not can_take(item):
			return "Cart is full"
		return "E  Put %s in the cart" % item.display_name()
	if items.is_empty():
		return "E  Push cart"
	return "E  Push cart (%d/%d)" % [used_units(), CAPACITY]


func interact() -> String:
	var tool := SalvageTool.find(self)
	if tool == null:
		return ""
	if tool.held is JunkItem:
		var item := tool.held as JunkItem
		if can_take(item):
			tool.let_go()
			load_item(item)
		return ""
	tool.grab_cart(self)
	return ""


func load_item(item: JunkItem) -> void:
	var slot := items.size()
	items.append(item)
	item.stow(_contents, _slot_transform(slot, item), slot)
	_rattle = 0.25


func _slot_transform(slot: int, item: JunkItem) -> Transform3D:
	var base: Vector3 = SLOTS[slot % SLOTS.size()]
	var below := 0.0
	for i in range(slot - SLOTS.size(), -1, -SLOTS.size()):
		if i >= 0 and i < items.size():
			below += items[i].half.y * 2.0
	var yaw := (float(hash(item.id) % 100) / 100.0 - 0.5) * 0.6
	var b := Basis(Vector3.UP, yaw)
	var pos := Vector3(base.x, FLOOR_Y + below, base.z) - b * Vector3(item.center.x, item.center.y - item.half.y, item.center.z)
	return Transform3D(b, pos)


## Hands the load over (the grinder animates each item in). Returns the items.
func take_all() -> Array[JunkItem]:
	var out := items.duplicate()
	items.clear()
	return out


## Puts saved junk back into the tub in its old order.
func restore(item: JunkItem, slot: int) -> void:
	while items.size() < slot:
		items.append(null)
	if items.size() == slot:
		items.append(item)
	else:
		items[slot] = item
	item.stow(_contents, _slot_transform(slot, item), slot)


func compact_slots() -> void:
	var live: Array[JunkItem] = []
	for it in items:
		if it != null:
			live.append(it)
	items.clear()
	for it in live:
		load_item(it)


func _physics_process(delta: float) -> void:
	if pusher and is_instance_valid(pusher):
		var fwd: Vector3 = pusher.facing()
		var target: Vector3 = pusher.global_position + fwd * PUSH_DISTANCE
		var to := target - global_position
		to.y = 0.0
		var v := to / maxf(delta, 1e-3)
		if v.length() > 12.0:
			v = v.normalized() * 12.0
		velocity.x = v.x
		velocity.z = v.z
		var yaw := atan2(fwd.x, fwd.z)
		rotation.y = lerp_angle(rotation.y, yaw, 1.0 - exp(-10.0 * delta))
		# Stuck on something and left far behind: let go.
		if to.length() > 2.2:
			var tool := SalvageTool.find(self)
			if tool:
				tool.release_cart()
	else:
		velocity.x = move_toward(velocity.x, 0.0, 30.0 * delta)
		velocity.z = move_toward(velocity.z, 0.0, 30.0 * delta)
	if is_on_floor():
		velocity.y = -0.5
	else:
		velocity.y -= _gravity * delta
	move_and_slide()
	# Load jiggles a little when it moves.
	var speed := Vector2(velocity.x, velocity.z).length()
	_rattle = maxf(_rattle - delta, 0.0)
	var j := minf(speed * 0.004, 0.012) + _rattle * 0.03
	_contents.position = Vector3(randf_range(-j, j), randf_range(0, j), randf_range(-j, j)) if j > 0.001 else Vector3.ZERO
