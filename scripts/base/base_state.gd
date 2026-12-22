## Autoload "BaseState": the player's home base progress, saved between sessions.
##   level    - base upgrade level (1 = the small scrap hut)
##   carried  - trinkets picked up but not yet put on the shelf
##   shelf    - trinkets on the shelf, in slot order
## Saved to user://home_base.json after every change.
extends Node

signal changed

const SAVE_PATH := "user://home_base.json"
const MAX_LEVEL := 1   # raise as new base levels get built
## Shelf slots unlocked at each base level (index = level).
const SHELF_SLOTS := [0, 6, 12, 18]

var level := 1
var carried: Array[String] = []
var shelf: Array[String] = []


func _ready() -> void:
	_load()


func shelf_capacity() -> int:
	return SHELF_SLOTS[clampi(level, 0, SHELF_SLOTS.size() - 1)]


func free_slots() -> int:
	return maxi(shelf_capacity() - shelf.size(), 0)


func is_found(id: String) -> bool:
	return id in carried or id in shelf


func collect(id: String) -> void:
	if not is_found(id):
		carried.append(id)
		_changed()


## Moves carried trinkets onto the shelf while there is room. Returns the ones placed.
func place_carried() -> Array[String]:
	var placed: Array[String] = []
	while not carried.is_empty() and free_slots() > 0:
		var id: String = carried.pop_front()
		shelf.append(id)
		placed.append(id)
	if not placed.is_empty():
		_changed()
	return placed


func upgrade() -> bool:
	if level >= MAX_LEVEL:
		return false
	level += 1
	_changed()
	return true


## Starts over (debug: F9 in game).
func reset() -> void:
	level = 1
	carried.clear()
	shelf.clear()
	_changed()


func _changed() -> void:
	_save()
	changed.emit()


func _save() -> void:
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify({"level": level, "carried": carried, "shelf": shelf}, "  "))


func _load() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var d = JSON.parse_string(FileAccess.get_file_as_string(SAVE_PATH))
	if not d is Dictionary:
		return
	level = clampi(int(d.get("level", 1)), 1, MAX_LEVEL)
	carried.assign(d.get("carried", []))
	shelf.assign(d.get("shelf", []))
