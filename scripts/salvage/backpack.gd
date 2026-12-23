## The vacuum backpack on the bot's back (model: tools/building_gen/buildings/salvage_backpack.py).
## Shows the fill level in its window and shudders while it compacts a cube; the hose
## to the hand-held wand (scripts/salvage/vacuum_wand.gd) leaves from its outlet.
## Parent: a BoneAttachment3D on "spine".
class_name Backpack
extends Node3D

const MODEL := "res://assets/buildings/salvage_backpack/salvage_backpack.gltf"
## Where the pack sits relative to the spine bone (tuned to the bot's body).
const MOUNT := Vector3(0.0, 0.1, -0.19)
## Model-space points (Blender (x, y, z) = Godot (x, z, -y)).
const OUTLET := Vector3(-0.245, -0.42, -0.1)
const DOCK := Vector3(-0.31, 0.0, -0.12)            # wand grip, mouth pointing up
const HATCH := Vector3(0.0, -0.36, -0.13)
const WINDOW_BOTTOM := -0.2
const WINDOW_HEIGHT := 0.34

var _model: Node3D
var _fill: MeshInstance3D
var _fill_mat: StandardMaterial3D
var _outlet: Marker3D
var _hatch: Marker3D
var _shake := 0.0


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
