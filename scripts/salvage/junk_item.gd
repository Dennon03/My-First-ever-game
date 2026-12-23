## A piece of medium or large junk (scripts/salvage/junk_catalog.gd). Carried to the cart
## or straight into the grinder; bulky items do not fit in the cart.
class_name JunkItem
extends Carryable

var id := ""
var kind := ""
var units := 1
var bulky := false
var home_transform := Transform3D.IDENTITY     # where it was placed (saved while carried)


func setup(p_id: String, p_kind: String) -> JunkItem:
	id = p_id
	kind = p_kind
	var info: Dictionary = JunkCatalog.JUNK[kind]
	units = int(info["units"])
	bulky = bool(info.get("bulky", false))
	model_path = JunkCatalog.junk_model(kind)
	mass = 4.0 + units * 6.0
	name = "Junk_" + id
	return self


func _ready() -> void:
	super._ready()
	add_to_group("junk")
	home_transform = global_transform


func display_name() -> String:
	return String(JunkCatalog.JUNK[kind]["name"]).to_lower()
