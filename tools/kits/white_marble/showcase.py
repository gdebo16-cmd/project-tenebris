"""Model town showcase for the radiant white marble / Olympus style: the citadel, palace and tholos from this kit and the Olympus city
set (houses, agora, stoa, fountains, statues, gate) laid out as one town from the exported FBX files. Kit files are not changed.

    python showcase.py <out dir> [hero street agora]     # renders + <out dir>/olympus_town_layout.json

Every placement goes through put(), which also writes the layout file (piece name, FBX path, Blender transform, Unreal transform),
so the same town can be rebuilt as an Unreal level later.
"""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import studio
from lib import get_mat, MATS

WM = os.environ.get('WM_FBX', '/mnt/project-files/white-marble/fbx')
OC = os.environ.get('OC_FBX', '/mnt/project-files/olympus-city/fbx')
pi = math.pi

INDEX = {}
for root in (WM, OC):
    for g in sorted(os.listdir(root)):
        d = os.path.join(root, g)
        if os.path.isdir(d):
            for f in os.listdir(d):
                if f.endswith('.fbx'):
                    INDEX[f[:-4]] = os.path.join(d, f)

LAYOUT = []


def put(name, x, y, z=0.0, rz=0.0):
    """rz in degrees, anticlockwise seen from above (Blender)."""
    name = name if name.startswith('SM_') else ('SM_OC_' + name[3:] if name.startswith('OC_') else 'SM_WM_' + name)
    assert name in INDEX, name
    LAYOUT.append((name, float(x), float(y), float(z), float(rz)))


# =========================================================== the town
def citadel():
    W = 'Citadel_Wall_8m'
    # front (south) wall at y = 40, outside to -y; gatehouse in the middle
    for x in (-32, -24, -8, 8, 16, 24, 32):
        put(W, x, 40)
    put('Citadel_Wall_Postern_8m', -16, 40)
    put('Citadel_Tower_Gatehouse_10m', 0, 40)
    put('Citadel_Tower_Chamber_6m', 0, 40, 10)
    put('Citadel_Tower_Top_Pavilion', 0, 40, 16)
    # corner towers
    for (x, y, r, top) in ((-40, 40, 0, 'Citadel_Tower_Top_Pavilion'), (40, 40, 0, 'Citadel_Tower_Top_Pavilion'),
                           (-40, 104, 180, 'Citadel_Tower_Roof_Gable'), (40, 104, 180, 'Citadel_Tower_Roof_Gable')):
        put('Citadel_Tower_Base_10m', x, y, 0, r)
        put('Citadel_Tower_Chamber_6m', x, y, 10, r)
        put(top, x, y, 16, r)
    # west wall (outside -x): a stair up the inside, then plain walls
    put('Citadel_Wall_Stair_16m', -40, 52, 0, -90)
    for y in (64, 72, 80, 88, 96):
        put(W, -40, y, 0, -90)
    # east wall (outside +x) with a stair tower in the middle
    for y in (48, 56, 64, 80, 88, 96):
        put(W, 40, y, 0, 90)
    put('Citadel_Tower_Stair_10m', 40, 72, 0, 90)
    put('Citadel_Tower_Chamber_6m', 40, 72, 10, 90)
    put('Citadel_Tower_Top_Battlement', 40, 72, 16, 90)
    # back (north) wall, outside +y
    for x in range(-32, 33, 8):
        put(W, x, 104, 0, 180)
    for x in (-28, -12, 12, 28):
        put('Citadel_Banner_Gold', x, 40.6, 10)


