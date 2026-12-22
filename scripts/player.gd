## Third-person controller for the salvage bot.
##   WASD: run    Shift: sprint    Ctrl: walk    Space: jump
##   Mouse: look (click to capture, Esc to release)    Wheel: zoom
##   E: interact (pick up trinkets, use the shelf)    F1: robot / fly camera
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
var _air_time := 0.0
var _zoom := 3.4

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


func _physics_process(delta: float) -> void:
	var input := Vector2.ZERO
	var speed := run_speed
	if controlling:
		if Input.is_physical_key_pressed(KEY_W): input.y -= 1
		if Input.is_physical_key_pressed(KEY_S): input.y += 1
		if Input.is_physical_key_pressed(KEY_A): input.x -= 1
		if Input.is_physical_key_pressed(KEY_D): input.x += 1
		if Input.is_key_pressed(KEY_SHIFT):
			speed = sprint_speed
		elif Input.is_key_pressed(KEY_CTRL):
			speed = walk_speed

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
	_keep_in_world()

	if dir != Vector3.ZERO:
		_model.rotation.y = lerp_angle(_model.rotation.y, atan2(dir.x, dir.z), 1.0 - exp(-turn_speed * delta))
	_arm.spring_length = lerpf(_arm.spring_length, _zoom, 1.0 - exp(-10.0 * delta))
	_animate()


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


func _animate() -> void:
	var ground_speed := Vector2(velocity.x, velocity.z).length()
	if _air_time > 0.15:
		_play("Jump", 1.0)
	elif ground_speed < 0.2:
		_play("Idle", 1.0)
	elif ground_speed < 2.5:
		_play("Walk", ground_speed / WALK_CLIP_SPEED)
	else:
		_play("Run", ground_speed / RUN_CLIP_SPEED)


func _play(clip: String, rate: float) -> void:
	if _anim.current_animation != clip:
		_anim.play(clip, 0.18)
	_anim.speed_scale = rate
