## The screen on the depot's charging bay, which is also where upgrades are bought. Draws a
## small terminal UI into a SubViewport and shows it on a glowing panel facing +X (this
## node's position is the screen centre, on the bezel in
## tools/building_gen/buildings/home_base_1.py): the unit's status on the left, the
## upgrade catalogue and the salvage credits to spend on it on the right. Until there are
## upgrades to sell, the catalogue slots are empty.
##
## Rows without data yet show "--": call set_stat(key, text) with one of the keys in
## STATS to fill a row in. Cargo and zone come from the Salvage autoload.
extends Node3D

const STATS := [
	["battery", "BATTERY"],
	["integrity", "CHASSIS INTEGRITY"],
	["cargo", "CARGO HOLD"],
	["zone", "ZONE CLEARED"],
	["days", "DAYS IN SERVICE"],
]
const GREEN := Color(0.45, 1.0, 0.6)
const DIM := Color(0.25, 0.6, 0.38)
const AMBER := Color(1.0, 0.72, 0.2)
const CYAN := Color(0.4, 0.9, 1.0)
const CYAN_DIM := Color(0.2, 0.5, 0.6)
const SLOTS := 3

@export var screen_size := Vector2(1.6, 0.92)     # metres
@export var resolution := Vector2i(800, 460)

var _values := {}
var _bar: Array[ColorRect] = []
var _status: Label
var _clock: Label
var _credits: Label
var _catalogue: Label
var _shown := 0.0
var _t := 0.0


func _ready() -> void:
	var vp := SubViewport.new()
	vp.size = resolution
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.transparent_bg = false
	add_child(vp)
	_build_ui(vp)

	var screen := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = screen_size
	screen.mesh = quad
	screen.rotation.y = PI / 2                     # face +X, into the room
	var m := StandardMaterial3D.new()
	m.albedo_color = Color.BLACK
	m.emission_enabled = true
	m.emission_texture = vp.get_texture()
	m.emission_energy_multiplier = 1.6
	m.roughness = 0.45
	m.metallic_specular = 0.3
	screen.material_override = m
	add_child(screen)

	var glow := OmniLight3D.new()
	glow.position = Vector3(0.9, -0.4, 0)
	glow.light_color = GREEN
	glow.light_energy = 0.6
	glow.omni_range = 2.6
	add_child(glow)
	Salvage.changed.connect(_salvage_stats)
	_salvage_stats.call_deferred()


func _salvage_stats() -> void:
	set_stat("cargo", "%d / %d" % [Salvage.pack, Salvage.PACK_CAPACITY] if Salvage.has_vacuum else "NO PACK")
	var p := Salvage.zone_progress("home")
	if p >= 0.0:
		set_stat("zone", "%d %%" % roundi(100.0 * p))


func set_stat(key: String, text: String) -> void:
	if _values.has(key):
		(_values[key] as Label).text = text


func _process(delta: float) -> void:
	_t += delta
	# Charging animation: segments fill one by one, then start over.
	var lit := int(_t * 3.0) % (_bar.size() + 3)
	for i in _bar.size():
		_bar[i].color = GREEN if i < lit else Color(0.08, 0.2, 0.12)
	_status.modulate.a = 0.55 + 0.45 * absf(sin(_t * 2.2))
	_catalogue.modulate.a = 0.5 + 0.5 * absf(sin(_t * 1.8))
	_shown = move_toward(_shown, Salvage.money, maxf(1.0, absf(Salvage.money - _shown) * 4.0) * delta)
	_credits.text = "$ %d" % roundi(_shown)
	_clock.text = "%s" % ("_" if int(_t * 2.0) % 2 == 0 else " ")


func _build_ui(vp: SubViewport) -> void:
	var bg := ColorRect.new()
	bg.color = Color(0.02, 0.05, 0.04)
	bg.size = Vector2(resolution)
	vp.add_child(bg)

	var col := VBoxContainer.new()
	col.position = Vector2(30, 20)
	col.size = Vector2(resolution.x - 60, resolution.y - 40)
	col.add_theme_constant_override("separation", 6)
	vp.add_child(col)

	var head := HBoxContainer.new()
	col.add_child(head)
	head.add_child(_label("SALVAGE UNIT 07  //  CHARGING BAY", 28, GREEN, true))
	_clock = _label("_", 28, GREEN)
	head.add_child(_clock)
	col.add_child(_rule(DIM))

	# Two columns: unit status | upgrades.
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 18)
	cols.size_flags_vertical = Control.SIZE_EXPAND_FILL
	col.add_child(cols)
	var left := VBoxContainer.new()
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left.add_theme_constant_override("separation", 4)
	cols.add_child(left)
	left.add_child(_label("UNIT STATUS", 22, GREEN))
	for row in STATS:
		var h := HBoxContainer.new()
		left.add_child(h)
		h.add_child(_label(row[1], 19, DIM, true))
		var v := _label("--", 19, GREEN)
		v.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		h.add_child(v)
		_values[row[0]] = v
	var split := ColorRect.new()
	split.color = DIM
	split.custom_minimum_size = Vector2(2, 0)
	cols.add_child(split)
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 4)
	cols.add_child(right)
	right.add_child(_label("UPGRADES", 22, CYAN))
	var cr := HBoxContainer.new()
	right.add_child(cr)
	cr.add_child(_label("SALVAGE CREDITS", 19, CYAN_DIM, true))
	_credits = _label("$ 0", 19, AMBER)
	cr.add_child(_credits)
	right.add_child(_rule(CYAN_DIM))
	for i in SLOTS:
		var h := HBoxContainer.new()
		right.add_child(h)
		h.add_child(_label("SLOT %02d" % (i + 1), 19, CYAN_DIM, true))
		h.add_child(_label("- - - - -", 19, CYAN_DIM))
	_catalogue = _label("AWAITING CATALOGUE", 19, AMBER)
	right.add_child(_catalogue)
	_shown = Salvage.money

	col.add_child(_rule(DIM))
	var bar := HBoxContainer.new()
	bar.add_theme_constant_override("separation", 6)
	col.add_child(bar)
	for i in 16:
		var seg := ColorRect.new()
		seg.custom_minimum_size = Vector2(36, 20)
		bar.add_child(seg)
		_bar.append(seg)
	_status = _label("DOCKED  -  CHARGING", 22, AMBER)
	col.add_child(_status)


func _label(text: String, size: int, color: Color, expand := false) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	if expand:
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return l


func _rule(color: Color) -> ColorRect:
	var r := ColorRect.new()
	r.color = color
	r.custom_minimum_size = Vector2(0, 2)
	return r
