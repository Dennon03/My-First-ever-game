## Spawns the salvage loop's loose objects and restores where they were left:
##   * the mess the depot's last residents left when they abandoned the planet: two
##     sleeping corners, a kitchen around a folding table, a storage pile - and litter
##     everywhere (scripts/salvage/junk_catalog.gd)
##   * any cubes saved from last time. (The trash cart is left out for now: set
##     SPAWN_CART to bring it back.)
## The litter adds up to whole backpacks (72 = 6 x 12) so none is left over.
## Positions are in this node's space (a child of the home base at its origin; the depot
## floor is at y = 1.2). Ids are the list index, so keep the order when editing: add new
## entries at the end.
extends Node3D

const FLOOR := 1.2

## [kind, x, z, yaw degrees, y above the floor (stacked items)]
const JUNK := [
	# Sleeping corner by the scrap bins.
	["mattress", -6.7, 2.3, 90.0, 0.0],
	["sleeping_bag", -5.7, 3.6, 20.0, 0.0],
	["cardboard_box", -7.6, 0.9, 10.0, 0.0],
	["suitcase", -5.4, 1.3, -30.0, 0.0],
	["bucket", -4.9, 2.6, 0.0, 0.0],
	# Kitchen around the folding table.
	["table", -3.4, -1.0, 0.0, 0.0],
	["camp_stove", -3.6, -1.0, 5.0, 0.75],
	["chair", -3.4, -0.2, 180.0, 0.0],
	["chair", -2.3, -1.7, 100.0, 0.0],
	["crate", -4.6, -1.2, 80.0, 0.0],
	["cooler", -2.9, -2.4, 15.0, 0.0],
	["jerrycan", -4.4, -2.6, 40.0, 0.0],
	["jerrycan", -4.0, -3.0, 115.0, 0.0],
	# Second sleeping corner, right of the door.
	["mattress", 5.9, 5.0, 90.0, 0.0],
	["sleeping_bag", 7.3, 4.2, 70.0, 0.0],
	["suitcase", 4.6, 4.0, 15.0, 0.0],
	["tv", 7.4, 6.2, 200.0, 0.0],
	["cardboard_box", 4.8, 6.4, -20.0, 0.0],
	["bucket", 7.6, 2.9, 0.0, 0.0],
	# Storage pile by the racking and the workbench.
	["crate", 5.0, -4.6, 5.0, 0.0],
	["crate", 5.0, -4.6, 14.0, 0.48],
	["crate", 6.0, -3.9, -10.0, 0.0],
	["cardboard_box", 4.3, -3.2, 30.0, 0.0],
	["cardboard_box", 4.7, -2.5, -15.0, 0.0],
	["tire", 6.3, 0.6, 0.0, 0.0],
	["tire", 6.35, 0.62, 20.0, 0.21],
	# Back-left corner.
	["barrel", -7.8, -6.6, 0.0, 0.0],
	["barrel", -7.1, -6.95, 0.0, 0.0],
	["cardboard_box", -6.4, -6.8, 25.0, 0.0],
	["crate", -5.6, -6.6, -8.0, 0.0],
]

## Litter: [centre x, centre z, radius, count] clusters around where people lived.
const LITTER_CLUSTERS := [
	[-6.0, 2.4, 1.9, 14], [-3.4, -1.3, 2.0, 16], [5.8, 4.9, 1.9, 14], [5.0, -3.2, 1.5, 7],
	[-6.5, -5.8, 1.4, 5], [0.0, 0.0, 6.5, 16],
]
## Keep litter off these (x0, x1, z0, z1): charging bay, machines, racking, bench, bins.
const KEEP_CLEAR := [
	[-8.7, -5.5, -3.3, 0.3], [1.1, 4.1, -7.6, -4.6], [-3.2, -0.0, -7.7, -4.9],
	[4.0, 8.7, -7.6, -6.2], [7.5, 8.7, -4.0, 2.4], [-8.7, -7.1, 3.5, 6.7],
]
const INSIDE := [-8.2, 8.2, -7.1, 7.0]
## Rough footprint radius of junk (litter is not hidden under it).
const FOOTPRINT := {"mattress": 1.0, "table": 0.75, "barrel": 0.35}

