## Swaps the materials of every mesh under a node (the bot's model, its pack, wand and hose)
## for dissolving copies (assets/shaders/robot_dissolve.gdshader) that keep their textures,
## so the bot can be eaten away by acid or built back up layer by layer. Meshes whose
## material cannot be copied (see-through glows, billboards) are hidden instead.
## restore() puts everything back the way it was.
class_name RobotDissolve
extends RefCounted

const SHADER := preload("res://assets/shaders/robot_dissolve.gdshader")
const CHANNELS := [Vector4(1, 0, 0, 0), Vector4(0, 1, 0, 0), Vector4(0, 0, 1, 0), Vector4(0, 0, 0, 1),
		Vector4(0.333, 0.333, 0.333, 0)]

var _mats: Array[ShaderMaterial] = []
var _saved: Array = []              # [MeshInstance3D, material_override, surface overrides]
var _hidden: Array[Node3D] = []


func _init(root: Node) -> void:
	var meshes := root.find_children("*", "MeshInstance3D", true, false)
	for mi: MeshInstance3D in meshes:
		if mi.mesh == null or not mi.is_visible_in_tree():
			continue
		if mi.material_override:
			# One material for the whole mesh (also meshes rebuilt every frame, like the hose).
			var one := _copy(mi.material_override)
			if one == null:
				_hidden.append(mi)
				mi.visible = false
			else:
				_saved.append([mi, mi.material_override, []])
				mi.material_override = one
				_mats.append(one)
			continue
		var count := mi.mesh.get_surface_count()
		var copies: Array[ShaderMaterial] = []
		for s in count:
			var c := _copy(mi.get_active_material(s))
			if c == null:
				copies.clear()
				break
			copies.append(c)
		if copies.is_empty():
			_hidden.append(mi)
			mi.visible = false
			continue
		var surfaces := []
		for s in count:
			surfaces.append(mi.get_surface_override_material(s))
		_saved.append([mi, mi.material_override, surfaces])
		mi.material_override = null
		for s in count:
			mi.set_surface_override_material(s, copies[s])
		_mats.append_array(copies)


## base_y: the bot's feet (world height). Points between cut_low and cut_high (0 = feet,
## 1 = top of the head, with noise) are drawn.
func set_cut(base_y: float, cut_low: float, cut_high: float) -> void:
	for m in _mats:
		m.set_shader_parameter("base_y", base_y)
		m.set_shader_parameter("cut_low", cut_low)
		m.set_shader_parameter("cut_high", cut_high)


func restore() -> void:
	for e in _saved:
		var mi: MeshInstance3D = e[0]
		if not is_instance_valid(mi):
			continue
		mi.material_override = e[1]
		for s in (e[2] as Array).size():
			mi.set_surface_override_material(s, e[2][s])
	for n in _hidden:
		if is_instance_valid(n):
			n.visible = true
	_saved.clear()
	_hidden.clear()
	_mats.clear()


func _copy(src: Material) -> ShaderMaterial:
	var b := src as BaseMaterial3D
	if src == null:
		b = StandardMaterial3D.new()
	elif b == null or b.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED \
			or b.billboard_mode != BaseMaterial3D.BILLBOARD_DISABLED:
		return null
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("albedo_color", b.albedo_color)
	if b.albedo_texture:
		m.set_shader_parameter("albedo_tex", b.albedo_texture)
		m.set_shader_parameter("use_albedo_tex", true)
	m.set_shader_parameter("roughness", b.roughness)
	if b.roughness_texture:
		m.set_shader_parameter("rough_tex", b.roughness_texture)
		m.set_shader_parameter("rough_channel", CHANNELS[b.roughness_texture_channel])
		m.set_shader_parameter("use_rough_tex", true)
	m.set_shader_parameter("metallic", b.metallic)
	if b.metallic_texture:
		m.set_shader_parameter("metal_tex", b.metallic_texture)
		m.set_shader_parameter("metal_channel", CHANNELS[b.metallic_texture_channel])
		m.set_shader_parameter("use_metal_tex", true)
	if b.emission_enabled:
		m.set_shader_parameter("emission", b.emission)
		m.set_shader_parameter("emission_energy", b.emission_energy_multiplier)
		if b.emission_texture:
			m.set_shader_parameter("emission_tex", b.emission_texture)
			m.set_shader_parameter("use_emission_tex", true)
	if b.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED:
		# Unshaded colour (e.g. the black hose): show it as a dark, rough surface.
		m.set_shader_parameter("roughness", 1.0)
	m.set_shader_parameter("uv_scale", Vector2(b.uv1_scale.x, b.uv1_scale.y))
	m.set_shader_parameter("uv_offset", Vector2(b.uv1_offset.x, b.uv1_offset.y))
	return m
