"""stage_0720.py -- every download of the 0.7.20 release, one folder each, ready to zip.

    python Release/stage_0720.py            build Documents\\MoreTuning 0720 (rerunnable: it starts clean)
    python Release/stage_0720.py demo       self-check of the layout table, no copying

The user, 2026-11-18: "place them each plugin, each mod, each everything. So I know exactly which
download should I have". So every download is its own folder, laid out to drop onto the game folder
(Steam > Manage > Browse local files): a mod brings MotorTown\\Content\\Paks\\<pak>, a plugin brings
MotorTown\\Binaries\\Win64\\version.dll (the loader) and plugins\\mt_plugin_<Name>.dll. Each folder has a
README.txt: what it is, what it needs, what it works with.

The split the user asked for: a vehicle is bought in the game from its MOD (the boats, the ships and
the helicopter come with Boater Town), and what makes it move is a PLUGIN, a separate download -- the
Sea plugin for anything on the water, the Helicopter plugin for the aircraft. A plugin that has its own
sounds or meshes ships that pak inside its own download (ECU Tuning, Suspension Tuning, Capitalist).

Sources: the paks as installed in the game (what has been tested), the plugins from the loader's
build output (mt_loader\\out, the same files tools\\deploy.py installs).
"""
import os
import shutil
import sys

GAME = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown"
PAKS = os.path.join(GAME, "Content", "Paks")
PLUGINS = os.path.join(GAME, "Binaries", "Win64", "plugins")   # the installed plugins: what was tested is what ships
PANEL_PAK = r"D:\MT\MoreTuning\qxZap_QXPanel_P.pak"   # the tuning panel's widgets, also inside the ECU and Suspension paks
SERVER_PAK = r"D:\MT\MoreTuning\qxZap_MoreTuning_Server_P.pak"   # python ServerBuild/run.py --pack
# the loader ships as GitHub built it from the public source, so the download matches the release's hash
LOADER_RELEASE = "v1.1"   # qxZap/mt-plugin-loader; bump with each release/<version> branch
LOADER_DLL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work", "loader-" + LOADER_RELEASE, "version.dll")
MTNET_TEMPLATES = r"D:\MTLiveMap\mt_loader\plugins\mt_net_templates"
DEST = os.path.join(os.path.expanduser("~"), "Documents", "MoreTuning 0720")


def _release_name(env=r"D:\MTLiveMap\.env"):
    """The one mod + plugin name, MTMI_RELEASE_NAME in the island's .env (15 Dec 2026)."""
    try:
        for line in open(env, encoding="utf-8", errors="replace"):
            if line.startswith("MTMI_RELEASE_NAME=") and line.split("=", 1)[1].strip():
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return "BoaterTown"


RELEASE = _release_name()

WIN64 = os.path.join("MotorTown", "Binaries", "Win64")
PAKDIR = os.path.join("MotorTown", "Content", "Paks")

