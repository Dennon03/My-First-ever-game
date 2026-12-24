## Third-person controller for the salvage bot.
##   WASD: run    Shift: sprint    Ctrl: walk    Space: jump
##   Mouse: look (click to capture, Esc to release)    Wheel: zoom
##   E: interact    Q: set down / let go    left mouse: vacuum    F: head lamp    C: compact
##   F1: robot / fly camera    (salvage controls: scripts/salvage/salvage_tool.gd)
## In the truck (scripts/salvage/salvage_truck.gd) the bot is hidden and rides along; the
## truck takes the keys and the camera follows it.
## Starts on the "player_spawn" marker (the charging pad in the home base) if there is one.
extends CharacterBody3D

@export var walk_speed := 1.6
@export var run_speed := 6.0
@export var sprint_speed := 9.0
@export var acceleration := 28.0
@export var air_acceleration := 8.0
@export var jump_velocity := 8.0
@export var gravity := 20.0
@export var turn_speed := 12.0
@export var mouse_sensitivity := 0.0025
@export var terrain_path: NodePath = ^"../Terrain3D"
@export var fly_camera_path: NodePath = ^"../OverviewCamera"
## Keeps the robot inside the playable square (metres from the world centre).
@export var world_half_size := 632.0

# Ground speed each clip was animated at, so playback can match actual movement.
const WALK_CLIP_SPEED := 1.17
const RUN_CLIP_SPEED := 5.0

var controlling := true
## Held still with no input (dissolving in toxic water, being rebuilt): see set_frozen().
var frozen := false
## Carrying slows the bot down (set by the salvage tool).
var speed_scale := 1.0
## Which clip family plays: "" (hands free), "Carry" (item at the chest) or "Overhead".
var carry_style := ""
var _action_time := 0.0          # a one-shot clip (pickup / set down) is playing: no moving
var _air_time := 0.0
var _zoom := 3.4
## The vehicle the bot is driving, or null.
var vehicle: Node3D = null
var _walk_zoom := 3.4
var _camera_skip: Array = []     # bodies the camera arm passes through while driving
var _look_time := 0.0          # since the mouse last moved (the car camera swings back)

@onready var _model: Node3D = $Model
@onready var _pivot: Node3D = $CameraPivot
@onready var _arm: SpringArm3D = $CameraPivot/SpringArm3D
@onready var _camera: Camera3D = $CameraPivot/SpringArm3D/Camera3D
@onready var _anim: AnimationPlayer = $Model.find_child("AnimationPlayer", true, false)
@onready var _terrain: Node = get_node_or_null(terrain_path)
@onready var _fly_camera: Camera3D = get_node_or_null(fly_camera_path)


func _ready() -> void:
	add_to_group("player")
	_arm.add_excluded_object(get_rid())
	_arm.spring_length = _zoom
	_model.rotation.y = PI  # the model faces +Z; start facing away from the camera
	if _terrain:
		# Terrain3D only builds collision near its target, which otherwise is whichever
		# camera it found first (the fly camera), leaving the robot with no ground.
		_terrain.set_collision_target(self)
	_go_to_spawn()
	var h := _ground_height()
	if not is_nan(h):
		global_position.y = maxf(global_position.y, h + 0.1)   # may start on a floor above the terrain
	_anim.play("Idle")
	# Deferred because the fly camera makes itself current in its own _ready().
	_set_controlling.call_deferred(true)


func _go_to_spawn() -> void:
	var spawn := get_tree().get_first_node_in_group("player_spawn") as Node3D
	if spawn == null:
		return
	global_position = spawn.global_position
	# Face where the marker looks (its -Z): the camera pivot looks that way, the model too.
	var yaw := spawn.global_rotation.y
	_pivot.rotation.y = yaw
	_model.rotation.y = yaw + PI


## Teleports onto a marker, facing where it looks (its -Z). look_back turns the camera
## round to look at the bot from the front.
func respawn_at(marker: Node3D, look_back := false) -> void:
	if vehicle:
		if vehicle.has_method("eject"):
			vehicle.eject()
		_leave_vehicle()
	global_position = marker.global_position
	velocity = Vector3.ZERO
	var yaw := marker.global_rotation.y
	_pivot.rotation.y = yaw + (PI if look_back else 0.0)
	_model.rotation.y = yaw + PI


