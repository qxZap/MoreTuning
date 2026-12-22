"""Smoke Factory's pak: snow dust under the wheels.

Vanilla's FX data asset gives Dirt, Grass and Sand the dirt dust (P_WheelGroundEffect_Dirt) and Mud its splash, and
Snow nothing at all. This writes
  /Game/SmokeFactory/P_WheelGroundEffect_Snow   the dirt effect tinted snow white
  /Game/DataAsset/FX                            vanilla + Snow -> that effect
into qxZap_SmokeFactory_P, from the current vanilla export. Rerun after a game update: FX is a whole vanilla asset,
and a stale copy would undo the update's changes to it.

The pak sorts after qxZap_Arini_P on purpose (case-insensitive, 's' > 'a'): Arini's pak ships its own FX with its
own snow spray, a continuous tyre-smoke emitter; ours (the dirt cloud, white) wins so snow dust matches dirt.

    python run.py          build
    python run.py demo     self-check of the edits on the vanilla JSON, writes nothing
"""
import copy, json, os, subprocess, sys

GUI = r"D:\MT\UAssetGUI.exe"
USMAP = "MotorTown721"   # 22 Dec 2026: 0.7.21
VANILLA = r"D:\MTLiveMap\vanilla_extract\MotorTown\Content"   # 0.7.21 full extract (22 Dec 2026)
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work")
OUT = os.path.join(os.path.dirname(HERE), "qxZap_SmokeFactory_P", "MotorTown", "Content")

DIRT_PKG, DIRT = "/Game/Cars/Particles/P_WheelGroundEffect_Dirt", "P_WheelGroundEffect_Dirt"
SNOW_PKG, SNOW = "/Game/SmokeFactory/P_WheelGroundEffect_Snow", "P_WheelGroundEffect_Snow"
SNOW_COLOR = (0.90, 0.93, 0.97)   # linear; the dust's ColorOverLife takes ~3 % off


def tojson(src, dst):
    if os.path.exists(dst): os.remove(dst)
    subprocess.run([GUI, "tojson", src, dst, "VER_UE5_4", USMAP], check=True)
    if not os.path.exists(dst): sys.exit(f"UAssetGUI wrote nothing for {src}")
    return json.load(open(dst, encoding="utf-8"))


