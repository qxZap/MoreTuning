# Capitalist Economy

## Short description

Cargo pays for what it really is: its weight, its size, how fragile it is and how far it really travels. Every cargo can be stacked, big loads lose the volume discount, warehouses hold ten times more, and your company's NPC buses, taxis and food deliveries count toward town status.

## Update notes (22 Dec 2026)

- Updated for Motor Town 0.7.21.
- Fixed cargo getting more expensive every time you loaded your world. The game now saves waiting cargo with its price, and Capitalist Economy raised that price again on every load. Cargo that already grew to a silly price goes back to a normal one.

## Update notes (26 Nov 2026)

- Works with MTNet's templates: a setting your MTNet template sets is now left to MTNet. Before, Capitalist Economy wrote its own value over it about two minutes into the world, so MTNet's Cargo Stack Unlimited was undone (the stack height went back to 8.4 m).

## Long description

In vanilla the pay per kilometre barely follows weight: a one-kilo pizza earns 120 per km and a 16.5 tonne container 500, so a truck earns six times more with 24 pallets than with one container. Capitalist Economy reprices every cargo as it spawns, so a load pays for what it is.

### What you get

- Pay by weight and size: heavy loads, and light but bulky ones, pay more per km; tiny ones pay a bit less. The game's own rate stays the anchor, so prices stay close to vanilla.
- Fragile cargo pays more, and oversize loads pay half again.
- Real distance: part of the pay follows the road, part the straight line between pickup and drop-off.
- Slow, rough routes pay as off-road.
- No volume discount: a full truck earns its full pay, not less per piece.
- Every cargo can be stacked.
- Works on every cargo table, including other mods' cargo.
- Ten times the storage at every delivery point and warehouse.
- Your company keeps more: company trucks, buses and taxis pay the company 70% of what they earn.
- NPC drivers raise town status: your company's buses raise the bus rating of the towns they stop in, its taxis the taxi rating of the town they drop off in, and food they deliver counts toward food supply. Bus and taxi credit fades slowly when the service stops, the way the game's own ratings do.

### Why a plugin and a pak

The plugin does the pricing, and it changes every cargo table in memory, other mods' included. But the plugin starts after the game has already read its tables, so the pak carries the game's own cargo table with stacking on and the volume discount off, for what the game takes at load. Install both.

### What you need

- Plugin Loader (its own download).
- DataTable Framework is recommended: with it, Capitalist Economy's cargo table sits alongside every other cargo mod's.

### Install

1. In Steam, right-click Motor Town > Manage > Browse local files.
2. Drag the MotorTown folder from this download into that window and let it merge.

Settings are in MotorTown\Binaries\Win64\plugins\capitalist_economy.ini, created on first launch:
- [Pay]: the weight curve, the size rule, the fragile and oversize bonuses, the road share, and switches for the volume discount (FlatPay) and stacking (StackAll).
- [Storage] Multiplier: storage size (10 by default, 1 is vanilla).
- [Cvars]: the economy settings (profit shares and more); Enabled=0 leaves the game's own. A setting an MTNet template sets is left to MTNet.
- [Town]: how much each NPC bus stop and taxi fare adds, and how fast bus credit fades; Enabled=0 turns NPC credit off.
- [General] Disabled=1 turns the plugin off.

### Multiplayer

The server pays, so on a dedicated server Capitalist Economy has to be installed on the server. Storage, the economy settings and NPC town credit all work on whichever machine runs the world: your own game in single player or when you host, the server on a dedicated server. On someone else's server your game leaves them alone. The pak changes the cargo table, so you can't join a vanilla server with it installed.
