# Performance, 2026-11-28 afternoon/evening (the user's 15-hour window)

Same rules: the vehicle savings stay off, all mods on, Performance's 10 s fps lines. Every run starts from the city
save the 03:03 night backup holds (`CITY_SAVE` in scratchpad `xr/night28.py`; the user's own save is put back after
each run). The Sea plugin's spawner tick-off (Arini2, 11-28 morning) is installed.

## Baseline after the spawner change (16:31-16:37)

74-77 fps standing in the city (63 last night). The tick census: 1,412 every frame, 4,225 on an interval (9,378 last
night: the 4,734 treasure spawners are idle now), 14,989 idle. The game thread is at 100%: CPU-bound on it.

In-process sampler, self time: the tick task's DoTask 7.2%, ScheduleTickFunctionCooldowns 5.1%, QueueTickFunction
3.6% -- still the biggest single items. Inclusive: the tick groups 56%, actor ExecuteTick (exe+39b0a80) 23%, Slate
paint (exe+1b59a40) 13.6%.

## Where the tick time goes, by class (tick_cost probe, 16:43-16:45)

New probe `mt_loader/plugins/tick_cost.cpp`: the ExecuteTick entry of the actor-tick vtable (exe+80d1538 [1] ->
exe+39b0a80) and the component-tick vtable (exe+80d1ba0 [1] -> exe+3bdebb0) is swapped for a wrapper that times
each call and adds it to the target's class. Four 30 s windows, ~70 fps:

- **Actor ticks 3.6 ms a frame, 3,650 calls; component ticks 1.1 ms, 1,240 calls.** On top of that the engine's
  scheduling, ~0.3 us a tick (DoTask + queue + cooldowns).
- **Arini's sea-treasure items, BP_TR_*: ~1,300 actor ticks a frame map-wide** (TinMug 217, ChinaPlate 198,
  GlassJar 189, BeerBottle 189, FishermanBoot 189, Teapot 169, TinCan 143): ~0.2 ms of their own + ~0.4 ms of
  scheduling. The 11-28 census by "last queued frame" did not see them. Handed to Arini2 (Sea plugin).
- Single heavy ones, the game's: MotorTownPlayerControllerBP_C 0.39 ms, MTDeliverySystem 0.22, MTAIVehicleSpawnSystem
  0.14, MTPlayerCharacter_C 0.09. Other mods on the player's own car: BP_AusV_RoadTurboTuner_C 0.10,
  BP_FB_ProgressiveBoost_C 0.08, BP_HX8_Runtime_C 0.05-0.09. AC_Roamer_C (the game's vehicle AI) 0.06-0.16.
- Components: MHWheelComponent 0.24 ms (480), SkeletalMeshComponent 0.15 (4: characters), MTCharacterMovementComponent
  0.12 (the player), MTEngineComponent 0.11, MTConstraintComponent 0.09.

## The plugins' own share: api->read

The sampler now logs module ranges. Outside the exe the biggest self time is **version.dll -- our loader -- 3.1% of
the game thread**: memcpy (0x37920) inside the guarded read (0x13730) behind the `api->read` export (0xa590, 2.4%
inclusive). Every `get<>` in a plugin was a call into the loader. Inclusive by plugin: Sea >= 2.7%, Performance
>= 1.1%.

Fix: `include/mt_plugin.hpp` `get<>` and `rd()` read in the plugin itself, with the loader's rule (below 0x10000
fails, any fault fails); `get<>` has its own guard so a known size copies as one move. All 28 plugin sources compile
with it (cl /Zs). Takes effect per plugin as it is rebuilt.

## Cvar bench (16:56-17:03): the tick switches

| variable | median | each |
|---|---|---|
| Slate.EnableGlobalInvalidation 1 | -0.1% | -4, -0 |
| tick.AllowAsyncTickDispatch 1 | +0.3% | +0, -1 |
| tick.AllowAsyncTickCleanup 1 | +4.2% | +4, +3 |
| tick.AllowConcurrentTickQueue 1 | +5.4% | +5, +3 |

(The baselines drifted 70 -> 78 over the run; a longer A/B follows.)

A longer A/B (17:12-17:19, each listed twice, 4 samples each): AllowConcurrentTickQueue -21 (first window, a load
hitch), +3, +2, -0; AllowAsyncTickCleanup +2, -1, +3, +2. About +2% each, near the noise. Not applied; see below.

## The treasure items' second tick (Arini2, Sea plugin; measured here)

Arini2 switched the BP_TR_ items' actor tick off beyond 300 m (treasuretick, 17:05), and tick_cost still timed 1,295
of their ticks a frame. tick_cost now logs each tick function's distance from its target: **all of them were at
actor+0x398 (920), not PrimaryActorTick (+0x30)** -- MTCargo's own second FActorTickFunction (IT_Common_Cargo_C has
it too; vehicles have one at +4072). AActor::SetActorTickEnabled (exe+39c3f50) only touches the primary:
`test [rcx+3Ah],2 ... call exe+44474e0` = FTickFunction::SetTickFunctionEnable. The tick header at call time read
`05 05 0a 01`: TickGroup 5, flags 0x0a (bCanEverTick is bit 0x02), TickState 1 = Enabled.

