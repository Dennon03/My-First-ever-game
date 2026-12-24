## The bot's salvage kit (a child of the Player): backpack vacuum and carrying.
##   Hold the left mouse button (click once to capture the mouse): raise the wand and
##       vacuum up litter in front of the bot - once the vacuum has been taken off its
##       wall mount in the depot (scripts/salvage/vacuum_rack.gd). Full backpack = it compacts a small cube and drops it behind.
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
## Cubes ride home on the truck (scripts/salvage/salvage_truck.gd): E loads and unloads.
## The bot does that with its field ("telekinesis"): it stands still, hands raised, and
## the cube floats between its arms and the truck on a cyan glow - so it never has to
## walk into the truck. Cubes cannot be set down (Q) on the truck or trailer.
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
const WAND_REST := Vector3(-0.22, 0.86, 0.26)
const WAND_AIM := Vector3(-0.14, 0.98, 0.42)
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
var head_lamp: HeadLamp             # F: the lamp on the side of the head
var _pack_att: BoneAttachment3D    # on the spine: where the pack rides once taken
var _rack: VacuumRack              # the wall mount it hangs on until then
var _vacuum_on := false
var _rack_reach := false           # reaching for the pack on the wall mount
var _wand: VacuumWand
var _wand_ik: TwoBoneIK3D
var _wand_grip: Marker3D
var _wand_elbow: Marker3D
var _wand_w := 1.0                 # 1 = wand in the hand, 0 = clipped to the pack
var _aim := 0.0                    # 1 = raised and aiming (vacuuming)
var _floating := false             # a cube is floating to / from the hands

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
	_pack_att = att
	_backpack = Backpack.new()
	att.add_child(_backpack)
	head_lamp = HeadLamp.new()
	head_lamp.player = _player
	_skel.add_child(head_lamp)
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
	_apply_vacuum.call_deferred()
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
	if _floating:                       # the float tween moves _hold; the hands reach for it
		_aim_hands(_hold.global_transform, 0.0)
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
	if _rack_reach and _rack and _ik:
		# Hands to the sides of the pack on the wall, then off again once it is on the back.
		var ph: float = _player.anim_phase()
		var g: float = GRAB["PickupMid"]
		_ik_w = _ease(ph / g) if ph < g else 1.0 - _ease((ph - g) / 0.3)
		var pt := _rack.pack_transform()
		var along := _rack.global_basis.z.normalized()
		var c := pt * Vector3(0, -0.02, -0.13)
		for i in 2:
			var sd := 1.0 if (along.dot(_model().global_basis.x) > 0) == (i == 0) else -1.0
			_targets[i].global_position = c + along * sd * 0.23
			_poles[i].global_position = c + along * sd * 0.8 + Vector3.DOWN * 0.6 - _rack.global_basis.x * 0.4
	if _ik:
		_ik.influence = _ik_w
		_ik.active = _ik_w > 0.001
	# Wand: in the right hand when the hands are free, raised and aimed while vacuuming.
	_wand_w = move_toward(_wand_w, 1.0 if hands_free() and Salvage.has_vacuum else 0.0, delta * 5.0)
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
	if not Salvage.has_vacuum and _rack:
		_wand.global_transform = _rack.wand_transform()
		_wand.draw_hose(_backpack.outlet_position(), _backpack.outlet_down(), -_rack.global_basis.x)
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


## The bot is being destroyed: whatever it holds falls where it is, the cart is let go
## and the load in the pack is lost.
func lose_load() -> void:
	if held:
		var item := let_go()
		if is_instance_valid(item):
			item.release(world())
	release_cart()
	busy = false
	_clip = ""
	Salvage.empty_pack()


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
	if _on_vehicle(hit, space, q):
		_hud_toast("Cubes go in the truck's slots - load it with E")
		return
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


## True when the spot under a set-down ray is the truck or trailer, or a cube lying on
## them (cubes only ride in the truck's slots, so it never gets weighed down or stuck).
func _on_vehicle(hit: Dictionary, space: PhysicsDirectSpaceState3D, q: PhysicsRayQueryParameters3D) -> bool:
	var ex: Array[RID] = []
	ex.assign(q.exclude)
	for i in 5:
		if hit.is_empty():
			return false
		var n: Node = hit["collider"]
		while n:
			if n.is_in_group("salvage_truck") or n.is_in_group("salvage_trailer"):
				return true
			n = n.get_parent()
		if not (hit["collider"] is Carryable):
			return false
		ex.append((hit["collider"] as CollisionObject3D).get_rid())    # look under the cube
		q.exclude = ex
		hit = space.intersect_ray(q)
	return false


func _hud_toast(text: String) -> void:
	var hud := get_tree().get_first_node_in_group("hud")
	if hud:
		hud.toast(text, 3.0)


