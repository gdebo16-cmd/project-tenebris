"""Does the drawn sword cut into her body, head or arm? python3 check.py <draw|stow>"""
import sys, importlib
from rig import *
from mathutils.bvhtree import BVHTree
mv = importlib.import_module(sys.argv[1]); R = Rig(1); c = mv.exact(channels(mv.K, mv.N))
def g(n):
    e = set(D.objects); bpy.ops.import_scene.fbx(filepath=f'{OUT}/{n}/SM_{n}.fbx'); new = [o for o in D.objects if o not in e]; m = [o for o in new if o.type == 'MESH'][0]
    r = [m.matrix_world @ v.co for v in m.data.vertices], [tuple(p.vertices) for p in m.data.polygons]; [D.objects.remove(o, do_unlink=True) for o in new]; return r
V, P = g('LongSword_T2_Magical'); held = getattr(mv, 'held', lambda f: f >= mv.GRAB)
hand = {i.index for i in R.body.vertex_groups if any(k in i.name for k in ('hand_r', 'thumb', 'index', 'middle', 'ring', 'pinky', 'wrist', 'metacarpal'))}
names = {i.index: i.name for i in R.body.vertex_groups}; part = [names[max(v.groups, key=lambda q: q.weight).group] for v in R.body.data.vertices]
e = set(D.objects); bpy.ops.import_scene.fbx(filepath='/mnt/project-files/Umbria_Face_eared_v2.fbx'); new = [o for o in D.objects if o not in e]; m = [o for o in new if o.type == 'MESH' and 'LOD0' in o.name][0]
FV = [m.matrix_world @ v.co for v in m.data.vertices]; FP = [tuple(p.vertices) for p in m.data.polygons if min(FV[i].z for i in p.vertices) > 1.50]
prev = None
for f in range(mv.N):
    k = {n: v[f] for n, v in c.items()}; W, C, _ = R.solve(k); R.put(W, f); bpy.context.scene.frame_set(f)
    M = W['hand_r'] @ GRIP_R @ mv.FLIP if held(f) else C @ mv.STOW
    ev = R.body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); mw = R.body.matrix_world
    fs = [tuple(p.vertices) for p in ev.polygons if not any(any(q in part[i] for q in ('hand_r', 'thumb', 'index', 'middle', 'ring', 'pinky', 'metacarpal_r', 'wrist')) for i in p.vertices)]
    t = BVHTree.FromPolygons([mw @ v.co for v in ev.vertices], fs); hit = BVHTree.FromPolygons([M @ v for v in V], P).overlap(t)
    wh = {}
    for _, i in hit: n = part[fs[i][0]]; wh[n] = wh.get(n, 0) + 1
    Hd = W['head'] @ R.rest['head'].inverted(); hh = len(BVHTree.FromPolygons([M @ v for v in V], P).overlap(BVHTree.FromPolygons([Hd @ v for v in FV], FP)))
    if hh: wh['HEAD'] = hh
    hp = W['hand_r'].translation; sp = (hp - prev).length if prev else 0; prev = hp.copy()
    print(f, 'speed %.2f' % (sp * 30), 'feet z %.3f' % min(W['ball_r'].translation.z, W['ball_l'].translation.z), wh or '')
