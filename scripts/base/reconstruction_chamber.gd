## The reconstruction chamber in the depot (plinth, cap, frame and back panel: the
## "Reconstruction chamber" in tools/building_gen/buildings/home_base_1.py). When the bot
## is destroyed - it walked into the toxic water (scripts/world/toxic_water.gd) - it
## dissolves where it stands, the screen cuts to "signal lost", and it is rebuilt here: a
## scanner ring sweeps up the glass tube and the bot builds up behind it from the feet,
## then the glass door slides round and it steps out.
## This node sits on the plinth, at the bot's feet, looking out of the chamber (-Z).
## The pack's load and whatever the bot was carrying are lost; money is kept.
class_name ReconstructionChamber
extends Node3D

const RADIUS := 0.66
const GLASS_H := 2.45
const CYAN := Color(0.35, 0.95, 1.0)
const ACID := Color(0.45, 1.0, 0.25)
const DISSOLVE_TIME := 2.6
const BUILD_TIME := 3.6

var _door: Node3D
var _ring: Node3D
var _ring_light: OmniLight3D
var _sparks: GPUParticles3D
var _inner: OmniLight3D
var _overlay: ColorRect
var _overlay_text: Label
var _busy := false


func _ready() -> void:
	add_to_group("reconstruction_chamber")
	var glass := StandardMaterial3D.new()
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.albedo_color = Color(0.55, 0.9, 1.0, 0.13)
	glass.roughness = 0.05
	glass.metallic_specular = 1.0
	glass.cull_mode = BaseMaterial3D.CULL_DISABLED
	glass.rim_enabled = true
	glass.rim = 0.6
	var frame := StandardMaterial3D.new()
	frame.albedo_color = Color(0.2, 0.22, 0.23)
	frame.metallic = 0.7
	frame.roughness = 0.4

	# Back half of the tube stays put; the front half is the door, which turns round
	# behind it to open.
	var back := MeshInstance3D.new()
	back.mesh = _arc(RADIUS, GLASS_H, PI / 2, 3 * PI / 2)
	back.material_override = glass
	add_child(back)
	_door = Node3D.new()
	add_child(_door)
	var door := MeshInstance3D.new()
	door.mesh = _arc(RADIUS + 0.02, GLASS_H, -PI / 2, PI / 2)
	door.material_override = glass
	_door.add_child(door)
	for s in [-1.0, 1.0]:                                    # door edge frames
		var rib := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.04, GLASS_H, 0.04)
		rib.mesh = bm
		rib.material_override = frame
		rib.position = Vector3(s * (RADIUS + 0.02), GLASS_H / 2, 0)
		_door.add_child(rib)
	for y in [0.02, GLASS_H - 0.02]:                         # top and bottom rings
		var r := MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = RADIUS - 0.02
		tm.outer_radius = RADIUS + 0.05
		r.mesh = tm
		r.material_override = frame
		r.position.y = y
		add_child(r)

	# Glass walls the bot cannot walk through from the sides (the front is the way out).
	var body := StaticBody3D.new()
	add_child(body)
	for s in [-1.0, 1.0]:
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = Vector3(0.08, GLASS_H, 0.9)
		cs.shape = bs
		cs.position = Vector3(s * RADIUS, GLASS_H / 2, 0.2)
		body.add_child(cs)

	# Scanner ring, its light and sparks (hidden until a rebuild).
	_ring = Node3D.new()
	add_child(_ring)
	var ring := MeshInstance3D.new()
	var rt := TorusMesh.new()
	rt.inner_radius = RADIUS - 0.08
	rt.outer_radius = RADIUS - 0.04
	ring.mesh = rt
	var rm := StandardMaterial3D.new()
	rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rm.albedo_color = CYAN * 1.6
	ring.material_override = rm
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ring.add_child(ring)
	_ring_light = OmniLight3D.new()
	_ring_light.light_color = CYAN
	_ring_light.light_energy = 2.5
	_ring_light.omni_range = 2.4
	_ring.add_child(_ring_light)
	_sparks = GPUParticles3D.new()
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	pm.emission_ring_axis = Vector3.UP
	pm.emission_ring_radius = RADIUS - 0.1
	pm.emission_ring_inner_radius = RADIUS - 0.2
	pm.emission_ring_height = 0.02
	pm.direction = Vector3(0, 1, 0)
	pm.spread = 80.0
	pm.initial_velocity_min = 0.3
	pm.initial_velocity_max = 1.2
	pm.gravity = Vector3(0, -3.0, 0)
	pm.scale_min = 0.5
	pm.scale_max = 1.0
	pm.color = Color(0.7, 1.0, 1.0)
	_sparks.process_material = pm
	var spark := QuadMesh.new()
	spark.size = Vector2(0.025, 0.025)
	spark.material = SalvageFX.puff_material(true)
	_sparks.draw_pass_1 = spark
	_sparks.amount = 90
	_sparks.lifetime = 0.5
	_sparks.local_coords = false
	_sparks.emitting = false
	_ring.add_child(_sparks)
	_ring.visible = false

	_inner = OmniLight3D.new()
	_inner.position = Vector3(0, GLASS_H - 0.4, 0)
	_inner.light_color = CYAN
	_inner.light_energy = 0.5
	_inner.omni_range = 2.2
	add_child(_inner)

	var label := Label3D.new()
	label.text = "RECONSTRUCTION"
	label.font_size = 40
	label.pixel_size = 0.004
	label.modulate = CYAN
	label.outline_size = 0
	label.position = Vector3(0, GLASS_H + 0.2, -0.86)
	label.rotation.y = PI                                     # readable from the room
	label.double_sided = false
	add_child(label)

	var layer := CanvasLayer.new()
	layer.layer = 20
	add_child(layer)
	_overlay = ColorRect.new()
	_overlay.color = Color(0.01, 0.04, 0.02, 0.0)
	_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(_overlay)
	_overlay_text = Label.new()
	_overlay_text.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_overlay_text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_overlay_text.add_theme_font_size_override("font_size", 34)
	_overlay_text.add_theme_color_override("font_color", ACID)
	_overlay_text.modulate.a = 0.0
	layer.add_child(_overlay_text)


