## A physics object the bot can pick up and carry in front of it: junk and trash cubes.
## Builds its model and a box collider that fits it. While held (or loaded in the cart)
## it is frozen and does not collide; dropped, it falls and tumbles again.
## Interactable: E picks it up when the bot's hands are free (scripts/salvage/salvage_tool.gd).
class_name Carryable
extends RigidBody3D

var interact_radius := 1.9
var model_path := ""
var consumed := false            # on its way into a machine: no longer part of the world
var cart_slot := -1              # index in the cart, -1 when not loaded
var center := Vector3.ZERO       # model-space centre of the bounds
var half := Vector3.ONE * 0.2    # half size of the bounds

var _holder: Node3D


func _ready() -> void:
	add_to_group("interactable")
	add_to_group("carryable")
	var model := (load(model_path) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	add_child(model)
	var box := AABB()
	var first := true
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = (model.global_transform.affine_inverse() * mi.global_transform) * mi.get_aabb() \
				if model.is_inside_tree() else mi.transform * mi.get_aabb()
		box = b if first else box.merge(b)
		first = false
	center = box.get_center()
	half = box.size / 2.0
	var shape := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = box.size
	shape.shape = bs
	shape.position = center
	add_child(shape)
	continuous_cd = true
	can_sleep = true


func is_held() -> bool:
	return _holder != null


## Hand-free check used by player_interact: only pick things up with empty hands.
func can_target() -> bool:
	if consumed or cart_slot >= 0 or _holder:
		return false
	var tool := SalvageTool.find(self)
	return tool != null and tool.hands_free()


func get_prompt() -> String:
	return "E  Pick up " + display_name()


func display_name() -> String:
	return "item"


func interact() -> String:
	var tool := SalvageTool.find(self)
	if tool:
		tool.pick_up(self)
	return ""


## Takes the item out of the physics world and parents it to `holder` so that its centre
## sits on the holder's origin.
func attach_to(holder: Node3D, offset := Transform3D.IDENTITY) -> void:
	_holder = holder
	freeze = true
	collision_layer = 0
	collision_mask = 0
	reparent(holder, false)
	transform = offset * Transform3D(Basis.IDENTITY, -center)


## Back into the world at its current place, falling.
func release(world: Node, velocity := Vector3.ZERO) -> void:
	var t := global_transform
	_holder = null
	cart_slot = -1
	reparent(world, false)
	global_transform = t
	collision_layer = 1
	collision_mask = 1
	freeze = false
	linear_velocity = velocity
	angular_velocity = Vector3.ZERO
	sleeping = false


## Load into the cart: parented to it, frozen, no collision.
func stow(parent: Node3D, local: Transform3D, slot: int) -> void:
	_holder = null
	cart_slot = slot
	freeze = true
	collision_layer = 0
	collision_mask = 0
	reparent(parent, false)
	transform = local
