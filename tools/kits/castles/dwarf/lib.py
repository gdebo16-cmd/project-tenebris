"""Shared helpers for the dwarf castle kit (exterior + interior). Pure bpy/bmesh, metres, 1 BU = 1 m.
Bag = one bmesh per material slot. box() and stone() are the harbour kit's hand-worked blocks (bevelled, lumpy, chipped);
masonry() lays them in courses; arch() sets voussoirs; relief() pushes an hmap.py height map out of a face (carved stone).
Everything goes through the current transform XF, so a wall built along +x can be turned into the four sides of a tower."""
import bpy, bmesh, math, random, sys, os, json, zlib
from math import sin, cos, tan, pi, sqrt, radians, asin, atan2
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
import numpy as np

R = random.Random(7)
FACET = 0.0     # chisel-facet depth (m) added to every stone(); the interior sets it
BAGS = {}
XF = Matrix.Identity(4)


class xf:
    """with xf(Matrix): everything added inside is transformed by it (rotations / translations only, no mirrors)."""
    def __init__(self, M): self.M = M
    def __enter__(self):
        global XF; self.old = XF; XF = XF @ self.M
    def __exit__(self, *a):
        global XF; XF = self.old


def T(x=0, y=0, z=0, rz=0, rx=0, ry=0):
    return Matrix.Translation((x, y, z)) @ Euler((radians(rx), radians(ry), radians(rz))).to_matrix().to_4x4()


def seed(name): R.seed(zlib.crc32(name.encode()))


def bag(m):
    if m not in BAGS:
        bm = bmesh.new(); bm.loops.layers.color.new('Col'); BAGS[m] = bm
    return BAGS[m]


def _commit(m, t, tint):
    """Copy temp bmesh t into bag m with the current XF and a flat vertex tint."""
    bm = bag(m); t.transform(XF)
    vm = {v: bm.verts.new(v.co) for v in t.verts}
    lay = bm.loops.layers.color['Col']
    for f in t.faces:
        nf = bm.faces.new([vm[v] for v in f.verts])
        for l in nf.loops: l[lay] = (*tint, 1.0)
    t.free()


def box(m, c, s, M=None, bev=0.01, seg=1, tint=None, warp=0.0, cuts=0, pin=False):
    """Bevelled box of size s centred at c (or placed by matrix M). warp bends it along its long axis."""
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
            if pin: d *= max(0.0, cos(pi * v.co[ax] / s[ax]))
            for i in range(3):
                if i != ax: v.co[i] += d * (0.6 if i == 2 else 1.0)
    t.transform(M if M is not None else Matrix.Translation(c))
    _commit(m, t, tint or (R.uniform(.8, 1.1),) * 3)


def stone(c, s, rot=(0, 0, 0), m='stone', lump=0.012, chips=0.02, round_=0.03, res=0.12, tint=None):
    """Hand-worked stone: sliced, rounded, lumpy, chipped."""
    t = bmesh.new()
    bmesh.ops.create_cube(t, size=1.0); bmesh.ops.scale(t, vec=s, verts=t.verts)
    for v in t.verts: v.co += Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1))) * min(s) * 0.04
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
        if FACET:   # flat chisel facets: terraced noise with short soft risers, so the face reads as struck by a tool, not as a lump
            t_ = (noise.noise(q * 6.5 + sd * 2) * .5 + .5) * 5; k_ = math.floor(t_); fr_ = min(1.0, max(0.0, (t_ - k_ - .75) / .25))
            wave += (k_ + fr_ * fr_ * (3 - 2 * fr_)) / 5 * FACET / max(lump, 1e-4)
        chip = max(0, noise.noise(q * 9 + sd * 3) - .15) * chips if edge >= 2 else 0
        mv.append((v, q + n * (wave * lump - chip)))
    for v, q in mv: v.co = q
    t.transform(Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4())
    tn = R.uniform(.72, 1.1)
    _commit(m, t, tint or (tn, tn * R.uniform(.96, 1.03), tn * R.uniform(.94, 1.04)))


def quad(m, pts, tint=(1, 1, 1)):
    t = bmesh.new()
    vs = [t.verts.new(p) for p in pts]
    try: t.faces.new(vs)
    except ValueError: t.free(); return
    _commit(m, t, tint)


def frame(origin, xdir, ydir):
    x = Vector(xdir).normalized(); y = Vector(ydir).normalized(); z = x.cross(y).normalized(); y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(origin); return M


