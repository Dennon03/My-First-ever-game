## The depot's blast door: one armoured leaf hinged at the sill. Opening, the locking
## bolts pull back, then the winches pay out cable and the top falls outward until the
## leaf lies on the apron as a ramp. Closing winches it back up, drives the bolts home
## and vents decontamination mist inside. Control panels (door_panel.gd) call toggle().
##
## This node sits on the hinge line (the bottom edge of the leaf's inner face); the leaf
## turns about local X. Children made in the scene: "Leaf" (AnimatableBody3D holding the
## door model and its collision). Bolts, winch drums, cables, beacons, status lights and
## mist are made here. Geometry matches tools/building_gen/buildings/home_base_1.py.
extends Node3D

signal state_changed(state: int)

enum State { SEALED, UNSEALING, OPENING, OPEN, CLOSING, SEALING }

const LENGTH := 5.5                  # leaf length (hinge to lip)
const DROP := 1.18                   # hinge height above the apron
const BOLT_HEIGHTS := [0.8, 2.6, 4.4]
const BOLT_OUT := 3.85               # bolt centre |x| when withdrawn into the jamb
const BOLT_IN := 3.3                 # ... and when driven across the leaf
const DRUM := Vector3(3.2, 5.95, 0.98)
const DRUM_RADIUS := 0.2
const LUG := Vector3(3.2, 5.0, 0.49) # cable lug on the leaf (leaf space)
const AMBER := Color(1.0, 0.55, 0.08)

@export var open_time := 7.5
@export var bolt_time := 1.3
@export var mist_time := 3.5

var state := State.SEALED
var _t := 0.0                        # time in the current state
var _angle := 0.0
var _open_angle := PI / 2 + asin(DROP / LENGTH)

@onready var _leaf: AnimatableBody3D = $Leaf
var _bolts: Array[Node3D] = []
var _drums: Array[Node3D] = []
var _cables: Array[MeshInstance3D] = []
var _beacons: Array[Node3D] = []
var _status: Array[OmniLight3D] = []
var _status_bulbs: Array[MeshInstance3D] = []
var _mist: Array[GPUParticles3D] = []
var _rest_cable := 0.0


func _ready() -> void:
	add_to_group("bay_door")
	_build_bolts()
	_build_winches()
	_build_beacons()
	_build_status()
	_build_mist()
	_rest_cable = _cable_length()
	_set_angle(0.0)
	_set_bolts(1.0)
	_show_state()


# ------------------------------------------------------------------ control

func toggle() -> String:
	match state:
		State.SEALED:
			_enter(State.UNSEALING)
			return "Unsealing blast door..."
		State.OPEN:
			if _player_on_ramp():
				return "Ramp obstructed. Clear the ramp to close the door."
			_enter(State.CLOSING)
			return "Closing blast door..."
	return ""


func panel_prompt() -> String:
	match state:
		State.SEALED: return "[E] Open blast door   (sealed)"
		State.OPEN: return "[E] Close and seal blast door"
		State.UNSEALING: return "Blast door: releasing locks..."
		State.OPENING: return "Blast door: lowering ramp..."
		State.CLOSING: return "Blast door: raising..."
		State.SEALING: return "Blast door: sealing, decontaminating..."
	return ""


func status_color() -> Color:
	match state:
		State.SEALED: return Color(1.0, 0.12, 0.08)
		State.OPEN: return Color(0.25, 1.0, 0.4)
	return AMBER


func is_moving() -> bool:
	return state in [State.UNSEALING, State.OPENING, State.CLOSING, State.SEALING]


# ------------------------------------------------------------------ state machine

func _enter(s: State) -> void:
	state = s
	_t = 0.0
	for m in _mist:
		m.emitting = s == State.SEALING or (s == State.UNSEALING and m.name.begins_with("Out"))
	_show_state()
	state_changed.emit(state)


func _physics_process(delta: float) -> void:
	_t += delta
	match state:
		State.UNSEALING:
			_set_bolts(1.0 - _smooth(_t / bolt_time))
			if _t >= bolt_time:
				_enter(State.OPENING)
		State.OPENING:
			var k := clampf(_t / open_time, 0.0, 1.0)
			# Slow start against the seal, steady fall, and a heavy settle onto the apron.
			_set_angle(_open_angle * _ease_open(k))
			if k >= 1.0:
				_enter(State.OPEN)
		State.CLOSING:
			var k := clampf(_t / open_time, 0.0, 1.0)
			_set_angle(_open_angle * (1.0 - _smooth(k)))
			if k >= 1.0:
				_enter(State.SEALING)
		State.SEALING:
			_set_bolts(_smooth(_t / bolt_time))
			if _t >= mist_time:
				_enter(State.SEALED)
	if is_moving():
		for b in _beacons:
			b.rotate_y(delta * 5.0)
	_update_cables()


