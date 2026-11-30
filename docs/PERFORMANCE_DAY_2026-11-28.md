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

## The minimap draws every road on the map, every frame -- now only the ones in view (+7.5%)

The list the navigation paint walks first is **MotorTownGameState.Roads (+0x4b0): 632 MotorTownRoad**. For each, its
spline's point count (exe+3c37530), then every segment evaluated and tested (exe+59ad400 -> exe+3cc2dc0 spline point
reads, ~2.7% of the game thread). The minimap shows ~200 m (scale 0.024, 480 x 480 px) of a 20 km map.

`Performance` now routes that count call through a stub (`perf_navcull.hpp`, pattern-found, commit 2cc2a54): a road
whose own `SplineBounds` (an FBox, world space) is wholly outside the view rectangle the paint itself tests against
(origin widget+0x4a0, size caller rbp+0x50 / scale caller rsp+0x68), widened 21% (a minimap turning with the car)
and 20 m + MapDrawWidth, gets 0 points -- the engine's own path for an empty road.

- nav_cull probe: **606 of 623 roads skipped a frame**, 0 faults; the minimap identical in screenshots (roads, the
  blue route, icons); in-session A/B +2.8% and +4.3%.
- Performance A/B, a session each: **MinimapRoadCull=1 90.1 / 90.3 fps, =0 83.3 / 84.7.** Log: ~3.37 M roads asked
  a minute, ~3.26 M skipped, 0 faults. Default on ([Performance] MinimapRoadCull).

## Moving work off the game thread: the engine's own switches (the user's idea, 21:45-)

The game thread is at 100% while other cores idle, but most of what runs on it (Blueprints, actor logic, Slate) is
game-thread-only in Unreal. What can move is what the engine already knows how to run elsewhere. The switches this
build has (exe strings), benched one at a time (21:47-21:58):

| variable | was | median | each |
|---|---|---|---|
| tick.AllowBatchedTicks 1 | 0 | +6.2% | -0, +6 |
| tick.DoAsyncEndOfFrameTasks 1 | 0 | -0.7% | -1, -1 |
| tick.AllowAsyncComponentTicks 1 | 1 (on already) | -- | |
| a.ParallelAnimUpdate 1 | 1 (on already) | -- | |
| a.ParallelAnimEvaluation 1 | 1 (on already) | -- | |
| a.ForceParallelAnimUpdate 1 | 0 | +3.6% | +4, +1 |
| p.AsyncCharacterMovement 1 | 0 | +1.1% | +1, +0 |

A session each with tick.AllowBatchedTicks + a.ForceParallelAnimUpdate (StartCvars): on 93.5 / 91.2 vs off 91.5 /
90.0 (+1.7%, both pairs the same way). Two more pairs and a 20-min soak with them on follow.

Two more pairs (22:23-22:46): on 92.4 / 94.8 vs off 87.9 / 91.8. **All four pairs +2.0 / +1.2 / +4.5 / +3.0 fps
(~+3%).** 20-min soak with both on (22:49-23:09): **98.3 fps mean**, lowest window 89.5, no crash. Now default in
Performance as `[Performance] EngineParallel=1` (both set 5 s into a world; not on a dedicated server; commit b6a3015).
Check at 23:13: "engine parallel: tick.AllowBatchedTicks 1, a.ForceParallelAnimUpdate 1", 92.4 fps.

## The minimap's node walk, again, with the roads culled (23:24-23:47): +3%, now on

With the road cull and EngineParallel on, the paint's own loop (the 36,317-node walk) is 2.0% self, the largest part
of what is left of it. The skip from 19:00 again, as `[Performance] MinimapNodeSkip` (perf_navskip.hpp): a session
each, **98.9 / 98.1 vs 96.4 / 94.8 fps**. The test save has an active job, its blue route on the minimap, and no node
flagged -- the route is not drawn by this walk. Default on (commit 0ee9297).

## Lean World's marker / widget slowing, re-tested -- and an order bias in the session A/Bs (23:48-00:59)

| setting | sessions (first, second of each pair) | fps |
|---|---|---|
| SlowMarkers 1 then 0 | 96.1 / 100.0, 95.0 / 98.3 | "+3.6%" |
| SlowMarkers 0 then 1 | 96.2 / 96.9, 92.7 / 96.1 | "-2%" |
| SlowWidgets 1 then 0 | 99.4 / 99.0, 99.7 / 97.8 | -1.2% |

