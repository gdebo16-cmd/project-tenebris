"""Does what the G key does (SetSheathing + the draw or stow montage) and notes which socket the weapon hangs on.
WHO=original: her real Blueprint, untouched, with her current sword. WHO=ours: the same Blueprint with our pieces, only inside Play, so nothing of it is changed or saved.
WHO=copy: the test copy. On the duplicate the draw animation plays but the weapon stays on the hip (the signal seems tied to her own Blueprint)."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.modules.pop("gear_play", None)
import gear_play as gp
from gear_common import *

WHO = os.environ.get("WHO", "original")
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
copy = [a for a in actors.get_all_level_actors() if a.get_actor_label() == "Umbria_GearCheck"][0]
extra = None
if WHO != "copy":           # both only in the open level, put back by finish()
    copy.set_editor_property("auto_possess_player", unreal.AutoReceiveInput.DISABLED)
    copy.set_actor_location(unreal.Vector(0, 2500, 100), False, True)
    extra = actors.spawn_actor_from_class(unreal.load_object(None, "/Game/Tenebris/Characters/Player/BP_UmbriaPlayer.BP_UmbriaPlayer_C"),
                                          unreal.Vector(0, -900, 100), unreal.Rotator(0, 0, -90))
    extra.set_editor_property("auto_possess_player", unreal.AutoReceiveInput.PLAYER0)
    extra.set_actor_label("TMP_Original")
D = "/Game/Tenebris/Animations/Umbria/Montages/DrawSheath/AM_Umbria_Upg_Mix_"
V = unreal.Vector


def steps(w, pawn):
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    cam = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CameraActor) if a.actor_has_tag("GearCam")][0]
    pc.set_view_target_with_blend(cam, 0.0)
    sword = [c for c in pawn.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == "SM_Longsword"][0]
    body = [c for c in pawn.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name() == "Body1"][0]
    yield 0.7
    for n in ([None] if WHO == "original" else ["LongSword_T2_Magical", "GreatSword_T3_Arcane"]):
        if n:
            pawn.call_method("EquipWeapon", (unreal.load_asset(path("DA", n)),))
            yield 0.4
        for what, sheathe, montage in (("start", None, None), ("drawn", False, "DrawSword"), ("stowed", True, "SheathSword")):
            t, seen = 0.0, []
            if montage:
                pawn.call_method("SetSheathing", (sheathe,))
                t = body.get_anim_instance().montage_play(unreal.load_asset(D + montage)) + 0.5
            end = unreal.GameplayStatics.get_time_seconds(w) + t
            while unreal.GameplayStatics.get_time_seconds(w) < end:
                s = str(sword.get_attach_socket_name())
                if not seen or seen[-1] != s:
                    seen.append(s)
                yield 0.03
            wrist = sword.get_world_transform().inverse_transform_location(body.get_socket_location("hand_r"))
            gp.note(pawn.get_class().get_name(), sword.static_mesh.get_name(), what, "socket", sword.get_attach_socket_name(), "passed", seen,
                    "| grip to wrist bone %.1f cm" % wrist.length())
            f, r, at = pawn.get_actor_forward_vector(), pawn.get_actor_right_vector(), sword.get_world_location()
            for k, (loc, tgt, fov) in enumerate([(pawn.get_actor_location() + f * 330 + r * 170 + V(0, 0, 20), pawn.get_actor_location(), 45),
                                                 (at + r * 55 + f * 12 + V(0, 0, 8), at, 35)]):
                cam.set_actor_location_and_rotation(loc, unreal.MathLibrary.find_look_at_rotation(loc, tgt), False, True)
                cam.camera_component.set_field_of_view(fov)
                yield 0.25
                gp.shot("draw_%s_%s_%s_%s" % (WHO, sword.static_mesh.get_name(), what, "ab"[k]), 900, 900)
                yield 0.25


def finish(dt):            # after Play has ended: take the original out of the level again
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor() or gp.S.get("h"):
        return
    unreal.unregister_slate_post_tick_callback(H["h"])
    if extra:
        actors.destroy_actor(extra)
        copy.set_actor_location(unreal.Vector(0, -900, 100), False, True)
        copy.set_editor_property("auto_possess_player", unreal.AutoReceiveInput.PLAYER0)


gp.start(steps, 100)
H = {"h": unreal.register_slate_post_tick_callback(finish)}