## Frozen: no input, no movement, idling in place.
func set_frozen(on: bool) -> void:
	frozen = on
	velocity = Vector3.ZERO
	_action_time = 0.0
	if on:
		_play(carry_style + "Idle", 1.0)


## True when the player's keys and mouse drive the bot (not the fly camera, not frozen).
func accepts_input() -> bool:
	return controlling and not frozen and vehicle == null


## Gets in: hidden, no collision, riding the vehicle's seat_position(); the camera pulls
## back behind it and the terrain builds collision round the vehicle instead.
func enter_vehicle(v: Node3D) -> void:
	vehicle = v
	velocity = Vector3.ZERO
	collision_layer = 0
	collision_mask = 0
	_model.visible = false
	_walk_zoom = _zoom
	_zoom = 8.0
	_pivot.rotation.y = v.global_rotation.y + PI
	_camera_skip = v.camera_exclusions() if v.has_method("camera_exclusions") else [v.get_rid()]
	if _camera_skip.size() > 1:
		_zoom = 10.0                   # towing: pull back to see the trailer too
	for rid in _camera_skip:
		_arm.add_excluded_object(rid)
	if _terrain:
		_terrain.set_collision_target(v)


## Gets out at `spot`, facing yaw (the vehicle's heading).
func exit_vehicle(spot: Vector3, yaw: float) -> void:
	_leave_vehicle()
	global_position = spot
	_model.rotation.y = yaw


func _leave_vehicle() -> void:
	for rid in _camera_skip:
		_arm.remove_excluded_object(rid)
	_camera_skip = []
	vehicle = null
	velocity = Vector3.ZERO
	collision_layer = 1
	collision_mask = 1
	_model.visible = true
	_zoom = _walk_zoom
	if _terrain:
		_terrain.set_collision_target(self)


func ground_height_at(p: Vector3) -> float:
	return _terrain.data.get_height(p) if _terrain else NAN


func _set_controlling(on: bool) -> void:
	controlling = on
	if _fly_camera:
		_fly_camera.process_mode = Node.PROCESS_MODE_DISABLED if on else Node.PROCESS_MODE_INHERIT
	if on:
		_camera.make_current()
	elif _fly_camera:
		_fly_camera.make_current()
	if _terrain:
		_terrain.set_camera(get_viewport().get_camera_3d())  # terrain detail follows the active view


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F1:
		if _fly_camera:
			_set_controlling(not controlling)
		return
	if not controlling:
		return
	if event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT:
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			MOUSE_BUTTON_WHEEL_UP:
				_zoom = maxf(_zoom / 1.15, 2.0)
			MOUSE_BUTTON_WHEEL_DOWN:
				_zoom = minf(_zoom * 1.15, 14.0)
	elif event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_pivot.rotation.y -= event.relative.x * mouse_sensitivity
		_arm.rotation.x = clampf(_arm.rotation.x - event.relative.y * mouse_sensitivity, -1.3, 0.6)
		_look_time = 0.0


func _physics_process(delta: float) -> void:
	if vehicle:
		_ride(delta)
		return
	if frozen:
		return
	var input := Vector2.ZERO
	var speed := run_speed
	if _action_time > 0.0:
		_action_time -= delta
	elif controlling:
		if Input.is_physical_key_pressed(KEY_W): input.y -= 1
		if Input.is_physical_key_pressed(KEY_S): input.y += 1
		if Input.is_physical_key_pressed(KEY_A): input.x -= 1
		if Input.is_physical_key_pressed(KEY_D): input.x += 1
		if Input.is_key_pressed(KEY_SHIFT):
			speed = sprint_speed
		elif Input.is_key_pressed(KEY_CTRL):
			speed = walk_speed

	speed *= speed_scale
	var dir := (_pivot.global_basis * Vector3(input.x, 0, input.y)).normalized()
	var accel := acceleration if is_on_floor() else air_acceleration
	var flat := Vector3(velocity.x, 0, velocity.z).move_toward(dir * speed, accel * delta)
	velocity.x = flat.x
	velocity.z = flat.z

	if is_on_floor():
		_air_time = 0.0
	else:
		_air_time += delta
		velocity.y -= gravity * delta
	# Short grace period so jumping still works just after leaving a ledge.
	if controlling and _air_time < 0.12 and velocity.y <= 0.5 and Input.is_key_pressed(KEY_SPACE):
		velocity.y = jump_velocity
		_air_time = 1.0

	move_and_slide()
	_slide_off_vehicles()
	_keep_in_world()

	if dir != Vector3.ZERO:
		_model.rotation.y = lerp_angle(_model.rotation.y, atan2(dir.x, dir.z), 1.0 - exp(-turn_speed * delta))
	_arm.spring_length = lerpf(_arm.spring_length, _zoom, 1.0 - exp(-10.0 * delta))
	if _action_time <= 0.0:
		_animate()


