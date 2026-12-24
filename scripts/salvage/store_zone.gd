## A wrecked shop to clean up, like the depot: its junk and litter (salvage_zone.gd) and
## its lights. (No machines here: cubes go home on the truck, salvage_truck.gd.) The lights hang on by a thread while the place is
## a mess - dim and flickering - and come up as it is cleaned; when the last piece of
## trash is gone they burn steady and the HUD says so. While the bot is inside, the HUD
## shows how much is cleaned.
## A child of the shop's building instance (city.tscn), at its origin. The data below is
## in the building generator's coordinates (tools/building_gen/buildings/<store>.py:
## x, y with y towards the back; Godot z = -y) so it can be checked against the model.
class_name StoreZone
extends SalvageZone

const LAMP_COLOR := Color(1.0, 0.93, 0.8)

const STORES := {
	"fast_food": {
		"title": "BURGER BARN",
		"floor": 0.05,
		"seed": 5113,
		"inside": [-8.5, 8.5, -6.5, 6.5],
		"lamps": [[-5.7, -4.2, 2.85], [-5.7, -0.6, 2.85], [-2.1, -0.6, 2.85], [6.3, -4.2, 2.85],
				[-2.7, 4.2, 2.85], [0.9, 4.2, 2.85], [4.5, 4.2, 2.85]],
		"fill": [[0.0, -2.0, 2.4], [0.0, 4.2, 2.4]],
		"junk": [
			# Dining room.
			["chair", -3.4, -3.3, 30.0, 0.0],
			["chair", -5.2, -3.6, 200.0, 0.0],
			["chair", -0.2, -3.2, 95.0, 0.0],
			["chair", 0.8, -5.6, -40.0, 0.0],
			["rubble", 2.2, -2.2, 20.0, 0.0],
			["rubble", 5.0, -2.1, 70.0, 0.0],
			["rubble", 1.6, -3.7, -30.0, 0.0],
			["rubble", 5.3, -4.4, 10.0, 0.0],
			["rubble", 3.3, -1.5, 45.0, 0.0],
			["cardboard_box", -5.8, -5.9, 15.0, 0.0],
			["tv", -4.8, 0.2, 160.0, 0.0],
			["sleeping_bag", -6.3, -0.9, 80.0, 0.0],
			["bucket", 1.4, -1.6, 0.0, 0.0],
			["crate", 6.8, 0.0, 10.0, 0.0],
			["crate", 6.9, -0.8, -15.0, 0.48],
			# Kitchen.
			["cardboard_box", -6.8, 2.4, 25.0, 0.0],
			["cardboard_box", -6.6, 4.6, -10.0, 0.0],
			["crate", -4.0, 2.2, 5.0, 0.0],
			["bucket", 0.2, 4.9, 0.0, 0.0],
			["jerrycan", 3.5, 5.3, 40.0, 0.0],
			["cooler", 4.6, 2.4, 15.0, 0.0],
			["barrel", 2.0, 2.4, 0.0, 0.0],
			["chair", -0.2, 2.6, 120.0, 0.0],
			["cardboard_box", 5.0, 4.6, 30.0, 0.0],
			["suitcase", -2.4, 5.4, 60.0, 0.0],
		],
		"litter": [[-3.0, -3.5, 2.5, 16], [-6.3, -3.5, 1.2, 6], [0.0, -5.5, 1.5, 8], [3.6, -3.3, 2.6, 10],
				[0.0, 4.5, 3.0, 14], [7.0, 0.0, 1.2, 6]],
		"keep_clear": [
			[-8.7, -7.1, -6.4, -0.1], [-5.5, 4.3, 0.6, 1.4], [7.9, 8.7, -1.5, 1.5], [-1.3, 5.3, 5.8, 6.7],
			[-3.3, -1.1, 3.0, 4.0], [5.4, 8.7, 3.5, 6.7], [-8.7, -8.0, 1.6, 5.6], [2.6, 4.6, -4.3, -2.3],
			[5.8, 7.4, -6.7, -3.9], [-7.5, -6.3, -6.7, -6.0], [-4.65, -3.75, -5.05, -4.15],
			[-4.65, -3.75, -2.55, -1.65], [-1.35, -0.45, -2.55, -1.65],
		],
	},
	"auto_repair": {
		"title": "GEAR & GASKET AUTO",
		"floor": 0.05,
		"seed": 7741,
		"inside": [-12.5, 12.5, -6.5, 6.5],
		"lamps": [[-8.5, -4.0, 4.05], [-2.5, -1.0, 4.05], [3.0, -4.0, 4.05], [-2.5, 4.2, 4.05],
				[8.7, -4.2, 2.65], [8.7, 1.8, 2.65]],
		"fill": [[-3.0, 0.0, 4.0], [9.5, -1.0, 2.3]],
		"junk": [
			# Shop.
			["tire", -11.0, -0.5, 0.0, 0.0],
			["tire", -11.05, -0.48, 20.0, 0.21],
			["tire", -4.0, -2.6, 0.0, 0.0],
			["barrel", -11.8, 1.2, 0.0, 0.0],
			["barrel", -11.1, 1.7, 0.0, 0.0],
			["jerrycan", -6.8, 4.6, 30.0, 0.0],
			["jerrycan", 0.8, 5.4, 110.0, 0.0],
			["crate", -2.6, 5.3, 10.0, 0.0],
			["cardboard_box", 2.0, 4.6, -20.0, 0.0],
			["car_door", -5.0, -1.0, 80.0, 0.0],
			["car_door", 0.0, 0.8, -25.0, 0.0],
			["rubble", -8.6, 4.4, 30.0, 0.0],
			["rubble", -9.0, 2.9, -10.0, 0.0],
			["rubble", -7.8, 5.6, 60.0, 0.0],
			["rubble", -11.6, 2.6, 0.0, 0.0],
			["bucket", -3.3, 1.2, 0.0, 0.0],
			["chair", 0.6, 3.8, 200.0, 0.0],
			["tire", 2.2, 2.6, 0.0, 0.0],
			["barrel", 5.6, 3.0, 0.0, 0.0],
			["cardboard_box", 5.4, 1.4, 10.0, 0.0],
			# Office.
			["chair", 8.2, -1.5, 30.0, 0.0],
			["chair", 11.0, -4.6, 180.0, 0.0],
			["cardboard_box", 8.8, 4.6, 40.0, 0.0],
			["tv", 7.4, 5.8, 160.0, 0.0],
			["crate", 10.0, 5.8, 0.0, 0.0],
			["rubble", 10.6, 2.6, 25.0, 0.0],
			["suitcase", 12.0, -1.4, 80.0, 0.0],
		],
		"litter": [[-2.5, -4.5, 2.0, 10], [-8.0, -1.0, 2.0, 10], [-1.5, 5.2, 2.4, 12], [-9.8, 3.0, 2.0, 8],
				[0.0, 0.0, 5.0, 14], [8.8, -4.8, 1.6, 8], [9.5, 4.0, 2.4, 10]],
		"keep_clear": [
			[-12.7, -12.0, -6.5, -2.5], [-9.9, -9.3, -1.4, -0.6], [-6.7, -6.1, -1.4, -0.6], [1.1, 1.7, -1.0, -0.2],
			[4.3, 4.9, -1.0, -0.2], [-12.0, -9.2, 3.4, 6.1], [-1.7, -0.7, 1.7, 3.4], [-6.6, 3.6, 5.9, 6.7],
			[3.9, 5.3, 4.3, 5.9], [5.0, 5.8, -6.0, -5.2], [-5.8, -4.2, 3.2, 6.0], [6.1, 6.5, -6.7, 6.7],
			[6.4, 10.3, -3.4, -2.6], [7.9, 9.9, 0.9, 1.9], [10.8, 12.4, 0.2, 1.4], [6.4, 7.3, -6.6, -5.4],
			[10.6, 12.2, 2.8, 4.4],
		],
	},
}