All four marker pairs: +3.9, +3.3, -0.7, -3.4 -- noise; markers stay slowed, widgets too. **The second session of a
pair tends to run faster whatever it is** (a warm file cache, the OS). Every session A/B before this ran "off" first,
"on" second, so EngineParallel's and MinimapNodeSkip's +3% each are rechecked in reverse order. The road cull does
not rest on that alone: its in-session probe alternated 40 s phases within one session (+2.8%, +4.3%).

Reverse order, "on" first (the slower slot), 00:59-01:46:

| setting | on / off | on / off |
|---|---|---|
| EngineParallel | 94.6 / 91.7 | 94.8 / 92.9 |
| MinimapNodeSkip | 95.6 / 91.3 | 95.8 / 92.8 |

Both hold in either order (+2-4% each). They stay on.

## Final soak and a sea spot (02:20-02:54)

20-min soak with everything on (road cull, node skip, EngineParallel): **98.8 fps mean**, lowest window 89.3, worst
frame 76 ms, none over 100 ms, no crash. A test helper (tp_probe.cpp, loaded beside a probe; the harness runs on a save
copy) put the character at the sea surface by the coast (POI shallow_tools): under the sampler 83-91 fps there vs
88-91 in the city, and no path more than 0.2 points heavier than in the city -- nothing sea-specific left.

## What Arini's map still costs (02:54-03:17)

ABBA: on 94.1, off 95.5, off 103.2, on 95.6 fps. The first "off" session reads like "on" (the same unexplained
set_off miss as 11-28 night, mm_off), so the map costs ~5-8% now, against 58 vs 80 fps (+38%) on 11-28 night: the
treasure spawners and items, and the minimap's road drawing, were most of it.

## Summary of the day

| | fps in the city (all mods, Arini's map) |
|---|---|
| 11-27 night | 58-62 |
| 11-28 16:30 (after the spawner tick-off) | 74-77 |
| treasure items' second tick off (Arini2) + get<> in the plugin | 82-84 |
| minimap road cull | ~90 |
| EngineParallel + minimap node skip | 95-99 (soaks 98.3 / 98.8) |

Kept (all in Performance, each with an ini switch, default on): MinimapRoadCull, MinimapNodeSkip, EngineParallel; in
mt_plugin.hpp: get<>/rd() in the plugin. Arini2's Sea: spawners, treasure items (both ticks), owner_share's object walk.
Dropped as noise: Slate.EnableGlobalInvalidation, tick.AllowConcurrentTickQueue / AllowAsyncTickCleanup /
DoAsyncEndOfFrameTasks, p.AsyncCharacterMovement, car mods off, markers / despawn timers every frame, the game's
delivery / traffic managers at 10 Hz. Method: session A/Bs favour the second session; keepers checked both ways.

## The UI after the fixes (03:22-05:18): the minimap is still ~9%, and nothing cheap moves it

- HUD phases (hud probe, 03:25): every group within noise except **W_InGameHUD_C hidden: 118.2 vs ~100 fps**.
- Inside the HUD (hudkids, 03:44): only **MinimapWidget hidden: 113.7** stands out.
- Whole minimap hidden / shown, four pairs in one session (MINIAB, 04:46): **+9.0 / +10.4 / +8.4 / +8.6 fps (~+9%,
  ~0.9 ms)**. The navigation paint itself is now 0.28% of the game thread, so it is the minimap's widgets (~640
  images, ~350 overlays, 147 background blurs, 147 text labels: its map icons) laid out and drawn every frame.
- All WB_Icon_Base_C hidden / shown, four pairs (ICONAB): -1.5 / +6.7 / -1.1 / +1.1 -- noise.
- The minimap in a UMG RetainerBox refreshing every 2nd frame (retain_probe.cpp: the overlay holding it rebuilt in
  order, slots copied; it looked identical): -5.2 / +6.4 / +1.7 / +0.8 -- noise. Not used.
- Game cvars for the minimap exist (mh.minimapBaseRange, mh.minimapRoadPolygonMinThickness, mh.mapIconSmoothInterpSpeed
  ...) but none for its update rate.

Left for the user to decide: the vehicles' per-frame seat check (exe+5af28a0: three passes over the car's seats, each
allocating and freeing a list, on every car, parked ones too; ~1.5%) -- a patch to the vehicles' own code.

## 11-29 10:00 -- the vehicle seat check, tried and dropped

