## Autoload "Salvage": the cleanup economy, saved between sessions.
##   money    - earned by burning cubes in the incinerator
##   pack     - units of small trash in the backpack (it compacts a cube when full)
##   grinder  - units of junk waiting in the depot's grinder (it presses a cube at GRINDER_CUBE);
##              grinders - the same for the grinders out in the shops, by key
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
var has_vacuum := false        # taken off its wall mount (scripts/salvage/vacuum_rack.gd)
var pack_mount := "depot"      # which mount it hangs on when it is not worn ("depot", "trailer")
var pack := 0
var grinder := 0
var grinders := {}
var cleared := {}
## Snapshot read at load: id -> {"p": [x,y,z], "r": [x,y,z], "cart": index or -1}
var junk_saved := {}
var cubes_saved: Array = []      # [{"size", "units", "p", "r"}]
var cart_saved := {}             # {"p", "r"}
var truck_saved := {}            # {"p", "r", "load": [[size, slot, units]]}
var trailer_saved := {}          # {"p", "r", "hitched"}
## The trash ids of each area to clean up (set by its SalvageZone): zone -> Array.
var zones := {}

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


## Something saved changed that the signals do not cover (the truck moved or was loaded).
func mark_dirty() -> void:
	_changed()


func clear(id: String) -> void:
	cleared[id] = true
	_changed()


func set_vacuum(on: bool) -> void:
	has_vacuum = on
	_changed()


func add_pack(units: int) -> void:
	pack = mini(pack + units, PACK_CAPACITY)
	_changed()


func empty_pack() -> int:
	var u := pack
	pack = 0
	_changed()
	return u


func grinder_units(key := "") -> int:
	return grinder if key == "" else int(grinders.get(key, 0))


func add_grinder(units: int, key := "") -> void:
	_set_grinder(key, grinder_units(key) + units)


func take_grinder(units: int, key := "") -> int:
	var u := mini(units, grinder_units(key))
	_set_grinder(key, grinder_units(key) - u)
	return u


func _set_grinder(key: String, units: int) -> void:
	if key == "":
		grinder = units
	else:
		grinders[key] = units
	_changed()


func register_zone(zone: String, ids: Array) -> void:
	zones[zone] = ids
	changed.emit()


## 0..1: how much of an area's trash is gone for good (-1 if the area is not loaded).
func zone_progress(zone: String) -> float:
	var ids: Array = zones.get(zone, [])
	if ids.is_empty():
		return -1.0
	var n := 0
	for id in ids:
		if cleared.has(id):
			n += 1
	return float(n) / ids.size()


func earn(amount: int) -> void:
	money += amount
	money_earned.emit(amount)
	_changed()


## Wipes everything (debug: F9 in game), then the scene reloads.
func reset() -> void:
	money = 0
	has_vacuum = false
	pack_mount = "depot"
	pack = 0
	grinder = 0
	grinders.clear()
	cleared.clear()
	junk_saved.clear()
	cubes_saved.clear()
	cart_saved.clear()
	truck_saved.clear()
	trailer_saved.clear()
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
		if c.is_queued_for_deletion() or c.consumed or c.cart_slot >= 0:
			continue                  # (cubes on the truck are saved with the truck)
		cubes.append({"size": c.size, "units": c.units, "p": _v(c.global_position), "r": _v(c.global_rotation)})
	var cart := {}
	var cart_node := tree.get_first_node_in_group("trash_cart") as Node3D
	if cart_node:
		cart = {"p": _v(cart_node.global_position), "r": _v(cart_node.global_rotation)}
	var truck := {}
	var truck_node := tree.get_first_node_in_group("salvage_truck")
	if truck_node:
		truck = truck_node.snapshot()
	var trailer := {}
	var trailer_node := tree.get_first_node_in_group("salvage_trailer")
	if trailer_node:
		trailer = trailer_node.snapshot()
	# Keep what was loaded if the scene with those things is not running.
	if tree.get_nodes_in_group("salvage_world").is_empty():
		junk = junk_saved
		cubes = cubes_saved
		cart = cart_saved
		truck = truck_saved
		trailer = trailer_saved
	else:
		junk_saved = junk
		cubes_saved = cubes
		cart_saved = cart
		truck_saved = truck
		trailer_saved = trailer
	var d := {"money": money, "vacuum": has_vacuum, "pack_mount": pack_mount, "pack": pack, "grinder": grinder, "grinders": grinders, "cleared": cleared.keys(),
			"junk": junk, "cubes": cubes, "cart": cart, "truck": truck, "trailer": trailer}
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
	has_vacuum = bool(d.get("vacuum", false))
	pack_mount = str(d.get("pack_mount", "depot"))
	if pack_mount == "truck":
		pack_mount = "trailer"         # the truck's mount moved onto the trailer
	pack = clampi(int(d.get("pack", 0)), 0, PACK_CAPACITY)
	grinder = maxi(int(d.get("grinder", 0)), 0)
	var g = d.get("grinders", {})
	if g is Dictionary:
		for k in g:
			grinders[str(k)] = maxi(int(g[k]), 0)
	for id in d.get("cleared", []):
		cleared[str(id)] = true
	junk_saved = d.get("junk", {})
	cubes_saved = d.get("cubes", [])
	cart_saved = d.get("cart", {})
	truck_saved = d.get("truck", {})
	trailer_saved = d.get("trailer", {})


static func vec(a) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2])) if a is Array and a.size() == 3 else Vector3.ZERO
