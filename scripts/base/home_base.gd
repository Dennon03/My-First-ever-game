## The player's home base. Each upgrade level is a child node named "Level1", "Level2", ...
## holding that level's building and props; every level up to BaseState.level is shown,
## so a later level can add rooms around the earlier ones (or hide them by replacing).
## The "SpawnPoint" marker (group "player_spawn") is where the bot starts.
extends Node3D


func _ready() -> void:
	BaseState.changed.connect(_refresh)
	_refresh()


func _refresh() -> void:
	for c in get_children():
		if c.name.begins_with("Level") and c is Node3D:
			var n := c.name.trim_prefix("Level").to_int()
			c.visible = n <= BaseState.level
			c.process_mode = Node.PROCESS_MODE_INHERIT if c.visible else Node.PROCESS_MODE_DISABLED
