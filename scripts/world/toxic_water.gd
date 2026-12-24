## The wasteland's water is poison. Finds every water surface in the scene (meshes using the
## toxic water material: the lake, the river and the crater ponds) and, each physics
## frame, checks how deep the bot stands in it: past DEPTH it dissolves and is rebuilt in
## the depot's reconstruction chamber (scripts/base/reconstruction_chamber.gd).
## Purifying the water (a later achievement) will set `lethal` to false.
class_name ToxicWater
extends Node

const WATER_MATERIAL := "res://assets/materials/toxic_water.tres"
## How far below the surface the bot's feet may go (wading at the very edge is fine).
const DEPTH := 0.3
const CELL := 8.0

@export var lethal := true

var _tris := PackedVector3Array()          # 3 points per triangle, world space
var _grid := {}                            # Vector2i cell -> PackedInt32Array of triangles


func _ready() -> void:
	add_to_group("toxic_water")
	_collect.call_deferred()


func _collect() -> void:
	var scene := get_tree().current_scene
	if scene == null:
		return
	for mi: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var m := mi.material_override
		if m and m.resource_path == WATER_MATERIAL and mi.mesh:
			_add(mi)


func _add(mi: MeshInstance3D) -> void:
	var xf := mi.global_transform
	var faces := mi.mesh.get_faces()
	for i in range(0, faces.size(), 3):
		var a := xf * faces[i]
		var b := xf * faces[i + 1]
		var c := xf * faces[i + 2]
		var n := (b - a).cross(c - a)
		if absf(n.normalized().y) < 0.3:
			continue                         # a pond's side wall: not a surface
		var t := _tris.size() / 3
		_tris.append_array([a, b, c])
		var lo := Vector2i(floori(minf(a.x, minf(b.x, c.x)) / CELL), floori(minf(a.z, minf(b.z, c.z)) / CELL))
		var hi := Vector2i(floori(maxf(a.x, maxf(b.x, c.x)) / CELL), floori(maxf(a.z, maxf(b.z, c.z)) / CELL))
		for gx in range(lo.x, hi.x + 1):
			for gz in range(lo.y, hi.y + 1):
				var k := Vector2i(gx, gz)
				var list: PackedInt32Array = _grid.get(k, PackedInt32Array())
				list.append(t)
				_grid[k] = list                  # packed arrays are copies: store it back


## Height of the water surface above (or below) a point, or -INF where there is none.
func surface_height(p: Vector3) -> float:
	var k := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
	if not _grid.has(k):
		return -INF
	var best := -INF
	for t: int in _grid[k]:
		var a := _tris[t * 3]
		var b := _tris[t * 3 + 1]
		var c := _tris[t * 3 + 2]
		var d := (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z)
		if absf(d) < 1e-9:
			continue
		var u := ((b.z - c.z) * (p.x - c.x) + (c.x - b.x) * (p.z - c.z)) / d
		var v := ((c.z - a.z) * (p.x - c.x) + (a.x - c.x) * (p.z - c.z)) / d
		var w := 1.0 - u - v
		if u < -1e-4 or v < -1e-4 or w < -1e-4:
			continue
		best = maxf(best, a.y * u + b.y * v + c.y * w)
	return best


func _physics_process(_delta: float) -> void:
	if not lethal:
		return
	var player := get_tree().get_first_node_in_group("player") as Node3D
	if player == null or player.frozen:
		return
	var h := surface_height(player.global_position)
	if player.global_position.y < h - DEPTH:
		var chamber := get_tree().get_first_node_in_group("reconstruction_chamber")
		if chamber:
			chamber.destroy(player)
		else:
			player.respawn_at(get_tree().get_first_node_in_group("player_spawn"))
