# Writes gear.json: size, triangle count and attach points of each piece, in Unreal centimetres (x, -y, z).
import bpy, json, os, sys
root = sys.argv[1]; out = {}
def ue(v): return [round(v[0]*100, 3), round(-v[1]*100, 3), round(v[2]*100, 3)]
for n in sorted(os.listdir(root)):
    f = f'{root}/{n}/SM_{n}.fbx'
    if not os.path.exists(f): continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    bpy.context.view_layer.update()
    m = [o for o in bpy.data.objects if o.type == 'MESH'][0]
    vs = [ue(m.matrix_world @ v.co) for v in m.data.vertices]
    m.data.calc_loop_triangles()
    b = n.split('_'); k = [i for i, q in enumerate(b) if q in ('T1', 'T2', 'T3', 'T4')]
    out[n] = dict(type=b[0], tier=int(b[k[0]][1]) if k else 0, rarity=b[k[0] + 1] if k else '',
        min=[min(v[i] for v in vs) for i in range(3)], max=[max(v[i] for v in vs) for i in range(3)],
        tris=len(m.data.loop_triangles), glow=os.path.exists(f'{root}/{n}/T_{n}_E.png'),
        sockets={o.name[7:]: ue(o.matrix_world.translation) for o in bpy.data.objects if o.name.startswith('SOCKET_')})
extra = {n: out.pop(n) for n in list(out) if n.startswith(('Scabbard', 'BackHarness', 'DaggerHanger', 'CurvedDaggerHanger'))}
for n, d in extra.items():
    if os.path.exists(f'{root}/{n}/fit.json'): d.update(json.load(open(f'{root}/{n}/fit.json')))
json.dump(extra, open(sys.argv[2].replace('.json', '_scabbards.json'), 'w'), indent=1)
json.dump(out, open(sys.argv[2], 'w'), indent=1)
