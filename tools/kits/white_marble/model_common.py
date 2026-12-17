"""Shared code for the Olympus showcase models (model_castle.py, model_town.py): finds the exported FBX of this kit and the
Olympus city set, records every placement (so the same layout can be rebuilt as an Unreal level), and renders the scene.

A placement is one separate piece: mesh name, location (m), rotation about Z (degrees, anticlockwise from above), optional
scale, and a tag. Terrain blocks (plain rock/fill boxes the town stands on) are recorded separately: in Unreal they become
landscape or blockout, not kit pieces.
"""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import studio
from lib import get_mat, MATS

WM = os.environ.get('WM_FBX', '/mnt/project-files/white-marble/fbx')
OC = os.environ.get('OC_FBX', '/mnt/project-files/olympus-city/fbx')

INDEX = {}
for root in (WM, OC):
    for g in sorted(os.listdir(root)):
        d = os.path.join(root, g)
        if os.path.isdir(d):
            for f in os.listdir(d):
                if f.endswith('.fbx'):
                    INDEX[f[:-4]] = os.path.join(d, f)


def full_name(name):
    if name.startswith('SM_'):
        return name
    return 'SM_OC_' + name[3:] if name.startswith('OC_') else 'SM_WM_' + name


class Layout:
    def __init__(self, title):
        self.title = title
        self.items = []      # (mesh, x, y, z, rz, (sx, sy, sz), tag)
        self.terrain = []    # (x0, y0, z0, x1, y1, z1, tag)
        self.tag = ''

    def put(self, name, x, y, z=0.0, rz=0.0, scale=(1, 1, 1), tag=None):
        name = full_name(name)
        assert name in INDEX, name
        self.items.append((name, float(x), float(y), float(z), float(rz), tuple(scale), self.tag if tag is None else tag))

    def block(self, x0, y0, z0, x1, y1, z1, tag='rock'):
        self.terrain.append(tuple(float(v) for v in (x0, y0, z0, x1, y1, z1)) + (tag,))

    def write(self, path):
        out = []
        for name, x, y, z, r, s, tag in self.items:
            rel = os.path.relpath(INDEX[name], '/mnt/project-files')
            e = dict(mesh=name, fbx=rel, blender=dict(loc_m=[x, y, z], rot_z_deg=r),
                     unreal=dict(loc_cm=[round(x * 100, 1), round(-y * 100, 1), round(z * 100, 1)], yaw_deg=round(-r, 3)))
            if s != (1, 1, 1):
                e['blender']['scale'] = list(s)
                e['unreal']['scale'] = [s[0], s[1], s[2]]
            if tag:
                e['tag'] = tag
            out.append(e)
        ter = [dict(min_m=[a, -0.0 + b, c], max_m=[d, e_, f], tag=t,
                    unreal_min_cm=[a * 100, -e_ * 100, c * 100], unreal_max_cm=[d * 100, -b * 100, f * 100])
               for a, b, c, d, e_, f, t in self.terrain]
        doc = dict(name=self.title,
                   note='Blender is Z-up, metres, rotation anticlockwise from above. Unreal: X = x*100, Y = -y*100, Z = z*100 (cm), '
                        'Yaw = -rz (standard FBX import with Convert Scene on). Every piece stays its own actor. "terrain" boxes are '
                        'the ground the model stands on (landscape/blockout in Unreal), not kit pieces.',
                   count=len(out), pieces=out, terrain=ter)
        with open(path, 'w') as f:
            json.dump(doc, f, indent=1)


# ------------------------------------------------------------------ scene
FIX = {'Foliage': ((0.16, 0.27, 0.1), 0.85), 'Terracotta': ((0.62, 0.3, 0.17), 0.8)}
_extra = {}


def mat_for(slot):
    base = slot.split('.')[0]
    key = base.replace('M_WhiteMarble_', '')
    for k, (n, *_r) in MATS.items():
        if n == base:
            return get_mat(k)
    if key in _extra:
        return _extra[key]
    col, rough = FIX.get(key, ((0.8, 0.8, 0.8), 0.5))
    m = bpy.data.materials.new('show_' + key)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    _extra[key] = m
    return m


MESH = {}


def load(name):
    if name in MESH:
        return MESH[name]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=INDEX[name], axis_forward='-Y', axis_up='Z')
    new = [o for o in bpy.data.objects if o not in before]
    me, sc = None, (1, 1, 1)
    for o in new:
        if o.type == 'MESH' and not o.name.startswith('UCX_') and me is None:
            me = o.data
            ca = me.color_attributes
            if len(ca) and 'Col' not in ca:
                ca[0].name = 'Col'
            for i, s in enumerate(me.materials):
                if s is not None:
                    me.materials[i] = mat_for(s.name)
            sc = o.scale[:]
    for o in new:
        bpy.data.objects.remove(o)
    MESH[name] = (me, sc)
    return MESH[name]


