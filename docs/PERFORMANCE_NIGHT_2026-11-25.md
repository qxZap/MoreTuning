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