@export var store := "fast_food"

var title := ""
var _lights: Array[OmniLight3D] = []
var _lamp_mat: StandardMaterial3D
var _progress := 0.0
var _shown := 0.0
var _t := 0.0
var _flicker := 1.0
var _flicker_time := 0.0
var _hud_on := false


func _ready() -> void:
	var d: Dictionary = STORES[store]
	title = d["title"]
	zone_name = store
	id_prefix = store + "_"
	floor_y = d["floor"]
	litter_seed = d["seed"]
	for e in d["junk"]:
		junk.append([e[0], e[1], -e[2], e[3], e[4]])
	for c in d["litter"]:
		litter_clusters.append([c[0], -c[1], c[2], c[3]])
	for k in d["keep_clear"]:
		keep_clear.append([k[0], k[1], -k[3], -k[2]])
	var i: Array = d["inside"]
	inside = [i[0], i[1], -i[3], -i[2]]
	super._ready()

	_build_lights(d)
	Salvage.changed.connect(_update_progress)
	_update_progress()
	_shown = _progress


func _build_lights(d: Dictionary) -> void:
	for p in d["lamps"]:
		var l := OmniLight3D.new()
		l.position = Vector3(p[0], p[2], -p[1])
		l.light_color = LAMP_COLOR
		l.omni_range = 7.0
		l.omni_attenuation = 1.2
		l.shadow_enabled = false
		add_child(l)
		_lights.append(l)
	# Soft fill so the corners are not pitch black even before the lights come back.
	for p in d["fill"]:
		var f := OmniLight3D.new()
		f.position = Vector3(p[0], p[2], -p[1])
		f.light_color = Color(0.75, 0.8, 0.9)
		f.light_energy = 0.35
		f.omni_range = 11.0
		f.light_specular = 0.0
		add_child(f)
	var lamps := get_parent().find_child("Lamps", true, false) as MeshInstance3D
	if lamps:
		_lamp_mat = StandardMaterial3D.new()
		_lamp_mat.albedo_color = Color(0.85, 0.85, 0.8)
		_lamp_mat.emission_enabled = true
		_lamp_mat.emission = LAMP_COLOR
		lamps.material_override = _lamp_mat


