"""The SlideZone fix pak: one hub composite per table type, listing Slide's tables by name, with none of Slide's content.

The framework lists each hub just before its first direct Slide entry, so today's winners never change and a future
Slide table needs only a new fix pak, never a framework update. Standalone download, or bundled by Slide unchanged.

    python DataTableFramework/slide_fix.py
"""
import os

import gameresource as gr
import run

PAK = "qxZap_SlideZone_DTF_Fix_P"
CONTENT = os.path.join(run.HERE, "..", PAK, "MotorTown", "Content")
TYPES = ("Vehicles", "VehicleParts", "Items", "CharacterBodyParts", "Decals")
NEW = {}  # composite -> new Slide tables the framework doesn't list: add, rebuild, done


def hub(comp):
    return f"{run.HUBS}SlideZone/{comp}_SlideZone"


def main():
    os.makedirs(run.WORK, exist_ok=True)
    for comp in TYPES:
        listed = run.adopted(comp)
        own = [p for p in listed if "_Slides" in p.rsplit("/", 1)[1]]
        assert own and listed.index(hub(comp)) == listed.index(own[0]) - 1, f"{comp}: list the hub just before {own[:1]}"
        tables = own + NEW.get(comp, [])
        like = (run.load(run.to_json(os.path.join(gr.VANILLA, "DataAsset", "Decals.uasset"), os.path.join(run.WORK, "hub.Decals.json")))
                if comp == "Decals" else run.composite(comp)[0])
        table, struct = gr.composite_at(hub(comp), like, tables)
        back = gr.write(table, hub(comp), f"hub.{comp}", CONTENT)
        assert run.is_composite(back) and run.parents(back) == tables, comp
        assert not back["Exports"][0]["Table"]["Data"], f"{comp}: a hub holds no rows"
        print(f"  {hub(comp)}: {struct}, {len(tables)} tables")


if __name__ == "__main__":
    main()
