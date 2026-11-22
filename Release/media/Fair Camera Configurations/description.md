# Fair Camera Configurations

## Short description

Takes the see-through vehicle view out of the camera cycle: C goes third person, far, first person, on every vehicle.

## Long description

Motor Town's camera cycle has a view that hides the vehicle's body, so you can see straight through your own cab. Fair Camera Configurations removes it. Pressing C steps through third person, far third person and first person.

### What you get

- No see-through view on C: third person, far, first person.
- A game saved in the see-through view starts in first person instead.
- Every vehicle, vanilla and modded alike.

### What you need

- Plugin Loader (its own download).

### Install

1. In Steam, right-click Motor Town > Manage > Browse local files.
2. Drag the MotorTown folder from this download into that window and let it merge.

Settings are in MotorTown\Binaries\Win64\plugins\fair_camera_configurations.ini, created on first launch. Disabled=1 under [General] turns the plugin off.

### Good to know

- Only your own camera changes. Each player installs it for themselves; the server needs nothing.
- If a game update moves the camera code, the plugin leaves the camera as it is and writes that in its log, rather than guessing.
