## The work truck's trailer (model: tools/building_gen/buildings/salvage_trailer.py): a
## field grinder on the back, so junk can be pressed into cubes where it lies, and the
## mount for the vacuum backpack across the front (the bot cannot drive wearing it), and
## a tray for two small cubes between the grinder and the backpack board.
##   * E at the drawbar: hitch the trailer to the truck (back the truck's tow ball up to
##     it first) or unhitch it and leave it where it stands.
##   * E at the rack: load a small cube (it floats over) or take one off.
##   * hitched, it is towed: its axle follows the tow ball at the drawbar's length, so it
##     swings round behind on turns and pushes back when reversing (limited before the
##     drawbar would hit the truck).
## Where it stands, whether it is hitched and the rack's cubes are saved (Salvage.trailer_saved); the
## grinder's fill is saved under the key "trailer".
## Model space: front (drawbar) = +Z; origin = the middle of the axle on the ground.
class_name SalvageTrailer
extends AnimatableBody3D

const MODEL := "res://assets/buildings/salvage_trailer/salvage_trailer.gltf"
const WHEEL := "res://assets/buildings/salvage_truck_wheel/salvage_truck_wheel.gltf"
const WHEEL_R := 0.36
const WHEELS := [Vector3(1.15, 0.36, 0.0), Vector3(-1.15, 0.36, 0.0)]
const COUPLER := Vector3(0.0, 0.55, 2.9)
const HITCH_RANGE := 2.0          # how close the tow ball must be to hitch up
const MAX_ANGLE := 1.35           # radians off straight behind the truck
## The grinder on the back half (scaled down to fit), tray facing out the back.
const GRINDER_POS := Vector3(0.06, 0.62, -0.15)
const GRINDER_SCALE := 0.8
## The backpack mount: a VacuumRack whose -X points forward (board face at z = 1.5).
const MOUNT := Vector3(0.0, -0.3, 1.55)
const MOUNT_POINT := Vector3(0.0, 1.1, 1.85)
## The cube tray behind the grinder (towards the drawbar): two small cubes side by side
## (cube centres).
const CAGE_SLOTS := [Vector3(0.45, 0.83, 1.05), Vector3(-0.45, 0.83, 1.05)]
const CAGE_POINT := Vector3(0.0, 1.0, 1.05)
var truck: SalvageTruck = null     # hitched to, or null
var cage: Array = [null, null]     # TrashCubes in the rack
var rack: VacuumRack
var grinder: Grinder

var _wheels: Array[Node3D] = []
var _spin := 0.0


func _ready() -> void:
	add_to_group("salvage_trailer")
	sync_to_physics = false
	process_physics_priority = 10          # after the truck has moved
	add_child((load(MODEL) as PackedScene).instantiate())
	var wheel_scene := load(WHEEL) as PackedScene
	for p in WHEELS:
		var pivot := Node3D.new()
		pivot.position = p
		if p.x < 0:
			pivot.rotation.y = PI
		add_child(pivot)
		pivot.add_child(wheel_scene.instantiate())
		_wheels.append(pivot)
	for b in [[Vector3(0, 0.63, 0.2), Vector3(2.0, 0.46, 2.6)],
			[Vector3(1.15, 0.65, 0.0), Vector3(0.3, 0.4, 1.0)],
			[Vector3(-1.15, 0.65, 0.0), Vector3(0.3, 0.4, 1.0)],
			[Vector3(0, 1.0, 1.47), Vector3(1.56, 1.48, 0.1)]]:
		var s := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = b[1]
		s.shape = bs
		s.position = b[0]
		add_child(s)
	grinder = Grinder.new()
	grinder.name = "Grinder"
	grinder.key = "trailer"
	grinder.position = GRINDER_POS
	grinder.rotation.y = PI
	grinder.scale = Vector3.ONE * GRINDER_SCALE
	add_child(grinder)
	rack = VacuumRack.new()
	rack.name = "PackMount"
	rack.mount_id = "trailer"
	rack.position = MOUNT
	rack.rotation.y = PI / 2
	add_child(rack)
	rack.remove_from_group.call_deferred("interactable")   # reached through the "mount" point
	for e in [["hitch", COUPLER + Vector3(0, 0.2, 0), 1.8], ["mount", MOUNT_POINT, 1.6],
			["cage", CAGE_POINT, 1.8]]:
		var pt := TrailerPoint.new()
		pt.trailer = self
		pt.kind = e[0]
		pt.position = e[1]
		pt.interact_radius = e[2]
		add_child(pt)
	_restore.call_deferred()


