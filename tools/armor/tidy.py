"""tidy.py <piece folder>...: takes points that belong to no face out of finished pieces and writes their files again. Shape, shading and weights stay as they are."""
import glob, os, sys
import bpy, bmesh
import numpy as np


def tidy(d):
    d = d.rstrip('/'); name = os.path.basename(d); bpy.ops.wm.open_mainfile(filepath=f'{d}/{name}.blend'); gone = 0
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        me = o.data; n = lambda: np.array([c.vector[:] for c in me.corner_normals]); a = n()
        bm = bmesh.new(); bm.from_mesh(me); loose = [v for v in bm.verts if not v.link_faces]; gone += len(loose)
        bmesh.ops.delete(bm, geom=loose, context='VERTS'); bm.to_mesh(me); bm.free(); me.update()
        assert np.abs(n() - a).max() < 0.01, 'shading changed'
    if not gone: return
    for o in bpy.context.scene.objects: o.select_set(True)
    bpy.context.view_layer.objects.active = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    bpy.ops.export_scene.fbx(filepath=f'{d}/SK_{name}.fbx', use_selection=True, object_types={'ARMATURE', 'MESH', 'EMPTY'}, axis_forward='Y', axis_up='Z',
                             use_custom_props=True, mesh_smooth_type='FACE', add_leaf_bones=False, armature_nodetype='ROOT', use_tspace=False, path_mode='STRIP', bake_anim=False)
    bpy.ops.wm.save_mainfile(compress=True, relative_remap=False); print('TIDY', name, gone)


for d in sys.argv[1:]: tidy(d)
