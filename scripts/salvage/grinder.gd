## The trash grinder (model: tools/building_gen/buildings/trash_grinder.py).
## E while carrying junk throws it in; E while pushing the cart tips the load in; E with
## empty hands presses whatever is inside into a cube early. At Salvage.GRINDER_CUBE units
## it presses a large cube by itself and pushes it out onto the tray at the front.
class_name Grinder
extends Node3D

const MODEL := "res://assets/buildings/trash_grinder/trash_grinder.gltf"
# Godot-space points on the model (Blender (x, y, z) = Godot (x, z, -y)).
const THROAT := Vector3(0, 1.3, -0.15)
const ABOVE := Vector3(0, 2.6, -0.1)
const MOUTH := Vector3(0, 0.72, 0.2)
const TRAY := Vector3(0, 0.73, 1.02)
const GAUGE := Vector3(0.725, 0.45, 0.642)
const GAUGE_SIZE := Vector2(0.33, 0.78)
const PRESS_TIME := 2.4

var interact_radius := 3.9
## Which grinder's fill this is in the save ("" = the depot's; the shops name theirs).
var key := ""
var busy := false

var _rollers: Array[Node3D] = []
var _spin := 0.0
var _chew := 0.0
var _gauge: MeshInstance3D
var _gauge_mat: StandardMaterial3D
var _dust: GPUParticles3D
var _model: Node3D
var _feeding := 0


func _ready() -> void:
	add_to_group("interactable")
	add_to_group("grinder")
	_model = (load(MODEL) as PackedScene).instantiate() as Node3D
	add_child(_model)
	_build_rollers()
	_build_gauge()
	_build_dust()
	Salvage.changed.connect(_update_gauge)
	_update_gauge()
	if _fill() >= Salvage.GRINDER_CUBE:
		press.call_deferred()


func _fill() -> int:
	return Salvage.grinder_units(key)


func _build_rollers() -> void:
	var steel := StandardMaterial3D.new()
	steel.albedo_color = Color(0.35, 0.36, 0.37)
	steel.metallic = 0.8
	steel.roughness = 0.35
	for z in [0.03, -0.33]:
		var r := Node3D.new()
		r.position = Vector3(0, 1.17, z)
		add_child(r)
		var c := CylinderMesh.new()
		c.top_radius = 0.15
		c.bottom_radius = 0.15
		c.height = 1.4
		c.radial_segments = 12
		var mi := MeshInstance3D.new()
		mi.mesh = c
		mi.material_override = steel
		mi.rotation.z = PI / 2
		r.add_child(mi)
		for i in 7:                                  # cutter discs with teeth
			for k in 4:
				var tooth := MeshInstance3D.new()
				var b := BoxMesh.new()
				b.size = Vector3(0.05, 0.1, 0.06)
				tooth.mesh = b
				tooth.material_override = steel
				var a := k * PI / 2 + i * 0.5
				tooth.position = Vector3(-0.6 + i * 0.2, sin(a) * 0.17, cos(a) * 0.17)
				tooth.rotation.x = -a
				r.add_child(tooth)
		_rollers.append(r)


func _build_gauge() -> void:
	_gauge = MeshInstance3D.new()
	_gauge.mesh = QuadMesh.new()
	_gauge_mat = StandardMaterial3D.new()
	_gauge_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_gauge.material_override = _gauge_mat
	add_child(_gauge)


func _update_gauge() -> void:
	var k := clampf(float(_fill()) / Salvage.GRINDER_CUBE, 0.0, 1.0)
	var h := maxf(GAUGE_SIZE.y * k, 0.001)
	(_gauge.mesh as QuadMesh).size = Vector2(GAUGE_SIZE.x, h)
	_gauge.position = GAUGE + Vector3(0, h / 2.0, 0.001)
	_gauge.visible = k > 0.0
	_gauge_mat.albedo_color = Color(1.0, 0.75, 0.15).lerp(Color(0.3, 1.0, 0.45), k)


func _build_dust() -> void:
	_dust = GPUParticles3D.new()
	_dust.position = THROAT + Vector3(0, 0.3, 0)
	_dust.amount = 40
	_dust.lifetime = 1.2
	_dust.emitting = false
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(0.6, 0.05, 0.4)
	pm.direction = Vector3(0, 1, 0)
	pm.spread = 25.0
	pm.initial_velocity_min = 0.6
	pm.initial_velocity_max = 1.4
	pm.gravity = Vector3(0, -0.4, 0)
	pm.scale_min = 2.0
	pm.scale_max = 4.0
	var g := Gradient.new()
	g.set_color(0, Color(0.6, 0.55, 0.45, 0.4))
	g.set_color(1, Color(0.6, 0.55, 0.45, 0.0))
	var gt := GradientTexture1D.new()
	gt.gradient = g
	pm.color_ramp = gt
	_dust.process_material = pm
	var q := QuadMesh.new()
	q.size = Vector2(0.25, 0.25)
	q.material = SalvageFX.puff_material()
	_dust.draw_pass_1 = q
	add_child(_dust)


