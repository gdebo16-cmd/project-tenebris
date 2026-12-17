"""Build the white marble kit: python build.py <out dir> [name filter ...]. Writes <out>/<group>/<name>.fbx (with UCX_ collision)."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
from lib import *
import pieces_ext
import pieces_int
import pieces_olympus
import pieces_citadel
import pieces_palace
import pieces_olyint
import pieces_round2
import pieces_split


def registry():
    reg = list(pieces_ext.REG)
    reg += pieces_int.REG + pieces_olympus.REG + pieces_citadel.REG + pieces_palace.REG + pieces_olyint.REG + pieces_round2.REG + pieces_split.REG
    return reg


def make(name, group, fn, seed=1):
    P = Piece(name, seed)
    fn(P)
    ob = P.finish()
    cols = P.collision_objects()
    return P, ob, cols


def export(ob, cols, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    for c in cols:
        c.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, use_mesh_modifiers=False,
                             mesh_smooth_type='EDGE', add_leaf_bones=False, axis_forward='-Y', axis_up='Z',
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_anim=False, use_tspace=True)


if __name__ == '__main__':
    out = sys.argv[1]
    flt = sys.argv[2:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, group, fn in registry():
        if flt and not any(f in name for f in flt):
            continue
        t = time.time()
        P, ob, cols = make(name, group, fn, seed=abs(hash(name)) % 1000)
        export(ob, cols, os.path.join(out, group, name + '.fbx'))
        print('%-44s %7d verts %7d faces  %d hulls  open %d  bad %d  %.1fs' % (name, P.stats[0], P.stats[1], len(cols), P.open_edges, P.bad_edges, time.time() - t), flush=True)
        bpy.data.objects.remove(ob)
        for c in cols:
            bpy.data.objects.remove(c)