def beam(a, b, w, d, m='timber', bev=0.015, warp=0.006, pin=False, tint=None):
    a, b = Vector(a), Vector(b); L = (b - a).length; dirv = (b - a) / L
    up = Vector((0, 0, 1)) if abs(dirv.z) < .9 else Vector((1, 0, 0))
    side = dirv.cross(up).normalized()
    box(m, None, (L, w, d), frame((a + b) / 2, dirv, side), bev=bev, warp=warp, cuts=max(1, int(L / 0.4)), pin=pin, tint=tint)


def lathe(m, prof, seg=16, c=(0, 0, 0), wob=0.0, tint=(1, 1, 1), cap=True):
    """Solid of revolution about the vertical axis through c. prof = [(radius, z)] bottom to top."""
    rings = []
    for rr, z in prof:
        ph = R.uniform(0, 6.28)
        rings.append([(c[0] + rr * (1 + wob * sin(k * 3 + ph)) * cos(2 * pi * k / seg),
                       c[1] + rr * (1 + wob * sin(k * 3 + ph)) * sin(2 * pi * k / seg), c[2] + z) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            quad(m, [a[k], a[k2], b[k2], b[k]], tint)
    if cap:
        quad(m, rings[0][::-1], tint); quad(m, rings[-1], tint)


def torus(m, c, R0, r, M=None, seg=20, sseg=8, tint=(1, 1, 1)):
    M = M or Matrix.Identity(4)
    for i in range(seg):
        for j in range(sseg):
            def P(i, j):
                a = 2 * pi * i / seg; b = 2 * pi * j / sseg
                return M @ (Vector(c) + Vector(((R0 + r * cos(b)) * cos(a), (R0 + r * cos(b)) * sin(a), r * sin(b))))
            quad(m, [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)][::-1], tint)


def ell(m, c, r, n=(12, 8), amp=0.0, tint=(1, 1, 1), rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=n[0], v_segments=n[1], radius=1.0)
    sd = Vector((R.uniform(0, 50),) * 3)
    for v in bm.verts:
        p = v.co.copy(); w = noise.noise(p * 2.2 + sd) * amp
        v.co = Vector((p.x * r[0] * (1 + w), p.y * r[1] * (1 + w), p.z * r[2] * (1 + w)))
    bm.transform(Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4())
    _commit(m, bm, tint)


# ---------------- masonry ----------------
def hole_levels(holes):
    """Heights where courses should break so stones meet an opening's spring line, sill and lintel exactly."""
    out = set()
    for a, b, lo, hi in holes:
        for u in (a + .01, (a + b) / 2, b - .01):
            out.add(round(lo(u), 3))
        out.add(round(hi((a + b) / 2), 3)) if hi((a + b) / 2) < 50 else None
    return sorted(out)


def masonry(u0, u1, z0, z1, yc, depth, holes=(), ch=(.30, .44), ln=(.55, 1.0), m='stone', lump=.011, rot_ax='x', res=.2, round_=.03, offs=0.0, darken=None):
    """Courses of worked stones of varying height along u (x, or y with rot_ax='y'); stones are clipped around holes
    [(a, b, lo(u), hi(u))]. Ends are flush at u0/u1 so pieces butt together. offs = random in/out of each stone's face."""
    z = z0; levels = hole_levels(holes)
    while z < z1 - .03:
        h = min(R.uniform(*ch), z1 - z)
        if z1 - (z + h) < .14: h = z1 - z
        for L_ in levels:
            if z + .06 < L_ < z + h + .0: h = L_ - z
        step = .02; free = []; u = u0
        while u < u1 - 1e-6:
            um = u + step / 2; blocked = False
            for ha, hb, lo, hi in holes:
                if ha <= um <= hb and lo(um) < z + h - .01 and hi(um) > z + .01: blocked = True; break
            if free and not blocked and abs(free[-1][1] - u) < 1e-6: free[-1][1] = u + step
            elif not blocked: free.append([u, u + step])
            u += step
        for a, b in free:
            b = min(b, u1); x = a
            while x < b - .03:
                L = min(R.uniform(*ln), b - x)
                if b - (x + L) < .22: L = b - x
                o = R.uniform(-offs, offs)
                c = (x + L / 2, yc + R.uniform(-.01, .01) + o, z + h / 2); s = (L - .012, depth, h - .012)
                if rot_ax == 'y': c = (yc + R.uniform(-.01, .01) + o, x + L / 2, z + h / 2); s = (depth, L - .012, h - .012)
                tn = R.uniform(.72, 1.08)
                stone(c, s, m=m, lump=lump, rot=(0, 0, R.uniform(-.01, .01)), res=res, round_=round_, tint=(tn, tn * R.uniform(.97, 1.03), tn * R.uniform(.95, 1.04)))
                x += L
        z += h


def rect_hole(xa, xb, za, zb): return (xa, xb, (lambda u, v=za: v), (lambda u, v=zb: v))


def arch_hole(cx, zs, rout, zlo=0.0, rin=None):
    """Opening for an arch ring: clear width +-rin from zlo up to the spring line zs (stones stand beside it), and above the spring the
    whole ring (radius rout) is left for the voussoirs, so no gap shows between ring and wall."""
    rin = rout if rin is None else rin
    return (cx - rout, cx + rout, (lambda u: zlo if abs(u - cx) <= rin else zs), (lambda u: zs + sqrt(max(0.0, rout ** 2 - (u - cx) ** 2))))


def arch(cx, zs, rin, rout, y, depth, n=None, m='stone', keystone=0.12, tint=None):
    """Semicircular ring of voussoirs, plane x-z, centred (cx, zs), between radii rin and rout, at depth centre y."""
    rout += .05
    n = n or max(7, int(pi * (rin + rout) / 2 / 0.38) | 1)
    for i in range(n):
        a0 = pi * i / n; a1 = pi * (i + 1) / n; am = (a0 + a1) / 2
        phi = pi / 2 - am            # angle from vertical, +ve toward +x
        rm = (rin + rout) / 2
        wd = (a1 - a0) * rm
        big = 1.0 + (keystone if i == n // 2 else 0)
        s = (wd - .014, depth, (rout - rin) * big)
        c = (cx + rm * cos(am), y, zs + rm * sin(am))
        # local z (radial) -> direction (cos am, 0, sin am): rotate about y by phi_y
        stone(c, s, rot=(0, pi / 2 - am, 0), m=m, lump=.008, res=.2, round_=.025, tint=tint)


def soffit(cx, zs, r, y0, y1, m='stone', n=14, tint=(.55, .55, .55), flat_to=None):
    """Inside of a semicircular arch (tunnel roof) from y0 to y1, plus vertical jamb faces down to flat_to."""
    pts = [(cx + r * cos(pi * i / n), zs + r * sin(pi * i / n)) for i in range(n + 1)]
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        quad(m, [(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)][::-1], tint)
    if flat_to is not None:
        quad(m, [(cx + r, y0, zs), (cx + r, y1, zs), (cx + r, y1, flat_to), (cx + r, y0, flat_to)][::-1], tint)
        quad(m, [(cx - r, y0, zs), (cx - r, y1, zs), (cx - r, y1, flat_to), (cx - r, y0, flat_to)], tint)


def wall_shell(u0, u1, z0, z1, thick, holes=(), face=0.34, outer='stone', inner='stone', ch=(.30, .44), ln=(.55, 1.0), res=.22, y0=0.0, core_tint=(.62, .62, .62), holes_in=None, core_holes=None):
    """A stone wall slab along x with centre of thickness at y=y0. Outer face (-y) and inner face (+y) are laid masonry
    (holes are cut through both); a dark core fills between so there is never a see-through gap."""
    yo = y0 - thick / 2 + face / 2; yi = y0 + thick / 2 - face / 2
    cth = max(.05, thick - 2 * face + .1)
    # core: boxes around rectangular bounds of holes
    if core_holes is None:
        core_holes = []
        for h in (holes_in if holes_in is not None else holes):
            a, b = h[0], h[1]
            us = [a + .01, (a + b) / 2, b - .01]
            core_holes.append((a, b, min(h[2](u) for u in us), max(h[3](u) for u in us)))
    cur = u0; parts = []
    for a, b, zlo, zhi in sorted(core_holes):
        if a > cur: parts.append((cur, a, None))
        parts.append((a, b, (zlo, zhi))); cur = b
    if cur < u1: parts.append((cur, u1, None))
    for a, b, hz in parts:
        if hz is None:
            box('stone', None, (b - a, cth, z1 - z0), Matrix.Translation(((a + b) / 2, y0, (z0 + z1) / 2)), bev=0, tint=core_tint)
        else:
            if hz[0] > z0 + .02: box('stone', None, (b - a, cth, hz[0] - z0), Matrix.Translation(((a + b) / 2, y0, (z0 + hz[0]) / 2)), bev=0, tint=core_tint)
            if hz[1] < z1 - .02: box('stone', None, (b - a, cth, z1 - hz[1]), Matrix.Translation(((a + b) / 2, y0, (hz[1] + z1) / 2)), bev=0, tint=core_tint)
    masonry(u0, u1, z0, z1, yo, face, holes, m=outer, ch=ch, ln=ln, res=res, offs=.012)
    masonry(u0, u1, z0, z1, yi, face, holes_in if holes_in is not None else holes, m=inner, ch=ch, ln=ln, res=res + .08, offs=.01)


def reveal_rect(xa, xb, za, zb, y0, y1, m='stone', tint=(.5, .5, .5)):
    """Four flat faces lining a rectangular opening from y0 to y1."""
    quad(m, [(xa, y0, za), (xa, y1, za), (xa, y1, zb), (xa, y0, zb)], tint)
    quad(m, [(xb, y0, za), (xb, y0, zb), (xb, y1, zb), (xb, y1, za)], tint)
    quad(m, [(xa, y0, za), (xb, y0, za), (xb, y1, za), (xa, y1, za)][::-1], tint)
    quad(m, [(xa, y0, zb), (xa, y1, zb), (xb, y1, zb), (xb, y0, zb)][::-1], tint)


# ---------------- carved relief ----------------
def relief(m, hm, origin, ex, ey, n, w, h, res=0.014, scale=0.012, base=0.004):
    """Lay a carved panel w x h metres: grid from origin along ex (width) / ey (height), pushed along n by the height map (cm * scale)."""
    origin, ex, ey, n = Vector(origin), Vector(ex).normalized(), Vector(ey).normalized(), Vector(n).normalized()
    nx, ny = max(1, int(w / res)), max(1, int(h / res))
    rows = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            d = hm.sample(w * 100 * i / nx, h * 100 * j / ny) * scale
            row.append(origin + ex * (w * i / nx) + ey * (h * j / ny) + n * (base + d))
        rows.append(row)
    for j in range(ny):
        for i in range(nx):
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            dep = (rows[j][i] - origin).dot(n) / 0.03
            k = 0.55 + 0.45 * max(0.0, min(1.0, dep))
            nrm = (q[1] - q[0]).cross(q[3] - q[0])
            quad(m, q if nrm.dot(n) > 0 else q[::-1], (k, k, k))


def rune_band(w_cm, h_cm, seed=5, depth=1.8):
    """Carved band of angular dwarf runes (a staff with diagonal branches) between two ruled lines, from the Uron height-map method."""
    from hmap import HMap
    hm = HMap(w_cm, h_cm, seed); rr = random.Random(seed)
    stw = max(0.7, h_cm * 0.045)
    pad = h_cm * 0.28
    x = pad * 1.2
    while x < w_cm - pad * 1.4:
        top, bot = h_cm - pad, pad
        hm.stroke([(x, bot), (x, top)], stw, depth, groove=0.25)
        for _ in range(rr.choice((1, 2, 2, 3))):
            y0 = rr.uniform(bot + 0.1 * (top - bot), top - 0.35 * (top - bot)); dy = rr.uniform(.2, .4) * (top - y0 + .3 * h_cm)
            sgn = rr.choice((-1, 1)); dx = rr.uniform(.18, .32) * h_cm
            if rr.random() < .5: hm.stroke([(x, y0), (x + sgn * dx, y0 + dy)], stw, depth, groove=0.25)
            else: hm.stroke([(x, y0 + dy), (x + sgn * dx, y0)], stw, depth, groove=0.25)
        x += rr.uniform(.55, .85) * h_cm
    for yy in (pad * 0.55, h_cm - pad * 0.55):
        hm.stroke([(pad * .4, yy), (w_cm - pad * .4, yy)], stw * .8, depth * .7, groove=0.2)
    return hm.chisel().border(1.0, 1.3)


# ---------------- slots and materials ----------------
def mat(name, base, rough=.8, metal=0., grain=None, bump=.3, scale=6., emit=None, sss=0., ao=True):
    """Procedural stand-in material (noise ramp x vertex colour 'Col': R soot, G wear, B occlusion, A part random). Unreal swaps by slot name."""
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
    sp = N.new('ShaderNodeSeparateColor'); L.new(vc.outputs['Color'], sp.inputs['Color'])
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


# ---------------- build + export ----------------
def build(name, fn, mats, scene, ao=True):
    """Run a piece builder into fresh bags; ONE object with a material slot per bag, vertex colour baked (AO in B)."""
    BAGS.clear(); seed(name); fn()
    me = bpy.data.meshes.new(name); big = bmesh.new(); big.loops.layers.color.new('Col')
    slots = []
    for mname, bm in BAGS.items():
        tmp = bpy.data.meshes.new('t'); bm.to_mesh(tmp); bm.free()
        idx = len(slots); slots.append(mname)
        for p in tmp.polygons: p.material_index = idx
        big.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    bmesh.ops.recalc_face_normals(big, faces=big.faces[:])         # every solid island faces outward (no inside-out holes in Unreal)
    uv = big.loops.layers.uv.new('UVMap')                          # box-projected UVs in metres (one tile = 1 m), so every piece has UVs
    for f in big.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != ax]
        for l in f.loops: l[uv].uv = (l.vert.co[a], l.vert.co[b])
    big.to_mesh(me); big.free()
    for m in slots: me.materials.append(mats[m])
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    if ao and len(me.vertices) < 600000: bake_vc(o)
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    return o


def bake_vc(o, rays=6):
    """Bake ambient occlusion / soot / wear into vertex colour 'Col' (R soot: low and sheltered, G wear: sticking-out edges, B occlusion,
    A random per part). Multiplied over the face tint already stored in the colour; the tint stays in the material's own noise."""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); bm.verts.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm)
    lay = me.color_attributes['Col']
    n = len(me.vertices)
    ao = np.ones(n, np.float32); wear = np.zeros(n, np.float32)
    rr = random.Random(11)
    dirs = [Vector((rr.gauss(0, 1), rr.gauss(0, 1), abs(rr.gauss(0, 1)) + .1)).normalized() for _ in range(rays)]
    for v in bm.verts:
        nrm = v.normal
        if nrm.length < .1: continue
        # basis around normal
        t1 = nrm.cross(Vector((0, 0, 1)) if abs(nrm.z) < .9 else Vector((1, 0, 0))).normalized(); t2 = nrm.cross(t1)
        hit = 0
        for d in dirs:
            w = t1 * d.x + t2 * d.y + nrm * d.z
            if tree.ray_cast(v.co + nrm * .004, w, 2.0)[0] is not None: hit += 1
        ao[v.index] = 1 - .9 * hit / rays
        # edge wear: vertex whose neighbours bend away from its normal (convex)
        if v.link_edges:
            k = 0.0
            for e in v.link_edges:
                o2 = e.other_vert(v); dv = (o2.co - v.co)
                if dv.length > 1e-5: k += max(0.0, -nrm.dot(dv.normalized()))
            wear[v.index] = min(1.0, k / len(v.link_edges) * 2.5)
    bm.free()
    for p in me.polygons:
        pr = ((p.index * 2654435761) % 1000) / 1000.0
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index
            c = lay.data[li].color
            z = me.vertices[vi].co.z
            soot = max(0.0, min(1.0, (1 - ao[vi]) * .7 + (.35 if z < .5 else 0)))
            k = .45 + .55 * ao[vi]
            lay.data[li].color = (c[0] * k * (1 - .25 * soot) + wear[vi] * .08, c[1] * k * (1 - .25 * soot) + wear[vi] * .08, c[2] * k * (1 - .25 * soot) + wear[vi] * .08, 1.0)


