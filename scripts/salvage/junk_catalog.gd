## What every piece of trash is: its model, how much room it takes and what it is worth.
##   JUNK  - medium and large items the bot carries (into the cart or the grinder).
##           units: grinder fill; bulky: too big for the cart (carry it to the grinder).
##   SMALL - litter the backpack vacuum sucks up, one unit each.
## Cubes are worth their units times the rate of the machine that made them.
class_name JunkCatalog

const MODELS := "res://assets/buildings/%s/%s.gltf"

const JUNK := {
	"mattress":      {"name": "Mattress",      "model": "junk_mattress",      "units": 6, "bulky": true},
	"table":         {"name": "Folding table", "model": "junk_table",         "units": 4, "bulky": true},
	"chair":         {"name": "Folding chair", "model": "junk_chair",         "units": 2},
	"crate":         {"name": "Wooden crate",  "model": "junk_crate",         "units": 2},
	"cardboard_box": {"name": "Cardboard box", "model": "junk_cardboard_box", "units": 1},
	"tire":          {"name": "Tyre",          "model": "junk_tire",          "units": 2},
	"suitcase":      {"name": "Suitcase",      "model": "junk_suitcase",      "units": 2},
	"cooler":        {"name": "Cooler",        "model": "junk_cooler",        "units": 2},
	"tv":            {"name": "Old TV",        "model": "junk_tv",            "units": 3},
	"sleeping_bag":  {"name": "Sleeping bag",  "model": "junk_sleeping_bag",  "units": 1},
	"jerrycan":      {"name": "Jerrycan",      "model": "junk_jerrycan",      "units": 1},
	"camp_stove":    {"name": "Camp stove",    "model": "junk_camp_stove",    "units": 1},
	"bucket":        {"name": "Bucket",        "model": "junk_bucket",        "units": 1},
	"barrel":        {"name": "Drum",          "model": "junk_barrel",        "units": 4},
	"rubble":        {"name": "Rubble",        "model": "junk_rubble",        "units": 2},
	"car_door":      {"name": "Car door",      "model": "junk_car_door",      "units": 3},
}

const SMALL := ["can", "can", "can", "bottle", "bottle", "wrapper", "wrapper", "paper", "paper",
		"cup", "tin", "tin", "battery", "rag"]

const CUBE_MODELS := {"small": "trash_cube_small", "large": "trash_cube_large"}
const CUBE_SIZE := {"small": 0.4, "large": 0.8}
const RATE := {"small": 1, "large": 3}      # $ per unit packed into the cube


static func model_path(model: String) -> String:
	return MODELS % [model, model]


static func junk_model(kind: String) -> String:
	return model_path(JUNK[kind]["model"])
