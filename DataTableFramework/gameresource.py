"""The framework's GameResource and Decals composite: rtwin's slot decals, and the one GameResource every mod can share.

Vanilla Decals (/Game/DataAsset/Decals) is a plain DataTable, so nothing can add rows to it the way the framework adds
mod tables to the 14 composites. The fix: ship a CompositeDataTable AT that same default path (overriding vanilla's
plain table, exactly as Slide's compat does), so GameResource -- vanilla's or Arini's -- reads it with no redirect. Its
parents are the framework's own Decals_Vanilla (a copy of vanilla's 509 rows, since the composite cannot parent itself),
then the registered mod decal tables (registry "adopted" -> "Decals", in Slide's-compat order), then rtwin's Slot01..32
DT_Decals. A missing parent is skipped. The Slot01 slot is Overlord's own composite over DT_HX8_Decals, so the slots
reach those 9 rows without the framework naming that one mod's table.

The framework ships only the Decals composite, never GameResource (the user, 19 Nov): a GameResource in the framework
outranks every mod's and carried Arini's world map bounds to players without the Arini Map, whose roads then sat shifted on
the map view. Arini's own pak ships its GameResource -- its bounds plus redirect_decals -- and wins with the framework
out of the way. Without Arini, vanilla GameResource reads vanilla Decals and the slots stay unused (none ship today).
redirect_decals / patch_worldmap stay for building Arini's copy.

    python DataTableFramework/gameresource.py          python DataTableFramework/gameresource.py demo
"""
import copy
import json
import os
import subprocess
import sys
import tempfile
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402
from run import MOD, WORK, add_import, imp, load, make_table, props, save, write_table, add_parents  # noqa: E402
from pipeline import VANILLA, from_json, register_names, to_json  # noqa: E402

DECALS = "/Game/DataAsset/Decals"            # ship the composite at the game's own default path
DECALS_OLD = "/Game/DataTableFramework/Decals/Decals"  # Arini up to 12 Nov points its GameResource here
DECALS_VANILLA = "/Game/DataAsset/Decals_Vanilla"  # our copy of vanilla's rows: the composite's first parent
SLOTS = 32
TEMPLATE_COMPOSITE = "Buffs"  # a small vanilla composite to build the Decals composite on
ARINI_PATCH = r"D:\MTLiveMap\dtf_patches\gameresource_worldmap.json"
ARINI_PAK = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\Paks\qxZap_Arini_P.pak"  # renamed from Arini_P.pak, 18 Nov
REPAK = r"D:\MT\PakMerge\repak.exe"


def prop(data, name):
    return next(p for p in data if p.get("Name") == name)


def worldmap(gr):
    """DriveMaps[0].WorldMap's property list."""
    maps = prop(gr["Exports"][0]["Data"], "DriveMaps")["Value"]
    return prop(maps[0]["Value"], "WorldMap")["Value"]


def arini_worldmap():
    """Arini's WorldMapLocation and WorldMapSize properties: their patch file, else the installed qxZap_Arini_P.pak."""
    if os.path.isfile(ARINI_PATCH):
        return json.load(open(ARINI_PATCH, encoding="utf-8")), ARINI_PATCH
    if not os.path.isfile(ARINI_PAK):
        sys.exit(f"FAIL: no Arini world map: neither {ARINI_PATCH} nor {ARINI_PAK}")
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([REPAK, "unpack", "-i", "MotorTown/Content/DataAsset/GameResource.*", "-o", t, ARINI_PAK],
                       check=True, capture_output=True)
        src = os.path.join(t, "MotorTown", "Content", "DataAsset", "GameResource.uasset")
        gr = load(to_json(src, os.path.join(WORK, "arini_gameresource.json")))
    wm = worldmap(gr)
    return {p["Name"]: p for p in wm if p["Name"] in ("WorldMapLocation", "WorldMapSize")}, ARINI_PAK


def patch_worldmap(gr, values):
    wm = worldmap(gr)
    for i, p in enumerate(wm):
        if p["Name"] in values:
            v = values[p["Name"]]
            if isinstance(v, dict) and "$type" in v:  # a whole property, copied from Arini's GameResource
                wm[i] = copy.deepcopy(v)
            elif isinstance(v, dict):  # {"X":..,"Y":..} from the patch file
                vec = p["Value"][0]["Value"] if isinstance(p["Value"], list) else p["Value"]  # struct -> its vector
                for k, x in v.items():
                    vec[k] = x
            else:
                p["Value"] = v
    missing = {"WorldMapLocation", "WorldMapSize"} - {p["Name"] for p in wm}
    assert not missing, missing


def redirect_decals(gr):
    """Point GameResource's Decals at the framework's composite (the import and its package)."""
    e = gr["Exports"][0]
    i = prop(e["Data"], "Decals")["Value"]
    obj = gr["Imports"][-i - 1]
    pkg = gr["Imports"][-obj["OuterIndex"] - 1]
    assert pkg["ObjectName"] == "/Game/DataAsset/Decals" and obj["ClassName"] == "DataTable", (pkg, obj)
    pkg["ObjectName"], obj["ObjectName"], obj["ClassName"] = DECALS, DECALS.rsplit("/", 1)[1], "CompositeDataTable"
    register_names(gr, [DECALS, "CompositeDataTable"])
    gr["Generations"][0]["NameCount"] = len(gr["NameMap"])


