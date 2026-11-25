# ZMT Loader

## Short description

Automatic modpack collision solver.

## Long description

Some mods add items, parts, vehicles or decals in a way the DataTable Framework doesn't know about, so they go missing in game.

ZMT Loader finds those additions in your loaded mods and adds them to the DataTable Framework when the game starts, so you don't miss anything. It keeps a fingerprint of your mods and only checks again when you add, remove or update one.

Nothing on disk is changed. Remove it and your game is back to how it was.

Requires:
- DataTable Framework
- Plugin Loader

Settings: MotorTown\Binaries\Win64\plugins\zmt_loader.ini (created on first launch).

Source and releases: https://github.com/qxZap/ZMTLoader

## Discord message

ZMT Loader got updated, and it's very different now.

It runs with the game instead of as a separate program, and it needs Plugin Loader and DataTable Framework. It does the same job, just for the DataTable Framework.

In short: it fixes mods compatibility