exe+5af28a0 (every car, every frame: three passes over its seats for kinds 1, 5, 4, each copying them into a heap
array, looking for an occupant, freeing it; the answer only zeroes or advances the car's idle timer +0x3094) was
replaced by a one-pass, no-allocation stub that rejoins the function at the same two exits -- same result by
construction, pattern-found over the whole loop. ABBA in the city: on 96.6 / 96.9, off 95.8 / 98.7. Noise: the
sampler's ~1.5% does not show as frames. Removed again (code not kept); the installed Performance dll is the 11-28 one.

## 11-29 10:40-11:40 -- fresh profile, the cooldown list, a map tour, the seat check in-session

- **Fresh sampler at 95 fps (city):** the game thread still at 100%. Top self: ScheduleTickFunctionCooldowns
  (exe+4445410) 5.7%, the tick DoTask 3%, the minimap's own update (exe+5986080, a virtual of the same class as the
  navigation paint) 2.7% inclusive, the nav paint 1.5%.
- **What the cooldown walk walks** (cooldown_probe.cpp: a stub at the scheduler's entry keeps the tick level, a thread
  walks its list): 3,133 ticks waiting out an interval, ~90 rescheduled a frame, and every insertion merge-walks from
  the head, so the cost is the list's length (two dependent loads a node). Biggest groups: BP_AusV_RoadTurboTuner_C
  383, WidgetComponent 364 (0.2 s), MTWorldVehicleDespawnComponent 353 (5 s), MTAICharacter_C 240, our slowed
  markers ~700 (VehicleSeller/Delivery/Price/Trailer...), dealer/world spawn points 352. All of it is game or mod
  logic that has to run; no one group is worth more than ~1%, under what an A/B resolves.
- **Map tour** (tour_probe.cpp: 8 delivery points spread by farthest-point sampling, 75 s each, 3 m above): 103-125
  fps at every spot once streamed in (85-97 in the first window after a jump). The city (~97) is the heaviest place.
- **Seat check, in-session A/B** (seat_ab.cpp: the perf_seats.hpp stub switched on/off on the game thread every 40 s,
  10 pairs, ABBA order): off 99.8 / on 98.9 mean, pair differences -2.9..+1.6 around zero. Confirmed nothing; the
  stub stays a probe only.

## 11-29 11:40-13:42 -- two-hour soak (the installed 11-28 Performance dll, city save)

716 ten-second windows, mean 95.9 fps (first half hour 91-101, then 98-105), no crash, no hitch report. Private
memory 13.0 GB at 1 min, 13.1-13.3 GB from 10 min to the end (no growth: no leak in a session that long). The working
set fell from 7.8 to 2.3 GB after ~40 min: Windows trimming the backgrounded window, not the game freeing anything.

## 11-29 13:43-13:59 -- the minimap's per-icon update at half rate, in-session A/B

minitick_ab.cpp: a stub at the minimap update (exe+5986080, its return value unused by both callers) that, while
"half" is on, returns at once every other call; switched every 40 s, 10 pairs, ABBA. half 100.0 / full 98.2 mean
(+1.8%); pair differences +5.0 +1.3 +3.2 +1.6 +2.2 -0.8 -1.9 +3.1 +3.6 +1.1, eight of ten positive, the first pair
carrying the warm-up. Matches the sampler (2.7% inclusive, halved). Real but small, and the icons would move at
~50 Hz: not shipped, left for the user to judge by eye.

## 11-29 17:40 -- MinimapHalfRate shipped (the user: "definitely ship it")

Performance `[Performance] MinimapHalfRate` (perf_minitick.hpp, mt_loader 66db3bc), default on, 0 turns it off. Installed
(previous dll kept as mt_plugin_Performance.dll.bak_2026-11-29_preminihalf); a city run logs "minimap half rate: on
(exe+5986080)" next to the road cull and node skip, no fault, 93-105 fps once settled.

## 11-29 18:05-19:00 -- where the frame goes now (~95 fps in the city)

