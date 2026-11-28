# Performance night 2026-11-28 (03:02-09:00)

Same rules as 11-27: the vehicle savings stay off, all mods on, the saved city spot, Performance's 10 s fps lines.
Harness: scratchpad `xr/night28.py` (restores CustomPak.ini, the save, zmt_loader.ini and performance.ini), per-phase
means `xr/phases28.py`. Probe: plugins/hud_probe.cpp, new modes NAVAB, CANVAS, ECUAB.

## The minimap's navigation map does not depend on Arini's map

The minimap's live NavigationMapWidgetBP_C hidden for 40 s and shown for 40 s, alternately, four times each:

| session | shown | hidden | per frame |
|---|---|---|---|
| Arini on (mm_on) | 59.4 | 63.4 (+6.6%) | ~1.0 ms |
| Arini on (mm_on2) | 50.8 | 52.6 (+3.5%) | ~0.7 ms |
| Arini off (mm_off_census, 470k objects) | 77.2 | 83.5 (+8.2%) | ~1.0 ms |

About 1 ms a frame, with or without Arini: the cost is the game's own roads, not hers. Its paint (exe+597f540) walks
**every road link on the map every frame** (an array of 0xb0-byte nodes, each node's link list), tests each against
the minimap's view rectangle (FUN_1459aeec0) and appends the visible ones as line points (FUN_14595ae40 draws them).
No spatial culling. A fix would have to cache the paint (a retainer or invalidation box around the widget, or the
element list replayed), and the plugin API cannot make widgets. ~1 ms is not worth that. Parked.

(The first two "Arini off" probe runs, mm_off / mm_off2, did not have it off: 56 / 60 fps, like Arini on. Not explained;
set_off was the same call that worked in every later run. Only runs with a census are trusted for Arini on/off.)

## What Arini's map adds per frame (profiles 04:15 / 04:23, 150 s each)

| | fps | frame |
|---|---|---|
| Arini on | 58.2-61.8 (five sessions) | ~16.7 ms |
| Arini off | 79.3-83.3 (three sessions) | ~12.2 ms |

Census (03:46 / 03:51): 610k -> 470k objects. Arini adds 28,013 ReplicationGraph grid cells (+ as many dormancy
nodes), 10,658 World Partition streaming cells, 11,387 StaticMeshComponents, 6,533 StaticMeshActors, 4,734
MilitarySupplyBoxEmptySpawner_01_C, 4,811 MTInteractableComponents, 849 widget trees, 374 WB_Icon_Base_C.

Self time turned into ms per frame (on minus off):

| function | on | off | Arini adds |
|---|---|---|---|
| exe+1b59400 (a panel's ArrangeChildren: loops its children with the visibility filter) | 2.12 | 1.20 | **+0.92** |
| exe+19e0160 (Blueprint VM) | 0.84 | 0.42 | +0.42 |
| exe+1a91f90 (text/font) | 0.77 | 0.42 | +0.35 |
| exe+1b73910 / 1b59d10 (Slate) | 0.52 / 0.59 | 0.26 / 0.44 | +0.40 |
| exe+22970e0 (the trace tree walk) | 2.02 | 1.88 | +0.14 |

About 2 of her ~4.5 ms are Slate layout/paint, Blueprint and text; physics queries barely grow.

**Not UMG panels:** every live PanelWidget with 20+ children (CANVAS probe) is the same with and without her map (the
minimap's MapCanvasPanel 52 / 53). So the extra layout is native Slate or world-space widgets, not a big UMG canvas.

## Streaming and replication settings: nothing (cvar bench, 04:27-04:34, Arini on)

| variable | value (was) | median |
|---|---|---|
| wp.Runtime.UpdateStreaming.EnableAsyncUpdate | 1 (0) | +0.8% (-3, +1) |
| wp.Runtime.UpdateStreaming.EnableOptimization | 1 (1, already on) | +1.4% |
| wp.Runtime.UpdateStreaming.LocationQuantization | 10000 (400) | -0.2% (-5, -0) |
| Net.RepGraph.Pause | 1 (0) | +2.1% (+2, -1) |

Her 10.7k streaming cells and 28k RepGraph cells are not what costs: the streaming update and the replication graph
are noise.

## Two profilers, two answers -- and the in-process one was right

gt_profile.py (outside the game, ~8 samples/s) and an in-process sampler (probe TRACEWHO: suspends the game thread
every ~2.5 ms, proper `RtlVirtualUnwind`, ~35k samples per 90 s) were run **at the same time, on the same thread**
(the one named GameThread, which is also the loader's game thread). They do not overlap at all:

| | gt_profile top self | in-process top self |
|---|---|---|
| 05:56 | exe+22970e0 21.6%, 1b59400 7.3%, 20103a0 6.4% | exe+4445410 9.1%, 4427d70 8.4%, 443c5d0 3.9% |
| 06:16 | exe+22970e0 14.4%, 1b59400 7.5%, 2495120 5.6% | exe+4445410 9.0%, 4427d70 8.5%, 443c5d0 3.8% |

The in-process raw instruction-pointer histogram (no unwinding involved) agrees with its own function list, and a
random 0-4 ms jitter on the sampling interval changed nothing, so it is not aliasing with the frame. In-process, scene
queries are ~1% of the game thread, not 20-29%. **Why gt_profile disagrees is not settled**; its "the tree walk is a
quarter of the frame" (11-25 to 11-27) is suspect. The in-process profile pointed at the tick manager, and the A/B
below confirmed it. Use the in-process sampler (HudProbe TRACEWHO; resolver scratchpad `xr/resolve28.py`).

## The cost is the tick manager's cooldown list (06:00-06:52)

- exe+443c5d0 = `FTickFunction::QueueTickFunction` (compares GFrameCounter, exe+9cbd7d8, with the tick's
  InternalData+4).
- exe+4445410 = `FTickTaskLevel::ScheduleTickFunctionCooldowns`: sorts the ticks that just ran, then walks the linked
  list of cooling-down ticks (head +0x58, Next at InternalData+0x18, relative cooldown +0x20) to merge them in --
  every frame, the length of the list.
- exe+4427d70 = the tick task's DoTask (interval delta time, `ExecuteTick` via the vtable, two locked refcounts).

FTickFunction in 5.5: InternalData pointer at +0x20; +0 bRegistered (bit 0), +4 / +8 the frame it was last visited /
queued. Tick census by that frame (TICKS probe, 06:31): **1,367 tick functions run every frame, 9,378 on an interval,
12,739 registered but idle.** The interval ones are the cooldown list:

| interval ticks | count |
|---|---|
| MilitarySupplyBoxEmptySpawner_01_C (Arini's sea treasure, cloned from the military box spawner) | **4,720** |
| WidgetComponent | 427 |
| BP_Firebird_ShiftFlames_C / BP_AusV_RoadTurboTuner_C (SlowCarMods) | 400 / 391 |
| MTWorldVehicleDespawnComponent | 353 |
| TrashBagSpawner_01_C | 332 |
| MTCharacterMovementComponent / MTAICharacter_C | 313 / 253 |
| markers (seller, delivery, price, trailer, ...) | ~700 |

Every frame (top): MHWheelComponent 438, MTVehicleDoorComponent 115, MTEngineComponent 108, MHTransmissionComponent 108.

In ms per frame (in-process self): ScheduleTickFunctionCooldowns 1.52 with Arini / 0.64 without; DoTask 1.44 / 0.72;
QueueTickFunction 0.66 / 0.33. **~1.9 ms of the ~4.5 ms Arini's map adds is tick bookkeeping.**

**A/B (spawn_on, 06:43-06:51):** the 4,734 spawners' actor tick switched off for 40 s and back on, four times:
**63.3 -> 67.2 fps (+6.2%, ~0.9 ms)**, every pair the same way (+4.5 / +4.8 / +3.9 / +2.5).
A longer interval would not help -- any interval keeps an actor in the list. Handed to Arini2: the Sea plugin agent
is adding range-based tick toggling (tick off beyond treasure range). Nothing changed on our side.

The same lesson applies to our own lean world: what it slows by TickInterval (widgets, markers, SlowCarMods, despawn
timers) moves from the every-frame set into this list. Still a net win (+37% on 11-27), but turning a tick off where
nothing needs it beats giving it an interval.

## Other dead ends

- The two other mods' ECU tuning widgets (W_Firebird_ECUTuning_C 325 children, W_HX8_ECUTuning_C 120, "visible"):
  only the Blueprint classes' template trees. No live instance, nothing drawn.

## A crash: Performance's hitch profiler (04:40:28)

The Arini-off canvas run crashed 3 s into the world: access violation reading 0x97 in `RtlVirtualUnwind`, called from
Performance's `hpSample` (mt_plugin_Performance+159ca). `HitchProfile=1` (27 Nov, uncommitted, the ship container
loading investigation; default 0) samples the game thread on slow frames, and a world load is full of them. The walk
is now inside `__try/__except`: a bad unwind ends that sample, the game thread is resumed. Installed 05:14 (previous
dll: `mt_plugin_Performance.dll.bak_2026-11-28_preseh`); two loads after it, 16 hitch reports, no crash. Arini2 told.
Players are not exposed: HitchProfile defaults to 0. It stays on in the user's ini for Arini2's container-loading test.

## Summary

| lead | result |
|---|---|
| Minimap navigation map with Arini off | same ~1 ms: the game's own road walk, not her roads. Parked (needs a paint cache) |
| What Arini's map adds | ~4.5 ms a frame: ~1.9 ms tick bookkeeping, ~2 ms Slate/Blueprint/text |
| WP streaming / RepGraph cvars | nothing |
| **Arini's 4,734 treasure spawners ticking on an interval** | **+6.2% with their tick off** -> Arini2 / Sea plugin |
| Profilers | gt_profile disagrees with an in-process unwind sampler; the in-process one found the real lever |
| Crash | Performance hitch profiler's stack walk guarded (SEH), installed |

Next: the in-process profile again after the Sea plugin's spawner change; then the rest of the cooldown list (which of
lean world's interval-slowed widgets/markers could have their tick off instead), and the ~2 ms Slate share of Arini's
map (native Slate or world widgets, not UMG panels).
