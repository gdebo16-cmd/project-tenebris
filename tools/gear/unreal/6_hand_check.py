"""One weapon of each type in her hand through EquipWeapon, two close-ups and one full view each. Pictures in Saved/GearCheck."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.modules.pop("gear_play", None)
import gear_play as gp
from gear_common import *

LIST = [n for n in os.environ.get("GEAR_ONLY", "").split(",") if n] or [
    "CURRENT", "LongSword_T2_Magical", "ShortSword_T1_Common", "GreatSword_T3_Arcane", "HandAxe_T1_Common",
    "BattleAxe_T4_Mythical", "Hammer_T2_Magical", "Spear_T3_Arcane", "Shield_T1_Common", "Shield_T2_Magical", "Shield_T3_Arcane", "Shield_T4_Mythical", "Bow_T1_Common"]
V = unreal.Vector
ML = unreal.MathLibrary


TILT, OUT = float(os.environ.get("SHIELD_TILT") or 8.5), float(os.environ.get("SHIELD_OUT") or -1.5)   # degrees, cm
REACH = 5.5                                                       # cm from the wrist to the strap inside the fist


def left_offset(n, body):
    """Where a left-hand piece sits in Weapon_L. That socket is made for the scabbard: +Z runs to the little finger, +X along
    the hand, +Y out of the back of the hand. Only used on the test copy. Returns (Transform, scale)."""
    if n.startswith("Bow"):          # thumb side up, string towards the forearm
        return unreal.Transform(V(0, 0, 0), ML.make_rot_from_xz(V(1, 0, 0), V(0, 0, -1))), V(1, 1, 1)
    if n.startswith("Shield_T1"):    # one bar across the back: fist round the bar, face out and a little forward
        face = V(0.42, 0.906, 0)
        rot = ML.make_rot_from_xy(V(0, 0, 1), face)
        return unreal.Transform(face * 4.1, rot), V(1, 1, 1)
    # Two straps, made for the left arm: the fist closes on the strap at Grip, the forearm goes through the one at Arm.
    sock = body.get_socket_transform("Weapon_L")
    elbow, wrist = [sock.inverse_transform_location(body.get_socket_location(x)) for x in ("lowerarm_l", "hand_l")]
    u = (wrist - elbow).normal()                                      # from the elbow to the fist: the shield's -X
    out = V(0, 1, 0); out = (out - u * out.dot(u)).normal()           # out of the back of the arm: the shield's face, +Y
    up = (u * -1).cross(out)
    # The board leans away from her at the elbow (TILT, turning about the fist) and sits OUT cm further off: room for a loose sleeve.
    c, sn = ML.deg_cos(TILT), ML.deg_sin(TILT)
    side, face = u * -c + out * sn, out * c + u * sn                  # the shield's own +X and +Y
    g = PIECES[n]["sockets"]["Grip"]
    fist = wrist + u * REACH + out * OUT
    return unreal.Transform(fist - side * g[0] - face * g[1] - up * g[2], ML.make_rot_from_xz(side, up)), V(1, 1, 1)


def aim(cam, loc, at, fov):
    cam.set_actor_location_and_rotation(loc, unreal.MathLibrary.find_look_at_rotation(loc, at), False, True)
    cam.camera_component.set_field_of_view(fov)


def steps(w, pawn):
    gp.note("pawn", pawn.get_class().get_name())
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    cam = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CameraActor) if a.actor_has_tag("GearCam")][0]
    pc.set_view_target_with_blend(cam, 0.0)
    pp = cam.camera_component.get_editor_property("post_process_settings")      # darker, so pale steel keeps its detail
    pp.set_editor_property("override_auto_exposure_bias", True); pp.set_editor_property("auto_exposure_bias", -0.8)
    cam.camera_component.set_editor_property("post_process_settings", pp)
    comps = {c.get_name(): c for c in pawn.get_components_by_class(unreal.StaticMeshComponent)}
    sword, left = comps["SM_Longsword"], comps["LeftHandCheck"]
    body = [c for c in pawn.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name() == "Body1"][0]
    yield 1.0
    for n in LIST:
        da = unreal.load_asset("/Game/Tenebris/Gear/Weapons/DA_Longsword" if n == "CURRENT" else path("DA", n))
        inleft = n.split("_")[0] in ("Shield", "Bow")
        left.set_static_mesh(None)
        pawn.call_method("EquipWeapon", (unreal.load_asset("/Game/Tenebris/Gear/Weapons/DA_Longsword") if inleft else da,))
        if inleft:      # her own sword drawn as well: only the armed pose closes the fists
            pawn.call_method("SetSheathing", (False,)); pawn.call_method("WeaponNotify", (0,))
            yield 0.7
            left.set_static_mesh(unreal.load_asset(path("SM", n)))
            off, scale = left_offset(n, body)
            pawn.call_method("AttachPart", (left, "Weapon_L", off))
            left.set_relative_scale3d(scale)
        else:
            pawn.call_method("SetSheathing", (False,))
            pawn.call_method("WeaponNotify", (0,))
        yield 0.9
        part = left if inleft else sword
        at = part.get_world_location(); f = pawn.get_actor_forward_vector(); r = pawn.get_actor_right_vector()
        side = -1 if inleft else 1
        tr = part.get_world_transform()
        gp.note(n, "mesh", part.static_mesh.get_name(), "socket", part.get_attach_socket_name(), "grip", at, "+Z",
                tr.transform_location(V(0, 0, 1)) - at, "+X", tr.transform_location(V(1, 0, 0)) - at)
        for b in ("hand", "index_01", "middle_01", "pinky_01", "middle_03", "thumb_03"):
            s = "_l" if inleft else "_r"
            p = tr.inverse_transform_location(body.get_socket_location(b + s))
            gp.note("   ", b, "in weapon space  x %.1f y %.1f z %.1f" % (p.x, p.y, p.z))
        views = [(at + r * (side * 55) + f * 12 + V(0, 0, 8), at, 35),
                 (at + f * 55 - r * (side * 8) + V(0, 0, 6), at, 35),
                 (pawn.get_actor_location() + f * 330 + r * (side * 170) + V(0, 0, 20), pawn.get_actor_location(), 45)]
        if n.startswith("Shield"):      # seen from the shield itself: past the fist, down the arm, the face, and all of her
            el = tr.inverse_transform_location(body.get_socket_location("lowerarm_l"))
            gp.note("    elbow in shield space  x %.1f y %.1f z %.1f" % (el.x, el.y, el.z))
            P = tr.transform_location
            views = [(P(V(-62, -30, 14)), P(V(0, -6, 4)), 50), (P(V(45, -26, -22)), P(V(0, -5, 3)), 45) if n.startswith("Shield_T1") else (P(V(-6, -32, 58)), P(V(-4, -6, 4)), 50),
                     (P(V(-25, 120, 45)), P(V(0, 0, 0)), 45), views[2]]
        for k, (loc, tgt, fov) in enumerate(views):
            aim(cam, loc, tgt, fov)
            yield 0.22
            gp.shot("hand_%s_%s" % (n, "abcd"[k]), 900, 900)
            yield 0.22
    gp.note("ok")


gp.start(steps, 110)
