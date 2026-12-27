"""python3 export.py <draw|stow> <out.fbx>: the move as an animation on her skeleton, 30 frames a second."""
import sys, importlib
from rig import *
mv = importlib.import_module(sys.argv[1]); R = Rig(1); c = mv.exact(channels(mv.K, mv.N)); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start = 0; sc.frame_end = mv.N - 1
for f in range(mv.N): R.put(R.solve({n: v[f] for n, v in c.items()})[0], f)
arm = R.arm; aw = arm.matrix_world.copy(); arm.parent = None; arm.matrix_world = aw; arm.name = 'root'
for o in list(D.objects):
    if o is not arm: D.objects.remove(o, do_unlink=True)
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(filepath=sys.argv[2], use_selection=True, object_types={'ARMATURE'}, add_leaf_bones=False, axis_forward='Y', axis_up='Z', armature_nodetype='ROOT',
                         bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False, bake_anim_step=1, bake_anim_simplify_factor=0)
# read it back and compare the hand
want = {f: R.solve({n: v[f] for n, v in c.items()})[0]['hand_r'].translation.copy() for f in (0, 13, 19, 27, mv.N - 1)}
reset(); bpy.ops.import_scene.fbx(filepath=sys.argv[2]); a = [o for o in D.objects if o.type == 'ARMATURE'][0]; print('rate', bpy.context.scene.render.fps, 'range', a.animation_data.action.frame_range[:], 'bones', len(a.data.bones))
f0 = a.animation_data.action.frame_range[0]
for f, w in want.items(): bpy.context.scene.frame_set(int(f0 + f)); print(f, 'off by mm', round(((a.matrix_world @ a.pose.bones['hand_r'].matrix).translation - w).length * 1000, 2))