def export(o, outdir, group=''):
    d = os.path.join(outdir, 'fbx', group); os.makedirs(d, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(d, o.name + '.fbx'), use_selection=True, object_types={'MESH'},
                             use_mesh_modifiers=True, mesh_smooth_type='FACE', axis_forward='-Y', axis_up='Z',
                             bake_space_transform=False, add_leaf_bones=False)


def run(pieces, mats, outdir, group, only=None, ao=True):
    """Build every (name, fn) in pieces (or those whose name contains `only`), export FBX, write manifest. Returns {name: object}."""
    sc = bpy.context.scene; objs = {}; manifest = []
    for name, fn in pieces:
        if only and not any(k in name for k in only): continue
        o = build(name, fn, mats, sc, ao=ao); objs[name] = o
        d = [round(v * 100) for v in o.dimensions]
        manifest.append({'name': name, 'tris': sum(len(p.vertices) - 2 for p in o.data.polygons), 'size_cm': d, 'slots': [m.name for m in o.data.materials]})
        export(o, outdir, group)
        print(name, manifest[-1]['tris'], d, flush=True)
    os.makedirs(os.path.join(outdir, 'fbx', group), exist_ok=True)
    json.dump(manifest, open(os.path.join(outdir, 'fbx', group, 'manifest%s.json' % ('_' + '_'.join(only) if only else '')), 'w'), indent=1)
    return objs
