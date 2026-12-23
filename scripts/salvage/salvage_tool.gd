## The bot's salvage kit (a child of the Player): backpack vacuum and carrying.
##   Hold F (or the left mouse button while the mouse is captured): raise the wand and
##       vacuum up litter in front of the bot. Full backpack = it compacts a small cube and drops it behind.
##   C: compact whatever is in the backpack now.
##   E: (scripts/player_interact.gd) pick up junk or a cube, feed the grinder or the
##       incinerator.
##   Q: set down what you carry (on the floor, or on a table in front).
## Carrying: the item rides on an anchor that moves with the body (in front of the chest,
## or over the head for bulky junk such as beds and tables, turned lengthwise), and arm IK
## (TwoBoneIK3D) puts the hands on its sides - or under it, overhead - whatever its size.
## Picking up plays a body clip by height: Pickup (crouch, item near the floor), PickupMid
## (lean, item at table height) or PickupOverhead; the item follows a path keyed to the
## clip's progress, and setting down plays the same clip backwards
## (clips: tools/character_gen/build_salvage_bot.py).
## The vacuum wand rides in the right hand on its own arm IK, joined to the backpack by a
## hose (scripts/salvage/vacuum_wand.gd); it is clipped to the pack while carrying.
## (The cart, scripts/salvage/cart.gd, is not in the world for now; its code stays.)
class_name SalvageTool
extends Node

const VACUUM_RANGE := 3.4
const VACUUM_COS := 0.72           # half-angle of the suction cone (about 44 degrees)
const SUCK_TIME := 0.32
const MAX_IN_FLIGHT := 5
const COMPACT_TIME := 1.4
## Fraction of each one-shot clip where the hands close on the item.
const GRAB := {"Pickup": 0.45, "PickupMid": 0.45, "PickupOverhead": 0.33}
const PALM := 0.08                 # wrist to the middle of the grip
const BODY_FRONT := 0.2            # chest front, metres ahead of the bot's centre
const OVERHEAD_Y := 1.98           # underside of an item held overhead
const MID_HEIGHT := 0.5            # item centre above the feet from which no crouch is needed
## Vacuum wand in the right hand (bot model space: x = left, z = forward): where the hand
## holds it at rest and while vacuuming, and how far ahead it aims at the floor.
const WAND_REST := Vector3(-0.27, 0.86, 0.26)
const WAND_AIM := Vector3(-0.19, 0.98, 0.42)
const WAND_REST_PITCH := 0.9       # radians below horizontal while just holding it
const WAND_AIM_AHEAD := 1.5

var held: Carryable = null
var cart: TrashCart = null
var compacting := false
var busy := false                  # a pickup / set-down animation is playing
var overhead := false

var _in_flight := 0
var _hold: Node3D                  # the held item hangs off this (its centre on the origin)
var _ground := Transform3D.IDENTITY  # where the item lay / will be set down (its centre)
var _yaw_off := 0.0                # item turned on the anchor (long things go lengthwise)
var _clip := ""
var _skel: Skeleton3D
var _spine := -1
var _ik: TwoBoneIK3D
var _ik_w := 0.0
var _targets: Array[Marker3D] = []
var _poles: Array[Marker3D] = []
var _backpack: Backpack
var _vacuum_on := false
var _wand: VacuumWand
var _wand_ik: TwoBoneIK3D
var _wand_grip: Marker3D
var _wand_elbow: Marker3D
var _wand_w := 1.0                 # 1 = wand in the hand, 0 = clipped to the pack
var _aim := 0.0                    # 1 = raised and aiming (vacuuming)

@onready var _player: CharacterBody3D = get_parent()


static func find(n: Node) -> SalvageTool:
	return n.get_tree().get_first_node_in_group("salvage_tool") as SalvageTool