func busy() -> bool:
	return _busy


## The bot dissolves where it stands, then is rebuilt in here.
func destroy(player: Node3D) -> void:
	if _busy:
		return
	_busy = true
	var tool := SalvageTool.find(self)
	if tool:
		tool.lose_load()
	player.set_frozen(true)
	var model: Node3D = player.get_node("Model")
	var fx := _acid_fx(player)
	var dis := RobotDissolve.new(model)
	var feet: float = player.global_position.y
	await _run(DISSOLVE_TIME, func(k: float) -> void:
		model.position.y = -0.3 * k                         # slumps into the water
		dis.set_cut(feet - 0.3 * k, -0.1 + k * 1.2, 2.0))
	await _fade(1.0, "SIGNAL LOST", 0.6)
	await get_tree().create_timer(0.6).timeout
	fx.queue_free()
	model.position.y = 0.0
	# Rebuild in the chamber, everything cut away to start with.
	player.respawn_at(self, true)
	_door.rotation.y = 0.0
	dis.set_cut(global_position.y, -1.0, -0.1)
	_overlay_text.text = "RECONSTRUCTING UNIT 07"
	await _fade(0.0, "", 0.9)
	await _rebuild(dis)
	dis.restore()
	await _run(1.0, func(k: float) -> void:
		_door.rotation.y = PI * (k * k * (3.0 - 2.0 * k)))
	player.set_frozen(false)
	_busy = false


## Scanner ring sweeps up the tube; the bot appears beneath it.
func _rebuild(dis: RobotDissolve) -> void:
	_ring.visible = true
	_sparks.emitting = true
	var floor_y := global_position.y
	await _run(BUILD_TIME, func(k: float) -> void:
		_ring.position.y = 0.05 + k * 2.0
		_inner.light_energy = 0.5 + 1.5 * absf(sin(k * 40.0)) * 0.3 + k
		dis.set_cut(floor_y, -1.0, -0.06 + k * 1.16))
	_sparks.emitting = false
	_ring.visible = false
	# Flash as it powers up.
	await _run(0.5, func(k: float) -> void:
		_inner.light_energy = lerpf(4.0, 0.5, k))


