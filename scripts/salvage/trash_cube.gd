## A compacted, strapped cube of trash: "small" from the backpack, "large" from the
## grinder. Carry it to the incinerator to burn it for money (units x JunkCatalog.RATE).
## Cubes stack: set one down on top of another.
class_name TrashCube
extends Carryable

var size := "small"
var units := 0


func setup(p_size: String, p_units: int) -> TrashCube:
	size = p_size
	units = p_units
	model_path = JunkCatalog.model_path(JunkCatalog.CUBE_MODELS[size])
	mass = 25.0 if size == "small" else 140.0
	name = "Cube_" + size
	return self


func _ready() -> void:
	super._ready()
	add_to_group("trash_cube")
	physics_material_override = PhysicsMaterial.new()
	physics_material_override.friction = 0.9
	physics_material_override.bounce = 0.0


func value() -> int:
	return units * int(JunkCatalog.RATE[size])


func display_name() -> String:
	return "%s trash cube" % size