REQ = ("1 Required", )
# (group folder, download name, paks, plugin dll or None, one-line what, needs, works with)
DOWNLOADS = [
    # ---- what everything else stands on ----
    ("1 Required", "Plugin Loader", [], "LOADER",
     "The loader every plugin runs on (version.dll). On its own it does nothing visible.",
     "Nothing.", "Every download in 3 Bundles and 4 Plugins needs it: install it once, then add the plugins you want."),
    ("1 Required", "DataTable Framework", ["AAAA_DataTableFramework_99_P.pak"], None,
     "Lets several mods add parts, vehicles and cargo side by side instead of overwriting each other.",
     "Nothing.", "Every mod in 2 Mods that adds parts, vehicles or cargo needs it."),

    # ---- mods: paks, bought and used in the game ----
    ("2 Mods", "MoreTuning", ["qxZap_MoreTuning_P.pak"], None,
     "The parts pack: engines, transmissions, turbos, brakes and the cabin sound mix.",
     "DataTable Framework, and Maja's Trailer Works in its 0.7.21 version, from her mod page: the hitch hook and "
     "the MW winches are hers now.", "ECU Tuning plugin reads its supercharger and turbo parts (optional)."),
    ("2 Mods", "MoreTuning - Server", [SERVER_PAK], None,
     "MoreTuning for a dedicated server, so players with MoreTuning can join it: the same parts and stats, "
     "without the engine sounds a server cannot load (a server plays no sound; players keep the full mod).",
     "DataTable Framework, installed on the server too (the whole pak, as it is).",
     "If your players use MoreTuning - No Limits or Carbon, put those paks on the server too, unchanged: "
     "they are tables only."),
    ("2 Mods", "MoreTuning - No Limits", ["qxZap_MoreTuning_xNoLimits_P.pak"], None,
     "Any bumper, body part or headlight on any vehicle (they will not always sit right).",
     "DataTable Framework, MoreTuning.", ""),
    ("2 Mods", "MoreTuning - Carbon", ["qxZap_MoreTuning_yCarbon_P.pak"], None,
     "Carbon twins of the body parts: half the mass, fit any vehicle.",
     "DataTable Framework, MoreTuning.", ""),
    ("2 Mods", "MoreAttachments", ["qxZap_satigt3_MoreAttachments_P.pak"], None,
     "Hundreds of car parts as attachments, with paint and working lamps.",
     "DataTable Framework.", "Attachment Tweaks plugin: per-section lamp control (optional)."),
    ("2 Mods", "MoreAttachments - Premium", ["qxZap_satigt3_MoreAttachments_Premium_P.pak"], None,
     "The premium set of MoreAttachments.",
     "DataTable Framework, MoreAttachments.", ""),
    ("2 Mods", "Suspension Expansion", ["Z_SuspensionExpansion_P.pak"], None,
     "57 suspension parts.",
     "DataTable Framework.", ""),
    ("2 Mods", "Tehs Engine Sound Pack", ["Z_TehsEngineSoundPack_P.pak"], None,
     "Teh's 16 engines with their own sounds.",
     "DataTable Framework.", ""),
    # 15 Dec 2026, the user: ONE mod (the island + Boater Town's boats) and ONE plugin, both named RELEASE.
    ("2 Mods", RELEASE, ["qxZap_" + RELEASE + "_P.pak"], None,
     "The Arini island with Mangalia, the seabed, the reef and the racetracks, and Boater Town: the boats, ships "
     "and submarine with their dealers, the harbours and their sea lanes, the sea life. Replaces Arini Map and the "
     "old Boater Town pak: delete qxZap_Arini_P.pak and BoaterTown_P.pak. New name: enable it once in Mods [Review].",
     "DataTable Framework.",
     RELEASE + " plugin: drives and floats the boats, swimming, the harbours' capacity (without it boats sit on land)."),
    ("2 Mods", "Arini Vehicles", ["Biceps_P.pak"], None,
     "Arini's vehicles.",
     "DataTable Framework.", RELEASE + " mod (the island)."),
    ("2 Mods", "VehicleLabs", ["VehicleLabs_1_P.pak"], None,
     "Fuel pumps, the bulk economy, and body parts you can take off a vehicle.",
     "DataTable Framework.", RELEASE + " mod: its vehicle rows go on top of the island's."),
    ("2 Mods", "Crisp Sky", ["CrispSky_P.pak"], None,
     "A clearer, crisper sky.",
     "Nothing.", ""),
    # ---- bundles: a plugin and its own pak, shipped and installed together ----
    ("3 Bundles", "ECU Tuning", ["qxZap_ECUTuning_P.pak"], "mt_plugin_ECUTuning.dll",
     "Per-vehicle engine tuning in the garage: timing, fuel, boost, anti-lag; pops, bangs and flames. "
     "The pak is the turbo flutter, the supercharger whine and the tuning panel.",
     "Plugin Loader.", "MoreTuning (supercharger/turbo parts), Tehs Engine Sound Pack."),
    ("3 Bundles", "Suspension Tuning", ["qxZap_SuspensionVisuals_P.pak"], "mt_plugin_SuspensionTuning.dll",
     "Brakes & Suspension page: big brake kits, calipers and discs you can see and paint, per-axle suspension "
     "geometry, wheel alignment (camber, toe, caster) that shows on the tyres and changes the handling, and tyre pressure that "
     "changes your grip. Your setup "
     "is saved on the car and other players with the plugin see it. Off per car until you switch it on in the garage.",
     "Plugin Loader, DataTable Framework (for the big brake kits).", ""),
    ("3 Bundles", "Capitalist Economy", ["qxZap_CapitalistEconomy_P.pak"], "mt_plugin_CapitalistEconomy.dll",
     "Cargo pays by straight-line distance, real weight and size, and fragility.",
     "Plugin Loader.",
     "On a dedicated server it must be installed on the server too: the server pays."),
    ("3 Bundles", "Smoke Factory", ["qxZap_SmokeFactory_P.pak"], "mt_plugin_SmokeFactory.dll",
     "Longer-lasting, bigger, rising tyre smoke, and thick dust that hangs in the air off dirt "
     "and snow. The pak gives snow its dust.",
     "Plugin Loader.", ""),

    ("3 Bundles", "Analog Communication", ["qxZap_CBRadio_P.pak"], "mt_plugin_CBRadio.dll",
     "Talk to other players over a CB radio in your vehicle, or over a ham radio you carry on foot, with real radio "
     "sound that fades with distance.",
     "Plugin Loader.", "Players hear each other only if both have it installed."),

    # ---- plugins: one dll each; the loader is its own download ----
    ("4 Plugins", RELEASE + " (plugin)", [], "mt_plugin_" + RELEASE + ".dll",
     "Everything that moves on and under the water, in one plugin: boats and ships float and drive on the game's waves, "
     "swimming and diving, sea life, the harbour delivery points and water garages, cars that float, rentals at sea "
     "kept alive. Replaces mt_plugin_Sea.dll, mt_plugin_Swim.dll, mt_plugin_Boats.dll and mt_plugin_RentalGrace.dll: "
     "delete those (while one is there, its part of this plugin stays off).",
     "Plugin Loader, " + RELEASE + " mod.", ""),
    ("4 Plugins", "Helicopter", [], "mt_plugin_Helicopter.dll",
     "Makes the helicopter fly: W is the collective, steering yaws.",
     "Plugin Loader, " + RELEASE + " mod (the aircraft).", ""),
    ("4 Plugins", "Wheel Size Unlimited", [], "mt_plugin_WheelSizeUnlimited.dll",
     "Wheel radius and width tuning, and any wheel on any vehicle.",
     "Plugin Loader.", "A dedicated server needs the Plugin Loader and this plugin too, or it pulls sizes back to "
     "0.80 - 1.20 when a player joins (and their game saves that)."),
    ("4 Plugins", "Attachment Tweaks", [], "mt_plugin_AttachmentTweaks.dll",
     "Tools for any attachment: per-section lamp control; copy, paste and mirror in the placement window.\n"
     "100 attachments per vehicle instead of 20 when you play alone. With anyone else in the session (any server, or "
     "people joining you) it uses the game's normal 20 automatically, so it never stops you joining. Nothing to set.\n"
     "Scaled-down attachments (small round lights and the like) no longer disappear a few metres away.\n\n"
     "ATTACHMENTS 21 TO 100 ARE KEPT SAFE\n"
     "If the game ever saves without this plugin, it takes every attachment past the 20th off the vehicle. The plugin "
     "keeps a copy of them in %LOCALAPPDATA%\\MotorTown\\Saved\\SaveGames\\AttachmentStash.txt and puts them back the "
     "next time the vehicle spawns. Before it puts anything back, it copies your save folder to "
     "SaveGames_AttachmentTweaks_<date>.",
     "Plugin Loader.", "MoreAttachments."),
    ("4 Plugins", "Custom Plates", [PANEL_PAK], "mt_plugin_CustomPlates.dll",
     "License plates you design in the garage. The pak is the design panel: enable it once in Mods [Review].",
     "Plugin Loader.", ""),
    ("4 Plugins", "Rear Cam", [], "mt_plugin_RearCam.dll",
     "A backup camera on the dashboard screen while reversing.",
     "Plugin Loader.", ""),
    ("4 Plugins", "Search Box", [], "mt_plugin_SearchBox.dll",
     "A search field on the garage part list, the decal picker and the vendor list.",
     "Plugin Loader.", ""),
    ("4 Plugins", "Company Size Unlimited", [], "mt_plugin_CompanySizeUnlimited.dll",
     "Up to 100 company vehicles, a flat 50,000 a vehicle slot.",
     "Plugin Loader.", ""),
    ("4 Plugins", "Bulk Mod Control", [], "mt_plugin_BulkModControl.dll",
     "Enable All and Disable All buttons on the main menu's Mods [Review] screen. Takes effect at the next start.",
     "Plugin Loader.", ""),
    ("4 Plugins", "Vehicle Parker", [], "mt_plugin_VehicleParker.dll",
     "Ctrl+F10: every vehicle you own goes back to your list (campers stay).",
     "Plugin Loader.", ""),
    ("4 Plugins", "Quiet Popups", [], "mt_plugin_QuietPopups.dll",
     "Closes the 'Invalid vehicle type' pop-ups a save with missing mod vehicles opens.",
     "Plugin Loader.", ""),
    ("4 Plugins", "Time Keys", [], "mt_plugin_TimeKeys.dll",
     "Page Up sets the clock to noon, Page Down to midnight.",
     "Plugin Loader.", ""),
    ("4 Plugins", "Fair Camera Configurations", [], "mt_plugin_FairCameraConfigurations.dll",
     "Removes the see-through vehicle view: C goes third person, far, first person.\n"
     "Multiplayer: each player installs it for themselves; a server does not need it.",
     "Plugin Loader.", ""),
    ("4 Plugins", "Performance Town", [], "mt_plugin_PerformanceTown.dll",
     "More frames and fewer stutters: work the game does every frame for things you cannot see is done less often.",
     "Plugin Loader.", ""),
    ("4 Plugins", "Big Servers", [], "mt_plugin_BigServers.dll",
     "Servers with more than 100 slots: see and join them from the game, and host one with the slots set in its json.",
     "Plugin Loader, on the game and on the server.", ""),
    ("4 Plugins", "MTNet", [], "mt_plugin_MTNet.dll",
     "The in-game panel (Ctrl+F9) for server and console settings.",
     "Plugin Loader.", "Keep it off on a dedicated server."),
    ("4 Plugins", "ZMT Loader", [], "mt_plugin_ZMTLoader.dll",
     "Finds the items, parts, vehicles and decals your other mods add outside the DataTable Framework and adds "
     "them to it when the game starts. It doesn't change your other mods.",
     "Plugin Loader, DataTable Framework.", ""),
    ("4 Plugins", "Motortown Connect", [], "mt_plugin_MotortownConnect.dll",
     "The network side: direct IP connections.",
     "Plugin Loader.", ""),

    # ---- not for release: dev tools and held-back work, kept apart so they are not shipped by mistake ----
    ("5 Not for release", "Coordinates (dev)", [], "mt_plugin_Coordinates.dll",
     "Ctrl+F11 saves spots, #tp teleports. A tool for building the map.",
     "Plugin Loader.", ""),
    ("5 Not for release", "POI Teleport (dev)", [], "mt_plugin_POITeleport.dll",
     "#poi <name> goes to a saved point of interest. Reads plugins\\pois.txt.",
     "Plugin Loader.", ""),
    ("5 Not for release", "Swim animations (held back)", ["qxZap_Swim_P.pak"], None,
     "The swim montages. Held back: the game crashed when the swim played them; the " + RELEASE + " plugin ships "
     "with the animation off.",
     RELEASE + " plugin.", ""),
]

