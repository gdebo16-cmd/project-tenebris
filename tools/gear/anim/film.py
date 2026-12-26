"""python3 film.py <draw|stow> <out prefix> <first> <last> <step> <view,view>: poses her, checks the move, renders frames."""
import sys, os, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
import rig
name, pre, a, b, st, views = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]), sys.argv[6].split(',')
R = Rig(1); mv = importlib.import_module(name)
# which way do fingers curl? toward the palm
c = mv.exact(channels(mv.K, mv.N)); sc = bpy.context.scene; sword = []; clear = []
for f in range(mv.N):
    k = {n: v[f] for n, v in c.items()}; W, C, s = R.solve(k); R.put(W, f)
    held = mv.held(f) if hasattr(mv, 'held') else f >= mv.GRAB
    M = W['hand_r'] @ GRIP_R @ mv.FLIP if held else C @ mv.STOW
    sword.append(M); L = (C @ mv.STOW).inverted() @ M
    if '-v' in sys.argv or views == ['none']: print(f'{f:3d} arm r {s["r"]:.2f} l {s["l"]:.2f} legs {s["leg_r"]:.2f} {s["leg_l"]:.2f} wrist twist {k["twist_r"]:5.0f} {k["twist_l"]:5.0f}  sword out {-L.translation.z:.2f} off line {math.hypot(L.translation.x, L.translation.y):.3f} hand {tuple(round(x, 2) for x in W["hand_r"].translation)}')
if views == ['none']: sys.exit()


def mat(n, col, rough=.7, metal=0):
    m = D.materials.new(n); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (*col, 1); q.inputs['Roughness'].default_value = rough; q.inputs['Metallic'].default_value = metal; return m
def import_mesh(p, pick):
    e = set(D.objects); bpy.ops.import_scene.fbx(filepath=p); new = [o for o in D.objects if o not in e]; m = [o for o in new if o.type == 'MESH' and pick in o.name][0]
    mw = m.matrix_world.copy(); m.parent = None; m.modifiers.clear(); m.data.transform(mw); m.matrix_world = Matrix()
    for o in new:
        if o is not m: D.objects.remove(o, do_unlink=True)
    return m
def hang(m):
    m.modifiers.clear(); md = m.modifiers.new('a', 'ARMATURE'); md.object = R.arm
# clothes painted on: skin, blouse, trousers, boots
mats = [mat('skin', (.50, .29, .21), .5), mat('blouse', (.16, .11, .065)), mat('trousers', (.028, .03, .036)), mat('boots', (.09, .05, .028), .5)]
bd = R.body; vg = {g.index: g.name for g in bd.vertex_groups}; bd.data.materials.clear(); [bd.data.materials.append(m) for m in mats]
dom = [vg[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in bd.data.vertices]; mw = bd.matrix_world
def region(i):
    n = dom[i]; z = (mw @ bd.data.vertices[i].co).z
    if any(q in n for q in ('foot', 'ball', 'toe', 'ankle')) or (z < .40): return 3
    if any(q in n for q in FING) or 'hand' in n or 'thumb' in n or 'wrist' in n or 'metacarpal' in n: return 0
    if 'neck' in n or 'head' in n or z > 1.50 and abs((mw @ bd.data.vertices[i].co).x) < .07: return 0
    if z < 1.03 and abs((mw @ bd.data.vertices[i].co).x) < .24: return 2
    return 1
for p in bd.data.polygons: p.material_index = max(region(i) for i in p.vertices); p.use_smooth = True
W0 = R.rest
hair = import_mesh('/mnt/project-files/hair/umbria_longred/Umbria_LongRed_Cards.fbx', 'LOD_mid'); hair.data.materials.clear(); hair.data.materials.append(mat('hair', (.32, .075, .02), .5)); hair.data.polygons.foreach_set('material_index', [0] * len(hair.data.polygons)); hair.vertex_groups.clear()
g1, g2 = hair.vertex_groups.new(name='head'), hair.vertex_groups.new(name='spine_05')
for v in hair.data.vertices:
    w = min(1, max(0, (v.co.z - 1.30) / .25)); g1.add([v.index], w, 'REPLACE'); g2.add([v.index], 1 - w, 'REPLACE')
hang(hair)
face = '/mnt/project-files/Umbria_Face_eared_v2.fbx'
try:
    fm = import_mesh(face, 'LOD0' if True else ''); fm.data.materials.clear(); fm.data.materials.append(mats[0]); fm.data.polygons.foreach_set('material_index', [0] * len(fm.data.polygons))
    hd = fm.vertex_groups.get('head') or fm.vertex_groups.new(name='head'); own = {g.index for g in fm.vertex_groups if g.name in R.rest}
    for v in fm.data.vertices:          # the face's own small bones all move with the head here
        miss = sum(g.weight for g in v.groups if g.group not in own); had = sum(g.weight for g in v.groups if g.group == hd.index)
        if miss > 0 or not v.groups: hd.add([v.index], had + (miss or 1), 'REPLACE')
    for p in fm.data.polygons: p.use_smooth = True
    hang(fm)
except Exception as e: print('face', e)
hr = import_mesh(OUT + '/BackHarness_LongSword/SK_BackHarness_LongSword.fbx', 'arness')
def lib(n):
    with D.libraries.load(f'{OUT}/{n}/{n}.blend') as (s, t): t.objects = [x for x in s.objects if 'SM_' + n in x][:1]
    o = t.objects[0]; link(o); o.rotation_mode = 'QUATERNION'; return o
hm = lib('BackHarness_LongSword'); hr.data.materials.clear(); [hr.data.materials.append(m) for m in hm.data.materials]; D.objects.remove(hm); hang(hr)
sw, sb = lib('LongSword_T2_Magical'), lib('Scabbard_LongSword_T2_Magical'); Ms = Matrix(mv.ST['Scabbard_LongSword_T2_Magical'])
# room
bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.object; fl.data.materials.append(mat('floor', (.20, .195, .19), .9))
w = D.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.50, .54, .60, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75; sc.world = w
sun = D.objects.new('sun', D.lights.new('sun', 'SUN')); sun.data.energy = 3.2; sun.data.angle = .15; sun.rotation_euler = (rad(48), rad(8), rad(-35)); link(sun)
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = int(os.environ.get('SPP', 6)); cy.use_denoising = True; cy.max_bounces = 3; sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 2))
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = (int(q) for q in os.environ.get('RES', '360x460').split('x')); sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
cam = D.objects.new('c', D.cameras.new('c')); link(cam); sc.camera = cam; cam.data.lens = 88
POS = dict(front=(-1.2, -5.2, 1.5), back=(-1.6, 5.0, 1.9), side=(-5.4, -.2, 1.5), left=(5.4, -.4, 1.5), hand=(-1.3, 1.6, 2.1), fist=(-1.6, .9, 1.9))
for v in views:
    cam.location = POS[v]; at = Vector((-.05, 0, 1.13)) if v != 'hand' else Vector((-.2, .05, 1.6)); cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for f in range(a, b + 1, st):
        sc.frame_set(f); sw.matrix_world = sword[f]
        k = {n: q[f] for n, q in c.items()}; W, C, _ = R.solve(k); sb.matrix_world = C @ Ms
        sc.render.filepath = f'{pre}_{v}_{f:03d}.jpg'; bpy.ops.render.render(write_still=True)
