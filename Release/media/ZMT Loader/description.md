# ZMT Loader

## Short description

Automatic modpack collision solver.

## Update notes (22 Dec 2026)

- Updated for Motor Town 0.7.21.
- Fixed vehicles and shop items costing 0 after ZMT Loader added a mod's vehicles or items.
- Mod vehicles are now added at the main menu, so one you parked is still there when you load your world.

## Long description

Some mods add items, parts, vehicles or decals in a way the DataTable Framework doesn't know about, so they go missing in game.

ZMT Loader finds those additions in your loaded mods and adds them to the DataTable Framework when the game starts, so you don't miss anything. It keeps a fingerprint of your mods and only checks again when you add, remove or update one.

It doesn't change any of your mods. It writes one small pak of its own, ZMT_Output_Fix_100_P.pak, into your Paks folder, which you can switch on in Mods [Review] to keep the result without ZMT Loader. To turn that off, set Write=0 under [FixPak] in its settings. To remove everything, delete ZMT Loader and that pak.

Requires:
- DataTable Framework
- Plugin Loader

Settings: MotorTown\Binaries\Win64\plugins\zmt_loader.ini (created on first launch).

Source and releases: https://github.com/qxZap/ZMTLoader

## Discord message

ZMT Loader got updated, and it's very different now.

It runs with the game instead of as a separate program, and it needs Plugin Loader and DataTable Framework. It does the same job, just for the DataTable Framework.

In short: it fixes mods compatibility