func _ready() -> void:
	add_to_group("salvage_tool")
	var model: Node3D = _player.get_node("Model")
	_hold = _marker("HoldPoint")
	for s in model.find_children("*", "Skeleton3D", true, false):
		_skel = s
	if _skel == null:
		return
	_spine = _skel.find_bone("spine")
	_skel.skeleton_updated.connect(_place_item)
	var att := BoneAttachment3D.new()
	att.bone_name = "spine"
	_skel.add_child(att)
	_backpack = Backpack.new()
	att.add_child(_backpack)
	# Arm IK: hand tips to the grip markers, elbows toward the pole markers.
	_ik = TwoBoneIK3D.new()
	_ik.name = "ArmIK"
	_skel.add_child(_ik)
	_ik.setting_count = 2
	for i in 2:
		var side: String = ["L", "R"][i]
		_targets.append(_marker("Grip" + side))
		_poles.append(_marker("Elbow" + side))
		_ik.set_root_bone_name(i, "upper_arm_" + side)
		_ik.set_middle_bone_name(i, "forearm_" + side)
		_ik.set_end_bone_name(i, "hand_" + side)
		_ik.set_extend_end_bone(i, true)
		_ik.set_end_bone_length(i, PALM)
		_ik.set_target_node(i, _ik.get_path_to(_targets[i]))
		_ik.set_pole_node(i, _ik.get_path_to(_poles[i]))
	_ik.influence = 0.0
	# Right arm holding the vacuum wand (after ArmIK, which takes over while carrying).
	_wand_grip = _marker("WandGrip")
	_wand_elbow = _marker("WandElbow")
	_wand_ik = TwoBoneIK3D.new()
	_wand_ik.name = "WandIK"
	_skel.add_child(_wand_ik)
	_wand_ik.setting_count = 1
	_wand_ik.set_root_bone_name(0, "upper_arm_R")
	_wand_ik.set_middle_bone_name(0, "forearm_R")
	_wand_ik.set_end_bone_name(0, "hand_R")
	_wand_ik.set_extend_end_bone(0, true)
	_wand_ik.set_end_bone_length(0, PALM)
	_wand_ik.set_target_node(0, _wand_ik.get_path_to(_wand_grip))
	_wand_ik.set_pole_node(0, _wand_ik.get_path_to(_wand_elbow))
	_wand = VacuumWand.new()
	add_child(_wand)
	_skel.skeleton_updated.connect(_place_wand)
	Salvage.changed.connect(_refresh)
	_refresh.call_deferred()


func _marker(n: String) -> Marker3D:
	var m := Marker3D.new()
	m.name = n
	m.top_level = true
	add_child(m)
	return m


func hands_free() -> bool:
	return held == null and cart == null and not busy


func world() -> Node:
	var w := get_tree().get_first_node_in_group("salvage_world")
	return w if w else get_tree().current_scene


# ------------------------------------------------------------------ carrying

func _model() -> Node3D:
	return _player.get_node("Model")


## How far the body has bobbed / crouched from its rest pose (world offset of the spine).
func _bob() -> Vector3:
	if _skel == null or _spine < 0:
		return Vector3.ZERO
	var d := _skel.get_bone_global_pose(_spine).origin - _skel.get_bone_global_rest(_spine).origin
	return _skel.global_transform.basis * d


func _yaw_basis() -> Basis:
	var f: Vector3 = _player.facing()
	return Basis(Vector3.UP, atan2(f.x, f.z) + _yaw_off)


## Half size of the item seen from the bot: x across, y up, z ahead.
func _extent(t: Transform3D, item: Carryable) -> Vector3:
	var m := _model().global_basis
	var b := t.basis
	var e := Vector3.ZERO
	for k in 3:
		var axis: Vector3 = [m.x, Vector3.UP, m.z][k].normalized()
		e[k] = absf(axis.dot(b.x.normalized())) * item.half.x + absf(axis.dot(b.y.normalized())) * item.half.y \
				+ absf(axis.dot(b.z.normalized())) * item.half.z
	return e


