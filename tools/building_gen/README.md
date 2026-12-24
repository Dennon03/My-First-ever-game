# City buildings

Every building is its own Blender file, so each can be detailed by hand later.

| Building | Script / .blend name | What it is |
|---|---|---|
| Fresh Mart | grocery_store | supermarket, loading docks |
| Strip mall | strip_mall | six local stores |
| Halverson's | department_store | two-floor department store |
| Prairie Fuel + Quik Stop | gas_station | pumps, canopy, convenience store |
| Peakview Medical Center | medical_center | hospital wing, ER canopy |
| Mile High Motel | motel | two-storey motel, office, road sign |
| Front Range Bank | bank | portico, drive-through |
| Summit Tower | office_tower | 16-storey glass tower |
| Alpine Plaza | office_tower_b | 12-storey concrete tower |
| Summit Hardware | hardware_store | big box, garden centre, lumber canopy |
| Main Street row | main_street_shops | seven old shopfronts with flats above |
| City Hall | city_hall | portico, cupola, flagpoles |
| Front Range Defense Command | military_base | fenced compound: HQ, helipad, motor pool, watchtower |
| Mesa Center | shopping_center | L-shaped plaza, pylon sign |
| Blue Spruce Offices | office_midrise | five-storey office block |
| Aspen Court | apartments | four storeys with balconies |
| Corner Drug | pharmacy | corner entry, drive-through |
| Rocky's Diner | diner | stainless roadside diner |
| Fire Station 7 | fire_station | three bays, hose tower |
| Police | police_station | sally port, radio mast |
| Plains Cinema | movie_theater | marquee, blade sign |
| Platte Logistics | warehouse | truck docks, office |
| Gear & Gasket Auto | auto_repair | three service bays; abandoned, half wrecked and enterable (car on a lift, caved-in roof, office) - cleaned up in game by `scripts/salvage/store_zone.gd` |
| Burger Barn | fast_food | drive-through; abandoned, half wrecked and enterable (booths, counter, kitchen, fallen ceiling) - cleaned up in game by `scripts/salvage/store_zone.gd` |
| (prop) | lot_light | parking lot light pole |
| Reclamation Depot 07 | home_base_1 | the player's home base, level 1: sealed hangar on a podium (placed by `worlds/colorado/home_base.tscn`) |
| (prop) | home_base_door | the depot's blast door leaf, origin on the hinge; animated by `scripts/base/bay_door.gd` |
| (prop) | trash_grinder | grinds junk into large trash cubes; `scripts/salvage/grinder.gd` adds rollers, gauge, dust |
| (prop) | incinerator | burns trash cubes for money, flue through the depot roof; `scripts/salvage/incinerator.gd` |
| (prop) | trash_cart | push cart for junk; `scripts/salvage/cart.gd` |
| (prop) | salvage_truck, salvage_truck_wheel | small cab-over flatbed the bot drives cubes home in: 4 large cubes in the bed, 3 small ones on each side rack, a tow ball at the back; wheels instanced separately; `scripts/salvage/salvage_truck.gd` |
| (prop) | salvage_trailer | single-axle trailer the truck tows: a field grinder on the back (added by the game), a tray for two small cubes between it and the backpack mount across the front, drawbar and jockey wheel; `scripts/salvage/salvage_trailer.gd` |
| (prop) | truck_shelter | run-down tin lean-to by the depot apron: a concrete slab and a tin roof on posts, bays for the truck and the trailer (placed by `worlds/colorado/home_base.tscn`) |
| (prop) | salvage_backpack | the bot's vacuum backpack, white and gold to match it (hose outlet low on the right, cube hatch underneath); `scripts/salvage/backpack.gd` |
| (prop) | vacuum_wand | the hand-held vacuum wand (origin at the grip); `scripts/salvage/vacuum_wand.gd` |
| (prop) | trash_cube_small, trash_cube_large | compacted trash cubes (origin at the centre) |
| (prop) | junk_* | leftovers of the depot's last residents (mattress, table, chair, crate, cardboard box, tyre, suitcase, cooler, TV, sleeping bag, jerrycan, camp stove, bucket, drum) and of the wrecked shops (rubble, car door); `scripts/salvage/junk_catalog.gd` |
| (prop) | river_bridge | steel truss bridge over the river, south-west of the city |

## Files

- `buildings/<name>.py` - the script that first built the building (uses `kit.py`; walk-in
  interiors also use `buildings/_interior.py`: walls with openings, wreckage, ceilings).
- `blend/<name>.blend` - **the editable source**. Open it in Blender to detail it.
- `assets/buildings/<name>/<name>.gltf` - what Godot uses. Textures are shared from
  `assets/buildings/textures/` (made by `make_building_textures.py`).
- `previews/<name>.png` - a quick render (not in git).

Conventions: the front faces -Y in Blender (+Z in Godot), the origin is the centre of
the footprint at ground level, and walls run 1 m below ground. Objects named
`...-colonly` are collision only in Godot.

## Detailing a building by hand

1. Open `tools/building_gen/blend/<name>.blend` in Blender and edit it.
2. Save, then re-export it (from the project folder):
   ```
   "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b tools/building_gen/blend/<name>.blend -P tools/building_gen/export_blend.py
   ```
3. Switch to Godot: the city updates, because it instances the glTF.

If the footprint got bigger, run `plan_city.py` (see `tools/city_gen/README.md`) to check
it still fits its pad.

## Rebuilding from the scripts

```
tools/texture_gen/.venv/Scripts/python tools/building_gen/make_building_textures.py
"C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup -P tools/building_gen/build.py -- <name|all> [--force] [--preview]
```
`build.py` **skips any building whose .blend already exists**, so hand edits are safe.
`--force` rebuilds it from its script and throws the hand edits away.

Texture files are only rewritten when their content changes. Rewriting dozens of images
at once can make the backup software's ransomware protection suspend the process, which
looks like a hang.
