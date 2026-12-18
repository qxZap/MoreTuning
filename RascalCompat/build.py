"""Rascal Heavy Haul, repacked so it overrides no vanilla file (for its author, with his OK to redistribute).

    python RascalCompat/build.py [<RascalHeavyHaul_P.pak or the download zip>]
    python RascalCompat/build.py demo

What his pak ships, and why each part conflicts (checked 2026-12-18, his 2026-12-16 build, game build 27032234):
- Maps/Jeju/Jeju_World.umap/.uexp: the whole main map, i.e. current vanilla plus 13 MTDealerVehicleSpawnPoint actors.
  Any other mod that ships the main map (Boater Town does) loses to it or beats it, whole. Every other vehicle mod
  (ProxyTech Trailers, TrackLoader, Slide's Community Square, Biceps) puts its dealer spawn points in ONE
  world-partition cell instead (Maps/Jeju/Jeju_World/_Generated_/<id>.umap): a vanilla cell with the actors added.
- DataAsset/Vehicles/Vehicles_Trailers and DataAsset/VehicleParts/CargoBed: whole vanilla tables with his rows
  appended (5 vehicles, 21 parts). They freeze vanilla: the next game update that changes those tables is undone,
  and any other mod shipping them loses to his or beats his.

What this script makes of it:
- his rows move into his own tables, Vehicles_RascalHeavyHaul and VehicleParts_RascalHeavyHaul (row names kept:
  saves key on them), which the DataTable Framework lists (registry.json "adopted");
- both vanilla tables and the main map leave the pak;
- the dealer cell (built by the Arini session's injector, see README.md) goes in, if it is in CELL.
Nothing is installed: the pak lands in RascalCompat/out.
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(REPO, "Rebase"))
from pipeline import WORK, to_json  # noqa: E402
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("dtframework", os.path.join(REPO, "DataTableFramework", "run.py"))
framework = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(framework)

REPAK = r"D:\MT\PakMerge\repak.exe"
GAME_PAK = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\Paks\MotorTown-Windows.pak"
DEFAULT_SRC = r"C:\Users\Milea\Downloads\RascalHeavyHaulP 249 9 2026-12-16T03-20Z lh6esghXV.zip"
PAK_NAME = "RascalHeavyHaul_P"
W = os.path.join(WORK, "rascal")
TREE = os.path.join(W, PAK_NAME)            # his pak, unpacked, then edited
CONTENT = os.path.join(TREE, "MotorTown", "Content")
CELL = os.path.join(HERE, "cell")           # MotorTown/Content/Maps/Jeju/Jeju_World/_Generated_/<id>.umap/.uexp
OUT = os.path.join(HERE, "out")

# his vanilla-table override -> his own table (adopted by the framework under that composite)
TABLES = {
    "DataAsset/Vehicles/Vehicles_Trailers": ("/Game/DataAsset/Vehicles/Vehicles_RascalHeavyHaul", "Vehicles"),
    "DataAsset/VehicleParts/CargoBed": ("/Game/DataAsset/VehicleParts/VehicleParts_RascalHeavyHaul", "VehicleParts"),
}
DROP = ["Maps/Jeju/Jeju_World.umap", "Maps/Jeju/Jeju_World.uexp"]


def aes_key():
    sys.path.insert(0, r"D:\MTLiveMap")
    import mt_paths
    return mt_paths.MT_AES_KEY


def unpack(src):
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W)
    if src.lower().endswith(".zip"):
        with zipfile.ZipFile(src) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".pak"))
            z.extract(name, W)
            src = os.path.join(W, name)
    subprocess.run([REPAK, "unpack", "-o", TREE, src], check=True, stdout=subprocess.DEVNULL)


def vanilla_table(rel):
    """The current game's copy, straight from its pak (the FModel export may predate the last update)."""
    dst = os.path.join(W, "vanilla")
    inc = []
    for ext in (".uasset", ".uexp"):
        inc += ["-i", f"MotorTown/Content/{rel}{ext}"]
    subprocess.run([REPAK, "--aes-key", aes_key(), "unpack", "-o", dst, *inc, GAME_PAK], check=True,
                   stdout=subprocess.DEVNULL)
    return os.path.join(dst, "MotorTown", "Content", *rel.split("/")) + ".uasset"


def table_rows(j):
    e = j["Exports"][0]
    assert "DataTable" in e["$type"], f"read back as {e['$type']}: wrong mappings?"
    return e["Table"]["Data"]


def own_rows(his, vanilla):
    """His rows minus vanilla's. A vanilla row he changed would be lost silently, so it stops the build."""
    van = {r["Name"]: json.dumps(r["Value"], sort_keys=True) for r in vanilla}
    changed = [r["Name"] for r in his if r["Name"] in van and json.dumps(r["Value"], sort_keys=True) != van[r["Name"]]]
    if changed:
        sys.exit(f"FAIL: his table changes vanilla rows {changed}: decide where those go before converting")
    return [r for r in his if r["Name"] not in van]


def build(src):
    unpack(src)
    for rel, (package, _comp) in TABLES.items():
        mine = os.path.join(CONTENT, *rel.split("/")) + ".uasset"
        tag = rel.rsplit("/", 1)[1]
        his = json.load(open(to_json(mine, os.path.join(W, tag + ".his.json")), encoding="utf-8"))
        van = json.load(open(to_json(vanilla_table(rel), os.path.join(W, tag + ".vanilla.json")), encoding="utf-8"))
        rows = own_rows(table_rows(his), table_rows(van))
        framework.write_table(framework.make_table(his, package, rows), package, CONTENT)
        for ext in (".uasset", ".uexp"):
            os.remove(mine[: -len(".uasset")] + ext)
        print(f"{tag}: {len(rows)} rows -> {package}")
    for rel in DROP:
        p = os.path.join(CONTENT, *rel.split("/"))
        if os.path.exists(p):
            os.remove(p)
    cells = [os.path.join(dp, f) for dp, _, fs in os.walk(CELL) for f in fs] if os.path.isdir(CELL) else []
    for f in cells:
        dst = os.path.join(TREE, os.path.relpath(f, CELL))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(f, dst)
    print(f"dealer cell: {len(cells)} file(s)" if cells else "WARNING: no dealer cell in RascalCompat/cell -- "
          "the vehicles are in the tables but no dealer sells them")
    os.makedirs(OUT, exist_ok=True)
    pak = os.path.join(OUT, PAK_NAME + ".pak")
    subprocess.run([REPAK, "pack", TREE, pak], check=True, stdout=subprocess.DEVNULL)
    listed = subprocess.run([REPAK, "list", pak], check=True, capture_output=True, text=True).stdout.split()
    bad = [f for f in listed if f.endswith(("Jeju_World.umap", "Vehicles_Trailers.uasset", "CargoBed.uasset"))
           and "/_Generated_/" not in f]
    assert not bad, bad
    print(f"{pak}: {len(listed)} files")


def demo():
    van = [{"Name": "A", "Value": [1]}, {"Name": "B", "Value": [2]}]
    assert [r["Name"] for r in own_rows(van + [{"Name": "R", "Value": [3]}], van)] == ["R"]
    try:
        own_rows([{"Name": "A", "Value": [9]}], van)
        raise AssertionError("a changed vanilla row must stop the build")
    except SystemExit:
        pass
    print("demo ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["demo"]:
        demo()
    else:
        build(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC)