ROCK = {'rock': (0.46, 0.43, 0.39), 'fill': (0.5, 0.47, 0.42), 'sea': (0.08, 0.2, 0.24), 'quay': (0.55, 0.52, 0.47)}


def build_scene(L, samples=48, res=(1920, 1080), sun=(-40, 0, 34), strength=4.6, ground_col=(0.4, 0.38, 0.33)):
    if os.environ.get('RES'):
        res = tuple(map(int, os.environ['RES'].split('x')))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    studio.setup(res, samples, sun=sun, strength=strength)
    g = studio.ground(3000, ground_col)
    g.location.z = -0.08          # city paving sits a few cm proud of z = 0 at its joints; keep the ground plane under it
    objs = []
    for name, x, y, z, r, s, tag in L.items:
        me, sc = load(name)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (x, y, z)
        ob.rotation_euler = (0, 0, math.radians(r))
        ob.scale = (sc[0] * s[0], sc[1] * s[1], sc[2] * s[2])
        objs.append((ob, tag))
    mats = {}
    for x0, y0, z0, x1, y1, z1, t in L.terrain:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        ob = bpy.context.active_object
        ob.scale = (x1 - x0, y1 - y0, z1 - z0)
        if t not in mats:
            m = bpy.data.materials.new(t)
            m.use_nodes = True
            b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Base Color'].default_value = (*ROCK.get(t, (0.45, 0.42, 0.38)), 1)
            b.inputs['Roughness'].default_value = 0.92
            mats[t] = m
        ob.data.materials.append(mats[t])
        objs.append((ob, 'terrain'))
    print('placed', len(L.items), 'pieces,', len(MESH), 'unique meshes,', len(L.terrain), 'terrain boxes', flush=True)
    return objs


def shoot(path, cam, hide=(), objs=()):
    for ob, tag in objs:
        ob.hide_render = tag in hide
    c = os.environ.get('CAM_' + os.path.basename(path).split('.')[0].split('_')[-1].upper())
    if c:
        p = c.split(';')
        cam = (tuple(map(float, p[0].split(','))), tuple(map(float, p[1].split(','))), float(p[2]))
    studio.camera(*cam)
    studio.render(path)


def dusk(L, lamp_names=('SM_OC_Lamp_Post_Bronze',), sky=(0.10, 0.16, 0.30), sky_strength=0.32):
    """Dusk 'hero shot' lighting for previews only: deep blue sky, a faint low sun, warm light at every lamp post, glowing
    window glass, and wet, reflective paving."""
    import mathutils
    sc = bpy.context.scene
    w = sc.world.node_tree.nodes['Background']
    w.inputs[0].default_value = (*sky, 1)
    w.inputs[1].default_value = sky_strength
    for ob in sc.objects:
        if ob.type == 'LIGHT' and ob.data.type == 'SUN':
            ob.data.energy = 0.25
            ob.data.color = (0.55, 0.65, 1.0)
            ob.rotation_euler = (math.radians(70), 0, math.radians(200))
    sc.view_settings.exposure = -0.3
    sc.view_settings.view_transform = 'AgX'                  # gentler highlight roll-off than 'Standard'
    sc.view_settings.exposure = -0.15
    sc.cycles.sample_clamp_indirect = 2.0                    # no fireflies from glossy bounces
    sc.cycles.blur_glossy = 1.0
    sc.cycles.samples = max(sc.cycles.samples, 96)
    n = 0
    for name, x, y, z, r, s, tag in L.items:
        if name not in lamp_names:
            continue
        a = math.radians(r)
        for side in (-1.0, 1.0):
            lx, ly = x + side * 1.0 * math.cos(a), y + side * 1.0 * math.sin(a)
            ld = bpy.data.lights.new('lamp', 'POINT')
            ld.energy = 120
            ld.color = (1.0, 0.64, 0.32)
            ld.shadow_soft_size = 0.55          # the lamp's glass globe, so light and shadows fall off softly
            lo = bpy.data.objects.new('lamp', ld)
            sc.collection.objects.link(lo)
            lo.location = (lx, ly, z + 3.45)
            n += 1
    # warm glowing glass, wet glossy paving
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        b = m.node_tree.nodes.get('Principled BSDF') or next((nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
        if b is None:
            continue
        if 'Glass' in m.name:
            b.inputs['Emission Color'].default_value = (1.0, 0.55, 0.2, 1)
            b.inputs['Emission Strength'].default_value = 6.0
        if 'Floor' in m.name or m.name.startswith('show_Floor'):
            b.inputs['Roughness'].default_value = 0.04
        elif any(k in m.name for k in ('_Wall', '_Trim', '_Column')):
            b.inputs['Roughness'].default_value = 0.42      # satin walls: lamp glints spread into soft glows
            b.inputs['Coat Roughness'].default_value = 0.45
    print('dusk: %d lamp lights' % n, flush=True)
