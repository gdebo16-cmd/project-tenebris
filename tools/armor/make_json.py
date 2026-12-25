"""make_json.py <folder of pieces> <armor.json>: size in Unreal centimetres and triangles per level, read back from each finished .blend."""
import glob, json, os, sys
import bpy
import numpy as np
root, out = sys.argv[1:3]; d = {}
for p in sorted(glob.glob(root + '/*_T[1-4]_*/')):
    n = os.path.basename(p[:-1])
    if not os.path.exists(f'{p}SK_{n}.fbx'): continue
    bpy.ops.wm.open_mainfile(filepath=f'{p}{n}.blend'); L = [bpy.data.objects[f'SK_{n}_LOD{i}'] for i in range(4)]; P = np.zeros(len(L[0].data.vertices) * 3); L[0].data.vertices.foreach_get('co', P); P = P.reshape(-1, 3) * (1, -1, 1)
    if np.abs(P).max() < 5: P = P * 100
    kind, t, r = n.rsplit('_', 2); tris = []
    for o in L: o.data.calc_loop_triangles(); tris.append(len(o.data.loop_triangles))
    d[n] = dict(type=kind, tier=int(t[1]), rarity=r, min=[round(float(x), 2) for x in P.min(0)], max=[round(float(x), 2) for x in P.max(0)], tris=tris, glow=os.path.exists(f'{p}T_{n}_E.png'), bones_per_vertex=max(len(v.groups) for v in L[0].data.vertices))
json.dump(d, open(out, 'w'), indent=1); print(len(d), 'pieces')
