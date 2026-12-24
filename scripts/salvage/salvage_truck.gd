## The depot's work truck (model: tools/building_gen/buildings/salvage_truck.py), left for
## the bot under the tin lean-to by the depot. It hauls trash cubes home from far away:
##   * the bot moves cubes on and off with its field (SalvageTool.float_to_hands /
##     float_from_hands), standing back from the truck; Q will not set one down on it.
##   * holding a cube, E by the truck loads it: large cubes go in the bed (4, two by two),
##     small ones in the cage racks on the sides (3 a side)
##   * hands free, E by the bed takes the nearest cube back off
##   * a tow ball at the back pulls the trailer (salvage_trailer.gd), which carries the
##     field grinder and the backpack mount. The bot cannot drive wearing the pack.
##   * E at the driver's door (the left side) gets in. W / S drive and reverse, A / D
##     steer, Space brakes, E gets out again. The camera swings round behind as it goes.
## Arcade handling: a CharacterBody3D that rolls on four sphere "wheels", its body
## tilted to the ground. Where it is and what it carries is saved (Salvage.truck_saved).
## Model space: front = +Z, the driver's side = +X (Blender x, z, -y).
class_name SalvageTruck
extends CharacterBody3D

const MODEL := "res://assets/buildings/salvage_truck/salvage_truck.gltf"
const WHEEL := "res://assets/buildings/salvage_truck_wheel/salvage_truck_wheel.gltf"
const WHEEL_R := 0.36
const WHEELS := [Vector3(0.78, 0.36, 1.35), Vector3(-0.78, 0.36, 1.35),
		Vector3(0.78, 0.36, -0.95), Vector3(-0.78, 0.36, -0.95)]
const WHEELBASE := 2.3
## Where cube centres sit: the bed (large) and the side racks (small).
const LARGE_SLOTS := [Vector3(0.45, 1.31, 0.25), Vector3(-0.45, 1.31, 0.25),
		Vector3(0.45, 1.31, -0.75), Vector3(-0.45, 1.31, -0.75)]
const SMALL_SLOTS := [Vector3(1.21, 1.16, 0.4), Vector3(1.21, 1.16, -0.2), Vector3(1.21, 1.16, -0.8),
		Vector3(-1.21, 1.16, 0.4), Vector3(-1.21, 1.16, -0.2), Vector3(-1.21, 1.16, -0.8)]
const DOOR := Vector3(1.05, 1.0, 1.45)
const SEAT := Vector3(0.0, 0.55, 0.2)          # the (hidden) bot rides here: the camera orbits it
## The tow ball (model: "tow hitch" in salvage_truck.py).
const HITCH := Vector3(0.0, 0.6, -1.85)

const MAX_SPEED := 15.0
const MAX_REVERSE := 5.0
const ACCEL := 5.5
const BRAKE := 14.0
const DRAG := 2.0
const STEER := 0.6
const GRAVITY := 20.0

var driver: CharacterBody3D = null
var speed := 0.0                     # along the truck's forward axis
var large: Array = [null, null, null, null]
var small: Array = [null, null, null, null, null, null]

var trailer: Node3D = null           # hitched on (salvage_trailer.gd sets this)
var _body: Node3D                    # model, wheels and load: tilts with the ground
var _wheels: Array[Node3D] = []      # steer pivots; their child spins
var _steer := 0.0
var _spin := 0.0
var _lights: Array[SpotLight3D] = []
var _settle := 0.0                   # load bounce after a bump


func _ready() -> void:
	add_to_group("salvage_truck")
	_body = Node3D.new()
	_body.name = "Body"
	add_child(_body)
	_body.add_child((load(MODEL) as PackedScene).instantiate())
	var wheel_scene := load(WHEEL) as PackedScene
	for i in WHEELS.size():
		var pivot := Node3D.new()
		pivot.position = WHEELS[i]
		_body.add_child(pivot)
		var w := wheel_scene.instantiate() as Node3D
		w.name = "Wheel"
		pivot.add_child(w)
		if WHEELS[i].x < 0:
			pivot.rotation.y = PI          # lug nuts outward
		_wheels.append(pivot)
	_build_collision()
	_build_lights()
	for pos in [_to_point(DOOR, 1.8, "door"), _to_point(Vector3(0, 1.1, -0.3), 3.0, "bed")]:
		add_child(pos)
	floor_snap_length = 0.6
	floor_max_angle = deg_to_rad(40)
	_restore.call_deferred()