func _update_progress() -> void:
	var p := Salvage.zone_progress(zone_name)
	if p < 0.0:
		return
	if p >= 1.0 and _progress < 1.0 and is_inside_tree() and _hud_on:
		_toast("%s CLEANED UP - THE LIGHTS ARE BACK" % title)
	_progress = p


func _process(delta: float) -> void:
	_t += delta
	_shown = move_toward(_shown, _progress, delta * 0.5)
	# Broken ballasts: random dropouts, fewer the cleaner it gets; none once it is done.
	_flicker_time -= delta
	if _flicker_time <= 0.0:
		var calm := _shown >= 1.0
		_flicker = 1.0 if calm or randf() > 0.25 * (1.0 - _shown) + 0.05 else randf_range(0.05, 0.5)
		_flicker_time = randf_range(0.04, 0.12) if _flicker < 1.0 else randf_range(0.3, 2.5)
	var level := lerpf(0.25, 1.0, _shown) * _flicker
	for l in _lights:
		l.light_energy = 1.6 * level
	if _lamp_mat:
		_lamp_mat.emission_energy_multiplier = 0.3 + 2.7 * level
	_update_hud()


func _update_hud() -> void:
	var player := get_tree().get_first_node_in_group("player") as Node3D
	var hud := get_tree().get_first_node_in_group("hud")
	if player == null or hud == null:
		return
	var p := to_local(player.global_position)
	var inside_now: bool = p.x > inside[0] - 0.3 and p.x < inside[1] + 0.3 and p.z > inside[2] - 0.3 \
			and p.z < inside[3] + 0.3 and p.y > -1.0 and p.y < 5.0
	if inside_now:
		hud.set_zone(self, "%s   %d%% CLEANED" % [title, roundi(100.0 * _progress)])
		_hud_on = true
	elif _hud_on:
		hud.set_zone(self, "")
		_hud_on = false


func _toast(text: String) -> void:
	var hud := get_tree().get_first_node_in_group("hud")
	if hud:
		hud.toast(text, 6.0)
