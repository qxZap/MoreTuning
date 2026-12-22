# AGENTS.md — working on MoreTuning

Motor Town mods. The mod folders (`qxZap_MoreTuning_P/`, …) are unpacked pak
trees; `repak` turns one into a `.pak` that drops into the game's `Paks` folder.
Everything else here is tooling that generates the `.uasset` files inside them.

## The tools, and which ones bite

| | |
|---|---|
| **UAssetGUI** | `D:\MT\UAssetGUI.exe` (**v1.1.1**). **Not** `.\UAssetGUI.exe` in this repo — that is v1.0.4 and writes an older JSON schema; anything it exports fails to build again under the current game. |
| **Mappings** | `MotorTown721` for 0.7.21 (2026-12-22, Steam build 27589408; the current one), `MotorTown20261113` for the 2026-11-13 update (Steam build 26620253; only `MailBox_01_C` changed, no data table or game mode did, nothing to reserialize), `MotorTown20261112` for the 2026-11-12 update (Steam build 26597247; no struct changed, only six GameMode blueprints, DriveGameModeBP among them), `MotorTown20261111` for the 2026-11-11 update (Steam build 26547148; live dump merged over 720T6), `MotorTown720T6` for 0.7.20+T6 (2026-11-07; Arini's merge of the live dump over 721T1 -- a live dump alone lacks unloaded classes), `MotorTown721T1` for the 2026-11-02 update, `MotorTown720T1` for game 0.7.20 (`MotorTown719` for 0.7.19, `MotorTown718P1` for 0.7.18 tables). UAssetGUI resolves the name against `%LOCALAPPDATA%\UAssetGUI\Mappings\*.usmap`. Dump a fresh one after every game update. |
| **Engine version** | The game is **UE 5.5.4** (crash context `EngineVersion`, 0.7.20). The tools here pass `VER_UE5_4` and that works for these unversioned assets; Arini's injector uses `VER_UE5_5`. Cooking with the installed UE 5.5 matches the game. |
| **Packing** | `modp.bat <ModFolder>` — repak, then copy the pak into the game. |
| **New paks start off** | The game's own mod review (main menu **Mods [Review]**, state in `%LOCALAPPDATA%\MotorTown\Saved\Config\Windows\CustomPak.ini` `[CustomPakStateV2]`) mounts a pak it has not seen before only after the player enables it: `UserEnabled=False, ReviewPending=True`. A rebuilt pak under a known name stays enabled. A brand-new mod that "does nothing" in game: check that list first. |

```
D:\MT\UAssetGUI.exe tojson   <in.uasset> <out.json>   VER_UE5_4 MotorTown719
D:\MT\UAssetGUI.exe fromjson <in.json>   <out.uasset>           MotorTown719
```

Vanilla assets to diff against live in `D:\MT\Output\Exports\MotorTown\Content`
(FModel export of the current build).

### UAssetGUI fails silently. Always check.

It is a WinForms app. On error it writes **no output file, prints nothing, and
exits 0**. `subprocess.run(..., check=True)` will happily report success. The
only reliable test is whether the output file exists — and then whether reading
it back gives a `DataTableExport` rather than a `RawExport`. `RawExport` means
the parse failed (wrong usmap, or a malformed table) and the game will ignore
the rows.

Four things make it write nothing:

1. **An FName missing from the NameMap.** Every FName a row references must be
   in `NameMap`: row keys, enum values, struct types, gameplay tags, soft-path
   halves, and the `ArrayType`/`InnerType`/`ValueType` type names. Property
   *names* are not FNames here — unversioned assets get those from the usmap,
   which is why vanilla's NameMap has no `AirDragMultiplier` in it.
2. **A number-suffixed FName registered whole.** UE stores an FName as
   (base, number): `LSD_Clutch_2_100_40` is base `LSD_Clutch_2_100` plus 40, and
   only the base belongs in the map. Register the full string and the lookup
   misses. `EF6_4106` → `EF6`. A leading zero means it is *not* a number suffix,
   so `Cargos_01` stays whole.
3. **A duplicated property in a row.** Both part-row templates shipped with
   `BrakePower` twice; that alone killed the write.
4. **A property the current struct no longer has.** Diff a mod row's property
   names against a vanilla row before wondering why.

And one that fails *loudly nowhere*: `"ObjectPropertyData" in prop["$type"]` is
also true for `SoftObjectPropertyData`. Test the prefix, not the substring —
otherwise re-running a converter over an already-converted table silently
repoints every soft reference at `None`, and the file still builds fine.
`rebase.py` guards this by refusing to emit a table with fewer live references
than it read.

## What game 0.7.19 changed

Part references moved from **ObjectProperty** (a hard import, negative
`FPackageIndex`) to **SoftObjectProperty** (an `FSoftObjectPath` string):

```jsonc
// before                                    // after
{ "Name": "EngineAsset",                     { "Name": "EngineAsset",
  "$type": "…ObjectPropertyData…",             "$type": "…SoftObjectPropertyData…",
  "Value": -14 }                               "Value": { "AssetPath": {
                                                  "PackageName": "/Game/Cars/Parts/Engine/Kart_10HP",
                                                  "AssetName": "Kart_10HP" } } }
```

Affected: `EngineAsset`, `TransmissionAsset`, `LSDAsset` on `VehiclePartRow`,
and `TirePhysicsDataAsset` / `TirePhysicsDataAsset_BikeRear` inside
`MTVehiclePartTire`. Do not hardcode that list — read it off the current vanilla
table (`Rebase/rebase.py: soft_property_names`), because the next update will
convert something else.

Consequences:

- Vanilla `Engines.uasset` now has **7 imports**, not one per engine, and
  `CreateBeforeSerializationDependencies` is just `[-6]`. The old pattern of
  appending an asset import + a package import per part and pointing the row at
  the index is dead. Nothing to append, nothing to renumber.
- Part `.uasset` files themselves (`MHEngineDataAsset`, `MTTransmissionDataAsset`)
  are **unchanged** — the 128 engines and 99 transmissions in the mod still load.
  Only the tables that list them broke.
- Genuinely hard references still exist (aero/tire meshes, `QuadWheelMesh`), so
  a rebase still has to graft those imports across.

## After a game update (since 2026-11-07)

1. Mappings: set `[Mappings] Export=1` in `Binaries\Win64\mt_loader.ini`, start the game and **load into a save** (the
   loader waits for a world; the main menu is not enough), close it, set Export back to 0. Merge the dump over the
   previous usmap (a live dump lacks classes that were not loaded) and name it `MotorTown<ver>`.
2. `python DataTableFramework/update.py [--install]`: pulls vanilla straight from `MotorTown-Windows.pak` (repak with
   `MT_AES_KEY` from `D:\MTLiveMap\mt_paths.py`; no FModel), refreshes `D:\MT\Output\Exports` with a dated backup, and
   rebuilds every composite, the Decals composite and `DriveGameModeBP`. That one must never ship stale: the framework
   outranks vanilla and would undo the update's own changes to it. The framework does **not** ship `GameResource`
   (since 2026-11-19): its copy carried Arini's world map to players without the Arini Map, whose roads then sat
   shifted on the map view. Arini's own pak ships it (its bounds + the Decals redirect); rebuild that one with Arini.
3. `Rebase/reserialize.py` for anything whose class layout shifted (its diff names the classes).
4. `python SmokeFactory/run.py`, then repack `qxZap_SmokeFactory_P`: it ships a whole vanilla `DataAsset/FX` (plus a
   Snow wheel effect, 2026-11-27), which must not go stale either. It sorts after `qxZap_Arini_P` on purpose (renamed
   from `qxZap_A_` the same day, the user: "the same logic for snow"): Arini's `FX` points snow at her
   `P_Arini_SnowSpray`, a continuous tyre-smoke emitter the plugin's dust rules barely reach; ours is the dirt cloud
   tinted white, so snow dust behaves exactly like the approved dirt dust. The plugin's `[Dust]` scales all three.

Engine sounds in game follow `FlatEngines/game_audio.py`, measured with the SoundProbe plugin: pitch clamped 0.5-2,
the exhaust layer at `IdleExhaustRatio` (default 0.2) with the throttle shut, adjacent steps blended on a log-rpm
smoothstep. Previews go through it.

## Since 2 Nov 2026: own tables, not channels

This supersedes the channel files in the section below. MoreTuning, No Limits, Carbon, Teh's
Engines, Suspension Expansion and MoreAttachments ship their own tables as **adopted** tables
(`/Game/DataAsset/VehicleParts/VehicleParts_MoreTuning` and friends, listed in
`DataTableFramework/registry.json`), not `Ch0001..`. The framework still stubs the channels for
other mods. `DataTableFramework/convert_mod.py` converts a mod to this layout.

- **MoreTuning carries one extra asset:** `Sounds/CabinMasterSoundMix`, vanilla's cabin mix with its 5 kHz band raised
  from 0.5 to 0.85 and its top band from 0.1 to 0.6 (under `Sounds/`, which server paks drop).
- **ECU Tuning's sounds are their own pak** (2026-11-13, the user: "ECU tuning as a pack and as a plugin"):
  `qxZap_ECUTuning_P` holds the turbo flutter `Sounds/Vehicle/Intake/QX_Flutter_Shot` (a friend's sound, used with
  their OK) and the supercharger whine `MoreTuning/Sounds/SW_QX_BlowerWhine`. They kept their package paths when they
  moved out of MoreTuning, so a cooked asset was not renamed and the plugin's paths did not change. The plugin works
  without the pak and plays no flutter or whine; the whine falls back to Teh's `hellcathigh` when that pack is in.
- **Suspension Tuning is its own mod** (2026-11-09, the user's call: not MoreTuning, not ECU Tuning; renamed from
  Suspension Visuals the same day -- the pak and `/Game/SuspensionVisuals/` keep the old name). Plugin
  `SuspensionTuning` (`suspension_tuning.ini`) + pak `qxZap_SuspensionVisuals_P`: Arini's meshes under `/Game/SuspensionVisuals/` and the
  kits in their own adopted table `VehicleParts_SuspensionTuning` (until 2026-11-19 rtwin's Slot01, which
  Overlord HX8 1.0.2 now ships and outranks us in; no composite copy). `BrakeKits/run.py` (after `channels.py` and `NewEngines/synth.py`) writes there:
  - **Big Brake Kits are Brake Pads parts** `C0001_BBK320/360/400`, open to every class: a bigger disc heats less,
    cools more, fades later, wears less. The 18 earlier BrakePower rows `C0001_BBK<mm>_<Colour>` stay hidden (save
    keys); the plugin prefers the pad row when a car still wears an old one. Disc size is a share of the tyre radius.
  - **Paint**: an entry on the Paint screen is greyed out unless a mesh on the car has a material slot of that name.
    So the plugin adds `QX_*` to `MTVehicle.ColorSlots` and `Customization.BodyColors`, makes the names with
    `Conv_StringToName` (no table registers them), and renames its meshes' slots in memory. Entries: Brake Caliper,
    Brake Disc, Suspension (the spring: `SM_Coilover` slot 0 "Spring", 1 "Damper"), Dampers, Wheel Spacer, Lug
    Nuts, Knuckle & Arms, Drive Shaft. Read slot order off the asset, never guess it.
  - **Tuning > Brakes & Suspension** (a menu button, its own page; the user wants the menu buttons first): per axle
    (`1, 2, ...`, `*` = driven) brake position, spacer length, upper and lower mount inboard/height, coilover top
    and size, lower arm pivot, +-100 cm. Stored on the car like Custom Plates' design (`QXS<axle><A-E>`, 24 bits
    each), so it saves with the car and syncs to players with the plugin. The click is polled every tick.
  - Plugin-made components are `neverCull` (`mt_plugin.hpp`): the maps' cull-distance volumes dropped small meshes
    (brakes, flames, plates) a little way off.