- **Ticks by class** (tick_cost, 4 windows): actors 3.1 ms/frame over ~1,515 calls, components 1.0 ms over ~1,190.
  Top: MotorTownPlayerControllerBP_C 0.40 ms (the player's own controller, one call), MTDeliverySystem 0.22,
  MTAIVehicleSpawnSystem 0.14, AC_Roamer_C 0.11, AusV turbo tuner 0.08 (already slowed); wheels 0.23 (moving cars:
  parked ones are not touched by rule), character movement 0.14, engines 0.10. All game logic, none dominant.
- **The player controller's tick** (pc_probe.cpp: the actor ExecuteTick slot wrapped to flag that one call, the game
  thread sampled): 4.0% of samples, 409 us a call. ~20% of it is Steam (steamclient64 / tier0, the game's own calls
  from its controller code, every frame). Nothing of ours.
- **The UI**: the widget paint root (exe+1d82310) is ~9% of the game thread; about half of that is minimap code
  (navigation paint 597f540 ~1.6%, the per-icon update 5986080 ~1.3% -- called from paint -- and MapBaseWidget's own
  draws 5984xxx/599xxxx ~1.5%). The minimap's UMG vtable natives are 0.3% (mm_probe.cpp): its cost runs through
  Slate's own paint of its children.
- **Icons do stay collapsed** (icon_vis_probe.cpp: 2,071 WB_Icon_Base_C collapsed, still collapsed after 0.1 / 1 /
  5 s; 2,021 are normally SelfHitTestInvisible), so ICONAB's "noise" was a real answer: the icon widgets are not it.
- **The loader inside paint**: every ProcessEvent during paint goes through the loader's hook (version.dll+f440), which
  drains the plugins' queued game-thread work there; Performance's leanPass (every 250 ms) and its tick are ~0.3% each,
  Sea's work ~0.2%. The loader's fast path itself is one bit test.
- The game build logs nothing (no MotorTown.log in shipping), so `mh.debugMapIcons` prints nowhere.

Every remaining lead is <= ~1.5%: below what an A/B resolves. Probes kept in mt_loader/plugins (pc_probe, mm_probe,
icon_vis_probe, under_probe: the last samples what runs under any exe function named in D:/MT/under.txt).

## 11-29 18:57-19:08 -- map tour on the shipped dll (MinimapHalfRate on)

Same 8 spots as the morning's tour (tour_probe.cpp), 75 s each, first 20 s after a jump left out: 110 / 122 / 120 /
114 / 108 / 117 / 96 / 117 fps (Ranch warehouse, construction site N, liquid supplier S, fish restaurant, corn farm,
housing site, liquid supplier W, company depot). Whole run 110.2 vs 111.0 this morning: same within noise, no crash, no
fault logged, the save untouched.

## 11-29 19:10-19:35 -- stutter: our plugins' main-thread scans, fixed

The loader logs every plugin job over 8 ms on the game thread ("slow game-thread work"). In the world, with the
user's `Logging=1`:
- **Performance, 53-63 ms every 5 min**: its census (all ~580k objects), meant for these investigations, ran whenever
  logging was on; plus a 30 ms symbol dump 30 s in. Now `[Performance] AutoCensus=1` / `Symbols=1` (the dump also
  when symbols.txt is missing); Ctrl+F6 still runs a census.
- **RearCam, 20-27 ms at random**: its world-context object was "any vehicle", and every time that car streamed out it
  rescanned all objects. Now a player controller, which lives as long as the world.
- Load-only (left): Capitalist Economy 340-700 ms and CB Radio ~200 ms (its web overlay) in the first seconds of a
  world; Arini2's Sea ~20-27 ms once a second for ~20 s after loading; Coordinates' PC search 12-24 ms in the menu.
