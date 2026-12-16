"""Dwarf harbour INTERIOR kit, shared helpers (copied from the approved harbour kit so pieces match its
look: same box/stone/beam/masonry/lathe helpers, same procedural stand-in materials, same 2 m module)."""
import bpy, bmesh, math, random, sys, os, json, zlib
from math import sin, cos, tan, pi, sqrt, radians
from mathutils import Vector, Matrix, Euler, noise

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUTDIR = args[0] if args and not args[0].startswith('--') else '/tmp/ikit/out'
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

def beam(a, b, w, d, m='wood_dark', bev=0.012, warp=0.006, pin=False, seg=2):
    a, b = Vector(a), Vector(b); L = (b - a).length; dirv = (b - a) / L
    up = Vector((0, 0, 1)) if abs(dirv.z) < .9 else Vector((1, 0, 0))
    side = dirv.cross(up).normalized()
    box(m, None, (L, w, d), frame((a + b) / 2, dirv, side), bev=bev, seg=seg, warp=warp, cuts=max(1, int(L / 0.4)), pin=pin)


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
STAND_IN = {'te0kfe0g': (.2, .19, .18), 'vhogcgc': (.17, .165, .16)}
MS = os.environ.get('MEGASCANS', '/mnt/user-data/uploads/TenebrisUE 5.9/SourceArt/DwarfKit/megascans/')
def ms_mat(name, code, tile, tintmul=True, sss=0.):
    """Megascans surface, box-projected in object space (meters), DirectX normal flipped to OpenGL."""
    if not os.path.exists(MS + 'T_%s_4K_B.png' % code):   # textures are on Gabe's PC only: stand-in in the cloud
        return mat(name, STAND_IN.get(code, (.2, .2, .2)), .85, bump=.5, scale=7, grain=(2, 2, 2))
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
def masonry(u0, u1, z0, z1, yc, depth, holes=(), ch=(.26, .38), ln=(.4, .85), m='stone', tide=None, lump=.014, rot_ax='x', res=.15):
    """Coursed rubble wall along x (or along y with rot_ax='y'): courses of worked stones of varying height,
    stones clipped around holes [(a, b, lo(u), hi(u))]. tide: z below which stones get darker and greener."""
    z = z0
    while z < z1 - .03:
        h = min(R.uniform(*ch), z1 - z)
        if z1 - (z + h) < .12: h = z1 - z
        # which u are free for this course
        step = .02; free = []
        u = u0
        while u < u1 - 1e-6:
            um = u + step / 2; blocked = False
            for ha, hb, lo, hi in holes:
                if ha <= um <= hb and lo(um) < z + h - .01 and hi(um) > z + .01: blocked = True; break
            if free and not blocked and abs(free[-1][1] - u) < 1e-6: free[-1][1] = u + step
            elif not blocked: free.append([u, u + step])
            u += step
        for a, b in free:
            b = min(b, u1); x = a
            if rot_ax == 'x': box(m, ((a + b) / 2, yc, z + h / 2), (b - a, depth * .8, h), bev=0, tint=(.28, .27, .26))   # mortar core: no see-through gaps
            else: box(m, (yc, (a + b) / 2, z + h / 2), (depth * .8, b - a, h), bev=0, tint=(.28, .27, .26))
            while x < b - .03:
                L = min(R.uniform(*ln), b - x)
                if b - (x + L) < .18: L = b - x
                c = (x + L / 2, yc + R.uniform(-.012, .012), z + h / 2)
                s = (L - .004, depth, h - .004)
                if rot_ax == 'y': c = (yc + R.uniform(-.012, .012), x + L / 2, z + h / 2); s = (depth, L - .004, h - .004)
                bm = bag(m); nf = len(bm.faces)
                stone(c, s, m=m, lump=lump, chips=.032, round_=.02, rot=(0, 0, R.uniform(-.015, .015)), res=res)
                if tide is not None and z + h / 2 < tide:
                    bm.faces.ensure_lookup_table(); lay = bm.loops.layers.color['Col']
                    k = min(1.0, (tide - z - h / 2) / 1.2)
                    for f in bm.faces[nf:]:
                        for l in f.loops:
                            r_, g_, b_, _ = l[lay]; l[lay] = (r_ * (1 - .45 * k), g_ * (1 - .3 * k), b_ * (1 - .5 * k), 1)
                x += L
        z += h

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



# ---------------- fitted fieldstone: irregular polygon stones that touch each other ----------------
def _clip(poly, nx, nz, c):
    """Keep the part of a polygon where nx*u + nz*v <= c (Sutherland-Hodgman)."""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        dp = nx * p[0] + nz * p[1] - c; dq = nx * q[0] + nz * q[1] - c
        if dp <= 0: out.append(p)
        if (dp < 0 < dq) or (dq < 0 < dp):
            t = dp / (dp - dq); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out

def _area_centroid(poly):
    a = cx_ = cy_ = 0.0
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]; w = p[0] * q[1] - q[0] * p[1]
        a += w; cx_ += (p[0] + q[0]) * w; cy_ += (p[1] + q[1]) * w
    if abs(a) < 1e-9: return 0.0, (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    return abs(a) / 2, (cx_ / (3 * a), cy_ / (3 * a))

def _inside_convex(poly, p):
    s = 0
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        cr = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        if cr != 0:
            if s and (cr > 0) != (s > 0): return False
            s = cr
    return True

def _edge_dist(poly, p):
    best = 9.0
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        ex, ey = b[0] - a[0], b[1] - a[1]; L2 = ex * ex + ey * ey or 1e-9
        t = max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / L2))
        best = min(best, math.hypot(p[0] - a[0] - t * ex, p[1] - a[1] - t * ey))
    return best

def _inside_poly(poly, p):
    inside = False; n = len(poly)
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: inside = not inside
    return inside

def _stone_prism(poly, depth, step=.045, ring=.02, rings=5):
    """Prism of a polygon whose big faces are built as concentric rings (inset faces) with dense, even quads near the joints, where the
    surface curves. A plain triangle fan has no points inside, so a domed face would show crease lines along its diagonals."""
    pts = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]; L = math.hypot(q[0] - p[0], q[1] - p[1]); n = max(1, int(L / step))
        for k in range(n): pts.append((p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n))
    t = bmesh.new(); n = len(pts)
    lo = [t.verts.new((p[0], p[1], -depth / 2)) for p in pts]; hi = [t.verts.new((p[0], p[1], depth / 2)) for p in pts]
    top = t.faces.new(hi); bot = t.faces.new(lo[::-1])
    for i in range(n): t.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    inr = min(_edge_dist(poly, _area_centroid(poly)[1]), .4)
    th = min(ring, inr / (rings + 1))
    for f in (top, bot):
        cur = f
        for _ in range(rings):
            if th < .004: break
            r = bmesh.ops.inset_region(t, faces=[cur], thickness=th, depth=0, use_even_offset=True, use_boundary=True)
            cur = r['faces'][0]
    cen = _area_centroid(poly)[1]
    for v in t.verts:    # an inset can overshoot on a thin stone: pull any point that left the outline back inside
        p = (v.co.x, v.co.y)
        if not _inside_poly(poly, p) and _edge_dist(poly, p) > 1e-4:
            for _ in range(12):
                p = (cen[0] + (p[0] - cen[0]) * .85, cen[1] + (p[1] - cen[1]) * .85)
                if _inside_poly(poly, p): break
            v.co.x, v.co.y = p
    bmesh.ops.triangulate(t, faces=t.faces[:])
    return t


def _smooth_faces(t, depth, passes=2):
    """Relax the heights of a stone's big faces so the dome is smooth (triangle fans would otherwise leave crease lines)."""
    big = [v for v in t.verts if abs(v.co.z) > depth / 2 - .5 * depth * .5]
    bset = set(big)
    for _ in range(passes):
        new = {}
        for v in big:
            nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in bset]
            if nb and any(e for e in v.link_edges if len(e.link_faces) == 2):
                new[v] = sum(n.co.z for n in nb) / len(nb)
        for v, z in new.items():
            if len([e for e in v.link_edges if e.other_vert(v) in bset]) >= 3: v.co.z = v.co.z * .4 + z * .6

def _chaikin(poly, k=1, keep=.25):
    """Cut the corners of a polygon k times so stones are rounded rocks, not faceted cells."""
    for _ in range(k):
        out = []
        for i, p in enumerate(poly):
            q = poly[(i + 1) % len(poly)]
            out.append((p[0] * (1 - keep) + q[0] * keep, p[1] * (1 - keep) + q[1] * keep)); out.append((p[0] * keep + q[0] * (1 - keep), p[1] * keep + q[1] * (1 - keep)))
        poly = out
    return poly

def _softedge(poly, p, pw=3.0):
    """Smooth distance to the polygon's edges (a soft minimum: no creases along the stone's middle, unlike the plain minimum)."""
    tot = 0.0
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        ex, ey = b[0] - a[0], b[1] - a[1]; L2 = ex * ex + ey * ey or 1e-9
        t = max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / L2))
        d = math.hypot(p[0] - a[0] - t * ex, p[1] - a[1] - t * ey)
        tot += 1.0 / (d + 1e-4) ** pw
    return tot ** (-1.0 / pw)

def rubble_cells(u0, u1, v0, v1, ch=(.26, .48), ln=(.34, .9), wander=.035):
    """Hand-laid rubble: courses of different heights that wander up and down, stones of different lengths (a few long throughs),
    every joint shared between neighbours so stones touch. Returns polygons (lists of (u, v))."""
    cells = []; z = v0; k = 0
    def bound(zb, x, ph):   # a course boundary wanders smoothly along its length
        return zb + wander * (math.sin(x * 3.1 + ph) * .7 + math.sin(x * 7.3 + ph * 2) * .3)
    phases = {}
    rows = []
    while z < v1 - 1e-6:
        h = min(R.uniform(*ch), v1 - z)
        if v1 - (z + h) < .2: h = v1 - z
        rows.append((z, z + h)); z += h
    for (za, zb) in rows:
        pa = phases.setdefault(za, R.uniform(0, 6.3)); pb = phases.setdefault(zb, R.uniform(0, 6.3))
        x = u0; xs = [u0]
        while x < u1 - 1e-6:
            L = R.uniform(*ln) if R.random() > .12 else R.uniform(1.0, 1.4)
            x = min(x + L, u1)
            if u1 - x < .28: x = u1
            xs.append(x)
        tl = [R.uniform(-.045, .045) for _ in xs]   # each vertical joint leans a little
        for i in range(len(xs) - 1):
            xa, xb = xs[i], xs[i + 1]
            def lo(x): return v0 if abs(za - v0) < 1e-6 else bound(za, x, pa)
            def hi(x): return v1 if abs(zb - v1) < 1e-6 else bound(zb, x, pb)
            xa_t = xa + (tl[i] if 0 < i else 0); xb_t = xb + (tl[i + 1] if i + 1 < len(xs) - 1 else 0)
            bot = [(xa + (xa_t - xa) * 0, lo(xa))] + [(xa + (xb - xa) * f, lo(xa + (xb - xa) * f)) for f in (.5,)] + [(xb, lo(xb))]
            top = [(xb_t, hi(xb))] + [(xa_t + (xb_t - xa_t) * .5, hi((xa + xb) / 2))] + [(xa_t, hi(xa))]
            cells.append(bot + top)
    return cells

def voronoi_cells(u0, u1, v0, v1, sx, sv, jit=.36, power=True, periodic=False):
    """Irregular flagstones: cells of a jittered grid with random sizes (a power diagram: big and small stones mixed).
    periodic=True repeats the seeds around the rectangle so tiles that butt together continue each other's joints."""
    seeds = []
    nu = max(1, round((u1 - u0) / sx)); nv = max(1, round((v1 - v0) / sv)); du = (u1 - u0) / nu; dv = (v1 - v0) / nv
    for j in range(nv):
        for i in range(nu):
            off = (R.uniform(-.5, .5) * du * .5) if j % 2 else 0
            r = R.uniform(.7, 1.3) * min(du, dv) * .5
            seeds.append((u0 + (i + .5) * du + off + R.uniform(-jit, jit) * du, v0 + (j + .5) * dv + R.uniform(-jit, jit) * dv * .9, r * r))
    allseeds = list(seeds)
    if periodic:
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                if ox or oy: allseeds += [(x + ox * (u1 - u0), y + oy * (v1 - v0), w) for x, y, w in seeds]
    cells = []
    for s in seeds:
        poly = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for o in allseeds:
            if o is s or (o[0] - s[0]) ** 2 + (o[1] - s[1]) ** 2 > (2.4 * max(du, dv)) ** 2: continue
            nx, nz = o[0] - s[0], o[1] - s[1]
            c = ((o[0] ** 2 + o[1] ** 2 - s[0] ** 2 - s[1] ** 2) + (s[2] - o[2] if power else 0)) / 2
            poly = _clip(poly, nx, nz, c)
            if len(poly) < 3: break
        if len(poly) >= 3: cells.append(poly)
    return cells

