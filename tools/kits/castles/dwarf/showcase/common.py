"""Dwarf model-town showcase: the harbour kit (46 pieces), the castle kit (exterior) and a cut-away great hall (interior kit), laid out as
separate, movable instances. Kit files are NOT changed. Writes layout.json (piece, set, x, y, z, yaw in Blender metres/degrees).
python town.py <fbx_root> <out_dir> [hero|street|both] [samples]
fbx_root holds: harbour/*.fbx (harbour_kit_fbx), castle/exterior/*.fbx, castle/interior/*.fbx."""
import bpy, sys, os, json, math, random
from math import radians, tan, sin, cos, pi
from mathutils import Vector, Matrix, noise
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ROOT, OUT = a[0], a[1]; WHICH = a[2] if len(a) > 2 else 'all'; SAMPLES = int(a[3]) if len(a) > 3 else 32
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
def put(name, x, y, z=0.0, rot=0.0, sx=1.0, pitch=0.0):
    setname, path = FILES[name]; src, _ = load(setname, path, name)
    o = bpy.data.objects.new(name, src.data); coll.objects.link(o)
    o.location = (x, y, z); o.rotation_euler = (radians(pitch), 0, radians(rot))
    if isinstance(sx, (tuple, list)): o.scale = tuple(sx)
    elif sx != 1.0: o.scale = (sx, 1, 1)
    for m in src.modifiers: o.modifiers.new(m.name, m.type)
    LAYOUT.append({'piece': name, 'set': setname, 'x': round(x, 3), 'y': round(y, 3), 'z': round(z, 3), 'yaw': round(rot % 360, 2), **({'scale': [round(v, 4) for v in (sx if isinstance(sx, (tuple, list)) else (sx, 1, 1))]} if sx != 1.0 else {}), **({'pitch': round(pitch, 2)} if pitch else {})})
    return o
def at(cx, cy, rot, lx, ly):
    c, s = cos(radians(rot)), sin(radians(rot)); return cx + lx * c - ly * s, cy + lx * s + ly * c