- **Marine parts** (`MarineParts/run.py`, 2026-11-11): a Cat 3512C for Arini's tug and a MaK 8M32C for the ship, each
  with its own ahead / neutral / astern gearbox (same ratio both ways), `VehicleKeys` limited to that boat. Run after
  `NewEngines/synth.py`, then FuelRealism and EngineTags. The Boats plugin pushes with rpm/limit squared, so the
  engine's inertia is what makes a ship slow to get going. The small boats (2026-11-12: tender, fishing boat,
  speedboat) run petrol outboards / sterndrives (`petrol()`, LS3 reference, car torque scale), three per boat with
  their own gear; tag new ones `Boat` in `EngineTags/tags.json`, which otherwise guesses Car from the name.
- **Engine specs** (`EngineSpecs/specs.py`, 2026-11-12): cylinders, litres and layout for every combustion engine row;
  `python specs.py` writes ECU Tuning's `engine_specs.inc` (rebuild the plugins), and its demo fails on a tagged
  engine with no spec. Add a row there with every new engine: flames take their size and rhythm from it.
- **Plugins read MoreTuning, they do not need it.** Row names are the metadata: ECU Tuning takes
  the supercharger stage from an intake row called `Supercharger*`. Without the plugin those are
  plain intakes, and without the sounds the plugin plays nothing and carries on.
