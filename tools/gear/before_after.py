"""Umbria in her real idle pose with the silver hair, wearing one harness. python3 before_after.py <poses> <harness root> <pieces root> <out prefix> <Kind> <weapon piece or none> <view,view>"""
import sys, os
ARGS = sys.argv[1:]; sys.argv = [sys.argv[0], ARGS[0], ARGS[1]]
from pose_check import *
PO, HR, PR, OUT, K, WP, VIEWS = ARGS
X, e = bones('idle_0'); IX = {b: k for k, b in enumerate(BONES)}
ALL = sorted({b for q in bw for b in q}); W2 = np.array([[bw[k].get(b, 0) for b in ALL] for k in i]); W2 /= W2.sum(1, keepdims=True); keep = [k for k in range(len(ALL)) if W2[:, k].max() > .3]
# her facing in this moment, turned back to -Y
S4 = X[IX['spine_04']].T; R = Matrix([list(S4[r]) for r in range(3)] + [[0, 0, 0, 1]]); f = R.to_3x3() @ Vector((0, -1, 0)); yaw = Matrix.Rotation(-math.atan2(f.x, -f.y), 4, 'Z'); c0 = R @ Vector((0, 0, 1.3)); G0 = yaw @ Matrix.Translation((-c0.x, -c0.y, 0))
v, w, fa = skinned(f'{HR}/BackHarness_{K}/SK_BackHarness_{K}.fbx', 'arness'); hv = move(v, w, X)
reset(); sc = bpy.context.scene


def mat(n, col, rough=.75):
    m = D.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; return m
def mesh(n, vs, fs, m):
    me = D.meshes.new(n); me.from_pydata([tuple(map(float, x)) for x in vs], [], [tuple(map(int, t)) for t in fs]); me.materials.append(m); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = D.objects.new(n, me); link(o); o.matrix_world = G0; return o
