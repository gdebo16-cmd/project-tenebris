"""Makes L_GearCheck in our folder: all pieces in a grid (a row per type, a column per tier) on a plain floor."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear_common import *

LEVEL = ROOT + "/_Shared/L_GearCheck"
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
# Safe to run again: it opens its own level and replaces only what it placed there itself (tagged GearLineup).
if EAL.does_asset_exist(LEVEL):
    if not levels.load_level(LEVEL):
        raise RuntimeError("could not open the level")
    for old in actors.get_all_level_actors():
        if old.actor_has_tag("GearLineup"):
            actors.destroy_actor(old)
elif not levels.new_level(LEVEL):
    raise RuntimeError("could not make the level")


def put(cls, loc, rot=(0, 0, 0), label=""):
    a = actors.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    a.set_actor_label(label or a.get_name())
    a.set_editor_property("tags", ["GearLineup"])
    return a


floor = put(unreal.StaticMeshActor, (0, 0, 0), label="Floor")
floor.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
floor.set_actor_scale3d(unreal.Vector(60, 60, 1))
put(unreal.DirectionalLight, (0, 0, 500), (0, -42, -55), "Sun")
put(unreal.SkyAtmosphere, (0, 0, 0), label="Sky")
put(unreal.SkyLight, (0, 0, 300), label="SkyLight").light_component.set_editor_property("real_time_capture", True)
put(unreal.PlayerStart, (0, -900, 100), (0, 0, 90), "PlayerStart")

types = []
for n, d in PIECES.items():
    if d["type"] not in types:
        types.append(d["type"])
placed = 0
for n, d in PIECES.items():
    if not EAL.does_asset_exist(path("SM", n)):
        continue
    placed += 1
    x = (types.index(d["type"]) - 4) * 170
    y = (d["tier"] - 1) * 130
    a = put(unreal.StaticMeshActor, (x, y, 10 - d["min"][2]), (0, 0, 180 if d["type"] == "Shield" else 0), n)
    a.static_mesh_component.set_static_mesh(unreal.load_asset(path("SM", n)))
levels.save_current_level()
unreal.log("GEAR LINEUP: %d pieces" % placed)
