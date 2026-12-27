"""Existing swings on her skeleton with our weapons, side and front, 30 pictures per second of game time (Saved/GearCheck/film).
GEAR_ONLY=one or more pieces. Also measures how close the weapon comes to the floor, her legs and her body."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.modules.pop("gear_play", None)
import gear_play as gp
from gear_common import *

M = "/Game/Tenebris/Animations/Umbria/Montages/_Unused/AM_Umbria_Upg_Mix_"
ONE, TWO = M + os.environ.get("SWING1", "SS_Slash1"), M + os.environ.get("SWING2", "GS_Slash1")
TWOHAND = ("GreatSword", "BattleAxe", "Spear")
LIST = [n for n in os.environ.get("GEAR_ONLY", "").split(",") if n]
V = unreal.Vector
FPS = 30.0


def seg(p1, q1, p2, q2):
    """Shortest distance between two line pieces, by sampling."""
    best = 1e9
    for i in range(13):
        a = p1 + (q1 - p1) * (i / 12.0)
        d = q2 - p2; t = max(0.0, min(1.0, (a - p2).dot(d) / max(d.dot(d), 1e-6)))
        best = min(best, (a - (p2 + d * t)).length())
    return best


def steps(w, pawn):
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    cam = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CameraActor) if a.actor_has_tag("GearCam")][0]
    pc.set_view_target_with_blend(cam, 0.0)
    sword = [c for c in pawn.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == "SM_Longsword"][0]
    body = [c for c in pawn.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name() == "Body1"][0]
    os.makedirs(gp.OUT + "/film", exist_ok=True)
    cam.camera_component.set_field_of_view(50)
    J = body.get_socket_location
    parts = {"legs": [("thigh_l", "calf_l"), ("calf_l", "foot_l"), ("thigh_r", "calf_r"), ("calf_r", "foot_r")],
             "body": [("pelvis", "spine_04"), ("spine_04", "head")]}
    yield 0.5
    for n in LIST:
        d = PIECES[n]; two = d["type"] in TWOHAND
        mont = unreal.load_asset(TWO if two else ONE)
        pawn.call_method("EquipWeapon", (unreal.load_asset(path("DA", n)),))
        pawn.call_method("SetSheathing", (False,)); pawn.call_method("WeaponNotify", (0,))
        lo, hi = V(0, 0, d["min"][2]), V(0, 0, d["max"][2])
        low, near, slip = {}, {}, 0.0
        for view in ("side", "front"):
            yield 0.6
            c = pawn.get_actor_location(); f = pawn.get_actor_forward_vector(); r = pawn.get_actor_right_vector()
            loc = c + r * 540 + f * 40 + V(0, 0, 25) if view == "side" else c + f * 540 + r * 60 + V(0, 0, 25)
            cam.set_actor_location_and_rotation(loc, unreal.MathLibrary.find_look_at_rotation(loc, c + V(0, 0, 10)), False, True)
            unreal.GameplayStatics.set_global_time_dilation(w, 0.25)
            yield 0.05
            total = int((mont.get_play_length() + 0.4) * FPS)
            t0 = unreal.GameplayStatics.get_time_seconds(w)
            for i in range(total):
                if i == 6:
                    gp.note(n, view, mont.get_name(), "plays", body.get_anim_instance().montage_play(mont))
                gp.shot("film/%s_%s_%03d" % (n, view, i), 640, 640)
                tr = sword.get_world_transform()
                a, b = tr.transform_location(lo), tr.transform_location(hi)
                when = round((i - 6) / FPS, 2)
                z = min(a.z, b.z)
                phase = "rest" if i < 6 else "swing"
                if z < low.get(phase, (1e9,))[0]:
                    low[phase] = (round(z, 1), when)
                for k, bones in parts.items():
                    m = min(seg(a, b, J(x), J(y)) for x, y in bones)
                    if m < near.get(k, (1e9,))[0]:
                        near[k] = (round(m, 1), when)
                slip = max(slip, (tr.translation - J("Weapon_R")).length())
                yield max(0.001, t0 + (i + 1) / FPS - unreal.GameplayStatics.get_time_seconds(w))
            gp.note("   took %.2f s of game time for %d pictures" % (unreal.GameplayStatics.get_time_seconds(w) - t0, total))
            unreal.GameplayStatics.set_global_time_dilation(w, 1.0)
            body.get_anim_instance().montage_stop(0.1)
        gp.note("  ", n, "lowest point (cm above floor, time)", low, "| weapon line to bone, nearest", near, "| grip off the socket %.2f cm" % slip)


gp.start(steps, 100 * len(LIST))
