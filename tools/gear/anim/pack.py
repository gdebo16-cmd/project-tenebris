"""python3 pack.py <move> <A_name> <out folder>: the move as FBX plus its hand-over list for Unreal (AN_HoldWeapon), read back and compared."""
import sys, os, importlib
from kit import *; from kit import _S
name, asset, out = sys.argv[1:4]; mv = importlib.import_module(name); R = Rig(1); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start = 0; sc.frame_end = mv.N - 1
F = play(R, mv); [R.put(f[0], i) for i, f in enumerate(F)]; os.makedirs(out, exist_ok=True); path = f'{out}/{asset}.fbx'
S4 = R.rest['spine_04'].inverted()
def ue(M):      # cm, Unreal's hand: location and the X and Z axes
    U = _S @ M @ _S; q = U.to_quaternion()
    return dict(loc=[round(x * 100, 4) for x in U.translation], x=[round(v, 6) for v in U.to_3x3().col[0]], z=[round(v, 6) for v in U.to_3x3().col[2]], quat_xyzw=[round(v, 7) for v in (q.x, q.y, q.z, q.w)])
SOCK = dict(back='spine_04', r='Weapon_R', l='Weapon_L'); info = dict(asset=asset, frames=mv.N, fps=30, seconds=round((mv.N - 1) / 30, 4), made_with=list(mv.TRACKS), hold=[])
for p, ev in mv.TRACKS.items():
    for i, (f, h, rel, n) in enumerate(ev):
        T = (S4 @ rel) if h == 'back' else rel
        info['hold'].append(dict(piece='Shield' if p.startswith('Shield') else 'Weapon', start=i == 0, frame=f, time=round(f / 30, 4), socket=SOCK[h], glide_frames=n if i else 0, glide=round(n / 30, 4) if i else 0,
                                 place='StowOffset' if h == 'back' else 'own' if h == 'r' and rel == Matrix() else 'given', transform=ue(T)))
json.dump(info, open(f'{out}/{asset}.json', 'w'), indent=1)
arm = R.arm; aw = arm.matrix_world.copy(); arm.parent = None; arm.matrix_world = aw; arm.name = 'root'
for o in list(D.objects):
    if o is not arm: D.objects.remove(o, do_unlink=True)
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'ARMATURE'}, add_leaf_bones=False, axis_forward='Y', axis_up='Z', armature_nodetype='ROOT',
                         bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False, bake_anim_step=1, bake_anim_simplify_factor=0)
want = {f: {b: F[f][0][b].translation.copy() for b in ('hand_r', 'hand_l', 'head')} for f in range(0, mv.N, 7)}
reset(); bpy.ops.import_scene.fbx(filepath=path); a = [o for o in D.objects if o.type == 'ARMATURE'][0]; f0 = a.animation_data.action.frame_range[0]; worst = 0
for f, w in want.items():
    bpy.context.scene.frame_set(int(f0 + f)); worst = max(worst, max(((a.matrix_world @ a.pose.bones[b].matrix).translation - t).length for b, t in w.items()))
print('PACK', asset, mv.N, 'frames, worst read-back mm %.3f' % (worst * 1000), 'range', a.animation_data.action.frame_range[:])