B = f'{HR}/BackHarness_{K}/'
with D.libraries.load(B + ('shape.blend' if os.path.exists(B + 'shape.blend') else f'BackHarness_{K}.blend')) as (a, b): b.objects = [n for n in a.objects if 'arness' in n][:1]
h = b.objects[0]; link(h); assert len(h.data.vertices) == len(hv) or print('vertex count differs', len(h.data.vertices), len(hv)); T = cKDTree(np.array(v)); d_, j_ = T.query(np.array([h.matrix_world @ x.co for x in h.data.vertices])); print('harness match %.3f mm' % (d_.max() * 1000)); h.matrix_world = Matrix()
for x, q in zip(h.data.vertices, hv[j_]): x.co = q
h.matrix_world = G0
g = posed('idle_0'); zz = ref[TRI].mean(1); cut = zz[:, 2]
import scipy.sparse as sp, scipy.sparse.csgraph
E_ = np.r_[TRI[:, :2], TRI[:, 1:]]; _, lab = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(E_)), (E_[:, 0], E_[:, 1])), shape=(len(ref),) * 2), directed=False); part = lab[TRI[:, 0]]
big = {}
for l in np.unique(part):
    q = ref[TRI[part == l]].reshape(-1, 3); big[l] = (q[:, 2].min(), q[:, 2].max(), abs(q[:, 0]).max(), len(q) // 3)
if '-parts' in os.environ.get('DBG', ''): [print(l, [round(float(x), 2) for x in b_]) for l, b_ in sorted(big.items(), key=lambda a: -a[1][3])[:14]]
low = np.array([big[l][1] < 1.12 and big[l][0] < .6 for l in part]); belt = np.array([big[l][1] < 1.25 and big[l][0] >= .6 and big[l][2] < .3 for l in part])
mesh('belt', g, TRI[belt], mat('belt', (.045, .02, .013), .5)); low &= ~belt
mesh('blouse', g, TRI[~(low | belt)], mat('blouse', (.30, .165, .075), .85)); mesh('trousers', g, TRI[low], mat('trousers', (.045, .036, .03), .85))
# head, eyes and hair from the hair file, moved along with the head bone
hb = np.array(MO['idle_0']['face']['key_bones_world']['head']); h0 = np.array(J['meshes']['face']['ref_bones_component_space']['head']); cw = np.array(MO['idle_0']['body']['component_world'])
def heads(P):
    P = P.reshape(-1, 3) * 100 * FL; P = (P - h0[:3]) @ rot(h0[3:7]) @ rot(hb[3:7]).T + hb[:3]; return ((P - cw[:3]) @ rot(cw[3:7])) * FL / 100
with D.libraries.load('/tmp/p/hair.blend') as (a, b): b.objects = [n for n in a.objects if n in ('Umbria head', 'Umbria eyes')]
for o in b.objects:
    o.data.transform(o.matrix_world); q = np.array([x.co for x in o.data.vertices]); mesh(o.name, heads(q), [tuple(p.vertices) for p in o.data.polygons if max(q[k][2] for k in p.vertices) > 1.50 and max(abs(q[k][0]) for k in p.vertices) < .10], mat(o.name, (.62, .5, .45) if 'head' in o.name else (.45, .02, .02), .45))
Z = np.load(PO + '/final_e2.npz'); P = heads(Z['P'] * .01).reshape(Z['P'].shape); cd = D.hair_curves.new('hair'); n, s_ = P.shape[:2]; cd.add_curves([s_] * n); cd.position_data.foreach_set('vector', P.astype('f4').ravel()); cd.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', (Z['R'] * .01).astype('f4').ravel())
m = D.materials.new('silver'); m.use_nodes = True; nt = m.node_tree; [nt.nodes.remove(x) for x in list(nt.nodes)]; o_ = nt.nodes.new('ShaderNodeOutputMaterial'); hs = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); hs.parametrization = 'COLOR'; hs.inputs['Color'].default_value = (.58, .575, .59, 1); hs.inputs['Roughness'].default_value = .32; nt.links.new(hs.outputs[0], o_.inputs[0]); cd.materials.append(m); o = D.objects.new('hair', cd); link(o); o.matrix_world = G0
if WP != 'none':
    st = json.load(open('/home/user/gear/out/stow.json'))
    for p in [WP] + (['Scabbard_' + WP] if 'LongSword' in WP else []):
        with D.libraries.load(f'{PR}/{p}/{p}.blend') as (a, b): b.objects = [n for n in a.objects if 'SM_' + p in n][:1]
        o = b.objects[0]; link(o); o.matrix_world = G0 @ R @ Matrix(st[p])
wd = D.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.36, .38, .42, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .8; sc.world = wd
bpy.ops.mesh.primitive_plane_add(size=20); fl = bpy.context.object; fl.data.materials.append(mat('floor', (.3, .3, .3)))
cam = D.objects.new('c', D.cameras.new('c')); link(cam); sc.camera = cam; cam.data.lens = 125; L = D.objects.new('sun', D.lights.new('sun', 'SUN')); link(L); L.data.energy = 3; L.data.angle = .2
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SPP', 24)); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get("THREADS", 4)); sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = map(int, os.environ.get('RES', '760x900').split('x')); sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93; sc.render.use_persistent_data = True
POS = dict(back=(0, 3.4, 1.55), front=(0, -3.4, 1.5), backr=(-2.2, 2.6, 1.6), side=(-3.4, .3, 1.5), frontr=(-1.9, -2.8, 1.55))
for vw in VIEWS.split(','):
    cam.location = POS[vw]; cam.rotation_euler = (Vector((0, 0, 1.38)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); d = Vector(POS[vw]); L.rotation_euler = (Vector((-d.x, -d.y, 0)).normalized() + Vector((d.y, -d.x, 0)).normalized() * .5 + Vector((0, 0, -.9))).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{OUT}_{vw}.jpg'; bpy.ops.render.render(write_still=True)