NOT_OURS = [
    ("MajasDecalPackV4.4_P.pak", "Maja's Decal Pack"),
    ("MajasDetailWorksV4-7.20_P.pak", "Maja's Detail Works"),
    ("MajasMoWheelWorksV6-7.20_P.pak", "Maja's Mo Wheel Works"),
    ("MajasMnTrailerworksV8-7.20_P.pak", "Maja's Trailer Works (V8, 0.7.20)"),
    ("Slides_Attachments_P.pak", "Slides Attachments"),
    ("Wormhole720_P.pak", "Wormhole (check whether it is ours)"),
]

INSTALL = """HOW TO INSTALL
1. In Steam, right-click Motor Town > Manage > Browse local files.
2. Drag the MotorTown folder from this download into that window and let it merge.
"""


SERVER_INSTALL = """HOW TO INSTALL (on the dedicated server, not on a player's game)
1. Open the dedicated server's folder (Motor Town Behind The Wheel - Dedicated Server).
2. Drag the MotorTown folder from this download into it and let it merge.
3. In the server's DedicatedServerConfig.json set "bAllowModdedVehicle": true, and under
   "GameDataValidation" set "bAllowVehicleAndPartsMismatch": true.
Players install the normal MoreTuning download. When they join, the game may say some game data
differs: that is the engine sounds, which only players have, and it is expected.
"""


