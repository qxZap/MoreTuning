# Performance Town

## Long description

Performance Town gives you more frames and fewer stutters in Motor Town, with nothing to set up. Install it and play.

Motor Town does a lot of work every frame for things you can't see or that don't need it that often: cargo you already loaded, traffic far away, parked cars making tire smoke, mirrors on cars nobody drives. Performance Town does that work less often or skips it, and removes the freezes some heavy one-off jobs cause. It changes nothing in your save and adds no game data.

### What you get

**Smoother busy places**
- AI traffic 120 to 200 m away moves the way the game already moves traffic further out. Standing still in a busy area no longer drags your frame rate down (86 -> 100 fps in our tests).
- Mirrors on cars nobody is driving are switched off, and your own mirrors refresh 30 times a second.
- The minimap, map markers and things far away update only as often as you can see them change.

**Cargo without the slowdown**
- Cargo you've loaded updates about twice a second instead of every frame (100 containers on a ship: 41 -> 74 fps).
- Loading containers onto a ship no longer freezes the game. Only the new container is placed, not every one already on board (330 containers on board: 45-50 fps).
- The dashboard of the vehicle you drive updates 30 times a second.

**No more regular hitches**
- The game's memory cleanup runs every 10 minutes instead of every minute, so the short freeze you got every minute or two is gone. Memory stayed flat over two-hour sessions.
- Vehicles nobody drives (parked, strapped on a trailer or a deck, on the ferry, being towed) no longer make tire smoke.

**Keeps your frame rate up by itself**
- It aims for your monitor's refresh rate, at most 144 fps, and never above the game's own frame limit.
- Below that it first lowers the render resolution a little at a time, and the game sharpens the picture back up so you barely notice. Only if that isn't enough does it lower view distance, grass and fog. It never touches shadows.
- A step that doesn't bring frames is undone and not tried again. If your PC is held back by the processor rather than the graphics card, almost nothing changes.
- When the frame rate holds again, it raises everything back. If your PC already reaches your refresh rate, you won't see any change.

**Lighter lighting**
- Motor Town uses its most expensive lighting (Lumen) even on Low settings. While the plugin is on, it uses the cheaper screen-space lighting and reflections instead. Shadows stay as the game draws them. Motor Town's flat-colour look loses very little from this.

### Compare it yourself

Press **Ctrl+Delete** while you play to switch the plugin off and back on. Off puts the game's own graphics settings back, so you can see the difference on your own PC.

### What you need

- Plugin Loader (its own download).

### Install

1. In Steam, right-click Motor Town > Manage > Browse local files.
2. Drag the MotorTown folder from this download into that window and let it merge.

### Updating from MT Performance

This is the same plugin under a new name. Delete `MotorTown\Binaries\Win64\plugins\mt_plugin_Performance.dll`. Your settings in `performance.ini` move over to `performance_town.ini` by themselves.

### Settings

Settings are in `MotorTown\Binaries\Win64\plugins\performance_town.ini`, created the first time you play with it. You don't need to touch it.

- `Disabled=1` under `[General]` turns the plugin off completely.
- `Governor=0` under `[Performance]` stops it from changing your graphics settings. The other savings stay on.
- `Lighting=0` keeps the game's own lighting.
- Every other line is for people who want to fine-tune. They're explained at github.com/qxZap/mt-performance.

While the plugin is on, the graphics settings it has changed ignore the in-game graphics menu until you restart the game.

### Multiplayer

It only changes how your own game runs and draws. Nothing is sent to other players and nothing a server checks is changed, so it works on any server, modded or vanilla.