def fieldstone(m, to_world, u0, u1, v0, v1, depth, hole=None, outer=None, style='rubble', sx=.42, sv=.32, gap=.008, dome=.035, faces=(1, 1),
               cuts=5, tone=(.7, 1.1), tilt=0.0, periodic=False, rim_flush=True):
    """Fill the rectangle u0..u1 x v0..v1 with fitted stones. style 'rubble' = hand-laid wandering courses of rounded stones;
    'flag' = irregular flagstones (power-diagram cells). Each stone is a prism `depth` thick, corners rounded, faces domed with a soft
    falloff to the joints, optionally tilted (floors), so joints are narrow and deep and the wall has real relief.
    `to_world(u, v, w)` places the wall in the piece; `hole` is a convex polygon left open; `outer` clips to a convex outline;
    `faces` = (front, back) says which faces are domed."""
    cells = rubble_cells(u0, u1, v0, v1) if style == 'rubble' else voronoi_cells(u0, u1, v0, v1, sx, sv, periodic=periodic)
    bm = bag(m); lay = bm.loops.layers.color['Col']
    sd = Vector((R.uniform(0, 99), R.uniform(0, 99), R.uniform(0, 99)))
    final = []
    for poly in cells:
        if outer:
            for i, a in enumerate(outer):
                b = outer[(i + 1) % len(outer)]; nx, nz = b[1] - a[1], -(b[0] - a[0]); c0 = nx * a[0] + nz * a[1]
                ox = sum(p[0] for p in outer) / len(outer); oz = sum(p[1] for p in outer) / len(outer)
                if nx * ox + nz * oz > c0: nx, nz, c0 = -nx, -nz, -c0
                poly = _clip(poly, nx, nz, c0)
                if len(poly) < 3: break
            if len(poly) < 3: continue
        if hole and any(_inside_convex(hole, p) for p in poly):
            # polygon minus a convex hole: peel off the part outside each hole edge in turn (every piece is kept, none overlap)
            hcx = sum(p[0] for p in hole) / len(hole); hcz = sum(p[1] for p in hole) / len(hole); rem = poly
            for i, a in enumerate(hole):
                if len(rem) < 3: break
                b = hole[(i + 1) % len(hole)]; nx, nz = b[1] - a[1], -(b[0] - a[0]); c0 = nx * a[0] + nz * a[1]
                if nx * hcx + nz * hcz > c0: nx, nz, c0 = -nx, -nz, -c0      # outward normal of the hole edge
                piece = _clip(rem, -nx, -nz, -c0)                               # outside this edge
                if len(piece) >= 3: final.append(piece)
                rem = _clip(rem, nx, nz, c0)                                    # inside this edge: keep peeling
        else:
            final.append(poly)
    for poly in final:
        area, cen = _area_centroid(poly)
        if area < .005: continue
        if hole and _inside_convex(hole, cen): continue
        # leave a joint: pull corners toward the middle, then round the corners
        small = []
        for p in poly:
            dx, dz = cen[0] - p[0], cen[1] - p[1]; l = math.hypot(dx, dz) or 1
            small.append((p[0] + dx * min(gap / l, .3), p[1] + dz * min(gap / l, .3)))
        poly = _chaikin(small, 1 if len(small) > 5 else 2, keep=.22)
        t = _stone_prism(poly, depth)
        dm = dome * R.uniform(.7, 1.3); sz = min(1.0, math.sqrt(area) / .35)
        td = (R.uniform(-1, 1), R.uniform(-1, 1)); ta = tilt * R.uniform(-1, 1)
        for v in t.verts:
            if abs(abs(v.co.z) - depth / 2) < 1e-6:
                e = _softedge(poly, (v.co.x, v.co.y)); k = min(1.0, e / (.06 + .035 * sz)); k = k * k * (3 - 2 * k)
                nz_ = .65 + .45 * noise.noise(Vector((v.co.x * 7, v.co.y * 7, v.co.z * 3)) + sd) + .12 * noise.noise(Vector((v.co.x * 29, v.co.y * 29, 0)) + sd)
                side = 1 if v.co.z > 0 else -1
                if faces[0 if side > 0 else 1]: v.co.z += side * dm * k * nz_
                v.co.z += (td[0] * (v.co.x - cen[0]) + td[1] * (v.co.y - cen[1])) * ta * (1 if side > 0 else 0)
        _smooth_faces(t, depth)
        tn = R.uniform(*tone); tint = (tn * R.uniform(.96, 1.04), tn * R.uniform(.96, 1.03), tn * R.uniform(.92, 1.0))
        vm = {v: bm.verts.new(to_world(v.co.x, v.co.y, v.co.z)) for v in t.verts}
        fs = []
        for f in t.faces:
            try: nf = bm.faces.new([vm[v] for v in f.verts])
            except ValueError: continue
            fs.append(nf)
            for l in nf.loops: l[lay] = (*tint, 1.0)
        bmesh.ops.recalc_face_normals(bm, faces=fs)
        t.free()

def cut_stone(m, to_world, poly, depth, dome=.025, gap=.007, tone=(.75, 1.05), cuts=4):
    """One hand-cut stone (voussoir, jamb stone, lintel) from a quad or polygon in wall coordinates: rounded, domed, touching neighbours."""
    fieldstone_poly(m, to_world, poly, depth, dome, gap, tone, cuts)

def fieldstone_poly(m, to_world, poly, depth, dome, gap, tone, cuts):
    bm = bag(m); lay = bm.loops.layers.color['Col']; sd = Vector((R.uniform(0, 99), R.uniform(0, 99), R.uniform(0, 99)))
    area, cen = _area_centroid(poly)
    small = []
    for p in poly:
        dx, dz = cen[0] - p[0], cen[1] - p[1]; l = math.hypot(dx, dz) or 1
        small.append((p[0] + dx * min(gap / l, .3), p[1] + dz * min(gap / l, .3)))
    poly = _chaikin(small, 1, keep=.18)
    t = _stone_prism(poly, depth)
    for v in t.verts:
        if abs(abs(v.co.z) - depth / 2) < 1e-6:
            e = _softedge(poly, (v.co.x, v.co.y)); k = min(1.0, e / .07); k = k * k * (3 - 2 * k)
            nz_ = .7 + .4 * noise.noise(Vector((v.co.x * 8, v.co.y * 8, v.co.z * 3)) + sd)
            v.co.z += (1 if v.co.z > 0 else -1) * dome * k * nz_
    _smooth_faces(t, depth)
    tn = R.uniform(*tone); tint = (tn * R.uniform(.96, 1.04), tn * R.uniform(.96, 1.03), tn * R.uniform(.92, 1.0))
    vm = {v: bm.verts.new(to_world(v.co.x, v.co.y, v.co.z)) for v in t.verts}; fs = []
    for f in t.faces:
        try: nf = bm.faces.new([vm[v] for v in f.verts])
        except ValueError: continue
        fs.append(nf)
        for l in nf.loops: l[lay] = (*tint, 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=fs); t.free()

def plane_frame(O, eU, eV, away):
    """Frame for a stone panel on any flat plane: origin O, in-plane axes eU, eV (unit), thickness along the normal (pointing away from `away`)."""
    O = Vector(O); eU = Vector(eU).normalized(); eV = Vector(eV).normalized(); n = eU.cross(eV).normalized()
    if n.dot(Vector(away) - O) > 0: n = -n
    O = O - n * .1
    return lambda u, v, w: tuple(O + eU * u + eV * v + n * w)

def wall_frame(yc):   # wall piece: u -> x, v -> z (up), w -> y
    return lambda u, v, w: (u, yc + w, v)
def floor_frame(zc):  # floor tile: u -> x, v -> y, w -> z
    return lambda u, v, w: (u, v, zc + w)

# ---------------- interior kit sizes (m) ----------------
# Same grid as the harbour house: 2 m module, ground storey 0 to 3.2 m, upper storey 3.2 to 5.6 m.
# Partition and stone walls: pivot at the LEFT end, centre of the wall thickness (y = 0), on the floor (z = 0).
# Floor / ceiling tiles: 2 x 2 m, pivot at the -X -Y corner. Furniture and clutter: pivot at the middle of the
# base, on the floor. Rooms grow toward +Y of a wall (the inside of the harbour house walls).
H = F1                      # clear wall height of the ground storey
TH = 0.14                   # timber partition thickness
CEIL = 0.32                 # how far ceiling beams hang below the planking

def rnd(a=.8, b=1.12): return (R.uniform(a, b),) * 3

# ---------- shared bits ----------
def planks_x(x0, x1, y0, y1, z, t=.04, w=.2, m='wood_deck', gap=.004, skip=()):
    """Floor planks running along x between y0 and y1, top at z. skip = [(xa, xb)] x ranges left open."""
    n = max(1, round((y1 - y0) / w)); pw = (y1 - y0) / n
    for i in range(n):
        yc = y0 + (i + .5) * pw
        spans = [(x0, x1)]
        for a, b in skip:
            ns = []
            for s0, s1 in spans:
                if s0 < a: ns.append((s0, min(s1, a)))
                if s1 > b: ns.append((max(s0, b), s1))
            spans = ns
        for s0, s1 in spans:
            if s1 - s0 > .05:
                cut = R.choice((0, 0, 1))
                box(m, ((s0 + s1) / 2, yc, z - t / 2 - R.uniform(0, .004)), (s1 - s0, pw - gap, t), bev=.006, tint=rnd(.72, 1.12), warp=.0025, cuts=int((s1 - s0) / .5), pin=True)
                for sx in ((s0 + .08, s1 - .08) if (s1 - s0) > .3 else ()):   # nail heads at the plank ends
                    box('iron', (sx, yc, z + .001), (.012, .012, .004), bev=.001)

def joist_y(x, y0, y1, ztop, d=.22, w=.14, m='wood_dark'):
    box(m, (x, (y0 + y1) / 2, ztop - d / 2), (w, y1 - y0, d), bev=.012, warp=.004, cuts=int((y1 - y0) / .4), tint=rnd(.75, 1.05), pin=True)

def post(x, y, z0, z1, w=.2, m='wood_dark', chamfer=True):
    box(m, (x, y, (z0 + z1) / 2), (w, w, z1 - z0), bev=.02, seg=2, warp=.003, cuts=3, tint=rnd(.8, 1.1))

def jug(x, y, z, h=.22, r=.075, m='pottery'):
    prof = [(r * .7, 0), (r, h * .3), (r * 1.05, h * .5), (r * .85, h * .8), (r * .55, h * .93), (r * .6, h)]
    lathe(m, prof, seg=14, M=Matrix.Translation((x, y, z)), wob=.02)

def tankard(x, y, z, h=.12, r=.04):
    lathe('wood_door', [(r, 0), (r * 1.05, h * .5), (r * 1.1, h)], seg=12, M=Matrix.Translation((x, y, z)))
    torus('iron', (x, y, z + h * .2), r * 1.02, .004, seg=14, sseg=4); torus('iron', (x, y, z + h * .8), r * 1.08, .004, seg=14, sseg=4)

def bowl(x, y, z, r=.1, m='pottery'):
    lathe(m, [(r * .45, 0), (r * .8, .03), (r, .07), (r * .93, .075)], seg=16, M=Matrix.Translation((x, y, z)))

def candle(x, y, z, flame=True):
    lathe('iron', [(.035, 0), (.035, .012), (.012, .02), (.012, .03), (.02, .035)], seg=10, M=Matrix.Translation((x, y, z)))
    lathe('rope', [(.011, .03), (.011, .11)], seg=8, M=Matrix.Translation((x, y, z)), tint=(1.6, 1.5, 1.2))
    if flame: lathe('glow', [(.007, .11), (.01, .125), (0.0, .15)], seg=8, M=Matrix.Translation((x, y, z)))

# ---------- walls ----------
def hinge_straps(x, z, side, L=.5):
    box('iron', (x + side * L / 2, .0, z), (L, TH + .03, .045), bev=.005)
    for k in range(3): box('iron', (x + side * (.08 + k * L / 3.2), 0, z), (.02, TH + .04, .02), bev=.004)

def bead_run(a, b, r=.012, m='wood_dark', pitch=None):
    """A row of turned beads along a line (a bead-and-reel moulding), for carved edges of beams and mantels."""
    a = Vector(a); b = Vector(b); L = (b - a).length; pitch = pitch or r * 2.3; n = max(2, int(L / pitch)); dv = (b - a).normalized()
    for k in range(n):
        c = a + dv * (L * (k + .5) / n)
        lathe(m, [(r * .3, -r * 1.1), (r * .9, -r * .7), (r, 0), (r * .9, r * .7), (r * .3, r * 1.1)], seg=7, M=Matrix.Translation(c), tint=rnd(.85, 1.1))

