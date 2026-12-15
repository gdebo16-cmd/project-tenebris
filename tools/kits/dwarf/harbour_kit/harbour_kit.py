"""Dwarf harbour house KIT: the hand-made harbour test house split into snap-together pieces. Meters
(FBX imports at true size in Unreal: 1 m = 100 uu). Run with pip bpy:
   python harbour_kit.py <outdir> [samples] [--no-render]
Wall pieces are 2 m long, pivot at their left end on the ground, on the wall line, outside facing -Y.
Corners pivot at the corner point. Roof pieces pivot on the ridge line centre at eave height (5.6 m).
Stone and snow use Megascans; wood and shingles are our own procedural stand-ins until the Megascans
wood/roof sets arrive (Unreal swaps by slot name anyway)."""
import bpy, bmesh, math, random, sys, os, json, zlib
from math import sin, cos, tan, pi, sqrt, radians
from mathutils import Vector, Matrix, Euler, noise

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUTDIR = args[0] if args and not args[0].startswith('--') else '/tmp/hkit/out'
SAMPLES = int(args[1]) if len(args) > 1 and args[1].isdigit() else 64
NO_RENDER = '--no-render' in args
R = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------- geometry bags (one mesh per material) ----------------
BAGS = {}
def bag(m):
    if m not in BAGS:
        bm = bmesh.new(); bm.loops.layers.color.new('Col'); BAGS[m] = bm
    return BAGS[m]

def tint_faces(bm, faces, t):
    lay = bm.loops.layers.color['Col']
    for f in faces:
        for l in f.loops: l[lay] = (t[0], t[1], t[2], 1.0)

def box(m, c, s, M=None, bev=0.006, seg=1, tint=None, warp=0.0, cuts=0, pin=False):
    """Box of size s centred at local origin, placed by matrix M (or at c). warp bends it along its long axis."""
    bm = bag(m)
    t = bmesh.new()
    bmesh.ops.create_cube(t, size=1.0)
    bmesh.ops.scale(t, vec=s, verts=t.verts)
    if cuts:
        ax = max(range(3), key=lambda i: s[i])
        nrm = Vector([1 if i == ax else 0 for i in range(3)])
        for k in range(1, cuts + 1):
            c0 = -s[ax] / 2 + s[ax] * k / (cuts + 1)
            bmesh.ops.bisect_plane(t, geom=t.verts[:] + t.edges[:] + t.faces[:], plane_co=nrm * c0, plane_no=nrm)
    b = min(bev, min(s) * 0.45)
    if b > 0.0005:
        bmesh.ops.bevel(t, geom=t.edges[:], offset=b, segments=seg, affect='EDGES', profile=0.6)
    if warp:
        ax = max(range(3), key=lambda i: s[i]); sd = Vector((R.uniform(0, 50), R.uniform(0, 50), R.uniform(0, 50)))
        for v in t.verts:
            d = noise.noise(Vector((v.co[ax] * 1.3, 0, 0)) + sd) * warp
            if pin: d *= max(0.0, cos(pi * v.co[ax] / s[ax]))   # ends stay straight so neighbours line up
            for i in range(3):
                if i != ax: v.co[i] += d * (0.6 if i == 2 else 1.0)
    T = M if M is not None else Matrix.Translation(c)
    t.transform(T)
    tint = tint or (R.uniform(.8, 1.1),) * 3
    vm = {v: bm.verts.new(v.co) for v in t.verts}
    lay = bm.loops.layers.color['Col']
    for f in t.faces:
        nf = bm.faces.new([vm[v] for v in f.verts])
        for l in nf.loops: l[lay] = (*tint, 1.0)
    t.free()

def stone(c, s, rot=(0, 0, 0), m='stone', lump=0.012, chips=0.02, round_=0.03, res=0.09):
    """Hand-worked stone: sliced, rounded, lumpy, chipped (same idea as the human kit's block())."""
    bm = bag(m); t = bmesh.new()
    bmesh.ops.create_cube(t, size=1.0); bmesh.ops.scale(t, vec=s, verts=t.verts)
    for v in t.verts: v.co += Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1))) * min(s) * 0.05
    r = min(round_, min(s) * 0.45)
    for axis in range(3):
        h = s[axis] / 2
        cuts = [-h + r, h - r, -h + r * .4, h - r * .4] + [-h + s[axis] * i / (int(s[axis] / res) + 1) for i in range(1, int(s[axis] / res) + 1)]
        nrm = Vector([1 if i == axis else 0 for i in range(3)])
        for c0 in sorted(set(round(x, 4) for x in cuts)):
            bmesh.ops.bisect_plane(t, geom=t.verts[:] + t.edges[:] + t.faces[:], plane_co=nrm * c0, plane_no=nrm)
    half = Vector(s) / 2; sd = Vector((R.uniform(0, 99), R.uniform(0, 99), R.uniform(0, 99))); t.normal_update()
    mv = []
    for v in t.verts:
        q = v.co.copy(); inner = Vector([max(-half[i] + r, min(half[i] - r, q[i])) for i in range(3)]); d = q - inner
        edge = sum(1 for i in range(3) if abs(q[i]) > half[i] - r * 1.1)
        if d.length > r: q = inner + d.normalized() * r
        n = d.normalized() if d.length > 1e-6 else v.normal.copy()
        wave = noise.noise(q * 5 + sd) + .45 * noise.noise(q * 17 + sd)
        chip = max(0, noise.noise(q * 9 + sd * 3) - .15) * chips if edge >= 2 else 0
        mv.append((v, q + n * (wave * lump - chip)))
    for v, q in mv: v.co = q
    t.transform(Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4())
    tn = R.uniform(.75, 1.1); tint = (tn, tn * R.uniform(.97, 1.03), tn * R.uniform(.95, 1.04))
    vm = {v: bm.verts.new(v.co) for v in t.verts}; lay = bm.loops.layers.color['Col']
    for f in t.faces:
        nf = bm.faces.new([vm[v] for v in f.verts])
        for l in nf.loops: l[lay] = (*tint, 1.0)
    t.free()

def frame(origin, xdir, ydir):
    """Matrix whose local x,y,z = xdir, ydir, x cross y, at origin."""
    x = Vector(xdir).normalized(); y = Vector(ydir).normalized(); z = x.cross(y).normalized(); y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(origin); return M

