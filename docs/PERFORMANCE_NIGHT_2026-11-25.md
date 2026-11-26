# Performance night, 2026-11-25

Automated with `D:\MTLiveMap\mt_loader\tools\autobench.py`: the game is started through Steam, the main menu is
recognised by MTNet's `GET /laptimes`, Drive and the host dialog's Start are clicked, and the world is in when
Performance logs `lean world: N cars`. The character stands in the middle of the city, default traffic settings.

## Session A (all plugins, new loader), 02:05

### The Performance bench (lean world on, the three 11-24 savings A/B'd against "new 3 off")

| saving | median | the two pairs |
|---|---|---|
| near unseen cars 10/s | +3.4% | -2%, +3% |
| animation by distance | -0.1% | -1%, -0% |
| own mirrors at half rate | -0.6% | -2%, -1% |
| all three | +2.1% | -0%, +2% |

All within noise at ~50 fps standing in the city. None earns its keep on this evidence. 0 cars came loose with
their wheels off.

Note: with `Bench=1` the hotkey starts/stops the bench, so session A's Ctrl+Delete toggles measured nothing; session
D repeats the lean-world on/off with the bench off.

### Where the game thread goes, standing in the city (profile 02:17, 724 samples)

| self | function | what it is (from the Ghidra decompile) |
|---|---|---|
| 15.7% | exe+22970e0 | **bounding-volume-tree traversal for traces/sweeps**: recursive descent, a 3-axis slab test per node, nearest-hit distance kept -- the walk Chaos does for every line trace / sweep / overlap |
| 7.6% + 5.1% + 3.3% | exe+1b59400, 1b73910, 1b59d10 | (to name) |
| 4.7% | exe+19e0160 | the **Blueprint script VM** (text "MissingLocalVariable": local variable lookup in a running Blueprint function) |
| 4.4% | exe+20103a0 | the leaf/candidate filter called from 22970e0 (part of the same query walk) |
| 4.0% | exe+1a91f90 | (to name) |

In traffic (11-24 16:04) the top function was exe+2495120 (10.2%): the **per-shape step of a scene query** -- loops
over a body's collision shapes, a query filter callback, the query rotated into the shape's frame.

So **physics scene queries are the single biggest cost on the game thread: ~20% standing in the city, more in
traffic.** Who fires them is the next question (wheel traces of every car, AI drivers' sensing, pedestrians'
character movement floor checks are the candidates).

