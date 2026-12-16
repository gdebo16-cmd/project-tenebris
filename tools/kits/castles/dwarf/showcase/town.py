"""Dwarf model-town showcase: the harbour kit (46 pieces), the castle kit (exterior) and a cut-away great hall (interior kit), laid out as
separate, movable instances. Kit files are NOT changed. Writes layout.json (piece, set, x, y, z, yaw in Blender metres/degrees).
python town.py <fbx_root> <out_dir> [hero|street|both] [samples]
fbx_root holds: harbour/*.fbx (harbour_kit_fbx), castle/exterior/*.fbx, castle/interior/*.fbx."""
import bpy, sys, os, json, math, random
from math import radians, tan, sin, cos, pi
from mathutils import Vector, Matrix, noise
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ROOT, OUT = a[0], a[1]; WHICH = a[2] if len(a) > 2 else 'both'; SAMPLES = int(a[3]) if len(a) > 3 else 32
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
R = random.Random(5)

# ---------------- stand-in materials by slot name (same looks as the kits' preview materials) ----------------
def mat(name, base, rough=.8, metal=0., grain=None, bump=.3, scale=6., emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    if grain: mp.inputs['Scale'].default_value = grain
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = scale; n1.inputs['Detail'].default_value = 12; L.new(mp.outputs['Vector'], n1.inputs['Vector'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = scale * 5; L.new(mp.outputs['Vector'], n2.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*[c * .55 for c in base], 1); ramp.color_ramp.elements[1].color = (*[min(c * 1.5, 1) for c in base], 1)
    ramp.color_ramp.elements[0].position = .3; ramp.color_ramp.elements[1].position = .7; L.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    L.new(ramp.outputs['Color'], mul.inputs['A']); L.new(vc.outputs['Color'], mul.inputs['B']); L.new(mul.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    add = N.new('ShaderNodeMath'); L.new(n1.outputs['Fac'], add.inputs[0]); L.new(n2.outputs['Fac'], add.inputs[1]); L.new(add.outputs[0], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 2.2
    return m
MATS = {
    'M_Stone': mat('S_Stone', (.20, .20, .19), .85, bump=.9, scale=3.0), 'M_Wood_Dark_V': mat('S_WoodV', (.075, .055, .042), .72, grain=(6, 6, .25), bump=.35, scale=4),
    'M_Wood_Dark': mat('S_Wood', (.07, .052, .04), .7, grain=(1.2, 1.2, 1.2), bump=.3, scale=5), 'M_Wood_Door': mat('S_Door', (.12, .07, .04), .65, grain=(6, 6, .25), bump=.3, scale=4),
    'M_Shingle': mat('S_Shingle', (.075, .085, .105), .55, bump=.5, scale=9), 'M_Snow': mat('S_Snow', (.82, .86, .92), .6, bump=.15, scale=5),
    'M_Wood_Deck': mat('S_Deck', (.16, .145, .125), .78, grain=(1.5, 6, 1.5), bump=.4, scale=4), 'M_Rope': mat('S_Rope', (.42, .34, .22), .85, bump=.5, scale=40),
    'M_Iron': mat('S_Iron', (.04, .04, .045), .5, metal=.8, bump=.2), 'M_Glow': mat('S_Glow', (.9, .55, .25), .4, emit=(1.0, .55, .22)),
    'M_DwarfCastleInt_Stone': mat('S_IStone', (.19, .19, .185), .85, bump=.9, scale=3.0), 'M_DwarfCastleInt_Floor': mat('S_IFloor', (.13, .09, .06), .75, grain=(1.5, 6, 1.5), bump=.5, scale=4),
    'M_DwarfCastleInt_Timber': mat('S_ITimber', (.09, .055, .032), .65, grain=(1.2, 1.2, 1.2), bump=.4, scale=5), 'M_DwarfCastleInt_Metal': mat('S_IMetal', (.03, .03, .035), .45, metal=.85),
    'M_DwarfCastleInt_Fabric': mat('S_IFabric', (.45, .12, .09), .9, bump=.5, scale=40), 'M_DwarfCastleInt_Fur': mat('S_IFur', (.35, .26, .16), .95, bump=.8, scale=14),
    'M_DwarfCastleInt_Glow': mat('S_IGlow', (.9, .4, .1), .4, emit=(1.0, .5, .15)), 'M_DwarfCastleInt_Trim': mat('S_ITrim', (.5, .36, .14), .35, metal=.9),
    'M_DwarfCastleInt_Pottery': mat('S_IPot', (.2, .09, .05), .6),
}
def pick(slot):
    for k in sorted(MATS, key=len, reverse=True):
        if slot.startswith(k): return MATS[k]
    if 'Stone' in slot: return MATS['M_Stone']
    if 'Snow' in slot: return MATS['M_Snow']
    return MATS['M_Stone']

# ---------------- load pieces once, instance them ----------------
LIB = {}; LAYOUT = []
def load(setname, path, name):
    if name in LIB: return LIB[name]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, axis_forward='-Y', axis_up='Z')
    new = [o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if o.name.startswith('UCX_') or o.type != 'MESH':
            bpy.data.objects.remove(o)
    src = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
    for i, s in enumerate(src.material_slots): src.data.materials[i] = pick(s.material.name if s.material else '')
    src.hide_render = True; src.hide_viewport = True
    LIB[name] = (src, setname); return LIB[name]
FILES = {}
for sub, setname in (('harbour', 'harbour'), ('castle/exterior', 'castle'), ('castle/interior', 'interior')):
    d = os.path.join(ROOT, sub)
    for f in os.listdir(d):
        if f.endswith('.fbx'): FILES[f[:-4]] = (setname, os.path.join(d, f))
coll = bpy.data.collections.new('Town'); sc.collection.children.link(coll)
def put(name, x, y, z=0.0, rot=0.0):
    setname, path = FILES[name]; src, _ = load(setname, path, name)
    o = bpy.data.objects.new(name, src.data); coll.objects.link(o)
    o.location = (x, y, z); o.rotation_euler = (0, 0, radians(rot))
    for m in src.modifiers: o.modifiers.new(m.name, m.type)
    LAYOUT.append({'piece': name, 'set': setname, 'x': round(x, 3), 'y': round(y, 3), 'z': round(z, 3), 'yaw': round(rot % 360, 2)})
    return o
def at(cx, cy, rot, lx, ly):
    c, s = cos(radians(rot)), sin(radians(rot)); return cx + lx * c - ly * s, cy + lx * s + ly * c

# ---------------- houses from the harbour kit (the kit's own assembly, turned and moved) ----------------
F1, TOP, HX, HY, JET, HALF = 3.2, 5.6, 3.0, 4.0, .38, 3.0
RH = HALF * tan(radians(60))
def house(cx, cy, rot=0, stone=False, extras=()):
    def P(n, lx, ly, z=0.0, r=0.0):
        x, y = at(cx, cy, rot, lx, ly); put(n, x, y, z, rot + r)
    g = 'HB_Wall_Ground_Stone_' if stone else 'HB_Wall_Ground_'
    fg = [g + 'Window_2m', g + 'Door_2m', g + 'Window_2m']
    fu = ['HB_Wall_Upper_Jetty_Window_2m', 'HB_Wall_Upper_Jetty_2m', 'HB_Wall_Upper_Jetty_Window_2m'] if not stone else ['HB_Wall_Upper_Window_2m', 'HB_Wall_Upper_2m', 'HB_Wall_Upper_Window_2m']
    sg = [g + '2m', g + 'Window_2m', g + '2m', g + 'Window_2m']
    su = ['HB_Wall_Upper_2m', 'HB_Wall_Upper_Window_2m', 'HB_Wall_Upper_Window_2m', 'HB_Wall_Upper_2m']
    for i in range(3):
        P(fg[i], -HX + 2 * i, -HY); P(fu[i], -HX + 2 * i, -HY, F1)
        P('HB_Wall_Ground_Stone_2m' if stone else 'HB_Wall_Ground_2m', HX - 2 * i, HY, 0, 180); P('HB_Wall_Upper_2m', HX - 2 * i, HY, F1, 180)
    for i in range(4):
        P(sg[i], HX, -HY + 2 * i, 0, 90); P(su[i], HX, -HY + 2 * i, F1, 90)
        P(sg[3 - i], -HX, HY - 2 * i, 0, -90); P(su[3 - i], -HX, HY - 2 * i, F1, -90)
    for (x, y) in ((-HX, -HY), (HX, -HY), (-HX, HY), (HX, HY)): P('HB_Corner_Ground', x, y, 0, 0 if y < 0 else 180)
    P('HB_Corner_Upper', -HX, HY, F1); P('HB_Corner_Upper', HX, HY, F1)
    if stone: P('HB_Corner_Upper', -HX, -HY, F1); P('HB_Corner_Upper', HX, -HY, F1)
    else: P('HB_Corner_Upper_Jetty_L', -HX, -HY, F1); P('HB_Corner_Upper_Jetty_R', HX, -HY, F1)
    P('HB_Gable_Front_6m', 0, -HY - (0 if stone else JET), TOP); P('HB_Gable_Back_6m', 0, HY, TOP, 180)
    order = R.sample(['A', 'B', 'C', 'A'], 4)
    for i in range(4): P('HB_Roof_2m', 0, -HY + 2 * i, TOP); P('HB_Roof_Snow_2m_' + order[i], 0, -HY + 2 * i, TOP)
    P('HB_Roof_End_1m', 0, -HY, TOP); P('HB_Roof_End_Snow_1m', 0, -HY, TOP); P('HB_Roof_End_1m', 0, HY, TOP, 180); P('HB_Roof_End_Snow_1m', 0, HY, TOP, 180)
    P('HB_Chimney', 1.2, 1.9, RH + TOP - 3.4); P('HB_Lantern', .95, -HY - .02, 2.75)
    if 'canopy' in extras: P('HB_Door_Canopy', -1 + 0, -HY)
    if 'balcony' in extras: P('HB_Balcony_2m', -3 + 2 * 1 - 0, -HY, F1) if False else None
    if 'dormer' in extras: P('HB_Dormer', -2.1, 1.0, TOP + (HALF - 2.1) * tan(radians(60)) - .05, -90)
    if 'stair' in extras: P('HB_Stair_Outside', -HX, 3.2, 0, -90)

# ---------------- layout ----------------
WATER_Z = -2.2
# quay along y = 0 (water to -y), street top z = 0
for x in range(-44, 46, 2): put('HB_Quay_Wall_2m', x, 0.0)
for x in range(-44, 46, 2):
    for y in (.7, 2.7, 4.7, 6.7):
        put('HB_Street_Flags_2m' if (x // 2 + int(y)) % 4 == 0 else 'HB_Street_Cobble_2m', x, y)
    put('HB_Street_Curb_2m', x, 8.4, 0, 180)
for x in (-30, -14, 6, 22, 34): put('HB_Quay_Bollard', x, .35)
for x in (-24, 0, 16): put('HB_Quay_Ring', x, -.02, -.9)
put('HB_Quay_Stairs_4m', -38, 0)
# docks and boats' berths
for dx in (-20, 12):
    for i in range(5): put('HB_Dock_2m' if i < 4 else 'HB_Dock_End_2m', dx, -2 * i - 1.0 + 0.0, 0, -90)
    put('HB_Mooring_Post', dx - 1.2, -4.0); put('HB_Mooring_Post', dx + 1.2, -7.0)
    put('HB_Crate', dx + 1.0, -3.0, 0, 12); put('HB_Crate', dx + 1.05, -3.0, .7, -20); put('HB_Barrel', dx - 1.0, -5.5)
put('HB_Dock_Steps', -26.0, -1.0, 0, -90)
put('HB_Barrel', -8, 1.5); put('HB_Barrel', -7.4, 1.8, 0, 50); put('HB_Crate', -9.2, 1.4, 0, 8); put('HB_Crate', 28, 1.6, 0, -15); put('HB_Barrel', 29.4, 1.5)
# houses row A (front y = 9), water-facing, gap at the avenue x = -4..4
rowA = [(-38, 0), (-30, 1), (-22, 0), (-14, 1), (14, 0), (22, 1), (30, 0), (38, 1)]
for i, (hx, st) in enumerate(rowA):
    house(hx, 9 + HY + .0, 0, stone=bool(st), extras=(['canopy'] if i % 2 == 0 else []) + (['dormer'] if i % 3 == 1 else []) + (['stair'] if st else []))
# street between rows (y 17..21) and the avenue up to the castle (x -2..2)
for x in range(-42, 44, 2):
    if -3 < x < 3: continue
    for y in (17.5, 19.5): put('HB_Street_Cobble_2m' if (x // 2) % 3 else 'HB_Street_Flags_2m', x, y)
for y in range(9, 37, 2):
    for x in (-3, -1, 1): put('HB_Street_Cobble_2m' if (y // 2) % 3 else 'HB_Street_Flags_2m', x, y)
for y in range(9, 37, 2):
    put('HB_Street_Curb_2m', -3.4, y + 1, 0, -90 + 0); put('HB_Street_Curb_2m', 3.4, y - 1, 0, 90)
# row B: front y = 21, facing the back street
rowB = [(-36, 0), (-28, 0), (-20, 1), (-12, 0), (12, 1), (20, 0), (28, 0), (36, 1)]
for i, (hx, st) in enumerate(rowB):
    house(hx, 21 + HY + .0 + 0, 0, stone=bool(st), extras=(['canopy'] if i % 2 else []) + (['dormer'] if i % 3 == 0 else []))
# bridge over the canal at the east end of the quay (decorative span, kept off the houses)
put('HB_Bridge_Timber_6m', 40.0, 0.0 + 12.0, 0, 90) if False else None

# castle: curtain wall line y = WY, outside -y; gate in the avenue
WY = 38.0; GY = WY + 2.2
put('DC_Gate_Lower', 0, GY); put('DC_Gate_Upper', 0, GY, 6); put('DC_Portcullis', 0, GY - 1.6)
walls_r = ['DC_Wall_4m', 'DC_Wall_Slit_4m', 'DC_Wall_4m']; walls_l = ['DC_Wall_Postern_4m', 'DC_Wall_4m', 'DC_Wall_Slit_4m']
for k in range(3):
    put(walls_r[k], 5 + 4 * k, WY); put('DC_Wallwalk_4m', 5 + 4 * k, WY, 6)
    put(walls_l[k], -9 - 4 * k, WY); put('DC_Wallwalk_4m', -9 - 4 * k, WY, 6)
TY = WY + 2.2
put('DC_Tower_Door_6m', 20, TY); put('DC_Tower_Window_6m', 20, TY, 4); put('DC_Tower_Plain_6m', 20, TY, 7); put('DC_Tower_Roof_6m', 20, TY, 10)
put('DC_Tower_Base_6m', -20, TY); put('DC_Tower_Mid_6m', -20, TY, 4); put('DC_Tower_Mid_6m', -20, TY, 7); put('DC_Tower_Top_6m', -20, TY, 10)
# side walls returning back from the towers (turn the same wall pieces)
for k in range(5):
    put('DC_Wall_4m' if k != 2 else 'DC_Wall_Slit_4m', 23.0 + 0.0 - 0.0 + 0, TY + 3 + 4 * k + 0.0, 0, 90) if False else None
# keep behind the gate
ox, oy = -6, WY + 16
put('DC_Keep_Corner', ox, oy, 0, 0); put('DC_Keep_Corner', 6, oy, 0, 90); put('DC_Keep_Corner', 6, oy + 12, 0, 180); put('DC_Keep_Corner', ox, oy + 12, 0, 270)
for z in (3, 6):
    for (px, py, r) in ((ox, oy, 0), (6, oy, 90), (6, oy + 12, 180), (ox, oy + 12, 270)): put('DC_Keep_Corner', px, py, z, r)
for z in (0, 3, 6):
    lv = z // 3
    for x, n in ((-4, 'DC_Keep_Wall_Slit_4m' if lv == 0 else 'DC_Keep_Wall_Window_4m'), (0, 'DC_Keep_Wall_Door_4m' if lv == 1 else ('DC_Keep_Wall_4m' if lv == 0 else 'DC_Keep_Wall_Window_4m'))):
        put(n, x, oy, z)
    for (x, y, r) in ((6, oy + 2, 90), (6, oy + 6, 90), (4, oy + 12, 180), (0, oy + 12, 180), (-6, oy + 10, 270), (-6, oy + 6, 270)):
        put('DC_Keep_Wall_Window_4m' if (lv > 0 and (x + y) % 8 == 2) else 'DC_Keep_Wall_Slit_4m' if lv == 0 else 'DC_Keep_Wall_4m', x, y, z, r)
for x in (-6, -2, 2): put('DC_Keep_Roof_4m', x, oy + 6, 9)
put('DC_Keep_Gable_Crowstep', 6, oy + 6, 9, 90); put('DC_Keep_Gable_Crowstep', -6, oy + 6, 9, 270)
put('DC_Forestair_3m', -3.8, oy - 1, 0); put('DC_Stair_Landing', 1, oy - 1, 0)
put('DC_Rune_Plaque_2m', 8, WY - .85, 3.0)
# cut-away great hall beside the keep (interior kit), to show the inside of the style
HXo, HYo = 30.0, WY + 24.0
def hall(x, y, z, n, r=0): put(n, HXo + x, HYo + y, z, r)
for x in (-4, 0, 4):
    for y in (-2, 2): hall(x, y, 0, 'DCI_Floor_Flagstone_4x4')
for x, n in ((-4, 'DCI_Wall_Window'), (0, 'DCI_Wall_Stone'), (4, 'DCI_Wall_Window')): hall(x, 4.45, 0, n, 180); hall(x, 4.45, 3, 'DCI_Wall_Window', 180)
for y, n in ((-2, 'DCI_Wall_Door'), (2, 'DCI_Wall_Window')): hall(-6.45, y, 0, n, -90); hall(-6.45, y, 3, 'DCI_Wall_Stone', -90)
for y in (-2, 2): hall(6.45, y, 0, 'DCI_Wall_Stone', 90); hall(6.45, y, 3, 'DCI_Wall_Stone', 90)
hall(6.0, 0, 0, 'DCI_Hearth_Great', 90); hall(0, 4.0, 3, 'DCI_Gallery_4m', 180); hall(4, 4.0, 3, 'DCI_Gallery_4m', 180); hall(-4, 2, 3, 'DCI_Floor_Plank_4x4')
hall(-4, -5, 0, 'DCI_Stair_Grand_3m', 90)
for x in (-4, 0, 4): hall(x, 0, 0, 'DCI_Truss_Hammerbeam_8m', 90)
hall(-2, -3.4, 0, 'DCI_Hall_Pillar_6m'); hall(2, -3.4, 0, 'DCI_Hall_Pillar_6m'); hall(0, 0, 5.8, 'DCI_Chandelier_Iron')
hall(0, .2, 0, 'DCI_Rug_Woven'); hall(0, -.2, 0, 'DCI_Table_Long'); hall(0, -1.1, 0, 'DCI_Bench'); hall(0, .7, 0, 'DCI_Bench'); hall(0, 3.55, 0, 'DCI_Throne', 180)
hall(-3.5, 3.95, 2.9, 'DCI_Banner_Hanging', 180); hall(3.5, 3.95, 2.9, 'DCI_Banner_Hanging', 180); hall(0, -.2, .81, 'DCI_Tableware')
put('DC_Tower_Plain_6m', 0, 0, -50) if False else None
json.dump(LAYOUT, open(os.path.join(OUT, 'layout.json'), 'w'), indent=0)
print('pieces', len(LAYOUT), 'unique', len(LIB), flush=True)

# ---------------- ground, water, hill, light ----------------
def grid(size, sub, loc, fn):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=sub, y_subdivisions=sub, size=size, location=loc); g = bpy.context.object
    for v in g.data.vertices: v.co.z = fn(v.co.x + loc[0], v.co.y + loc[1])
    for p in g.data.polygons: p.use_smooth = True
    return g
def land(x, y):
    base = -.06 + noise.noise(Vector((x * .06, y * .06, 0))) * .1
    hill = min(16.0, max(0.0, (abs(x) - 60) / 40) ** 1.4 * 8 + max(0.0, (y - 90) / 60) ** 1.5 * 18) * (1 + noise.noise(Vector((x * .03, y * .03, 4))) * .3)
    return base + hill if y > -.5 else -4.0 + max(0.0, (y + 12)) * 0.0
g = grid(260, 220, (0, 55, 0), land); g.data.materials.append(MATS['M_Snow'])
ca = g.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
for d in ca.data: d.color = (1, 1, 1, 1)
wp = bpy.data.materials.new('Water'); wp.use_nodes = True; wb = wp.node_tree.nodes['Principled BSDF']
wb.inputs['Base Color'].default_value = (.012, .03, .04, 1); wb.inputs['Roughness'].default_value = .05
wn = wp.node_tree.nodes.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 2; bp_ = wp.node_tree.nodes.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = .06
wp.node_tree.links.new(wn.outputs['Fac'], bp_.inputs['Height']); wp.node_tree.links.new(bp_.outputs['Normal'], wb.inputs['Normal'])
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, -150, WATER_Z)); bpy.context.object.data.materials.append(wp)
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.5, .58, .72, 1); bg.inputs['Strength'].default_value = .8; sc.world = w
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = radians(6); sun.color = (1.0, .9, .78)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (radians(58), radians(8), radians(-125))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
def shot(name, loc, look, lens, res):
    cam = bpy.data.cameras.new(name); cam.lens = lens; co = bpy.data.objects.new(name, cam); sc.collection.objects.link(co); sc.camera = co
    co.location = loc; co.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co)
if WHICH in ('hero', 'both'): shot('dwarf_town_hero', (26, -56, 38), (5, 44, 5), 30, (2000, 1200))
if WHICH in ('street', 'both'): shot('dwarf_town_street', (-1.0, 4.0, 1.75), (0.5, 40, 5.5), 22, (2000, 1200))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'dwarf_town.blend'))
