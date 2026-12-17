"""Gehenna model town: a showcase layout built only from the Gehenna castle kit and the Gehenna city kit FBX files.
Nothing here changes either kit. Every piece is placed as a separate object (linked duplicate of the kit mesh).

Run:  python town.py <castle fbx dir> <city fbx dir> <out dir> [hero|street|all]
Writes <out dir>/gehenna_town_layout.json (piece, kit, fbx, transform in Blender metres and in Unreal cm) and the renders.
Blender -> Unreal: X stays, Y flips (UE Y = -Blender Y), Z stays, cm = m * 100, yaw_UE = -rot_z_Blender (FBX imported
with the kit's settings: forward -Y, up Z)."""
import sys, os, glob, json, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import bpy
import glib
glib.MATS.setdefault('plaster', ('M_Gehenna_Plaster', (0.2, 0.15, 0.1), (0.5, 0.4, 0.28), 9.0, 0.85, 0.35, 0.0))
glib.MATS.setdefault('foliage', ('M_Gehenna_Foliage', (0.01, 0.03, 0.008), (0.05, 0.14, 0.03), 14.0, 0.7, 0.4, 0.0))
from gmats import mk_material
from gprev import setup, light, cam, ground
from preview import world_dusk

SRC = {}          # piece name -> (object, kit, fbx path)
LAYOUT = []
R = random.Random(7)


