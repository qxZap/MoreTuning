# Performance night 2026-11-27 (02:10-09:00)

Rule from the user (11-26/27): Performance never freezes or slows vehicles. Parked/far/unseen vehicle savings are
off (ParkedCars, ParkedEngines, ParkedWheels, FarCarsAsleep, NearUnseenCars = 0; default 0 since mt_loader 0be45ab).
Everything below is measured with those off, all mods on, at the saved city spot, Performance's 10 s fps lines.
Harness: scratchpad `xr/night27.py` (restores CustomPak.ini, the save, zmt_loader.ini, performance.ini, version.dll).

## Loader watch filter (f2b5c2f) vs the loader before it

| run | fps |
|---|---|
| current loader, round 1 / 2 | 60.3 / 60.9 |
| loader before the filter, round 1 / 2 | 60.7 / 62.2 |

No gain (the old one is, if anything, 1 fps ahead -- noise). The filter's 6% on 11-24's profile was a boat session
with the Sea plugin's watch list; at the city spot it buys nothing measurable. Not a reason for a loader v1.1.

## Lean world, with the vehicle savings off

Ten Ctrl+Delete toggles, 25 s apart: **on 63.3, off 46.1 (+37%)**, every pair the same way. What is left in lean world
(mirrors on cars nobody drives, despawn timers, markers and widgets slowed, far non-car logic, GC 600 s, SlowCarMods)
carries more than the whole lean world did on 11-25 (+17.7%) -- the AusV tuner throttle is in it now.

## Where the game thread goes now (profile 02:59, 1047 samples)

- exe+22970e0 22.2% self + its leaf filter exe+20103a0 6.7% = **~29%** (11-25 with the vehicle savings on: ~18%).
  The growth fits the parked cars' wheel suspension traces being back; those stay, by the rule above.
- Slate paint (1b59400 / 1b73910 / 1b59d10) ~10%, Blueprint VM (19e0160) 3.6%, font/text (1a91f90) 3.3%.
- The caller chains are not trustworthy: exe+1b172a0 is Slate's MakeBox (switch on brush DrawAs 2 = Box,
  4 = RoundedBox, appends a draw element), and the profiler puts the tree walk "under" it -- stale return addresses
  from the stack scan. Only self time is reliable; experiments settle the rest.

## Physics query settings, live A/B (03:08-03:14) -- stopped by a crash

Performance's CvarBench, 25 s windows against the baselines either side:

| variable | value | fps vs baselines |
|---|---|---|
| p.aabbtree.DynamicTreeLeafCapacity | 4 | 61.3 vs 63.2 / 59.3 (noise) |
| p.aabbtree.DynamicTreeLeafCapacity | 16 | 57.8 vs 59.3 / 62.1 (-4%) |
| p.aabbtree.splitonvarianceaxis | 0 | 61.4 vs 62.1 / 64.3 (-3%) |
| p.aabbtree.splitataveragecenter | 0 | 64.8 vs 64.3 / 62.1 (+2%, noise) |

**Setting `p.Chaos.AccelerationStructureSplitStaticDynamic 0` live crashed the game** (03:13:50, access violation
reading 0x260, game frames only; crash folder UECC-...F57EFA12...). Structural switches cannot be A/B'd live; the
rest of the list (dirty tree, far bodies out of the BVH, query-only isolation, dynamic tree off) was not reached.
None of the safe ones moved the frame rate; nothing here to ship.

## The HUD costs ~10 fps: W_InGameHUD_C (HUD probe, 03:18-03:32)

Plugin `hud_probe.cpp` (mt_plugin_HudProbe.dll, one-off): in the world, 40 s phases, each group set Collapsed and put
back after; the HUD as it is between them. 1248 top-level widgets showing (a widget not inside another's tree),
2061 WB_Icon_Base_C, 1276 WidgetComponents.

| hidden | count | fps |
|---|---|---|
| nothing (base0..base4) | | 60.1 / 63.2 / 63.5 / 64.5 / 65.4 |
| every top-level widget | 1248 | 64.2 (68, 62, 57, 70 -- re-layout hitches) |
| map/marker icons WB_Icon_Base_C | 2014 | 63.9 |
| world-space WidgetComponents | 1253 | 62.8 |
| W_Marker_C / W_PriceMarker_C / W_SignText_C / W_VehicleSellerMarker_C | 505 / 135 / 150 / 218 | 65.8 / 66.4 / 66.7 / 66.1 |
| W_BusStopSignText_C | 168 | 62.0 |
| **W_InGameHUD_C (the main HUD)** | **1** | **73.2 (68.8, 73.7, 75.2, 75.3)** |

The markers, icons and world widgets cost at most ~1-2 fps each. **The one main HUD widget costs ~9-10 fps (+13-15%
hidden).** A collapsed widget is neither painted nor ticked, so it is its paint or its (Blueprint) tick. Next: which
part of it (hudkids run: each user widget inside its tree hidden in turn).

### Inside the main HUD: it is the minimap (hudkids run, 03:41-04:05)

Each of the 32 user widgets in W_InGameHUD_C's tree hidden alone, 40 s each (the HUD as it is: 61.9 at the start,
65.8 at the end). Everything sits at 58-66 (noise, drifting up over the run) except:

