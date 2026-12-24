## An area full of trash to clean up: spawns its junk and litter, putting back what was
## moved last time and leaving out what is gone for good, and registers the area's ids
## with Salvage so its progress can be shown (Salvage.zone_progress(zone_name)).
## Subclasses fill in the data in _init(): the depot (salvage_world.gd) and the shops
## (store_zone.gd).
## Positions are in this node's space; floor_y is the floor height there.
class_name SalvageZone
extends Node3D

## Rough footprint radius of junk (litter is not put under it).
const FOOTPRINT := {"mattress": 1.0, "table": 0.75, "barrel": 0.35, "car_door": 0.65, "rubble": 0.4}

var zone_name := "home"
## Prepended to the ids ("" for the depot: j0, j1 ... s0, s1 ...). Ids are list indexes:
## keep the order of the lists when editing, add new entries at the end.
var id_prefix := ""
var floor_y := 0.0
## [kind, x, z, yaw degrees, y above the floor (stacked items)]
var junk: Array = []
## Litter: [centre x, centre z, radius, count] clusters.
var litter_clusters: Array = []
## Keep litter off these (x0, x1, z0, z1). (Changing them moves the litter.)
var keep_clear: Array = []
## The floor litter may land on (x0, x1, z0, z1).
var inside: Array = []
var litter_seed := 4207

var _ids: Array = []


func _ready() -> void:
	_spawn_junk()
	_spawn_litter()
	Salvage.register_zone(zone_name, _ids)


func _spawn_junk() -> void:
	for i in junk.size():
		var e: Array = junk[i]
		var id := "%sj%d" % [id_prefix, i]
		_ids.append(id)
		if Salvage.is_cleared(id):
			continue
		var item := JunkItem.new().setup(id, e[0])
		var saved: Dictionary = Salvage.junk_saved.get(id, {})
		saved = _adjust_saved(item, saved)
		add_child(item)
		if not saved.is_empty() and not item.has_meta("cart_slot"):
			item.global_position = Salvage.vec(saved["p"])
			item.global_rotation = Salvage.vec(saved["r"])
		else:
			item.position = Vector3(e[1], floor_y + float(e[4]), e[2])
			item.rotation.y = deg_to_rad(e[3])
		item.home_transform = item.global_transform
		item.sleeping = true


## Where an item was saved, before it is placed (the depot handles junk left in the cart).
func _adjust_saved(_item: JunkItem, saved: Dictionary) -> Dictionary:
	if not saved.is_empty() and int(saved.get("cart", -1)) >= 0:
		return {}
	return saved


func _spawn_litter() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = litter_seed
	var n := 0
	for c in litter_clusters:
		var placed := 0
		var tries := 0
		while placed < int(c[3]) and tries < 400:
			tries += 1
			var a := r.randf() * TAU
			var d := sqrt(r.randf()) * float(c[2])
			var p := Vector2(c[0] + cos(a) * d, c[1] + sin(a) * d)
			var kind: String = JunkCatalog.SMALL[r.randi() % JunkCatalog.SMALL.size()]
			if not _litter_ok(p):
				continue
			var id := "%ss%d" % [id_prefix, n]
			n += 1
			placed += 1
			_ids.append(id)
			if Salvage.is_cleared(id):
				continue
			var t := SmallTrash.new().setup(id, kind)
			t.position = Vector3(p.x, floor_y, p.y)
			add_child(t)


func _litter_ok(p: Vector2) -> bool:
	if p.x < inside[0] or p.x > inside[1] or p.y < inside[2] or p.y > inside[3]:
		return false
	for k in keep_clear:
		if p.x > k[0] and p.x < k[1] and p.y > k[2] and p.y < k[3]:
			return false
	for e in junk:
		var rad: float = FOOTPRINT.get(e[0], 0.3)
		if e[0] == "mattress":
			# Long along z (yaw 90): check along its length.
			if absf(p.x - e[1]) < 0.55 and absf(p.y - e[2]) < 1.05:
				return false
		elif p.distance_to(Vector2(e[1], e[2])) < rad:
			return false
	return true