## The item's centre carried in front of the chest.
func _chest(item: Carryable) -> Transform3D:
	var b := _yaw_basis()
	var e := _extent(Transform3D(b, Vector3.ZERO), item)
	var fwd: Vector3 = _player.facing()
	var y := clampf(0.5 + e.y, 1.02, 1.2)
	var p: Vector3 = _player.global_position + Vector3.UP * y + fwd * (BODY_FRONT + e.z + 0.04) + _bob()
	return Transform3D(b, p)


## The item's centre held over the head, resting on the hands.
func _over(item: Carryable) -> Transform3D:
	var b := _yaw_basis()
	var e := _extent(Transform3D(b, Vector3.ZERO), item)
	var p: Vector3 = _player.global_position + Vector3.UP * (OVERHEAD_Y + e.y) + _player.facing() * 0.03 + _bob()
	return Transform3D(b, p)


static func _ease(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return x * x * (3.0 - 2.0 * x)


## Where the item is at clip progress ph (0..1), between where it lies and the anchor.
## Returns [transform, overhead weight] (0 = hands on the sides, 1 = hands under it).
func _path(item: Carryable, ph: float) -> Array:
	var g: float = GRAB[_clip]
	if _clip == "PickupOverhead":
		if ph <= g:
			return [_ground, 0.0]
		if ph < 0.62:
			return [_ground.interpolate_with(_chest(item), _ease((ph - g) / (0.62 - g))), 0.0]
		var k := _ease((ph - 0.62) / 0.3)
		return [_chest(item).interpolate_with(_over(item), k), k]
	if ph <= g:
		return [_ground, 0.0]
	return [_ground.interpolate_with(_chest(item), _ease((ph - g) / (1.0 - g))), 0.0]


## After each animation update: move the held item and aim the hands at it.
func _place_item() -> void:
	if held == null or not is_instance_valid(held):
		return
	var t: Transform3D
	var up := 1.0 if overhead else 0.0
	if busy and _clip != "":
		var r := _path(held, _player.anim_phase())
		t = r[0]
		up = r[1]
	else:
		t = _over(held) if overhead else _chest(held)
	t.basis = t.basis.orthonormalized()
	_hold.global_transform = t
	_aim_hands(t, up)


func _aim_hands(t: Transform3D, up: float) -> void:
	var m := _model().global_basis
	var left := m.x.normalized()
	var fwd := m.z.normalized()
	var e := _extent(t, held)
	var lat := minf(e.x + 0.015, 0.5)
	var grip_depth := -e.z + minf(e.z, 0.17)              # near part of the sides
	for i in 2:
		var s := 1.0 if i == 0 else -1.0
		var side := t.origin + left * s * lat + fwd * grip_depth
		var under := t.origin + Vector3.DOWN * (e.y + 0.01) + left * s * minf(lat, 0.26)
		_targets[i].global_position = side.lerp(under, up)
		var pole_side := _player.global_position + Vector3.UP * 0.9 + left * s * 0.7 - fwd * 0.35
		var pole_up := _player.global_position + Vector3.UP * 1.6 + left * s * 0.9
		_poles[i].global_position = pole_side.lerp(pole_up, up)


func _process(delta: float) -> void:
	# Hands on the item: fade in while reaching for it, out once it has been let go.
	var want := 0.0
	if held:
		want = 1.0
		if busy and _clip != "":
			var g: float = GRAB[_clip]
			want = _ease((_player.anim_phase() - 0.1) / (g - 0.1))
	_ik_w = move_toward(_ik_w, want, delta * 6.0) if want < _ik_w or not busy else want
	if _ik:
		_ik.influence = _ik_w
		_ik.active = _ik_w > 0.001
	# Wand: in the right hand when the hands are free, raised and aimed while vacuuming.
	_wand_w = move_toward(_wand_w, 1.0 if hands_free() else 0.0, delta * 5.0)
	_aim = move_toward(_aim, 1.0 if _vacuum_on else 0.0, delta * 5.0)
	if _wand_ik:
		var m := _model().global_transform
		var a := _ease(_aim)
		_wand_grip.global_position = m * WAND_REST.lerp(WAND_AIM, a) + _bob()
		_wand_elbow.global_position = m * Vector3(-0.75, 1.0, -0.35)
		_wand_ik.influence = _ease(_wand_w)
		_wand_ik.active = _wand_w > 0.001


## After each animation update: the wand in the hand (or on the pack) and the hose to it.
func _place_wand() -> void:
	if _wand == null or _backpack == null:
		return
	var m := _model().global_basis
	var fwd := m.z.normalized()
	var left := m.x.normalized()
	var hand := _skel.global_transform * _skel.get_bone_global_pose(_skel.find_bone("hand_R"))
	var tip := hand.origin + hand.basis.y.normalized() * PALM
	var rest := (fwd * cos(WAND_REST_PITCH) + Vector3.DOWN * sin(WAND_REST_PITCH) + left * 0.12).normalized()
	var floor_pt: Vector3 = _player.global_position + fwd * WAND_AIM_AHEAD + Vector3.UP * 0.05
	var aim := (floor_pt - tip).normalized()
	var dir := rest.slerp(aim, _ease(_aim))
	var in_hand := Transform3D(Basis.looking_at(dir, Vector3.UP, true), tip)
	var t := _backpack.dock_transform()
	if _wand_w > 0.0:
		t = t.interpolate_with(in_hand, _ease(_wand_w))
	_wand.global_transform = t.orthonormalized()
	_wand.draw_hose(_backpack.outlet_position(), _backpack.outlet_down(), -left)


## Steps toward a point over `seconds`, stopping short of anything in the way at ray_h
## above the feet (for an item on a table: just under the table top, so the bot walks up
## to the table's edge).
func _step_toward(point: Vector3, stop: float, seconds: float, ray_h := 0.45) -> void:
	var to := point - _player.global_position
	to.y = 0.0
	var dist := to.length()
	if dist < 0.05:
		return
	var dir := to / dist
	_player.face_yaw(atan2(dir.x, dir.z))
	var step := dist - stop
	var space := _player.get_world_3d().direct_space_state
	var from := _player.global_position + Vector3.UP * ray_h
	var q := PhysicsRayQueryParameters3D.create(from, from + dir * maxf(step + 0.4, 0.1))
	var ex: Array[RID] = [_player.get_rid()]
	if held:
		ex.append(held.get_rid())
	q.exclude = ex
	var hit := space.intersect_ray(q)
	# Small loose things (a box, a bucket, a cube) get nudged aside; anything bigger stops it.
	for i in 4:
		if hit.is_empty() or not (hit["collider"] is Carryable) or (hit["collider"] as Carryable).half.y > 0.25:
			break
		ex.append((hit["collider"] as CollisionObject3D).get_rid())
		q.exclude = ex
		hit = space.intersect_ray(q)
	if not hit.is_empty():
		var h: Vector3 = hit["position"] - from
		h.y = 0.0
		step = minf(step, h.length() - 0.34)
	if step > 0.02:
		var tw := _player.create_tween()
		tw.tween_property(_player, "global_position", _player.global_position + dir * step, seconds) \
				.set_trans(Tween.TRANS_SINE)


func _speed_for(item: Carryable) -> float:
	var heavy: bool = (item is TrashCube and item.size == "large") or (item is JunkItem and item.units >= 3)
	return 0.8 if heavy else 1.0


func pick_up(item: Carryable) -> void:
	if not hands_free() or item.consumed or item.is_held():
		return
	busy = true
	held = item
	overhead = item is JunkItem and (item as JunkItem).bulky
	# Overhead, long things go lengthwise; at the chest, wide things are turned so the
	# hands can reach both sides.
	_yaw_off = 0.0
	if overhead and item.half.x > item.half.z:
		_yaw_off = PI / 2
	elif not overhead and item.half.x > item.half.z + 0.05 and item.half.x > 0.4:
		_yaw_off = PI / 2
	_ground = item.global_transform * Transform3D(Basis.IDENTITY, item.center)
	_ground.basis = _ground.basis.orthonormalized()
	var height := _ground.origin.y - _player.global_position.y
	_clip = "PickupOverhead" if overhead else ("Pickup" if height < MID_HEIGHT else "PickupMid")
	var speed := _speed_for(item)
	var length: float = _player.play_action(_clip, false, speed)
	var e := _extent(_ground, item)
	var ray_h := 0.45
	if height >= MID_HEIGHT:                # on a table: walk up to its edge
		ray_h = maxf(height - e.y - 0.06, 0.1)
	_step_toward(_ground.origin, 0.3 + e.z, length * GRAB[_clip] * 0.85, ray_h)
	_hold.global_transform = _ground
	item.attach_to(_hold)              # out of physics; _place_item keeps it on its path
	_player.carry_style = "Overhead" if overhead else "Carry"
	_update_load()
	await get_tree().create_timer(length).timeout
	_clip = ""
	busy = false


## Hands the held item over (to a machine): the caller re-parents it.
func let_go() -> Carryable:
	var item := held
	held = null
	overhead = false
	_player.carry_style = ""
	_update_load()
	return item


## Q: set it down in front - on a table if there is one, else on the floor.
func drop() -> void:
	if held == null or busy:
		return
	var item := held
	var fwd: Vector3 = _player.facing()
	var b := _yaw_basis()
	var e := _extent(Transform3D(b, Vector3.ZERO), item)
	var spot := _player.global_position + fwd * (0.42 + e.z)
	var space := _player.get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(spot + Vector3.UP * 1.6, spot + Vector3.DOWN * 2.0)
	q.exclude = [_player.get_rid(), item.get_rid()]
	var hit := space.intersect_ray(q)
	var surface := _player.global_position.y
	if not hit.is_empty():
		surface = hit["position"].y
	if surface - _player.global_position.y > 1.2:
		return                                   # something tall in the way
	_ground = Transform3D(b, Vector3(spot.x, surface + e.y + 0.01, spot.z))
	if _blocked(item, _ground):
		return                                   # it would end up inside something
	var height := _ground.origin.y - _player.global_position.y
	_clip = "PickupOverhead" if overhead else ("Pickup" if height < MID_HEIGHT else "PickupMid")
	busy = true
	var length: float = _player.play_action(_clip, true, _speed_for(item))
	await get_tree().create_timer(length * (1.0 - GRAB[_clip])).timeout
	# Down: let go of it where it was set.
	let_go()
	if is_instance_valid(item):
		item.release(world())
		item.global_transform = _ground * Transform3D(Basis.IDENTITY, -item.center)
	await get_tree().create_timer(length * GRAB[_clip]).timeout
	_clip = ""
	busy = false


## True when the item's box, centred at t, would overlap anything (walls, machines, junk).
func _blocked(item: Carryable, t: Transform3D) -> bool:
	var box := BoxShape3D.new()
	box.size = (item.half * 2.0 - Vector3.ONE * 0.06).max(Vector3.ONE * 0.02)
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = box
	q.transform = t                    # the item lies in t's axes once set down
	q.exclude = [_player.get_rid(), item.get_rid()]
	return not _player.get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()


func grab_cart(c: TrashCart) -> void:
	if not hands_free():
		return
	cart = c
	c.pusher = _player
	_player.face_yaw(c.global_rotation.y)      # face the way the cart points
	_update_load()


func release_cart() -> void:
	if cart:
		cart.pusher = null
	cart = null
	_update_load()


func _update_load() -> void:
	var slow := 1.0
	if held:
		if overhead:
			slow = 0.33
		elif (held is TrashCube and held.size == "large") or (held is JunkItem and held.units >= 3):
			slow = 0.72
		else:
			slow = 0.88
	elif cart:
		slow = 0.75
	_player.speed_scale = slow


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo) or not _player.controlling:
		return
	if busy:
		return
	match event.physical_keycode:
		KEY_Q:
			if held:
				drop()
			elif cart:
				release_cart()
			else:
				return
		KEY_C:
			if Salvage.pack > 0 and not compacting:
				compact()
			else:
				return
		_:
			return
	get_viewport().set_input_as_handled()