const CART_START := [0.9, 0.6, 0.0]   # x, z, yaw degrees
const SPAWN_CART := false

var _litter_total := 0


func _ready() -> void:
	add_to_group("salvage_world")
	_spawn_junk()
	_spawn_litter()
	_spawn_cart_and_cubes()
	Salvage.zone_total = JUNK.size() + _litter_total
	Salvage.changed.emit()


func _spawn_junk() -> void:
	for i in JUNK.size():
		var e: Array = JUNK[i]
		var id := "j%d" % i
		if Salvage.is_cleared(id):
			continue
		var item := JunkItem.new().setup(id, e[0])
		var saved: Dictionary = Salvage.junk_saved.get(id, {})
		if not saved.is_empty() and int(saved.get("cart", -1)) >= 0:
			if SPAWN_CART:
				item.set_meta("cart_slot", int(saved["cart"]))
			else:
				saved = {}                    # was in the cart: back to where it lay
		add_child(item)
		if not saved.is_empty() and not item.has_meta("cart_slot"):
			item.global_position = Salvage.vec(saved["p"])
			item.global_rotation = Salvage.vec(saved["r"])
		else:
			item.position = Vector3(e[1], FLOOR + float(e[4]), e[2])
			item.rotation.y = deg_to_rad(e[3])
		item.home_transform = item.global_transform
		item.sleeping = true


func _spawn_litter() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 4207
	var n := 0
	for c in LITTER_CLUSTERS:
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
			var id := "s%d" % n
			n += 1
			placed += 1
			_litter_total += 1
			if Salvage.is_cleared(id):
				continue
			var t := SmallTrash.new().setup(id, kind)
			t.position = Vector3(p.x, FLOOR, p.y)
			add_child(t)


func _litter_ok(p: Vector2) -> bool:
	if p.x < INSIDE[0] or p.x > INSIDE[1] or p.y < INSIDE[2] or p.y > INSIDE[3]:
		return false
	for k in KEEP_CLEAR:
		if p.x > k[0] and p.x < k[1] and p.y > k[2] and p.y < k[3]:
			return false
	for e in JUNK:
		var rad: float = FOOTPRINT.get(e[0], 0.3)
		if e[0] == "mattress":
			# Long along z (yaw 90): check along its length.
			if absf(p.x - e[1]) < 0.55 and absf(p.y - e[2]) < 1.05:
				return false
		elif p.distance_to(Vector2(e[1], e[2])) < rad:
			return false
	return true


func _spawn_cart_and_cubes() -> void:
	_spawn_cubes()
	if not SPAWN_CART:
		return
	var cart := TrashCart.new()
	cart.name = "TrashCart"
	add_child(cart)
	if Salvage.cart_saved.has("p"):
		cart.global_position = Salvage.vec(Salvage.cart_saved["p"])
		cart.global_rotation = Salvage.vec(Salvage.cart_saved["r"])
	else:
		cart.position = Vector3(CART_START[0], FLOOR, CART_START[1])
		cart.rotation.y = deg_to_rad(CART_START[2])
	# Junk that was in the cart goes back in, in order.
	var loaded := []
	for item in get_children():
		if item is JunkItem and item.has_meta("cart_slot"):
			loaded.append(item)
	loaded.sort_custom(func(a, b): return a.get_meta("cart_slot") < b.get_meta("cart_slot"))
	for item in loaded:
		item.remove_meta("cart_slot")
		cart.load_item(item)


func _spawn_cubes() -> void:
	for c in Salvage.cubes_saved:
		var cube := TrashCube.new().setup(str(c.get("size", "small")), int(c.get("units", 0)))
		add_child(cube)
		cube.global_position = Salvage.vec(c["p"])
		cube.global_rotation = Salvage.vec(c["r"])
		cube.sleeping = true
