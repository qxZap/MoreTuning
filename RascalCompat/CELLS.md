# Rascal Heavy Haul: dealer spawn points in their own cells

## What this is

The original pak shipped a whole modified `Jeju_World.umap`. Only one pak can own that file, so it fights with every
other map mod (and goes stale on every game update). Instead, the spawn points now ship inside **four small world
partition cells**, each a copy of the vanilla cell that covers the spot, with the spawn points added:

| Cell (`_Generated_/<id>`) | Spawn points |
|---|---|
| `95SBIKPCDYTEA299R9IBQP4JW` | Dumpo |
| `ENIV6HJVJTB8Y6A8HZXGOTATC` | JeepDolly, LongHaulDolly |
| `1UH1TE78NSI9TRG3KKPW5LAER` | Atlas8x4, Titan10x10 |
| `6NX3JN6F6I2J8LRM5AN1I1927` | Titan10x10 (Wrecker spot), Titan10x10 (Fire spot) |

All four are the smallest MainGrid cells (128 m x 128 m squares, grid level 0) holding their spots.
Bigger, higher-level cells have been seen not to spawn dealer vehicles. Every spot is exactly where it was in the
original map (position and rotation copied from it). No installed pak we know of ships these four cells.

Files:
- `MotorTown/Content/Maps/Jeju/Jeju_World/_Generated_/<id>.umap/.uexp` -- the four cells, ready to pack.
- `spawnpoints/<id>.json` -- the spawn points for each cell (vehicle path + world X/Y/Z in cm + Pitch/Yaw/Roll).
  Edit these to move or add a spot, then rebuild with the commands below.

## Left out on purpose

- **Lowboy and TrailingDolly**: their spawn points use `/Game/Cars/Models/DumpoFlatbed/HeavyFlatbed` and
  `/DumpoFlatbed/HeavyJeep`, which are not in the pak (and not in the game). A spawn point naming a class that does
  not exist spawns nothing, with no error. Add them back to a `spawnpoints` JSON once those vehicles ship.
- **The three moved vanilla Goliath spawn points** (Goliath10, Goliath4, Goliath6 at the Tosan trailer dealer): those
  are the game's own actors in the main map. Moving them means shipping `Jeju_World.umap` again, which is exactly what
  this setup avoids. They stay where vanilla has them. (Lowboy sat on Goliath10's old spot, which is why they moved.)

## Things to know

- **Labels must be unique.** Each spawn point's label (`vehicle_key` in the JSON, e.g. `RascalHH_Dumpo`) is its
  identity to the game. The original map reused vanilla labels (`TosanTrailer_VehicleSpawnPoint39`, ...); a duplicate
  label makes an actor silently never appear. Keep the `RascalHH_` prefix and never reuse a key.
- **Stable IDs.** Built with `--stable-guids`, each actor's GUID comes from (cell id, label), so rebuilding gives
  byte-identical cells.
- **The Titan Wrecker/Fire spots show a Titan10x10**: a spawn point only names a vehicle class
  (`Titan10x10_C`). The dealer offers whatever vehicle row uses that class; the original map behaved the same.
- **Never ship a cell another mod also ships** -- the game ends up with an invisible actor or a "corrupt data" crash.
  Before releasing, check with `repak list <other.pak>` that no other installed pak contains these four cell names.
- **After a game update** the cells must be rebuilt from the new vanilla cells (an old cell with a new game crashes or
  loses its contents). If the update re-cooked the map, the cell IDs may change: check the spots still fall in the
  same cells (see step 1b).

## Rebuild (after a game update or a JSON change)

Tools: repak (github.com/trumank/repak), `tools/MTBPInjector/MTBPInjector.exe` (in this zip; source: github.com/qxZap/Arini-MotorTown) (needs the `--stable-guids` flag, added 18 Dec 2026),
and a mappings file `.usmap` matching the game version. Run from Git Bash; `MSYS_NO_PATHCONV=1` stops Git Bash from
rewriting `/Game/...` arguments.

```bash
GAME="D:/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content/Paks/MotorTown-Windows.pak"
AES=<the game's AES key>
MAP=mappings/MotorTown720T7.usmap                                         # the CURRENT game's mappings
CELLS="95SBIKPCDYTEA299R9IBQP4JW ENIV6HJVJTB8Y6A8HZXGOTATC 1UH1TE78NSI9TRG3KKPW5LAER 6NX3JN6F6I2J8LRM5AN1I1927"
OUT=cell   # this folder
G=MotorTown/Content/Maps/Jeju/Jeju_World/_Generated_

# 1. extract the vanilla cells fresh from the game pak
inc=""; for c in $CELLS; do inc="$inc -i $G/$c.umap -i $G/$c.uexp"; done
tools/repak.exe -a $AES unpack -q -f -o vanilla $inc "$GAME"

# 1b. (after an update) confirm which cell holds each spot: lowest MainGrid level (L-1) "owner"
#     needs the vanilla Jeju_World.umap/.uexp extracted the same way; spec = [{"x":..,"y":..}, ...]
# MTBPInjector find-cells-batch --main vanilla/MotorTown/Content/Maps/Jeju/Jeju_World.umap --mappings $MAP \
#     --spec points.json --output cells.json

# 2. inject the spawn points, one cell at a time
for c in $CELLS; do
  MSYS_NO_PATHCONV=1 MTBPInjector inject-static --main vanilla/$G/$c.umap --output $OUT/$G/$c.umap \
      --config $OUT/spawnpoints/$c.json --mappings $MAP --stable-guids
done

# 3. check: each cell lists its spawn points, vehicle classes and positions
for c in $CELLS; do
  MSYS_NO_PATHCONV=1 MTBPInjector inspect-export --cell $OUT/$G/$c.umap --mappings $MAP \
      --class MTDealerVehicleSpawnPoint --deps --limit 50
done

# 4. pack: copy $OUT/MotorTown/... into the mod's pak folder next to its vehicles, then
# repak pack <ModFolder>
```

The JSON format (one file per cell):

```json
{"dealerships": {"RascalHeavyHaul": [
  {"vehicle_path": "/Game/Cars/Models/Dumpo/Dumpo", "vehicle_key": "RascalHH_Dumpo",
   "X": 175693.43, "Y": 77976.96, "Z": -21495.0, "Pitch": 0.0, "Yaw": 140.000001, "Roll": 0.0}
]}}
```

`vehicle_path` is the vehicle blueprint's package path (no `.uasset`, no `_C`); the class name is taken from its last
part. X/Y/Z are world coordinates in cm. A new spot must lie inside the cell it is injected into
(cell centre +- 6400 cm on X and Y): use step 1b for a spot elsewhere, and pick a cell no other pak ships.