# ------------------------------------------------------------------ vacuum

func _vacuum_pressed() -> bool:
	if not _player.controlling:
		return false
	if Input.is_physical_key_pressed(KEY_F):
		return true
	return Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)


func vacuuming() -> bool:
	return _vacuum_on


func _physics_process(_delta: float) -> void:
	var want := _vacuum_pressed() and hands_free() and not compacting
	var room := Salvage.PACK_CAPACITY - Salvage.pack - _in_flight
	_vacuum_on = want
	if _backpack:
		_wand.set_vacuum(want and room > 0 and _aim > 0.6)
	if not want or room <= 0 or _in_flight >= MAX_IN_FLIGHT or _backpack == null:
		return
	var fwd: Vector3 = _player.facing()
	var origin := _player.global_position
	var best: Array = []
	for n in get_tree().get_nodes_in_group("small_trash"):
		var t := n as SmallTrash
		if t.sucking:
			continue
		var to := t.global_position - origin
		if absf(to.y) > 1.6:
			continue
		to.y = 0.0
		var d := to.length()
		if d > VACUUM_RANGE or (d > 0.3 and fwd.dot(to / d) < VACUUM_COS):
			continue
		best.append([d, t])
	best.sort_custom(func(a, b): return a[0] < b[0])
	for e in best:
		if _in_flight >= MAX_IN_FLIGHT or room <= 0:
			break
		_suck(e[1])
		room -= 1