## Calls step(k) every frame with k going 0 -> 1 over the given seconds.
func _run(seconds: float, step: Callable) -> void:
	var t := create_tween()
	t.tween_method(step, 0.0, 1.0, seconds)
	await t.finished


func _fade(to: float, text: String, seconds: float) -> void:
	if text != "":
		_overlay_text.text = text
	var t := create_tween().set_parallel()
	t.tween_property(_overlay, "color:a", to, seconds)
	t.tween_property(_overlay_text, "modulate:a", 1.0 if to > 0.5 else 0.0, seconds)
	await t.finished


## Acid bubbles, green fumes and a sickly glow round the bot while it dissolves.
func _acid_fx(player: Node3D) -> Node3D:
	var root := Node3D.new()
	get_tree().current_scene.add_child(root)
	root.global_position = player.global_position + Vector3.UP * 0.3
	var bubbles := GPUParticles3D.new()
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.45
	pm.direction = Vector3.UP
	pm.spread = 25.0
	pm.initial_velocity_min = 0.4
	pm.initial_velocity_max = 1.3
	pm.gravity = Vector3(0, 0.6, 0)
	pm.scale_min = 0.5
	pm.scale_max = 1.4
	pm.color = Color(0.55, 1.0, 0.3, 0.9)
	bubbles.process_material = pm
	var q := QuadMesh.new()
	q.size = Vector2(0.06, 0.06)
	q.material = SalvageFX.puff_material(true)
	bubbles.draw_pass_1 = q
	bubbles.amount = 120
	bubbles.lifetime = 0.9
	root.add_child(bubbles)
	var fumes := GPUParticles3D.new()
	var fm := ParticleProcessMaterial.new()
	fm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	fm.emission_sphere_radius = 0.35
	fm.direction = Vector3.UP
	fm.spread = 20.0
	fm.initial_velocity_min = 0.4
	fm.initial_velocity_max = 0.9
	fm.gravity = Vector3.ZERO
	fm.scale_min = 2.0
	fm.scale_max = 4.0
	var ramp := Gradient.new()
	ramp.set_color(0, Color(0.6, 0.9, 0.35, 0.0))
	ramp.set_color(1, Color(0.5, 0.6, 0.4, 0.0))
	ramp.add_point(0.25, Color(0.6, 0.9, 0.35, 0.35))
	var rt := GradientTexture1D.new()
	rt.gradient = ramp
	fm.color_ramp = rt
	fumes.process_material = fm
	var fq := QuadMesh.new()
	fq.size = Vector2(0.4, 0.4)
	fq.material = SalvageFX.puff_material()
	fumes.draw_pass_1 = fq
	fumes.amount = 40
	fumes.lifetime = 2.2
	fumes.position.y = 0.4
	root.add_child(fumes)
	var glow := OmniLight3D.new()
	glow.light_color = ACID
	glow.light_energy = 1.6
	glow.omni_range = 3.0
	glow.position.y = 0.6
	root.add_child(glow)
	return root


## Part of a cylinder's wall from angle a0 to a1 (0 = -Z, the front), y 0..h.
static func _arc(r: float, h: float, a0: float, a1: float, seg := 24) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in seg:
		var t0 := lerpf(a0, a1, float(i) / seg)
		var t1 := lerpf(a0, a1, float(i + 1) / seg)
		var p0 := Vector3(sin(t0) * r, 0, -cos(t0) * r)
		var p1 := Vector3(sin(t1) * r, 0, -cos(t1) * r)
		var n0 := Vector3(p0.x, 0, p0.z).normalized()
		var n1 := Vector3(p1.x, 0, p1.z).normalized()
		var up := Vector3(0, h, 0)
		for v in [[p0, n0, 0.0, 0.0], [p1, n1, 1.0, 0.0], [p1 + up, n1, 1.0, 1.0],
				[p0, n0, 0.0, 0.0], [p1 + up, n1, 1.0, 1.0], [p0 + up, n0, 0.0, 1.0]]:
			st.set_normal(v[1])
			st.set_uv(Vector2(v[2], v[3]))
			st.add_vertex(v[0])
	return st.commit()
