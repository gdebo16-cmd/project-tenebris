"""Pictures of weapons stowed on Umbria's body. python3 stow_view.py <pieces> <harness root> <out.jpg> <back|side|front> <piece>[+piece]..."""
import os, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
root, hroot, out, view = sys.argv[1:5]; sets = sys.argv[5:]
BODY = os.environ.get('BODY', '/mnt/project-files/Umbria_Body.fbx'); HAIR = os.environ.get('HAIR', '/mnt/project-files/hair/umbria_longred/Umbria_LongRed_Cards.fbx')
st = json.load(open(hroot + '/stow.json')); reset(); sc = bpy.context.scene


def plain(name, col, rough=.75):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; return m


def grab(p, pick, mat):
    b = set(D.objects); bpy.ops.import_scene.fbx(filepath=p); new = [o for o in D.objects if o not in b]
    k = [o for o in new if o.type == 'MESH' and pick in o.name][0]; me = k.data.copy(); me.transform(k.matrix_world)
    for o in new: D.objects.remove(o, do_unlink=True)
    me.materials.clear(); me.materials.append(mat); me.polygons.foreach_set('material_index', [0] * len(me.polygons)); return me


body = grab(BODY, '_LOD0', plain('body', (.045, .047, .05)))
# a flat shadow figure: the pictures are about the gear, not the bare body
nt = D.materials['body'].node_tree; em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (.028, .03, .034, 1)
nt.links.new(em.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
hm = plain('hair', (.32, .075, .02), .5); hair = grab(HAIR, 'LOD_mid', hm)
png = os.path.join(os.path.dirname(HAIR), 'T_Hair_Umbria_LongRed_Cards.png')
cache = {}
def lib(p, pick):
    if (p, pick) not in cache:
        with D.libraries.load(p) as (a, b): b.objects = [n for n in a.objects if pick in n][:1]
        cache[p, pick] = b.objects[0]
    return cache[p, pick].copy()
DX = 0.95 if view == 'side' else 1.35; ang = {'back': (0, 1, .05), 'side': (1, .25, .05), 'front': (0, -1, .05), 'threeq': (-.75, 1, .2)}[view]
step = Vector((-1, 0, 0)) if ang[1] > 0 else Vector((1, 0, 0))
if view == 'side': step = Vector((-.24, .97, 0)) * 1.25
for i, s in enumerate(sets):
    off = Matrix.Translation(step * DX * (i - (len(sets) - 1) / 2))
    for me in (body, hair):
        o = D.objects.new('x', me); link(o); o.matrix_world = off
    ps = s.split('+'); typ = ps[0].split('_')[0]; k = typ if typ in ('GreatSword', 'LongSword', 'Bow') else 'Haft'
    b = f'{hroot}/BackHarness_{k}/'
    h = lib(b + 'shape.blend', 'arness') if os.path.exists(b + 'shape.blend') else lib(b + f'BackHarness_{k}.blend', 'arness')
    link(h); h.matrix_world = off
    if typ == 'LongSword': ps.append('Scabbard_' + ps[0])
    for n in ps:
        o = lib(f'{root}/{n}/{n}.blend', 'SM_' + n); link(o); o.matrix_world = off @ Matrix(st[n])
mid = Vector((0, 0, 0)); w = DX * len(sets) if view != 'side' else 1.19 * len(sets)
studio(sc, back_y=(-3 if ang[1] > 0 else 3), span=max(2.2, w * .75), flip=ang[1] > 0)
H = float(os.environ.get('H', 1.75)); W = int(620 * w / H * 1.0)
cam = camera(sc, (mid.x, mid.y, float(os.environ.get('CZ', 1.27))), 9, 85, ang)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(w, H)
render(sc, out, max(W, 300) * 2, 1240, 14)