func _ride(delta: float) -> void:
	global_position = vehicle.seat_position()
	velocity = Vector3.ZERO
	_look_time += delta
	# Once the mouse has been still a moment, swing the camera round behind the vehicle.
	var spd: float = absf(vehicle.speed) if "speed" in vehicle else 0.0
	if _look_time > 1.2 and spd > 1.5:
		var behind: float = vehicle.global_rotation.y + PI
		_pivot.rotation.y = lerp_angle(_pivot.rotation.y, behind, 1.0 - exp(-1.8 * delta))
	_arm.spring_length = lerpf(_arm.spring_length, _zoom, 1.0 - exp(-6.0 * delta))


## The way the bot faces, flat on the ground.
func facing() -> Vector3:
	var f := _model.global_basis.z
	f.y = 0.0
	return f.normalized() if f.length() > 0.01 else Vector3.FORWARD


## Turns the bot to face a world yaw (the model looks along +Z).
func face_yaw(yaw: float) -> void:
	_model.global_rotation.y = yaw


## Standing on a high part of the truck or trailer (the cab roof, the grinder top): slide
## off, so the bot can't climb on top of them (and wedge itself under the shelter roof).
## The truck's bed and racks stay walkable.
const VEHICLE_STAND_MAX := 1.5     # m above the vehicle's origin (its ground)
func _slide_off_vehicles() -> void:
	if not is_on_floor():
		return
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		if c.get_normal().y < 0.6:
			continue
		var n := c.get_collider() as Node
		while n and not (n.is_in_group("salvage_truck") or n.is_in_group("salvage_trailer")):
			n = n.get_parent()
		if n == null:
			continue
		var v := n as Node3D
		if global_position.y - v.global_position.y < VEHICLE_STAND_MAX:
			continue
		var away := global_position - v.global_position
		away.y = 0.0
		away = away.normalized() if away.length() > 0.05 else facing()
		velocity.x = away.x * 4.0
		velocity.z = away.z * 4.0
		velocity.y = 1.5
		global_position += away * 0.06
		return


func _keep_in_world() -> void:
	global_position.x = clampf(global_position.x, -world_half_size, world_half_size)
	global_position.z = clampf(global_position.z, -world_half_size, world_half_size)
	# Catch the robot if terrain collision wasn't ready yet and it slipped through.
	var h := _ground_height()
	if not is_nan(h) and global_position.y < h - 1.0:
		global_position.y = h + 0.1
		velocity.y = 0.0


func _ground_height() -> float:
	return _terrain.data.get_height(global_position) if _terrain else NAN


## Plays a one-shot clip (forwards or backwards) and holds the bot still until it ends.
## Returns the clip's length in seconds.
func play_action(clip: String, backwards := false, speed := 1.0) -> float:
	var length := _anim.get_animation(clip).length / speed
	_anim.speed_scale = 1.0
	_anim.play(clip, 0.15, speed if not backwards else -speed, backwards)
	_action_time = length
	velocity.x = 0.0
	velocity.z = 0.0
	return length


func busy() -> bool:
	return _action_time > 0.0


## Progress (0..1) through the clip that is playing (backwards clips run 1 -> 0).
func anim_phase() -> float:
	var a := _anim.get_animation(_anim.current_animation) if _anim.current_animation != "" else null
	return clampf(_anim.current_animation_position / a.length, 0.0, 1.0) if a else 1.0


func _animate() -> void:
	var ground_speed := Vector2(velocity.x, velocity.z).length()
	var style := carry_style
	if _air_time > 0.15:
		_play("Jump" if style == "" else style + "Idle", 1.0)
	elif ground_speed < 0.2:
		_play(style + "Idle", 1.0)
	elif ground_speed < 2.5 or style == "Overhead":
		_play(style + "Walk", ground_speed / WALK_CLIP_SPEED)
	else:
		_play(style + "Run", ground_speed / RUN_CLIP_SPEED)


func _play(clip: String, rate: float) -> void:
	if _anim.current_animation != clip:
		_anim.play(clip, 0.18)
	_anim.speed_scale = rate
