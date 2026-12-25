"""python3 look.py <move> <out prefix> <first> <last> <step> <views>: quick pictures of one of the moves in kit.py's form. 'none' as views only prints the check."""
import sys, os, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from mathutils.bvhtree import BVHTree
name, pre, a, b, st, views = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]), sys.argv[6].split(',')
R = Rig(1); mv = importlib.import_module(name); sc = bpy.context.scene; F = play(R, mv)
for f, (W, C, s, M, c) in enumerate(F): R.put(W, f)
def fbx(p, pick='', small=False):
    e = set(D.objects); bpy.ops.import_scene.fbx(filepath=p); new = [o for o in D.objects if o not in e]; m = [o for o in new if o.type == 'MESH' and pick in o.name][0]
    mw = m.matrix_world.copy(); m.parent = None; m.modifiers.clear(); m.data.transform(mw); m.matrix_world = Matrix()
    for o in new:
        if o is not m: D.objects.remove(o, do_unlink=True)
    return m
obj = {p: fbx(f'{OUT}/{p}/SM_{p}.fbx') for p in F[0][3]}
geo = {p: ([v.co.copy() for v in m.data.vertices], [tuple(q.vertices) for q in m.data.polygons]) for p, m in obj.items()}
names = {i.index: i.name for i in R.body.vertex_groups}; part = [names[max(v.groups, key=lambda q: q.weight).group] for v in R.body.data.vertices]
HANDS = [('hand_r', 'thumb', 'index', 'middle', 'ring', 'pinky', 'wrist', 'metacarpal')]
bad = {i for i, n in enumerate(part) if any(q in n for q in HANDS[0]) or n.startswith('hand_l')}
polys = [tuple(p.vertices) for p in R.body.data.polygons if not any(i in bad for i in p.vertices)]
face = fbx('/mnt/project-files/Umbria_Face_eared_v2.fbx', 'LOD0'); FV = [v.co.copy() for v in face.data.vertices]; FP = [tuple(p.vertices) for p in face.data.polygons if min(FV[i].z for i in p.vertices) > 1.50]
prev = {}
for f, (W, C, s, M, c) in enumerate(F):
    sc.frame_set(f); ev = R.body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); mw = R.body.matrix_world
    t = BVHTree.FromPolygons([mw @ v.co for v in ev.vertices], polys); Hd = W['head'] @ R.rest['head'].inverted(); ht = BVHTree.FromPolygons([Hd @ v for v in FV], FP); msg = []
    tr = {p: BVHTree.FromPolygons([M[p] @ v for v in g[0]], g[1]) for p, g in geo.items()}
    for p in geo:
        wh = {}
        for _, i in tr[p].overlap(t): n = part[polys[i][0]]; wh[n] = wh.get(n, 0) + 1
        hh = len(tr[p].overlap(ht)); low = min((M[p] @ v).z for v in geo[p][0]); 
        if hh: wh['HEAD'] = hh
        if low < .03: wh['FLOOR'] = round(low, 2)
        if wh: msg.append(f'{p.split("_")[0]} {wh}')
        mid = M[p].translation; msg.append('v%.1f' % ((mid - prev.get(p, mid)).length * 30)); prev[p] = mid.copy()
    ps = list(geo)
    for i in range(len(ps)):
        for j in range(i): 
            n = len(tr[ps[i]].overlap(tr[ps[j]])); 
            if n: msg.append(f'{ps[i].split("_")[0]}x{ps[j].split("_")[0]} {n}')
    print(f'{f:3d} arm {s["r"]:.2f} {s["l"]:.2f} twist {s["twist_r"]:5.0f} {s["twist_l"]:5.0f}', *msg)
if views == ['none']: sys.exit()
def mat(n, col, rough=.7, metal=0):
    m = D.materials.new(n); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (*col, 1); q.inputs['Roughness'].default_value = rough; q.inputs['Metallic'].default_value = metal; return m
