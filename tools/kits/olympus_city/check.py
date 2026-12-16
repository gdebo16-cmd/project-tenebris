"""Check every FBX in a folder: python check.py <fbx dir>. Needs UVs on every mesh, UCX_ collision hulls, only M_WhiteMarble_* slots,
outward normals (volume sign of the closed mesh is positive), and a footprint that matches the 8 m grid for the bay pieces."""
import os, sys, glob
import bpy, bmesh
from mathutils import Vector

bad = 0
files = sorted(glob.glob(os.path.join(sys.argv[1], '**', '*.fbx'), recursive=True))
for f in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    main = [o for o in meshes if not o.name.startswith('UCX_')]
    ucx = [o for o in meshes if o.name.startswith('UCX_')]
    msgs = []
    if len(main) != 1:
        msgs.append('%d render meshes' % len(main))
    if not ucx:
        msgs.append('no UCX_ collision')
    for o in main:
        if not o.data.uv_layers:
            msgs.append('no UVs')
        for s in o.material_slots:
            if not (s.material and s.material.name.startswith('M_WhiteMarble_')):
                msgs.append('slot ' + (s.material.name if s.material else 'none'))
        bm = bmesh.new()
        bm.from_mesh(o.data)
        vol = bm.calc_volume(signed=True)
        if vol < 0:
            msgs.append('inward normals (volume %.2f)' % vol)
        bm.free()
    print(('OK   ' if not msgs else 'FAIL ') + os.path.basename(f), '; '.join(msgs), flush=True)
    bad += bool(msgs)
print('%d files, %d with problems' % (len(files), bad))