# ------------------------------------------------------------------ interaction

func can_target() -> bool:
	var tool := SalvageTool.find(self)
	if tool == null:
		return false
	if tool.held is JunkItem:
		return true
	if tool.cart:
		return true
	return tool.hands_free() and _fill() > 0 and not busy and _feeding == 0


func get_prompt() -> String:
	var tool := SalvageTool.find(self)
	if tool == null:
		return ""
	if tool.held is JunkItem:
		return "E  Throw %s in the grinder" % (tool.held as JunkItem).display_name()
	if tool.cart:
		return "Cart is empty" if tool.cart.items.is_empty() else "E  Tip the cart into the grinder"
	return "E  Press a cube now (%d/%d)" % [_fill(), Salvage.GRINDER_CUBE]


func interact() -> String:
	var tool := SalvageTool.find(self)
	if tool == null:
		return ""
	if tool.held is JunkItem:
		feed(tool.let_go() as JunkItem, 0.0)
	elif tool.cart:
		var batch := tool.cart.take_all()
		for i in batch.size():
			feed(batch[i], i * 0.22)
	elif _fill() > 0:
		press()
	return ""


## Throws an item in: it arcs over the hopper, drops onto the rollers and is gone.
func feed(item: JunkItem, delay: float) -> void:
	item.consumed = true
	item.remove_from_group("interactable")
	var t := item.global_transform
	item.reparent(self, false)
	item.global_transform = t
	item.freeze = true
	item.collision_layer = 0
	item.collision_mask = 0
	_feeding += 1
	var start := item.position
	var s0 := item.scale
	var tw := item.create_tween()
	if delay > 0.0:
		tw.tween_interval(delay)
	tw.tween_method(func(k: float):
		var p := start.lerp(ABOVE, k)
		p.y += sin(k * PI) * 0.6
		item.position = p
		item.rotation += Vector3(0.02, 0.03, 0.0)
	, 0.0, 1.0, 0.5)
	tw.tween_method(func(k: float):
		item.position = ABOVE.lerp(THROAT, k * k)
		item.scale = s0 * (1.0 - k * 0.7)
	, 0.0, 1.0, 0.45)
	tw.tween_callback(_swallowed.bind(item))


func _swallowed(item: JunkItem) -> void:
	_feeding -= 1
	_chew = maxf(_chew, 1.2)
	Salvage.clear(item.id)
	Salvage.add_grinder(item.units, key)
	item.queue_free()
	if _fill() >= Salvage.GRINDER_CUBE and not busy:
		press()


## Presses up to one cube's worth into a large cube and pushes it out onto the tray.
func press() -> void:
	if busy or _fill() <= 0:
		return
	busy = true
	while _feeding > 0:
		await get_tree().process_frame
	var units := Salvage.take_grinder(Salvage.GRINDER_CUBE, key)
	_chew = PRESS_TIME
	await get_tree().create_timer(PRESS_TIME).timeout
	# Wait for the tray to be clear of the last cube.
	while _tray_blocked():
		await get_tree().create_timer(0.5).timeout
	var cube := TrashCube.new().setup("large", units)
	var w := SalvageTool.find(self).world() if SalvageTool.find(self) else get_tree().current_scene
	w.add_child(cube)
	cube.freeze = true
	cube.global_transform = global_transform * Transform3D(Basis.IDENTITY, MOUTH)
	var tw := cube.create_tween()
	tw.tween_method(func(k: float):
		cube.global_position = to_global(MOUTH.lerp(TRAY, k))
	, 0.0, 1.0, 0.9).set_trans(Tween.TRANS_SINE)
	tw.tween_callback(func():
		cube.freeze = false
		cube.sleeping = false
		busy = false
		if _fill() >= Salvage.GRINDER_CUBE:
			press())


func _tray_blocked() -> bool:
	var tray := to_global(TRAY)
	for c in get_tree().get_nodes_in_group("trash_cube"):
		if not c.consumed and not c.is_held() and (c as Node3D).global_position.distance_to(tray) < 0.75:
			return true
	return false


func _process(delta: float) -> void:
	# Pushing the cart, the bot stands a cart length further back.
	var tool := SalvageTool.find(self)
	interact_radius = 5.0 if tool and tool.cart else 3.9
	_chew = maxf(_chew - delta, 0.0)
	var target := 9.0 if _chew > 0.0 else 0.0
	_spin = move_toward(_spin, target, delta * 12.0)
	if _spin > 0.01:
		_rollers[0].rotation.x += _spin * delta
		_rollers[1].rotation.x -= _spin * delta
	_dust.emitting = _chew > 0.0
	var j := 0.006 if _chew > 0.0 else 0.0
	_model.position = Vector3(randf_range(-j, j), randf_range(0, j), randf_range(-j, j)) if j > 0.0 else Vector3.ZERO