def paint(o, m): o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
def hang(m, bone=None):
    if bone: m.vertex_groups.clear(); m.vertex_groups.new(name=bone).add(range(len(m.data.vertices)), 1, 'REPLACE')
    m.modifiers.clear(); md = m.modifiers.new('a', 'ARMATURE'); md.object = R.arm
mats = [mat('skin', (.50, .29, .21), .5), mat('blouse', (.16, .11, .065)), mat('trousers', (.028, .03, .036)), mat('boots', (.09, .05, .028), .5)]
bd = R.body; bd.data.materials.clear(); [bd.data.materials.append(m) for m in mats]; mw = bd.matrix_world
def region(i):
    n = part[i]; p = mw @ bd.data.vertices[i].co
    if any(q in n for q in ('foot', 'ball', 'toe', 'ankle')) or p.z < .40: return 3
    if any(q in n for q in FING) or any(q in n for q in ('hand', 'thumb', 'wrist', 'metacarpal', 'neck', 'head')) or p.z > 1.50 and abs(p.x) < .07: return 0
    return 2 if p.z < 1.03 and abs(p.x) < .24 else 1
for p in bd.data.polygons: p.material_index = max(region(i) for i in p.vertices); p.use_smooth = True
paint(face, mats[0]); hang(face, 'head'); [setattr(p, 'use_smooth', True) for p in face.data.polygons]
hair = fbx('/mnt/project-files/hair/umbria_longred/Umbria_LongRed_Cards.fbx', 'LOD_mid'); paint(hair, mat('hair', (.32, .075, .02), .5)); hair.vertex_groups.clear()
g1, g2 = hair.vertex_groups.new(name='head'), hair.vertex_groups.new(name='spine_05')
for v in hair.data.vertices: w = min(1, max(0, (v.co.z - 1.30) / .25)); g1.add([v.index], w, 'REPLACE'); g2.add([v.index], 1 - w, 'REPLACE')
hang(hair)
hr = fbx(f'{OUT}/BackHarness_{mv.HARNESS}/SK_BackHarness_{mv.HARNESS}.fbx', 'arness'); paint(hr, mat('leather', (.10, .05, .025))); hang(hr)
for p, o in list(obj.items()):
    if os.environ.get('FULL'):
        with D.libraries.load(f'{OUT}/{p}/{p}.blend') as (s_, t_): t_.objects = [x for x in s_.objects if 'SM_' + p in x][:1]
        D.objects.remove(o); o = t_.objects[0]; link(o); obj[p] = o
    else: paint(o, mat(p, {'Shi': (.05, .09, .3), 'Sca': (.12, .03, .02), 'Bow': (.25, .13, .05)}.get(p[:3], (.45, .47, .5)), .4))
bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.object; fl.data.materials.append(mat('floor', (.20, .195, .19), .9))
w = D.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.50, .54, .60, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75; sc.world = w
for e, r in ((3.2, (48, 8, -35)), (1.2, (50, 0, 150))): sun = D.objects.new('sun', D.lights.new('sun', 'SUN')); sun.data.energy = e; sun.data.angle = .15; sun.rotation_euler = [rad(q) for q in r]; link(sun)
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = int(os.environ.get('SPP', 4)); cy.use_denoising = True; cy.max_bounces = 2; sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 2))
sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = (int(q) for q in os.environ.get('RES', '260x300').split('x')); sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
cam = D.objects.new('c', D.cameras.new('c')); link(cam); sc.camera = cam; cam.data.lens = float(os.environ.get('LENS', 92))
POS = dict(front=(-1.2, -5.2, 1.5), back=(-1.6, 5.0, 1.9), side=(-5.4, -.2, 1.5), left=(5.4, -.4, 1.5), backl=(2.4, 4.7, 1.8), frontl=(2.2, -4.9, 1.5))
for v in views:
    cam.location = POS[v]; cam.rotation_euler = (Vector((-.05, 0, 1.2)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for f in range(a, b + 1, st):
        sc.frame_set(f)
        for p, o in obj.items(): o.matrix_world = F[f][3][p]
        sc.render.filepath = f'{pre}_{v}_{f:03d}.jpg'; bpy.ops.render.render(write_still=True)
