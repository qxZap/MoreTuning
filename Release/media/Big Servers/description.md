# Big Servers

## Short description

Find and join servers with more than 100 slots, and host one yourself.

## Long description

Motor Town caps a dedicated server at 100 slots, whatever its settings say, and its server list has been hiding servers with more. Big Servers fixes both: one dll that does the player's part on your game and the host's part on a dedicated server.

### What you get

- On your game: servers the list marks as hidden for having more than 100 slots show up like any other, and you can join them.
- On a dedicated server: the slot count you set in DedicatedServerConfig.json is the one the server uses, past 100, with no launch options or ini edits.

### What you need

- Plugin Loader (its own download), on the game and on the server.

### Install

1. In Steam, right-click Motor Town > Manage > Browse local files. For a dedicated server, open the server's folder instead.
2. Drag the MotorTown folder from this download into that window and let it merge.

On a server, set "MaxPlayers" in DedicatedServerConfig.json to the slots you want (for example 200) and start it as usual.

Settings are in MotorTown\Binaries\Win64\plugins\big_servers.ini, created on first launch: [Client] ShowHidden=0 stops showing big servers, [Server] MaxPlayers sets the slots instead of the json, and Disabled=1 under [General] turns the plugin off.

### Good to know

The server list may show a big server as 100 slots; the server itself still uses the number you set. If the list hides big servers, players need Big Servers on their own game to see yours. A server with 100 slots or fewer needs nothing; the plugin leaves it alone.