- **Plugin settings** live in `Binaries\Win64\plugins\<plugin>.ini` and are created on first
  launch, so no ini ships. `[General] Disabled=1` stops a plugin starting. `mt_loader.ini` stays
  in `Win64`: `[General] Logging=1` turns logs on (off, no log file is created) and
  `[Mappings] Export=1` writes a usmap, needed again after every game update.
- **`[General] Disabled=1` does not make a client vanilla.** Capitalist's cargo table is listed
  by the framework pak, so `Cargos` still differs from a vanilla server's. On your own server
  use `bAllowCargoMismatch`, or give it the same data. Never fake the check.
- **Cooking sounds:** the game is UE 5.5 (an earlier note here said 5.4 and called cooking blocked; it is not,
  `FlatEngines/cook` ships cooked sets). The supercharger whine is still Teh's `hellcathigh` with a 1400 Hz
  high-pass taking the V8 off.
- **Cooking a material** (ECU Tuning's 3D flames, `FlameModels/`, 2026-11-22): the SoundCook project has
  `bShareMaterialShaderCode=False`, so a cooked material carries its own shaders. With the default (shared), they
  land in the project's ShaderArchive, which no mod pak ships, and the game draws nothing. The game is SM5 only.
- Vanilla's real numbers are worth reading: `TurboWhistle_01_High` is 96 kHz, so it survives
  being pitched down; mod sounds top out at 48 kHz.

## 0.7.20: everything ships as DataTableFramework channels

> **Superseded (checked 2026-11-21):** the framework ships no channels or stubs any more, only registered
> tables (`registry.json` "adopted"). A `DataTableFramework/<Composite>/ChNNNN` file is listed by nothing and the
> game never sees it -- CB Radio's handheld item shipped that way and was missing from the shop. Ship an own table
> and register it, then rebuild the framework (`python DataTableFramework/run.py <Composite>`).
> Build that table on a **plain** vanilla table (`Items_Etc`, not `Items`): `framework.make_table` keeps the
> source's class, and a table made from a composite is a `CompositeDataTable` with no rows of its own -- it loads
> empty. A shop's menu is the vendor blueprint's `MTVendorComponent.SellItems` (ship the vendor, e.g.
> `Characters/NPC/Vendor_TechStore`). The baked `RawAssets/ItemSellers_<map>.json` does not drive it: on 12-21 a
> Boater Town item added there at 24 sellers showed nowhere. The 11-21 note saying otherwise was confounded.

Since 0.7.20 no pak in this repo ships a part table. `DataTableFramework/run.py`
ships every composite the game has (14: VehicleParts, Vehicles, Items, Cargos,
CharacterBodyParts, Buildings, Buffs, Emotes, four `DT_Voice_*`, HelpText,
RichImageAll2 -- discovered by scanning, not listed) with its vanilla parents,
then the tables other mods already add (`registry.json` "adopted"), then
`Ch0001..Ch1000`. A mod ships only `/Game/DataTableFramework/<Composite>/ChNNNN`.
Later parents win a same-named row, so channel number is priority.

```
python Rebase/motorworks.py        # only when Maja releases: her edits -> old/0.7.19/motorworks_deltas.json
python DataTableFramework/run.py   # AAAA_DataTableFramework_P: composites + 14,000 stubs
python Rebase/channels.py          # VehicleParts Ch0001 MoreTuning, Ch0002 No Limits, Ch0003 Carbon
python TehEngines/run.py           # Teh's 16 engines -> Z_TehsEngineSoundPack_P, Ch0004
python SuspensionExpansion/run.py  # 57 suspension parts + its cost/mass edits -> Z_SuspensionExpansion_P, Ch0005
python MoreAttachments/channel.py  # Items Ch0001 + both Vendor_Garage copies
```

- **One framework pak, mounting first** (`AAAA_`), so any mod's channel file
  beats its stub. The price: a mod that still ships its own composite copy
  beats the framework and switches every channel off. Overlord, Proxy's wheels
  and cargo, VehicleLabs and Detail Works all did in 0.7.19; their tables are
  adopted (`registry.json`), so dropping the copy is all they need -- and their
  0.7.19 copies lack 0.7.20's Horns/RoofRacks/CargoBedAttachments anyway.
- **Channels are `Ch0001`, never `Ch_0001`**: `Ch_1000` is FName (`Ch`, 1000).
  Equal length is also what lets one built stub be cloned by byte swap.
- **One mod, one channel file.** Rows from different source tables share one
  import table (`channels.combine` grafts each source's hard refs across), and
  the build fails on a row name defined twice. An own row whose name vanilla now
  has in *any* parent is dropped: 0.7.20 moved the taxi/bus/limo licences from
  VehicleParts0 into License, and our 0.7.19 copies would have shadowed them.
- **Old row names stay.** Saves key parts by row name; the `C<NNNN>_` prefix is
  for rows added from now on.
- **The `No_*` mesh-less parts are retired** (`channels.RETIRED`, 2026-10-30): VehicleLabs
  makes those seven body types uninstallable instead (`vehicle_mod/tables.py` `OPTIONAL`).
- The mod's 0.7.19 tables live in `Rebase/old/0.7.19/` as migration input only.
  `rebuild.py`, `compat.py` and the `main()`s of RemoveReq/CarbonParts still write
  whole tables -- the pre-0.7.20 route below; don't ship their output.
- **Maja's Trailer Works is required since 2026-11-18.** Its V8 (0.7.20) ships the hitch hook, the MMW
  winches and `TaxiLicense2` in its own `VehicleParts0`, which our adopted table would outrank, so
  `TrailerWorks/run.py` (run last, after everything that writes `VehicleParts_MoreTuning`) drops those 7 rows
  and the hitch mesh from MoreTuning. Our copies of vanilla rows stay: they carry the gate stripping and
  matched her values. The paragraph below is the history.
- **Motor Works ships inside MoreTuning.** Her 7 rows are in its own tables, the
  hitch mesh is in `qxZap_MoreTuning_P/Cars/Parts/TrailerHitch`, and her edits to
  vanilla rows are kept as a per-property diff against 0.7.19 vanilla
  (`motorworks.py`) and applied onto 0.7.20 vanilla -- never her frozen tables,
  which would undo 0.7.20's balance. Her mesh refs are stored by asset path, not
  import index, and re-resolved against the target table.
- **No override channel on `Wheels`.** It would sit above Maja's Mo Wheel Works
  and put vanilla meshes back on her 93 rows. With channels the old ZZb wheel
  compat pak is unnecessary: carbon wheel twins are new rows.
- **Which wheels a vehicle is offered is decided by mesh slots, not gates.** Each axle asks for one slot kind
  (Left/Right, DRW, Quad, Rear) and the panel lists only rows that fill it; vanilla fills Left/Right only. 0.7.19's
  `make_universal` (8d47b3206) filled the rest in our Wheels tables; 0.7.20 ships vanilla Wheels as it is, so the
  `WheelSizeUnlimited` plugin (was CustomWheelScale) fills empty slots in memory (and clears the gates) on every table. Symptom when it is
  missing: a vehicle lists only the rows that fill every slot (2026-11-08, the Biceps saw only the pack wheels).
- **Paint on foreign cars** (`paint.py`): a part paints where its mesh slot uses
  `M_Body`, but 388/413 AeroParts rows have no `ColorSlots` and rely on the
  slot name matching the car's. No Limits and Carbon give such parts one
  `ColorSlot` per `M_Body` slot. MoreAttachments turns the same into
  `AttachmentPaintSlots` (the 0.7.20 metallic/roughness sliders) and goes
  further: with no `M_Body` slot, every non-light slot is painted, because
  vanilla's antenna paints a plain `M_Gray` slot -- the attachment paint system
  supplies its own material, so palette-only body parts (Duro bumpers) paint too.
- **Generated attachment actors never use the lamp template.** A bumper with
  built-in lights (Duro 02/03, Duro bull bars) is still a bumper; the mesh test
  for `M_HeadLight` made them lamps with a dead ToggleLight/ChangeLightMode.
- **0.7.20 changed the part assets too.** `MHTransmissionProperty` split
  `AutoShiftComportRPM` into `_Gasoline`/`_Diesel` (vanilla's rule: old <= 2500
  went to diesel with gasoline 3500, else to gasoline with diesel 2300), which
  made all 99 mod transmissions "Corrupt data found" in game. `reserialize.py`
  migrates them (`FIELD_MIGRATIONS`). `TransmissionGenerator`'s template still
  has the old field -- regenerate it from a 0.7.20 box before generating again.
- **Class layout shifts** (`reserialize.py`): unversioned properties are stored
  by index, so a property removed mid-class shifts everything after it. 0.7.20
  removed `MTInteractableComponent.bUseServerOnPreInteraction`, which made all
  713 attachment actors read raw. The tool diffs the usmaps and round-trips
  only assets exporting a shifted class -- including a class whose own list is
  unchanged but which holds a shifted struct (that is how the transmissions
  hid: `MTTransmissionDataAsset` itself did not change).
- 0.7.20 moved the turbo's seven flat fields into `Gasoline`/`Diesel`
  sub-structs. `rebase.reshape` copies a moved field into every sub-struct that
  has it (what vanilla did to its stock turbos) and fails on one with no home.
- Wheel radius tuning (0.8-1.2) is native: `GarageTuningWidget` builds the
  sliders in code and no asset carries the range. Not a pak change.

## Build order (pre-0.7.20)

The three row tools run in sequence, and the order matters:

```
python Rebase/rebuild.py         # 1. onto the new vanilla  (reverts stripping)
python Rebase/compat.py          # 2. fold Maja's Motor Works in  (see below)
python RemoveReq/run.py          # 3. strip vehicle gates   (re-applies it)
python RemoveReq/run.py --nolimits   # 4. any body part on any car -> xNoLimits pak
python CarbonParts/run.py        # 5. carbon twins -> yCarbon pak
python CarbonParts/run.py --wheelworks   # 6. Wheel Works compat -> ZZb pak
modp.bat qxZap_MoreTuning_P
modp.bat qxZap_MoreTuning_xNoLimits_P
modp.bat qxZap_MoreTuning_yCarbon_P
modp.bat ZZb_qxZap_MoreTuning_yWheelWorksCarbon_P
```

Step 2 has to come before 3-5: it writes into MoreTuning's own tables, and
everything after builds on them.

Pak names decide load order (alphabetical, last wins), which is what the `x` and
`y` prefixes are for: `_P` < `x`NoLimits < `y`Carbon. Each later pak's AeroParts
is built from the one before it, so overriding never loses rows.

**The sort is case-insensitive.** UE compares pak names with `FString::operator<`,
which is `Stricmp`, so lowercase does *not* beat uppercase. `qxZap_Wheels_P`
looks like it wins over `ZZb_qxZap_MoreTuning_yWheelWorksCarbon_P` under ASCII
and loses under the rule the game uses — that shipped, and a 152 KB carbon table
silently overrode 373 MB of resized wheels. Only the tell was odd: one of three
paks worked, and it was the one whose name won either way.

Check a name against the paks that ship the *same table*, comparing
case-insensitively, not against a list written from memory — the list is what
was wrong. `WheelWorkshop/run.py:check_order()` does it by reading the folder.

`rebuild.py` keeps *vanilla's* version of any row both sides have, which is what
picks up balance changes — and also what puts back every restriction RemoveReq
took out. So RemoveReq always runs after it, and CarbonParts after that, since
it builds on the finished AeroParts.

`Rebase/pipeline.py` is the shared plumbing: export → transform rows → build →
read back → `verify.py` → install. All three tools go through `build_table`,
which reads a table from the mod folder if it is already there and from the
vanilla export otherwise. Intermediates land in `Rebase/work/` (gitignored).

| | |
|---|---|
| `Rebase/rebase.py` | The 0.7.19 conversion. `python rebase.py demo` self-checks. |
| `Rebase/rebuild.py` | Table list, `CURRENT_MAPPINGS` / `PREVIOUS_MAPPINGS`. |
| `Rebase/verify.py` | DataTable parse, no stray hard part imports, every referenced package ships. |
| `Rebase/old/` | `*.pre719.json` snapshots of the tables as they were before the migration. Archive only — nothing builds from them. |

After a game update, set `CURRENT_MAPPINGS` to the new usmap and
`PREVIOUS_MAPPINGS` to the one the mod folder was last built with; between
updates they are the same and a rebuild is a no-op.

## Stripping requirements, and carbon parts

`RemoveReq/run.py` clears `VehicleTypes`, `TruckClasses`,
`OverrideAllowedVehicleKeys` and empties `VehicleRowGameplayTagQuery` on every
row, so any vehicle can fit any part — and any vehicle can buy any licence. It
leaves `VehicleKeys` alone; the shipped tables kept those. Default tables are the
three `License*` ones plus `VehicleParts0`.

`--nolimits` adds `VehicleKeys` to that set and writes AeroParts + Headlights
into `qxZap_MoreTuning_xNoLimits_P`. `VehicleKeys` is the per-car lock, so
clearing it is what lets any bumper or headlight go on any vehicle — the meshes
will not always sit right, which is why it is a separate pak.

It also renames every part whose display name is just `#1`, `#2`… Those come
from the game's string tables (namespace `AeroParts`, key `Vista_Bonnet_01_Name`)
and read fine in vanilla, where only the one car that fits them ever lists them;
with the lock gone every car lists all of them and the menu is a wall of `#1`.
The row key already carries car and variant, so the name becomes
`Vista Bonnet 01`. Parts with a real name (`Voltex Bumper`, `Type-A`) have no `#`
and are left as they are.

To change a name you must replace the whole property with
`pipeline.name_property` — a culture-invariant literal with `Namespace` and the
key `Value` set to null. Editing `CultureInvariantString` alone does nothing:
that field is only the fallback source string, and the string-table lookup wins.

`CarbonParts/run.py` adds a `<id>_Carbon` twin per row at half the mass and
650c/kg, into `qxZap_MoreTuning_yCarbon_P`. Carbon body kits are meant to fit
anything, so unlike RemoveReq it also clears `VehicleKeys` — on the originals as
well as the twins, which is what the shipped pak did. It carries the `#n` rename
too: it sorts after xNoLimits and overrides the same tables, so without it
packing carbon would put the `#1` names back. Both tools are rerunnable;
CarbonParts drops existing `_Carbon` rows before regenerating.

### Maja's Motor Works is a hard dependency

MoreTuning is built on Motor Works and ships its content, deliberately: it sends
people to the mod this one is founded on. `Rebase/compat.py` folds its
AeroParts, Engines, Transmissions and VehicleParts0 into MoreTuning's own tables
— its rows win where both touch the same part, MoreTuning's extra rows go on
top, and the vehicle gates are re-stripped because the merge hands its rows back.

Without it, `qxZap_MoreTuning_P` sorts after `MajasMotorWorks…` and discards its
tables whole, so the parts it adds vanish — `TrailerHitch_Hook`, `Winch_06_MMW`
and `Winch_Tow_05_MMW` among them. That reads in game as the winches being
broken.

This is why the merge goes *into* MoreTuning rather than a separate pak: a pak
mounting after MoreTuning also mounts after xNoLimits and yCarbon and would
override them, costing the carbon body parts. Merged in, those two are built
from the merged tables and inherit it.

Refresh its tables from its pak — no FModel needed:

```
D:\MT\PakMerge\repak.exe unpack -o <dir> "<Paks>\MajasMotorWorksV7.1-7.19_P.pak"
```

then copy `DataAsset/VehicleParts/*` into `MajasMotorWorksV7.1-7.19_P/MotorTown/Content/`.

### repak and Oodle

repak refuses Oodle-compressed paks with "failed to fetch oodle" unless
`oo2core_9_win64.dll` sits **next to its own exe** — not the working directory,
not PATH. `D:\MT\PakMerge\repak.exe` has it, and its SHA-256 matches the one the
loader expects (`6f5d41a7…f457`), so that copy works offline. Use it for any
mod pak. The game's own `MotorTown-Windows.pak` is AES-encrypted on top of that
and the key files in `D:\MT\aes` are empty, so vanilla still has to come from an
FModel export.

### Maja's Mo Wheel Works compat

`CarbonParts/run.py --wheelworks` builds `ZZb_qxZap_MoreTuning_yWheelWorksCarbon_P`
from her Wheels table instead of vanilla. Her table is **not** just an unlock —
it repoints all 93 rows at her replacement meshes and adds colour slots (84 rows)
and decal slots (75). Our vanilla-based carbon Wheels mounts after hers and would
throw all of that away, so the compat exists to put the carbon twins on top of
*her* rows and mount last.

Refreshing her table when she updates: FModel-export
`MotorTown/Content/DataAsset/VehicleParts/Wheels.uasset` + `.uexp` from her pak
to `MajasMoWheelWorksV5.1-7.19_P/MotorTown/Content/DataAsset/VehicleParts/`
(rename the folder to match her version). `repak` cannot do this — her pak is
Oodle-compressed and repak 0.2.2's loader wants to fetch a DLL from an online
index; the `oo2core_9_win64.dll` copies under `D:\MT` are a different build and
it ignores them.

**Export into that folder, not into `D:\MT\Output\Exports`** — an FModel export
clears its output directory, which will wipe the vanilla tables everything else
is built from. This has bitten twice: once taking out
`DataAsset/VehicleParts/`, once taking out all of `DataAsset/` except the two
files being exported. If a tool suddenly reports "could not read vanilla ..." or
silently stops rebasing, check that folder first.

Empty a `GameplayTagQuery` in place rather than substituting a hand-built struct
— the result then matches an unrestricted vanilla row exactly, whatever shape the
current game uses.

The vanilla `License.uasset` in the export was edited in place at one point;
`License.uasset.bak` next to it is the pristine copy. RemoveReq reads vanilla
directly, so make sure that file is the real thing.

## Generators

Both follow the same shape: fresh vanilla table as the base, a row template, one
`.uasset` per part, rows appended with soft paths and their FNames registered.

| | |
|---|---|
| `TransmissionGenerator/` | `tras_s.json` (99 boxes) → `run.py` → `Transmissions.json` + `new_trans/*.uasset`. Driven by `transmissions.bat`, which builds the table and moves everything into the mod. |
| `ElectricMotors/` | `motors.json` (EV entries) → `run.py` → `Engines.json`, on top of `EnginesIN.json`. |

`EnginesIN.json` is the mod's engine table **minus** the EV rows the script adds
— regenerate it from `Rebase/work/Engines.json` after a game update, dropping
rows whose name starts with `EV`. There is no generator for the other ~90 mod
engines any more (`NewEnginesFramework/run.py` is empty in git), so that table is
only maintainable by rebasing.

Templates (`NEW_TRANSMISSION.json`, `NEW_ENGINE.json`, `Electric_670HP.json`,
`tranmission_part.json`) are rebased vanilla assets/rows. Regenerate them from a
current vanilla export rather than hand-patching; `.pre719` copies of the old
ones are next to them.

### Transmission `Type` vs `ClutchType`

Two separate enums, and vanilla sets both where it matters:

- `ClutchType` (`EMTTransmissionClutchType`): `MultiPlateClutch`, `TorqueConvertorV2`
- `Type` (`EMTTransmissionType`): `CVT`, `EatonFuller13`, `EatonFuller18`

`Type` is what gives a box its shift model — the range + splitter handling on the
Eaton twin-countershaft gearboxes. Leave it unset and an 18-speed is just 18
sequential gears. Set it with `"type": "EatonFuller18"` on the entry in
`tras_s.json`. The gear list has to match vanilla's layout for it: reverses, `N`,
two crawlers, then eight L/H splits (23 entries, `DefaultGearIndex` 4).

## MoreAttachments

### `Items_AttachmentPart` is keyed by row name, not by position

Rows carry no numeric id. The DataTable row name *is* the key — `Attachment_
ZinoHeadlight_03` — and that is what a save stores. This is why the game can add
attachments in an update without repainting everyone's vehicles, and it is worth
knowing before panicking about order the way this repo once did.

So **removing or renaming a row is the breaking change**, not moving one. A row
that disappears takes it off every vehicle wearing it. Adding is free; reordering
is cosmetic.

Verified rather than assumed, and the checking is the useful part: read the row
names out of the table at every commit that touched it and compare sets, not
positions. Across this repo's whole history no row has ever been removed or
renamed — the 0.7.19 migration added 46 and dropped none — with one exception,
the `Attachment_qxWinch` test row, which shipped briefly and was then deleted.

Reordering was still reverted, because a diff nobody can justify is not worth
carrying, and menu position is a vendor concern.

### Cloning a row drags the donor's name with it

Three times now, in three tables. A row's display name is a string table lookup,
not a string: clone the row and every copy resolves to the donor's entry, so
fifteen sizes of a rim all read "Tavan" and 138 attachments all read "Round
Light 01". Setting the obvious field does not help either, because the field the
UI reads is usually not the one called `Name`.

    Items_AttachmentPart   the shop reads ItemNameTexts.Texts, not ItemName
    Wheels                 the shop reads Name2.Texts, and Name is empty
    engines                Name, and NewEngines already does it correctly

The fix is the same everywhere and it is what the engine rows already do: clear
the lookup and put the string in directly.

    HistoryType  StringTableEntry -> None
    TableId      /Game/.../SomeTable -> None
    Value        the key -> None
    Flags        -> CultureInvariant
    CultureInvariantString -> the text you want

Set it in every name field the row has rather than guessing which one is read.
And a cloned *asset* has the same problem in a different shape: its export keeps
the donor's object name, so package.object disagrees and the row resolves to
nothing at all -- that one shows up as a part with no stats.

### An attachment actor, and what makes a lamp work

An attachment is a `BlueprintGeneratedClass` actor with an SCS carrying
`DefaultSceneRoot`, `Scene`, a `StaticMeshComponent`, a `SpotLightComponent`,
`MTLightControlComponent` and `MTInteractableComponent`. All 585 carry all of it,
because they all come from one template.

What separates a working lamp from a dead one is **`InteractionParams`** on the
interactable: `ToggleLight`, `ChangeLightMode`, `ChangeLightColor`. Without them
a light cannot be switched, so it can only sit on — which is why every painted
part used to glow. It is not `MTLightControlComponent.LightIntensity`; vanilla's
own light attachments set nothing at all on that component.

The donor to copy is the game's own, `Objects/VehicleAttachment/Light_01..15` —
first party and already 0.7.19, so nothing to migrate. They differ a lot: 5 to
200 lumens, `AttenuationRadius` unset to 1500. `Light_05` is the bright one and
is what `LIGHT_PROFILE.json` is harvested from. `Light_01` reads as a glow
because it sets no attenuation radius at all and falls back to 1000.

Enum entries are FNames. `ToggleLight` has to reach the NameMap or the write
drops the interactions silently — `reallights.names_in` collects enum and name
property *values*, not just property names.

### Mesh offset vs light offset

Car part meshes are authored in **vehicle space** — a Zino headlight's geometry
sits at X=199 because that is where it lives on the car. `run.py`'s
`get_x_bounding` reads `ExtendedBounds.Origin` and the actor shifts the mesh
component by `-origin` so the geometry lands on the attachment point.

That offset must **not** be given to a light. A spot light is a point with no
geometry to cancel, so the same number just moves the lamp two metres behind and
half a metre under the car. They share a sentinel in the old templates and that
was the bug. Mesh gets `-0.96961..3`, the lamp gets `-0.96971..3`, filled with
the mesh's half depth so the beam starts at the lens face.

`migrate_templates.py` re-derives templates from a *built* actor, whose offsets
are one Neo spoiler's real numbers, so every migration silently ate the
sentinels. It now puts them back — check they survive after any regeneration.

### Which parts are lamps is a question for the mesh

A mesh section painted `M_HeadLight` is a lamp; anything else is trim. That is
how `Micky_Light_L` — a wheel arch cover with nothing but `M_Palette` — stays
dark without being on a hand-kept list. `ACTOR_TEMPLATE_LIGHT.json` is picked on
that basis at generation time, and `reallights.py` uses the same test when
repairing built actors, so the two cannot drift.

### 0.7.20 native paint and light sections (proven in `MoreAttachments/lab/`)

- **The paint system paints the mesh's own material** in the slot an
  `AttachmentPaintSlots` entry names, and only one with a `Color` parameter
  (`M_Body`, `M_Gray`). An actor `OverrideMaterials` is invisible to it, and
  `M_PaintableMetal` has no `Color` at all -- it was only ever tinted through
  `ChangeLightColor`. So: slot already `M_Body` → drop the actor override on it;
  slot `M_Palette` (most car parts, and a *shared vanilla mesh*) → give the part
  its own mesh copy under `MA_Parts/` with that slot swapped to `M_Gray` and
  repoint the actor. Never edit the shared mesh: it repaints the car.
  Only for **body parts**: a mesh vanilla's `AeroParts` lists, plus the Duro/Muhan
  bull bars (`native.palette_paints`). A palette-only prop (Gunthoo cargo boxes, roof
  racks, inventories, control panels) keeps its pristine actor: its palette colours
  are its look -- logos, tyre, sticker -- and `M_Gray` wiped them out.
- **Lamp sections** (`M_HeadLight`, `M_TailLight`, `M_TurnSignalLight`,
  `M_ReverseLight`) are the *car's* materials, driven by the car's own light
  system; on an attachment they go `M_AttachmentLight` (positional
  `OverrideMaterials`, null for body slots) with Toggle / Mode / Color.
- **One mode per attachment.** Interaction entries carry no target, so the game
  applies Toggle / Mode / Color to every `MTLightControlComponent` on the actor
  (vanilla `Light_09_Blinker` has two controls, one control set). Mode is stored
  natively -- not on the controls, not in `Net_Parts`. Per-section control is
  the `AttachmentTweaks` loader plugin (was `MoreAttachments`; works on any attachment, settings
  kept on the car's customisation list, not in an ini): one control per section, labelled lines
  (`Toggle <S>`, `<S> Mode`, `<S> Color`; a colour line may name a group,
  `Signal Color` → every section ending in "Signal").
- **A wheel never paints whole.** `M_Palette` on a wheel is the tyre too, so wheels
  never get the `M_Gray` copy. Paint comes from the rim sections (`Wheel_01/02`,
  lines `Rim` or `Rim 1`/`Rim 2`): in the game's own mesh (all 0.7.20 wheels), else
  named from Maja's Wheel Works table (`native.wheelworks_sections`), which paint once
  her meshes are installed at the vanilla paths and do nothing until then. A wheel in
  neither gets no paint. Refresh her table and rebuild when she releases.
  Wheel Works V6 (2026-11-05, for 0.7.20) is staged in `MajasMoWheelWorksV6-7.20_P/` (her Wheels table + string
  table, unpacked with repak -- her pak is no longer a problem for it); 121 rows, the 28 new ones all 0.7.20's own
  wheels. It replaces vanilla `Wheels` (a parent, not a composite), so channels keep working. Installed: Standard
  (WheelSizeUnlimited unlocks anyway).
- A light control is a **root** SCS node (`RootNodes` + `AllNodes`), not a
  child of the scene root -- cloning one means registering it there.

## Hosting this mod on a dedicated server

A modded client cannot join a vanilla server, and it cannot join a modded one
either unless the server carries the same data. Full recipe in
[docs/SERVER_DEPLOY.md](docs/SERVER_DEPLOY.md). The parts that are easy to get
wrong:

- **The client paks cannot be copied over as they are.** Motor Town cooks its
  content twice; a client pak on a server gives exit code 3, before any log
  output. Strip the art and it loads: keep `DataTableFramework`, `DataAsset`
  and `Cars/Parts`, drop **`Sound`**. A client-cooked `SoundWave` is fatal on
  the server — `Serial size mismatch: Got 62, Expected 134` — and this mod
  carries 985 sound files, so the sounds are the whole problem.
- **`Z_TehsEngineSoundPack_P.pak` is not just sounds**: it carries Teh's 16
  engines in the `VehicleParts` channel. Strip its sounds, keep its channel.
- **The framework pak goes on whole.** Its `DataTableFramework/**` holds all
  14000 channel files *and* the 14 composites; the stripped version was
  missing six of them and the client's `Items` set differed because of it.
  - **The mod ships no balance ini.** `LargeEngineFuelConsumption` used to be
    0.04 in the mod's `MotorTown/Config/DefaultMotorTownBalance.ini` against
      vanilla's 0.08, and that one number was what made a modded client refuse
      to join a vanilla server. The ini was removed from the pak (and from the
      repo) on 2026-10-29: the mod now ships vanilla balance data, so the
      balance data matches any vanilla server's. The server deploy no longer
      copies a balance ini either - it runs the vanilla one.
    The fuel it gave is kept on the engines instead: `FuelRealism/run.py`
    halves `FuelConsumption` on every shipped `EngineType` Large engine (48,
    including the 9 vanilla Large ones the mod already overrides), which is
    the same burn at vanilla's 0.08. Rerunnable: it computes from scratch.
  - **`bAllowBalanceTableMismatch: false` makes a server unjoinable for
    anyone.** Client-vanilla and server-vanilla balance tables differ in the
    payment rows, so a vanilla client is refused too.
- **Plugins on the server (tested 2026-11-03, build B1147):** loader and every plugin start
  fine; the server's log is `Saved\ServerLog\motortown.log`, `-abslog` writes nothing. MTNet
  stays off there (`[General] Disabled=1` in `mt_net.ini`): it does nothing useful on a server,
  and it leaves `MotorTown\Config\UserEngine.ini` pointing at localhost, which outlives the plugin
  and stops the server registering. The periodic leaderboard keep-alive failure is not MTNet: it
  happens with no plugin at all, with successes in between.
- **Shipping builds refuse cheat cvars.** Most `mh.*` economy variables are registered
  `ECVF_Cheat` (flag 1 in the `RegisterConsoleVariable` call), and a shipping build will not
  set those from a console command, `UserEngine.ini` or MTNet's config; only the flag-0 ones
  (`aISpeederSpawnRatio`, `cargoStackMaxVehicleHeight`) take that way. `capitalist_economy`
  writes the rest in memory (`findCvars`: name -> registration code -> the variable's data)
  and logs `N of N took`. Check names against the exe, not a template: 0.7.20 renamed the
  patrol payments to `...PaymentBase` / `...PaymentPerHour`, and the old names sit only in a
  "Cheat CVar from online config" list.
  Since 2026-11-13 the loader unlocks them for good (`mt_loader.ini [CVars] UnlockCheat=1`,
  the default). In `DllMain`, before the engine registers its variables, it applies two
  one-byte patches: the registration check `test al,1` and the setter's `and sil,1` become 0.
  After that a cheat cvar takes from `[ConsoleVariables]` like any other. Learnt from Balledk's
  CVar INI Unlocker (`winhttp.dll`); his setter pattern includes the `GetFlags` call, which
  the 11-12 build compiles differently, so ours starts after it. Both must match exactly once.
- **Proof it worked:** the server's log prints the row id it resolved the
  vehicle from — `Fortem(1068262)` on a vanilla server, `Fortem(1103752)` on
  ours. The id changed, so the server used *our* table.

A client whose data differs from the server's in a category the server
disallows is refused **by the client, before it connects** — the server's log
shows `players=0 conns=0`, no connection at all. That check is the game's own
and lives in native code.

## Conventions

- Windows paths are absolute and machine-specific throughout. That is deliberate;
  this is a one-machine toolchain, not a distributable.
- Non-trivial scripts carry a `demo` self-check (`python rebase.py demo`,
  `RemoveReq/run.py demo`, `CarbonParts/run.py demo`). Run them before a build.
- Back up a template before regenerating it (`*.pre719` here).
- Anything that changes row order in a table players have already built against
  is a breaking change to their saves, not a cosmetic one. Verify order against
  an earlier commit rather than assuming a change was positional-safe.
- Row tools take table names as arguments and default to their own list. None of
  them use `input.json`/`output.json` any more — that dance is gone.
