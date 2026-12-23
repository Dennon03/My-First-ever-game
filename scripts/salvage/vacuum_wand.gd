## The vacuum's hand-held wand (model: tools/building_gen/buildings/vacuum_wand.py) and the
## hose from the backpack's outlet to the back of the wand, rebuilt every frame as a
## sagging tube. SalvageTool places the wand in the right hand (or clipped to the pack while
## both hands carry something) and turns the suction dust on at its mouth.
class_name VacuumWand
extends Node3D

const MODEL := "res://assets/buildings/vacuum_wand/vacuum_wand.gltf"
## Model-space points (Blender (x, y, z) = Godot (x, z, -y)).
const MOUTH := Vector3(0.0, 0.05, 0.66)
const CUFF := Vector3(0.0, 0.05, -0.2)
const HOSE_R := 0.036
const HOSE_SEGMENTS := 16
const HOSE_SIDES := 8

var _mouth: Marker3D
var _dust: GPUParticles3D
var _hose: MeshInstance3D
var _mesh: ImmediateMesh
var _hose_mat: StandardMaterial3D


func _ready() -> void:
	top_level = true
	var model := (load(MODEL) as PackedScene).instantiate() as Node3D
	add_child(model)
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_mouth = Marker3D.new()
	_mouth.position = MOUTH
	add_child(_mouth)

	_mesh = ImmediateMesh.new()
	_hose = MeshInstance3D.new()
	_hose.top_level = true
	_hose.mesh = _mesh
	_hose_mat = StandardMaterial3D.new()
	_hose_mat.albedo_color = Color(0.05, 0.05, 0.05)
	_hose_mat.roughness = 0.75
	_hose_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	add_child(_hose)
	_hose.global_transform = Transform3D.IDENTITY

	_dust = GPUParticles3D.new()
	_dust.amount = 60
	_dust.lifetime = 0.35
	_dust.local_coords = true
	_dust.emitting = false
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.4
	pm.emission_shape_offset = Vector3(0, 0, 1.0)
	pm.direction = Vector3(0, 0, -1)
	pm.spread = 8.0
	pm.initial_velocity_min = 3.0
	pm.initial_velocity_max = 4.0
	pm.gravity = Vector3.ZERO
	pm.scale_min = 0.5
	pm.scale_max = 1.2
	var fade := Gradient.new()
	fade.set_color(0, Color(0.42, 0.38, 0.3, 0.0))
	fade.set_color(1, Color(0.42, 0.38, 0.3, 0.0))
	fade.add_point(0.35, Color(0.42, 0.38, 0.3, 0.35))
	var ft := GradientTexture1D.new()
	ft.gradient = fade
	pm.color_ramp = ft
	_dust.process_material = pm
	var dm := QuadMesh.new()
	dm.size = Vector2(0.07, 0.07)
	dm.material = SalvageFX.puff_material()
	_dust.draw_pass_1 = dm
	_mouth.add_child(_dust)


func mouth_position() -> Vector3:
	return _mouth.global_position


func set_vacuum(on: bool) -> void:
	if _dust.emitting != on:
		_dust.emitting = on


## Rebuilds the hose from `start` (leaving it along start_dir) to the back of the wand.
func draw_hose(start: Vector3, start_dir: Vector3, side: Vector3) -> void:
	var end := global_transform * CUFF
	var end_dir := -global_basis.z.normalized()
	var reach := clampf(start.distance_to(end) * 0.45, 0.12, 0.45)
	var p0 := start
	var p1 := start + start_dir * reach + side * 0.06 + Vector3.DOWN * 0.08
	var p2 := end + end_dir * 0.12 + side * 0.04 + Vector3.DOWN * (reach + 0.1)   # droops under the hand
	var p3 := end
	var pts: Array[Vector3] = []
	for i in HOSE_SEGMENTS + 1:
		var t := float(i) / HOSE_SEGMENTS
		pts.append(p0.bezier_interpolate(p1, p2, p3, t))
	_mesh.clear_surfaces()
	_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES, _hose_mat)
	var rings: Array = []
	var u := Vector3.ZERO
	for i in pts.size():
		var tan := (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		if i == 0:
			u = tan.cross(Vector3.UP if absf(tan.y) < 0.9 else Vector3.RIGHT).normalized()
		else:
			u = (u - tan * u.dot(tan)).normalized()        # carry the frame along: no twist
		var v := tan.cross(u)
		var ring: Array[Vector3] = []
		for k in HOSE_SIDES:
			var a := TAU * k / HOSE_SIDES
			ring.append(u * cos(a) + v * sin(a))
		rings.append([pts[i], ring])
	for i in pts.size() - 1:
		var c0: Vector3 = rings[i][0]
		var c1: Vector3 = rings[i + 1][0]
		var r0: Array[Vector3] = rings[i][1]
		var r1: Array[Vector3] = rings[i + 1][1]
		for k in HOSE_SIDES:
			var j := (k + 1) % HOSE_SIDES
			_tri(c0, c1, r0, r1, k, j)
	_mesh.surface_end()


func _tri(c0: Vector3, c1: Vector3, r0: Array[Vector3], r1: Array[Vector3], k: int, j: int) -> void:
	var quad := [[c0, r0[k]], [c1, r1[k]], [c1, r1[j]], [c0, r0[k]], [c1, r1[j]], [c0, r0[j]]]
	for q in quad:
		var n: Vector3 = q[1]
		_mesh.surface_set_normal(n)
		_mesh.surface_add_vertex(q[0] + n * HOSE_R)
