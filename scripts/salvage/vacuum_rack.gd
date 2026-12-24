## The vacuum's wall mount in the depot (board, ledge and hooks: "Vacuum wall mount" in
## tools/building_gen/buildings/home_base_1.py). While the bot has not taken the vacuum
## (Salvage.has_vacuum), the real backpack sits on the ledge and the wand hangs on the
## hooks, joined by the hose; E takes it, and E with it on hangs it back up.
## This node sits on the wall at floor level, its -X pointing into the room.
## There is a second one on the front of the trailer (salvage_trailer.gd): the pack hangs on
## whichever one it was last hung on (Salvage.pack_mount = mount_id).
class_name VacuumRack
extends Node3D

## The pack's origin (the face that sits on the bot's back) against the board, window
## facing the room, and the wand's grip with the mouth hanging down. Local to this node.
const PACK := Vector3(-0.07, 1.54, -0.25)
const WAND := Vector3(-0.10, 1.52, 0.4)
## Where the bot stands to reach it.
const STAND := Vector3(-0.85, 0.0, 0.0)

var interact_radius := 2.2
var mount_id := "depot"


func _ready() -> void:
	add_to_group("interactable")
	add_to_group("vacuum_rack")


func pack_transform() -> Transform3D:
	return global_transform * Transform3D(Basis(Vector3.UP, PI / 2), PACK)


func wand_transform() -> Transform3D:
	return global_transform * Transform3D(Basis(Vector3(0, 0, 1), Vector3(-1, 0, 0), Vector3(0, -1, 0)), WAND)


func stand_point() -> Vector3:
	return global_transform * STAND


func reach_point() -> Vector3:
	return global_transform * Vector3(-0.1, 1.4, 0.1)


func can_target() -> bool:
	var tool := SalvageTool.find(self)
	return tool != null and tool.hands_free() and (Salvage.has_vacuum or Salvage.pack_mount == mount_id)


func get_prompt() -> String:
	return "E  Hang up the vacuum" if Salvage.has_vacuum else "E  Take the vacuum"


func interact() -> String:
	var tool := SalvageTool.find(self)
	if tool == null:
		return ""
	if Salvage.has_vacuum:
		tool.hang_vacuum(self)
	else:
		tool.take_vacuum(self)
	return ""