func _build_collision() -> void:
	for p in WHEELS:
		var s := CollisionShape3D.new()
		var sp := SphereShape3D.new()
		sp.radius = WHEEL_R
		s.shape = sp
		s.position = p
		add_child(s)
	for b in [[Vector3(0, 1.42, 1.5), Vector3(1.74, 1.25, 1.32)],     # cab
			[Vector3(0, 0.95, -0.4), Vector3(1.92, 0.7, 2.32)],        # bed and its sides
			[Vector3(1.22, 1.08, -0.2), Vector3(0.48, 0.3, 1.82)],      # side racks
			[Vector3(-1.22, 1.08, -0.2), Vector3(0.48, 0.3, 1.82)]]:
		var s := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = b[1]
		s.shape = bs
		s.position = b[0]
		add_child(s)


func _build_lights() -> void:
	for x in [0.66, -0.66]:
		var l := SpotLight3D.new()
		l.position = Vector3(x, 1.0, 2.2)
		l.rotation.x = deg_to_rad(-8)
		l.rotation.y = PI                 # spotlights shine along -Z
		l.spot_range = 24.0
		l.spot_angle = 32.0
		l.light_energy = 2.5
		l.light_color = Color(1.0, 0.95, 0.82)
		l.shadow_enabled = true
		l.visible = false
		_body.add_child(l)
		_lights.append(l)


## A spot round the truck the bot can use (player_interact.gd finds nodes in the
## "interactable" group); it hands everything to the truck.
class Point extends Node3D:
	var truck: SalvageTruck
	var kind := ""
	var interact_radius := 2.0

	func _ready() -> void:
		add_to_group("interactable")

	func can_target() -> bool:
		return truck.point_can_target(kind)

	func get_prompt() -> String:
		return truck.point_prompt(kind)

	func interact() -> String:
		return truck.point_interact(kind)


func _to_point(p: Vector3, radius: float, kind: String) -> Node3D:
	var n := Point.new()
	n.truck = self
	n.kind = kind
	n.interact_radius = radius
	n.position = p
	n.name = "Point_" + kind
	return n


# ------------------------------------------------------------------ loading

func _slots_for(size: String) -> Array:
	return large if size == "large" else small


func _free_slot(size: String) -> int:
	return _slots_for(size).find(null)


func count(size: String) -> int:
	var arr := _slots_for(size)
	return arr.size() - arr.count(null)


func point_can_target(kind: String) -> bool:
	var tool := SalvageTool.find(self)
	if tool == null or driver:
		return false
	if kind == "door":
		return tool.hands_free()
	if tool.held is TrashCube:
		return true
	return tool.hands_free() and (count("large") > 0 or count("small") > 0)


func point_prompt(kind: String) -> String:
	var tool := SalvageTool.find(self)
	if kind == "door":
		if Salvage.has_vacuum:
			return "Hang the backpack on the trailer's mount to drive"
		return "E  Drive the truck"
	if tool and tool.held is TrashCube:
		var size: String = (tool.held as TrashCube).size
		var where := "in the bed" if size == "large" else "on the side rack"
		if _free_slot(size) < 0:
			return "No room for a %s cube %s" % [size, where]
		return "E  Load the cube %s (%d/%d)" % [where, count(size) + 1, _slots_for(size).size()]
	return "E  Take a cube off the truck"


func point_interact(kind: String) -> String:
	var tool := SalvageTool.find(self)
	if tool == null:
		return ""
	if kind == "door":
		if Salvage.has_vacuum:
			return "The backpack won't fit in the cab - hang it on the trailer's mount"
		_enter(tool)
		return ""
	if tool.held is TrashCube:
		var cube := tool.held as TrashCube
		var slot := _free_slot(cube.size)
		if slot < 0:
			return ""
		_slots_for(cube.size)[slot] = cube          # taken while it floats over
		var p: Vector3 = LARGE_SLOTS[slot] if cube.size == "large" else SMALL_SLOTS[slot]
		tool.float_from_hands(func(): return _body.global_transform * Transform3D(Basis.IDENTITY, p),
				func(c: TrashCube): _stow(c, slot, false))
		return ""
	_unload(tool)
	return ""