20-min city soak with both fixes (mt_loader 6e0aa0f): **101.1 fps** (earlier 20-min soaks 98.3 / 98.8 -- session spread, not these fixes: a 60 ms frame every 5 min is
~0.02% of the time; what they remove is the stutter), no plugin job
over 8 ms after loading, worst 10-s frame 39-44 ms (the game's own; the hitch profiler at 40 ms caught nothing).
Installed; previous dlls kept as *.bak_2026-11-29_precensus / *.bak_2026-11-29_prectx.

## 11-29 20:20-20:47 -- the pauses on entering a world

- **Capitalist Economy, 0.35-0.72 s** (mt_loader 23e3665): its first world pass ran `findCvars` -- a byte scan of the
  whole exe image for the 24 variables' registration sites -- on the game thread. Now on the plugin's own thread once
  the engine is up (applying waits for it). City run: 18.6 ms; "23 of 23 took".
- **CB Radio, ~0.24 s** (4646cf8): not the lookups. Caching its ~12 UFunction lookups and doing them on its own
  thread (find_object walks every object comparing name strings, tens of ms each; panel open/close repeated ~5 of
  them every time) did not move it: the cost is creating the leaderboard widget and its web browser. Left.
- **Sea**: Arini2's build 1de67f24 spreads its post-load passes: 2 entries over 8 ms after load instead of ~20.
- Still on entering a world: Performance ~45 ms once (its start), RearCam/Coordinates 10-20 ms in the menu.

## 11-29 20:48-22:50 -- two-hour soak with all of today's fixes (city save)

Installed: MinimapHalfRate, Performance census/symbols off by default, RearCam's PlayerController context, Capitalist's
cvar scan on its own thread, CB Radio's lookup cache, Arini2's Sea 1de67f24. 716 windows, mean 96.1 fps (the 11:40
soak on the morning's dlls: 95.9 -- same, as expected: today's fixes remove stutter, not average cost). No crash.
Private memory 13.2-13.3 GB from 2 min to the end, no growth; the working set fell 8.0 -> 2.4 GB (Windows trimming
the background window). Slow game-thread work after the world loaded: the known world-entry list (CB Radio 191 ms,
Performance 45, Sea 23 x2, Capitalist 18, RearCam/Coordinates 10-20), then one entry in two hours (Performance
8.3 ms at 21:54), then RearCam/Coordinates 33-40 ms at quit. 2 windows had a frame over 100 ms (6 frames in all).
Save byte-identical afterwards.

## 11-30 00:38-02:02 -- on the move: the drive probe

Every soak so far stood still in the city. drive_probe.cpp (mt_loader) moves the player's pawn along the map's own road
splines (633 MotorTownRoad splines, 400 km) at ~80 km/h, 1.5 m above the road, 30 times a second, for 15 min, after a
2-min stand. World streaming, LODs, traffic and the HUD see a player on the move; only the player's own physics is
skipped. Moving is *faster* than standing: 102.0 / 101.1 / 103.7 fps driving against 95.9 / 95.0 / 94.6 standing (the
city start is the heaviest spot; the route leaves it). Worst frames while moving: median 30-38 ms.

**A 2.3 s freeze, found and fixed (Sea).** Both drives on Sea 1de67f24 froze for 2.3 s once, the first time the camera came
within 10 m of the sea level (the coast road near -75000 162000). Performance's hitch profile put the game thread in
mt_plugin_Sea +78e10 / +4e160; a /MAP build of the same source named them boats::waterFeed / boats::onCameraUpdate:
waterFeed's one-shot block made ~220 api->name_index calls (~11 ms each, the FName pool walk) on the game thread. The
loader's "slow game-thread work" line did not catch it (it runs in a camera hook, not queued work). Told Arini2, who
moved the lookups to Sea's scan thread (Sea 91223df4, also the sub dash face() and NetDrop); the confirming drive came
within 3 m of the sea level with no frame over 100 ms (worst 96 ms).

**Left:** one 300 ms frame (3 frames over 100 ms in 10 s) in one of three drives: the game's own tick waiting inside
steamclient64 (a Steam call blocking on a lock), no plugin on the stack. Rare, not ours. An in-car variant (DRIVE_CAR)
could not seat the player: ServerEnterVehicle called through ProcessEvent did nothing, with or without bSteal, even
for the save's own car 6 m away -- so the driven-car plugins on the move are still unmeasured.

## 11-30 02:06-04:04 -- two hours on the move, everything installed

The drive probe for 115 min (DRIVE_MIN=115) on Sea 91223df4 and the rest of 11-29's set: 147.4 km over 199 roads (84
jumps to the next unvisited road end). 685 windows driving, mean **98.4 fps** (min 68.8), worst frame median 30 ms;
standing at the start 95.5. Private memory rose 12.6 -> 14.0 GB in the first 15 min (streaming in the roads) and then
held at 13.7-14.2 GB for the remaining 1 h 45, no growth; the working set fell 7.5 -> 3.7 GB (trimmed in the
background). 15 windows had a frame over 50 ms, 4 over 100 ms (107, 115, 106, 110 ms). Their hitch profiles show the
same engine path every time, and in the 3 stacks read in full no plugin appears: 56-78% of the samples are the game
thread waiting (KERNELBASE WaitForSingleObject under exe+17c9d6d, called from +321c203), the shape of a streaming or
render-thread sync on a long drive. Not ours. No Sea freeze, no crash, save byte-identical afterwards.