## A spot on the trailer the bot can use (like SalvageTruck.Point).
class TrailerPoint extends Node3D:
	var trailer: SalvageTrailer
	var kind := ""
	var interact_radius := 1.8

	func _ready() -> void:
		add_to_group("interactable")

	func can_target() -> bool:
		return trailer.point_can_target(kind)

	func get_prompt() -> String:
		return trailer.point_prompt(kind)

	func interact() -> String:
		return trailer.point_interact(kind)


func _nearest_truck() -> SalvageTruck:
	return get_tree().get_first_node_in_group("salvage_truck") as SalvageTruck


func _can_reach(t: SalvageTruck) -> bool:
	if t == null:
		return false
	var d := t.hitch_position() - to_global(COUPLER)
	return Vector2(d.x, d.z).length() < HITCH_RANGE and absf(d.y) < 1.0


func point_can_target(kind: String) -> bool:
	var tool := SalvageTool.find(self)
	if tool == null:
		return false
	if kind == "cage":
		return tool.held is TrashCube or (tool.hands_free() and cage_count() > 0)
	if not tool.hands_free():
		return false
	if kind == "mount":
		return rack.can_target()
	var t := truck if truck else _nearest_truck()
	return t == null or t.driver == null


func point_prompt(kind: String) -> String:
	if kind == "mount":
		return "E  Hang the backpack on the trailer" if Salvage.has_vacuum else "E  Take the backpack"
	if kind == "cage":
		return _cage_prompt()
	if truck:
		return "E  Unhitch the trailer"
	if _can_reach(_nearest_truck()):
		return "E  Hitch the trailer to the truck"
	return "Back the truck's tow ball up to the drawbar to hitch it"


func point_interact(kind: String) -> String:
	if kind == "mount":
		return rack.interact()
	if kind == "cage":
		return _cage_interact()
	if truck:
		unhitch()
	elif _can_reach(_nearest_truck()):
		hitch(_nearest_truck())
	return ""


# ------------------------------------------------------------------ cube rack

func cage_count() -> int:
	return cage.size() - cage.count(null)


func _cage_prompt() -> String:
	var tool := SalvageTool.find(self)
	if tool and tool.held is TrashCube:
		if (tool.held as TrashCube).size != "small":
			return "Only small cubes fit the trailer's rack"
		if cage.find(null) < 0:
			return "The trailer's rack is full"
		return "E  Load the cube in the trailer's rack (%d/%d)" % [cage_count() + 1, cage.size()]
	return "E  Take a cube off the trailer's rack"


func _cage_interact() -> String:
	var tool := SalvageTool.find(self)
	if tool == null:
		return ""
	if tool.held is TrashCube:
		var cube := tool.held as TrashCube
		if cube.size != "small":
			return "Large cubes go in the truck's bed"
		var slot := cage.find(null)
		if slot < 0:
			return ""
		cage[slot] = cube                          # taken while it floats over
		var p: Vector3 = CAGE_SLOTS[slot]
		tool.float_from_hands(func(): return global_transform * Transform3D(Basis.IDENTITY, p),
				func(c: TrashCube): _stow(c, slot))
		return ""
	if not tool.hands_free():
		return ""
	var bot := tool.get_parent() as Node3D
	var best := -1
	for i in cage.size():
		var c = cage[i]
		if c and is_instance_valid(c) and (best < 0 or (c as Node3D).global_position.distance_to(bot.global_position)
				< (cage[best] as Node3D).global_position.distance_to(bot.global_position)):
			best = i
	if best < 0:
		return ""
	var cube := cage[best] as TrashCube
	cage[best] = null
	cube.cart_slot = -1
	tool.float_to_hands(cube)
	Salvage.mark_dirty()
	return ""


