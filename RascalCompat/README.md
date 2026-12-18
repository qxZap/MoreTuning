# Rascal Heavy Haul -- compatible build

Written for Rascal Heavy Haul's author. This is your 2026-12-16 release, repacked so it no longer overwrites
any of the game's own files. Everything in it works as before: the same vehicles and parts with the same row
names, so players' saves keep them, and the dealer spots are exactly where your map had them. It was tested in
game on 2026-12-18, together with Boater Town (an island map mod), ProxyTech Trailers, Slide's mods and about 40
other paks.

## Why it was needed

Your pak shipped three of the game's own files with your additions inside:

| File | What you added | The problem |
|---|---|---|
| `Maps/Jeju/Jeju_World.umap/.uexp` (320 MB) | 9 dealer spawn points | Only one pak can own the main map. Any other map mod (Boater Town ships it) and your pak wipe each other out, and every game update re-cooks it, so the copy goes stale. |
| `DataAsset/Vehicles/Vehicles_Trailers` | 5 vehicles | A full copy of a vanilla table. The next update that changes it gets undone, and another mod shipping the same table either beats yours or loses to it. |
| `DataAsset/VehicleParts/CargoBed` | 21 parts | Same as above. |

## What changed

1. **Your rows are in your own tables.** `Vehicles_RascalHeavyHaul` holds the 5 vehicles and
   `VehicleParts_RascalHeavyHaul` the 21 parts. Nothing else changed in the rows, and the row names are the same
   (saves key parts and vehicles by row name). The two vanilla tables are gone from the pak.
2. **The DataTable Framework lists your tables.** It is the shared framework most part and vehicle mods use, so
   several mods can add rows without overwriting each other. Your two tables are registered in it, so the game
   sees them next to vanilla's. **Players need the DataTable Framework installed**, as they already do for most
   vehicle mods.
3. **The dealer spots are in four small world-partition cells instead of the main map**, the same way ProxyTech,
   Slide and other vehicle mods ship theirs. Each cell is a copy of the vanilla cell that covers the spot, with
   your spawn points added. The pak went from 355 MB to 36 MB.

| Cell (`Maps/Jeju/Jeju_World/_Generated_/`) | Dealer spots |
|---|---|
| `95SBIKPCDYTEA299R9IBQP4JW` | Dumpo |
| `ENIV6HJVJTB8Y6A8HZXGOTATC` | JeepDolly, LongHaulDolly |
| `1UH1TE78NSI9TRG3KKPW5LAER` | Atlas 8x4, Titan 10x10 |
| `6NX3JN6F6I2J8LRM5AN1I1927` | Titan 10x10 (your Wrecker and Fire spots) |

## What was left out, and why

- **Lowboy and TrailingDolly spawn points.** They point at `/Game/Cars/Models/DumpoFlatbed/HeavyFlatbed` and
  `HeavyJeep`, which are in neither your pak nor the game, so they could never spawn anything. Add them back
  (see CELLS.md) once those vehicles ship.
- **The three vanilla Goliath spawn points you moved** at the Tosan trailer dealer. Moving the game's own actors
  means shipping the main map again, so they stay where vanilla has them.
- **The Wrecker and Fire spots sell the plain Titan 10x10.** Both point at the `Titan10x10_C` class, exactly as
  in your map. A spawn point names only a class, and the dealer offers the row that uses it.
- **Your spawn points reused vanilla labels** (`TosanTrailer_VehicleSpawnPoint39`, ...). A duplicate label can
  make an actor silently never appear, so they are now `RascalHH_<vehicle>`.

## What's in this zip

| | |
|---|---|
| `RascalHeavyHaul_P.pak` | The fixed pak. It drops in where yours did. |
| `cell/` | The four cells, unpacked, as they are in the pak. |
| `spawnpoints/<cell>.json` | Every dealer spot per cell: vehicle path, world X/Y/Z in cm, rotation. |
| `CELLS.md` | How the cells were made, and how to rebuild them after a game update or a JSON change. |
| `tools/MTBPInjector/` | The tool that writes spawn points into a cell (.NET 8). Source: github.com/qxZap/Arini-MotorTown |
| `tools/build.py` | The script that did the table conversion, for reference. It runs inside our toolchain, not on its own; the steps below do the same by hand. |

## Doing it yourself in future releases

**Tables.** Make your new rows in your own table instead of a copy of a vanilla one:
1. Copy a vanilla table of the right kind (`Vehicles_Trailers` for vehicles, `CargoBed` for parts) to a path of
   your own: `/Game/DataAsset/Vehicles/Vehicles_RascalHeavyHaul` and
   `/Game/DataAsset/VehicleParts/VehicleParts_RascalHeavyHaul`. Keep those exact paths: they are the ones the
   framework lists.
2. Delete every vanilla row from it and keep only yours.
3. Keep your row names. Changing one takes that vehicle or part off every save that has it.

A new table at a different path needs a one-line entry in the DataTable Framework's registry. Send its path to
the framework's maintainer and it will be listed in the next framework release.

**Dealer spots.** Never ship `Jeju_World.umap`. Add or move spots in `spawnpoints/*.json` and rebuild the cells
with the commands in CELLS.md. After every game update, rebuild the cells from the new vanilla cells: an old
cell under a new game version loses its contents or crashes. Before a release, check that no other mod you know
of ships the same cell names (`repak list <their.pak>`).
