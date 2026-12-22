"""Untangle rtwin dealer slots that two installed mods both claim -> z~~qxZap_SlotFix_P.

rtwin's ReservedVehicleFramework gives each car pak a fixed path, /Game/ReservedRegistration/Slots/SlotNN/<file>
(DT_Vehicles, DT_VehicleParts, DT_Decals, DealerComponent). Two paks on the same slot: the later pak name wins the
whole file and the other mod's cars or dealer spot are gone. Checked 2026-12-16 on the installed paks:

    Slot01  Overlord HX8 vs Overseas Import v5 (Toyota MR-S): Overseas won, HX8's Atlas 112 + parts were gone
    Slot02  Overseas (Honda NSX) vs Firebird WS6: Firebird won, the NSX was gone
    Slot03  DealerComponent only: Firebird won, the S2000 had no dealer spot
    Slot32  DT_VehicleParts: AusV's table (178 rows); Overlord and Firebird ship an older 163-row copy that won

The fix pak sorts after all of them (case-insensitive: "z~~" > "z~F") and ships Overlord's Slot01 and AusV's Slot32
as they are, plus the losing Overseas files moved to free slots. Moving is a rename of the package path (and the
DealerComponent_SlotNN object) -- the framework's composites and game mode already list all 32 slots.

    python SlotFix/run.py [--install]       python SlotFix/run.py demo
Rerun after any of those mods updates; check() fails when a new clash or a used target slot appears.
"""
import os
import re
import shutil
import subprocess
import sys

PAKS = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\Paks"
REPAK = r"D:\MT\PakMerge\repak.exe"
UAG = r"D:\MT\UAssetGUI.exe"
MAP = "MotorTown20261113"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORK = os.path.join(HERE, "work")
NAME = "z~~qxZap_SlotFix_P"
OUT = os.path.join(ROOT, NAME)
REL = "MotorTown/Content/ReservedRegistration/Slots"
FILES = ("DT_Vehicles", "DT_VehicleParts", "DT_Decals", "DealerComponent")

KEEP = [("Overlord_HX8_1.1.0_2_P", 1, FILES), ("AusV_Tuning_3_P", 32, ("DT_VehicleParts",))]
MOVE = [("OverseasImport_v5_P", 1, 13, FILES),  # Toyota MR-S
        ("OverseasImport_v5_P", 2, 15, FILES),  # Honda NSX
        ("OverseasImport_v5_P", 3, 16, ("DealerComponent",))]  # Honda S2000's dealer spot


def slot_dir(i):
    return f"{REL}/Slot{i:02d}"


def retarget(text, a, b):
    """Point every reference to slot a at slot b: package paths and the DealerComponent_SlotNN object name."""
    return text.replace(f"/ReservedRegistration/Slots/Slot{a:02d}/", f"/ReservedRegistration/Slots/Slot{b:02d}/") \
               .replace(f"DealerComponent_Slot{a:02d}", f"DealerComponent_Slot{b:02d}")


def installed_slots():
    """{(slot, file): [pak, ...]} over every installed pak but ours and the game's."""
    use = {}
    for root, _, names in os.walk(PAKS):
        for n in names:
            if not n.endswith(".pak") or n.startswith(("MotorTown-", NAME)):
                continue
            out = subprocess.run([REPAK, "list", os.path.join(root, n)], capture_output=True, text=True).stdout
            for m in re.finditer(r"Slots/Slot(\d+)/(\w+)\.uasset", out):
                use.setdefault((int(m[1]), m[2]), []).append(n[:-4])
    return use


def check(use):
    clashes = {k: v for k, v in use.items() if len(v) > 1}
    handled = {(s, f) for _, s, fs in KEEP for f in fs} | {(s, f) for _, s, _, fs in MOVE for f in fs}
    new = {k: v for k, v in clashes.items() if k not in handled}
    assert not new, f"unhandled slot clash, extend KEEP/MOVE: {new}"
    taken = {s for s, _ in use}
    busy = [b for _, _, b, _ in MOVE if b in taken]
    assert not busy, f"target slot now used by a mod: {busy}"


def unpack(pak):
    os.makedirs(WORK, exist_ok=True)
    dst = os.path.join(WORK, pak)
    if not os.path.isdir(dst):
        subprocess.run([REPAK, "unpack", "-o", dst, "-i", f"{REL}/**", os.path.join(PAKS, pak + ".pak")], check=True,
                       capture_output=True)
    return dst


def copy_asset(src_base, dst_base):
    for ext in (".uasset", ".uexp"):
        os.makedirs(os.path.dirname(dst_base), exist_ok=True)
        shutil.copyfile(src_base + ext, dst_base + ext)


def move_asset(src_base, dst_base, a, b):
    j = os.path.join(WORK, f"tmp_{os.path.basename(src_base)}_{a}.json")
    for f in (j, j + ".out.json"):
        if os.path.exists(f):
            os.remove(f)
    subprocess.run([UAG, "tojson", src_base + ".uasset", j, "VER_UE5_4", MAP], check=True)
    assert os.path.exists(j), f"UAssetGUI could not read {src_base}"
    text = open(j, encoding="utf-8").read()
    assert f"Slot{a:02d}" in text, src_base
    open(j, "w", encoding="utf-8").write(retarget(text, a, b))
    os.makedirs(os.path.dirname(dst_base), exist_ok=True)
    for ext in (".uasset", ".uexp"):
        if os.path.exists(dst_base + ext):
            os.remove(dst_base + ext)
    subprocess.run([UAG, "fromjson", j, dst_base + ".uasset", MAP], check=True)
    assert os.path.exists(dst_base + ".uasset"), f"UAssetGUI wrote nothing for {dst_base} (fails silently)"
    subprocess.run([UAG, "tojson", dst_base + ".uasset", j + ".out.json", "VER_UE5_4", MAP], check=True)
    back = open(j + ".out.json", encoding="utf-8").read()
    assert f"Slot{a:02d}" not in back and f"Slot{b:02d}" in back and "RawExport" not in back, dst_base


def build():
    use = installed_slots()
    check(use)
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    for pak, s, files in KEEP:
        src = unpack(pak)
        for f in files:
            copy_asset(os.path.join(src, slot_dir(s), f), os.path.join(OUT, slot_dir(s), f))
            print(f"  keep {pak} Slot{s:02d}/{f}")
    for pak, a, b, files in MOVE:
        src = unpack(pak)
        for f in files:
            move_asset(os.path.join(src, slot_dir(a), f), os.path.join(OUT, slot_dir(b), f), a, b)
            print(f"  move {pak} Slot{a:02d}/{f} -> Slot{b:02d}")
    print(f"built {OUT}")


def demo():
    assert retarget("/Game/ReservedRegistration/Slots/Slot01/DealerComponent DealerComponent_Slot01 Slot011", 1, 13) == \
        "/Game/ReservedRegistration/Slots/Slot13/DealerComponent DealerComponent_Slot13 Slot011"
    assert NAME.lower() > "z~firebird_ws6_2_p" and NAME.lower() > "overseasimport_v5_p"
    check({(1, "DT_Vehicles"): ["Overlord_HX8_1.1.0_2_P", "OverseasImport_v5_P"]})
    try:
        check({(5, "DT_Vehicles"): ["A", "B"]})
        raise SystemExit("check missed a clash")
    except AssertionError:
        pass
    print("demo ok")


if __name__ == "__main__":
    if sys.argv[1:2] == ["demo"]:
        demo()
    else:
        demo()
        build()
        if "--install" in sys.argv:
            subprocess.run(["cmd", "/c", os.path.join(ROOT, "modp.bat"), NAME], cwd=ROOT, check=True)
