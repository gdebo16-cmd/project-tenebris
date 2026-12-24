"""Copy of Umbria for the hand check, standing in L_GearCheck. The original Blueprint is only read (duplicated).
The copy gets one extra part: a plain mesh for the left hand (shield, bow), because the weapon setup has no left-hand route."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear_common import *

COPY = ROOT + "/_Shared/BP_UmbriaPlayer_GearCheck"
LEVEL = ROOT + "/_Shared/L_GearCheck"
if not EAL.does_asset_exist(COPY):
    bp = EAL.duplicate_asset("/Game/Tenebris/Characters/Player/BP_UmbriaPlayer", COPY)
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    body = None
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        ob = lib.get_associated_object(sub.k2_find_subobject_data_from_handle(h))
        if ob and ob.get_name().startswith("Body1"):
            body = h
    par = unreal.AddNewSubobjectParams(parent_handle=body, new_class=unreal.StaticMeshComponent, blueprint_context=bp)
    new, why = sub.add_new_subobject(par)
    sub.rename_subobject(new, unreal.Text("LeftHandCheck"))
    ob = lib.get_associated_object(sub.k2_find_subobject_data_from_handle(new))
    ob.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    save(bp)
    print("copy made", why)

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name()
if LEVEL not in world:
    levels.load_level(LEVEL)
for a in actors.get_all_level_actors():
    if a.actor_has_tag("GearHand"):
        actors.destroy_actor(a)
cls = unreal.load_object(None, COPY + ".BP_UmbriaPlayer_GearCheck_C")
u = actors.spawn_actor_from_class(cls, unreal.Vector(0, -900, 100), unreal.Rotator(0, 0, -90))
u.set_actor_label("Umbria_GearCheck"); u.set_editor_property("tags", ["GearHand"])
u.set_editor_property("auto_possess_player", unreal.AutoReceiveInput.PLAYER0)
cam = actors.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, -1200, 150))
cam.set_actor_label("GearCam"); cam.set_editor_property("tags", ["GearHand", "GearCam"])
cam.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
cam.camera_component.set_editor_property("constrain_aspect_ratio", False)
levels.save_current_level()
print("HAND SETUP", u.get_name(), [c.get_name() for c in u.get_components_by_class(unreal.StaticMeshComponent)])