Our own code: plugins ~0% self (the loader's `VERSION.dll` no longer appears at all with the watch filter, it was
6.1% on 11-24's boat profile). `mt_plugin_SuspensionTuning.dll` shows 38.5% *inclusive*, but it fires no traces and
has 0% self; the profiler rebuilds stacks from return-address-looking values, so a stale frame is the likely reason.
Session B (only Performance) settles whether the plugins cost anything.

## Lean world on/off, bench off (session D, 03:26)

Ten Ctrl+Delete toggles, 25 s apart, standing in the city:

| pair | on | off |
|---|---|---|
| 1 | 47.9 | 40.7 |
| 2 | 49.1 | 41.0 |
| 3 | 49.8 | 42.0 |
| 4 | 49.8 | 43.1 |
| 5 | 50.0 | 42.5 |
| **mean** | **49.3** | **41.9** |

**Lean world: +17.7%**, every pair the same direction. (Earlier driving A/Bs were noisy because the scene changed.)

## What the plugins cost, and the loader filter (sessions A, B, C)

| session | setup | mean fps (lean world on) |
|---|---|---|
| A | all 28 plugins, new loader | 49.5 (long run, bench windows included) |
| B | only Performance + MTNet | 49.3 (3 min) |
| C | all plugins, the loader from before the watch filter | 47.7 (3 min) |

- **The other plugins together cost nothing measurable** in the city (A vs B).
- **The watch filter looks like +4%** (A vs C), from a single 3-minute C run; to be repeated.

## Memory over 45 min standing still (session A)

Private RAM 12.89 GB at 02:09 -> 13.01 GB at 02:49 (+0.12 GB); objects flat at 578k; handles ~7,800. **No leak.**

## Who fires the client's hot queries (session F, 03:36, MT_PROFILE_FOCUS)

The five nearest callers of the hot functions (these are reliable; the far end of a rebuilt stack is not):

- **~17%** `22970e0 <- 1b172a0 <- 1b59d10 <- 1b59a40 <- 1d37200 <- 1d83080` -- one chain. 1d83080 compares a cached
  2D float size, copies a 56-byte block (geometry-like) and calls an invalidate-style function when its state enum is
  3/4/5/8: that reads like **UI layout/paint (Slate/UMG)** more than physics, and the inclusive list is full of
  Slate/Widget regions (~60%). Not settled: 22970e0 itself is a double-precision 3-axis tree walk.
- ~2% a second chain (`2062480 -> 2045d10 -> 20ad230/20afb60 -> 22970e0`): probably real gameplay traces.

Session G (the same profile with lean world off) was meant to settle it (if the chain grows with lean world off, it
is the ~1,500 world widgets/markers lean world slows to 4/s, or cars) -- blocked, see below.

## A dedicated server, idle, nobody on it (session S, 03:39)

Clean server copy (no loader, no plugins, no mods), 10 min idle: heartbeat **60 fps** (its cap), **6.65 GB** RAM.
Its game thread almost never waits (0.2% of samples in ntdll). Profile (1654 samples):

| self | function (server exe) | what it is |
|---|---|---|
| 30.5% | exe+55116f0 | a 7,000-line function taking `(object, double dt)` in the game's own code region, calling 551f480 seven times: most likely **the game's vehicle simulation tick** |
| 21.3% | exe+5443860 | **vehicle drivetrain update**: a tree of nodes with parent indices; every tick it walks each node to the root to get its depth, sorts by depth, then reflects values child -> parent as `value / ratio^2 + parent` (inertia through a gear ratio), with a clutch-like blend (flag 4) |
| 6.7% | VCRUNTIME140 | memcpy/memset under the above |
| 4.1, 4.0, 3.7, 3.0, 2.4% | 5436470, 542f1f0, 5436570, 54607d0, 542f170 | the same code region (vehicle sim helpers) |

**An idle server spends about half of its game thread simulating vehicles nobody is near** -- the ~640 dealer,
parked and AI vehicles. That is the server-side lead: the client's lean world (parked cars' engine, gearbox and
wheels off, far cars asleep) done on the server, keyed to the positions of all connected players (a dedicated server
has no local player, so today's lean world does nothing there). It needs care: the server decides for every
player, so a saving must never touch a vehicle within reach of any player, and must wake on approach.

## Blocked at 03:50: a Windows Firewall prompt

"Do you want to allow public and private networks to access this app? Motor Town (P3 Games)" -- most likely for the
server copy session S ran from a new folder (D:\MT\autobench_server, deleted afterwards). It holds the foreground,
so the client's menu can no longer be clicked. Allow/Cancel is the user's decision; it was left open. The client
sessions G, C (repeat) and D (repeat) did not run.

## Server follow-ups (04:00-04:35)

**Performance on a dedicated server (new: commit 5a72798 in mt_loader).** With no player controller the plugin now
uses the GameState as its world context, and lean world runs its position-free savings (parked cars: no controller,
standing still -> engine/gearbox/actor tick off). On the server copy it engaged at once: "242 cars, 344 ticks off".
**But the server's hot path did not shrink** (exe+55116f0 34.3%, 5443860 22.3% vs 30.5% / 21.3% without), so it is
not parked cars' component ticks.

**`bPauseSimulationWhileNoPlayers: true`** (server json): no change either (31.1% / 22.2%), and the server still never
sleeps. So whatever those two functions run, an empty server runs it regardless of that setting.

**Named server profile** (the plugin's vtable dump from the server copy): the hot functions sit in the game's own code
next to `MTVehicleInteriorLight`, `MTDrone`, `MTParkingSpace`; 55116f0 is called mostly straight from exe+219df10 (23.7%),
itself a large vector-math function, and via the world tick (2199110 -> 2062f30 -> 208afd0 / 1fdc890). None of them is
a class virtual, so they are struct tick functions or helpers. Naming this path needs a real Ghidra analysis of the
server exe (the full analysis ran out of memory twice on the client exe; a server-only run with ~32 GB is the next try).

Verdict so far: **no cheap server win found tonight.** The empty server burns one core in the game's own vehicle-side
code whatever we switch off; Performance's server mode is harmless and stays opt-in-able, but it does not touch this.

## Safety incident found and fixed

The earlier test harnesses (11-23 srvtest/memtest) built server copies from hard links, and writing the copy's
DedicatedServerConfig.json wrote through into **the user's real server config** (name "memtest framework", web API
port 8010, since 11-23 20:47). Restored 2026-11-25 04:15 (ZoomersNetwork test, 8080; the user's own changes kept),
broken version kept as DedicatedServerConfig.json.bak_2026-11-25_memtest_overwrite. autobench now copies json/ini/txt
instead of linking (f3c3046); the old harnesses are deleted. Checked: the real config's checksum is unchanged across
the later server runs.

## Next

1. Answer the Windows Firewall prompt (it blocks clicking the client); then rerun G (lean world off caller profile),
   C x2 (loader filter confidence), D x2.
2. Client: the ~17% chain 1d83080 -> ... -> 22970e0 -- settle UI vs physics with session G; if it is the world
   widgets/markers, slowing them harder (or hiding far ones) is the next lean-world saving.
3. Keep: lean world (+17.7%), mirrors fix, Time Keys fix, the loader filter. Drop: AnimDistance (off), and consider
   NearUnseenCars/OwnMirrors (noise in the bench) -- harmless, but they earn nothing measurable.
4. Server: naming 55116f0 / 5443860 / 219df10. A full Ghidra analysis of the server exe ran out of memory twice
   tonight (26 GB, then a verified 30 GB heap with Function ID, data archives, scalar references, shared returns,
   the stack and parameter passes all off) -- some pass grows without bound on these 150-175 MB exes. Next: analyse
   only the code around the hot functions (a selected address range), or find which analyzer blows up and turn it off.

## Session G, after the firewall prompt was answered (09:33)

The caller profile with lean world **off** (36.5 fps) against session F with it on (44.0 fps):

| | lean on (F, 03:38) | lean off (G, 09:38) |
|---|---|---|
| exe+22970e0 tree walk | 14.3% | 9.4% |
| exe+2495120 per-shape query step | not in the top list | 4.7% |

- The ~17% chain (1d83080 -> ... -> 22970e0) **does not grow with lean world off** (its share falls as other work
  appears): it is a fixed cost of the world, not the cars or the widgets/markers lean world throttles.
- The per-shape query step appears only with lean world off: the parked cars' wheel traces, which lean world already
  removes -- part of its +17.7%.
- Next for the chain: what fixed per-frame work walks a query tree in the city (static world, the player's camera/
  vehicle, AI navigation) -- an analysis of the code around 1d37200/1d83080 rather than the whole exe.

## Midday tests (12:01-12:26), city spot -- with the user's mods switched OFF

Correction (the user, 12:40): the user had **all mods disabled** at the time (CustomPak.ini read as enabled, so that
file alone does not show it). Their own numbers: **no mods ~120 fps; all mods except Biceps ~70, ~50 in the city.**
So the mods cost 40-60% of the frame rate even without Biceps, and these midday runs (118-120 fps, 484 cars) measured
the game without that load -- which is why nothing below moved. Next: a pak bisection with the mods on.

Cvar bench (2 rounds, 25 s windows):

| variable | value | median | the two pairs |
|---|---|---|---|
| p.Chaos.AccelerationStructureCacheOverlappingLeaves | 1 | +0.4% | +0%, **-27%** |
| p.Chaos.Solver.Iterations.Position | 4 | +1.4% | -1%, +1% |
| mh.aICharacterUseResidentSimulation | 1 | -0.0% | -0%, -2% |
| mh.aICharacterCountScale | 0.5 | (does not take: reads 1) | -- |

None helps; the acceleration-structure cache even cost 27% once. Leave all at the game's values.

Async physics (bTickPhysicsAsync=True, as a launch option -- the user's Engine.ini is read-only on purpose):
**115.4 fps vs 120.3 normal (-4%)**. No gain at this frame rate. (At ~120 fps the main thread is no longer the
limit, so a CPU-side physics change may only show at the ~40-50 fps of the full-mod setup -- worth one rerun there.)

ZMT Loader real run with a framework that lists no Slide tables: pak indexes read fine (62 candidates in 47.7 ms),
but loading by path failed (3 of 53 loaded, none a data table) -- under investigation (build 7be56df logs the failed
paths).

## Pak cost, leave-one-group-out (19:01-20:42), Gangjung bus stop, Biceps off

Each run: the save restored, one group switched off in CustomPak.ini (UserEnabled=False), 150 s of 10 s fps windows
after a 60 s settle. Two full replicates, the same order:

| off | run 1 | run 2 |
|---|---|---|
| nothing (all on) | 53.3 | 50.6 |
| **qxzap_arini_p (5.5 GB)** | **86.7** | **91.0** |
| overlord_hx8 | 49.9 | 53.5 |
| boatertown | 53.2 | 52.9 |
| crispsky | 52.5 | 52.3 |
| Slide's 4 paks | 52.4 | 52.6 |
| Maja's 4 paks | 52.2 | 52.8 |
| everything but the framework | 121.9 | 124.8 |
| nothing again | 52.2 | 52.4 |

**Arini's pak alone takes ~52 -> ~89 fps (+70%).** No other group moves the number beyond noise. The rest of the gap
(~89 -> ~123) sits in the paks no group covered (MoreTuning family, Proxy's, AusV, Firebird, Teh's, ...) -- measured
next, with game-thread profiles of Arini on and off.

### Why Arini's pak costs that (21:05-21:28)

- **Game-thread bound**, both ways: one thread at 97%, the GPU ~37-42% and VRAM ~11 GB either way. Traffic the same
  (~460-490 cars), ticking actors +156 only. A third Arini-off run: 89.4 fps; the rest group off (MoreTuning family,
  Proxy's, AusV, Firebird, Teh's...): 68.7 fps, so that group costs ~15 fps on top.
- Object census (plugin object_census.cpp), Arini on vs off: World Partition streaming cells **16,545 vs 5,887**;
  **6,935 MilitarySupplyBoxEmptySpawner_01_C** (the seabed treasure spawners) vs 0; interactable components +6,716;
  static mesh actors +6,533, components +13,319.
- The profile mix barely changes (Blueprint VM self time +5 pts): more of the same per-frame work, not one new hot spot.
- Handed to the Arini agent with A/B builds to try: coarser seabed cells (MTMI_SEABED_CELL_TILES=4), no or fewer treasure
  spawners, both. The bisection harness measures each build in ~5 min.

### The Sea plugin and Arini build B (21:54-22:49), with the Arini agent

Arini2 fixed the Sea plugin (b450b92afd: its crash-hunt body diagnostic, on by default, walked every treasure spawner
within 300 m and every boat within 100 m each second; the spawners' Blueprint physics toggles budgeted to 20/s) and
built B (wreck-loot spawners 4,601 -> 2,400, cut from the end: saves keep every kept spawner).

| variant | round 1 | round 2 | mean |
|---|---|---|---|
| current Arini pak + new Sea | 58.6 | 59.6 | **59.1** (old Sea: ~52) |
| current pak, no Sea | 61.5 | 61.5 | 61.5 |
| B + new Sea | 58.7 | 58.5 | 58.6 |
| B, no Sea | 62.7 | 63.3 | 63.0 |

- **The Sea fix is worth ~+7 fps.** What the plugin still costs: ~2.4 fps. Its ~24% "on the stack" is mostly game work
  under a hooked call, not its own.
- **B is neutral** (-0.5, noise): the spawner count is not the lever. B left installed (no worse; the old pak is in
  D:\MT\backup_paks\pak_ab_2026-11-25_2154\).
- The remaining ~28 fps against the pak off is the game's own per-frame work over the map's content, spread out:
  navigation/AI queries (exe+20103a0 +3.6 pts self), the scene-query chain exe+22970e0 (+2.1), physics. Next A/B asked
  of Arini: the seabed props without collision (or without the props) -- is collision content the lever.

### Arini build C: the 1,137 seabed meshes without collision (23:08-23:36)

Same sitting, alternating, new Sea: **B 60.4 / 60.2 = 60.3, C 58.6 / 59.1 = 58.9** -- flat. The seabed collision is not
the lever either. B stays installed; C was a measurement only (no collision would let divers and hulls through the props).
So of Arini's ~28 fps, neither the treasure/wreck spawner count, nor the collision split's cells, nor the seabed collision
moves it; what is left is the amount of content itself (576k live objects vs 439k) and the AI navigation over it.
(Note: Arini's build.bat deploys into the game's Paks folder; a measurement build wrote C there once, caught by the hash
check before the runs.)
- Every run today was game-thread bound (one thread 97-98%, GPU 34-42% with the map on and off): lower resolution or
  FSR would not raise the frame rate, and thinner foliage (render-side instances) likely would not either. The real
  options for the map: keep it at ~60 fps, or trim actor-level content near where people drive. Stopped here.

### The rest of the paks, split (2026-11-26, 23:55-01:25)

Same method, everything on (new Sea, Arini B), one group off at a time, two rounds:

| off | round 1 | round 2 |
|---|---|---|
| nothing (start / end) | 58.3 / 58.0 | 59.1 / 59.8 |
| **AusV_Tuning_3_P** | **75.6** | **76.3** |
| z~Firebird_WS6_2_P | 59.7 | 58.4 |
| ProxyTech (5 paks) | 59.4 | 59.8 |
| MoreTuning family (6) | 58.3 | 58.0 |
| Teh's sound pack | 59.4 | 59.3 |
| small qx paks (7) | 58.9 | 59.6 |

**AusV Tuning alone costs ~17 fps (59 -> 76, +29%)**; nothing else in the rest is beyond noise. Why: it puts a
`BP_AusV_RoadTurboTuner_C` (child of `BP_Firebird_ECUTuner_C`, 296 Blueprint functions) on every car in the world --
362 in the census, all ticking every frame. Its `ReceiveTick` has no early-out: per car, per frame it runs
GetParentActor/SetOwner, ABIdentifyCar, FBTSRefresh, GetPlayerController, WTFrame, ARFrame, E29Pulse, NPLocalShop,
FBF07Pulse, NZFrame, TYGuideShop. Far logic never slowed them (they were not in its slowed classes).
Fix tried: Performance `[Performance] SlowCarMods` (default 1) -- those actors tick twice a second on any car without a
PlayerController or PlayerState (parked and AI cars); a player's own and remote players' cars keep every frame.

A/B, same sitting, two rounds each (all mods on, Arini B, new Sea):

| | round 1 | round 2 | mean |
|---|---|---|---|
| Performance as installed | 59.0 | 59.4 | 59.2 |
| SlowCarMods, 0.5 s | 70.1 / 70.8 | 69.9 / 70.2 | 70.5 |
| **SlowCarMods, 5 s** | 74.9 | 75.3 | **75.1** |
| AusV pak off (ceiling) | 75.9 / 76.3 | 76.8 / 77.1 | 76.7 |

At 0.5 s the throttled tick still cost ~5 fps: a tick after a gap does the tuner's time-gated work (shop refresh, turbo
sound refresh) every time, so fewer ticks is what pays. **Shipped at 5 s** (mt_loader c8d4f25, installed): ~+16 fps,
within ~1.5 fps of the pak off. The car is read from the tuner's `VehicleRef` (filled from GetParentActor every tick, so
also on a client, where its SetOwner never runs), else its Owner; a car with a PlayerController or PlayerState gets
its tuner back at full rate on the next pass. Checked (carmods_probe, 02:52): the player controller took a parked
Golima_Semi -- its tuner went from 5 s back to its own 0.05 s within 5 s. (ServerEnterVehicle from a plugin did not
seat the character; Possess did.) Not heard in game yet: AusV's flutter / nitrous on a car you drive. Off: `SlowCarMods=0`.