def readme(name, what, needs, works, files):
    lines = [name, "=" * len(name), "", what, "", "GAME VERSION: 0.7.21",
             "NEEDS: " + needs.replace("Plugin Loader", "Plugin Loader 1.1 or later", 1)]
    if works:
        lines += ["WORKS WITH: " + works]
    lines += ["", "FILES:"] + ["  " + f for f in files] + ["", SERVER_INSTALL if name.endswith("Server") else INSTALL]
    return "\n".join(lines)


def plan():
    """Each download: (folder, [(source, relative destination)], readme text)."""
    out = []
    for group, name, paks, dll, what, needs, works in DOWNLOADS:
        folder = os.path.join(group, name)
        files = []
        for p in paks:
            files.append((os.path.join(PAKS, p), os.path.join(PAKDIR, os.path.basename(p))))
        if dll == "LOADER":
            files.append((LOADER_DLL, os.path.join(WIN64, "version.dll")))
        elif dll:   # the plugin alone: the loader is its own download, which every plugin needs
            files.append((os.path.join(PLUGINS, dll), os.path.join(WIN64, "plugins", dll)))
        if dll == "mt_plugin_MTNet.dll" and os.path.isdir(MTNET_TEMPLATES):
            for f in sorted(os.listdir(MTNET_TEMPLATES)):
                if f.endswith(".json"):
                    files.append((os.path.join(MTNET_TEMPLATES, f), os.path.join(WIN64, "mt_net_templates", f)))
        out.append((folder, files, readme(name, what, needs, works, [d for _, d in files])))
    return out


