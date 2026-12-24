## The incinerator (model: tools/building_gen/buildings/incinerator.py). E while carrying
## a trash cube: the feed door slides up, the cube goes in, the door drops, the fire roars
## and the cube's value is paid out (Salvage.earn). Smoke leaves the flue on the roof.
class_name Incinerator
extends Node3D

const MODEL := "res://assets/buildings/incinerator/incinerator.gltf"
const DOOR_CLOSED := Vector3(0, 1.15, 0.845)
const DOOR_OPEN := Vector3(0, 2.07, 0.845)
const LIP := Vector3(0, 0.7, 0.95)
const INSIDE := Vector3(0, 0.85, -0.1)
const FLUE := Vector3(0, 9.55, -0.45)
## The round status lamp over the feed door (the "fire_glow" window in the model):
## orange, pulsing, while a cube burns; green when it is ready for the next one.
const LAMP := Vector3(0, 1.98, 0.86)
const COOKING := Color(1.0, 0.42, 0.06)
const READY := Color(0.2, 1.0, 0.35)

var interact_radius := 2.9
var busy := false

var _door: MeshInstance3D
var _back_mat: StandardMaterial3D
var _peep_mat: StandardMaterial3D
var _light: OmniLight3D
var _lamp_light: OmniLight3D
var _halo_mat: StandardMaterial3D
var _lamp_col := READY
var _flames: GPUParticles3D
var _smoke: GPUParticles3D
var _heat := 0.0            # 0 idle .. 1 roaring
var _t := 0.0


func _ready() -> void:
	add_to_group("interactable")
	var model := (load(MODEL) as PackedScene).instantiate() as Node3D
	add_child(model)
	# Own copy of the peep window material so it can glow with the fire.
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		for s in m.mesh.get_surface_count():
			var mat := m.mesh.surface_get_material(s)
			if mat and mat.resource_name == "fire_glow":
				_peep_mat = (mat as StandardMaterial3D).duplicate()
				m.set_surface_override_material(s, _peep_mat)

	_door = MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = Vector3(1.0, 0.92, 0.06)
	_door.mesh = b
	var dm := StandardMaterial3D.new()
	dm.albedo_color = Color(0.2, 0.19, 0.19)
	dm.metallic = 0.7
	dm.roughness = 0.5
	_door.material_override = dm
	_door.position = DOOR_CLOSED
	add_child(_door)
	var handle := MeshInstance3D.new()
	var hb := BoxMesh.new()
	hb.size = Vector3(0.5, 0.06, 0.06)
	handle.mesh = hb
	handle.material_override = dm
	handle.position = Vector3(0, -0.3, 0.06)
	_door.add_child(handle)

	var back := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(1.0, 0.9)
	back.mesh = q
	back.position = Vector3(0, 1.15, 0.552)
	_back_mat = StandardMaterial3D.new()
	_back_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_back_mat.albedo_color = Color(0.25, 0.06, 0.02)
	back.material_override = _back_mat
	add_child(back)

	_light = OmniLight3D.new()
	_light.position = Vector3(0, 1.2, 1.3)
	_light.light_color = Color(1.0, 0.5, 0.15)
	_light.omni_range = 5.0
	_light.light_energy = 0.0
	add_child(_light)

	# Status lamp: a soft halo in front of the window and a small light on the machine.
	_lamp_light = OmniLight3D.new()
	_lamp_light.position = LAMP + Vector3(0, 0, 0.12)
	_lamp_light.omni_range = 2.2
	add_child(_lamp_light)
	var halo := MeshInstance3D.new()
	var hq := QuadMesh.new()
	hq.size = Vector2(0.6, 0.6)
	halo.mesh = hq
	halo.position = LAMP + Vector3(0, 0, 0.03)
	halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_halo_mat = StandardMaterial3D.new()
	_halo_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_halo_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_halo_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_halo_mat.albedo_texture = SalvageFX.soft_texture()
	_halo_mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	halo.material_override = _halo_mat
	add_child(halo)

	_flames = _particles(Vector3(0, 0.75, 0.2), 50, 0.7, Vector3(0.4, 0.05, 0.2), 1.2,
			Color(1.0, 0.75, 0.2, 0.9), Color(0.9, 0.2, 0.05, 0.0), Vector2(0.18, 0.18), true)
	_smoke = _particles(FLUE, 30, 4.0, Vector3(0.15, 0.05, 0.15), 1.5,
			Color(0.32, 0.3, 0.28, 0.5), Color(0.5, 0.48, 0.45, 0.0), Vector2(1.6, 1.6), false)
	_smoke.amount_ratio = 0.25
	_smoke.emitting = true