func _suck(t: SmallTrash) -> void:
	t.sucking = true
	_in_flight += 1
	var start := t.global_position
	var s0 := t.scale
	var tw := t.create_tween()
	tw.tween_method(func(k: float):
		var end := _wand.mouth_position()
		var p := start.lerp(end, k * k)
		p.y += sin(k * PI) * 0.25
		t.global_position = p
		t.scale = s0 * (1.0 - k * 0.85)
		t.rotation.x += 0.3
	, 0.0, 1.0, SUCK_TIME * randf_range(0.8, 1.25))
	tw.tween_callback(_absorb.bind(t))


func _absorb(t: SmallTrash) -> void:
	_in_flight -= 1
	Salvage.clear(t.id)
	Salvage.add_pack(1)
	t.queue_free()
	if Salvage.pack >= Salvage.PACK_CAPACITY and not compacting:
		compact()


## Squeezes the backpack's load into a small cube and drops it out of the hatch behind.
func compact() -> void:
	compacting = true
	if _backpack:
		_backpack.shake(COMPACT_TIME)
	await get_tree().create_timer(COMPACT_TIME).timeout
	while _in_flight > 0:
		await get_tree().process_frame
	var units := Salvage.empty_pack()
	compacting = false
	if units <= 0:
		return
	var w := world()
	var cube := TrashCube.new().setup("small", units)
	var back: Vector3 = -_player.facing()
	w.add_child(cube)
	cube.global_position = _backpack.hatch_position() + back * 0.15 + Vector3(0, -0.1, 0)
	cube.rotation.y = _player.global_rotation.y + randf_range(-0.3, 0.3)
	cube.linear_velocity = back * 1.6 + Vector3(0, 0.8, 0)


func _refresh() -> void:
	if _backpack:
		_backpack.set_fill(float(Salvage.pack) / Salvage.PACK_CAPACITY)
