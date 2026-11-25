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