func _particles(pos: Vector3, amount: int, life: float, box: Vector3, speed: float,
		c0: Color, c1: Color, size: Vector2, glow: bool) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.position = pos
	p.amount = amount
	p.lifetime = life
	p.emitting = false
	p.visibility_aabb = AABB(Vector3(-4, -1, -4), Vector3(8, 12, 8))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = box
	pm.direction = Vector3(0, 1, 0)
	pm.spread = 15.0
	pm.initial_velocity_min = speed * 0.6
	pm.initial_velocity_max = speed
	pm.gravity = Vector3(0.3, 0.2, 0) if not glow else Vector3.ZERO
	pm.scale_min = 0.6
	pm.scale_max = 1.6
	var g := Gradient.new()
	g.set_color(0, c0)
	g.set_color(1, c1)
	var gt := GradientTexture1D.new()
	gt.gradient = g
	pm.color_ramp = gt
	p.process_material = pm
	var q := QuadMesh.new()
	q.size = size
	q.material = SalvageFX.puff_material(glow)
	p.draw_pass_1 = q
	add_child(p)
	return p


func can_target() -> bool:
	var tool := SalvageTool.find(self)
	return tool != null and tool.held is TrashCube and not busy


func get_prompt() -> String:
	var tool := SalvageTool.find(self)
	if tool and tool.held is TrashCube:
		return "E  Burn the cube  (+$%d)" % (tool.held as TrashCube).value()
	return ""


func interact() -> String:
	var tool := SalvageTool.find(self)
	if tool and tool.held is TrashCube and not busy:
		burn(tool.let_go() as TrashCube)
	return ""


func burn(cube: TrashCube) -> void:
	busy = true
	cube.consumed = true
	cube.remove_from_group("interactable")
	var t := cube.global_transform
	cube.reparent(self, false)
	cube.global_transform = t
	cube.freeze = true
	var value := cube.value()
	var lift := cube.half.y + 0.02
	var tw := create_tween()
	tw.tween_property(_door, "position", DOOR_OPEN, 0.5).set_trans(Tween.TRANS_SINE)
	tw.parallel().tween_property(self, "_heat", 0.25, 0.5)
	var start := cube.position
	tw.parallel().tween_method(func(k: float):
		cube.position = start.lerp(LIP + Vector3(0, lift, 0) - cube.basis * cube.center, k)
		cube.rotation = cube.rotation.lerp(Vector3.ZERO, k)
	, 0.0, 1.0, 0.5)
	tw.tween_method(func(k: float):
		cube.position = (LIP + Vector3(0, lift, 0)).lerp(INSIDE + Vector3(0, lift, 0), k) - cube.center
	, 0.0, 1.0, 0.6).set_trans(Tween.TRANS_QUAD)
	tw.tween_callback(cube.queue_free)
	tw.tween_property(_door, "position", DOOR_CLOSED, 0.35).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		_flames.emitting = true
		_smoke.amount_ratio = 1.0)
	tw.tween_property(self, "_heat", 1.0, 0.4)
	tw.tween_callback(func():
		Salvage.earn(value)
		_popup("+$%d" % value))
	tw.tween_interval(2.2)
	tw.tween_callback(func():
		_flames.emitting = false
		busy = false)
	tw.tween_property(self, "_heat", 0.0, 2.5)
	tw.tween_callback(func(): _smoke.amount_ratio = 0.25)


func _popup(text: String) -> void:
	var l := Label3D.new()
	l.text = text
	l.font_size = 96
	l.pixel_size = 0.004
	l.modulate = Color(0.55, 1.0, 0.6)
	l.outline_size = 18
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.position = Vector3(0, 2.8, 0.9)
	add_child(l)
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", 3.8, 1.6).set_trans(Tween.TRANS_SINE)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 1.6).set_delay(0.6)
	tw.tween_callback(l.queue_free)


func _process(delta: float) -> void:
	_t += delta
	var flicker := 0.85 + 0.15 * sin(_t * 23.0) * sin(_t * 7.3)
	var h := _heat * flicker
	_light.light_energy = h * 3.5
	_back_mat.albedo_color = Color(0.25, 0.06, 0.02).lerp(Color(1.0, 0.55, 0.15), h)
	# Status lamp: fade to the state's colour; pulse while cooking.
	_lamp_col = _lamp_col.lerp(COOKING if busy else READY, 1.0 - exp(-8.0 * delta))
	var pulse := 0.6 + 0.4 * absf(sin(_t * 4.0)) if busy else 1.0
	if _peep_mat:
		_peep_mat.albedo_color = _lamp_col
		_peep_mat.emission = _lamp_col
		_peep_mat.emission_energy_multiplier = 4.0 * pulse
	_halo_mat.albedo_color = Color(_lamp_col, 0.9 * pulse)
	_lamp_light.light_color = _lamp_col
	_lamp_light.light_energy = 1.4 * pulse