# ---------------- houses from the harbour kit (the kit's own assembly, turned and moved) ----------------
F1, TOP, HX, HY, JET, HALF = 3.2, 5.6, 3.0, 4.0, .38, 3.0
RH = HALF * tan(radians(60))
def house(cx, cy, rot=0, stone=False, extras=(), n=4, storeys=2):
    """One house from kit pieces. n = depth in 2 m modules (3-6), storeys 1 or 2 (a cottage's roof sits on the ground-floor walls), width stays the kit's 6 m."""
    HYn = float(n); ztop = TOP if storeys == 2 else F1
    def P(nm, lx, ly, z=0.0, r=0.0):
        x, y = at(cx, cy, rot, lx, ly); put(nm, x, y, z, rot + r)
    g = 'HB_Wall_Ground_Stone_' if stone else 'HB_Wall_Ground_'
    fg = [g + 'Window_2m', g + 'Door_2m', g + 'Window_2m']; R.shuffle(fg) if False else None
    if R.random() < .5: fg = [g + 'Door_2m', g + 'Window_2m', g + 'Window_2m'] if R.random() < .5 else [g + 'Window_2m', g + 'Window_2m', g + 'Door_2m']
    up = storeys == 2
    fu = ['HB_Wall_Upper_Jetty_Window_2m', 'HB_Wall_Upper_Jetty_2m', 'HB_Wall_Upper_Jetty_Window_2m'] if not stone else ['HB_Wall_Upper_Window_2m', 'HB_Wall_Upper_2m', 'HB_Wall_Upper_Window_2m']
    for i in range(3):
        P(fg[i], -HX + 2 * i, -HYn)
        if up: P(fu[i], -HX + 2 * i, -HYn, F1)
        P('HB_Wall_Ground_Stone_2m' if stone else 'HB_Wall_Ground_2m', HX - 2 * i, HYn, 0, 180)
        if up: P('HB_Wall_Upper_2m', HX - 2 * i, HYn, F1, 180)
    for i in range(n):
        wg = 'Window' if R.random() < .5 else None
        gn = (g + 'Window_2m') if wg else (g + '2m')
        P(gn, HX, -HYn + 2 * i, 0, 90); P(g + ('Window_2m' if R.random() < .5 else '2m'), -HX, HYn - 2 * i, 0, -90)
        if up:
            P('HB_Wall_Upper_Window_2m' if R.random() < .6 else 'HB_Wall_Upper_2m', HX, -HYn + 2 * i, F1, 90)
            P('HB_Wall_Upper_Window_2m' if R.random() < .6 else 'HB_Wall_Upper_2m', -HX, HYn - 2 * i, F1, -90)
    for (x, y) in ((-HX, -HYn), (HX, -HYn), (-HX, HYn), (HX, HYn)): P('HB_Corner_Ground', x, y, 0, 0 if y < 0 else 180)
    if up:
        P('HB_Corner_Upper', -HX, HYn, F1); P('HB_Corner_Upper', HX, HYn, F1)
        if stone: P('HB_Corner_Upper', -HX, -HYn, F1); P('HB_Corner_Upper', HX, -HYn, F1)
        else: P('HB_Corner_Upper_Jetty_L', -HX, -HYn, F1); P('HB_Corner_Upper_Jetty_R', HX, -HYn, F1)
    P('HB_Gable_Front_6m', 0, -HYn - (0 if (stone or not up) else JET), ztop); P('HB_Gable_Back_6m', 0, HYn, ztop, 180)
    order = R.sample(['A', 'B', 'C', 'A', 'B', 'C'], 6)
    for i in range(n): P('HB_Roof_2m', 0, -HYn + 2 * i, ztop); P('HB_Roof_Snow_2m_' + order[i], 0, -HYn + 2 * i, ztop)
    P('HB_Roof_End_1m', 0, -HYn, ztop); P('HB_Roof_End_Snow_1m', 0, -HYn, ztop); P('HB_Roof_End_1m', 0, HYn, ztop, 180); P('HB_Roof_End_Snow_1m', 0, HYn, ztop, 180)
    P('HB_Chimney', R.choice((-1.2, 1.2)), R.uniform(-HYn + 2, HYn - 2), RH + ztop - 3.4); P('HB_Lantern', .95, -HYn - .02, 2.75)
    if 'canopy' in extras: P('HB_Door_Canopy', -1 + 0, -HYn)
    if 'dormer' in extras and n >= 4: P('HB_Dormer', -2.1, R.choice((-1.0, 1.0)), ztop + (HALF - 2.1) * tan(radians(60)) - .05, -90)
    if 'stair' in extras and up: P('HB_Stair_Outside', -HX, HYn - .8, 0, -90)

def run_row(front_y, xs0, xs1, depths, rot_facing, seed):
    """Lay lots left to right from xs0 to xs1, skipping the avenue (|x| < 4.5). Each lot: depth, storeys, stone, turned 90 sometimes, random setback and gap (0 = terrace)."""
    rr = random.Random(seed); x = xs0; i = 0
    while x < xs1:
        n = rr.choice(depths); st = rr.choice((2, 2, 2, 1)); stone = rr.random() < .4
        turned = rr.random() < .2
        w = 2 * n if turned else 6.0
        if x - 0 < 4.5 and x + w > -4.5: x = 5.0 if x > -4.5 else x; 
        if x + w > xs1 + .01: break
        if -4.5 < x < 4.5 or (x < -4.5 < x + w): x = 5.0; continue
        cxl = x + w / 2; setb = rr.choice((0, 0, 0, 1.5, 3.0))
        ex = []
        if rr.random() < .5: ex.append('canopy')
        if rr.random() < .35: ex.append('dormer')
        if stone and rr.random() < .5: ex.append('stair')
        if not turned: house(cxl, front_y + setb + n, rot_facing, stone, ex, n, st)
        else: house(cxl, front_y + setb + 3.0, rot_facing + 90, stone, ex, 3, st)
        x += w + rr.choice((0, 0, 0, 2, 2, 4)); i += 1


