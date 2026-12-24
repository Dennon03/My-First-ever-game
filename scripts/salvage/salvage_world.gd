## Spawns the salvage loop's loose objects and restores where they were left:
##   * the mess the depot's last residents left when they abandoned the planet: two
##     sleeping corners, a kitchen around a folding table, a storage pile - and litter
##     everywhere (scripts/salvage/junk_catalog.gd)
##   * any cubes saved from last time. (The trash cart is left out for now: set
##     SPAWN_CART to bring it back.)
## The litter adds up to whole backpacks (72 = 6 x 12) so none is left over.
## Positions are in this node's space (a child of the home base at its origin; the depot
## floor is at y = 1.2). Ids are the list index, so keep the order when editing: add new
## entries at the end. The spawning itself is in salvage_zone.gd.
extends SalvageZone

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
## Keep litter off these (x0, x1, z0, z1): charging bay, machines, the back-right and
## left-wall corners, workbench and upgrade terminal. (Changing them moves the litter.)
const KEEP_CLEAR := [
	[-8.7, -5.5, -3.3, 0.3], [1.1, 4.1, -7.6, -4.6], [-3.2, -0.0, -7.7, -4.9],
	[4.0, 8.7, -7.6, -6.2], [7.5, 8.7, -4.0, 2.4], [-8.7, -7.1, 3.5, 6.7],
]
const INSIDE := [-8.2, 8.2, -7.1, 7.0]
const CART_START := [0.9, 0.6, 0.0]   # x, z, yaw degrees
const SPAWN_CART := false


func _init() -> void:
	zone_name = "home"
	id_prefix = ""
	floor_y = FLOOR
	junk = JUNK
	litter_clusters = LITTER_CLUSTERS
	keep_clear = KEEP_CLEAR
	inside = INSIDE
	litter_seed = 4207


func _ready() -> void:
	add_to_group("salvage_world")
	super._ready()
	_spawn_cart_and_cubes()


func _adjust_saved(item: JunkItem, saved: Dictionary) -> Dictionary:
	if not saved.is_empty() and int(saved.get("cart", -1)) >= 0:
		if SPAWN_CART:
			item.set_meta("cart_slot", int(saved["cart"]))
		else:
			return {}                    # was in the cart: back to where it lay
	return saved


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