# ------------------------------------------------------------------ telekinesis

const FLOAT_TIME := 0.9
const TK_COLOR := Color(0.35, 0.9, 1.0)


## Hands free: the bot lifts the item from where it is with its field and floats it into
## its arms, standing still.
func float_to_hands(item: Carryable) -> void:
	if not hands_free() or item.consumed:
		return
	busy = true
	held = item
	overhead = false
	_yaw_off = 0.0
	var from := item.global_transform * Transform3D(Basis.IDENTITY, item.center)
	from.basis = from.basis.orthonormalized()
	_face(from.origin)
	_hold.global_transform = from
	item.attach_to(_hold)
	_player.carry_style = "Carry"
	_update_load()
	await _float(item, func(): return from, func(): return _chest(item))
	busy = false


## Holding something: float it out of the arms to target (a Callable giving the centre's
## global transform), then hand it to done(item) - the truck stows it in its slot.
func float_from_hands(target: Callable, done: Callable) -> void:
	if held == null or busy:
		return
	busy = true
	var item := held
	var from := _hold.global_transform
	_face((target.call() as Transform3D).origin)
	await _float(item, func(): return from, target)
	let_go()
	busy = false
	done.call(item)


func _face(p: Vector3) -> void:
	var to := p - _player.global_position
	if Vector2(to.x, to.z).length() > 0.05:
		_player.face_yaw(atan2(to.x, to.z))


## Moves _hold (and so the item) from a to b on a little arc, wobbling, with the glow.
func _float(item: Carryable, a: Callable, b: Callable) -> void:
	_player.set_frozen(true)
	_floating = true
	var fx := _tk_start(item)
	var tw := create_tween()
	tw.tween_method(func(k: float):
		if not is_instance_valid(item):
			return
		var ta: Transform3D = a.call()
		var tb: Transform3D = b.call()
		var t := ta.interpolate_with(tb, _ease(k))
		t.origin += Vector3.UP * sin(k * PI) * 0.35
		t.basis = (t.basis * Basis(Vector3(0.3, 1, 0.2).normalized(), sin(k * TAU) * 0.08)).orthonormalized()
		_hold.global_transform = t
		_tk_update(fx, k)
	, 0.0, 1.0, FLOAT_TIME)
	await tw.finished
	_tk_end(fx)
	_floating = false
	_player.set_frozen(false)


func _tk_start(item: Node3D) -> Dictionary:
	var beam_mat := StandardMaterial3D.new()
	beam_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	beam_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	beam_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	beam_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	beam_mat.albedo_color = Color(TK_COLOR, 0.0)
	var beams: Array[MeshInstance3D] = []
	for i in 2:
		var b := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.07
		cm.bottom_radius = 0.02
		cm.height = 1.0
		cm.radial_segments = 8
		cm.rings = 1
		b.mesh = cm
		b.material_override = beam_mat
		b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		world().add_child(b)
		beams.append(b)
	var light := OmniLight3D.new()
	light.light_color = TK_COLOR
	light.omni_range = 3.0
	light.light_energy = 0.0
	_hold.add_child(light)
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glow.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	glow.albedo_color = Color(TK_COLOR, 0.0)
	var meshes := item.find_children("*", "MeshInstance3D", true, false)
	for mi in meshes:
		(mi as MeshInstance3D).material_overlay = glow
	return {"beams": beams, "beam_mat": beam_mat, "light": light, "glow": glow, "meshes": meshes}


func _hand(side: String) -> Vector3:
	if _skel == null:
		return _player.global_position + Vector3.UP * 1.1
	var b := _skel.find_bone("hand_" + side)
	return _skel.global_transform * _skel.get_bone_global_pose(b).origin if b >= 0 else _player.global_position + Vector3.UP * 1.1


func _tk_update(fx: Dictionary, k: float) -> void:
	var s := sin(k * PI)
	var flick := 0.85 + randf() * 0.3
	var c := _hold.global_position
	var sides := ["L", "R"]
	for i in 2:
		var b: MeshInstance3D = fx["beams"][i]
		var h := _hand(sides[i])
		var d := c - h
		var L := d.length()
		if L < 0.05:
			b.visible = false
			continue
		b.visible = true
		(b.mesh as CylinderMesh).height = L
		b.global_transform = Transform3D(Basis(Quaternion(Vector3.UP, d / L)), h + d * 0.5)
	(fx["beam_mat"] as StandardMaterial3D).albedo_color = Color(TK_COLOR, (0.15 + 0.5 * s) * flick)
	(fx["glow"] as StandardMaterial3D).albedo_color = Color(TK_COLOR, 0.28 * s * flick)
	(fx["light"] as OmniLight3D).light_energy = (0.6 + 1.6 * s) * flick