def sweep(m, pts, w0, w1, d, tint=None, bev=.25):
    """Smooth timber swept along a polyline: a chamfered rectangular section (w x d) that tapers from w0 to w1; one continuous piece."""
    bm = bag(m); lay = bm.loops.layers.color['Col']; tint = tint or rnd(.8, 1.1); rings = []
    pts = [Vector(p) for p in pts]; n = len(pts)
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.cross(Vector((0, 0, 1)))
        if a.length < .1: a = Vector((1, 0, 0))
        a = a.normalized(); b = a.cross(t).normalized()
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2; h = d / 2; c = min(w, h) * bev * 2
        prof = [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)]
        rings.append([bm.verts.new(p + a * x + b * y) for x, y in prof])
    fs = []
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(8): fs.append(bm.faces.new((r0[k], r0[(k + 1) % 8], r1[(k + 1) % 8], r1[k])))
    fs.append(bm.faces.new(rings[0][::-1])); fs.append(bm.faces.new(rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    for f in fs:
        for l in f.loops: l[lay] = (*tint, 1.0)

def curved_brace(p0, p1, bulge, w, d, m='wood_dark'):
    """Curved timber bracket from p0 to p1, bowed by `bulge` in the plane that holds the bracket and the vertical (a carved knee or
    corbel): one swept piece that tapers toward p1, with a block at each end."""
    p0 = Vector(p0); p1 = Vector(p1); dv = (p1 - p0).normalized()
    axis = dv.cross(Vector((0, 0, 1)))
    if axis.length < .1: axis = Vector((1, 0, 0))
    perp = axis.cross(dv).normalized()
    if perp.z > 0: perp = -perp            # bow downward and outward, like a knee brace under a beam
    pts = [p0 * (1 - k / 12) + p1 * (k / 12) + perp * sin(pi * k / 12) * bulge for k in range(13)]
    sweep(m, pts, w, w * .65, d)
    box(m, tuple(p0), (w * 1.25, d * 1.15, .06), bev=.014, seg=2); box(m, tuple(p1), (w * .85, d * 1.15, .05), bev=.012, seg=2)

def p_partition(kind, hh=H):
    """Timber partition, 2 m: vertical boards on both faces over a frame, battens, window with sill / door frame."""
    cx = MOD / 2; holes = []; top = hh - .14
    if kind == 'window': holes = [hole(cx - .42, cx + .42, 1.05, 2.0)]
    if kind == 'door': holes = [hole(cx - .55, cx + .55, 0, 2.1)]
    board_run(0, MOD, 0, flat(top), y=-TH / 2, holes=holes, bw=.2, out=-1, m='wood_v')
    board_run(0, MOD, 0, flat(top), y=TH / 2, holes=holes, bw=.2, out=1, m='wood_v')
    box('wood_dark', (cx, 0, .05), (MOD, TH + .04, .1), bev=.012, warp=.003, cuts=4, pin=True)                  # skirting rail
    for y, s in ((-TH / 2 - .02, -1), (TH / 2 + .02, 1)):
        box('wood_dark', (cx, y, 1.05 if kind != 'door' else 1.3), (MOD, .035, .09), bev=.008, cuts=4, warp=.003, pin=True) if kind == 'plain' else None
    beam((0, 0, hh - .07), (MOD, 0, hh - .07), TH + .08, .14, pin=True)                                           # top plate
    for x in (.04, MOD - .04): post(x, 0, 0, hh - .14, w=.08, m='wood_dark')
    if kind == 'window':
        for z, d in ((1.05 - .03, 1), (2.0 + .03, 1)):
            box('wood_dark', (cx, 0, z), (.84 + .12, TH + .08, .06), bev=.01)                                   # sill and head
        for s in (-1, 1):
            box('wood_dark', (cx + s * (.42 + .03), 0, 1.525), (.06, TH + .07, .98), bev=.01)
        box('glow', (cx, 0, 1.52), (.84, .01, .95), bev=0)
        for s in (-1, 0, 1): box('iron', (cx + s * .21, 0, 1.52), (.02, .02, .95), bev=.003)
        box('iron', (cx, 0, 1.52), (.84, .02, .02), bev=.003)
    if kind == 'door':
        for s in (-1, 1):
            box('wood_dark', (cx + s * (.55 + .04), 0, 1.07), (.08, TH + .08, 2.14), bev=.012, warp=.002, cuts=3)
        box('wood_dark', (cx, 0, 2.14), (1.3, TH + .1, .12), bev=.014, warp=.002, cuts=3)
        box('wood_dark', (cx, 0, 2.2 + .0), (1.4, TH + .1, .06), bev=.01)
        box('stone', (cx, 0, .02), (1.1, TH + .06, .04), bev=.01, tint=rnd(.8, 1))   # threshold stone
    # shaped pegs in the battens
    for x in (.5, 1.0, 1.5):
        if kind == 'door' and .4 < x < 1.6: continue
        for z in (.5, 2.4): box('iron', (x, -TH / 2 - .045, z), (.016, .012, .016), bev=.003)

def p_door_leaf():
    """Door leaf for the 1.1 x 2.1 opening. Pivot at the hinge edge, on the floor; closed it lies along +x."""
    n = 6; w = 1.1 / n
    for i in range(n):
        box('wood_door', (.04 + (i + .5) * w, 0, 1.04), (w - .006, .045, 2.06), bev=.007, warp=.003, cuts=4, tint=rnd(.75, 1.1))
    for z in (.35, 1.1, 1.75): box('iron', (.55, -.03, z), (1.08, .014, .06), bev=.004)
    for z in (.35, 1.75):
        lathe('iron', [(.03, -.04), (.03, .04)], seg=10, M=Matrix.Translation((.03, 0, z)))
    box('iron', (.95, -.04, 1.0), (.05, .035, .2), bev=.01); box('iron', (.92, -.065, 1.0), (.08, .012, .03), bev=.004)
    box('wood_dark', (.55, .03, 1.05), (1.08, .03, .08), bev=.006, pin=True)

def p_stone_wall(kind, hh=H):
    """Fitted fieldstone partition, 2 m, 45 cm thick (irregular stones that touch, domed faces, narrow joints), timber head plate.
    plain / window / door / arch."""
    cx = MOD / 2; T = .45; top = hh - .16
    hole_poly = None
    if kind == 'window': hole_poly = [(cx - .44, 1.09), (cx + .44, 1.09), (cx + .44, 2.19), (cx - .44, 2.19)]   # the dressed frame sits proud over the stones' edges
    if kind == 'door': hole_poly = [(cx - .8, -.1), (cx + .8, -.1), (cx + .8, 2.3), (cx - .8, 2.3)]
    if kind == 'arch': hole_poly = [(cx - .95, -.1), (cx + .95, -.1)] + [(cx + .95 * cos(a_), 1.7 + .95 * .9 * sin(a_)) for a_ in [k_ * pi / 12 for k_ in range(0, 13)]]
    if hole_poly:
        hx0 = min(p[0] for p in hole_poly); hx1 = max(p[0] for p in hole_poly); hz0 = max(0, min(p[1] for p in hole_poly)); hz1 = max(p[1] for p in hole_poly)
        for (bx0, bx1, bz0, bz1) in ((0, MOD, hz1 - .08, top), (0, max(hx0 + .08, 0), 0, top), (min(hx1 - .08, MOD), MOD, 0, top), (0, MOD, 0, hz0 + .08)):
            if bx1 - bx0 > .01 and bz1 - bz0 > .01: box('stone', ((bx0 + bx1) / 2, 0, (bz0 + bz1) / 2), (bx1 - bx0, T * .7, bz1 - bz0), bev=0, tint=(.42, .4, .38))   # mortar core around the opening
    else: box('stone', (cx, 0, top / 2), (MOD, T * .7, top), bev=0, tint=(.2, .2, .2))   # dark mortar core: nothing can be seen through a joint
    fieldstone('stone', wall_frame(0), 0, MOD, 0, top, T, hole=hole_poly, dome=.04)
    beam((0, 0, hh - .08), (MOD, 0, hh - .08), T + .06, .16, pin=True)
    W_ = wall_frame(0)
    if kind == 'window':
        stone((cx, 0, 2.05 + .1), (1.1, T + .04, .2), lump=.006, round_=.03)
        stone((cx, 0, 1.15 - .06), (1.0, T + .07, .12), lump=.006, round_=.025)
        for s in (-1, 1): stone((cx + s * .44, 0, 1.6), (.12, T + .02, .9), lump=.006, round_=.025)
        box('glow', (cx, .0, 1.6), (.76, .012, .9), bev=0)
        for s in (-1, 0, 1): box('iron', (cx + s * .19, 0, 1.6), (.02, .02, .9), bev=.003)
    if kind == 'door':
        for s in (-1, 1):   # jamb stones stacked tight, alternating long and short through-stones
            z = 0.0; k = 0
            while z < 2.1 - .05:
                h = min(R.uniform(.26, .4), 2.1 - z)
                if 2.1 - (z + h) < .15: h = 2.1 - z
                w0 = .5 + s * .0; wd = .26 + (.1 if k % 2 else 0)
                xa, xb = (cx + s * .57, cx + s * (.57 + wd))
                cut_stone('stone', W_, [(min(xa, xb), z), (max(xa, xb), z), (max(xa, xb), z + h), (min(xa, xb), z + h)], T + .04, dome=.02)
                z += h; k += 1
        cut_stone('stone', W_, [(cx - .88, 2.1), (cx + .88, 2.1), (cx + .84, 2.34), (cx - .84, 2.34)], T + .05, dome=.025)     # dressed lintel
        box('stone', (cx, 0, .02), (1.14, T + .02, .04), bev=.01, tint=rnd(.7, .9))
    if kind == 'arch':
        r_in, r_out, sq, zc = .74, .97, .9, 1.7     # the ring: elliptical (a little flattened), voussoirs cut as true wedges that touch
        n = 11
        for k in range(n):
            a0 = pi * k / n; a1 = pi * (k + 1) / n; ro = r_out + R.uniform(-.03, .02) + (.04 if k == n // 2 else 0)
            def pt(a, r): return (cx + r * cos(a), zc + r * sin(a) * sq)
            am = (a0 + a1) / 2
            poly = [pt(a0, r_in), pt(am, r_in), pt(a1, r_in), pt(a1, ro), pt(am, ro), pt(a0, ro)]
            cut_stone('stone', W_, poly, T + .05, dome=.022, gap=.009)
        for s in (-1, 1):   # jambs up to the springing
            z = 0.0; k = 0
            while z < zc - .02:
                h = min(R.uniform(.27, .4), zc - z)
                if zc - (z + h) < .15: h = zc - z
                wd = .22 + (.04 if k % 2 else 0); xa, xb = cx + s * r_in, cx + s * (r_in + wd)
                cut_stone('stone', W_, [(min(xa, xb), z), (max(xa, xb), z), (max(xa, xb), z + h), (min(xa, xb), z + h)], T + .04, dome=.02)
                z += h; k += 1

def p_wainscot():
    """Panelled wainscot 1.1 m high for the inside of an outer wall: stiles, rails and raised, bevelled panels with a bead moulding.
    Pivot: left end, on the wall's inside face (y = 0), floor."""
    hgt = 1.1
    box('wood_dark', (1, .006, hgt / 2), (MOD, .012, hgt), bev=0, tint=(.5, .5, .5))                                      # backing board behind the panels
    box('wood_dark', (1, .02, .08), (MOD, .04, .16), bev=.01, seg=2, pin=True, cuts=4)                 # skirting
    box('wood_dark', (1, .03, hgt - .035), (MOD, .06, .07), bev=.012, seg=2, pin=True, cuts=4)          # cap rail with a drip edge
    box('wood_dark', (1, .035, hgt - .095), (MOD, .035, .02), bev=.006, pin=True, cuts=4)
    for i in range(4):
        x0 = i * .5 + .06; x1 = (i + 1) * .5 - .06
        box('wood_v', ((x0 + x1) / 2, .018, .6), (x1 - x0, .028, .78), bev=.012, seg=2, warp=.002, tint=rnd(.8, 1.1))       # raised panel
        box('wood_dark', ((x0 + x1) / 2, .03, .6), (x1 - x0 - .08, .012, .7), bev=.006, seg=2, tint=rnd(.7, .95))           # inner field
    for i in range(5):
        box('wood_dark', (i * .5 + (.02 if i == 0 else -.02 if i == 4 else 0), .03, .6), (.05 if 0 < i < 4 else .04, .045, .82), bev=.01, seg=2, cuts=2)   # stiles
    for z in (.19, hgt - .12): box('wood_dark', (1, .03, z), (MOD, .04, .05), bev=.008, pin=True, cuts=4)                   # rails
    for i in range(4): bead_run((i * .5 + .08, .05, hgt - .12), (i * .5 + .42, .05, hgt - .12), r=.007)

def p_pillar():
    """Heavy timber post on a stone foot with knee braces, floor to ceiling beam. Pivot: centre of foot, floor."""
    stone((0, 0, .09), (.46, .46, .18), lump=.006, round_=.04)
    post(0, 0, .17, H - .05, w=.3)
    for k in range(4):   # chamfer stops / carved ring
        box('wood_dark', (0, 0, 1.35 + k * .03), (.34, .34, .02), bev=.004)
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        curved_brace((sx * .15, sy * .15, H - .8), (sx * .78, sy * .78, H - .08), .1, .13, .17)
        box('wood_dark', (sx * .76, sy * .76, H - .1), (.16 if sx == 0 else .08, .16 if sy == 0 else .08, .12), bev=.01)
    box('wood_dark', (0, 0, H - .09), (.5, .5, .08), bev=.012)

def p_beam_carved():
    """Ceiling tie beam across 2 m with carved end blocks, bead-and-reel edge and a curved knee brace each end. Pivot: left end, centre, z at beam underside."""
    beam((0, 0, .1), (MOD, 0, .1), .26, .2, bev=.02, warp=.004, pin=True)
    box('wood_dark', (1, 0, .22), (MOD, .12, .04), bev=.008, cuts=5)
    for sy in (-1, 1): bead_run((.3, sy * .135, .02), (MOD - .3, sy * .135, .02), r=.016)
    for x, s in ((.0, 1), (MOD, -1)):
        curved_brace((x + s * .04, 0, -.55), (x + s * .55, 0, .0), .09, .15, .17)
        box('wood_dark', (x + s * .12, 0, -.05), (.24, .24, .2), bev=.02, seg=2)
        lathe('wood_dark', [(.05, -.2), (.08, -.12), (.07, -.03)], seg=8, M=Matrix.Translation((x + s * .12, 0, -.22)))
        for k in range(3): torus('wood_dark', (x + s * .12, 0, -.06 - k * .04), .095 - k * .004, .008, seg=14, sseg=4)
    for x in (.4, .8, 1.2, 1.6):   # pegs
        box('iron', (x, -.13, .1), (.016, .012, .016), bev=.002)

# ---------- floors and ceilings ----------
def p_floor_plank():
    """2 x 2 m plank floor, top at z = 0, planks along x, joists below. Pivot: -X -Y corner."""
    planks_x(0, MOD, 0, MOD, 0)
    for x in (.12, .75, 1.38, 1.88):
        joist_y(x, 0, MOD, -.04, d=.2, w=.14)
    box('wood_dark', (1, 1, -.34), (MOD, MOD, .02), bev=0, tint=(.35, .35, .35))   # dark underside, hides the gap to the ground

def p_floor_flag():
    """2 x 2 m flagstone floor, top at z = 0: irregular slabs fitted together, tops slightly domed, narrow joints. Pivot: -X -Y corner."""
    box('flag', (1, 1, -.09), (MOD - .01, MOD - .01, .16), bev=0, tint=(.25, .25, .25))   # mortar bed under the slabs
    fieldstone('flag', floor_frame(-.07), 0, MOD, 0, MOD, .14, style='flag', sx=.62, sv=.55, dome=.025, faces=(1, 0), gap=.014, tilt=.05, periodic=True)

def p_ceiling(kind='plain'):
    """2 x 2 m ceiling that is also the floor of the storey above: plank top at z = 0 (place at z = 320 or 560),
    exposed joists and a carved cross beam hang below. 'stairwell' leaves a 1 m wide opening (x .5 to 1.5) for stairs. Pivot: -X -Y corner."""
    hole_x = (.5, 1.5) if kind == 'stairwell' else None
    planks_x(0, MOD, 0, MOD, 0, t=.045, skip=[hole_x] if hole_x else ())
    xs = [.25, .75, 1.25, 1.75]
    for x in xs:
        if hole_x and hole_x[0] < x < hole_x[1]: continue
        joist_y(x, 0, MOD, -.045, d=CEIL - .045, w=.16)
    if hole_x:
        for x in hole_x:
            box('wood_dark', (x + (-.07 if x == hole_x[0] else .07), 1, -.13), (.14, MOD, .26), bev=.012, cuts=4, tint=rnd(.8, 1))
    box('wood_dark', (1, 0, -.2), (MOD, .22, .3), bev=.02, warp=.003, pin=True, cuts=4, tint=rnd(.85, 1.1))        # cross beam at y = 0
    box('wood_dark', (1, 0, -.07), (MOD, .28, .06), bev=.006)
    for x in (.35, .75, 1.25, 1.65):   # pegs
        if hole_x and hole_x[0] < x < hole_x[1]: continue
        box('iron', (x, -.12, -.2), (.016, .012, .016), bev=.002)

# ---------- stairs ----------
def p_stairs():
    """Straight timber stair, 1 m wide, rise 3.2 m in 16 steps (20 x 28 cm): climbs toward +Y. Pivot: left edge, front of the first
    tread, floor. Right side has a handrail on posts; open under. Set it in a stairwell ceiling tile at x = 0.5."""
    n = 16; ri = H / n; ru = .28; W = 1.0
    for s in (0, W - .09):
        a = Vector((s + .045, -.05, 0)); b = Vector((s + .045, n * ru + .05, H))
        L = (b - a).length; dv = (b - a) / L
        # stringer drawn as a sloped board
        mid = (a + b) / 2; ang = math.atan2(H, n * ru + .1)
        M = Matrix.Translation(mid) @ Euler((-ang, 0, 0)).to_matrix().to_4x4()
        box('wood_dark', None, (.09, math.hypot(H, n * ru) + .3, .3), M, bev=.014, cuts=8, warp=.003, tint=rnd(.8, 1.05))
    for i in range(n):
        z = ri * (i + 1)
        box('wood_deck', (W / 2, i * ru + ru / 2 + .01, z - .02), (W - .02, ru + .03, .045), bev=.008, warp=.002, cuts=2, tint=rnd(.7, 1.1))   # tread with a nosing
        box('wood_dark', (W / 2, i * ru - .005, z - ri / 2), (W - .1, .025, ri - .01), bev=.005, tint=rnd(.65, 1.0))                                  # riser
    for k in range(0, n + 1, 4):   # rail posts
        px = W - .04; py = k * ru + .06; pz = ri * k
        post(px, py, pz, pz + .95, w=.06, m='wood_dark')
    a = Vector((W - .04, .06, .95 + ri * 0)); b = Vector((W - .04, 16 * ru + .06, .95 + H))
    beam(a, b, .07, .08, bev=.012)
    for i in range(1, n):   # balusters
        if i % 4 == 0: continue
        z = ri * i
        box('wood_dark', (W - .04, i * ru + .06, z + .48), (.025, .025, .96), bev=.004)

def p_ladder():
    """Loft ladder, 3.2 m, leaning 8 degrees against +Y. Pivot: centre of the foot, floor."""
    tilt = radians(8); Lh = H / cos(tilt)
    M = Matrix.Translation((0, 0, 0)) @ Euler((-tilt, 0, 0)).to_matrix().to_4x4()
    for s in (-.23, .23):
        box('wood_dark', None, (.07, .06, Lh + .1), Matrix.Translation(M @ Vector((s, 0, Lh / 2 + .05))) @ M.to_3x3().to_4x4(), bev=.012, warp=.003, cuts=5)
    for k in range(11):
        z = .3 + k * .28
        box('wood_dark', None, (.46, .045, .05), Matrix.Translation(M @ Vector((0, 0, z))) @ M.to_3x3().to_4x4(), bev=.01, warp=.002)

# ---------- hearth and stove ----------
def hood_course(z, h, w, d, y0=0):
    """One course of the chimney breast: front row along x, side rows along y. Stones are boxes worked like the rest of the kit."""
    box('stone', (1, y0 + d - .12, z + h / 2), (w - .1, .2, h), bev=0, tint=(.28, .27, .26))
    for s_ in (-1, 1): box('stone', (1 + s_ * (w / 2 - .12), y0 + d / 2 - .1, z + h / 2), (.2, d - .3, h), bev=0, tint=(.28, .27, .26))
    x = -w / 2
    while x < w / 2 - .02:
        L = min(R.uniform(.35, .6), w / 2 - x)
        if w / 2 - (x + L) < .18: L = w / 2 - x
        stone((x + L / 2 + 1, y0 + d - .12, z + h / 2), (L - .004, .26, h - .004), lump=.016, round_=.02, chips=.03, res=.2)
        x += L
    for s in (-1, 1):
        y = y0 + .02
        while y < y0 + d - .22:
            L = min(R.uniform(.35, .55), y0 + d - .22 - y)
            if y0 + d - .22 - (y + L) < .15: L = y0 + d - .22 - y
            stone((1 + s * (w / 2 - .12), y + L / 2, z + h / 2), (.26, L - .004, h - .004), lump=.016, round_=.02, chips=.03, res=.2)
            y += L

def p_hearth():
    """Open stone fireplace set into a wall: 2 m wide, projects 0.9 m, firebox 0.9 x 0.95 m with logs and embers, oak mantel beam,
    tapering hood to the ceiling, iron crane with a hanging pot. Pivot: left end, on the wall line (y = 0), floor."""
    W, D = 2.0, .9
    for x0, x1 in ((0, .5), (1.5, 2.0)): box('stone', ((x0 + x1) / 2, D / 2, .62), (x1 - x0, D * .8, 1.25), bev=0, tint=(.28, .27, .26))
    inside_ = (1.0, .4, .6)
    for x0, x1, outer_x in ((0, .5, 0), (1.5, 2.0, 2.0)):   # the two cheeks beside the firebox: front, outside and inside faces in fitted stone
        fieldstone('stone', plane_frame((x0, D, 0), (1, 0, 0), (0, 0, 1), inside_), 0, x1 - x0, 0, 1.25, .2, dome=.04)
        fieldstone('stone', plane_frame((outer_x, 0, 0), (0, 1, 0), (0, 0, 1), inside_), 0, D, 0, 1.25, .2, dome=.04)
        fieldstone('stone', plane_frame((.5 if x0 == 0 else 1.5, 0, 0), (0, 1, 0), (0, 0, 1), (1, .4, .6)), 0, D, 0, 1.25, .2, dome=.04)
    for k in range(3):   # back wall of the firebox, sooty
        box('stone', (1, .08, .48 + k * .0), (1.0, .14, .96), bev=.01, tint=(.18, .17, .16)) if k == 0 else None
    box('stone', (1, D / 2 - .1, .0), (1.0, D - .2, .1), bev=.012, tint=(.4, .38, .36))   # hearth slab base
    stone((1, D + .35, .04), (2.2, .75, .08), lump=.008, round_=.03, res=.3)             # hearth apron stone
    box('wood_dark', (1, D + .02, 1.28), (2.1, .3, .26), bev=.025, seg=2, warp=.003, pin=True, cuts=6, tint=rnd(.9, 1.1))   # mantel beam
    bead_run((.05, D + .17, 1.37), (1.95, D + .17, 1.37), r=.014)
    bead_run((.05, D + .17, 1.19), (1.95, D + .17, 1.19), r=.014)
    for x in (.15, 1.85): curved_brace((x, D + .03, 1.15), (x, D - .12, .78), .06, .1, .1)   # corbels under the mantel ends
    for x in (.25, .6, 1.0, 1.4, 1.75):
        box('iron', (x, D + .175, 1.28), (.016, .012, .016), bev=.002)
    stone((1, D - .1, .96 + .12), (1.06, .22, .2), lump=.006, round_=.025, res=.3)       # firebox lintel
    # hood: four sloping fieldstone panels (front and two sides) and a straight chimney stack, on a dark mortar core
    inside = (1.0, .3, 2.2)
    for k, (zz, hh, ww, dd) in enumerate(((1.42, .5, 2.0, .9), (1.92, .5, 1.5, .75), (2.42, .5, 1.2, .6))):
        box('stone', (1, dd / 2 - .05, zz + hh / 2), (ww - .2, dd - .12, hh), bev=0, tint=(.22, .22, .22))
    box('stone', (1, .25, 3.0), (.9, .42, .5), bev=0, tint=(.22, .22, .22))
    Lf = math.hypot(.4, 1.5)
    fieldstone('stone', plane_frame((0, .9, 1.42), (1, 0, 0), (0, -.4, 1.5), inside), 0, 2.0, 0, Lf, .2, outer=[(0, 0), (2, 0), (1.5, Lf), (.5, Lf)], sx=.42, sv=.3, dome=.04)
    for sx_, ex in ((0, 1), (2, -1)):
        Ls = math.hypot(.5, 1.5)
        fieldstone('stone', plane_frame((sx_, 0, 1.42), (0, 1, 0), (ex * .5, 0, 1.5), inside), 0, .9, 0, Ls, .2, outer=[(0, 0), (.9, 0), (.5, Ls), (0, Ls)], sx=.4, sv=.3, dome=.04)
    fieldstone('stone', plane_frame((.5, .5, 2.92), (1, 0, 0), (0, 0, 1), inside), 0, 1.0, 0, .3, .2, sx=.4, sv=.28, dome=.035)
    for sx_ in (.5, 1.5): fieldstone('stone', plane_frame((sx_, 0, 2.92), (0, 1, 0), (0, 0, 1), inside), 0, .5, 0, .3, .2, sx=.4, sv=.28, dome=.035)
    # fire: andirons, logs, embers
    for s in (-1, 1):
        box('iron', (1 + s * .33, .45, .2), (.04, .5, .04), bev=.006)
        box('iron', (1 + s * .33, .25, .38), (.05, .05, .4), bev=.008)
    for k in range(3):
        a = R.uniform(-.25, .25)
        lathe('wood_door', [(.07, -.2), (.075, 0), (.07, .2), (.06, .34)], seg=10, M=Matrix.Translation((1 + a, .45, .24 + k * .08)) @ Euler((0, 1.5708, 0.2 * k - .2)).to_matrix().to_4x4(), wob=.15, tint=(.12, .1, .09))
    box('glow', (1, .45, .22), (.5, .35, .04), bev=.01); box('glow', (.94, .38, .3), (.2, .15, .05), bev=.01)
    # crane: iron post in the cheek, arm, chain, pot
    box('iron', (1.42, .2, .9), (.05, .05, 1.25), bev=.008)
    box('iron', (1.0, .2, 1.52), (.9, .04, .05), bev=.006)
    beam((1.4, .2, 1.28), (1.0, .2, 1.5), .035, .035, m='iron', bev=.004)
    for k in range(4): torus('iron', (.62, .2, 1.46 - k * .1), .025, .006, seg=8, sseg=4)   # chain links
    lathe('iron', [(.0, .66), (.12, .67), (.2, .8), (.22, .93), (.2, 1.0), (.215, 1.01), (.19, .995)], seg=18, M=Matrix.Translation((.62, .2, 0)))
    torus('iron', (.62, .2, .98), .23, .008, seg=24, sseg=5)
    lathe('glow', [(.19, .985), (.0, .99)], seg=16, M=Matrix.Translation((.62, .2, 0)), tint=(.35, .22, .12))
    for i in range(3):   # small tool hooks on the mantel side
        box('iron', (.2 + i * .22, D + .17, 1.05), (.012, .05, .12), bev=.003)

def p_stove():
    """Cast-iron cabin stove with a stove pipe to the ceiling. Pivot: middle of the base, floor."""
    lathe('iron', [(.28, .0), (.3, .04), (.34, .5), (.3, .7), (.28, .74), (.26, .75)], seg=20, M=Matrix.Translation((0, 0, .22)))
    for a in (0, 2.1, 4.2):
        box('iron', (.26 * cos(a + .5), .26 * sin(a + .5), .11), (.06, .06, .22), bev=.01)
    lathe('iron', [(.1, .96), (.1, H - .1)], seg=12, M=Matrix.Translation((0, 0, 0)))
    for z in (1.4, 2.4): torus('iron', (0, 0, z), .1, .01, seg=14, sseg=4)
    box('iron', (0, -.325, .62), (.3, .05, .3), bev=.012)
    box('glow', (0, -.35, .62), (.16, .012, .1), bev=0)
    box('iron', (.13, -.355, .62), (.025, .025, .1), bev=.004)
    lathe('iron', [(.31, .73), (.31, .79), (.26, .8)], seg=20, M=Matrix.Translation((0, 0, .22)))
    box('stone', (0, 0, .01), (.9, .9, .02), bev=.004, tint=rnd(.5, .7))   # tile plate beneath


# ---------- furniture ----------
def trestle(x, L, w, h):
    """Trestle end: two splayed legs, a foot beam and a pegged stretcher."""
    box('wood_dark', (x, 0, .05), (.1, w * .85, .1), bev=.015, warp=.002, cuts=3)
    for s in (-1, 1):
        box('wood_dark', (x, s * w * .36, h / 2), (.1, .09, h), bev=.012, warp=.002, cuts=2, tint=rnd(.8, 1.1))

def p_table(L=2.0, w=.85, h=.78, name=''):
    """Heavy plank table on trestles with a pegged stretcher. Pivot: middle of the top's footprint, floor."""
    for i in range(4):
        yy = -w / 2 + (i + .5) * w / 4
        box('wood_door', (0, yy, h - .03), (L, w / 4 - .006, .06), bev=.01, warp=.003, cuts=int(L / .5), tint=rnd(.72, 1.1), pin=True)
    for x in (-L / 2 + .03, L / 2 - .03):
        box('wood_dark', (x, 0, h - .08), (.07, w - .04, .06), bev=.008)
    for x in (-L * .32, L * .32): trestle(x, L, w, h - .06)
    box('wood_dark', (0, 0, .26), (L * .64 + .1, .06, .09), bev=.012, cuts=3, warp=.002, pin=True)
    for x in (-L * .32, L * .32): box('iron', (x, .0, .26), (.02, .02, .13), bev=.003)

def p_table_round():
    """Round table with a turned pedestal and three scrolled feet. 1.1 m across. Pivot: middle, floor."""
    lathe('wood_door', [(0, .72), (.55, .72), (.57, .735), (.56, .765), (.5, .78), (0, .78)], seg=36, wob=.004, tint=rnd(.85, 1.05))
    lathe('wood_dark', [(.0, .1), (.09, .1), (.07, .2), (.12, .28), (.06, .36), (.1, .46), (.05, .55), (.08, .66), (.16, .7), (.0, .72)], seg=14, tint=rnd(.8, 1.05))
    for k in range(3):
        a = k * 2.094 + .3
        beam((0, 0, .12), (.34 * cos(a), .34 * sin(a), .08), .09, .07, bev=.02, seg=2)
        box('wood_dark', (.34 * cos(a), .34 * sin(a), .05), (.12, .12, .1), bev=.03, seg=2, M=Matrix.Translation((.34 * cos(a), .34 * sin(a), .05)) @ Euler((0, 0, a)).to_matrix().to_4x4())

def p_table_map():
    p_table(2.0, .95, .8)
    # sea chart pinned flat, a brass compass-like iron ring, a candle, a tankard
    box('cloth', (-.1, 0, .812), (1.2, .8, .004), bev=0, tint=(1.9, 1.7, 1.25))
    for k in range(7):
        a = Vector((-.7 + k * .17, -.3 + (k % 3) * .2, .816)); box('iron', (a.x, a.y, a.z), (.1 + (k % 2) * .06, .006, .002), bev=0, tint=(.3, .3, .3))
    torus('iron', (.2, .1, .82), .06, .005, seg=20, sseg=5)
    candle(.78, .25, .8); tankard(.6, -.2, .8); jug(.82, -.1, .8)
    for x, y in ((-.7, .38), (.5, .38), (-.7, -.38), (.5, -.38)): box('iron', (x, y, .818), (.015, .015, .008), bev=.002)

def p_bench(L=1.8):
    """Plank bench on splayed legs. Pivot: middle, floor."""
    box('wood_deck', (0, 0, .43), (L, .3, .05), bev=.012, warp=.003, cuts=int(L / .5), pin=True, tint=rnd(.8, 1.1))
    for s in (-1, 1):
        for t in (-1, 1):
            beam((s * (L / 2 - .15) + s * .02 * t, t * .1, 0), (s * (L / 2 - .15), t * .09, .42), .06, .06, bev=.01)
        box('wood_dark', (s * (L / 2 - .15), 0, .38), (.05, .26, .05), bev=.008)
    box('wood_dark', (0, 0, .2), (L - .3, .04, .05), bev=.008, pin=True, cuts=3)

def turned(x, y, z0, z1, r=.03, m='wood_dark', beads=3):
    """Lathe-turned leg or spindle: round bobbin profile with beads and a slim neck, like the carpenter's lathe would leave it."""
    h = z1 - z0; prof = [(r * .8, 0), (r * 1.1, h * .04), (r * .9, h * .08)]
    for k in range(beads):
        c = h * (.2 + .6 * (k + .5) / beads)
        prof += [(r * .6, c - h * .07), (r * 1.15, c - h * .02), (r * 1.2, c), (r * 1.15, c + h * .02), (r * .6, c + h * .07)]
    prof += [(r * .95, h * .92), (r * 1.05, h * .96), (r * .8, h)]
    lathe(m, prof, seg=10, M=Matrix.Translation((x, y, z0)), wob=.01, tint=rnd(.8, 1.1))

def finial(x, y, z, r=.035, m='wood_dark'):
    lathe(m, [(r * .5, 0), (r * 1.1, .015), (r * 1.2, .04), (r * .9, .07), (r * .3, .09), (0, .1)], seg=10, M=Matrix.Translation((x, y, z)))

def p_stool():
    lathe('wood_deck', [(.0, .44), (.15, .44), (.17, .43), (.17, .4), (.14, .39)], seg=16, wob=.01)
    for k in range(3):
        a = 2.1 * k + .4
        turned(.17 * cos(a), .17 * sin(a), 0, .4, r=.03, beads=2)
    torus('wood_dark', (0, 0, .2), .13, .012, seg=16, sseg=5)

def p_chair():
    """Tall-backed carved chair with armrests. Pivot: middle of seat, floor. Faces -Y."""
    box('wood_door', (0, 0, .46), (.52, .5, .05), bev=.012, cuts=3, warp=.002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            turned(sx * .22, sy * .21, 0, .44, r=.03, beads=2)
        post(sx * .22, .21, .44, 1.28, w=.06, m='wood_dark'); finial(sx * .22, .21, 1.28)
        box('wood_dark', (sx * .22, -.0, .72), (.05, .5, .04), bev=.008)                    # arm
        post(sx * .22, -.19, .46, .72, w=.045, m='wood_dark')
    for k in range(7): turned(-.18 + k * .06, .21, .78, 1.24, r=.012, beads=1)    # spindle back
    box('wood_door', (0, .21, .74), (.44, .04, .06), bev=.012)
    box('wood_dark', (0, .21, 1.3), (.58, .06, .08), bev=.014)
    for s in (-1, 0, 1): box('iron', (s * .18, .185, 1.3), (.02, .012, .02), bev=.002)
    box('cloth', (0, -.02, .5), (.46, .44, .05), bev=.02, seg=2, tint=(.5, .12, .1))       # seat cushion

def p_chest():
    """Iron-bound sea chest with a domed lid. Pivot: middle, floor."""
    W, D, Hh = .9, .5, .45
    box('wood_door', (0, 0, Hh / 2 + .02), (W, D, Hh), bev=.015, cuts=3, warp=.002)
    for k in range(8):
        a0 = pi * k / 8; a1 = pi * (k + 1) / 8
    lathe('wood_door', [(D / 2, -W / 2), (D / 2, W / 2)], seg=24, M=Matrix.Translation((0, 0, Hh + .02)) @ Euler((0, 1.5708, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((.4, 1, 1, 1)), tint=rnd(.8, 1))   # domed lid
    for sx_ in (-1, 1): lathe('iron', [(D / 2 + .005, sx_ * W / 2), (D / 2 + .005, sx_ * W / 2 + sx_ * .02)], seg=24, M=Matrix.Translation((0, 0, Hh + .02)) @ Euler((0, 1.5708, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((.4, 1, 1, 1)))
    for x in (-.32, .32):
        box('iron', (x, 0, Hh / 2 + .02), (.06, D + .02, Hh + .03), bev=.006)
        torus('iron', (0, 0, 0), D / 2 + .008, .008, M=Matrix.Translation((x, 0, Hh + .02)) @ Euler((0, 1.5708, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((.4, 1, 1, 1)), seg=24, sseg=5)
    for sx in (-1, 1):
        box('iron', (sx * (W / 2 + .01), 0, Hh / 2 + .02), (.02, D * .8, .05), bev=.004)
        box('iron', (sx * .46, 0, Hh + .0), (.02, .06, .08), bev=.004)
    box('iron', (0, -D / 2 - .01, Hh - .0), (.08, .03, .14), bev=.006); lathe('iron', [(.02, 0), (.02, .03)], seg=8, M=Matrix.Translation((0, -D / 2 - .03, Hh - .02)) @ Euler((1.5708, 0, 0)).to_matrix().to_4x4())
    for sx in (-1, 1):
        for sy in (-1, 1): box('iron', (sx * (W / 2 - .03), sy * (D / 2 - .03), .02), (.05, .05, .04), bev=.006)

def p_cupboard():
    """Tall two-door cupboard with iron hinges and carved cornice. Pivot: middle of the back, floor. Faces -Y."""
    W, D, Hh = 1.1, .5, 1.95
    box('wood_dark', (0, 0, Hh / 2 + .06), (W, D, Hh - .1), bev=.015, cuts=4, warp=.002)
    box('wood_dark', (0, -.02, Hh + .02), (W + .1, D + .05, .09), bev=.02, seg=2)
    box('wood_dark', (0, -.02, .06), (W + .06, D + .04, .12), bev=.015)
    for s in (-1, 1):
        box('wood_door', (s * .275, -D / 2 - .012, 1.0), (.52, .03, 1.6), bev=.01, cuts=4, warp=.002, tint=rnd(.8, 1.1))
        for z in (.45, 1.55): box('iron', (s * .275, -D / 2 - .03, z), (.5, .014, .05), bev=.004)   # hinge straps
        box('iron', (s * .05, -D / 2 - .04, 1.0), (.02, .025, .14), bev=.006)
        for z0, z1 in ((.3, .95), (1.05, 1.75)):   # raised panels with a frame around them
            box('wood_dark', (s * .275, -D / 2 - .035, (z0 + z1) / 2), (.4, .025, z1 - z0), bev=.008, seg=2, tint=rnd(.7, .95))
            lathe('wood_dark', [(.0, 0), (.025, .03), (.0, .06)], seg=8, M=Matrix.Translation((s * .275, -D / 2 - .05, (z0 + z1) / 2)) @ Euler((1.5708, 0, 0)).to_matrix().to_4x4())

def p_shelf():
    """Wall shelf unit, 2 m: two planks on carved brackets with jugs, bowls and tankards. Pivot: left end, on the wall (y = 0), floor level."""
    for z in (1.15, 1.75):
        box('wood_deck', (1, .14, z), (2.0, .28, .045), bev=.01, warp=.003, cuts=4, pin=True)
        box('wood_dark', (1, .275, z + .03), (2.0, .03, .06), bev=.006, pin=True)
        for x in (.2, 1.0, 1.8):
            box('wood_dark', (x, .08, z - .1), (.045, .05, .2), bev=.006) ; box('wood_dark', (x, .17, z - .045), (.045, .2, .05), bev=.006)
            beam((x, .06, z - .27), (x, .22, z - .03), .04, .05, bev=.006)
    jug(.35, .14, 1.175, .26); jug(.62, .12, 1.175, .2, .06); bowl(.9, .13, 1.175); bowl(.9, .13, 1.205, .08)
    for k in range(3): tankard(1.35 + k * .15, .14, 1.175)
    jug(1.8, .14, 1.175, .3, .09)
    for k in range(5): box('cloth', (.25 + k * .06, .14, 1.915), (.05, .2, .14 + (k % 2) * .03), bev=.008, tint=(R.uniform(.3, .6), R.uniform(.1, .25), R.uniform(.1, .2)))
    candle(1.1, .14, 1.775); candle(1.3, .14, 1.775, flame=False)
    for i in range(3): bowl(1.6 + i * .0, .14, 1.775 + i * .04, .09 - i * .008)

def p_bed():
    """Box bed (enclosed bunk): plank frame with a carved head, sliding front, straw mattress, wool blanket and bolster. 2 x 1 m. Pivot: middle of floor footprint. Opens toward -Y."""
    L, W, Hh = 2.0, 1.1, 1.9
    for sx in (-1, 1):
        box('wood_dark', (sx * (L / 2 - .03), 0, Hh / 2), (.06, W, Hh), bev=.012, cuts=4, warp=.002, tint=rnd(.75, 1.05))
    box('wood_dark', (0, W / 2 - .03, Hh / 2), (L, .06, Hh), bev=.012, cuts=6, warp=.002, tint=rnd(.8, 1.05))
    box('wood_dark', (0, -W / 2 + .03, .3), (L, .06, .5), bev=.012, cuts=4, pin=True)                  # front board (low)
    box('wood_dark', (0, -W / 2 + .03, Hh - .22), (L, .06, .44), bev=.012, cuts=4, pin=True)
    box('wood_dark', (0, 0, Hh + .02), (L + .08, W + .08, .07), bev=.02, seg=2, cuts=6)
    box('wood_dark', (0, 0, .5), (L - .1, W - .1, .04), bev=.008, cuts=5, warp=.002)              # bed boards
    cloth_sheet('cloth', (-.04, 0, .56), L - .2, W - .12, t=.1, amp=.01, nx=24, ny=10, tint=(1.5, 1.3, .8), droop=.05)             # straw mattress
    cloth_sheet('cloth', (.15, 0, .66), L * .7, W - .16, t=.03, amp=.03, freq=(9, 10), nx=36, ny=22, tint=(.55, .2, .15), droop=.05)   # folded blanket
    cloth_sheet('fur', (-.45, 0, .7), .8, W - .3, t=.035, amp=.02, nx=18, ny=12, tint=(.9, .85, .75), rot=.1)                       # fur throw
    lathe('cloth', [(0, -.2), (.1, -.2), (.13, -.1), (.13, .1), (.1, .2), (0, .2)], seg=14, M=Matrix.Translation((-.78, 0, .66)) @ Euler((1.5708, 0, 0)).to_matrix().to_4x4(), tint=(1.2, 1.1, .85), wob=.03)   # bolster
    for k in range(6):   # carved rail on the front top
        lathe('wood_dark', [(.0, 0), (.02, .1), (.03, .3), (.02, .38), (0, .44)], seg=8, M=Matrix.Translation((-.8 + k * .32, -W / 2 + .03, Hh - .44)))
    for sx in (-1, 1):
        for sy in (-1, 1): box('wood_dark', (sx * (L / 2 - .03), sy * (W / 2 - .03), Hh + .09), (.09, .09, .1), bev=.02)

def p_hammock():
    """Sailor's hammock slung between two hooks, 2 m. Pivot: middle, floor; hooks at z 1.7."""
    n = 18
    for i in range(n):
        t = i / (n - 1); x = -.9 + 1.8 * t; z = 1.0 + .55 * (2 * t - 1) ** 2
        box('cloth', (x, 0, z), (1.8 / n + .03, .62 * (sin(pi * t) ** .5) + .1, .04), bev=.012, tint=(1.35, 1.2, .85))
    for s in (-1, 1):
        beam((s * .92, 0, 1.55), (s * .92, 0, 1.8), .015, .015, m='rope', bev=.003)
        box('iron', (s * .94, 0, 1.8), (.06, .05, .05), bev=.006)

# ---------- nautical clutter ----------
def p_rope_coil():
    for k in range(5):
        torus('rope', (0, 0, .04 + k * .05), .26 - k * .012, .02, seg=24, sseg=6, tint=rnd(.85, 1.15))
    for k in range(3): torus('rope', (0, 0, .29), .13 - k * .025, .02, seg=18, sseg=6, tint=rnd(.85, 1.15))
    box('rope', (.25, .05, .02), (.2, .04, .035), bev=.01, warp=.01)

def p_net():
    """Fishing net draped on the wall with cork floats and lead weights, 2 x 1.6 m. Pivot: left end, on the wall (y = 0), floor level (net hangs z .3 to 2.2)."""
    cols = 17; rows = 12; sx = 2.0 / (cols - 1); sz = 1.6 / (rows - 1)
    def pt(i, j):
        return (i * sx, .045 + .03 * sin(i * .7 + j * .4) + .04 * sin(pi * i / (cols - 1)), 2.2 - j * sz - .08 * sin(pi * i / (cols - 1)))
    for j in range(rows):
        for i in range(cols - 1):
            a = Vector(pt(i, j)); b = Vector(pt(i + 1, j)); beam(a, b, .012, .012, m='rope', bev=.002, warp=0)
    for i in range(cols):
        for j in range(rows - 1):
            a = Vector(pt(i, j)); b = Vector(pt(i, j + 1)); beam(a, b, .012, .012, m='rope', bev=.002, warp=0)
    for i in range(1, cols, 2):
        c = Vector(pt(i, 0)); lathe('wood_deck', [(.0, -.04), (.04, -.02), (.05, 0), (.04, .03), (0, .05)], seg=10, M=Matrix.Translation(c + Vector((0, .01, 0))) @ Euler((0, 1.5708, 0)).to_matrix().to_4x4(), tint=rnd(1.2, 1.5))
    for i in range(0, cols, 3): box('iron', (pt(i, rows - 1)[0], pt(i, rows - 1)[1], pt(i, rows - 1)[2] - .03), (.04, .03, .06), bev=.008)
    box('wood_dark', (1, .03, 2.28), (2.04, .06, .07), bev=.012, pin=True, cuts=4)
    for x in (.0, 2.0): box('iron', (x, .03, 2.28), (.05, .09, .05), bev=.008)

def p_oar_rack():
    """Wall rack with three oars and a boat hook, 1 m wide, 2.6 m tall. Pivot: middle, on the wall (y = 0), floor."""
    for z in (.9, 2.0):
        box('wood_dark', (0, .05, z), (1.0, .1, .08), bev=.012, cuts=3)
    for k, x in enumerate((-.3, 0, .3)):
        tilt = (-.04, .0, .05)[k]
        M = Matrix.Translation((x, .15, 1.3)) @ Euler((0, tilt, 0)).to_matrix().to_4x4()
        lathe('wood_deck', [(.03, -1.3), (.027, 0), (.03, 1.0), (.04, 1.1)], seg=10, M=M, tint=rnd(.9, 1.2))
        box('wood_deck', None, (.17, .015, .65), M @ Matrix.Translation((0, 0, -.98)), bev=.005, cuts=3, tint=rnd(.9, 1.2))
        box('wood_deck', None, (.025, .03, .6), M @ Matrix.Translation((0, 0, -.96)), bev=.006, tint=rnd(.8, 1.0))
    lathe('wood_deck', [(.02, 0), (.02, 1.9)], seg=8, M=Matrix.Translation((.44, .13, .15)))
    beam((.44, .13, 2.1), (.44, .13, 2.28), .02, .02, m='iron')
    box('iron', (.44, .13, 2.14), (.1, .02, .02), bev=.004)

def p_wheel():
    """Ship's wheel mounted on the wall, 1 m across. Pivot: middle of the hub, on the wall (y = 0), centre at z 1.7."""
    M = Matrix.Translation((0, .12, 1.7)) @ Euler((1.5708, 0, 0)).to_matrix().to_4x4()
    torus('wood_dark', (0, 0, 0), .35, .03, M=M, seg=32, sseg=8)
    torus('wood_dark', (0, 0, 0), .2, .025, M=M, seg=24, sseg=6)
    for k in range(8):
        a = k * pi / 4
        beam(Vector((0, .12, 1.7)) + Vector((cos(a) * .06, 0, sin(a) * .06)), Vector((0, .12, 1.7)) + Vector((cos(a) * .52, 0, sin(a) * .52)), .035, .035, bev=.008)
    lathe('iron', [(.0, -.06), (.07, -.06), (.08, 0), (.07, .06), (.0, .06)], seg=14, M=M)
    box('wood_dark', (0, .06, 1.7), (.12, .1, .12), bev=.02)
    box('iron', (0, .06, 1.7), (.05, .16, .05), bev=.01)

def p_anchor():
    """Iron admiralty anchor, 1.2 m tall, leaning on the wall. Pivot: middle of the base, floor."""
    M = Matrix.Rotation(radians(-9), 4, 'Y')
    def seg_(a, b, w, d): beam(M @ Vector(a), M @ Vector(b), w, d, m='iron', bev=.012, warp=.002)
    seg_((0, .06, .02), (0, .06, 1.15), .07, .07)
    seg_((-.35, .06, 1.0), (.35, .06, 1.0), .05, .05)                                 # stock
    for s in (-1, 1):
        seg_((0, .06, .08), (s * .32, .06, .22), .055, .055); seg_((s * .32, .06, .22), (s * .4, .06, .42), .05, .06)
        box('iron', None, (.16, .03, .1), M @ Matrix.Translation((s * .4, .06, .44)) @ Euler((0, s * .7, 0)).to_matrix().to_4x4(), bev=.01)
    torus('iron', (0, .06, 1.2), .06, .012, M=M @ Euler((1.5708, 0, 0)).to_matrix().to_4x4(), seg=14, sseg=5)

def p_buoys():
    """Three painted float buoys on a rope, two glass-style floats are cork. Pivot: middle of the base, floor."""
    for k, (x, y, r, t) in enumerate(((0, 0, .22, (.7, .12, .1)), (.42, .18, .17, (.85, .75, .5)), (-.1, .44, .2, (.2, .35, .5)))):
        lathe('cloth', [(.0, 0), (r * .75, .0), (r, r * .8), (r * .8, r * 1.7), (r * .3, r * 2), (.0, r * 2.05)], seg=16, M=Matrix.Translation((x, y, .0)), tint=t, wob=.02)
        torus('rope', (x, y, r * 1.0), r * 1.0, .012, seg=20, sseg=5)
        torus('rope', (x, y, r * 1.5), r * .85, .012, seg=20, sseg=5)
        torus('iron', (x, y, r * 2.05), .04, .008, seg=10, sseg=4)

def p_fish_rack():
    """Ceiling drying rack with stockfish and hanging lines, 2 m. Pivot: left end, centre, z = 0 at the rack bar (hang at 2.6)."""
    box('wood_dark', (1, 0, 0), (2.0, .08, .08), bev=.012, cuts=5, warp=.003, pin=True)
    for x in (.08, 1.92):
        beam((x, 0, 0), (x, 0, .38), .02, .02, m='rope', bev=.003)
    for k in range(9):
        x = .2 + k * .2; L = R.uniform(.45, .65)
        box('rope', (x, 0, -.06), (.01, .01, .1), bev=.002)
        M = Matrix.Translation((x, 0, -.06 - L / 2))
        box('cloth', None, (.03, .12, L), M, bev=.012, seg=2, tint=(R.uniform(1.1, 1.5), R.uniform(.9, 1.2), R.uniform(.6, .8)))
        box('cloth', None, (.034, .05, L * .2), M @ Matrix.Translation((0, 0, -L * .45)), bev=.008, tint=(.85, .8, .6))

def p_lamp_hang():
    """Hanging iron ship's lantern with chain. Pivot: top of the chain at z = 0 (hang it from the ceiling, lamp ends 0.9 m below)."""
    for k in range(6): box('iron', (0, 0, -.05 - k * .05), (.012 + .01 * (k % 2), .012 + .01 * ((k + 1) % 2), .05), bev=.004)   # chain links
    top = -.3; bot = -.82
    lathe('iron', [(.0, top + .05), (.05, top + .04), (.13, top - .04), (.15, top - .07)], seg=10)
    lathe('iron', [(.15, bot), (.13, bot - .04), (.0, bot - .06)], seg=10)
    for a in (0, 1.57, 3.14, 4.71):
        box('iron', (.14 * cos(a + .78), .14 * sin(a + .78), (top + bot) / 2 - .03), (.016, .016, top - bot - .12), bev=.003)
    box('glow', (0, 0, (top + bot) / 2 - .03), (.2, .2, .36), bev=0)
    candle(0, 0, bot + .0, flame=False)

def p_candlestick():
    lathe('iron', [(.07, 0), (.07, .015), (.02, .03), (.015, .12), (.03, .16), (.02, .2), (.045, .21), (.045, .225), (.0, .23)], seg=12)
    candle(0, 0, .225)

def p_tableware():
    """Table set: jug, two tankards, bowl with bread, plate. Pivot: middle, ground z = 0 (place on a table top)."""
    jug(-.2, 0, 0, .26, .09); tankard(.1, .05, 0); tankard(.2, -.06, 0)
    box('cloth', (0, -.2, .045), (.12, .09, .06), bev=.03, seg=2, tint=(1.6, 1.2, .7))
    lathe('wood_deck', [(.0, 0), (.1, .0), (.12, .015), (.0, .015)], seg=14, M=Matrix.Translation((.1, .22, 0)))

def p_barrel_rack():
    """Two small casks lying on a rack with a tap, 1 m. Pivot: middle, floor."""
    for z, xo in ((.0, 0), (.44, 0)):
        pass
    for sx in (-1, 1):
        box('wood_dark', (sx * .42, 0, .1), (.1, .8, .2), bev=.012)
        for sy in (-1, 1): box('wood_dark', (sx * .42, sy * .3, .3), (.1, .12, .24), bev=.01)
    for k, y in enumerate((-.2, .2)):
        # lie the cask along x
        Mx = Matrix.Translation((0, y, .42)) @ Euler((0, 1.5708, 0)).to_matrix().to_4x4()
        lathe('wood_door', [(r, h - .4) for r, h in [(.24 + .06 * sin(pi * i / 8), .8 * i / 8) for i in range(9)]], seg=20, M=Mx, wob=.01)
        for z in (-.28, -.12, .12, .28): torus('iron', (0, 0, z), .24 + .06 * cos(z * 3.6) * .9, .01, M=Mx, seg=24, sseg=5)
    box('iron', (.0, -.46, .36), (.04, .1, .04), bev=.006); lathe('iron', [(.014, 0), (.014, .1)], seg=8, M=Matrix.Translation((0, -.56, .3)) @ Euler((0, 0, 0)).to_matrix().to_4x4())

def p_crate_stack():
    """Two stacked slatted crates with a coiled rope and a sack. Pivot: middle, floor."""
    s = .6
    for z, ro in ((0, 0), (s, .15)):
        for k in range(3):
            for sx in (-1, 1):
                box('wood_deck', (sx * s / 2, 0, z + (k + .5) * s / 3), (.03, s, s / 3 - .012), bev=.005, tint=rnd(.75, 1.15))
                box('wood_deck', (0, sx * s / 2, z + (k + .5) * s / 3), (s, .03, s / 3 - .012), bev=.005, tint=rnd(.75, 1.15))
        box('wood_deck', (0, 0, z + s - .015), (s - .02, s - .02, .03), bev=.005, cuts=3)
        for sx in (-1, 1):
            for sy in (-1, 1): post(sx * (s / 2 - .035), sy * (s / 2 - .035), z, z + s, w=.07, m='wood_dark')
    lathe('cloth', [(.0, 0), (.22, .02), (.26, .2), (.2, .38), (.1, .46), (.06, .52), (.08, .55)], seg=12, M=Matrix.Translation((.5, .0, 0)), tint=(1.3, 1.1, .75), wob=.08)
    torus('rope', (.5, 0, .38), .17, .015, seg=16, sseg=5)

def p_window_lace():
    pass

# ---------------- registry ----------------
PIECES = [
    ('HI_Partition_Timber_2m', lambda: p_partition('plain')),
    ('HI_Partition_Timber_Window_2m', lambda: p_partition('window')),
    ('HI_Partition_Timber_Door_2m', lambda: p_partition('door')),
    ('HI_Door_Leaf', p_door_leaf),
    ('HI_Wall_Stone_2m', lambda: p_stone_wall('plain')),
    ('HI_Wall_Stone_Window_2m', lambda: p_stone_wall('window')),
    ('HI_Wall_Stone_Door_2m', lambda: p_stone_wall('door')),
    ('HI_Wall_Stone_Arch_2m', lambda: p_stone_wall('arch')),
    ('HI_Wainscot_2m', p_wainscot),
    ('HI_Pillar_Post', p_pillar),
    ('HI_Beam_Carved_2m', p_beam_carved),
    ('HI_Floor_Plank_2m', p_floor_plank),
    ('HI_Floor_Flagstone_2m', p_floor_flag),
    ('HI_Ceiling_Beams_2m', lambda: p_ceiling('plain')),
    ('HI_Ceiling_Stairwell_2m', lambda: p_ceiling('stairwell')),
    ('HI_Stairs_Straight_320', p_stairs),
    ('HI_Ladder_Loft', p_ladder),
    ('HI_Hearth_Stone_2m', p_hearth),
    ('HI_Stove_Iron', p_stove),
    ('HI_Table_Long', lambda: p_table(2.0, .85, .78)),
    ('HI_Table_Small', lambda: p_table(1.2, .7, .76)),
    ('HI_Table_Chart', p_table_map),
    ('HI_Table_Round', p_table_round),
    ('HI_Bench_Long', lambda: p_bench(1.8)),
    ('HI_Bench_Short', lambda: p_bench(1.0)),
    ('HI_Stool', p_stool),
    ('HI_Chair_High', p_chair),
    ('HI_Chest_Sea', p_chest),
    ('HI_Cupboard', p_cupboard),
    ('HI_Shelf_Wall_2m', p_shelf),
    ('HI_Bed_Box', p_bed),
    ('HI_Hammock', p_hammock),
    ('HI_Rope_Coil', p_rope_coil),
    ('HI_Net_Wall_2m', p_net),
    ('HI_Oar_Rack', p_oar_rack),
    ('HI_Ship_Wheel', p_wheel),
    ('HI_Anchor', p_anchor),
    ('HI_Buoys', p_buoys),
    ('HI_Fish_Rack_2m', p_fish_rack),
    ('HI_Lamp_Hanging', p_lamp_hang),
    ('HI_Candlestick', p_candlestick),
    ('HI_Tableware', p_tableware),
    ('HI_Casks_Rack', p_barrel_rack),
    ('HI_Crates_Stack', p_crate_stack),
]

# ---------- soft things: fur rugs, woven rug, bedding ----------
def cloth_sheet(m, c, w, d, t=.03, amp=.02, freq=(7, 5), droop=0.0, tint=(1, 1, 1), nx=28, ny=18, rot=0.0, fringe=False):
    """A soft sheet with real folds: a grid of points waved by sines and noise, given thickness, sagging at the edges.
    Centre c, size w x d, lies flat (z up)."""
    bm = bag(m); lay = bm.loops.layers.color['Col']
    t_ = bmesh.new(); g = bmesh.ops.create_grid(t_, x_segments=nx, y_segments=ny, size=.5)
    sd = Vector((R.uniform(0, 40), R.uniform(0, 40), 0))
    for v in t_.verts:
        u, vv = v.co.x, v.co.y
        e = max(abs(u), abs(vv)) * 2
        v.co.z = amp * (sin(u * freq[0] + R.uniform(0, .0)) * .6 + sin(vv * freq[1] + 1.3 + u * 2) * .4 + noise.noise(Vector((u * 5, vv * 5, 0)) + sd) * .8) - droop * e ** 4
        v.co.x *= w; v.co.y *= d
    bmesh.ops.solidify(t_, geom=t_.faces[:], thickness=t)
    t_.transform(Matrix.Translation(c) @ Euler((0, 0, rot)).to_matrix().to_4x4())
    vm = {v: bm.verts.new(v.co) for v in t_.verts}
    for f in t_.faces:
        nf = bm.faces.new([vm[v] for v in f.verts])
        for l in nf.loops: l[lay] = (*tint, 1.0)
    t_.free()
    if fringe:   # tassels along the two short ends
        for s in (-1, 1):
            for k in range(int(d / .035)):
                y = -d / 2 + (k + .5) * d / int(d / .035)
                box(m, (c[0] + s * (w / 2 + .03), c[1] + y, c[2] + .01), (.07, .012, .008), bev=.002, tint=tuple(x * .9 for x in tint), warp=.006)

def in_pelt(x, y, lobes):
    return any(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1 for cx, cy, rx, ry in lobes)

def p_rug_fur(kind='bear'):
    """Pelt rug: a thick wavy hide with ~2,000 tufts of fur, longer and darker at the middle, lighter at the tips, with a stuffed head,
    ears and four paws. 2.2 x 1.7 m, lies on z = 0, about 5 cm deep. Pivot: middle."""
    body = [(0, 0, .72, .46)]
    legs = [(-.5, .42, .28, .2), (.5, .42, .28, .2), (-.5, -.42, .28, .2), (.5, -.42, .28, .2)]
    head = [(.98, 0, .3, .24)]
    lobes = body + legs + head + [(-.9, 0, .22, .14)]
    # the hide: stacked, slightly shrinking layers, wobbly edge, lumpy top
    for k, (sh, z) in enumerate(((1.0, .008), (.93, .02), (.84, .032))):
        for cx, cy, rx, ry in lobes:
            lathe('fur', [(0, z - .006), (rx * sh * 1.04, z - .006), (rx * sh, z + .01), (rx * sh * .8, z + .014), (0, z + .016)], seg=20,
                  M=Matrix.Translation((cx, cy, 0)) @ Matrix.Diagonal((1, ry / rx, 1, 1)), wob=.07, tint=(.55 + .1 * k,) * 3)
    n = 0
    while n < 2000:
        x = R.uniform(-1.3, 1.35); y = R.uniform(-.7, .7)
        if not in_pelt(x, y, lobes): continue
        n += 1
        dx = x / 1.3; dy = y / .7
        edge = min(1.0, (dx * dx + dy * dy) ** .5)
        h = R.uniform(.035, .06) * (1.25 - .5 * edge)
        lean = Vector((dx * .9 + R.uniform(-.3, .3), dy * .9 + R.uniform(-.3, .3), 0)) * .55
        z0 = .03
        ang_z = math.atan2(lean.y, lean.x); tilt = min(1.2, lean.length)
        M = Matrix.Translation((x, y, z0)) @ Euler((0, 0, ang_z)).to_matrix().to_4x4() @ Euler((0, tilt, 0)).to_matrix().to_4x4()
        shade = R.uniform(.75, 1.15) * (1.15 - .4 * (1 - edge))
        lathe('fur', [(.011, 0), (.009, h * .5), (.0, h)], seg=5, M=M, tint=(shade, shade * .96, shade * .9))
    # head: snout, brow, ears, nose, eyes
    lathe('fur', [(0, -.2), (.2, -.19), (.24, -.05), (.2, .12), (.1, .22), (0, .24)], seg=18, M=Matrix.Translation((1.0, 0, .04)) @ Euler((0, 1.4, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((.4, .85, 1, 1)), wob=.04, tint=(.7, .66, .6))
    for s in (-1, 1):
        lathe('fur', [(0, 0), (.07, .0), (.075, .03), (.0, .04)], seg=12, M=Matrix.Translation((.9, s * .2, .12)), tint=(.45, .4, .36))   # ears
        lathe('glow', [(0, 0), (.015, 0), (.012, .012), (0, .014)], seg=8, M=Matrix.Translation((1.12, s * .09, .15)), tint=(.1, .06, .03))   # eyes
    lathe('iron', [(0, 0), (.04, 0), (.035, .03), (0, .035)], seg=10, M=Matrix.Translation((1.27, 0, .08)) @ Euler((0, 1.5708, 0)).to_matrix().to_4x4(), tint=(.2, .2, .2))

def p_rug_wool():
    """Woven wool rug with a patterned border and tasselled ends. 2 x 1.2 m, about 1.2 cm thick. Pivot: middle."""
    cloth_sheet('fabric', (0, 0, .004), 2.0, 1.2, t=.012, amp=.004, nx=32, ny=20, tint=(.55, .17, .12), fringe=True)
    for k in range(7):    # stripes of the border, laid over the weave
        for sy in (-1, 1):
            box('fabric', (0, sy * (.45 + k * .018), .018), (1.8, .012, .004), bev=.001, tint=((.9, .75, .45), (.2, .24, .3))[k % 2])
    for k in range(9):
        x = -.8 + k * .2
        box('fabric', (x, 0, .018), (.1, .1, .004), bev=.001, tint=(.9, .75, .45), M=Matrix.Translation((x, 0, .018)) @ Euler((0, 0, .785)).to_matrix().to_4x4())
        box('fabric', (x, 0, .018), (.05, .05, .005), bev=.001, tint=(.2, .24, .3), M=Matrix.Translation((x, 0, .018)) @ Euler((0, 0, .785)).to_matrix().to_4x4())

def p_bedroll():
    """Floor bed: straw-filled pallet, a heavily folded wool blanket, a sheepskin throw and a bolster. 2 x 0.9 m. Pivot: middle."""
    cloth_sheet('fabric', (0, 0, .07), 1.95, .88, t=.1, amp=.012, nx=26, ny=12, tint=(1.35, 1.2, .8), droop=.06)             # mattress
    cloth_sheet('fabric', (.2, 0, .15), 1.45, .86, t=.03, amp=.035, freq=(9, 11), nx=40, ny=26, tint=(.5, .17, .13), droop=.05)      # blanket, big folds
    cloth_sheet('fabric', (.36, 0, .19), 1.0, .55, t=.012, amp=.02, freq=(12, 9), nx=22, ny=14, tint=(.32, .36, .42), rot=.12)       # folded-back edge
    cloth_sheet('fur', (-.35, .08, .19), .8, .6, t=.04, amp=.03, freq=(8, 7), nx=22, ny=16, tint=(1.1, 1.05, .95), rot=-.15)        # sheepskin throw
    for k in range(200):    # curly wool on the sheepskin
        x = R.uniform(-.7, -.0); y = R.uniform(-.2, .35)
        lathe('fur', [(.014, 0), (.012, .025), (0, .045)], seg=5, M=Matrix.Translation((x, y, .235 + R.uniform(0, .03))) @ Euler((R.uniform(-.5, .5), R.uniform(-.5, .5), 0)).to_matrix().to_4x4(), tint=(1.3, 1.25, 1.15))
    lathe('fabric', [(0, -.2), (.1, -.2), (.13, -.1), (.13, .1), (.1, .2), (0, .2)], seg=14, M=Matrix.Translation((-.82, 0, .15)) @ Euler((1.5708, 0, 0)).to_matrix().to_4x4(), tint=(1.2, 1.1, .85), wob=.03)  # bolster
    for k in range(14): box('straw', (R.uniform(-1.0, 1.0), R.choice((-.46, .46)), .02), (R.uniform(.15, .3), .012, .01), bev=.002, tint=rnd(1.1, 1.6), M=Matrix.Translation((R.uniform(-1.0, 1.0), R.choice((-.45, .45)), .02)) @ Euler((0, 0, R.uniform(-.6, .6))).to_matrix().to_4x4())

def p_pelt_throw():
    """Fur throw draped over a bench or chair seat: a pelt with ~700 tufts and a rolled-over edge. 1 x 0.7 m. Pivot: middle, z at the surface it lies on."""
    cloth_sheet('fur', (0, 0, .012), 1.0, .7, t=.035, amp=.028, freq=(10, 8), nx=24, ny=18, tint=(.85, .8, .72), droop=.05)
    for k in range(700):
        x = R.uniform(-.48, .48); y = R.uniform(-.33, .33); a = R.uniform(0, 6.28)
        lathe('fur', [(.011, 0), (.009, .02), (0, .045)], seg=5, M=Matrix.Translation((x, y, .035)) @ Euler((0, 0, a)).to_matrix().to_4x4() @ Euler((0, R.uniform(.2, .8), 0)).to_matrix().to_4x4(), tint=(R.uniform(.8, 1.2),) * 3)

PIECES += [
    ('HI_Rug_Fur_Bear', p_rug_fur),
    ('HI_Rug_Wool_Woven', p_rug_wool),
    ('HI_Bedroll_Straw', p_bedroll),
    ('HI_Pelt_Throw', p_pelt_throw),
]



# ---------- multi-level: stairs of four kinds, galleries, rails, upper-storey walls ----------
def newel(x, y, z0, h=1.1, m='wood_dark'):
    """Carved newel post: square foot, turned neck, a ball cap."""
    box(m, (x, y, z0 + .15), (.14, .14, .3), bev=.015, seg=2, tint=rnd(.85, 1.05))
    lathe(m, [(.045, .3), (.06, .38), (.04, .5), (.06, .62), (.04, .75), (.07, .84), (.075, .92), (.05, 1.0), (.0, 1.04)], seg=10, M=Matrix.Translation((x, y, z0)) @ Matrix.Scale(h / 1.04, 4, Vector((0, 0, 1))), tint=rnd(.85, 1.05))

def balustrade(x0, y0, x1, y1, z, h=.95, pitch=.13, m='wood_dark', slope_to=None):
    """Handrail on turned balusters between two floor points. slope_to = z at the far end for a rail along a stair."""
    z1 = z if slope_to is None else slope_to
    a = Vector((x0, y0, z + h)); b = Vector((x1, y1, z1 + h)); L = (b - a).length
    sweep(m, [a + (b - a) * (k / 6) for k in range(7)], .07, .07, .08)
    sweep(m, [Vector((x0, y0, z + .1)) + (Vector((x1, y1, z1 + .1)) - Vector((x0, y0, z + .1))) * (k / 6) for k in range(7)], .05, .05, .06)
    n = max(2, int(L / pitch))
    for i in range(1, n):
        t = i / n; turned(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z + (z1 - z) * t + .1, z + (z1 - z) * t + h - .02, r=.016, beads=2)

def p_stairs_spiral():
    """Stone spiral stair around a turned timber newel: 16 solid wedge steps (20 cm rise) turn once through 3.2 m. Climbs counter-clockwise.
    Pivot: middle of the newel, floor; outer radius 1.15 m."""
    n = 16; ri, ro = .2, 1.15; step_a = 2 * pi / n
    lathe('wood_dark', [(.16, 0), (.17, .1), (.12, .2), (.14, 1.0), (.1, 1.4), (.15, 1.8), (.1, 2.4), (.15, 3.0), (.17, 3.4), (.0, 3.45)], seg=14, tint=rnd(.8, 1))
    for k in range(n):
        a0 = k * step_a; am = a0 + step_a / 2; a1 = a0 + step_a; top = .2 * (k + 1)
        pt = lambda a, r: (r * cos(a), r * sin(a))
        poly = [pt(a0 - .01, ri), pt(am, ri), pt(a1 + .02, ri), pt(a1 + .02, ro), pt(am, ro + R.uniform(-.02, .02)), pt(a0 - .01, ro)]
        cut_stone('stone', floor_frame(top - .16), poly, .32, dome=.022, gap=.008)
    for k in range(0, n + 1, 2):   # outer rope rail on iron posts, following the steps
        a = k * step_a; z = .2 * k
        box('iron', (1.08 * cos(a), 1.08 * sin(a), z + .5), (.025, .025, .9), bev=.004)
    sweep('rope', [Vector((1.08 * cos(k * step_a / 2), 1.08 * sin(k * step_a / 2), .2 * k / 2 + .98)) for k in range(0, 2 * n + 1)], .035, .035, .035)

def p_stairs_ship():
    """Ship's companionway: steep (about 55 degrees), 0.8 m wide, open risers, rope rails on iron posts. Rise 3.2 m. Climbs toward +Y.
    Pivot: left edge, front of the lowest tread, floor."""
    n = 14; ri = H / n; ru = .17; W = .8
    for sx in (0, W - .07):
        a = Vector((sx + .035, -.05, 0)); b = Vector((sx + .035, n * ru + .1, H))
        M = Matrix.Translation((a + b) / 2) @ Euler((-math.atan2(H, n * ru + .15), 0, 0)).to_matrix().to_4x4()
        box('wood_dark', None, (.07, (b - a).length + .25, .26), M, bev=.014, seg=2, cuts=6, warp=.003)
    for i in range(n):
        z = ri * (i + 1)
        box('wood_deck', (W / 2, i * ru + .12, z - .02), (W - .02, .26, .045), bev=.01, seg=2, warp=.002, cuts=1, tint=rnd(.7, 1.1))
        for sx in (.04, W - .04): box('iron', (sx, i * ru + .12, z + .004), (.02, .02, .006), bev=.002)
    for sx in (.0, W):
        for i in range(0, n + 1, 3): box('iron', (sx, i * ru + .1, ri * i + .55), (.025, .025, 1.0), bev=.004)
        sweep('rope', [Vector((sx, k * ru * n / 10 + .05, ri * n * k / 10 + 1.05)) - Vector((0, 0, .06 * sin(pi * k / 10))) for k in range(11)], .03, .03, .03)

def p_stairs_switchback():
    """Switchback stair with a landing: a solid stone lower flight (8 steps), a stone landing, a timber upper flight on posts going back
    the other way. 2 m wide, 3.3 m long, rise 3.2 m. Pivot: -X -Y corner, floor. Upper flight arrives at y = 0 at z = 3.2."""
    ri = .2; ru = .28
    for i in range(8):   # lower flight, stone blocks from the floor up
        top = ri * (i + 1)
        stone((.5, i * ru + ru / 2, top / 2), (1.0 - .01, ru - .006, top), lump=.012, round_=.03, res=.2)
    stone((1.0, 8 * ru + .5, .8), (2.0 - .01, 1.0 - .01, 1.6), lump=.014, round_=.035, res=.25)      # landing block
    box('wood_deck', (1.0, 8 * ru + .5, 1.6 - .02), (1.98, .98, .045), bev=.01, cuts=4, warp=.002, tint=rnd(.8, 1))
    for i in range(8):   # upper flight: timber treads on stringers, climbing back toward y = 0
        top = 1.6 + ri * (i + 1); y = 8 * ru - i * ru
        box('wood_deck', (1.5, y - ru / 2 + .12, top - .02), (.96, ru + .03, .045), bev=.008, seg=2, warp=.002, tint=rnd(.7, 1.1))
        box('wood_dark', (1.5, y - ru / 2 + .12, top - .12), (.9, .04, ri - .02), bev=.004, tint=rnd(.6, .9))
    for sx in (1.03, 1.97):
        a = Vector((sx, 8 * ru + .05, 1.6)); b = Vector((sx, -.05, 3.2 - .0))
        sweep('wood_dark', [a + (b - a) * (k / 6) + Vector((0, 0, -.12)) for k in range(7)], .08, .08, .28)
    for sx in (1.03, 1.97):
        for k in (0, 4, 8):
            y = 8 * ru - k * ru; z = 1.6 + ri * (k + 1)
            post(sx, y + .1, 0 if k == 0 else 1.6, z - .02, w=.1)
    balustrade(0.03, 0.1, 0.03, 8 * ru, 0.0, slope_to=1.6)
    balustrade(1.97, 8 * ru + .1, 1.97, .1, 1.6, slope_to=3.2)
    balustrade(0.03, 8 * ru, 0.03, 8 * ru + .98, 1.6)
    balustrade(0.03, 8 * ru + .98, 1.97, 8 * ru + .98, 1.6)
    newel(.03, .1, 0); newel(.03, 8 * ru + .98, 1.6); newel(1.97, 8 * ru + .98, 1.6); newel(1.97, .1, 3.2 - .02)

def p_stairs_cellar():
    """Straight stone stair, 1.2 m wide, 16 solid stone steps (20 x 28 cm) between a heavy stone wall (left) and a timber rail on iron posts (right).
    Pivot: left edge, front of first step, floor. Climbs toward +Y."""
    n = 16; ri = H / n; ru = .28; W = 1.2
    for i in range(n):
        top = ri * (i + 1)
        stone((W / 2, i * ru + ru / 2, top / 2), (W - .006, ru - .004, top), lump=.012, round_=.03, res=.2)
    for sy in range(n):   # side wall: stepped stone, one block per step, wall edge higher than the treads
        top = ri * (sy + 1) + .5
        stone((-.15, sy * ru + ru / 2, top / 2), (.3, ru - .004, top), lump=.012, round_=.03, res=.2)
    for i in range(0, n + 1, 4): box('iron', (W - .03, i * ru + .05, ri * i + .55), (.03, .03, 1.0), bev=.004)
    sweep('wood_dark', [Vector((W - .03, k * n * ru / 8 + .05, ri * n * k / 8 + 1.05)) for k in range(9)], .07, .07, .07)
    box('stone', (W / 2, n * ru + .3, H - .05), (W, .6, .1), bev=.02, tint=rnd(.6, .9))

def p_gallery():
    """Gallery: a 2 m wide, 1.2 m deep plank balcony fixed to a wall (wall at y = 0) with carved brackets underneath, a fascia and a
    railing on turned balusters along its open edge. Top of the floor at z = 0; set it at z = 320. Pivot: -X -Y corner (at the wall)."""
    planks_x(0, MOD, 0, 1.2, 0, t=.045)
    for x in (.25, 1.0, 1.75): joist_y(x, 0, 1.2, -.045, d=.24, w=.14)
    box('wood_dark', (1, 1.18, -.15), (MOD, .1, .3), bev=.02, seg=2, pin=True, cuts=4, tint=rnd(.85, 1.1))
    bead_run((.05, 1.24, -.05), (1.95, 1.24, -.05), r=.013); bead_run((.05, 1.24, -.25), (1.95, 1.24, -.25), r=.013)
    for x in (.35, 1.65): curved_brace((x, .06, -.9), (x, 1.12, -.3), .12, .12, .14)
    balustrade(0.05, 1.12, 1.95, 1.12, 0.0)
    for x in (.05, 1.95): newel(x, 1.12, 0)
    balustrade(0.05, 0.06, .05, 1.12, 0.0); balustrade(1.95, 0.06, 1.95, 1.12, 0.0)

def p_rail():
    """Straight 2 m balustrade for stairwell openings and landings: top rail, bottom rail, turned balusters, newel at each end. Pivot: left end, centre, floor (place at z = 320)."""
    balustrade(0.12, 0, 1.88, 0, 0.0); newel(0.07, 0, 0); newel(1.93, 0, 0)

def p_floor_rim():
    """Fascia that closes the edge of an upper floor (where it overlooks a lower room or the outside): carved band with bead mouldings. 2 m. Pivot: left end, floor edge line (y = 0), z = 0 at the top of the floor."""
    box('wood_dark', (1, .06, -.18), (MOD, .12, .36), bev=.02, seg=2, pin=True, cuts=4, tint=rnd(.85, 1.1))
    box('wood_dark', (1, .1, -.01), (MOD, .2, .04), bev=.008, pin=True)
    bead_run((.05, .13, -.08), (1.95, .13, -.08), r=.014); bead_run((.05, .13, -.3), (1.95, .13, -.3), r=.014)
    for x in (.0, 1.0, 2.0): box('wood_dark', (x, .06, -.18), (.12, .16, .4), bev=.02, seg=2)

def p_floor_trapdoor():
    """Plank floor tile with a cross-battened trap door (1 x 1 m, iron ring and strap hinges), closed. Top at z = 0. Pivot: -X -Y corner."""
    p_floor_plank()
    box('wood_door', (1, 1, .012), (.96, .96, .03), bev=.008, seg=2, cuts=3, tint=rnd(.8, 1))
    for z_ in (.3, .7): box('wood_dark', (1, 1 - .48 + z_ * .96 - .0, .035), (.9, .09, .02), bev=.006)
    box('wood_dark', (1, 1, .035), (.09, .9, .02), bev=.006)
    for sx in (-.32, .32): box('iron', (1 + sx, .54, .03), (.12, .16, .012), bev=.003)
    torus('iron', (1, 1.3, .035), .06, .008, seg=18, sseg=5)
    box('iron', (1, 1.3, .03), (.04, .04, .014), bev=.004)

PIECES += [
    ('HI_Partition_Timber_Upper_2m', lambda: p_partition('plain', 2.4)),
    ('HI_Partition_Timber_Window_Upper_2m', lambda: p_partition('window', 2.4)),
    ('HI_Wall_Stone_Upper_2m', lambda: p_stone_wall('plain', 2.4)),
    ('HI_Wall_Stone_Window_Upper_2m', lambda: p_stone_wall('window', 2.4)),
    ('HI_Stairs_Spiral_Stone', p_stairs_spiral),
    ('HI_Stairs_Ship_Companionway', p_stairs_ship),
    ('HI_Stairs_Switchback_Landing', p_stairs_switchback),
    ('HI_Stairs_Cellar_Stone', p_stairs_cellar),
    ('HI_Gallery_2m', p_gallery),
    ('HI_Rail_Balustrade_2m', p_rail),
    ('HI_Floor_Rim_2m', p_floor_rim),
    ('HI_Floor_Trapdoor_2m', p_floor_trapdoor),
]

# ---------------- materials (slot names match Unreal's Kits/Dwarf/Harbour/Materials) ----------------
MATS = {
    'stone': ms_mat('M_Stone_Megascans', 'te0kfe0g', .9),
    'flag': ms_mat('M_Flagstone_Megascans', 'vhogcgc', 1.0),   # Megascans Flagstone_Floor_vhogcgc (Unreal swaps by slot name)
    'wood_v': mat('M_Wood_Dark_V', (.075, .055, .042), .72, grain=(6, 6, .25), bump=.35, scale=4),
    'wood_dark': mat('M_Wood_Dark', (.07, .052, .04), .7, grain=(1.2, 1.2, 1.2), bump=.3, scale=5),
    'wood_door': mat('M_Wood_Door', (.12, .07, .04), .65, grain=(6, 6, .25), bump=.3, scale=4),
    'wood_deck': mat('M_Wood_Deck', (.16, .145, .125), .78, grain=(1.5, 6, 1.5), bump=.4, scale=4),
    'rope': mat('M_Rope', (.42, .34, .22), .85, bump=.5, scale=40),
    'iron': mat('M_Iron', (.04, .04, .045), .5, metal=.8, bump=.2),
    'glow': mat('M_Glow', (.9, .55, .25), .4, emit=(1.0, .55, .22)),
    'cloth': mat('M_Cloth', (.22, .17, .12), .9, bump=.6, scale=60, grain=(3, 3, 3)),
    'fabric': mat('M_Cloth', (.22, .17, .12), .9, bump=.6, scale=60, grain=(3, 3, 3)),
    'fur': mat('M_Fur', (.2, .15, .11), .95, bump=.8, scale=120, grain=(4, 4, 4), sss=.15),
    'pottery': mat('M_Pottery', (.24, .13, .07), .55, bump=.15, scale=14),
    'straw': mat('M_Straw', (.42, .34, .22), .85, bump=.5, scale=40),
}
# Unreal material slot names (agreed with the PC import thread): each of our own bags goes into one of these
SLOT = {'stone': 'Stone', 'flag': 'Floor', 'wood_deck': 'Floor', 'wood_v': 'Wall', 'wood_dark': 'Timber', 'wood_door': 'Trim',
        'rope': 'Straw', 'straw': 'Straw', 'iron': 'Metal', 'glow': 'Glow', 'cloth': 'Fabric', 'fabric': 'Fabric', 'fur': 'Fur', 'pottery': 'Pottery'}

# ---------------- baked vertex-colour shading ----------------
from mathutils.bvhtree import BVHTree
def bake_shade(o, rays=8):
    """Bake the shading into the 'Col' vertex colour (it multiplies the material): ambient occlusion from rays cast
    over the piece itself, darker low down and in crevices (grime), lighter on worn convex edges. Alpha = edge wear 0..1
    for Unreal's master material (wear mask)."""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm)
    wear = {}
    for v in bm.verts:
        w = 0.0
        for e in v.link_edges:
            if len(e.link_faces) == 2:
                try: w = max(w, min(1.0, abs(e.calc_face_angle(0)) / 1.1))
                except ValueError: pass
        wear[v.index] = w
    big = len(bm.verts) > 25000; rays = 4 if big else rays
    rr = random.Random(5); dirs = []
    for _ in range(rays):
        while True:
            d = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(0, 1)))
            if 0.05 < d.length <= 1: dirs.append(d.normalized()); break
    ao = {}
    for v in bm.verts:
        n = v.normal if v.normal.length > 0 else Vector((0, 0, 1)); hit = 0
        for d in dirs:
            # tilt the ray set into the surface's hemisphere
            dd = (d + n * 1.0).normalized()
            if tree.ray_cast(v.co + n * .004, dd, .55)[0] is not None: hit += 1
        ao[v.index] = 1.0 - hit / rays
    lay = bm.loops.layers.color['Col']
    for f in bm.faces:
        for l in f.loops:
            v = l.vert; a = ao[v.index]; w = wear[v.index]
            k = (.62 + .38 * a) * (1.0 - .18 * max(0.0, 1.0 - v.co.z / 1.4))          # crevices + a little low-down grime
            k *= 1.0 + .22 * w                                                       # worn convex edges are lighter
            r, g, b, _ = l[lay]
            l[lay] = (min(r * k, 1.4), min(g * k, 1.4), min(b * k, 1.4), w)
    bm.to_mesh(me); bm.free()

SLOT_MATS = {}
for _k, _sl in SLOT.items():
    if _sl not in SLOT_MATS:
        SLOT_MATS[_sl] = MATS[_k].copy(); SLOT_MATS[_sl].name = 'M_DwarfInt_' + _sl

def sculpt_relief(bm, amp=.007, edge=.032, ridged=False, seed_=0.0):
    """Sculpt pass: split long edges to about `edge` metres, then push every vertex along its normal by layered noise
    (broad undulation, chisel pits, fine pitting, a few cracks), so the surface has real relief, not just a bump map."""
    for _ in range(3):
        es = [e for e in bm.edges if e.calc_length() > edge * 1.5]
        if not es: break
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
    bm.normal_update()
    off = Vector((seed_, seed_ * .7, seed_ * 1.3))
    ext = [max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3)] if bm.verts else [1, 1, 1]
    thin = ext.index(min(ext))     # the wall's thin axis: relief goes on the big faces, edges stay crisp
    for v in bm.verts:
        p = v.co + off
        d = noise.fractal(p * 7.0, .55, 2.0, 4) * .55 + noise.fractal(p * 26.0, .6, 2.0, 3) * .3 + noise.turbulence(p * 60.0, 2, False) * .22
        d += (noise.cell(p * 11.0) - .5) * .5 + (noise.cell(p * 27.0) - .5) * .2     # flat chisel facets with sharp steps
        if ridged:
            d += -abs(noise.noise(Vector((p.x * 3, p.y * 3, p.z * 22)))) * .5     # strata
        crack = abs(noise.noise(p * 5.0)); crack = max(0.0, .05 - crack) * 14      # thin cracks
        v.co += v.normal * (amp * (d - crack * .9) * (.25 + .75 * abs(v.normal[thin]) ** 2))

def build(name, fn):
    """Run a piece builder into fresh bags and make ONE object with a material slot per bag."""
    BAGS.clear(); seed(name); fn()
    me = bpy.data.meshes.new(name); big = bmesh.new(); big.loops.layers.color.new('Col')
    slots = []
    for mname, bm in BAGS.items():
        if mname in ('stone', 'flag'): sculpt_relief(bm, amp=.013 if mname == 'stone' else .008, ridged=(mname == 'stone'), seed_=R.uniform(0, 50))
        tmp = bpy.data.meshes.new('t'); bm.to_mesh(tmp); bm.free()
        sl = SLOT[mname]
        if sl not in slots: slots.append(sl)
        idx = slots.index(sl)
        for p in tmp.polygons: p.material_index = idx
        big.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    # every shell outward (no inside-out faces, so no holes with backface culling), then 1 UV = 1 m box projection
    bmesh.ops.recalc_face_normals(big, faces=list(big.faces))
    uvl = big.loops.layers.uv.new('UVMap')
    for f in big.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[uvl].uv = ((c.y, c.z) if ax == 0 else (c.x, c.z) if ax == 1 else (c.x, c.y))
    big.to_mesh(me); big.free()
    for sl in slots:
        me.materials.append(SLOT_MATS[sl])
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    bake_shade(o)
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    return o

os.makedirs(OUTDIR + '/fbx', exist_ok=True)
objs = {}; manifest = []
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

# ---------------- previews ----------------
def put(name, x, y, z=0.0, rot=0.0):
    src = objs[name]; o = bpy.data.objects.new(name + '_i', src.data); sc.collection.objects.link(o)
    o.location = (x, y, z); o.rotation_euler = (0, 0, radians(rot))
    o.modifiers.new('wn', 'WEIGHTED_NORMAL'); return o
for o in objs.values(): o.hide_render = True; o.hide_viewport = True

def lights_and_cam(cam_loc, target, lens, sun=False):
    w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.38, .36, .34, 1); bg.inputs['Strength'].default_value = .8; sc.world = w
    cam = bpy.data.cameras.new('c'); cam.lens = lens; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    co.location = cam_loc; co.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
def light(kind, loc, energy, color, size=.3, rot=None):
    l = bpy.data.lights.new('l', kind); l.energy = energy; l.color = color
    if kind == 'POINT': l.shadow_soft_size = size
    lo = bpy.data.objects.new('l', l); sc.collection.objects.link(lo); lo.location = loc
    if rot: lo.rotation_euler = rot
    return lo

def room():
    """A 6 x 4 m ground-floor room built only from kit pieces; the front and right walls are left off so we can look in."""
    WY = 4.225                                            # back wall line (stone walls are 0.45 thick, centred on it)
    for i in range(3):                                    # flagstone by the hearth, planks in the dining half
        for j in range(2): put('HI_Floor_Flagstone_2m' if i == 0 else 'HI_Floor_Plank_2m', i * 2, j * 2)
    for i, nm in enumerate(('HI_Wall_Stone_2m', 'HI_Wall_Stone_Window_2m', 'HI_Wall_Stone_2m')): put(nm, i * 2 + 2, WY, rot=180)
    put('HI_Hearth_Stone_2m', 2, WY - .225, rot=180)
    put('HI_Wall_Stone_Arch_2m', -.225, 2, rot=-90); put('HI_Wall_Stone_2m', -.225, 4.45, rot=-90)
    for i in range(3):
        for j in range(2): put('HI_Ceiling_Stairwell_2m' if (i == 2 and j == 1) else 'HI_Ceiling_Beams_2m', i * 2, j * 2, H)
    put('HI_Pillar_Post', 3.2, 1.9)
    put('HI_Table_Long', 4.0, 1.6); put('HI_Bench_Long', 4.0, 2.35); put('HI_Bench_Long', 4.0, .9, rot=180)
    put('HI_Chair_High', 5.2, 1.6, rot=90); put('HI_Tableware', 3.7, 1.6, .78)
    put('HI_Bedroll_Straw', 5.4, 2.95, rot=90); put('HI_Rug_Wool_Woven', 4.0, 1.6); put('HI_Rug_Fur_Bear', 1.45, 2.3, rot=100); put('HI_Pelt_Throw', 3.6, 2.3, .46); put('HI_Cupboard', 4.2, WY - .225 - .26, rot=180)
    put('HI_Shelf_Wall_2m', 6.0, WY - .225, rot=180)
    put('HI_Stool', 2.55, 2.8); put('HI_Stool', 2.9, 3.2, rot=40); put('HI_Rope_Coil', 1.5, .5)
    put('HI_Crates_Stack', .6, .6, rot=10); put('HI_Anchor', .6, 1.55, rot=60)
    put('HI_Lamp_Hanging', 4.0, 1.6, H - .0)
    put('HI_Candlestick', 2.5, 3.9); put('HI_Table_Round', 1.7, 1.0); put('HI_Tableware', 1.7, 1.0, .78)
    light('POINT', (1.0, 3.2, .7), 120, (1, .5, .2), .25)          # the fire
    light('POINT', (4.0, 1.6, 2.45), 70, (1, .72, .4), .2)         # hanging lamp
    light('POINT', (3.0, .6, 2.7), 90, (1, .8, .6), .6); light('POINT', (5.0, 3.2, 2.6), 50, (1, .8, .6), .6)
    lights_and_cam((6.4, -1.5, 1.7), (2.3, 3.0, 1.2), 21)
    sc.render.resolution_x, sc.render.resolution_y = 1800, 1200
    sc.render.filepath = OUTDIR + '/interior_room.png'

def sheet(names, cols, path, cell=4.2, rot=0):
    for k, n in enumerate(names):
        x, y = (k % cols) * cell, -(k // cols) * cell
        o = put(n, x + (2.0 if rot else 0), y, 0, rot); 
    rows = (len(names) + cols - 1) // cols
    cx = (cols - 1) * cell / 2; cy = -(rows - 1) * cell / 2
    light('SUN', (0, 0, 10), 2.6, (1, .93, .85), rot=(radians(40), radians(10), radians(-30)))
    light('POINT', (cx, cy - 4, 6), 900, (1, .85, .65), 1.0)
    lights_and_cam((cx, cy - 12 - rows * 3, 9 + rows * 3), (cx, cy, 0.8), 34)
    sc.render.resolution_x, sc.render.resolution_y = 2200, 1150
    sc.render.filepath = path

which = os.environ.get('SHOT', 'room')
if which == 'room': room()
elif which == 'A': sheet([n for n, _ in PIECES[:17]], 6, OUTDIR + '/interior_sheet_structure.png')
elif which == 'B': sheet([n for n, _ in PIECES[17:-12]], 8, OUTDIR + '/interior_sheet_furniture.png')
elif which == 'D': sheet([n for n, _ in PIECES[-12:]], 4, OUTDIR + '/interior_sheet_levels.png', cell=5.0)
elif which == 'C':   # close-up of the carved and fitted pieces
    sheet(['HI_Hearth_Stone_2m', 'HI_Wall_Stone_Window_2m', 'HI_Wainscot_2m', 'HI_Beam_Carved_2m', 'HI_Pillar_Post'], 5, OUTDIR + '/interior_closeup.png', cell=2.6, rot=180)
    sc.camera.location = (5.3, -6.5, 2.4); sc.camera.rotation_euler = (Vector((5.3, 0, 1.4)) - sc.camera.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.render.render(write_still=True)
