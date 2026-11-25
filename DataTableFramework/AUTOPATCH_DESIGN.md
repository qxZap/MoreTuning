# DataTable Framework Auto-Patch (plugin) -- design

A Plugin Loader plugin that finds the data tables your installed mods add and integrates them into the DataTable
Framework's composites, in memory, at startup. Generic: it names no mod, ships no file of anyone's, and works for any
mod that adds tables -- including mods that ship their own composite copy (which loses to the framework's `_99_P`).

## What it does

1. **Fingerprint** (like ZMTLoader): SHA-256 over the sorted list of `Content/Paks/*.pak` (name, size, mtime).
2. **Cache hit** (same SHA as `plugins/dtf_autopatch_cache.json`): apply the cached plan. **Miss**: build the plan, cache it.
3. **Plan** = for each of the framework's composites (`Items`, `Vehicles`, `VehicleParts`, `CharacterBodyParts`,
   `Decals`, `Buffs`, `Cargos`, ... -- found by scanning, as the framework itself does):
   - every loaded `DataTable` whose row struct equals the composite's, that is not a parent of it (directly or through a
     hub), and is not vanilla or the framework's own;
   - tables named as parents by a mod's own (losing) composite copy that are not loaded are **skipped and logged**
     ("listed, not present") -- never added.
   - order: after vanilla and the framework's registered tables; among additions, pak mount order (later wins, as UE
     would), so nothing that works today is overridden.
4. **Apply** (game thread, once the tables are loaded): extend the composite's `ParentTables` and call the
   composite's own `OnParentTablesUpdated(ValueSet)` so it rebuilds its rows the engine's way.

## Engine facts it rests on (client exe of 2026-11-16, re-found at runtime, never hard-coded)

- `ParentTables`: the composite's `TArray<UDataTable*>`, offset by reflection (`field_offset`), +0xb0 today.
- `OnParentTablesUpdated` = exe+3ccee90 (`(UCompositeDataTable*, int ChangeType)`), called with 1 by the composite's
  `Serialize` overrides (its vtable slots 27/28) right after loading parents; it calls `UpdateCachedRowMap` (exe+3cddf30,
  which carries the "Composite table '{0}' must h..." message). Found at runtime as the call after `mov edx,1` in the
  composite CDO's vtable slot 28.
- Array memory must be the engine's: the new `ParentTables` buffer comes from an engine function that fills an output
  array (`GetDataTableRowNames` on a table with enough rows: 8-byte elements, engine-allocated), then its entries are
  overwritten with table pointers and its count set. The old buffer is left alone (a few bytes, never freed by us).
  (`GMalloc` is exe+9c87ba8, but the allocator's slot layout is not proven, so it is not called.)

## Tests (the user, 11-25: "expectancy to something being created", not just the delta)

The SHA only decides whether to rescan; **tests check the plan is right**. The plugin writes the plan it applied to
`plugins/logs/DtfAutoPatch/plan_<sha>.json`: per composite, the parents before and after, the tables added, the tables
skipped (with the reason), and the row count before/after.

`tools/dtf_autopatch_test.py` (offline, pytest-style asserts, `python ... demo`):

1. **Planner unit tests** -- the planning logic is a pure function `plan(composites, tables, mount_order)` mirrored in
   Python (shared fixture JSON with the C++ side), with fixtures:
   - a mod table with the composite's row struct -> added; a different row struct -> not added;
   - a table already a parent (directly, or through a hub) -> not added twice;
   - a mod's own composite copy listing a missing table -> skipped, reported "listed, not present";
   - two mods adding to the same composite -> both, in mount order; vanilla and registered parents stay first;
   - a vanilla table / the framework's own -> never added.
2. **Plan-file checks** against a real run: every added table exists and has the composite's struct; no parent appears
   twice; vanilla parents unchanged and first; rows after >= rows before; every skip has a reason.
3. **Expectation fixtures** per known setup ("with Slide's attachments installed, Items gains their two tables and
   CharacterBodyParts/Decals one each") -- stated as data, so a new mod or framework change shows up as a diff.
4. **Cache tests**: same pak set -> same SHA, plan reused; a pak added/removed/updated -> new SHA, rescan.

Generic on purpose, so the same planner can drive other patch kinds later (vehicle tables, resource tables).

## Release

Needs the Plugin Loader. The framework pak keeps working without it, just without the automatic additions. Page text
says what it does and nothing more; credits the DataTable Framework; names no mod.

## Results in game (ZMT Loader, 2026-11-25)

- **Engine hook found at runtime**: OnParentTablesUpdated at exe+0x3ccee90, ParentTables at +0xb0 (every run).
- **Proof run (13:57)** with a test framework that names no Slide table and without the SlideZone fix pak: pak
  indexes read in 39 ms (62 candidates), 21 of 24 loaded (the 3 failures were Biceps, switched off in Mods [Review],
  so not mounted), then **15 tables added**: Items +3 (rows 1,722 -> 1,769), VehicleParts +6 (2,742 -> 2,771),
  Vehicles +5 (208 -> 213), CharacterBodyParts +1 (239 -> 248). **5.4 ms on the game thread.**
- With the real framework (14:02): Biceps skipped as switched off, 7/7 loaded, 1 table the framework does not list
  (VehicleParts_ProxyCaravanWheels) added -- its rows already exist under the same names (2,771 -> 2,771).
- Costs: fingerprint < 1 ms, pak indexes ~40 ms and scan + plan ~30 ms on the plugin thread; loading 1.3-3.5 s spread
  over 20-asset batches; apply ~5 ms on the game thread.
- The early "3 of 53 loaded" run (12:01) was taken with the user's mods switched off -- unmounted paks.
- **Cache hit (14:57)**: a rerun with the same paks read "cache hit 0485ea..., 59 candidate path(s) from the cache"
  and skipped the pak indexes. (The run before it rescanned, rightly: BoaterTown_P.pak had been updated at 14:15.)
- **Dedicated server (autobench SZ, 14:52)**: a throwaway server copy with the no-Slide test framework and Slide's paks:
  19 candidates, 15 of 15 loaded, **14 tables added** to 4 composites: CharacterBodyParts 239 -> 248, Items 617 -> 664,
  VehicleParts 889 -> 918, Vehicles 176 -> 181. **Apply 5.6 ms.** The real server was not touched (config unchanged,
  copy deleted afterwards).
- Not yet: the fix-pak writer ("dump").