def index_text(downloads):
    lines = ["MoreTuning -- the 0.7.20 release", "================================", "",
             "Every folder is one download, laid out to drop onto the game folder.",
             "1 Required          what everything else stands on",
             "2 Mods              paks: parts, vehicles, the map -- bought and used in the game",
             "3 Bundles           a plugin and its own pak, one download: install both halves together",
             "4 Plugins           what makes things work: each one needs the Plugin Loader (1 Required)",
             "5 Not for release   dev tools and held-back work, kept apart on purpose",
             "",
             "A vehicle is bought from its MOD; a PLUGIN makes it move. The boats, ships and helicopter",
             "come with the " + RELEASE + " mod; the " + RELEASE + " plugin drives the boats, the Helicopter plugin flies it.",
             ""]
    group = None
    for folder, files, _ in downloads:
        g, n = folder.split(os.sep, 1)
        if g != group:
            group = g
            lines += ["", g, "-" * len(g)]
        size = sum(os.path.getsize(s) for s, _ in files if os.path.exists(s))
        lines.append(f"  {n:34} {size / 1048576:9.1f} MB")
    lines += ["", "NOT OURS -- installed here, but not part of this release (players get them from their authors):"]
    lines += [f"  {label}  ({pak})" for pak, label in NOT_OURS]
    return "\n".join(lines) + "\n"


