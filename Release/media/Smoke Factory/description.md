# Smoke Factory

## Short description

Tyre smoke that lasts longer, gets bigger and rises into the air, and thick dust off dirt and snow that hangs where you drove.

## Long description

Smoke Factory changes the game's own tyre smoke and the dust your wheels raise. Every vehicle gets it, nothing to fit or tune.

### What you get

- Smoke that hangs around two and a half times longer.
- Puffs half again as big.
- Smoke that rises instead of hugging the ground.
- Smoke that stays where you slid instead of chasing the car.
- Dust off dirt that is thick, stays put and hangs in the air instead of being flung far behind powerful cars.
- Snow dust: the game gives snow none, this gives it the same white cloud.
- On the game's Low effects setting the smoke and dust stay close to vanilla, to spare your frame rate.

### What you need

- Plugin Loader (its own download).

### Install

1. In Steam, right-click Motor Town > Manage > Browse local files.
2. Drag the MotorTown folder from this download into that window and let it merge.
3. Start the game and enable qxZap_SmokeFactory_P under Mods [Review] in the main menu.

Settings are in MotorTown\Binaries\Win64\plugins\smoke_factory.ini, created on first launch.
- [Smoke], the tyre smoke: StartTemp (200) and FullTemp (260), the tyre temperature in °C where smoke starts and where it is thickest, LifetimeScale (2.5), SizeScale (1.5), RiseSpeed (40), DragScale (0.3), InheritScale (0.3), and LowEffects=1 to keep smoke and dust near vanilla whatever your settings.
- [Dust]: LifetimeScale (6), SizeScale (1.5), PuffScale (3), DensityScale (2), VelocityScale (0.4), VelocityCap (400), DragScale (2.5), Hold (0.3, lower keeps the cloud thick for longer).

Restart the game after a change. Disabled=1 under [General] turns the plugin off.

### Multiplayer

The smoke and dust are drawn on your own screen, so you see them on every car, yours and other players'.