def palace():
    Y0, Y1 = 62.0, 78.0
    Ym = (Y0 + Y1) / 2
    for x, n in ((-16, 'Palace_Wall_Balcony_8m'), (-8, 'Palace_Wall_Loggia_8m'), (0, 'Palace_Wall_Door_8m'), (8, 'Palace_Wall_Loggia_8m'), (16, 'Palace_Wall_Balcony_8m')):
        put(n, x, Y0)
        put('Palace_Cornice_8m', x, Y0, 12)
        put('Palace_Wall_8m', x, Y1, 0, 180)
        put('Palace_Cornice_8m', x, Y1, 12, 180)
    for (x, y, r) in ((-24, Y0, 0), (24, Y0, 90), (24, Y1, 180), (-24, Y1, -90)):
        put('Palace_Corner_Out', x, y, 0, r)
        put('Palace_Cornice_Corner', x, y, 12, r)
    for sx in (-1, 1):
        put('Palace_Wall_Loggia_8m', sx * 24, Ym, 0, sx * 90)
        put('Palace_Cornice_8m', sx * 24, Ym, 12, sx * 90)
        put('Palace_Pediment_16m', sx * 24.3, Ym, 13.8, sx * 90)
    for x in (-20, -12, -4, 4, 12, 20):
        put('Palace_Roof_Tiled_8m', x, Ym, 13.8)
    put('Palace_Propylon_16m', 0, Y0 - 0.6)
    # forecourt between the gate and the palace
    for x in (-8, 0, 8):
        for y in (48, 56):
            put('OC_Paving_Sun_8x8' if (x, y) == (0, 48) else 'OC_Paving_Agora_8x8', x, y)
    put('OC_Statue_Athena_Plinth', -14, 52)
    put('OC_Statue_Orator_Plinth', 14, 52)
    for sx in (-1, 1):
        put('OC_Brazier_Stone_Pedestal', sx * 6, 45)
        for y in (46, 54):
            put('OC_Cypress_Tall_6m', sx * 22, y)
            put('OC_Cypress_Tall_6m', sx * 30, y)
    # sacred corner and garden behind the palace
    put('Olympus_Tholos', -24, 91)
    put('OC_Fountain_Basin_8m', 24, 91)
    for x in (16, 32):
        put('OC_Hedge_Box_4m', x, 86)
        put('OC_Hedge_Box_4m', x, 96)


def house_row(X, ys, face, ground, upper, porch=(), balcony=(), shop_terrace=False):
    """A row of two-storey city houses on the line x = X, fronts facing +x (face=1) or -x (face=-1); bays centred at ys."""
    r = 90 if face > 0 else -90
    for i, y in enumerate(ys):
        put('OC_' + ground[i % len(ground)], X, y, 0, r)
        put('OC_' + upper[i % len(upper)], X, y, 5, r)
        if shop_terrace:
            put('OC_Roof_Terrace_8x8m', X - face * 4, y, 10, r)
        else:
            put('OC_Roof_Gable_8x8m', X - face * 4, y, 10, r)
        if i in porch:
            put('OC_Porch_Prostyle_8m', X + face * 0.3, y, 0, r)
        if i in balcony:
            put('OC_Balcony_8m', X + face * 0.3, y, 5, r)
    for y in (min(ys) - 4, max(ys) + 4):
        put('OC_Corner_Pier_5m', X, y, 0, r)
        put('OC_Corner_Pier_5m', X, y, 5, r)


