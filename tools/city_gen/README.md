# City layout: buildings, parking lots and driveways

Building blocks are raised to street level (`raise_plots.py`): each block sits about
12 cm above the crown of its streets, with a concrete sidewalk where the ditches were,
and driveways ramp down to the street through curb cuts.

`worlds/colorado/city.tscn` (instanced as **City** in `colorado.tscn`) holds every
building, the parking stripes and the lot lights. The asphalt of the lots and driveways
is painted into the terrain, and each driveway is graded into a ramp that crosses the
verge and ditch onto the nearest street, so every lot connects to the street network.

## Where things are decided

All of it is in `SITES` at the top of `plan_city.py`, one entry per pad:

- `face`: the street the building fronts (N/S/E/W)
- `items`: where on the pad each building sits
- `lots`: front, side, back, apron, or a rectangle in building coordinates
- `drives`: which pad edge each driveway leaves from, and where along that edge

Parking is laid out in double-loaded rows (5.5 m stalls, 7 m aisles). Downtown towers
and City Hall have plazas instead of lots.

## Re-running (from the project folder, with the Godot editor closed)

```powershell
$G = "C:/Users/alpha/Godot/Godot_v4.7.2-stable_win64_console.exe"
& $G --headless --path . --script res://tools/world_gen/export_maps.gd
.\tools\texture_gen\.venv\Scripts\python tools/city_gen/plan_city.py   # then check out/plan.png
# Only for NEW lots or driveways (already applied for the current layout):
& $G --headless --path . --script res://tools/world_gen/edit_area.gd -- --edits=res://tools/city_gen/out/terrain_edits.json   # dry run; add --apply
.\tools\texture_gen\.venv\Scripts\python tools/city_gen/raise_plots.py   # then edit_area with raise_edits.json, then export_maps again
& $G --headless --path . --import
& $G --headless --path . --script res://tools/city_gen/build_city.gd
```

## Streets: level ground and road markings

The ground between the blocks is levelled (`level_streets.py`): streets meet the raised
blocks with no curb step, gutter dip, driveway ramp or ditch, blending smoothly from one
block's level to the next, and the messy paint between asphalt and sidewalk is cleaned up.
Blocks keep their levels, so buildings don't move.

`worlds/colorado/streets.tscn` (instanced as **Streets** in `colorado.tscn`) holds the road
markings. `plan_streets.py` traces the streets from `out/maps_before_city/`, measures each
one's centre and width on the asphalt as painted now (`out/maps/`), and lays out the paint;
check `out/streets_plan.png`. Main streets (9.5 m and wider) get a double yellow centre
line and white edge lines, side streets a broken yellow line; every approach to an
intersection has a centred continental crosswalk and a stop bar across the right-hand lane.

```powershell
.\tools\texture_gen\.venv\Scripts\python tools/city_gen/level_streets.py
& $G --headless --path . --script res://tools/world_gen/edit_area.gd -- --edits=res://tools/city_gen/out/level/edits.json   # dry run; add --apply
& $G --headless --path . --script res://tools/world_gen/export_maps.gd
.\tools\texture_gen\.venv\Scripts\python tools/city_gen/plan_streets.py
& $G --headless --path . --script res://tools/city_gen/build_streets.gd
```

Parking lots: `plan_city.py` centres the stall rows in each lot (double-loaded modules,
outer rows backing onto the lot edge) and boxes every stall; lot lights stand on the back
lines between rows. Re-run `plan_city.py` and `build_city.gd` after changing a lot (the
terrain edits it writes are only needed for new lots or driveways).

Terrain backup before levelling (local only): `backup/terrain_data_before_level_2026-12-22/`.

Then reopen the project (Project > Reload Current Project).

The terrain edits only add things: they paint asphalt and grade driveways. If a lot or
driveway moves, the old asphalt stays until you paint it back (Terrain3D brush, or an
edit_area `paint` op with `"texture": "concrete"` and `"allow_slabs": true`). If you only
moved or changed buildings, you can skip the edit_area step.

Pads and streets are found on `out/maps_before_city/` (the terrain textures before any lot
was painted), heights on the live export in `out/maps/`.

Terrain backups (local only, not in git): `backup/terrain_data_before_city_2026-12-18/`
(before the city) and `backup/terrain_data_before_raise_2026-12-18/` (before raising the
blocks).
