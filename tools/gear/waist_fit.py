"""Where a pair of daggers hangs: one sheath on each side of her waist. Finds the place that clears her body and blouse standing,
and touches her thighs least in a stride. Rest pose body space, metres, she faces -Y, her left is +X.
Run: python3 waist_fit.py <pieces root> [Dagger or CurvedDagger]     Adds the daggers (.._L and .._R) to <pieces root>/stow.json."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mathutils.bvhtree import BVHTree
import harness as H
root = sys.argv[1]; WHAT = sys.argv[2] if len(sys.argv) > 2 else 'Dagger'; TN = ['T1_Common', 'T2_Magical', 'T3_Arcane', 'T4_Mythical']
STRIDE = {'stand': (0, 0), 'walk L': (24, -18), 'walk R': (-18, 24), 'run L': (52, -28), 'run R': (-28, 52)}      # thighs forward, degrees


def mesh(path, pick=''):
    b = set(D.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in D.objects if o not in b]
    m = max((o for o in new if o.type == 'MESH' and pick in o.name), key=lambda o: len(o.data.vertices)); return m, new


def drop(new):
    for o in new: D.objects.remove(o, do_unlink=True)


def strides(path, pick):
    """The mesh in every stride, as search trees."""
    m, new = mesh(path, pick); arm = [o for o in new if o.type == 'ARMATURE'][0]; out = {}
    F = [tuple(p.vertices) for p in m.data.polygons]; A = arm.matrix_world
    for k, deg in STRIDE.items():
        for s, d in zip('lr', deg):
            pb = arm.pose.bones[f'thigh_{s}']; R = pb.bone.matrix_local; W = A @ R
            pivot = W.translation; turn = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(-d), 4, 'X') @ Matrix.Translation(-pivot)
            pb.matrix = A.inverted() @ turn @ W
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); e = m.evaluated_get(dg)
        out[k] = BVHTree.FromPolygons([m.matrix_world @ v.co for v in e.data.vertices], F)
    drop(new); return out


def place(side, z, y, x, back, out):
    """The sheath's own zero is its mouth, +Z to its tip. Its flat side lies on the hip, its ring edge (-X) looks up and back."""
    d = Vector((math.sin(math.radians(out)), math.sin(math.radians(back)), -math.cos(math.radians(back)))).normalized()
    e = Vector((0, -math.cos(math.radians(back)), -math.sin(math.radians(back)))); e = (e - d * e.dot(d)).normalized(); n = d.cross(e)
    M = Matrix(((e.x, n.x, d.x, x), (e.y, n.y, d.y, y), (e.z, n.z, d.z, z), (0, 0, 0, 1)))
    if side == 'L': return M
    S = Matrix.Diagonal((-1, 1, 1, 1)); return S @ M @ Matrix.Diagonal((-1, 1, 1, 1)) @ Matrix.Rotation(math.pi, 4, 'Z')


if __name__ == '__main__':
    reset(); body = strides(H.BODY, '_LOD0'); blouse = strides(H.BLOUSE, '')
    G = {}
    for t in TN:
        zm = json.load(open(f'{root}/Scabbard_{WHAT}_{t}/fit.json'))['sheathed_z_cm'] / 100
        for n in (WHAT + '_', f'Scabbard_{WHAT}_'):
            m, new = mesh(f'{root}/{n}{t}/SM_{n}{t}.fbx'); off = zm if n == WHAT + '_' else 0
            G[n + t] = ([m.matrix_world @ v.co + Vector((0, 0, off)) for v in m.data.vertices], [tuple(p.vertices) for p in m.data.polygons]); drop(new)
        G['zm' + t] = zm
    tree = lambda g, M: BVHTree.FromPolygons([M @ v for v in g[0]], g[1])
    big = 'T4_Mythical'; best = None
    ONE = [float(v) for v in os.environ['PLACE'].split(',')] if 'PLACE' in os.environ else None      # z,y,back,out: this place, only x is searched
    for z in ([ONE[0]] if ONE else (0.98, 1.01, 1.04)):
        for y in ([ONE[1]] if ONE else (-0.05, -0.02, 0.01, 0.04)):
            for back in ([ONE[2]] if ONE else (15, 25, 35)):
                for out in ([ONE[3]] if ONE else (4, 10, 16)):
                    last = None
                    for x in np.arange(0.30, 0.10, -0.004):
                        tr = [tree(G[n + big], place('L', z, y, x, back, out)) for n in (f'Scabbard_{WHAT}_', WHAT + '_')]
                        if any(a.overlap(b['stand']) for a in tr for b in (body, blouse)):
                            if last is None: continue      # still inside the hanging sleeve
                            break
                        last = x
                    if last is None: continue
                    last += 0.004; tr = [tree(G[n + big], place('L', z, y, last, back, out)) for n in (f'Scabbard_{WHAT}_', WHAT + '_')]
                    hit = {k: sum(len(a.overlap(b[k])) for a in tr for b in (body, blouse)) for k in STRIDE}
                    c = sum(hit.values()) / 100 + last * 20 + abs(back - 25) * 0.01 + out * 0.02 + abs(z - 1.01) * 5
                    if best is None or c < best[0]: best = (c, z, y, last, back, out, hit)
    c, z, y, x, back, out, hit = best; print('BEST mouth z %.2f y %.2f x %.3f back %d out %d' % (z, y, x, back, out), hit)
    st = json.load(open(root + '/stow.json'))
    for side in 'LR':
        M = place(side, z, y, x, back, out)
        for t in TN:
            st[f'Scabbard_{WHAT}_{t}_{side}'] = [list(r) for r in M]; st[f'{WHAT}_{t}_{side}'] = [list(r) for r in M @ Matrix.Translation((0, 0, G['zm' + t]))]
            print(side, t, {k: sum(len(tree(G[n + t], M).overlap(b[k])) for n in (f'Scabbard_{WHAT}_', WHAT + '_') for b in (body, blouse)) for k in STRIDE})
    json.dump(st, open(root + '/stow.json', 'w'), indent=1)
