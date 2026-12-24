class_name HeadLamp
extends BoneAttachment3D
## The lamp on the left side of the bot's head (its housing is part of the model, see
## tools/character_gen/build_salvage_bot.py). F switches it on and off: a spotlight shining
## where the head looks, a lit lens and a soft glow around it.

## Lens centre in skeleton rest space (Godot axes: the bot looks along +Z).
const LENS := Vector3(0.114, 1.57, 0.062)
const WARM := Color(1.0, 0.94, 0.82)

var player: Node3D
var on := false

var _light: SpotLight3D
var _lens_mat: StandardMaterial3D
var _halo: MeshInstance3D


func _ready() -> void:
	bone_name = "head"
	var skel := get_parent() as Skeleton3D
	var rest := skel.get_bone_global_rest(skel.find_bone("head"))
	# A mount at the lens whose -Z points forward, out of the lamp.
	var mount := Node3D.new()
	mount.transform = rest.affine_inverse() * Transform3D(Basis(Vector3.UP, PI), LENS)
	add_child(mount)

	var lens := MeshInstance3D.new()
	var disc := CylinderMesh.new()
	disc.top_radius = 0.0135
	disc.bottom_radius = 0.0135
	disc.height = 0.002
	disc.radial_segments = 20
	lens.mesh = disc
	lens.rotation.x = PI / 2
	lens.position.z = -0.0012
	_lens_mat = StandardMaterial3D.new()
	_lens_mat.albedo_color = Color(0.05, 0.05, 0.05)
	_lens_mat.roughness = 0.1
	_lens_mat.emission = WARM
	lens.material_override = _lens_mat
	lens.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mount.add_child(lens)

	_halo = MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(0.075, 0.075)
	_halo.mesh = quad
	_halo.position.z = -0.01
	var hm := StandardMaterial3D.new()
	hm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	hm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	hm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	hm.albedo_texture = SalvageFX.soft_texture()
	hm.albedo_color = Color(WARM, 0.55)
	hm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	_halo.material_override = hm
	_halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mount.add_child(_halo)

	_light = SpotLight3D.new()
	_light.light_color = WARM
	_light.light_energy = 5.0
	_light.spot_range = 16.0
	_light.spot_angle = 22.0
	_light.spot_attenuation = 0.8
	_light.shadow_enabled = true
	_light.position.z = -0.03          # just past the lamp so its own housing does not shadow it
	mount.add_child(_light)
	_apply()


func set_on(value: bool) -> void:
	on = value
	_apply()


func _apply() -> void:
	_light.visible = on
	_halo.visible = on
	_lens_mat.emission_enabled = on
	_lens_mat.emission_energy_multiplier = 6.0


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	if event.physical_keycode != KEY_F or (player and not player.accepts_input()):
		return
	set_on(not on)
	get_viewport().set_input_as_handled()
