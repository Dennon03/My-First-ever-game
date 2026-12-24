## The vacuum backpack on the bot's back (model: tools/building_gen/buildings/salvage_backpack.py).
## Shows the fill level in its window, shudders while it compacts a cube and swings the two
## flaps of the hatch underneath open to drop it (open_hatch / close_hatch); the hose
## to the hand-held wand (scripts/salvage/vacuum_wand.gd) leaves from its outlet.
## Parent: a BoneAttachment3D on "spine".
class_name Backpack
extends Node3D

const MODEL := "res://assets/buildings/salvage_backpack/salvage_backpack.gltf"
## Where the pack sits relative to the spine bone (tuned to the bot's body).
const MOUNT := Vector3(0.0, 0.2, -0.12)
## Model-space points (Blender (x, y, z) = Godot (x, z, -y)).
const OUTLET := Vector3(-0.245, -0.42, -0.1)
const DOCK := Vector3(-0.31, 0.0, -0.12)            # wand grip, mouth pointing up
const HATCH := Vector3(0.0, -0.36, -0.13)
## Hatch flaps (model space): the opening is x -0.15..0.15, z -0.03..-0.23 at this height;
## one flap hinges on each long edge and swings down.
const FLAP_Y := -0.334
const FLAP_HINGES := [-0.03, -0.23]
const FLAP_OPEN := deg_to_rad(105.0)
const WINDOW_BOTTOM := -0.2
const WINDOW_HEIGHT := 0.34

var _model: Node3D
var _fill: MeshInstance3D
var _fill_mat: StandardMaterial3D
var _outlet: Marker3D
var _hatch: Marker3D
var _shake := 0.0
var _flaps: Array[Node3D] = []
var _hatch_tween: Tween


func _ready() -> void:
	position = MOUNT
	_model = (load(MODEL) as PackedScene).instantiate() as Node3D
	add_child(_model)
	for mi in _model.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON

	_fill = MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(0.08, 1.0)
	_fill.mesh = q
	_fill.rotation.y = PI                     # faces the back (-Z)
	_fill_mat = StandardMaterial3D.new()
	_fill_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_fill_mat.albedo_color = Color(0.3, 1.0, 0.5)
	_fill.material_override = _fill_mat
	_model.add_child(_fill)

	_outlet = Marker3D.new()
	_outlet.position = OUTLET
	_model.add_child(_outlet)
	_hatch = Marker3D.new()
	_hatch.position = HATCH
	_model.add_child(_hatch)
	var flap_mat := StandardMaterial3D.new()
	flap_mat.albedo_texture = load("res://assets/buildings/textures/worn_paint.png")
	flap_mat.uv1_scale = Vector3(0.4, 0.15, 1)
	flap_mat.roughness = 0.6
	for z in FLAP_HINGES:
		var hinge := Node3D.new()
		hinge.position = Vector3(0, FLAP_Y, z)
		_model.add_child(hinge)
		var flap := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.3, 0.008, 0.1)
		flap.mesh = bm
		flap.material_override = flap_mat
		flap.position = Vector3(0, -0.004, -0.05 if z > -0.13 else 0.05)
		hinge.add_child(flap)
		_flaps.append(hinge)
	set_fill(0.0)


## Where the hose leaves the pack (pointing down out of the outlet cuff).
func outlet_position() -> Vector3:
	return _outlet.global_position


func outlet_down() -> Vector3:
	return -_outlet.global_basis.y.normalized()


## Where the wand clips onto the pack's right side (its grip; mouth up) while both hands carry.
func dock_transform() -> Transform3D:
	return _model.global_transform * Transform3D(Basis(Vector3.RIGHT, -PI / 2), DOCK)


func hatch_position() -> Vector3:
	return _hatch.global_position


## Swing the hatch flaps open (down) or shut.
func open_hatch(seconds := 0.18) -> void:
	_swing_flaps(1.0, seconds)


func close_hatch(seconds := 0.3) -> void:
	_swing_flaps(0.0, seconds)


func _swing_flaps(k: float, seconds: float) -> void:
	if _hatch_tween:
		_hatch_tween.kill()
	_hatch_tween = create_tween().set_parallel().set_trans(Tween.TRANS_QUAD)
	_hatch_tween.set_ease(Tween.EASE_OUT if k > 0.0 else Tween.EASE_IN_OUT)
	for i in _flaps.size():
		var sign := -1.0 if i == 0 else 1.0          # both free edges swing downward
		_hatch_tween.tween_property(_flaps[i], "rotation:x", sign * FLAP_OPEN * k, seconds)


func set_fill(k: float) -> void:
	k = clampf(k, 0.0, 1.0)
	var h := maxf(WINDOW_HEIGHT * k, 0.001)
	(_fill.mesh as QuadMesh).size = Vector2(0.08, h)
	_fill.position = Vector3(0, WINDOW_BOTTOM + h / 2.0, -0.2765)
	_fill.visible = k > 0.0
	_fill_mat.albedo_color = Color(0.3, 1.0, 0.5).lerp(Color(1.0, 0.25, 0.15), smoothstep(0.6, 1.0, k))


func shake(seconds: float) -> void:
	_shake = seconds


func _process(delta: float) -> void:
	if _shake > 0.0:
		_shake -= delta
		var j := 0.012
		_model.position = Vector3(randf_range(-j, j), randf_range(-j, j), randf_range(-j, j))
	elif _model.position != Vector3.ZERO:
		_model.position = Vector3.ZERO
