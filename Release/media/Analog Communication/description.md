# Analog Communication

## Short description

Talk to other players over a CB radio in your vehicle, or over a ham radio you carry on foot, with real radio sound that fades with distance.

## Long description

Motor Town has voice chat, but no radio. Analog Communication gives every vehicle a CB rig and adds a handheld ham radio to the tech store. Hold Home to talk, and every player tuned to your frequency and within range hears you through the radio: band-limited and crunchy, with the key-up click, the roger beep and the squelch tail when you let go. The further away they are, the more hiss, crackle and fading they hear, until you break up at the edge of range.

### What you get

- **A CB in every vehicle.** Hold Home to talk. End and Ctrl+End step through the channels, and the frequency shows on screen.
- **A ham radio to carry.** Buy the Ham Radio at the tech store and hold it in your hand to talk on foot.
- **A radio faceplate in game.** Ctrl+Home opens it over the game: frequency, signal meter, volume, squelch, mic gain and roger beep. Tune it by dragging the dial, with the arrows, or by typing a frequency. You can switch between the CB and the ham radio and pick which one you talk on.
- **The game's voice chat too.** Talking also keys the game's own voice chat (G), so the people around you hear you in person as well. You can switch this off on the faceplate.
- **Sound by distance.** The signal gets weaker the further away the other player is, with more hiss, crackle and fading.
- **Half duplex, like a real rig.** While you talk you don't hear others.

### What you need

- Plugin Loader (its own download).
- A microphone.
- Everyone you want to talk to needs Analog Communication too.

This download has two parts: the plugin, and a small pak with the Ham Radio item. Install both.

### Install

1. In Steam, right-click Motor Town > Manage > Browse local files.
2. Drag the MotorTown folder from this download into that window and let it merge.
3. Start the game. In the main menu, open Mods [Review] and switch on qxZap_CBRadio_P. The game keeps a new pak switched off until you allow it.

Settings are in MotorTown\Binaries\Win64\plugins\cb_radio.ini, created on first launch, and the faceplate writes them for you. Keys can be changed there under [Keys]. Disabled=1 under [General] turns the plugin off.

### Good to know

- Voice goes straight from player to player through Steam, the same way the game connects you. Nothing runs on the server, and the server needs nothing installed.
- Your microphone is only open while you hold the talk key.
- No DataTable Framework needed. If you use it, the Ham Radio still works.
