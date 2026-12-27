"""The harness on her in the REAL idle, walk and run poses read out of Unreal: does the strap sink into the blouse, and how does it meet her hair?
Bones that were not exported are worked out from the posed blouse and its own skin weights.
Run: python3 pose_check.py <poses folder> <harness root> [Kind ...]      The folder also holds final_e2.npz (her silver hair, idle)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
import harness as H
PO, HR = sys.argv[1], sys.argv[2]; KINDS = sys.argv[3:] or ['LongSword', 'GreatSword', 'Haft', 'Bow']
FL = np.array([1, -1, 1.]); BONES = ['pelvis'] + [f'spine_0{i}' for i in range(1, 6)] + ['neck_01', 'neck_02', 'clavicle_l', 'clavicle_r'] + [f'{n}_{s}' for s in 'lr' for n in ('clavicle_out', 'clavicle_scap', 'clavicle_pec', 'spine_04_latissimus', 'upperarm')]
J = json.load(open(PO + '/poses.json')); MO = {m['moment']: m for m in J['moments']}
raw = lambda n: np.fromfile(f'{PO}/blouse_{n}.f32', '<f4').reshape(-1, 3).astype(float)
TRI = np.fromfile(PO + '/blouse_tris.i32', '<i4').reshape(-1, 3)


def rot(q):
    x, y, z, w = np.array(q) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def posed(m):
    """Posed blouse in body space, Blender axes, metres."""
    if m == 'ref': return raw('ref') * FL / 100
    c = np.array(MO[m]['body']['component_world']); return ((raw(m) - c[:3]) @ rot(c[3:7])) * FL / 100


def skinned(path, pick):
    """Vertices in body space, weights per bone, faces, of a skinned FBX."""
    b = set(D.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in D.objects if o not in b]
    m = max((o for o in new if o.type == 'MESH' and pick in o.name), key=lambda o: len(o.data.vertices)); g = {x.index: x.name for x in m.vertex_groups}
    v = np.array([m.matrix_world @ x.co for x in m.data.vertices]); w = [{g[q.group]: q.weight for q in x.groups if q.weight > 0} for x in m.data.vertices]; f = [tuple(p.vertices) for p in m.data.polygons]
    for o in new: D.objects.remove(o, do_unlink=True)
    return v, w, f


reset(); bv, bw, _ = skinned(H.BLOUSE, ''); ref = posed('ref'); d, i = cKDTree(bv).query(ref); print('blouse matched to %.2f mm' % (d.max() * 1000))
W = np.array([[bw[k].get(b, 0) for b in BONES] for k in i]); tot = np.array([sum(bw[k].values()) for k in i]); use = W.sum(1) > 0.999 * tot; W = W[use] / W[use].sum(1, keepdims=True); hom = np.c_[ref[use], np.ones(use.sum())]
A = (W[:, :, None] * hom[:, None, :]).reshape(len(W), -1)


def bones(m):
    p = posed(m)[use]; X = np.zeros((len(BONES), 4)); X = np.linalg.lstsq(np.r_[A, 1e-3 * np.eye(A.shape[1])], np.r_[p, 1e-3 * np.tile(np.eye(4)[:, :3], (len(BONES), 1))], rcond=None)[0]
    e = np.linalg.norm(A @ X - p, axis=1); return X.reshape(len(BONES), 4, 3), e


def move(v, w, X):
    k = np.array([[q.get(b, 0) for b in BONES] for q in w]); k /= k.sum(1, keepdims=True); h = np.c_[v, np.ones(len(v))]
    return np.einsum('ij,jkl,ik->il', k, X, h)


if __name__ == '__main__':
    arm = {k for k in range(len(ref)) if sum(x for n, x in bw[i[k]].items() if any(a in n for a in ('arm', 'hand', 'elbow', 'wrist'))) > .55}; tri = [tuple(map(int, t)) for t in TRI if not arm & set(t)]
    hair = np.load(PO + '/final_e2.npz')['P'] * .01 if os.path.exists(PO + '/final_e2.npz') else None
    for K in KINDS:
        n = f'{HR}/BackHarness_{K}/SK_BackHarness_{K}.fbx'; v, w, f = skinned(n, 'arness'); print(K, len(v), 'vertices, bones used', sorted({b for q in w for b in q}))
        for m in ['ref'] + list(MO):
            if m == 'ref': X = np.tile(np.eye(4)[:, :3], (len(BONES), 1, 1)); e = np.zeros(1)
            else: X, e = bones(m)
            q = move(v, w, X); T = BVHTree.FromPolygons([Vector(x) for x in posed(m)], tri); cen = np.median(q, 0); hid = []; tot_ = 0
            for t in f[::4]:           # an outward facing piece of leather is covered if cloth lies just outside it
                P = q[list(t)]; nn = np.cross(P[1] - P[0], P[2] - P[0]); l = np.linalg.norm(nn)
                if l < 1e-12: continue
                nn /= l; c = P.mean(0); near = T.find_nearest(Vector(c)); tot_ += 1
                if near[0] is None or nn.dot(np.array(near[1])) < .5: continue
                h = T.ray_cast(Vector(c + nn * 2e-4), Vector(nn), .03)
                if h[0] and h[1].dot(Vector(nn)) > .3: hid.append((*c, h[3] * 1000))
            hid = np.array(hid) if hid else np.zeros((0, 4)); u = hid[np.argmax(hid[:, 3])] if len(hid) else None
            print(f'  {m:7s} bone fit {np.percentile(e, 95) * 1000:.1f} mm   covered by cloth {100 * len(hid) / tot_:.2f}%', '' if u is None else 'deepest %.1f mm at (%.2f %.2f %.2f)' % (u[3], *u[:3]))
            if m == 'idle_0' and hair is not None:
                # the hair file stands with the head in rest pose: bring it to this moment with the head bone
                hb = np.array(MO[m]['face']['key_bones_world']['head']); h0 = np.array(J['meshes']['face']['ref_bones_component_space']['head']); c = np.array(MO[m]['body']['component_world'])
                P = hair.reshape(-1, 3) * 100 * FL; P = (P - h0[:3]) @ rot(h0[3:7]) @ rot(hb[3:7]).T + hb[:3]; P = ((P - c[:3]) @ rot(c[3:7])) * FL / 100
                TH = BVHTree.FromPolygons([Vector(x) for x in q], f); S = P.reshape(hair.shape); lo = S[(S[:, :, 2].min(1) < q[:, 2].max())]; hit = 0
                for st in lo[::20]:
                    for a, b in zip(st[:-1], st[1:]):
                        L = b - a; l = np.linalg.norm(L)
                        if l > 1e-6 and TH.ray_cast(Vector(a), Vector(L / l), l)[0]: hit += 1; break
                print(f'     strands that cross the leather: {hit * 20} of about {len(hair)}')
                np.savez(f'{HR}/idle_{K}.npz', v=q, hair=S)