func _slot_transform(size: String, slot: int, cube: TrashCube) -> Transform3D:
	var p: Vector3 = LARGE_SLOTS[slot] if size == "large" else SMALL_SLOTS[slot]
	return Transform3D(Basis.IDENTITY, p - cube.center)


func _stow(cube: TrashCube, slot: int, animate: bool) -> void:
	_slots_for(cube.size)[slot] = cube
	var from := cube.global_transform
	cube.stow(_body, _slot_transform(cube.size, slot, cube), slot)
	if animate:
		var to := cube.transform
		cube.global_transform = from
		var start := cube.transform
		var tw := create_tween()
		tw.tween_method(func(k: float):
			if is_instance_valid(cube) and cube.get_parent() == _body:
				var t := start.interpolate_with(to, k)
				t.origin.y += sin(k * PI) * 0.25
				cube.transform = t
		, 0.0, 1.0, 0.4).set_trans(Tween.TRANS_SINE)
	_settle = 0.3
	Salvage.mark_dirty()


## Hands free: the cube nearest the bot comes off into its hands.
func _unload(tool: SalvageTool) -> void:
	var bot := tool.get_parent() as Node3D
	var best: TrashCube = null
	var best_d := INF
	for arr in [large, small]:
		for c in arr:
			if c and is_instance_valid(c):
				var d: float = (c as Node3D).global_position.distance_to(bot.global_position)
				if d < best_d:
					best_d = d
					best = c
	if best == null:
		return
	var arr2 := _slots_for(best.size)
	arr2[arr2.find(best)] = null
	best.cart_slot = -1
	tool.float_to_hands(best)                    # lifted off with the bot's field
	Salvage.mark_dirty()


# ------------------------------------------------------------------ driving

func _enter(tool: SalvageTool) -> void:
	if not tool.hands_free() or Salvage.has_vacuum:
		return
	driver = tool.get_parent() as CharacterBody3D
	driver.enter_vehicle(self)
	for l in _lights:
		l.visible = true


func _exit() -> void:
	if driver == null:
		return
	var d := driver
	driver = null
	for l in _lights:
		l.visible = false
	# Out of the driver's door if there is room, else the other side, else behind.
	var space := get_world_3d().direct_space_state
	var from := to_global(Vector3(0, 1.0, 0.6))
	var spot := to_global(Vector3(1.9, 0.15, 1.3))
	for local in [Vector3(1.9, 0.15, 1.3), Vector3(-1.9, 0.15, 1.3), Vector3(0, 0.15, -2.6)]:
		var p := to_global(local)
		var q := PhysicsRayQueryParameters3D.create(from, p + Vector3.UP * 0.85)
		q.exclude = [get_rid()]
		if space.intersect_ray(q).is_empty():
			spot = p
			break
	d.exit_vehicle(spot, global_rotation.y)
	speed = 0.0
	Salvage.mark_dirty()


## The driver is taken away (destroyed and rebuilt at the depot): the truck stays put.
func eject() -> void:
	driver = null
	speed = 0.0
	for l in _lights:
		l.visible = false


## What the follow camera should pass through: the truck, and the trailer and its grinder.
func camera_exclusions() -> Array:
	var out: Array = [get_rid()]
	if trailer:
		out.append(trailer.get_rid())
		for b in trailer.find_children("*", "StaticBody3D", true, false):
			out.append((b as CollisionObject3D).get_rid())
	return out


func hitch_position() -> Vector3:
	return _body.to_global(HITCH)


func seat_position() -> Vector3:
	return to_global(SEAT)


func _unhandled_input(event: InputEvent) -> void:
	if driver and event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_E:
		get_viewport().set_input_as_handled()
		_exit()


