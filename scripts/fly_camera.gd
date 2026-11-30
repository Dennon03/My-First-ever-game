## Free-fly camera for exploring worlds.
##   Right mouse (hold) or click: look around      Esc: release mouse
##   WASD: move    Q / E: down / up    Shift: fast    Ctrl: slow
##   Mouse wheel: change base speed
extends Camera3D

@export var speed := 20.0
@export var fast_multiplier := 5.0
@export var slow_multiplier := 0.2
@export var mouse_sensitivity := 0.0025

var _yaw := 0.0
var _pitch := 0.0


func _ready() -> void:
	var e := global_transform.basis.get_euler()
	_pitch = e.x
	_yaw = e.y
	current = true


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT:
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			MOUSE_BUTTON_WHEEL_UP:
				speed = minf(speed * 1.2, 500.0)
			MOUSE_BUTTON_WHEEL_DOWN:
				speed = maxf(speed / 1.2, 1.0)
	elif event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_yaw -= event.relative.x * mouse_sensitivity
		_pitch = clampf(_pitch - event.relative.y * mouse_sensitivity, -1.55, 1.55)
		basis = Basis.from_euler(Vector3(_pitch, _yaw, 0))


func _process(delta: float) -> void:
	var dir := Vector3.ZERO
	if Input.is_key_pressed(KEY_W): dir -= basis.z
	if Input.is_key_pressed(KEY_S): dir += basis.z
	if Input.is_key_pressed(KEY_A): dir -= basis.x
	if Input.is_key_pressed(KEY_D): dir += basis.x
	if Input.is_key_pressed(KEY_E): dir += Vector3.UP
	if Input.is_key_pressed(KEY_Q): dir -= Vector3.UP
	if dir == Vector3.ZERO:
		return
	var s := speed
	if Input.is_key_pressed(KEY_SHIFT): s *= fast_multiplier
	if Input.is_key_pressed(KEY_CTRL): s *= slow_multiplier
	position += dir.normalized() * s * delta