treasuretick4 (18:00) calls SetTickFunctionEnable on +0x398 too (its first try tested bCanEverTick as 0x04):
**BP_TR calls 0, actor tick calls 3,600 -> 1,520 a frame, actor tick time 3.6 -> 2.9-3.3 ms.**

## Plain runs with all of it (18:10-18:16)

| run | fps |
|---|---|
| base | 83.5 |
| base2 | 81.9 |

Against 74-77 at 16:31 (after the spawner change) and 58-62 on 11-28's night. Installed meanwhile: Sea treasuretick4
(Arini2), Performance / AttachmentTweaks / ECUTuning / SuspensionTuning / WheelSizeUnlimited rebuilt with the new
get<> (backups `*.bak_2026-11-28_preinlineread`); version.dll self 3.1% -> 1.1% (17:45, before the last four).

## The two tick switches, a session each (18:37-19:00): nothing

Saved\Config Engine.ini is read-only here (the first try at 18:24 never applied, void), so Performance got
`[Performance] StartCvars` (set once 5 s into a world, read back; commit 26cb642). Four sessions at the city save:

| session | tick.AllowConcurrentTickQueue + AllowAsyncTickCleanup | fps |
|---|---|---|
| 1 | off | 87.9 |
| 2 | on (both read 1) | 85.3 |
| 3 | off | 85.1 |
| 4 | on | 83.7 |

No gain; the bench's +2% each was noise. Left off.

## The minimap's road walk (19:00-19:37): real but cheap -- dropped

nav_probe (mt_loader plugins/nav_probe.cpp): the graph the minimap's navigation paint (exe+597f540) walks is
MotorTownNavigation+0x3d0: **36,317 nodes (0xb0 bytes, ~6.4 MB), 39,175 links**, extent x -16.7..4.9 km, y
-6.8..17.4 km. The loop draws a node's links only if bit 3 of node+0x7c is set, and **no node has it** in the city
(bits 0-2, 4-5, 7-8, 10-13 only): every frame it walks the whole array for nothing. One walk from a plugin thread:
0.54 ms (cold).

A skip (the loop's `cmp r13,r12; je exit` -> a stub that leaves while a 250 ms check finds no flagged node in that
graph) worked -- "none flagged: the walk is skipped" -- but four sessions gave skip 83.2 / 85.8 vs walk 84.6 / 82.5:
~+1%, noise. On the game thread the array stays cached. Not worth patching the game's paint for; removed again.

## Other mods' car actors off instead of every 5 s (19:47-20:11): nothing

SlowCarModsSeconds=0 switched BP_AusV_RoadTurboTuner_C / BP_Firebird_ECUTuner_C fully off on cars no player is in
(out of the cooldown list): off 85.4 / 84.5 vs 5 s 86.1 / 87.5. No gain; reverted. (Arini2's Sea fix -- owner_share's
20 ms job walked 8,192 objects a run looking for boats; now the Boats scan's list -- went in at 19:53, before
sessions 2-4.)

## Caller paths, and the Sea plugin's object walk (19:41-20:16)

The sampler now also counts the leaf + its four callers (`probe: PATHS`). 19:44 top paths: the tick scheduler
(ScheduleTickFunctionCooldowns 4.7%, DoTask 2.8 + 2.4%, QueueTickFunction 2.6%), the minimap navigation paint's
own loop 1.85% plus **exe+3cc2dc0 < 59ad400 < 597f540, 2.0%** (3cc2dc0 indexes 0x58-byte points = spline points:
the paint evaluates a spline per segment every frame -- likely the GPS route; ~0.3 ms, left alone), the vehicles'
own ticks, and **mt_plugin_Sea.dll+0x5980 1.1%** (< Sea+0x7bd70 < version.dll+0xf440).

Arini2: Sea+0x5980 was mt::get; the caller was owner_share.cpp apply(), a 20 ms game-thread job that walked 8,192
objects a run looking for boats. It now reuses the Boats scan's list (installed 19:53, md5 469293d1). 20:16: no Sea
frame among the top 200 paths; all plugin frames together 0.29% of the game thread (Performance).

## What is left (20:16, 81 fps under the sampler)

- The tick scheduler, ~13% self (cooldown walk 5.2, DoTask 5.2, queue 2.7): ~1,500 actor + ~1,200 component ticks a
  frame and ~4,200 on an interval -- mostly vehicles (never touched: no freezing or slowing vehicles), the game's
  systems, and Lean World's own slowed markers/widgets (slowing them was a net win on 11-10).
- The minimap's navigation paint, ~5.5% in all (the route spline evaluation 2.7%, the road walk ~1-2%).
- Slate ~16% inclusive; nothing in it stands out beyond the minimap (11-27).

## 20-minute soak with everything from today (20:18-20:38): clean

City save, all of the above installed: mean 89.4 fps over 119 windows, lowest window 72.6. No crash, no frame over
100 ms; worst single frame 88 ms, seven windows with a frame over 40 ms.

## The game's manager actors at 10 Hz (20:43-20:49): nothing

sys_ab probe: MTDeliverySystem and MTAIVehicleSpawnSystem (0.18-0.23 and 0.14 ms a frame in tick_cost) at a 0.1 s
tick interval vs every frame, 40 s phases, four pairs: 83.6 / 81.3 / 88.1 / 88.6 vs 88.8 / 79.4 / 83.2 / 86.0
(mean +1.1 fps, both directions). Noise; not used.