def beam(a, b, w, d, m='wood_dark', bev=0.012, warp=0.006, pin=False):
    a, b = Vector(a), Vector(b); L = (b - a).length; dirv = (b - a) / L
    up = Vector((0, 0, 1)) if abs(dirv.z) < .9 else Vector((1, 0, 0))
    side = dirv.cross(up).normalized()
    box(m, None, (L, w, d), frame((a + b) / 2, dirv, side), bev=bev, warp=warp, cuts=max(1, int(L / 0.4)), pin=pin)


# ---------------- materials (our own procedural ones) ----------------
def mat(name, base, rough=.8, metal=0., grain=None, bump=.3, scale=6., emit=None, sss=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    if grain: mp.inputs['Scale'].default_value = grain
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = scale; n1.inputs['Detail'].default_value = 12; n1.inputs['Roughness'].default_value = .62
    L.new(mp.outputs['Vector'], n1.inputs['Vector'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = scale * 5; n2.inputs['Detail'].default_value = 6
    L.new(mp.outputs['Vector'], n2.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*[c * .55 for c in base], 1); ramp.color_ramp.elements[1].color = (*[min(c * 1.5, 1) for c in base], 1)
    ramp.color_ramp.elements[0].position = .3; ramp.color_ramp.elements[1].position = .7
    L.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    L.new(ramp.outputs['Color'], mul.inputs['A']); L.new(vc.outputs['Color'], mul.inputs['B'])
    L.new(mul.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    add = N.new('ShaderNodeMath'); add.operation = 'ADD'
    L.new(n1.outputs['Fac'], add.inputs[0]); L.new(n2.outputs['Fac'], add.inputs[1]); L.new(add.outputs[0], bp.inputs['Height'])
    L.new(bp.outputs['Normal'], b.inputs['Normal'])
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.3, .35, .45)
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 2.2
    return m
MS = '/mnt/user-data/uploads/TenebrisUE 5.9/SourceArt/DwarfKit/megascans/'
def ms_mat(name, code, tile, tintmul=True, sss=0.):
    """Megascans surface, box-projected in object space (meters), DirectX normal flipped to OpenGL."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile,) * 3
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(suffix, colour):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(MS + 'T_%s_4K_%s.png' % (code, suffix), check_existing=True)
        if not colour: t.image.colorspace_settings.name = 'Non-Color'
        t.projection = 'BOX'; t.projection_blend = .25; L.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    B = img('B', True); O = img('ORM', False); Nn = img('N', False)
    if tintmul:
        vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
        mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
        L.new(B.outputs['Color'], mul.inputs['A']); L.new(vc.outputs['Color'], mul.inputs['B']); L.new(mul.outputs['Result'], b.inputs['Base Color'])
    else: L.new(B.outputs['Color'], b.inputs['Base Color'])
    sp = N.new('ShaderNodeSeparateColor'); L.new(O.outputs['Color'], sp.inputs['Color'])
    L.new(sp.outputs['Green'], b.inputs['Roughness']); L.new(sp.outputs['Blue'], b.inputs['Metallic'])
    sn = N.new('ShaderNodeSeparateColor'); L.new(Nn.outputs['Color'], sn.inputs['Color'])
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L.new(sn.outputs['Green'], inv.inputs[1])
    cn = N.new('ShaderNodeCombineColor'); L.new(sn.outputs['Red'], cn.inputs['Red']); L.new(inv.outputs[0], cn.inputs['Green']); L.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = N.new('ShaderNodeNormalMap'); L.new(cn.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.3, .35, .45)
    return m

# ---------------- kit sizes (m) ----------------
MOD = 2.0                  # wall module length
PL = 0.55                  # stone plinth height
F1 = 3.2                   # first floor line (upper pieces stack here)
TOP = 5.6                  # eave line (roof pieces sit here)
UH = TOP - F1              # upper storey height 2.4
JET = 0.38                 # jetty overhang
HALF = 3.0                 # half span the roof and gables are made for (6 m wide house)
PITCH = radians(60)
RH = HALF * tan(PITCH)     # ridge height above the eave line
EAVE = .62                 # eave overhang past the side walls
END = 1.0                  # roof end piece length (covers jetty + gable overhang)
DW, SPR = 1.15, 1.85       # door width, arch springing height

def seed(name): R.seed(zlib.crc32(name.encode()))

def board_run(u0, u1, z0, ztop, y=0.0, holes=(), bw=0.22, out=-1, batten_end=True, m='wood_v'):
    """Vertical boards along x (outer face toward out*y), with battens over the seams and one at u1."""
    n = max(1, round((u1 - u0) / bw)); w = (u1 - u0) / n
    for i in range(n):
        a = u0 + i * w; mid = a + w / 2
        spans = [(z0, ztop(mid))]
        for ha, hb, hz0, hz1 in holes:
            if ha < mid < hb:
                ns = []
                for s0, s1 in spans:
                    lo, hi = hz0(mid), hz1(mid)
                    if s0 < lo: ns.append((s0, min(s1, lo)))
                    if s1 > hi: ns.append((max(s0, hi), s1))
                spans = ns
        for s0, s1 in spans:
            if s1 - s0 < .03: continue
            tn = R.uniform(.7, 1.15)
            box(m, (mid, y + out * R.uniform(0, .008), (s0 + s1) / 2), (w - .006, .035, s1 - s0), bev=.005, tint=(tn,) * 3, warp=.004, cuts=3)
            if out < 0 and (i < n - 1 or batten_end):
                box(m, (a + w, y + out * .03, (s0 + s1) / 2), (.055, .025, s1 - s0 - .02), bev=.006, warp=.003, cuts=3)

def lining(u0, u1, z0, ztop, y=.24, holes=()):
    """Inside face of the wall (plain boards facing in) so the shell has thickness and works for interiors."""
    board_run(u0, u1, z0, ztop, y=y, holes=holes, bw=.18, out=1, m='wood_v')

flat = lambda z: (lambda u: z)
hole = lambda a, b, lo, hi: (a, b, flat(lo), flat(hi))

def reveal(cx, hw, z0, z1, y0=.0, y1=.24):
    """Boards lining the sides, head and sill of an opening between the outer and inner faces."""
    d = y1 - y0; yc = (y0 + y1) / 2
    for s in (-1, 1): box('wood_dark', (cx + s * (hw + .02), yc, (z0 + z1) / 2), (.04, d, z1 - z0), bev=.005)
    for z in (z0 - .02, z1 + .02): box('wood_dark', (cx, yc, z), (2 * hw + .08, d, .04), bev=.005)

def window(cx, z0, z1, hw, y=0.0):
    """Timber frame, iron glazing bars, warm glass, sill with snow, shutters opened out. Outside is -y."""
    P = lambda u, d, z: (cx + u, y - d, z)
    box('glow', P(0, -.06, (z0 + z1) / 2), (2 * hw, .02, z1 - z0), bev=0)
    for u in (-hw - .05, hw + .05): box('wood_dark', P(u, .02, (z0 + z1) / 2), (.1, .12, z1 - z0 + .2), bev=.01, warp=.003, cuts=2)
    box('wood_dark', P(0, .03, z1 + .07), (2 * hw + .32, .14, .13), bev=.012, warp=.004, cuts=3)
    box('wood_dark', P(0, .05, z0 - .05), (2 * hw + .36, .2, .08), bev=.01, cuts=3)
    box('snow', P(0, .07, z0), (2 * hw + .3, .18, .05), bev=.02)
    box('iron', P(0, -.04, (z0 + z1) / 2), (.02, .02, z1 - z0), bev=0)
    box('iron', P(0, -.04, (z0 + z1) / 2), (2 * hw, .02, .02), bev=0)
    for s in (-1, 1):
        box('wood_v', P(s * (hw + .1 + hw * .5), .05, (z0 + z1) / 2), (hw * .95, .035, z1 - z0 + .05), bev=.006, warp=.004, cuts=2,
            tint=(R.uniform(.7, 1.0),) * 3)
    reveal(cx, hw, z0, z1)

def plinth(u0, u1, holes=()):
    """Two uneven courses of worked stones under the timber wall; outer face just proud of the boards."""
    z = 0
    for ch in (0.3, 0.27):
        u = u0
        while u < u1 - 0.02:
            L = min(R.uniform(.35, .75), u1 - u)
            if u1 - (u + L) < .2: L = u1 - u
            mid = u + L / 2
            if not any(a < mid < b for a, b in holes):
                stone((mid, .1, z + ch / 2), (L - .012, .45, ch - .012), rot=(0, 0, R.uniform(-.02, .02)))
            u += L
        z += ch

def arch_z(x):  # top of the door opening, x measured from the door centre
    return SPR + sqrt(max(DW ** 2 - (abs(x) + DW / 2) ** 2, 0))

# ---------------- pieces ----------------
def p_ground(kind):
    """Ground storey wall, 2 m: plinth, boards, sill, floor beam band. kind: plain / window / door."""
    cx = MOD / 2; holes = []
    if kind == 'window': holes = [hole(cx - .43, cx + .43, 1.3, 2.25)]
    if kind == 'door': holes = [(cx - DW / 2, cx + DW / 2, flat(PL), lambda u: arch_z(u - cx))]
    plinth(0, MOD, holes=[(cx - DW / 2 - .02, cx + DW / 2 + .02)] if kind == 'door' else ())
    board_run(0, MOD, PL, flat(F1 - .11), holes=holes)
    lining(0, MOD, PL, flat(F1 - .11), holes=holes)
    beam((0, -.01, PL + .07), (MOD, -.01, PL + .07), .2, .14, pin=True)              # sill
    beam((0, .05, F1), (MOD, .05, F1), .3, .22, pin=True)                            # floor beam band
    if kind == 'window': window(cx, 1.3, 2.25, .38)
    if kind == 'door':
        for sx in (-1, 1):   # jamb stones
            z = PL
            while z < SPR - .05:
                h = min(R.uniform(.26, .36), SPR - z)
                stone((cx + sx * (DW / 2 + .13), .05, z + h / 2), (.24 + (.06 if int(z * 10) % 2 else 0), .5, h - .015), lump=.008)
                z += h
            for k in range(5):   # voussoirs, centred on the opposite springing point
                a0 = k / 5 * radians(60); a1 = (k + 1) / 5 * radians(60); am = (a0 + a1) / 2
                ox = cx - sx * DW / 2; rr = DW + .13
                stone((ox + sx * rr * cos(am), .05, SPR + rr * sin(am)), (.27, .5, rr * (a1 - a0) * .96), rot=(0, -sx * (am - pi / 2), 0), lump=.008)
        stone((cx, .05, arch_z(0) + .14), (.24, .52, .26), lump=.008)                  # keystone
        n = 6
        for i in range(n):   # planked leaf
            xm = cx - DW / 2 + (i + .5) * DW / n
            top = arch_z(xm - cx) - .02
            box('wood_door', (xm, .08, (PL + top) / 2), (DW / n - .008, .06, top - PL), bev=.006, warp=.003, cuts=4, tint=(R.uniform(.8, 1.1),) * 3)
        for z in (PL + .35, PL + 1.1):   # iron straps and studs
            box('iron', (cx, .045, z), (DW - .04, .015, .06), bev=.004)
            for x in (-.45, -.2, .05, .3): box('iron', (cx + x, .035, z), (.025, .02, .025), bev=.006)
        box('iron', (cx + .38, .03, PL + .85), (.05, .04, .2), bev=.01)
        for i, (dy, h, wd) in enumerate(((-.75, .18, 1.5), (-.42, .2, 1.25))):   # steps
            stone((cx, dy, h / 2 + (0 if i == 0 else .09)), (wd, .42, h), lump=.01)
        box('snow', (cx, -.75, .2), (1.3, .38, .05), bev=.03, seg=2)

def p_upper(kind, jetty=False):
    """Upper storey wall, 2 m, pivot at the floor line (place at z = 3.2). jetty: boards stand out 0.38 m
    on joist ends with a bracket, for the gable front."""
    cx = MOD / 2; y = -JET if jetty else 0.0
    holes = [hole(cx - .41, cx + .41, .65, 1.6)] if kind == 'window' else []
    board_run(0, MOD, .08, flat(UH - .1), y=y, holes=holes)
    lining(0, MOD, .1, flat(UH - .1), y=y + .24, holes=holes)
    beam((0, y + .06, UH), (MOD, y + .06, UH), .24, .2, pin=True)                    # wall plate
    if kind == 'window': window(cx, .65, 1.6, .36, y=y)
    if jetty:
        for k in range(5):   # joist ends carrying the jetty
            x = .2 + k * .4
            beam((x, .25, .15), (x, -JET - .14, .15), .16, .18, warp=.004)
        beam((0, -JET - .02, .3), (MOD, -JET - .02, .3), .2, .16, pin=True)            # jetty sill
        bracket(.15)
        # floor boards over the joists so the overhang is closed from below and inside
        box('wood_dark', (MOD / 2, -JET / 2 + .1, .26), (MOD, JET + .2, .05), bev=.004, cuts=4)

def bracket(x):
    pts = [(x, .05, -.85), (x, -.12, -.5), (x, -.26, -.2), (x, -JET + .02, .05)]
    for a, b in zip(pts, pts[1:]): beam(a, b, .13, .14, warp=.003)

def corner_stones():
    """Big quoins at a plinth corner, covering where the two plinth runs cross."""
    z = 0
    for k, h in enumerate((.3, .27)):
        a = .62 if k % 2 == 0 else .5; b = .5 if k % 2 == 0 else .62
        stone((.08, .08, z + h / 2), (a, b, h - .012), lump=.012)
        z += h

def p_corner(level, jetty_side=0):
    """Corner post. level 'ground' (with quoins) or 'upper'. jetty_side -1/+1: upper corner at the jettied
    front (post out at the jetty line, short side panel filling the overhang); -1 = left end of the front."""
    if level == 'ground':
        corner_stones()
        beam((0, 0, PL), (0, 0, F1 + .1), .26, .26, warp=.01)
        return
    if not jetty_side:
        beam((0, 0, 0), (0, 0, UH), .24, .24, warp=.008)
        return
    beam((0, -JET, .1), (0, -JET, UH), .24, .24, warp=.008)
    # side panel: boards along y from the jetty line back to the wall line, outside facing jetty_side*x
    for i in range(2):
        y0 = -JET + i * JET / 2
        tn = R.uniform(.7, 1.1)
        box('wood_v', (jetty_side * .0, y0 + JET / 4, (.2 + UH - .1) / 2), (.035, JET / 2 - .006, UH - .3), bev=.005, tint=(tn,) * 3, cuts=3)
    box('wood_dark', (0, -JET / 2, .3), (.2, JET + .1, .16), bev=.01)                 # side jetty sill
    box('wood_dark', (0, -JET / 2, UH), (.22, JET + .2, .2), bev=.01)                 # side plate
    if jetty_side > 0: bracket(0)   # the front modules carry a bracket at their left end; the right corner adds the last

def p_gable(front=True):
    """Gable triangle above the eave line, 6 m wide, pivot at its bottom centre (place at z = 5.6, on the
    jetty line at the front). front=True has the attic window."""
    gab = lambda u: (HALF - abs(u)) * tan(PITCH) - .1
    top = lambda u: min(gab(u), RH - .3)
    holes = [hole(-.38, .38, 1.1, 2.0)] if front else []
    board_run(-HALF, HALF, 0, top, holes=holes, batten_end=False)
    lining(-HALF + .2, HALF - .2, 0, lambda u: top(u) - .12, holes=holes)
    beam((-HALF - .1, .06, -.06), (HALF + .1, .06, -.06), .22, .2)                    # tie beam
    if front: window(0, 1.1, 2.0, .33)

def roof_frame(sx):
    return Vector((0, 0, RH + .18)), Vector((sx * cos(PITCH), 0, -sin(PITCH)))

def roof_part(y0, y1):
    """Both slopes of roof between y0 and y1: deck, lapped shingles, eave fascia, ridge board."""
    L = (HALF + EAVE) / cos(PITCH)
    for sx in (-1, 1):
        ridge, down = roof_frame(sx); nrm = Vector((sx * sin(PITCH), 0, cos(PITCH)))
        M = frame(ridge + down * (L / 2) - nrm * .07, Vector((0, 1, 0)), down)
        box('wood_dark', None, (y1 - y0, L, .1), Matrix.Translation(Vector((0, (y0 + y1) / 2, 0))) @ M, bev=.01)
        row = .17
        for j in range(int(L / row)):
            dist = L - j * row - .02
            y = y0 + (R.uniform(0, .12) if j % 2 else 0)
            while y < y1 - .02:
                w = min(R.uniform(.16, .28), y1 - y)
                if y1 - (y + w) < .06: w = y1 - y
                base = ridge + down * dist + Vector((0, y + w / 2, 0)); ln = .42
                Mx = frame(base - down * (ln / 2) + nrm * (.01 + .012 * (j % 2)), Vector((0, 1, 0)), down)
                Mx = Mx @ Euler((R.uniform(-.03, .03), R.uniform(-.02, .02), R.uniform(-.04, .04))).to_matrix().to_4x4()
                tn = R.uniform(.72, 1.15)
                box('shingle', None, (w - .012, ln, .028), Mx, bev=.008, seg=2, tint=(tn, tn * R.uniform(.97, 1.02), tn * R.uniform(.96, 1.06)))
                y += w
        eave = ridge + down * L
        beam(eave + Vector((0, y0, -.05)), eave + Vector((0, y1, -.05)), .22, .07, pin=True)
    beam((0, y0, RH + .32), (0, y1, RH + .32), .2, .16, warp=.004, pin=True)

def p_roof():
    roof_part(0, MOD)

def p_roof_end():
    """1 m roof end (y -1..0) with carved bargeboards crossing at the apex and ending in beast heads."""
    roof_part(-END, 0)
    L = (HALF + EAVE) / cos(PITCH); y = -END - .02
    for sx in (-1, 1):
        ridge, down = roof_frame(sx)
        a = ridge + down * (L + .05) + Vector((0, y, .04)); b = ridge + Vector((0, y, .05)) - down * .75
        beam(a, b, .36, .09, bev=.015, warp=.008)
        dirv = (b - a).normalized(); nn = Vector((sx * sin(PITCH), 0, cos(PITCH)))
        for k in range(int((b - a).length / .26)):
            p = a + dirv * (.2 + k * .26) - nn * .2
            box('wood_dark', None, (.1, .08, .1), frame(p + Vector((0, -.005, 0)), dirv, Vector((0, 1, 0))) @ Euler((0, 0, pi / 4)).to_matrix().to_4x4(), bev=.01)
        tip = b; neck = [tip, tip + Vector((-sx * .18, 0, .22)), tip + Vector((-sx * .42, 0, .3)), tip + Vector((-sx * .62, 0, .22))]
        for p0, p1 in zip(neck, neck[1:]): beam(p0, p1, .26, .13, bev=.03, warp=.004)
        h = neck[-1]
        box('wood_dark', None, (.55, .16, .22), frame(h + Vector((-sx * .18, 0, -.03)), Vector((-sx, 0, -.25)), Vector((0, 1, 0))), bev=.03, seg=2)
        box('wood_dark', None, (.3, .09, .07), frame(h + Vector((-sx * .18, 0, -.15)), Vector((-sx, 0, -.6)), Vector((0, 1, 0))), bev=.02)
        for s2 in (-1, 1):
            box('wood_dark', None, (.05, .04, .26), frame(h + Vector((sx * .02, s2 * .05, .14)), Vector((-sx * .3, s2 * .3, 1)), Vector((0, 1, 0))), bev=.012)

def snow_part(y0, y1, period=MOD, var=0):
    """Lumpy snow sheet over both slopes. The noise wraps every `period` metres along the ridge, so
    snow pieces placed end to end join without a seam. var adds a variant-only pattern that fades to
    nothing at both ends, so variants A/B/C mix freely without the roof looking repeated."""
    bm = bag('snow'); L = (HALF + EAVE) / cos(PITCH); lay = bm.loops.layers.color['Col']
    rr = period / (2 * pi) * 1.2
    for sx in (-1, 1):
        ridge, down = roof_frame(sx); nrm = Vector((sx * sin(PITCH), 0, cos(PITCH)))
        nu, nv = 44, max(8, int((y1 - y0) * 17)); grid = {}
        for i in range(nu + 1):
            for j in range(nv + 1):
                u = .25 + (L - .25) * i / nu; y = y0 + (y1 - y0) * j / nv
                th_ = 2 * pi * y / period
                q = Vector((u * 1.2 + sx * 17, rr * cos(th_), rr * sin(th_)))
                cover = noise.noise(q * .7) * .45 + noise.noise(q * 2.5) * .18 + (u / L) * .7 - .12
                if var:
                    qv = Vector((u * 1.1, y * 1.1, var * 31.7 + sx * 5))
                    cover += (noise.noise(qv * .9) * .5 + noise.noise(qv * 2.7) * .2) * sin(pi * (y - y0) / (y1 - y0))
                th = max(0.0, min(.16, cover * .22)) + noise.noise(q * 6) * .01
                grid[i, j] = (ridge + down * u + Vector((0, y, 0)) + nrm * (.075 + max(th, 0)), cover)
        vs = {k: bm.verts.new(p) for k, (p, c) in grid.items()}
        for i in range(nu):
            for j in range(nv):
                c = [grid[i, j][1], grid[i + 1, j][1], grid[i + 1, j + 1][1], grid[i, j + 1][1]]
                if min(c) > .02:
                    f = bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
                    if sx < 0: f.normal_flip()
                    for l in f.loops: l[lay] = (1, 1, 1, 1)

def p_chimney():
    for k in range(9):
        z = .2 + k * .4
        for (dx, dy, a, b) in ((0, -.32, .9, .26), (0, .32, .9, .26), (-.32, 0, .26, .4), (.32, 0, .26, .4)):
            stone((dx, dy, z), (a + R.uniform(-.04, .04), b, .38), lump=.01)
    box('snow', (0, 0, 3.66), (.98, .98, .08), bev=.04, seg=2)

def p_lantern():
    """Wall lantern, pivot on the wall face at the bracket."""
    beam((0, 0, 0), (0, -.43, 0), .05, .05, m='iron', bev=.008)
    box('iron', (0, -.43, -.25), (.18, .18, .03), bev=.008); box('iron', (0, -.43, -.49), (.2, .2, .03), bev=.008)
    box('glow', (0, -.43, -.37), (.13, .13, .2), bev=.01)
    for a in (-1, 1):
        for b in (-1, 1): box('iron', (a * .08, -.43 + b * .08, -.37), (.015, .015, .24), bev=0)

# ---------------- harbour docks ----------------
DECK_W = 3.0        # dock width (y), sections are MOD long along x; pivot at the left end, centre line, deck top
PILE_D = 3.2        # how far piles reach below the deck

def lathe(m, prof, seg=16, M=None, tint=None, wob=0.0):
    """Surface of revolution about local z from [(r, z), ...] (bottom to top), capped."""
    bm = bag(m); lay = bm.loops.layers.color['Col']; M = M or Matrix()
    tint = tint or (R.uniform(.8, 1.1),) * 3; sd = Vector((R.uniform(0, 50), R.uniform(0, 50), 0))
    rings = []
    for r, z in prof:
        ring = []
        for k in range(seg):
            a = 2 * pi * k / seg; rr = r * (1 + wob * noise.noise(Vector((cos(a) * 2, sin(a) * 2, z * 1.5)) + sd))
            ring.append(bm.verts.new(M @ Vector((rr * cos(a), rr * sin(a), z))))
        rings.append(ring)
    fs = []
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg): fs.append(bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k])))
    fs.append(bm.faces.new(rings[-1])); fs.append(bm.faces.new(rings[0][::-1]))
    for f in fs:
        for l in f.loops: l[lay] = (*tint, 1.0)

def torus(m, c, R0, r, M=None, seg=20, sseg=8, tint=(1, 1, 1)):
    bm = bag(m); lay = bm.loops.layers.color['Col']; M = (M or Matrix()); vs = []
    for i in range(seg):
        a = 2 * pi * i / seg; row = []
        for j in range(sseg):
            b = 2 * pi * j / sseg
            p = Vector(((R0 + r * cos(b)) * cos(a), (R0 + r * cos(b)) * sin(a), r * sin(b)))
            row.append(bm.verts.new(M @ (Vector(c) + p)))
        vs.append(row)
    for i in range(seg):
        for j in range(sseg):
            f = bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % sseg], vs[i][(j + 1) % sseg]))
            for l in f.loops: l[lay] = (*tint, 1.0)

def pile(x, y, top=-.12, r=.17, bottom=-PILE_D):
    """Round log pile, slightly crooked, with a chopped top and weed-dark base."""
    prof = [(r * 1.02, bottom), (r, bottom + .5), (r * .98, top - .3), (r * .96, top - .02), (r * .85, top)]
    lathe('wood_deck', prof, seg=14, M=Matrix.Translation((x, y, 0)) @ Euler((R.uniform(-.03, .03), R.uniform(-.03, .03), R.uniform(0, 3))).to_matrix().to_4x4(),
          tint=(R.uniform(.6, .85),) * 3, wob=.06)

def deck(x0, x1):
    """Planks running across the dock (along y), with gaps, nail heads, under-structure and piles at x0."""
    x = x0
    while x < x1 - .02:
        w = min(R.uniform(.2, .27), x1 - x)
        if x1 - (x + w) < .1: w = x1 - x
        tn = R.uniform(.65, 1.1)
        box('wood_deck', (x + w / 2, R.uniform(-.03, .03), -.035 + R.uniform(-.008, .006)), (w - .014, DECK_W + R.uniform(-.06, .02), .07),
            M=None, bev=.008, seg=2, tint=(tn, tn * .98, tn * .95), warp=.006, cuts=6)
        for yy in (-1.3, 0, 1.3):
            for dx in (-.05, .05): box('iron', (x + w / 2 + dx, yy, .002), (.022, .022, .01), bev=.004)
        x += w
    for yy in (-1.3, 0, 1.3):                       # stringers along the dock
        beam((x0, yy, -.17), (x1, yy, -.17), .16, .2, m='wood_deck', pin=True)
    beam((x0, -DECK_W / 2 - .05, -.36), (x0, DECK_W / 2 + .05, -.36), .22, .24, m='wood_deck', warp=.004)  # cap beam on the piles
    for yy in (-1.4, 1.4): pile(x0, yy, top=-.48)
    for s in (-1, 1):                               # fender logs along both edges
        beam((x0, s * (DECK_W / 2 + .07), -.12), (x1, s * (DECK_W / 2 + .07), -.12), .14, .16, m='wood_deck', bev=.04, warp=.01, pin=True)
    # cross bracing between the piles
    beam((x0 + .05, -1.4, -.6), (x0 + .05, 1.4, -2.1), .1, .14, m='wood_deck', warp=.004)

def p_dock(): deck(0, MOD)

def p_dock_end():
    """Dock section with the end closed: piles and cap at both ends, a curb log across the end and two
    mooring posts with rope."""
    deck(0, MOD)
    beam((MOD, -DECK_W / 2 - .05, -.36), (MOD, DECK_W / 2 + .05, -.36), .22, .24, m='wood_deck', warp=.004)
    for yy in (-1.4, 1.4): pile(MOD, yy, top=-.48)
    beam((MOD + .06, -DECK_W / 2 - .1, -.12), (MOD + .06, DECK_W / 2 + .1, -.12), .14, .16, m='wood_deck', bev=.04, warp=.01)
    for yy in (-1.2, 1.2): bollard(MOD - .25, yy)

def bollard(x, y, h=.85):
    pile(x, y, top=h, r=.15, bottom=-1.0)
    for k in range(3):   # rope wraps
        torus('rope', (0, 0, 0), .16, .028, M=Matrix.Translation((x, y, h - .25 - k * .07)) @ Euler((R.uniform(-.1, .1), R.uniform(-.1, .1), 0)).to_matrix().to_4x4())

def p_mooring(): bollard(0, 0)

def p_dock_steps():
    """Steps from the deck edge down toward the water, 1.2 m wide, leaving the -y side at deck height 0."""
    n = 6; rise, run = .22, .3
    for k in range(n):
        z = -rise * (k + 1); y = -DECK_W / 2 - .1 - run * k - run / 2
        tn = R.uniform(.7, 1.05)
        box('wood_deck', (0, y, z + .03), (1.2, run - .02, .06), bev=.008, seg=2, tint=(tn,) * 3, warp=.004, cuts=4)
    for s in (-1, 1):
        beam((s * .64, -DECK_W / 2 - .05, -.02), (s * .64, -DECK_W / 2 - .1 - run * n - .1, -rise * n - .2), .08, .26, m='wood_deck', warp=.004)
        pile(s * .7, -DECK_W / 2 - .1 - run * n, top=-rise * n - .1, r=.13)

def p_crate():
    s = .7
    for k in range(4):   # slats on each side
        for ax in range(2):
            for sg in (-1, 1):
                c = [0, 0, (k + .5) * s / 4]; c[ax] = sg * s / 2
                sz = [s, s, s / 4 - .012]; sz[ax] = .03
                box('wood_deck', tuple(c), tuple(sz), bev=.006, tint=(R.uniform(.8, 1.15),) * 3)
    box('wood_deck', (0, 0, s - .015), (s - .02, s - .02, .03), bev=.006, cuts=3)
    for ax in range(2):
        for sg in (-1, 1):
            for e in (-1, 1):
                c = [0, 0, s / 2]; c[ax] = sg * (s / 2 + .015); c[1 - ax] = e * (s / 2 - .04)
                sz = [.07, .07, s]; sz[ax] = .03
                box('wood_dark', tuple(c), tuple(sz), bev=.008)

def p_barrel():
    h = 1.0; prof = [(.3 + .07 * sin(pi * k / 10), h * k / 10) for k in range(11)]
    lathe('wood_door', prof, seg=24, wob=.01)
    for z in (.12, .3, .7, .88):
        r = .3 + .07 * sin(pi * z / h) + .006
        torus('iron', (0, 0, z), r, .012, seg=28, sseg=6)
    lathe('wood_door', [(.3, h - .02), (.3, h - .01)], seg=24)

PIECES = [
    ('HB_Wall_Ground_2m', lambda: p_ground('plain')),
    ('HB_Wall_Ground_Window_2m', lambda: p_ground('window')),
    ('HB_Wall_Ground_Door_2m', lambda: p_ground('door')),
    ('HB_Wall_Upper_2m', lambda: p_upper('plain')),
    ('HB_Wall_Upper_Window_2m', lambda: p_upper('window')),
    ('HB_Wall_Upper_Jetty_2m', lambda: p_upper('plain', True)),
    ('HB_Wall_Upper_Jetty_Window_2m', lambda: p_upper('window', True)),
    ('HB_Corner_Ground', lambda: p_corner('ground')),
    ('HB_Corner_Upper', lambda: p_corner('upper')),
    ('HB_Corner_Upper_Jetty_L', lambda: p_corner('upper', -1)),
    ('HB_Corner_Upper_Jetty_R', lambda: p_corner('upper', 1)),
    ('HB_Gable_Front_6m', lambda: p_gable(True)),
    ('HB_Gable_Back_6m', lambda: p_gable(False)),
    ('HB_Roof_2m', p_roof),
    ('HB_Roof_End_1m', p_roof_end),
    ('HB_Roof_Snow_2m_A', lambda: snow_part(0, MOD, var=1)),
    ('HB_Roof_Snow_2m_B', lambda: snow_part(0, MOD, var=2)),
    ('HB_Roof_Snow_2m_C', lambda: snow_part(0, MOD, var=3)),
    ('HB_Roof_End_Snow_1m', lambda: snow_part(-END, 0)),
    ('HB_Chimney', p_chimney),
    ('HB_Lantern', p_lantern),
    ('HB_Dock_2m', p_dock),
    ('HB_Dock_End_2m', p_dock_end),
    ('HB_Dock_Steps', p_dock_steps),
    ('HB_Mooring_Post', p_mooring),
    ('HB_Crate', p_crate),
    ('HB_Barrel', p_barrel),
]

# ---------------- materials ----------------
MATS = {
    'stone': ms_mat('M_Stone_Megascans', 'te0kfe0g', .9),
    'wood_v': mat('M_Wood_Dark_V', (.075, .055, .042), .72, grain=(6, 6, .25), bump=.35, scale=4),
    'wood_dark': mat('M_Wood_Dark', (.07, .052, .04), .7, grain=(1.2, 1.2, 1.2), bump=.3, scale=5),
    'wood_door': mat('M_Wood_Door', (.12, .07, .04), .65, grain=(6, 6, .25), bump=.3, scale=4),
    'shingle': mat('M_Shingle', (.055, .062, .075), .62, bump=.35, scale=9),
    'snow': ms_mat('M_Snow_Megascans', 'uekmbi2dy', 2.0, sss=.1),
    'wood_deck': mat('M_Wood_Deck', (.16, .145, .125), .78, grain=(1.5, 6, 1.5), bump=.4, scale=4),
    'rope': mat('M_Rope', (.42, .34, .22), .85, bump=.5, scale=40),
    'iron': mat('M_Iron', (.04, .04, .045), .5, metal=.8, bump=.2),
    'glow': mat('M_Glow', (.9, .55, .25), .4, emit=(1.0, .55, .22)),
}

def build(name, fn):
    """Run a piece builder into fresh bags and make ONE object with a material slot per bag."""
    BAGS.clear(); seed(name); fn()
    me = bpy.data.meshes.new(name); big = bmesh.new(); big.loops.layers.color.new('Col')
    slots = []
    for mname, bm in BAGS.items():
        tmp = bpy.data.meshes.new('t'); bm.to_mesh(tmp); bm.free()
        idx = len(slots); slots.append(mname)
        for p in tmp.polygons: p.material_index = idx
        big.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    big.to_mesh(me); big.free()
    for m in slots: me.materials.append(MATS[m])
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    if 'Snow' in name:   # give the snow sheet thickness and a soft surface
        so_ = o.modifiers.new('sol', 'SOLIDIFY'); so_.thickness = .05; so_.offset = -1
        sb = o.modifiers.new('sub', 'SUBSURF'); sb.levels = 2; sb.render_levels = 2
    return o

os.makedirs(OUTDIR + '/fbx', exist_ok=True)
objs = {}
manifest = []
for name, fn in PIECES:
    o = build(name, fn); objs[name] = o
    dims = [round(v * 100) for v in o.dimensions]
    manifest.append({'name': name, 'tris': sum(len(p.vertices) - 2 for p in o.data.polygons), 'size_cm': dims,
                     'slots': [m.name for m in o.data.materials]})
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath='%s/fbx/%s.fbx' % (OUTDIR, name), use_selection=True, object_types={'MESH'},
                             use_mesh_modifiers=True, mesh_smooth_type='FACE', axis_forward='-Y', axis_up='Z',
                             bake_space_transform=False, add_leaf_bones=False)
    print(name, manifest[-1]['tris'], dims, flush=True)
json.dump(manifest, open(OUTDIR + '/fbx/manifest.json', 'w'), indent=1)
if NO_RENDER: sys.exit(0)

# ---------------- assemble the 6 x 8 m test house from the pieces only ----------------
def put(name, x, y, z=0.0, rot=0.0):
    src = objs[name]; o = bpy.data.objects.new(name + '_i', src.data); sc.collection.objects.link(o)
    o.location = (x, y, z); o.rotation_euler = (0, 0, radians(rot))
    for m in src.modifiers:
        n = o.modifiers.new(m.name, m.type)
        for k in ('thickness', 'offset', 'levels', 'render_levels'):
            if hasattr(m, k): setattr(n, k, getattr(m, k))
    return o
for o in objs.values(): o.hide_render = True; o.hide_viewport = True
HX, HY = 3.0, 4.0
front_g = ['HB_Wall_Ground_Window_2m', 'HB_Wall_Ground_Door_2m', 'HB_Wall_Ground_Window_2m']
front_u = ['HB_Wall_Upper_Jetty_Window_2m', 'HB_Wall_Upper_Jetty_2m', 'HB_Wall_Upper_Jetty_Window_2m']
side_g = ['HB_Wall_Ground_2m', 'HB_Wall_Ground_Window_2m', 'HB_Wall_Ground_2m', 'HB_Wall_Ground_Window_2m']
side_u = ['HB_Wall_Upper_2m', 'HB_Wall_Upper_Window_2m', 'HB_Wall_Upper_Window_2m', 'HB_Wall_Upper_2m']
for i in range(3):
    put(front_g[i], -HX + 2 * i, -HY); put(front_u[i], -HX + 2 * i, -HY, F1)
    put('HB_Wall_Ground_2m', HX - 2 * i, HY, rot=180); put('HB_Wall_Upper_2m', HX - 2 * i, HY, F1, rot=180)
for i in range(4):
    put(side_g[i], HX, -HY + 2 * i, rot=90); put(side_u[i], HX, -HY + 2 * i, F1, rot=90)
    put(side_g[3 - i], -HX, HY - 2 * i, rot=-90); put(side_u[3 - i], -HX, HY - 2 * i, F1, rot=-90)
for (x, y) in ((-HX, -HY), (HX, -HY), (-HX, HY), (HX, HY)):
    put('HB_Corner_Ground', x, y, rot=0 if y < 0 else 180)
put('HB_Corner_Upper', -HX, HY, F1); put('HB_Corner_Upper', HX, HY, F1)
put('HB_Corner_Upper_Jetty_L', -HX, -HY, F1); put('HB_Corner_Upper_Jetty_R', HX, -HY, F1)
put('HB_Gable_Front_6m', 0, -HY - JET, TOP); put('HB_Gable_Back_6m', 0, HY, TOP, rot=180)
for i in range(4):
    put('HB_Roof_2m', 0, -HY + 2 * i, TOP); put('HB_Roof_Snow_2m_' + 'ABCA'[i], 0, -HY + 2 * i, TOP)
put('HB_Roof_End_1m', 0, -HY, TOP); put('HB_Roof_End_Snow_1m', 0, -HY, TOP)
put('HB_Roof_End_1m', 0, HY, TOP, rot=180); put('HB_Roof_End_Snow_1m', 0, HY, TOP, rot=180)
put('HB_Chimney', 1.2, 1.9, RH + TOP - 3.4)
put('HB_Lantern', .95, -HY - .02, 2.75)
# a dock running out from the shore in front of the house, to the left of the path
for i in range(4): put('HB_Dock_2m' if i < 3 else 'HB_Dock_End_2m', -4.2, -9.0 - 2 * i, 0, rot=-90)
put('HB_Dock_Steps', -4.2 + 0, -13.0, 0, rot=-90)
put('HB_Mooring_Post', -2.4, -11.0, 0)
put('HB_Crate', -4.8, -10.2, 0, rot=12); put('HB_Crate', -4.7, -10.25, .7, rot=-20)
put('HB_Barrel', -3.5, -9.8, 0); put('HB_Barrel', -3.6, -12.3, 0, rot=40)

# ground (render only, not part of the kit)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=40, location=(0, -6, 0))
g = bpy.context.object
for v in g.data.vertices:
    q = Vector((v.co.x * .35, v.co.y * .35, 0))
    path = math.exp(-((v.co.x) ** 2) / 1.2) * (1 if v.co.y + 6 < -3.5 else 0)
    wy = v.co.y - 6   # world y (the grid sits at y = -6)
    edge = -8.3 + noise.noise(Vector((v.co.x * .18, 3.3, 0))) * 1.6
    shore = min(1.0, max(0.0, (edge - wy) / 1.6)) ** 1.4   # land until y = -8, then a bank down into the water
    v.co.z = noise.noise(q) * .12 + noise.noise(q * 4) * .03 - path * .06 * (1 - shore) - shore * 2.6
ca = g.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
for d in ca.data: d.color = (1, 1, 1, 1)
g.data.materials.append(MATS['snow'])
for p in g.data.polygons: p.use_smooth = True
BAGS.clear(); seed('shore')   # boulders along the bank (render only)
for k in range(70):
    x = R.uniform(-19, 19)
    if abs(x + 4.2) < 1.9: continue
    e = -8.3 + noise.noise(Vector((x * .18, 3.3, 0))) * 1.6
    sz = R.uniform(.5, 1.4)
    stone((x, e - R.uniform(.3, 1.4), -R.uniform(.5, 1.1)), (sz * R.uniform(.9, 1.5), sz, sz * R.uniform(.6, .9)), rot=(R.uniform(-.3, .3), R.uniform(-.3, .3), R.uniform(0, 3)), lump=.04, round_=.12, res=.2)
me_ = bpy.data.meshes.new('rocks'); bm_ = BAGS['stone']; bm_.to_mesh(me_); bm_.free(); BAGS.clear()
ro = bpy.data.objects.new('rocks', me_); sc.collection.objects.link(ro); me_.materials.append(MATS['stone'])
for p_ in me_.polygons: p_.use_smooth = True
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, -25, -1.2)); wat = bpy.context.object
wm = bpy.data.materials.new('Water'); wm.use_nodes = True; wb = wm.node_tree.nodes['Principled BSDF']
wb.inputs['Base Color'].default_value = (.01, .025, .03, 1); wb.inputs['Roughness'].default_value = .06
wn = wm.node_tree.nodes.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 3
bp_ = wm.node_tree.nodes.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = .08
wm.node_tree.links.new(wn.outputs['Fac'], bp_.inputs['Height']); wm.node_tree.links.new(bp_.outputs['Normal'], wb.inputs['Normal'])
wat.data.materials.append(wm)

w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (.42, .5, .62, 1); bg.inputs['Strength'].default_value = .55; sc.world = w
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 1.6; sun.angle = radians(12); sun.color = (.82, .88, 1.0)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (radians(52), radians(10), radians(-150))
for p, e in (((.0, -HY - 1.2, 1.6), 60), ((.95, -HY - .9, 2.3), 25)):
    l = bpy.data.lights.new('warm', 'POINT'); l.energy = e; l.color = (1, .6, .3); l.shadow_soft_size = .3
    lo = bpy.data.objects.new('warm', l); sc.collection.objects.link(lo); lo.location = p
cam = bpy.data.cameras.new('c'); cam.lens = 26; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
CAM = os.environ.get('CAM', 'front')
co.location = {'front': (-9.0, -16.5, 2.2), 'back': (12.0, 14.0, 4.0), 'dock': (-13.5, -21.0, 3.2)}[CAM]
d = (Vector((-1.5, -6, 3.2)) if CAM == 'dock' else Vector((0.3, 0, 6.2))) - co.location; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = (1600, 1200) if CAM in ('front', 'dock') else (900, 675)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = OUTDIR + '/harbour_kit_house%s.png' % ('' if CAM == 'front' else '_' + CAM)
bpy.ops.render.render(write_still=True)