def city():
    # the avenue from the citadel gate down to the agora, 24 m between house fronts
    put('OC_Paving_Street_8x8', 0, 36)
    for x in (-8, 0, 8):
        for y in (28, 20, 12, 4):
            put('OC_Paving_Street_8x8', x, y)
    ys = (28, 20, 12, 4)
    house_row(-12, ys, 1, ['Wall_Shopfront_8m', 'Wall_Door_8m', 'Wall_Window_8m', 'Wall_Door_8m'],
              ['Wall_Upper_Window_8m', 'Wall_Wide_Window_8m', 'Wall_Upper_Window_8m', 'Wall_Upper_Window_8m'], porch=(1,), balcony=(2,))
    house_row(12, ys, -1, ['Wall_Door_8m', 'Wall_Window_8m', 'Wall_Shopfront_8m', 'Wall_Relief_8m'],
              ['Wall_Upper_Window_8m', 'Wall_Upper_Window_8m', 'Wall_Wide_Window_8m', 'Wall_Upper_Window_8m'], porch=(0,), balcony=(3,))
    for sx in (-1, 1):
        for y in (30, 22, 14, 6):
            put('OC_Lamp_Post_Bronze', sx * 9.5, y)
    # the agora
    for x in range(-24, 25, 8):
        for y in (-4, -12, -20, -28):
            put('OC_Paving_Sun_8x8' if (x, y) == (0, -20) else 'OC_Paving_Agora_8x8', x, y)
    put('OC_Fountain_Basin_8m', 0, -20)
    # stoa with shops along the east side, facing the agora (-x)
    for y in (-4, -12, -20, -28):
        put('OC_Wall_Shopfront_8m' if y != -12 else 'OC_Wall_Door_8m', 34, y, 0, -90)
        put('OC_Wall_Upper_Window_8m', 34, y, 5, -90)
        put('OC_Stoa_Bay_8m', 28, y, 0, -90)
        put('OC_Stoa_Roof_8m', 27.3, y, 6.84, -90)
        put('OC_Roof_Gable_8x8m', 38, y, 10, -90)
    # shops with roof terraces along the west side
    house_row(-32, (-4, -12, -20, -28), 1, ['Wall_Shopfront_8m', 'Wall_Shopfront_8m', 'Wall_Door_8m', 'Wall_Shopfront_8m'],
              ['Wall_Upper_Window_8m', 'Wall_Wide_Window_8m'], shop_terrace=True)
    put('OC_Market_Stall_4m', -22, -8, 0, 90)
    put('OC_Market_Stall_4m', -22, -16, 0, 90)
    put('OC_Market_Stall_4m', -22, -24, 0, 90)
    put('OC_Statue_Athena_Plinth', -10, -30)
    put('OC_Statue_Orator_Plinth', 10, -30)
    put('OC_Bench_Exedra_Curved', 0, -30.5)
    put('OC_Fountain_Nymphaeum_8m', -24, -32.5)
    put('OC_Altar_Horned', 16, -10)
    for (x, y) in ((-26, -2), (26, -2), (-26, -30), (26, -30)):
        put('OC_Lamp_Post_Bronze', x, y)
    for x in (-14, 14):
        put('OC_Planter_Urn_Olive', x, -2)
    # the city gate on the south side
    for x in (-8, 0, 8):
        put('OC_Paving_Street_8x8', x, -36)
    put('OC_Gate_Propylaea_16m', 0, -40)
    for x in (-20, -14, 14, 20):
        put('OC_Cypress_Tall_6m', x, -38)
    put('OC_Planter_Trough_4m', -26, -38)
    put('OC_Planter_Trough_4m', 26, -38)


citadel()
palace()
city()


# =========================================================== write the layout
def write_layout(path):
    out = []
    for name, x, y, z, r in LAYOUT:
        src = INDEX[name]
        rel = os.path.relpath(src, '/mnt/project-files')
        out.append(dict(mesh=name, fbx=rel, blender=dict(loc_m=[x, y, z], rot_z_deg=r),
                        unreal=dict(loc_cm=[round(x * 100, 1), round(-y * 100, 1), round(z * 100, 1)], yaw_deg=round(-r, 3))))
    doc = dict(name='Olympus model town (white marble castle + Olympus city)',
               note='Blender is Z-up, metres, rotation anticlockwise from above. Unreal: X = x*100, Y = -y*100, Z = z*100 (cm), Yaw = -rz '
                    '(standard FBX import with Convert Scene on). Every piece stays its own actor.',
               count=len(out), pieces=out)
    with open(path, 'w') as f:
        json.dump(doc, f, indent=1)


# =========================================================== build the scene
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
    me = None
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


if __name__ == '__main__':
    outdir = sys.argv[1]
    shots = sys.argv[2:] or ['hero', 'street', 'agora']
    os.makedirs(outdir, exist_ok=True)
    write_layout(os.path.join(outdir, 'olympus_town_layout.json'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    studio.setup((1920, 1080), int(os.environ.get('SAMPLES', 48)), sun=(-40, 0, 34), strength=4.6)
    g = studio.ground(1200, (0.4, 0.38, 0.33))
    g.location.z = -0.08          # the city paving sits a few cm proud of z = 0 at its joints; keep the ground plane under it
    for name, x, y, z, r in LAYOUT:
        me, sc = load(name)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (x, y, z)
        ob.rotation_euler = (0, 0, math.radians(r))
        ob.scale = sc
    print('placed', len(LAYOUT), 'pieces,', len(MESH), 'unique meshes', flush=True)
    cams = {'hero': ((-105, -112, 80), (2, 22, 2), 42), 'street': ((0, 0.5, 1.7), (0, 40, 8.5), 22),
            'agora': ((-20, -34, 3.2), (22, -6, 5), 24)}
    for s in shots:
        c = os.environ.get('CAM_' + s.upper())
        if c:
            p = c.split(';')
            cams[s] = (tuple(map(float, p[0].split(','))), tuple(map(float, p[1].split(','))), float(p[2]))
        loc, tgt, lens = cams[s]
        studio.camera(loc, tgt, lens)
        studio.render(os.path.join(outdir, 'olympus_town_%s.jpg' % s))