def fetch_loader():
    """The GitHub-built version.dll of LOADER_RELEASE, downloaded once."""
    if not os.path.exists(LOADER_DLL):
        import subprocess
        os.makedirs(os.path.dirname(LOADER_DLL), exist_ok=True)
        subprocess.run(["gh", "release", "download", LOADER_RELEASE, "-R", "qxZap/mt-plugin-loader",
                        "-p", "version.dll", "-D", os.path.dirname(LOADER_DLL)], check=True)


def build(only=None):
    """only: download names to restage in place (the rest of DEST, zips included, is left alone)."""
    fetch_loader()
    downloads = plan()
    if only:
        downloads = [d for d in downloads if d[0].split(os.sep, 1)[1] in only]
        assert len(downloads) == len(only), f"unknown download in {only}"
    missing = [s for _, files, _ in downloads for s, _ in files if not os.path.exists(s)]
    if missing:
        sys.exit("FAIL: missing sources:\n  " + "\n  ".join(missing))
    if os.path.isdir(DEST) and not only:
        shutil.rmtree(DEST)
    for folder, files, text in downloads:
        root = os.path.join(DEST, folder)
        if only and os.path.isdir(root):
            shutil.rmtree(root)
        for src, rel in files:
            dst = os.path.join(root, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
        with open(os.path.join(root, "README.txt"), "w", encoding="utf-8", newline="\r\n") as f:
            f.write(text)
        print(f"  {folder}: {len(files)} file(s)")
    if only:
        print(f"{len(downloads)} download(s) restaged in {DEST}")
        return
    with open(os.path.join(DEST, "README.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(index_text(downloads))
    media = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media")
    if os.path.isdir(media):   # the mod-page kit: cover images and descriptions, one folder per download
        shutil.copytree(media, os.path.join(DEST, "Media"))
    print(f"{len(downloads)} downloads in {DEST}")


def demo():
    names = [d[1] for d in DOWNLOADS]
    assert len(names) == len(set(names)), "a download name is used twice"
    paks = [p for d in DOWNLOADS for p in d[2]]
    assert len(paks) == len(set(paks)), "a pak is in two downloads"
    dlls = [d[3] for d in DOWNLOADS if d[3] and d[3] != "LOADER"]
    assert len(dlls) == len(set(dlls)), "a plugin is in two downloads"
    assert not set(paks) & {p for p, _ in NOT_OURS}, "someone else's pak is in a download"
    for folder, files, _ in plan():
        if not folder.endswith("Plugin Loader"):
            assert not any(r.endswith("version.dll") for _, r in files), folder + " carries the loader"
        assert files, folder + " is empty"
        assert all(r.startswith("MotorTown" + os.sep) for _, r in files), folder + " is not a drop-in MotorTown tree"
    print("demo ok")


if __name__ == "__main__":
    # python Release/stage_0720.py only "BoaterTown" "BoaterTown (plugin)"   restage those downloads, nothing else
    demo() if sys.argv[1:] == ["demo"] else build(sys.argv[2:] if sys.argv[1:2] == ["only"] else None)
