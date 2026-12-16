"""Add UCX_ convex collision to every piece and re-export its FBX.
python collision.py <blend> <outdir> <group>
Each piece is cut into a grid of chunks (0.7 m for walls, at most 80 hulls a piece/towers/arches, 1 m for the rest, one hull for small props); the convex hull of the
vertices in each chunk becomes UCX_<name>_NN, simplified with a dissolve. Openings stay open because a chunk's hull only spans its own stones."""
import bpy, bmesh, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend, out, group = a[0], a[1], a[2]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
WALLS = ('Wall', 'Gate', 'Tower', 'Keep', 'Arcade', 'Pillar', 'Hearth', 'Forge', 'Gallery', 'Vault', 'Stair', 'Forestair', 'Landing')


def hulls(o, cs):
    me = o.data; vs = [v.co.copy() for v in me.vertices]
    cells = {}
    for v in vs:
        k = (int(math.floor(v.x / cs)), int(math.floor(v.y / cs)), int(math.floor(v.z / cs)))
        cells.setdefault(k, []).append(v)
    return [c for c in cells.values() if len(c) >= 4]


for o in [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('UCX_')]:
    dims = o.dimensions
    cs = .7 if any(k in o.name for k in WALLS) else 1.0
    if max(dims) < 1.6: cells = [[v.co.copy() for v in o.data.vertices]]
    else:
        cells = hulls(o, cs)
        while len(cells) > 80: cs *= 1.4; cells = hulls(o, cs)
    n = 0
    for pts in cells:
        bm = bmesh.new()
        for p in pts: bm.verts.new(p)
        try:
            bmesh.ops.convex_hull(bm, input=bm.verts[:], use_existing_faces=False)
        except Exception:
            bm.free(); continue
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        if len(bm.faces) < 4: bm.free(); continue
        bmesh.ops.dissolve_limit(bm, angle_limit=.12, verts=bm.verts[:], edges=bm.edges[:])
        me = bpy.data.meshes.new('ucx'); bm.to_mesh(me); bm.free()
        u = bpy.data.objects.new('UCX_%s_%02d' % (o.name, n), me); sc.collection.objects.link(u); n += 1
        u.hide_render = True
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    for u in [x for x in bpy.data.objects if x.name.startswith('UCX_%s_' % o.name)]: u.select_set(True)
    bpy.context.view_layer.objects.active = o
    d = os.path.join(out, 'fbx', group); os.makedirs(d, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(d, o.name + '.fbx'), use_selection=True, object_types={'MESH'}, use_mesh_modifiers=True,
                             mesh_smooth_type='FACE', axis_forward='-Y', axis_up='Z', bake_space_transform=False, add_leaf_bones=False)
    print(o.name, n, 'hulls', flush=True)