def load(castle_dir, city_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = {}
    for key, spec in glib.MATS.items():
        mats[spec[0]] = mk_material(key)
    src = bpy.data.collections.new('kit_sources'); bpy.context.scene.collection.children.link(src)
    for kit, d in (('castle', castle_dir), ('city', city_dir)):
        for f in sorted(glob.glob(os.path.join(d, '*', '*.fbx'))):
            before = set(bpy.data.objects)
            bpy.ops.import_scene.fbx(filepath=f)
            for o in set(bpy.data.objects) - before:
                if o.type != 'MESH' or o.name.startswith('UCX'):
                    bpy.data.objects.remove(o); continue
                for i, m in enumerate(o.data.materials):
                    base = m.name.split('.')[0] if m else ''
                    if base in mats:
                        o.data.materials[i] = mats[base]
                for c in o.users_collection:
                    c.objects.unlink(o)
                src.objects.link(o)
                o.hide_render = True; o.hide_viewport = True
                nm = o.name.split('.')[0]
                SRC[nm] = (o, kit, os.path.relpath(f, d))
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    town = bpy.data.collections.new('gehenna_town'); bpy.context.scene.collection.children.link(town)
    return town


TOWN = None


XF = None        # optional (ox, oy, rot): places a whole group (e.g. the castle) turned and moved


def put(name, x, y, z=0.0, rot=0.0):
    if XF:
        ox, oy, xr = XF
        c, s = math.cos(math.radians(xr)), math.sin(math.radians(xr))
        x, y, rot = ox + c * x - s * y, oy + s * x + c * y, rot + xr
    o, kit, rel = SRC[name]
    n = o.copy()
    n.hide_render = False; n.hide_viewport = False
    n.location = (x, y, z); n.rotation_euler = (0, 0, math.radians(rot))
    TOWN.objects.link(n)
    LAYOUT.append({'piece': name, 'kit': kit, 'fbx': rel, 'loc_m': [round(x, 3), round(y, 3), round(z, 3)], 'rot_z_deg': rot % 360,
                   'ue_loc_cm': [round(x * 100, 1), round(-y * 100, 1), round(z * 100, 1)], 'ue_yaw_deg': (-rot) % 360})
    return n


def tf(ox, oy, rot):
    """Local -> world for a group placed at (ox, oy) turned rot degrees."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return lambda x, y: (ox + c * x - s * y, oy + s * x + c * y)


# ------------------------------------------------------------------ castle
def castle(cx, cy, hall=True):
    """Square ward 32 x 32 m: four corner towers with spires, curtain walls with battlement walks, gatehouse on the south,
    great hall with fish-scale roof and stair turret, wall stairs up to the walks."""
    H = 16
    tops = ['SM_Geh_Roof_Spire_Square_6m', 'SM_Geh_Roof_Pyramid_8m', 'SM_Geh_Roof_Spire_Square_6m', 'SM_Geh_Roof_Pyramid_8m']
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        x, y = cx + sx * H, cy + sy * H
        put('SM_Geh_Tower_Shaft_Door_5m' if sy < 0 else 'SM_Geh_Tower_Shaft_Plain_5m', x, y, 0, 180 if sy < 0 else 0)
        put('SM_Geh_Tower_Shaft_Window_5m', x, y, 5)
        put('SM_Geh_Tower_Belfry_5m', x, y, 10)
        put('SM_Geh_Tower_Crown_Square_2m', x, y, 15)
        put(tops[k], x, y, 16.6 if 'Spire' in tops[k] else 16.6)
    # south wall with the gate (weather side -y faces out)
    put('SM_Geh_Gate_Arch_6m', cx, cy - H, 0)
    put('SM_Geh_Parapet_Pierced_4m', cx - 1, cy - H, 5); put('SM_Geh_Parapet_Pierced_4m', cx + 1, cy - H, 5)
    for x in (-13, -9, -5, 5, 9, 13):
        put('SM_Geh_Wall_4m', cx + x, cy - H, 0)
        put('SM_Geh_WallWalk_Battlement_4m', cx + x, cy - H, 5)
    for x in (-12, -8, -4, 0, 4, 8, 12):
        put('SM_Geh_Wall_4m', cx + x, cy + H, 0, 180); put('SM_Geh_WallWalk_Battlement_4m', cx + x, cy + H, 5, 180)
        put('SM_Geh_Wall_4m', cx - H, cy + x, 0, -90); put('SM_Geh_WallWalk_Battlement_4m', cx - H, cy + x, 5, -90)
        put('SM_Geh_Wall_4m', cx + H, cy + x, 0, 90); put('SM_Geh_WallWalk_Battlement_4m', cx + H, cy + x, 5, 90)
    # wall stairs on the inner face of the south wall, both sides of the gate
    put('SM_Geh_Stairs_WallWalk_5m', cx - 13.0, cy - H, 0)
    put('SM_Geh_Stairs_WallWalk_5m', cx + H, cy - 12.6, 0, 90)
    if hall:
        # great hall 16 x 8 m, two storeys, front at y = cy + 4
        fy, by = cy + 4, cy + 12
        for i, x in enumerate((-6, -2, 2, 6)):
            put(['SM_Geh_Wall_Window_4m', 'SM_Geh_Wall_Window_4m', 'SM_Geh_Wall_Portal_4m', 'SM_Geh_Wall_Window_4m'][i], cx + x, fy, 0)
            put(['SM_Geh_Wall_Window_Great_4m', 'SM_Geh_Wall_Arcade_Blind_4m', 'SM_Geh_Wall_Window_Great_4m', 'SM_Geh_Wall_Window_Great_4m'][i], cx + x, fy, 5)
            put('SM_Geh_Wall_Window_4m', cx + x, by, 0, 180); put('SM_Geh_Wall_Window_Great_4m', cx + x, by, 5, 180)
        for y in (2, 6):
            for z in (0, 5):
                put('SM_Geh_Wall_4m', cx - 8, fy + y, z, -90); put('SM_Geh_Wall_4m', cx + 8, fy + y, z, 90)
        for x in (-8, 8):
            for yy in (fy, by):
                put('SM_Geh_Pier_Corner_5m', cx + x, yy, 0); put('SM_Geh_Pier_Corner_5m', cx + x, yy, 5)
                put('SM_Geh_Pinnacle_Great_5m', cx + x, yy, 10)
        for x in (-4, 0):
            put('SM_Geh_Buttress_Pier_5m', cx + x, fy, 0)
            put('SM_Geh_Pinnacle_Small_3m', cx + x, fy - 1.25, 5.0)
            put('SM_Geh_Gargoyle_Spout_Demon', cx + x, fy, 7.3)
        put('SM_Geh_Roof_Gable_End_4m', cx - 6, fy + 4, 10, 180)
        put('SM_Geh_Roof_Gable_4m', cx - 2, fy + 4, 10); put('SM_Geh_Roof_Gable_4m', cx + 2, fy + 4, 10)
        put('SM_Geh_Roof_Gable_End_4m', cx + 6, fy + 4, 10)
        # stair turret at the hall's front-east corner
        put('SM_Geh_StairTurret_Square_5m', cx + 10.4, fy - 0.6, 0, 180)
        put('SM_Geh_StairTurret_Square_Upper_5m', cx + 10.4, fy - 0.6, 5, 180)
        put('SM_Geh_StairTurret_Spire_4m', cx + 10.4, fy - 0.6, 10)
    # courtyard paving (city setts) inside the ward
    for x in range(-12, 13, 4):
        for y in range(-12, 4, 4):
            put('SM_GehC_Street_Paving_4x4', cx + x, cy + y, 0)


# ------------------------------------------------------------------ houses
GROUND = ['SM_GehC_Wall_Shopfront_4m', 'SM_GehC_Wall_Portal_4m', 'SM_GehC_Wall_Cottage_Door_4m', 'SM_GehC_Wall_Window_Twin_4m',
          'SM_GehC_Wall_Shopfront_4m', 'SM_GehC_Wall_Cottage_Window_4m']
UPPER_M = ['SM_GehC_Wall_Window_Twin_4m', 'SM_GehC_Wall_Window_Tall_4m', 'SM_GehC_Wall_Oriel_4m', 'SM_GehC_Wall_Balcony_4m']
UPPER_T = ['SM_GehC_Wall_Timber_Window_4m', 'SM_GehC_Wall_Timber_Window_Twin_4m', 'SM_GehC_Wall_Timber_Plain_4m']


def house(T, rot, lx, storeys, style, end_l=False, end_r=False, roof='front'):
    """One 4 m-wide, 8 m-deep house in a row. T: local->world, rot: row turn. Facade on local y = 0 (street at -y)."""
    def P(name, x, y, z, r=0):
        wx, wy = T(lx + x, y)
        put(name, wx, wy, z, rot + r)
    g = R.choice(GROUND)
    P(g, 0, 0, 0)
    if g == 'SM_GehC_Wall_Shopfront_4m' and R.random() < 0.7:
        P('SM_GehC_Awning_Shop_4m', 0, 0, 0)
    for s in range(1, storeys):
        up = R.choice(UPPER_T) if style == 'homey' else R.choice(UPPER_M)
        P(up, 0, 0, 4 * s)
        if style == 'homey' and R.random() < 0.6:
            P('SM_GehC_Flower_Box_2m', 0, -0.32, 4 * s + 1.0)
    H = 4 * storeys
    # back and end walls
    for s in range(storeys):
        P('SM_GehC_Wall_Plain_4m' if style != 'homey' or s == 0 else 'SM_GehC_Wall_Timber_Plain_4m', 0, 8, 4 * s, 180)
        for y in (2, 6):
            if end_l:
                P('SM_GehC_Wall_Plain_4m' if style != 'homey' or s == 0 else 'SM_GehC_Wall_Timber_Window_4m', -2, y, 4 * s, -90)
            if end_r:
                P('SM_GehC_Wall_Plain_4m' if style != 'homey' or s == 0 else 'SM_GehC_Wall_Timber_Window_4m', 2, y, 4 * s, 90)
    if roof == 'front':
        f = 'SM_GehC_Roof_Gable_Front_Timber_4m' if style == 'homey' else R.choice(['SM_GehC_Roof_Gable_Front_4m', 'SM_GehC_Roof_Gable_Front_Stepped_4m'])
        P(f, 0, 0, H)
        P('SM_GehC_Roof_Gable_Run_4m', 0, 6, H, 90)
        if R.random() < 0.6:
            P('SM_GehC_Chimney_Stack', 1.3, 6.5, H + 2.4)
    else:
        P('SM_GehC_Roof_Gable_Wide_4m', 0, 4, H)
        if R.random() < 0.7:
            P('SM_GehC_Dormer_Gable', 0, 1.2, H + 1.6)
        if R.random() < 0.5:
            P('SM_GehC_Chimney_Twin', 0, 4.0, H + 4.4)
    return H


def row(ox, oy, rot, n, seed, storeys=None):
    """A block of n houses along local +x from local x = 0; facades on local y = 0. One height per block so no side
    wall is left open; end walls on both ends."""
    T = tf(ox, oy, rot)
    rr = random.Random(seed)
    st = storeys or rr.choice([2, 3, 3, 4])
    style = rr.choice(['marble', 'homey', 'marble', 'homey'])
    for i in range(n):
        roof = 'wide' if rr.random() < 0.3 else 'front'
        house(T, rot, 4 * i + 2, st, style, end_l=(i == 0), end_r=(i == n - 1), roof=roof)


def centre(y):
    """Main street centre line: wanders from the town gate (0, -46) to the castle gate (0, 24)."""
    t = (y + 46.0) / 70.0
    return 6.0 * math.sin(t * math.pi * 1.0) * (1 - 0.35 * t) - 2.0 * math.sin(t * math.pi * 3.0) * t


def heading(y):
    dx = (centre(y + 0.5) - centre(y - 0.5))
    return math.degrees(math.atan2(1.0, dx))      # angle of the street direction (+y) from the +x axis


def side_blocks(side, y0, y1, seed):
    """Blocks of 1-4 houses down one side of the street between y0 and y1 (side -1 west, +1 east), with lanes and
    setbacks between them and each block turned a few degrees off the street."""
    rr = random.Random(seed)
    y = y0 + rr.uniform(0.5, 2.5)
    while True:
        n = rr.choice([1, 2, 2, 3, 3, 4])
        if y + 4 * n > y1:
            n = int((y1 - y) // 4)
            if n < 1:
                break
        phi = heading(y + 2 * n)
        jit = rr.uniform(-9, 9)
        sb = 4.0 + rr.uniform(0.0, 1.8)
        c = centre(y + (0 if side < 0 else 4 * n))
        ph = math.radians(phi)
        if side < 0:     # local +x runs north, body to the west
            ox, oy = c - math.sin(ph) * sb, (y) + math.cos(ph) * sb * 0
            ox = c - sb
            rot = phi + jit
            row(ox, y, rot, n, rr.randint(0, 9999))
        else:            # local +x runs south from the block's north end, body to the east
            ox = c + sb
            rot = phi + 180 + jit
            row(ox, y + 4 * n, rot, n, rr.randint(0, 9999))
        y += 4 * n + rr.choice([0.6, 1.5, 2.5, 3.5, 5.0])


def paved_street(y0, y1):
    y = y0
    while y < y1:
        phi = heading(y + 2)
        c = centre(y + 2)
        for k in (-2, 2):
            r = math.radians(phi - 90)
            put('SM_GehC_Street_Paving_4x4', c + k * math.cos(r), y + 2 + k * math.sin(r), 0, phi - 90)
        y += 4


def street(x0, x1, y0, y1, kind='SM_GehC_Street_Paving_4x4'):
    for x in range(x0, x1 + 1, 4):
        for y in range(y0, y1 + 1, 4):
            put(kind, x, y, 0)


def chapel(fx, fy, rot):
    """Chapel: facade at (fx, fy) facing local -y, nave of 3 bays going local +y."""
    T = tf(fx, fy, rot)
    def P(name, x, y, z, r=0):
        wx, wy = T(x, y); put(name, wx, wy, z, rot + r)
    P('SM_GehC_Chapel_Facade_8m', 0, 0, 0)
    for b in range(3):
        y = 2 + 4 * b
        P('SM_GehC_Chapel_Bay_4m', -4, y, 0, -90); P('SM_GehC_Chapel_Bay_4m', 4, y, 0, 90)
        P('SM_GehC_Chapel_Buttress_8m', -4, y + 2, 0, -90); P('SM_GehC_Chapel_Buttress_8m', 4, y + 2, 0, 90)
        P('SM_GehC_Chapel_Roof_Run_4m', 0, y, 7.5, 90)
    P('SM_GehC_Wall_Plain_4m', -2, 12, 0, 180); P('SM_GehC_Wall_Plain_4m', 2, 12, 0, 180)
    P('SM_GehC_Wall_Plain_4m', -2, 12, 4, 180); P('SM_GehC_Wall_Plain_4m', 2, 12, 4, 180)


def tower(x, y, top, door=False):
    put('SM_Geh_Tower_Shaft_Door_5m' if door else 'SM_Geh_Tower_Shaft_Plain_5m', x, y, 0)
    put('SM_Geh_Tower_Shaft_Window_5m', x, y, 5)
    put('SM_Geh_Tower_Crown_Square_2m', x, y, 10)
    put(top, x, y, 11.6)


def wall_run(pts, rot):
    for (x, y) in pts:
        put('SM_Geh_Wall_4m', x, y, 0, rot)
        put('SM_Geh_WallWalk_Battlement_4m', x, y, 5, rot)


def town_wall():
    """Town wall (castle kit pieces): x -24..24, y -46..24, joins the castle's south towers; south gate on the main street."""
    for sx in (-1, 1):
        tower(sx * 24, -46, 'SM_Geh_Roof_Pyramid_8m')
        tower(sx * 24, 24, 'SM_Geh_Spire_Needle_4m')
        tower(sx * 24, -10, 'SM_Geh_Roof_Spire_Square_6m')
        wall_run([(sx * 24, y) for y in range(-42, 21, 4) if abs(y + 10) > 3], 90 * sx)
        wall_run([(sx * x, -46) for x in (5, 9, 13, 17, 21)], 0)
        put('SM_Geh_Wall_4m', sx * 20, 24, 0, 180); put('SM_Geh_WallWalk_Battlement_4m', sx * 20, 24, 5, 180)
    put('SM_Geh_Gate_Arch_6m', 0, -46, 0)
    put('SM_Geh_Parapet_Pierced_4m', -1, -46, 5); put('SM_Geh_Parapet_Pierced_4m', 1, -46, 5)
    for sx in (-1, 1):
        put('SM_Geh_Buttress_Pier_5m', sx * 3.6, -46, 0)
        put('SM_Geh_Pinnacle_Small_3m', sx * 3.6, -47.25, 5.0)


def fill_block(x0, y0, x1, y1, z1):
    """Showcase-only earth fill behind terrace arcades (not a kit piece; in Unreal use landscape or a BSP/cube)."""
    me = bpy.data.meshes.new('fill')
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = 0.0 if v.co.z < 0 else z1
    bm.to_mesh(me); bm.free()
    me.materials.append(bpy.data.materials['M_Gehenna_Trim'])
    o = bpy.data.objects.new('terrain_fill', me); TOWN.objects.link(o)
    LAYOUT.append({'piece': 'TERRAIN_FILL_BOX', 'kit': 'showcase', 'min_m': [x0, y0, 0.0], 'max_m': [x1, y1, z1],
                   'ue_min_cm': [x0 * 100, -y1 * 100, 0.0], 'ue_max_cm': [x1 * 100, -y0 * 100, z1 * 100]})


def terrace_quarter(sx):
    """Raised garden quarter outside the town wall (city kit skyline pieces): 12 x 12 m on terrace arcades (top z = 6),
    a tall gothic needle tower on it, reached from the town wall's middle tower by a two-span viaduct (deck z = 7.4)."""
    cx, cy, Z = sx * 50, -10, 6.0
    for k in (-4, 0, 4):
        put('SM_GehC_Terrace_Arcade_4m', cx + k, cy - 6, 0, 0)
        put('SM_GehC_Terrace_Arcade_4m', cx + k, cy + 6, 0, 180)
        put('SM_GehC_Terrace_Arcade_4m', cx + sx * 6, cy + k, 0, 90 * sx)
        if k != 0:
            put('SM_GehC_Terrace_Arcade_4m', cx - sx * 6, cy + k, 0, -90 * sx)
    fill_block(cx - 4.6, cy - 4.6, cx + 4.6, cy + 4.6, Z)
    for i in (-4, 0, 4):
        for j in (-4, 0, 4):
            put('SM_GehC_Street_Plaza_Inlay_4x4', cx + i, cy + j, Z)
    # needle tower 4 x 4 on the platform
    tx, ty = cx + sx * 1.0, cy + 1.0
    put('SM_GehC_Wall_Gothic_Tall_4m', tx, ty - 2, Z, 0); put('SM_GehC_Wall_Gothic_Tall_4m', tx, ty + 2, Z, 180)
    put('SM_GehC_Wall_Gothic_Tall_4m', tx + 2, ty, Z, 90); put('SM_GehC_Wall_Gothic_Tall_4m', tx - 2, ty, Z, -90)
    for ax in (-2, 2):
        for ay in (-2, 2):
            put('SM_GehC_Corner_Pier_4m', tx + ax, ty + ay, Z); put('SM_GehC_Corner_Pier_4m', tx + ax, ty + ay, Z + 4)
            put('SM_GehC_Pinnacle_Small_3m', tx + ax, ty + ay, Z + 8)
    put('SM_GehC_Spire_Needle_4m', tx, ty, Z + 8)
    for (hx, hy, r) in ((-3, -4.6, 0), (3, -4.6, 0)):
        put('SM_GehC_Hedge_Clipped_4m', cx + hx, cy + hy, Z, r)
    put('SM_GehC_Lamp_Post_Iron', cx - sx * 3.5, cy + 3.5, Z)
    # viaduct from the town wall tower to the platform
    put('SM_GehC_Viaduct_Span_8m', sx * 32, cy, 0); put('SM_GehC_Viaduct_Span_8m', sx * 40, cy, 0)


def build():
    # castle on the north, its gate at (0, 24)
    castle(0, 40)
    town_wall()
    terrace_quarter(-1)
    # main street wanders from the town gate up to the castle gate
    paved_street(-46, 24)
    # house blocks: west side breaks for the chapel square, east side breaks for an open fountain square
    side_blocks(-1, -44, -17, 21); side_blocks(-1, -2, 21, 22)
    side_blocks(1, -44, -24, 23); side_blocks(1, -9, 21, 24)
    # chapel square (west), set at an angle off the street
    chapel(-10.0, -10.5, 90 + 11)
    for (x, y) in ((-5.5, -15.0), (-4.5, -5.5)):
        put('SM_GehC_Lamp_Post_Iron', x, y, 0, 100)
    put('SM_GehC_Bench_Stone', -5.0, -10.0, 0, 101)
    for i, (x, y) in enumerate(((-8.0, -16.0), (-7.0, -4.0))):
        put('SM_GehC_Planter_Pot', x, y, 0)
    # open fountain square (east): offset from the street, hedges, market, well, one tall block behind it
    fx, fy = centre(-16) + 8.0, -16.0
    for i in range(-1, 2):
        for j in range(-2, 2):
            put('SM_GehC_Street_Plaza_Inlay_4x4', fx + 4 * i * math.cos(math.radians(7)) - 4 * j * math.sin(math.radians(7)),
                fy + 4 * i * math.sin(math.radians(7)) + 4 * j * math.cos(math.radians(7)), -0.005, 7)
    put('SM_GehC_Fountain_Plaza', fx, fy, 0, 7)
    for (dx, dy, r) in ((-6.5, 5.5, 187), (2.0, 6.0, 172), (-7.0, -7.5, 4)):
        put('SM_GehC_Market_Stall_Roofed', fx + dx, fy + dy, 0, r)
    put('SM_GehC_Well_Roofed', fx + 4.5, fy - 6.0, 0, 20)
    for (dx, dy, r) in ((-3.0, -9.5, 7), (1.6, -9.0, 7), (7.6, -0.5, 97), (7.4, 4.2, 97)):
        put('SM_GehC_Hedge_Clipped_4m', fx + dx, fy + dy, 0, r)
    for (dx, dy) in ((-4.2, 3.8), (5.2, -3.6), (6.0, 6.5)):
        put('SM_GehC_Lamp_Post_Iron', fx + dx, fy + dy, 0, R.uniform(0, 360))
    put('SM_GehC_Bench_Stone', fx + 3.4, fy + 1.0, 0, 97); put('SM_GehC_Bench_Stone', fx - 3.6, fy - 1.4, 0, -83)
    # street furniture along the wandering street, irregular
    rr = random.Random(5)
    y = -40.0
    while y < 20:
        side = rr.choice([-1, 1])
        put('SM_GehC_Lamp_Post_Iron', centre(y) + side * 3.3, y, 0, 90 if side < 0 else -90)
        if rr.random() < 0.5:
            put(rr.choice(['SM_GehC_Barrel_Iron_Bound', 'SM_GehC_Crates_Stack', 'SM_GehC_Planter_Pot']), centre(y + 2) - side * 3.2, y + 2, 0, rr.uniform(0, 360))
        y += rr.uniform(6.5, 11.0)
    for (x, y) in ((-1.6, 23.0), (1.6, 23.0)):
        put('SM_GehC_Bollard_Carved', x, y, 0)


def shoot(out, which):
    scn = bpy.context.scene
    q = os.environ.get('QUICK')
    setup(scn, 1200 if q else 2400, 750 if q else 1500, 12 if q else 40)
    world_dusk(scn)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.08
    g = ground(-0.02, (0.03, 0.028, 0.03), size=600)
    light('SUN', (0, 0, 60), 2.2, (1.0, 0.97, 0.94), rot=(55, 0, 150), size=0.03)
    light('SUN', (0, 0, 60), 0.5, (0.5, 0.58, 0.9), rot=(65, 0, 20), size=0.2)
    if which in ('hero', 'all'):
        c = cam((52, -112, 92), (-1, -4, 2), 36)
        scn.render.filepath = os.path.join(out, 'gehenna_town_hero.png')
        bpy.ops.render.render(write_still=True)
    if which in ('street', 'all'):
        c = cam((centre(-38) + 0.6, -38, 1.7), (centre(-8) - 1.0, -8, 6.0), 24)
        scn.render.filepath = os.path.join(out, 'gehenna_town_street.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    out = a[2]; os.makedirs(out, exist_ok=True)
    TOWN = load(a[0], a[1])
    build()
    json.dump({'name': 'Gehenna model town', 'units': 'Blender metres; ue_* in Unreal cm/yaw', 'pieces': LAYOUT},
              open(os.path.join(out, 'gehenna_town_layout.json'), 'w'), indent=1)
    print('placed', len(LAYOUT), 'pieces')
    if len(a) > 3 and a[3] != 'none':
        shoot(out, a[3])