func _ease_open(k: float) -> float:
	var e := _smooth(k)
	# A small bounce as the lip lands (last 8 %).
	if k > 0.92:
		e -= sin((k - 0.92) / 0.08 * PI) * 0.012
	return e


func _smooth(k: float) -> float:
	k = clampf(k, 0.0, 1.0)
	return k * k * (3.0 - 2.0 * k)


func _set_angle(a: float) -> void:
	_angle = a
	_leaf.rotation = Vector3(a, 0, 0)


func _set_bolts(k: float) -> void:
	for b in _bolts:
		var s := signf(b.position.x)
		b.position.x = s * lerpf(BOLT_OUT, BOLT_IN, k)


func _player_on_ramp() -> bool:
	for p in get_tree().get_nodes_in_group("player"):
		var q := to_local((p as Node3D).global_position)
		if absf(q.x) < 3.9 and q.z > -0.2 and q.z < LENGTH + 0.6 and q.y > -DROP - 1.0 and q.y < 1.5:
			return true
	return false


func _show_state() -> void:
	var on := is_moving()
	for b in _beacons:
		b.visible = on
	var c := status_color()
	for l in _status:
		l.light_color = c
	for m in _status_bulbs:
		(m.material_override as StandardMaterial3D).emission = c
		(m.material_override as StandardMaterial3D).albedo_color = c


# ------------------------------------------------------------------ parts

func _mat(color: Color, metal := 0.6, rough := 0.45, emit := Color.BLACK) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = metal
	m.roughness = rough
	if emit != Color.BLACK:
		m.emission_enabled = true
		m.emission = emit
		m.emission_energy_multiplier = 2.0
	return m


func _build_bolts() -> void:
	var mesh := BoxMesh.new()
	mesh.size = Vector3(0.6, 0.16, 0.11)
	mesh.material = _mat(Color(0.75, 0.6, 0.12), 0.8, 0.35)
	for s in [-1.0, 1.0]:
		for h in BOLT_HEIGHTS:
			var b := MeshInstance3D.new()
			b.mesh = mesh
			b.position = Vector3(s * BOLT_IN, h, 0.52)
			add_child(b)
			_bolts.append(b)


func _build_winches() -> void:
	var drum := CylinderMesh.new()
	drum.top_radius = DRUM_RADIUS
	drum.bottom_radius = DRUM_RADIUS
	drum.height = 0.9
	drum.material = _mat(Color(0.25, 0.27, 0.28), 0.7, 0.5)
	var flange := CylinderMesh.new()
	flange.top_radius = 0.3
	flange.bottom_radius = 0.3
	flange.height = 0.04
	flange.material = _mat(Color(0.85, 0.62, 0.08), 0.6, 0.5)
	var spoke := BoxMesh.new()
	spoke.size = Vector3(0.05, 0.92, 0.06)
	spoke.material = flange.material
	var cable := CylinderMesh.new()
	cable.top_radius = 0.022
	cable.bottom_radius = 0.022
	cable.height = 1.0
	cable.radial_segments = 6
	cable.material = _mat(Color(0.18, 0.18, 0.17), 0.9, 0.35)
	for s in [-1.0, 1.0]:
		var d := Node3D.new()
		d.position = Vector3(s * DRUM.x, DRUM.y, DRUM.z)
		add_child(d)
		var body := MeshInstance3D.new()
		body.mesh = drum
		body.rotation.z = PI / 2
		d.add_child(body)
		for fx in [-0.45, 0.45]:
			var f := MeshInstance3D.new()
			f.mesh = flange
			f.rotation.z = PI / 2
			f.position.x = fx
			d.add_child(f)
			var sp := MeshInstance3D.new()       # makes the turning visible
			sp.mesh = spoke
			sp.position.x = fx * 1.06
			d.add_child(sp)
		_drums.append(d)
		var c := MeshInstance3D.new()
		c.mesh = cable
		add_child(c)
		_cables.append(c)


func _cable_length() -> float:
	var lug := _leaf.transform * Vector3(DRUM.x, LUG.y, LUG.z)
	return lug.distance_to(DRUM + Vector3(0, -DRUM_RADIUS, 0))