func _physics_process(delta: float) -> void:
	var throttle := 0.0
	var steer_in := 0.0
	var braking := false
	if driver and driver.controlling:
		if Input.is_physical_key_pressed(KEY_W): throttle += 1.0
		if Input.is_physical_key_pressed(KEY_S): throttle -= 1.0
		if Input.is_physical_key_pressed(KEY_A): steer_in += 1.0
		if Input.is_physical_key_pressed(KEY_D): steer_in -= 1.0
		braking = Input.is_physical_key_pressed(KEY_SPACE)
	if driver == null and absf(speed) < 0.05:
		speed = 0.0
		if is_on_floor():
			return                        # parked: no physics until it is driven
		var bot := get_tree().get_first_node_in_group("player") as Node3D
		if bot and bot.global_position.distance_to(global_position) > 60.0:
			return                        # far away the ground has no collision yet: wait
	# Speed along the nose: throttle, brake (throttle against the motion), drag.
	if braking:
		speed = move_toward(speed, 0.0, BRAKE * delta)
	elif throttle != 0.0 and signf(throttle) != signf(speed) and absf(speed) > 0.3:
		speed = move_toward(speed, 0.0, BRAKE * delta)
	elif throttle > 0.0:
		speed = move_toward(speed, MAX_SPEED, ACCEL * delta)
	elif throttle < 0.0:
		speed = move_toward(speed, -MAX_REVERSE, ACCEL * 0.6 * delta)
	else:
		speed = move_toward(speed, 0.0, DRAG * delta)
	if not is_on_floor():
		speed = move_toward(speed, 0.0, 0.3 * delta)
	# Steering: less lock at speed; turning rate from the wheelbase.
	var lock := lerpf(STEER, 0.18, clampf(absf(speed) / MAX_SPEED, 0.0, 1.0))
	_steer = move_toward(_steer, steer_in * lock, 2.5 * delta)
	if is_on_floor():
		rotation.y += speed * tan(_steer) / WHEELBASE * delta
	var fwd := global_basis.z
	var n := get_floor_normal() if is_on_floor() else Vector3.UP
	var along := (fwd - n * fwd.dot(n)).normalized()
	if is_on_floor():
		velocity = along * speed
	else:
		var vy := velocity.y
		velocity = Vector3(fwd.x, 0.0, fwd.z).normalized() * speed
		velocity.y = vy - GRAVITY * delta
	move_and_slide()
	if is_on_wall() and absf(speed) > 1.0:
		var hit := get_wall_normal()
		if absf(hit.dot(fwd * signf(speed))) > 0.4:
			speed *= 0.25
			_settle = 0.4
	_keep_above_ground()
	_animate(delta)


func _keep_above_ground() -> void:
	var p := driver if driver else get_tree().get_first_node_in_group("player")
	if p == null or not p.has_method("ground_height_at"):
		return
	var h: float = p.ground_height_at(global_position)
	if not is_nan(h) and global_position.y < h - 0.6:
		global_position.y = h + 0.05
		velocity.y = 0.0


func _animate(delta: float) -> void:
	_spin += speed / WHEEL_R * delta
	for i in _wheels.size():
		var w := _wheels[i]
		var side := 1.0 if WHEELS[i].x > 0 else -1.0
		if WHEELS[i].z > 0:
			w.rotation.y = _steer + (0.0 if side > 0 else PI)
		(w.get_child(0) as Node3D).rotation.x = _spin * side
	# Body follows the ground's tilt, smoothed.
	var n := get_floor_normal() if is_on_floor() else Vector3.UP
	var local_n := global_basis.inverse() * n
	var target := Basis(Quaternion(Vector3.UP, local_n.normalized()))
	_body.basis = Basis(_body.basis.get_rotation_quaternion().slerp(target.get_rotation_quaternion(), 1.0 - exp(-8.0 * delta)))
	_settle = maxf(_settle - delta, 0.0)
	_body.position.y = sin(_settle * 40.0) * _settle * 0.05


func drive_prompt() -> String:
	return "W/S  drive     A/D  steer     Space  brake     E  get out"


# ------------------------------------------------------------------ saving

func snapshot() -> Dictionary:
	var cargo := []
	for arr in [large, small]:
		for i in arr.size():
			var c = arr[i]
			if c and is_instance_valid(c) and not c.consumed:
				cargo.append([c.size, i, c.units])
	return {"p": Salvage._v(global_position), "r": Salvage._v(global_rotation), "load": cargo}


func _restore() -> void:
	var s: Dictionary = Salvage.truck_saved
	if s.has("p"):
		global_position = Salvage.vec(s["p"])
		global_rotation = Salvage.vec(s["r"])
	for e in s.get("load", []):
		var size := str(e[0])
		var slot := int(e[1])
		if slot < 0 or slot >= _slots_for(size).size() or _slots_for(size)[slot] != null:
			continue
		var cube := TrashCube.new().setup(size, int(e[2]))
		_body.add_child(cube)
		_stow(cube, slot, false)
