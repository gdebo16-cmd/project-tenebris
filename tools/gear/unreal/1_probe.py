"""LOOK ONLY. Writes what the existing weapon setup looks like to probe.txt. Changes nothing."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear_common import HERE

lines = []
say = lambda *a: lines.append(" ".join(str(x) for x in a))
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def find(words, root="/Game/Tenebris"):
    return [a for a in reg.get_assets_by_path(root, recursive=True)
            if any(w.lower() in str(a.asset_name).lower() for w in words)]


for a in find(["DA_WeaponDef", "DA_Longsword", "DA_Sword08"]):
    ob = a.get_asset()
    say("\n==", ob.get_path_name(), ob.get_class().get_name())
    if str(a.asset_name) == "DA_WeaponDef":
        continue                                      # the class itself; the two swords show its fields
    task = unreal.AssetExportTask()
    task.object = ob
    task.filename = os.path.join(HERE, "probe_%s.t3d" % a.asset_name)
    task.automated = True; task.prompt = False; task.replace_identical = True
    task.exporter = unreal.ObjectExporterT3D()
    unreal.Exporter.run_asset_export_task(task)
    say(open(task.filename, errors="replace").read() if os.path.exists(task.filename) else "no text export")

for a in find(["Umbria", "sword", "scabbard", "attack", "slash", "swing", "block", "combo"]):
    cls = str(a.asset_class_path.asset_name)
    if cls == "StaticMesh":
        m = a.get_asset(); b = m.get_bounding_box()
        say("MESH", m.get_path_name(), "min", b.min, "max", b.max)
    elif cls in ("AnimSequence", "AnimMontage", "Blueprint"):
        say(cls, a.package_name)

with open(os.path.join(HERE, "probe.txt"), "w") as f:
    f.write("\n".join(lines))
unreal.log("probe.txt written, %d lines" % len(lines))
