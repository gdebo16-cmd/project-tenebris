"""Do the stowed weapons, the harness and a shield worn on top touch each other? Finds each shield's place over the long sword.
Run: python3 stow_check.py <pieces root> <harness root> [noshield] [type]...   Writes stow.json next to the harnesses."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mathutils.bvhtree import BVHTree
import harness as H
root, hroot = sys.argv[1], sys.argv[2]
TN = ['T1_Common', 'T2_Magical', 'T3_Arcane', 'T4_Mythical']
only = [a for a in sys.argv[3:] if a != 'noshield']      # weapon types to check; the others keep their places
reset()


def fbx(n):
    b = set(D.objects); bpy.ops.import_scene.fbx(filepath=f'{root}/{n}/SM_{n}.fbx')
    new = [o for o in D.objects if o not in b]; m = [o for o in new if o.type == 'MESH'][0]
    r = ([m.matrix_world @ v.co for v in m.data.vertices], [tuple(p.vertices) for p in m.data.polygons])
    for o in new: D.objects.remove(o, do_unlink=True)
    return r


def shape(k):
    b = f'{hroot}/BackHarness_{k}/'
    p = b + ('shape.blend' if os.path.exists(b + 'shape.blend') else f'BackHarness_{k}.blend')
    with D.libraries.load(p) as (src, dst): dst.objects = [n for n in src.objects if 'arness' in n]
    m = dst.objects[0]; return [m.matrix_world @ v.co for v in m.data.vertices], [tuple(p.vertices) for p in m.data.polygons]


tree = lambda g, M=Matrix(): BVHTree.FromPolygons([M @ v for v in g[0]], g[1])
F = {k: Matrix(json.load(open(f'{hroot}/BackHarness_{k}/fit.json'))['line_body_space_m']) for k in ('GreatSword', 'LongSword', 'Haft', 'Bow')}
P = H.stow_poses(F); harn = {k: shape(k) for k in F}; ht = {k: tree(harn[k]) for k in F}
body = H.torso()
out = json.load(open(hroot + '/stow.json')) if only else {}
for typ, M in P.items():
    if only and typ not in only: continue
    k = typ if typ in F else 'Haft'
    for t in TN:
        n = f'{typ}_{t}'; g = fbx(n); parts = [(tree(g, M), n)]
        if typ == 'LongSword':
            z = json.load(open(f'{root}/Scabbard_{n}/fit.json'))['sheathed_z_cm'] / 100
            Ms = M @ Matrix.Translation((0, 0, -z)); parts.append((tree(fbx('Scabbard_' + n), Ms), 'scabbard'))
            out['Scabbard_' + n] = [list(r) for r in Ms]
        out[n] = [list(r) for r in M]
        for tr, nm in parts:
            a, b = len(tr.overlap(ht[k])), len(tr.overlap(body))
            txt = ''
            if a:
                I = F[k].inverted(); q = [I @ harn[k][0][harn[k][1][f][0]] for _, f in tr.overlap(ht[k])]
                txt = str([(round(min(v[i] for v in q), 3), round(max(v[i] for v in q), 3)) for i in range(3)])
            x_ = [(M @ v) for v in g[0]]; print('  x %.2f..%.2f z %.2f..%.2f' % (min(v.x for v in x_), max(v.x for v in x_), min(v.z for v in x_), max(v.z for v in x_)), end=' ')
            print(f'{nm:28s} touches harness {a:4d}  body {b:4d} {txt}')
if 'noshield' not in sys.argv:
    # the shield hangs upright over the sheathed long sword, its face to the back; found by sliding it in until something touches
    turn = Matrix.Rotation(math.pi, 4, 'Z')
    ls = []
    for t in TN:
        n = 'LongSword_' + t; ls += [tree(fbx(n), Matrix(out[n])), tree(fbx('Scabbard_' + n), Matrix(out['Scabbard_' + n]))]
    for t in TN:
        n = 'Shield_' + t; g = fbx(n); top = max(v.z for v in g[0]); best = None
        for topz in (1.38, 1.41, 1.44, 1.47):
            for x in (-0.03, 0.0, 0.03, 0.06):
                for lean in (0, 6):
                    y0 = None
                    for y in np.arange(0.34, 0.15, -0.006):
                        M = Matrix.Translation((x, y, topz - top)) @ Matrix.Rotation(math.radians(lean), 4, 'X') @ turn
                        tr = tree(g, M)
                        if any(tr.overlap(q) for q in ls) or tr.overlap(ht['LongSword']) or tr.overlap(body): break
                        y0 = (y, M)
                    if y0:
                        c = y0[0] + abs(x) * 1.2 + abs(topz - 1.42) * 0.2 + lean * 0.0008
                        if best is None or c < best[0]: best = (c, y0[1], x, topz, lean, y0[0])
        print(n, 'x %.2f top %.2f lean %d  y %.3f' % best[2:]); out[n] = [list(r) for r in best[1]]
json.dump(out, open(hroot + '/stow.json', 'w'), indent=1)