def fromjson(d, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = os.path.join(WORK, os.path.basename(dst) + ".json")
    json.dump(d, open(tmp, "w", encoding="utf-8"))
    for f in (dst, dst[:-6] + "uexp"):
        if os.path.exists(f): os.remove(f)
    subprocess.run([GUI, "fromjson", tmp, dst, USMAP], check=True)
    if not os.path.exists(dst): sys.exit(f"UAssetGUI wrote nothing for {dst} (an FName missing from the NameMap?)")
    back = tojson(dst, os.path.join(WORK, os.path.basename(dst) + ".back.json"))
    raw = [e["$type"] for e in back["Exports"] if "RawExport" in e["$type"]]
    if raw: sys.exit(f"{dst}: {len(raw)} exports read back raw")
    return back


def cls(d, e):
    return d["Imports"][-e["ClassIndex"] - 1]["ObjectName"]


def snow_effect(d):
    """The dirt effect as P_WheelGroundEffect_Snow: renamed, every start colour snow white."""
    d = copy.deepcopy(d)
    d["NameMap"] = [SNOW_PKG if n == DIRT_PKG else SNOW if n == DIRT else n for n in d["NameMap"]]
    d["FolderName"] = SNOW_PKG
    main = [e for e in d["Exports"] if e["ObjectName"] == DIRT]
    assert len(main) == 1, "the dirt effect's own export is missing"
    main[0]["ObjectName"] = SNOW   # package.object must agree, or the reference resolves to nothing
    n = 0
    for e in d["Exports"]:
        if cls(d, e) != "ParticleModuleColor": continue
        for p in e["Data"]:
            if p["Name"] != "StartColor": continue
            for q in p["Value"]:
                if q["Name"] == "MinValue": q["Value"] = min(SNOW_COLOR)
                elif q["Name"] == "MaxValue": q["Value"] = max(SNOW_COLOR)
                elif q["Name"] in ("MinValueVec", "MaxValueVec"):
                    v = q["Value"][0]["Value"]; v["X"], v["Y"], v["Z"] = SNOW_COLOR
                elif q["Name"] == "Table":
                    vals = q["Value"][0]["Value"]
                    assert len(vals) == 3, f"{e['ObjectName']}: start colour table has {len(vals)} values, not a constant"
                    for f, c in zip(vals, SNOW_COLOR): f["Value"] = c
            n += 1
    assert n >= 2, f"only {n} start colours found"
    return d, n


def fx_with_snow(d):
    """Vanilla FX + WheelSurfaceParticles[Snow] = the snow effect (two imports, one pair -- what Arini's FX does)."""
    d = copy.deepcopy(d)
    data = d["Exports"][0]["Data"]
    wsp = [p for p in data if p["Name"] == "WheelSurfaceParticles"][0]
    keys = [k["Value"] for k, _ in wsp["Value"]]
    assert "EMotorTownSurface::Snow" not in keys, "vanilla FX has a Snow wheel effect now -- check before overriding it"
    dirt = [v for k, v in wsp["Value"] if k["Value"] == "EMotorTownSurface::Dirt"][0]
    for n in (SNOW_PKG, SNOW):
        if n not in d["NameMap"]: d["NameMap"].append(n)
    pkg = {"$type": "UAssetAPI.Import, UAssetAPI", "ObjectName": SNOW_PKG, "OuterIndex": 0,
           "ClassPackage": "/Script/CoreUObject", "ClassName": "Package", "PackageName": None, "bImportOptional": False}
    d["Imports"].append(pkg)
    obj = dict(pkg, ObjectName=SNOW, OuterIndex=-len(d["Imports"]), ClassPackage="/Script/Engine",
               ClassName="ParticleSystem")
    d["Imports"].append(obj)
    k, v = copy.deepcopy(wsp["Value"][0])
    k["Value"] = "EMotorTownSurface::Snow"
    v = copy.deepcopy(dirt); v["Value"] = -len(d["Imports"])
    wsp["Value"].append([k, v])
    return d


def main(demo=False):
    os.makedirs(WORK, exist_ok=True)
    dirt = tojson(os.path.join(VANILLA, "Cars", "Particles", DIRT + ".uasset"), os.path.join(WORK, "dirt.json"))
    fx = tojson(os.path.join(VANILLA, "DataAsset", "FX.uasset"), os.path.join(WORK, "fx.json"))
    imp0 = fx["Imports"][0]
    assert set(imp0) >= {"ObjectName", "OuterIndex", "ClassPackage", "ClassName"}, imp0.keys()
    snow, n = snow_effect(dirt)
    fx2 = fx_with_snow(fx)
    assert DIRT not in snow["NameMap"] and SNOW in snow["NameMap"]
    assert len(fx2["Imports"]) == len(fx["Imports"]) + 2
    print(f"snow effect: {n} start colours -> {SNOW_COLOR}; FX: {len(fx2['Imports'])} imports, Snow added")
    if demo: return print("demo ok")
    fromjson(snow, os.path.join(OUT, "SmokeFactory", SNOW + ".uasset"))
    back = fromjson(fx2, os.path.join(OUT, "DataAsset", "FX.uasset"))
    wsp = [p for p in back["Exports"][0]["Data"] if p["Name"] == "WheelSurfaceParticles"][0]
    snow_ref = [v["Value"] for k, v in wsp["Value"] if k["Value"] == "EMotorTownSurface::Snow"]
    assert snow_ref and back["Imports"][-snow_ref[0] - 1]["ObjectName"] == SNOW, "FX read back without the snow entry"
    print("written to", os.path.dirname(OUT))


if __name__ == "__main__":
    main(demo="demo" in sys.argv[1:])