| hidden | fps |
|---|---|
| **MinimapWidget (W_Minimap_C)** | **71.2 (70.5, 71.7, 71.1, 71.6)** |

**The minimap costs ~7 fps (+11% hidden), most of the main HUD's ~10.** Not its icons: hiding all ~2000
WB_Icon_Base_C changed nothing. So it is the map drawing itself -- likely the road network (Arini's is large),
painted every frame. Next: which part of the minimap (hudmm run), and whether Slate's global invalidation /
retained rendering (cvslate run) caches it.

### Slate caching does not help (cvslate run, 05:07-05:10)

| variable | value | median vs baselines |
|---|---|---|
| Slate.EnableGlobalInvalidation | 1 (was 0) | +4.3% (each: -1%, +4%) -- noise |
| Slate.EnableRetainedRendering | 1 (already 1) | -- |

### Inside the minimap: the navigation map (hudmm run, 05:14-05:34)

W_Minimap_C (native parent MinimapWidget -> MapBaseWidget: tile map, icon rows, an icon widget pool) holds
NavigationMapWidgetBP_C (native NavigationMapWidget, no child widgets; properties: ZoneVolumeBrush,
ZoneVolumeLineColor, ZoneVolumeFont, PoliceAreaBrush). Each widget class in the minimap's tree hidden in turn:

| hidden | count | fps |
|---|---|---|
| nothing (start / end) | | 63.7 / 66.0 |
| **NavigationMapWidgetBP_C** | **1** | **69.9** |
| Overlay (holds the map, ~the whole minimap) | 233 | 71.4 |
| icons, images, texts, blur, borders, compass, speed sign | | 62-67 (noise) |

**The navigation map widget is ~5 of the minimap's ~7 fps**, all native drawing. Next (hudnav run): switch its
zone brush / police brush / zone font / zone line colour off live, one at a time, to see what it draws that costs.

### hudnav run (05:59-06:07) -- INVALID: it changed the fullscreen map's navigation map, not the minimap's

Live object, offsets from the class (ZoneVolumeBrush +720, ZoneVolumeLineColor +896, ZoneVolumeFont +912,
PoliceAreaBrush +1008; brush DrawAs +28 was 3 = Border, font size 32), each switched off for 40 s:

| switched off | fps | baselines either side |
|---|---|---|
| zone brush (NoDrawType) | 59.7 | 62.7 / 64.5 |
| police brush | 64.2 | 64.5 / 64.5 |
| zone font size 0 | 65.7 | 64.5 / 64.7 |
| zone line alpha 0 | 63.5 | 64.7 / 65.1 |
| all four | 64.7 | 65.1 / 66.0 |

None of it is the cost. So it is something else the native widget does every frame -- the GPS route (drawn, or
worked out) is the candidate: the test spot has an active delivery with a route. Next: a game-thread profile with
the navigation map hidden against one with it shown (navprof / profile2), to see whether the 29% tree walk
(22970e0 + 20103a0, "NavigationData" nearby) is route work rather than physics.

**Correction (06:58):** there are two NavigationMapWidgetBP_C, the fullscreen map's (collapsed) and the minimap's.
The hudnav and navprof1 runs found the first one ("nav map hidden (0)": it was already collapsed), so their
results say nothing. The probe now takes the one whose outer is a live W_Minimap_C's tree; both reruns follow.
Same-sitting profile with the map showing (profile2, 06:56): 22970e0 18.4%, 20103a0 5.1%, 2495120 3.6%.

### The minimap's navigation map, the right instance (07:50-08:13)

Five NavigationMapWidgetBP_C exist: four templates (in the W_EmbededMapFreeSize / W_EmbededMap / W_Minimap /
W_WorldMap classes, flags 0x280008) and the live one in the minimap (vis 4 = SelfHitTestInvisible). The probe now
takes the live, showing one inside a live W_Minimap_C.

**Its settings do not matter** (hudnav3): zone brush off 57.2 (bases 59.8 / 61.4), police brush 61.0 (61.4 / 63.0),
zone font 0 63.4 (63.0 / 64.6), zone line alpha 0 64.8 (64.6 / 63.9), all four 65.2 (63.9 / 66.3).

**Hidden, the tree walk shrinks** (game-thread profiles, 150 s each):

| | 22970e0 | 20103a0 | sum |
|---|---|---|---|
| map showing (profile2, 06:56) | 18.4% | 5.1% | 23.5% |
| navigation map hidden (navprof3, 07:57) | 14.8% | 3.6% | **18.4%** |

So the minimap's navigation map widget drives ~5 points of the tree walk every frame (the ~5 fps). The rest of the
walk (~18%) is other systems.

**Its native code** (vtable diff against UserWidget, 08:12; past slot ~150 the diff runs into other vtables):
- NavigationMapWidget overrides slots 110 (exe+5974500, small: stores its geometry), **112 (exe+59874e0, NativeTick:
  calls the UserWidget tick first)** and 113; its NativePaint is **exe+597f540** (65 KB, the 8-argument paint signature).
- W_Minimap_C / MinimapWidget overrides slot 112 too: **exe+5986e60 (NativeTick, this/geometry/delta)** -- the
  function the 11-25 profile already listed at ~22% inclusive -- plus 89, 108, 111.
- Decompiles in D:\MT\ghidra_proj\decomp (Ghidra 12.2 -- the project does not open in 12.1.4).

### Throttling the ticks does not help -- the cost is the navigation map's paint (hudthr run, 08:17-08:24)

Vtable slot 112 swapped (api->patch_bytes) for a hook that runs the original NativeTick for the target only every
6th frame (delta accumulated); every other instance untouched; slot put back after.

| | fps | baselines either side |
|---|---|---|
| navigation map tick 1 in 6 | 63.3 / 64.5 | 62.1, 64.2 / 64.2, 64.2 |
| minimap (MinimapWidget) tick 1 in 6 | 62.5 / 64.2 | 64.2, 61.5 / 61.5, 63.2 |

Noise. The ~5 fps is in **NavigationMapWidget's NativePaint (exe+597f540, vtable slot 113)**: it drives the tree walk
while painting -- most likely a spatial query for what lies inside the minimap's view (roads/zones), every frame.

### Crashes tonight (both mine, not the game's own)
- 03:13:55: `p.Chaos.AccelerationStructureSplitStaticDynamic 0` set live (CvarBench).
- 04:25:22: the first hudmm run, which picked the minimap's template and called SetVisibility on 18,625 non-widget
  objects (fixed: live instance, Widget subclasses only). Access violation reading 0xffff..., game frames only.

## Summary

| lead | result |
|---|---|
| Loader watch filter (v1.1?) | no gain at the city spot -- not a reason for a release |
| Lean world with the vehicle savings off | **+37%** (63.3 vs 46.1) -- the rest of it is worth keeping |
| Physics query settings | nothing among the safe ones; structural ones crash when switched live |
| Slate global invalidation / retained rendering | nothing |
| **HUD** | **main HUD ~10 fps -> the minimap ~7 -> its navigation map's paint ~5** (the rest of the minimap ~2) |

Nothing to ship tonight. Next:
1. The same minimap probe with Arini's map off: if the minimap is much cheaper on the vanilla map, the cost is the
   amount of map content the navigation map queries/paints (Arini's roads) -> a data-side fix for the Arini session
   (fewer, merged segments for the map), not a plugin.
2. If it costs the same on vanilla: a paint hook on slot 113 (draw at a lower rate is not possible without a retainer;
   but the query result could be cached) -- needs the decompile of 597f540's callees (59xxxxx MT code).
3. A user-side option meanwhile: the minimap off costs nothing but the minimap (+~11%).

Tools: plugins/hud_probe.cpp (modes: default groups, HUD_CHILDREN, MINIMAP_PARTS, NAVMAP, NAVHIDE, NAVVT, NAVTHROTTLE),
scratchpad xr/night27.py (tags base, oldloader, lean, profile, cv, cvslate, hud*, hudkids, hudmm, hudnav, navprof,
hudvt, hudthr).
