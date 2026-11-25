# ZMT Loader

## Short description

Makes your installed mods work together with the DataTable Framework automatically: at startup it finds the data tables your mods add that the framework does not list yet and adds them to the framework, in memory, with nothing copied or changed on disk.

## Long description

Mods that add parts, vehicles, items or character parts do it through the game's data tables. The DataTable Framework lets many mods share those tables instead of overwriting each other, but only for the tables it knows about. A mod made without the framework, or updated after it, can end up with its content missing from the game.

ZMT Loader closes that gap. When the game loads, it looks at the data tables your installed mods add, compares them with what the framework already lists, and adds the missing ones to the framework's lists, using the game's own way of combining tables. It does this in memory every time you play. Nothing is written to your Paks folder and no other mod's files are copied, changed or shipped.

### What it does

- Finds the data tables your mods add and adds them to the matching DataTable Framework list (items, vehicles, vehicle parts, character parts and the others the framework covers).
- Only adds what is missing. Tables the framework already lists, and the game's own tables, keep their place, so nothing that works today is overridden.
- Leaves out mods you switched off in the game's Mods [Review] menu.
- Remembers your setup: it fingerprints your installed mod files and only looks again when you add, remove or update a mod.
- Writes what it did to plugins\logs\ZMTLoader: which tables were added to which list, and the row counts before and after.
- Works on dedicated servers too.

It runs once, a few seconds after you load in; the change itself takes a few milliseconds.

### What you need

- Plugin Loader (its own download).
- DataTable Framework (its own download).

### Install

1. In Steam, right-click Motor Town > Manage > Browse local files.
2. Drag the MotorTown folder from this download into that window and let it merge.

Settings are in MotorTown\Binaries\Win64\plugins\zmt_loader.ini, created on first launch. DryRun=1 under [AutoPatch] makes it only write what it would do and change nothing. Disabled=1 under [General] turns it off.

### Good to know

- It changes nothing on disk. Remove the DLL and the game is exactly as it was.
- Multiplayer: like the DataTable Framework itself, it changes your game's data, so a server that checks game data needs the same mods (and ZMT Loader).
- Credits: built on the DataTable Framework.