def build_decals_vanilla(van):
    """Our own copy of vanilla Decals' rows at /Game/DataAsset/Decals_Vanilla -- the composite's first parent, since a
    composite at /Game/DataAsset/Decals cannot parent itself. By value identical to vanilla (and to Maja's/Slide's
    copies), so shadowing them at _99_P loses nothing."""
    rows = van["Exports"][0]["Table"]["Data"]
    table = make_table(van, DECALS_VANILLA, rows)
    write_table(table, DECALS_VANILLA, MOD)
    return len(rows)


def composite_at(package, like, packages):
    """A composite at `package` with `like`'s row struct, no rows of its own (the game rebuilds a composite from its
    parents on load -- how every framework parent's rows reach the game) and exactly `packages` as parents, in order."""
    struct = imp(like, props(like["Exports"][0])["RowStruct"]["Value"])
    table, _ = run.composite(TEMPLATE_COMPOSITE)
    table = copy.deepcopy(table)
    e = table["Exports"][0]
    rs = props(e)["RowStruct"]
    old = table["Imports"][-rs["Value"] - 1]
    old["ObjectName"] = struct["ObjectName"]  # same class (ScriptStruct) and package (/Script/MotorTown)
    assert table["Imports"][-old["OuterIndex"] - 1]["ObjectName"] == imp(like, struct["OuterIndex"])["ObjectName"]
    e["Table"]["Data"] = []
    # later wins a same-named row
    plist = props(e)["ParentTables"]["Value"]
    first = table["Imports"][-plist[0]["Value"] - 1]
    table["Imports"][-first["OuterIndex"] - 1]["ObjectName"] = packages[0]
    first["ObjectName"], first["ClassName"] = packages[0].rsplit("/", 1)[1], "DataTable"
    del plist[1:]
    add_parents(table, packages[1:])
    name = package.rsplit("/", 1)[1]
    table["FolderName"] = package
    table["PackageGuid"] = "{" + str(uuid.uuid4()).upper() + "}"
    e["ObjectName"] = name
    register_names(table, [package, name, struct["ObjectName"], packages[0], packages[0].rsplit("/", 1)[1], "DataTable"])
    table["Generations"][0]["NameCount"] = len(table["NameMap"])
    return table, struct["ObjectName"]


def decals_composite(van, package=DECALS):
    """The framework's Decals: Decals_Vanilla, the registered mod decal tables, then the slots."""
    mods = run.adopted("Decals")
    slots = [f"/Game/ReservedRegistration/Slots/Slot{i:02d}/DT_Decals" for i in range(1, SLOTS + 1)]
    table, struct = composite_at(package, van, [DECALS_VANILLA] + mods + slots)
    return table, struct, mods


def write(table, package, tag, content=MOD):
    src = os.path.join(WORK, f"{tag}.json")
    save(table, src)
    out = os.path.join(content, *package[len("/Game/"):].split("/")) + ".uasset"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    built = from_json(src, out)
    return load(to_json(built, os.path.join(WORK, f"{tag}.check.json")))


def main():
    os.makedirs(WORK, exist_ok=True)
    van = load(to_json(os.path.join(VANILLA, "DataAsset", "Decals.uasset"), os.path.join(WORK, "Decals.vanilla.json")))
    n_van = build_decals_vanilla(van)
    table, struct, mods = decals_composite(van)
    back = write(table, DECALS, "Decals.framework")
    assert run.is_composite(back) and run.parents(back)[0] == DECALS_VANILLA and len(run.parents(back)) == 1 + len(mods) + SLOTS, run.parents(back)[:3]
    print(f"  Decals_Vanilla: {n_van} rows")
    print(f"  Decals composite at {DECALS}: {struct}, Decals_Vanilla + {len(mods)} mod tables + {SLOTS} slots ({len(run.parents(back))} parents)")
    old = write(decals_composite(van, DECALS_OLD)[0], DECALS_OLD, "Decals.oldpath")  # same list at the old path
    assert run.parents(old) == run.parents(back), run.parents(old)[:3]
    print(f"  Decals composite at {DECALS_OLD}: same parents, for older Arini")
    stale = os.path.join(MOD, "DataAsset")
    for f in ("GameResource.uasset", "GameResource.uexp"):
        if os.path.exists(os.path.join(stale, f)):
            os.remove(os.path.join(stale, f))  # shipped 9-19 Nov; GameResource is Arini's to ship now


def check(back):
    assert back["Exports"][0]["$type"].startswith("UAssetAPI.ExportTypes.NormalExport"), back["Exports"][0]["$type"]
    d = prop(back["Exports"][0]["Data"], "Decals")["Value"]
    assert back["Imports"][-d - 1]["ClassName"] == "CompositeDataTable"


if __name__ == "__main__":
    if sys.argv[1:] == ["demo"]:
        gr = {"Imports": [{"ObjectName": "/Game/DataAsset/Decals", "OuterIndex": 0, "ClassName": "Package"},
                          {"ObjectName": "Decals", "OuterIndex": -1, "ClassName": "DataTable"}],
              "NameMap": [], "NamesReferencedFromExportDataCount": 0, "Generations": [{"NameCount": 0}],
              "Exports": [{"Data": [{"Name": "Decals", "Value": -2}]}]}
        redirect_decals(gr)
        assert gr["Imports"][0]["ObjectName"] == DECALS and gr["Imports"][1]["ClassName"] == "CompositeDataTable"
        print("demo ok")
    else:
        main()
