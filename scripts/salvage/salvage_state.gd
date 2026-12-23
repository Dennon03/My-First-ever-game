## Autoload "Salvage": the cleanup economy, saved between sessions.
##   money    - earned by burning cubes in the incinerator
##   pack     - units of small trash in the backpack (it compacts a cube when full)
##   grinder  - units of junk waiting in the grinder (it presses a cube at GRINDER_CUBE)
##   cleared  - ids of trash that is gone for good (vacuumed or ground up)
## Where things were left lying (junk, cubes, the cart) is snapshotted from the scene
## when saving: nodes in the groups "junk", "trash_cube" and "trash_cart".
## Saved to user://salvage.json.
extends Node

signal changed
signal money_earned(amount: int)

const SAVE_PATH := "user://salvage.json"
const PACK_CAPACITY := 12
const GRINDER_CUBE := 10

var money := 0
var pack := 0
var grinder := 0
var cleared := {}
## Snapshot read at load: id -> {"p": [x,y,z], "r": [x,y,z], "cart": index or -1}
var junk_saved := {}
var cubes_saved: Array = []      # [{"size", "units", "p", "r"}]
var cart_saved := {}             # {"p", "r"}
## How many pieces of trash the current area started with (set by salvage_world.gd).
var zone_total := 0

var _dirty := false
var _save_timer := 0.0


func _ready() -> void:
	_load()
	get_tree().auto_accept_quit = false


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		save()
		get_tree().quit()


func _process(delta: float) -> void:
	if _dirty:
		_save_timer -= delta
		if _save_timer <= 0.0:
			save()


func is_cleared(id: String) -> bool:
	return cleared.has(id)


func clear(id: String) -> void:
	cleared[id] = true
	_changed()


func add_pack(units: int) -> void:
	pack = mini(pack + units, PACK_CAPACITY)
	_changed()


func empty_pack() -> int:
	var u := pack
	pack = 0
	_changed()
	return u


func add_grinder(units: int) -> void:
	grinder += units
	_changed()


func take_grinder(units: int) -> int:
	var u := mini(units, grinder)
	grinder -= u
	_changed()
	return u


func earn(amount: int) -> void:
	money += amount
	money_earned.emit(amount)
	_changed()


## Wipes everything (debug: F9 in game), then the scene reloads.
func reset() -> void:
	money = 0
	pack = 0
	grinder = 0
	cleared.clear()
	junk_saved.clear()
	cubes_saved.clear()
	cart_saved.clear()
	_dirty = false
	if FileAccess.file_exists(SAVE_PATH):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE_PATH))
	changed.emit()


func _changed() -> void:
	_dirty = true
	_save_timer = 1.0
	changed.emit()


static func _v(v: Vector3) -> Array:
	return [snappedf(v.x, 0.001), snappedf(v.y, 0.001), snappedf(v.z, 0.001)]


func save() -> void:
	_dirty = false
	var tree := get_tree()
	var junk := {}
	for n in tree.get_nodes_in_group("junk"):
		if n.is_queued_for_deletion() or n.consumed:
			continue
		var t: Transform3D = n.home_transform if n.is_held() else n.global_transform
		junk[n.id] = {"p": _v(t.origin), "r": _v(t.basis.get_euler()), "cart": n.cart_slot}
	var cubes := []
	for c in tree.get_nodes_in_group("trash_cube"):
		if c.is_queued_for_deletion() or c.consumed:
			continue
		cubes.append({"size": c.size, "units": c.units, "p": _v(c.global_position), "r": _v(c.global_rotation)})
	var cart := {}
	var cart_node := tree.get_first_node_in_group("trash_cart") as Node3D
	if cart_node:
		cart = {"p": _v(cart_node.global_position), "r": _v(cart_node.global_rotation)}
	# Keep what was loaded if the scene with those things is not running.
	if tree.get_nodes_in_group("salvage_world").is_empty():
		junk = junk_saved
		cubes = cubes_saved
		cart = cart_saved
	else:
		junk_saved = junk
		cubes_saved = cubes
		cart_saved = cart
	var d := {"money": money, "pack": pack, "grinder": grinder, "cleared": cleared.keys(),
			"junk": junk, "cubes": cubes, "cart": cart}
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(d, " "))


func _load() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var d = JSON.parse_string(FileAccess.get_file_as_string(SAVE_PATH))
	if not d is Dictionary:
		return
	money = int(d.get("money", 0))
	pack = clampi(int(d.get("pack", 0)), 0, PACK_CAPACITY)
	grinder = maxi(int(d.get("grinder", 0)), 0)
	for id in d.get("cleared", []):
		cleared[str(id)] = true
	junk_saved = d.get("junk", {})
	cubes_saved = d.get("cubes", [])
	cart_saved = d.get("cart", {})


static func vec(a) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2])) if a is Array and a.size() == 3 else Vector3.ZERO