func _stow(cube: TrashCube, slot: int) -> void:
	cage[slot] = cube
	cube.stow(self, Transform3D(Basis.IDENTITY, CAGE_SLOTS[slot] - cube.center), slot)
	Salvage.mark_dirty()


func hitch(t: SalvageTruck) -> void:
	truck = t
	t.trailer = self
	t.add_collision_exception_with(self)
	for b in grinder.find_children("*", "StaticBody3D", true, false):
		t.add_collision_exception_with(b)
	_tow(0.0)
	Salvage.mark_dirty()


func unhitch() -> void:
	if truck == null:
		return
	truck.remove_collision_exception_with(self)
	for b in grinder.find_children("*", "StaticBody3D", true, false):
		truck.remove_collision_exception_with(b)
	truck.trailer = null
	truck = null
	Salvage.mark_dirty()


func _physics_process(delta: float) -> void:
	if truck:
		_tow(delta)


func _tow(delta: float) -> void:
	var tf := truck.global_basis.z
	tf.y = 0.0
	_follow(delta, truck.hitch_position(), tf.normalized())


## The axle trails the hitch point h (the tow ball) at the drawbar's length, on the
## ground, nose up to it; tf is the truck's forward, to keep the drawbar off the truck.
func _follow(delta: float, h: Vector3, tf: Vector3) -> void:
	var a := global_position
	var d := h - a
	d.y = 0.0
	var dir := d.normalized() if d.length() > 0.01 else (tf if tf != Vector3.ZERO else global_basis.z)
	if tf != Vector3.ZERO:
		var ang := tf.signed_angle_to(dir, Vector3.UP)
		if absf(ang) > MAX_ANGLE:
			dir = tf.rotated(Vector3.UP, clampf(ang, -MAX_ANGLE, MAX_ANGLE))
	var axle := h - dir * COUPLER.z
	axle.y = _ground(axle, h.y)
	var f := h - (axle + Vector3.UP * COUPLER.y)
	if f.length() < 0.01:
		f = dir
	var old := global_position
	global_transform = Transform3D(Basis.looking_at(f.normalized(), Vector3.UP, true), axle)
	if delta > 0.0:
		var moved := (global_position - old).dot(global_basis.z)
		_spin += moved / WHEEL_R
		for i in _wheels.size():
			(_wheels[i].get_child(0) as Node3D).rotation.x = _spin * (1.0 if WHEELS[i].x > 0 else -1.0)


func _ground(p: Vector3, near_y: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 2.5, p + Vector3.DOWN * 4.0)
	var ex: Array[RID] = [get_rid()]
	if truck:
		ex.append(truck.get_rid())
	for b in grinder.find_children("*", "StaticBody3D", true, false):
		ex.append((b as CollisionObject3D).get_rid())
	var bot := get_tree().get_first_node_in_group("player") as CollisionObject3D
	if bot:
		ex.append(bot.get_rid())
	q.exclude = ex
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if not hit.is_empty():
		return (hit["position"] as Vector3).y
	if bot and bot.has_method("ground_height_at"):
		var g: float = bot.ground_height_at(p)
		if not is_nan(g):
			return g
	return near_y - 0.6


func snapshot() -> Dictionary:
	var cargo := []
	for i in cage.size():
		var c = cage[i]
		if c and is_instance_valid(c) and not c.consumed:
			cargo.append([i, c.units])
	return {"p": Salvage._v(global_position), "r": Salvage._v(global_rotation), "hitched": truck != null,
			"load": cargo}


func _restore() -> void:
	var s: Dictionary = Salvage.trailer_saved
	if s.has("p"):
		global_position = Salvage.vec(s["p"])
		global_rotation = Salvage.vec(s["r"])
	for e in s.get("load", []):
		var slot := int(e[0])
		if slot < 0 or slot >= cage.size() or cage[slot] != null:
			continue
		var cube := TrashCube.new().setup("small", int(e[1]))
		add_child(cube)
		_stow(cube, slot)
	if bool(s.get("hitched", false)):
		# The truck puts itself back first (deferred too): wait for it.
		await get_tree().physics_frame
		await get_tree().physics_frame
		var t := _nearest_truck()
		if t:
			hitch(t)
