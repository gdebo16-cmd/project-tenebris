"""How deep do the back harnesses, and what hangs on them, sit in the armor's chest and shoulder plates (rest pose)?
Run: python3 armor_check.py <armor root> <tier 1-4>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mathutils.bvhtree import BVHTree
AR, T = sys.argv[1], int(sys.argv[2]); OUT = '/home/user/gear/out'; TN = ['T1_Common', 'T2_Magical', 'T3_Arcane', 'T4_Mythical']
reset(); st = json.load(open(OUT + '/stow.json'))
def mesh(p):
    e = set(D.objects); bpy.ops.import_scene.fbx(filepath=p); new = [o for o in D.objects if o not in e]; ms = [o for o in new if o.type == 'MESH']; m = max(ms, key=lambda o: len(o.data.vertices))
    r = [m.matrix_world @ v.co for v in m.data.vertices], [tuple(q.vertices) for q in m.data.polygons]; [D.objects.remove(o, do_unlink=True) for o in new]; return r
tr = lambda g, M=Matrix(): BVHTree.FromPolygons([M @ v for v in g[0]], g[1])
arm = {p: tr(mesh(f'{AR}/{p}_{TN[T-1]}/SK_{p}_{TN[T-1]}.fbx')) for p in ('Chest', 'Shoulders', 'Legs')}
if os.environ.get('SHAPEFILE'):
    with D.libraries.load(os.environ['SHAPEFILE']) as (a, b): b.objects = [n for n in a.objects if 'arness' in n]
    m = b.objects[0]; sh = [m.matrix_world @ v.co for v in m.data.vertices], [tuple(q.vertices) for q in m.data.polygons]; t = tr(sh)
    for p, a in arm.items():
        o = t.overlap(a); q = [sh[0][sh[1][i][0]] for i, _ in o]; print(f'T{T} {p} {len(o)}', [(round(min(v[k] for v in q), 2), round(max(v[k] for v in q), 2)) for k in range(3)] if q else '')
    sys.exit()
things = {'harness ' + k: (mesh(f'{OUT}/BackHarness_{k}/SM_BackHarness_{k}.fbx'), Matrix()) for k in os.environ.get('KINDS', 'LongSword GreatSword Haft Bow').split()}
for n in ('Scabbard_LongSword', 'LongSword', 'GreatSword', 'BattleAxe', 'Hammer', 'Spear', 'Bow', 'Shield'):
    q = f'{n}_{TN[T-1]}'; things[n] = (mesh(f'{OUT}/{q}/SM_{q}.fbx'), Matrix(st[q]))
for n, (g, M) in things.items():
    t0 = tr(g, M); r = []
    for p, a in arm.items():
        h = len(t0.overlap(a))
        if h: r.append(f'{p} {h}')
    # how far back must it move until it clears the plates? the strap in front stays out of this: only what is behind her
    need = 0
    if r:
        v = [M @ x for x in g[0]]; f = [q for q in g[1] if min(v[i].y for i in q) > 0.06]
        for need in range(0, 121, 5):
            t = BVHTree.FromPolygons([x + Vector((0, need / 1000, 0)) for x in v], f)
            if not any(t.overlap(a) for a in arm.values()): break
    print(f'T{T} {n:20s} {"touches " + ", ".join(r) if r else "clear":45s} clears when moved back {need} mm')
