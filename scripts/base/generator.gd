## The depot's diesel generator (the container behind the charging bay): exhaust smoke
## from the stack and the green "running" lamp on its junction box.
## This node sits at the top of the exhaust stack; RUN_LAMP is relative to it.
extends Node3D

const RUN_LAMP := Vector3(1.65, -3.28, 0.23)

var _lamp: OmniLight3D
var _t := 0.0


func _ready() -> void:
	var p := GPUParticles3D.new()
	p.amount = 48
	p.lifetime = 4.0
	p.visibility_aabb = AABB(Vector3(-6, -1, -6), Vector3(12, 14, 12))
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3.UP
	pm.spread = 12.0
	pm.initial_velocity_min = 1.2
	pm.initial_velocity_max = 1.8
	pm.gravity = Vector3(0.35, 0.25, 0.15)          # drifts with the wind
	pm.damping_min = 0.3
	pm.damping_max = 0.6
	pm.scale_min = 0.5
	pm.scale_max = 0.9
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0.4))
	curve.add_point(Vector2(1, 3.0))
	var ct := CurveTexture.new()
	ct.curve = curve
	pm.scale_curve = ct
	var grad := Gradient.new()
	grad.set_color(0, Color(0.16, 0.16, 0.15, 0.55))
	grad.set_color(1, Color(0.35, 0.35, 0.33, 0.0))
	var gt := GradientTexture1D.new()
	gt.gradient = grad
	pm.color_ramp = gt
	p.process_material = pm
	var quad := QuadMesh.new()
	quad.size = Vector2(0.7, 0.7)
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = _soft_dot()
	quad.material = m
	p.draw_pass_1 = quad
	add_child(p)

	_lamp = OmniLight3D.new()
	_lamp.position = RUN_LAMP
	_lamp.light_color = Color(0.3, 1.0, 0.45)
	_lamp.light_energy = 0.5
	_lamp.omni_range = 1.5
	add_child(_lamp)


func _process(delta: float) -> void:
	_t += delta
	_lamp.light_energy = 0.45 + 0.08 * sin(_t * 37.0) * sin(_t * 5.3)   # engine flicker


static func _soft_dot() -> Texture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5, 0.0)
	t.width = 64
	t.height = 64
	return t