func _tk_end(fx: Dictionary) -> void:
	for b in fx["beams"]:
		(b as Node).queue_free()
	(fx["light"] as Node).queue_free()
	for mi in fx["meshes"]:
		if is_instance_valid(mi):
			(mi as MeshInstance3D).material_overlay = null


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
	if not (event is InputEventKey and event.pressed and not event.echo) or not _player.accepts_input():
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
			if Salvage.has_vacuum and Salvage.pack > 0 and not compacting:
				compact()
			else:
				return
		_:
			return
	get_viewport().set_input_as_handled()


# ------------------------------------------------------------------ vacuum

## Puts the pack (and so the wand) where Salvage.has_vacuum says: on the bot's back or on
## its wall mount.
func _apply_vacuum() -> void:
	if _backpack == null:
		return
	if _rack == null or _rack.mount_id != Salvage.pack_mount:
		for r in get_tree().get_nodes_in_group("vacuum_rack"):
			if r.mount_id == Salvage.pack_mount:
				_rack = r
		if _rack == null:
			_rack = get_tree().get_first_node_in_group("vacuum_rack") as VacuumRack
	if _rack == null and not Salvage.has_vacuum:
		Salvage.set_vacuum(true)                  # no wall mount in this world: just have it
	if Salvage.has_vacuum:
		_backpack.reparent(_pack_att, false)
		_backpack.transform = Transform3D(Basis.IDENTITY, Backpack.MOUNT)
	else:
		_backpack.reparent(_rack, false)
		_backpack.global_transform = _rack.pack_transform()


## E at the wall mount: reach up and take the vacuum (or hang it back up).
func take_vacuum(rack: VacuumRack) -> void:
	_use_rack(rack, true)


func hang_vacuum(rack: VacuumRack) -> void:
	_use_rack(rack, false)


func _use_rack(rack: VacuumRack, take: bool) -> void:
	if not hands_free() or Salvage.has_vacuum == take:
		return
	busy = true
	_rack = rack
	_rack_reach = true
	var length: float = _player.play_action("PickupMid", false, 1.0)
	_step_toward(rack.reach_point(), 0.75, length * 0.4)
	await get_tree().create_timer(length * GRAB["PickupMid"]).timeout
	if not take:
		Salvage.pack_mount = rack.mount_id
	Salvage.set_vacuum(take)
	_wand_w = 0.0                                  # the wand swings from the pack to the hand
	_apply_vacuum()
	await get_tree().create_timer(length * (1.0 - GRAB["PickupMid"])).timeout
	_rack_reach = false
	busy = false


func _vacuum_pressed() -> bool:
	if not _player.accepts_input():
		return false
	return Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)


func vacuuming() -> bool:
	return _vacuum_on


func _physics_process(_delta: float) -> void:
	var want := _vacuum_pressed() and hands_free() and not compacting and Salvage.has_vacuum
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
	if units > 0:
		await _drop_cube(units)
	compacting = false


## The pack's hatch flaps swing open and the cube slides out of the bottom, springing out
## to full size as it leaves, then falls free behind the bot; the flaps shut after it.
func _drop_cube(units: int) -> void:
	_backpack.open_hatch()
	await get_tree().create_timer(0.14).timeout
	var w := world()
	var cube := TrashCube.new().setup("small", units)
	w.add_child(cube)
	cube.freeze = true
	cube.collision_layer = 0
	cube.collision_mask = 0
	var model := cube.get_node("Model") as Node3D
	model.scale = Vector3.ONE * 0.4
	var yaw: float = _player.global_rotation.y + randf_range(-0.12, 0.12)
	cube.global_transform = Transform3D(Basis(Vector3.UP, yaw), _backpack.hatch_position() + Vector3.UP * 0.06)
	var t := create_tween().set_parallel()
	# It only grows as it clears the hatch, so it never pokes out through the pack's sides.
	t.tween_property(cube, "global_position", _backpack.hatch_position() - Vector3.UP * 0.24, 0.3)
	t.tween_property(model, "scale", Vector3.ONE, 0.3).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	await t.finished
	if not is_instance_valid(cube):
		_backpack.close_hatch()
		return
	# Free fall from here; it starts tucked against the bot, so ignore the bot for a moment.
	cube.add_collision_exception_with(_player)
	cube.release(w, -_player.facing() * 0.6 + Vector3.DOWN * 1.2)
	cube.angular_velocity = _player.global_basis.x * randf_range(-1.5, 1.5)
	_backpack.close_hatch()
	await get_tree().create_timer(0.8).timeout
	if is_instance_valid(cube):
		cube.remove_collision_exception_with(_player)


func _refresh() -> void:
	if _backpack:
		_backpack.set_fill(float(Salvage.pack) / Salvage.PACK_CAPACITY)