func _update_cables() -> void:
	for i in _cables.size():
		var s := -1.0 if i == 0 else 1.0
		var a := Vector3(s * DRUM.x, DRUM.y - DRUM_RADIUS, DRUM.z)
		var b := _leaf.transform * Vector3(s * LUG.x, LUG.y, LUG.z)
		var c := _cables[i]
		var mid := (a + b) * 0.5
		var dir := b - a
		var length := dir.length()
		var up := dir / length
		var side := up.cross(Vector3.RIGHT if absf(up.x) < 0.9 else Vector3.FORWARD).normalized()
		c.transform = Transform3D(Basis(side, up * length, side.cross(up)), mid)
		_drums[i].rotation.x = -(length - _rest_cable) / DRUM_RADIUS


func _build_beacons() -> void:
	var lens := SphereMesh.new()
	lens.radius = 0.1
	lens.height = 0.12
	lens.material = _mat(AMBER, 0.0, 0.3, AMBER)
	for s in [-1.0, 1.0]:
		var b := Node3D.new()
		b.position = Vector3(s * 3.95, 6.42, 0.3)
		add_child(b)
		var m := MeshInstance3D.new()
		m.mesh = lens
		b.add_child(m)
		var spot := SpotLight3D.new()
		spot.light_color = AMBER
		spot.light_energy = 6.0
		spot.spot_range = 14.0
		spot.spot_angle = 22.0
		spot.rotation.x = -0.35
		spot.position.z = 0.12
		b.add_child(spot)
		var glow := OmniLight3D.new()
		glow.light_color = AMBER
		glow.light_energy = 0.8
		glow.omni_range = 4.0
		b.add_child(glow)
		_beacons.append(b)


func _build_status() -> void:
	var bulb := SphereMesh.new()
	bulb.radius = 0.07
	bulb.height = 0.14
	# Outside: on both jambs. Inside: over the doorway.
	for p in [Vector3(-3.95, 5.1, 0.74), Vector3(3.95, 5.1, 0.74), Vector3(0, 5.55, -0.4)]:
		var m := MeshInstance3D.new()
		m.mesh = bulb
		m.material_override = _mat(Color.RED, 0.0, 0.3, Color.RED)
		m.position = p
		add_child(m)
		_status_bulbs.append(m)
		var l := OmniLight3D.new()
		l.position = p + Vector3(0, 0, 0.15 if p.z > 0 else -0.15)
		l.light_energy = 0.6
		l.omni_range = 2.5
		add_child(l)
		_status.append(l)


func _build_mist() -> void:
	# Inside: decon spray from the bar over the doorway. Outside: the seal venting at the sill.
	_mist.append(_emitter("InsideSpray", Vector3(0, 5.3, -0.75), Vector3(3.2, 0.05, 0.05), Vector3.DOWN, 3.0, 220))
	_mist.append(_emitter("OutSill", Vector3(0, 0.1, 0.45), Vector3(3.4, 0.05, 0.05), Vector3(0, 0.6, 1), 1.2, 140))
	_mist.append(_emitter("OutSideL", Vector3(-3.55, 2.6, 0.5), Vector3(0.05, 2.4, 0.05), Vector3(-0.3, 0.3, 1), 1.0, 90))
	_mist.append(_emitter("OutSideR", Vector3(3.55, 2.6, 0.5), Vector3(0.05, 2.4, 0.05), Vector3(0.3, 0.3, 1), 1.0, 90))


func _emitter(n: String, pos: Vector3, extent: Vector3, dir: Vector3, speed: float, amount: int) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.name = n
	p.position = pos
	p.amount = amount
	p.lifetime = 2.2
	p.emitting = false
	p.visibility_aabb = AABB(Vector3(-6, -6, -6), Vector3(12, 12, 12))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = extent
	pm.direction = dir.normalized()
	pm.spread = 25.0
	pm.initial_velocity_min = speed * 0.6
	pm.initial_velocity_max = speed
	pm.gravity = Vector3(0, 0.15, 0)
	pm.damping_min = 1.5
	pm.damping_max = 2.5
	pm.scale_min = 0.6
	pm.scale_max = 1.6
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0.3))
	curve.add_point(Vector2(1, 1.4))
	var ct := CurveTexture.new()
	ct.curve = curve
	pm.scale_curve = ct
	var grad := Gradient.new()
	grad.set_color(0, Color(0.85, 0.9, 0.88, 0.35))
	grad.set_color(1, Color(0.85, 0.9, 0.88, 0.0))
	var gt := GradientTexture1D.new()
	gt.gradient = grad
	pm.color_ramp = gt
	p.process_material = pm
	var quad := QuadMesh.new()
	quad.size = Vector2(0.5, 0.5)
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = _soft_dot()
	quad.material = m
	p.draw_pass_1 = quad
	add_child(p)
	return p


static var _dot: Texture2D
static func _soft_dot() -> Texture2D:
	if _dot == null:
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
		_dot = t
	return _dot
