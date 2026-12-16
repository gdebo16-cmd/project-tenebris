"""Hand-built Nordic harbour house (dwarf harbour test). Meters. Run with pip bpy:
   python harbour_house.py <out.png> [samples] [--fbx <path>]
Materials are our own procedural ones; stone and snow get swapped for Megascans in Unreal."""
import bpy, bmesh, math, random, sys
from math import sin, cos, tan, pi, sqrt, radians
from mathutils import Vector, Matrix, Euler, noise

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = args[0] if args else '/tmp/house/house.png'
SAMPLES = int(args[1]) if len(args) > 1 and args[1].isdigit() else 64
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

def box(m, c, s, M=None, bev=0.006, seg=1, tint=None, warp=0.0, cuts=0):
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

def beam(a, b, w, d, m='wood_dark', bev=0.012, warp=0.006):
    a, b = Vector(a), Vector(b); L = (b - a).length; dirv = (b - a) / L
    up = Vector((0, 0, 1)) if abs(dirv.z) < .9 else Vector((1, 0, 0))
    side = dirv.cross(up).normalized()
    box(m, None, (L, w, d), frame((a + b) / 2, dirv, side), bev=bev, warp=warp, cuts=max(1, int(L / 0.4)))

# ---------------- the house ----------------
W, D = 3.0, 4.0            # half width (x) and half depth (y)
PL = 0.55                  # stone plinth height
F1 = 3.15                  # first floor beam
JET = 0.38                 # upper storey jetty at the front
TOP = 5.55                 # wall top (eave line)
PITCH = radians(60)
RIDGE = TOP + W * tan(PITCH)
FRONT = -D

# stone plinth, uneven courses of worked stones, stepped door gap
def plinth_run(u0, u1, axis, wpos, holes=()):
    z = 0
    for ch in (0.3, 0.27):
        u = u0
        while u < u1 - 0.02:
            L = min(R.uniform(.35, .75), u1 - u)
            mid = u + L / 2
            if not any(a < mid < b for a, b in holes):
                c = (mid, wpos, z + ch / 2) if axis == 'x' else (wpos, mid, z + ch / 2)
                s = (L - .012, .5, ch - .012) if axis == 'x' else (.5, L - .012, ch - .012)
                stone(c, s, rot=(0, 0, R.uniform(-.03, .03)))
            u += L
        z += ch
plinth_run(-W - .05, W + .05, 'x', FRONT + .05, holes=[(-.62, .62)])
plinth_run(-W - .05, W + .05, 'x', D - .05)
plinth_run(-D + .3, D - .3, 'y', -W + .05); plinth_run(-D + .3, D - .3, 'y', W - .05)
for i, (z, dy) in enumerate(((0.09, -0.75), (0.27, -0.42))):  # door steps
    stone((0, FRONT + dy, z / 2 + (0 if i == 0 else .09)), (1.5 - i * .25, .42, .18 if i == 0 else .2), lump=.01)

# door: pointed (equilateral) arch, 1.15 wide, springs at 2.15
DW = 1.15; SPR = 2.05; DB = PL
def arch_z(x):  # top of the opening at x
    return SPR + sqrt(max(DW ** 2 - (abs(x) + DW / 2) ** 2, 0))
APEX = arch_z(0)

def boards(wall, u0, u1, z0, ztop, wpos, holes=(), bw=0.22):
    """Board-and-batten cladding. wall 'x' runs along x at y=wpos (front/back), 'y' along y at x=wpos.
    ztop(u) gives the top; holes are (u0,u1,zfun_bottom,zfun_top)."""
    n = max(1, round((u1 - u0) / bw)); w = (u1 - u0) / n
    out = -1 if wpos < 0 else 1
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
            d = R.uniform(0, .008)
            if wall == 'x': box('wood_v', (mid, wpos + out * d, (s0 + s1) / 2), (w - .006, .035, s1 - s0), bev=.005, tint=(tn,) * 3, warp=.004, cuts=3)
            else: box('wood_v', (wpos + out * d, mid, (s0 + s1) / 2), (.035, w - .006, s1 - s0), bev=.005, tint=(tn,) * 3, warp=.004, cuts=3)
            # batten over the seam
            if i < n - 1:
                xs = a + w
                if wall == 'x': box('wood_v', (xs, wpos + out * .03, (s0 + s1) / 2), (.055, .025, s1 - s0 - .02), bev=.006, warp=.003, cuts=3)
                else: box('wood_v', (wpos + out * .03, xs, (s0 + s1) / 2), (.025, .055, s1 - s0 - .02), bev=.006, warp=.003, cuts=3)

flat = lambda z: (lambda u: z)
win = lambda a, b, lo, hi: (a, b, flat(lo), flat(hi))
# ground floor front, with door and two windows
FY = FRONT + .02
boards('x', -W + .14, W - .14, PL, flat(F1), FY,
       holes=[(-DW / 2, DW / 2, flat(DB), arch_z), win(-2.25, -1.45, 1.3, 2.25), win(1.45, 2.25, 1.3, 2.25)])
# upper floor front (jettied) with the gable triangle above
UY = FRONT - JET + .02
gab = lambda u: TOP + (W + .1 - abs(u)) * tan(PITCH) - .12
boards('x', -W - .1 + .02, W + .1 - .02, F1 + .2, lambda u: min(gab(u), RIDGE - .3), UY,
       holes=[win(-1.9, -1.15, 3.8, 4.75), win(1.15, 1.9, 3.8, 4.75), win(-.35, .35, 6.7, 7.6)])
# side walls
for sx in (-1, 1):
    boards('y', -D + .14, D - .14, PL, flat(F1), sx * W, holes=[win(-1.2, -.4, 1.3, 2.2), win(1.2, 2.0, 1.3, 2.2)])
    boards('y', -D - JET + .14, D - .14, F1 + .2, flat(TOP), sx * (W + .06), holes=[win(-.4, .4, 3.9, 4.8)])
boards('x', -W + .14, W - .14, PL, lambda u: TOP + (W - abs(u)) * tan(PITCH) - .1, D, holes=[])

# timber frame: corner posts, sill, floor beam with joist ends, jetty brackets, wall plates
for sx in (-1, 1):
    for y in (FRONT, D):
        beam((sx * W, y, PL), (sx * W, y, F1 + .1), .24, .24, warp=.01)
    beam((sx * (W + .06), FRONT - JET, F1 + .12), (sx * (W + .06), FRONT - JET, TOP), .22, .22)
    beam((sx * (W + .06), FRONT - JET, TOP), (sx * (W + .06), D, TOP), .22, .2)          # wall plate
    beam((sx * W, FRONT, PL + .06), (sx * W, D, PL + .06), .2, .14)                     # side sill
beam((-W - .1, FRONT, PL + .07), (W + .1, FRONT, PL + .07), .2, .14)                     # front sill
beam((-W - .2, FRONT - .05, F1), (W + .2, FRONT - .05, F1), .26, .22)                     # floor beam
for k in range(11):                                                                     # joist ends carrying the jetty
    x = -W + .1 + k * (2 * W - .2) / 10
    beam((x, FRONT + .2, F1 + .15), (x, FRONT - JET - .14, F1 + .15), .16, .18, warp=.004)
beam((-W - .16, FRONT - JET - .02, F1 + .3), (W + .16, FRONT - JET - .02, F1 + .3), .2, .16)  # jetty sill
for x in (-W + .05, -1.2, 1.2, W - .05):                                                 # curved jetty brackets
    pts = [(x, FRONT + .05, F1 - .85), (x, FRONT - .12, F1 - .5), (x, FRONT - .26, F1 - .2), (x, FRONT - JET + .02, F1 + .05)]
    for a, b in zip(pts, pts[1:]): beam(a, b, .13, .14, warp=.003)
beam((-W - .16, FRONT - JET - .02, TOP - .06), (W + .16, FRONT - JET - .02, TOP - .06), .2, .18)  # tie beam at eave

# door: stone voussoirs and jambs, planked leaf with iron straps
for sx in (-1, 1):
    z = DB
    while z < SPR - .05:
        h = min(R.uniform(.26, .36), SPR - z)
        stone((sx * (DW / 2 + .13), FRONT - .04, z + h / 2), (.24 + (.06 if int(z * 10) % 2 else 0), .34, h - .015), lump=.008)
        z += h
    for k in range(5):  # arch stones
        a0 = k / 5 * radians(60); a1 = (k + 1) / 5 * radians(60); am = (a0 + a1) / 2
        cxp = -sx * DW / 2; rr = DW + .13
        px = cxp + sx * rr * cos(am); pz = SPR + rr * sin(am)
        stone((px, FRONT - .04, pz), (.27, .34, rr * (a1 - a0) * .96), rot=(0, -sx * (pi / 2 - am) * -1 * -1 if False else (sx * (am - pi / 2)) * -1, 0), lump=.008)
stone((0, FRONT - .04, APEX + .2), (.24, .36, .3), lump=.008)  # keystone
n = 6
for i in range(n):
    x0 = -DW / 2 + i * DW / n; xm = x0 + DW / n / 2
    top = arch_z(xm) - .02
    box('wood_door', (xm, FRONT + .06, (DB + top) / 2), (DW / n - .008, .06, top - DB), bev=.006, warp=.003, cuts=4, tint=(R.uniform(.8, 1.1),) * 3)
for z in (DB + .35, DB + 1.1):
    box('iron', (0, FRONT + .025, z), (DW - .04, .015, .06), bev=.004)
    for x in (-.45, -.2, .05, .3): box('iron', (x, FRONT + .015, z), (.025, .02, .025), bev=.006)
box('iron', (.38, FRONT + .01, DB + .85), (.05, .04, .2), bev=.01)

# windows: timber frame, mullions, shutters, warm glass, sill with snow
def window(cx, z0, z1, hw, face, pos):
    out = -1 if pos < 0 else 1
    if face == 'x':
        P = lambda u, d, z: (cx + u, pos + out * d, z); S = lambda a, b, c: (a, b, c)
    else:
        P = lambda u, d, z: (pos + out * d, cx + u, z); S = lambda a, b, c: (b, a, c)
    box('glow', P(0, -.06, (z0 + z1) / 2), S(2 * hw, .02, z1 - z0), bev=0)
    for u in (-hw - .05, hw + .05): box('wood_dark', P(u, .02, (z0 + z1) / 2), S(.1, .12, z1 - z0 + .2), bev=.01, warp=.003, cuts=2)
    box('wood_dark', P(0, .03, z1 + .07), S(2 * hw + .32, .14, .13), bev=.012, warp=.004, cuts=3)
    box('wood_dark', P(0, .05, z0 - .05), S(2 * hw + .36, .2, .08), bev=.01, cuts=3)
    box('snow', P(0, .07, z0 + .0), S(2 * hw + .3, .18, .05), bev=.02)
    box('iron', P(0, -.04, (z0 + z1) / 2), S(.02, .02, z1 - z0), bev=0)
    box('iron', P(0, -.04, (z0 + z1) / 2), S(2 * hw, .02, .02), bev=0)
    for s in (-1, 1):  # shutters, opened out
        box('wood_v', P(s * (hw + .1 + hw * .5), .05, (z0 + z1) / 2), S(hw * .95, .035, z1 - z0 + .05), bev=.006, warp=.004, cuts=2,
            tint=(R.uniform(.7, 1.0),) * 3)
window(-1.85, 1.3, 2.25, .38, 'x', FY); window(1.85, 1.3, 2.25, .38, 'x', FY)
window(-1.52, 3.8, 4.75, .36, 'x', UY); window(1.52, 3.8, 4.75, .36, 'x', UY); window(0, 6.7, 7.6, .33, 'x', UY)
for sx in (-1, 1):
    window(-.8, 1.3, 2.2, .38, 'y', sx * W); window(1.6, 1.3, 2.2, .38, 'y', sx * W); window(0, 3.9, 4.8, .38, 'y', sx * (W + .06))

# ---------------- roof: deck, individual shingles, bargeboards with beasts, snow ----------------
EAVE = .62; OVF = .75   # eave overhang (x) and gable overhang (y, front)
def roof_frame(sx):
    down = Vector((sx * cos(PITCH), 0, -sin(PITCH)))
    ridge = Vector((0, 0, RIDGE + .18))
    return ridge, down
for sx in (-1, 1):
    ridge, down = roof_frame(sx)
    L = (W + EAVE) / cos(PITCH)
    nrm = Vector((sx * sin(PITCH), 0, cos(PITCH)))
    y0, y1 = FRONT - JET - OVF, D + .5
    # deck boards
    M = frame(ridge + down * (L / 2) - nrm * .07, Vector((0, 1, 0)), down)
    box('wood_dark', None, (y1 - y0, L, .1), Matrix.Translation(Vector((0, (y0 + y1) / 2, 0))) @ M, bev=.01)
    # shingles: courses from eave up, staggered, each slightly turned
    row = .17; nrow = int(L / row)
    for j in range(nrow):
        dist = L - j * row - .02            # distance from ridge to this course's lower edge
        y = y0 + (R.uniform(0, .12) if j % 2 else .06)
        while y < y1 - .02:
            w = min(R.uniform(.16, .28), y1 - y)
            base = ridge + down * dist + Vector((0, y + w / 2, 0))
            ln = .42
            Mx = frame(base - down * (ln / 2) + nrm * (.01 + .012 * (j % 2)), Vector((0, 1, 0)), down)
            Mx = Mx @ Euler((R.uniform(-.03, .03), R.uniform(-.02, .02), R.uniform(-.05, .05))).to_matrix().to_4x4()
            tn = R.uniform(.72, 1.15)
            box('shingle', None, (w - .012, ln, .028), Mx, bev=.008, seg=2, tint=(tn, tn * R.uniform(.97, 1.02), tn * R.uniform(.96, 1.06)))
            y += w
    # eave fascia
    eave = ridge + down * L
    beam(eave + Vector((0, y0, -.05)), eave + Vector((0, y1, -.05)), .22, .07)
# ridge boards
beam((0, FRONT - JET - OVF, RIDGE + .32), (0, D + .5, RIDGE + .32), .2, .16, warp=.004)

# carved bargeboards that cross at the apex and end in beast heads
def barge(sx):
    ridge, down = roof_frame(sx)
    L = (W + EAVE) / cos(PITCH)
    y = FRONT - JET - OVF - .02
    a = ridge + down * (L + .05) + Vector((0, y, .04)); b = ridge + Vector((0, y, .05)) - down * .75
    beam(a, b, .36, .09, m='wood_dark', bev=.015, warp=.008)
    dirv = (b - a).normalized(); nn = Vector((sx * sin(PITCH), 0, cos(PITCH)))
    for k in range(int((b - a).length / .26)):  # notched lower edge
        p = a + dirv * (.2 + k * .26) - nn * .2
        box('wood_dark', None, (.1, .08, .1), frame(p + Vector((0, -.005, 0)), dirv, Vector((0, 1, 0))) @ Euler((0, 0, pi / 4)).to_matrix().to_4x4(), bev=.01)
    # beast head: curling neck past the apex, then a long snout
    tip = b; neck = [tip, tip + Vector((-sx * .18, 0, .22)), tip + Vector((-sx * .42, 0, .3)), tip + Vector((-sx * .62, 0, .22))]
    for p0, p1 in zip(neck, neck[1:]): beam(p0, p1, .26, .13, bev=.03, warp=.004)
    h = neck[-1]
    box('wood_dark', None, (.55, .16, .22), frame(h + Vector((-sx * .18, 0, -.03)), Vector((-sx, 0, -.25)), Vector((0, 1, 0))), bev=.03, seg=2)
    box('wood_dark', None, (.3, .09, .07), frame(h + Vector((-sx * .18, 0, -.15)), Vector((-sx, 0, -.6)), Vector((0, 1, 0))), bev=.02)   # jaw
    for s2 in (-1, 1):
        box('wood_dark', None, (.05, .04, .26), frame(h + Vector((sx * .02, s2 * .05, .14)), Vector((-sx * .3, s2 * .3, 1)), Vector((0, 1, 0))), bev=.012)  # ears
barge(-1); barge(1)

# snow on the roof: a lumpy sheet that thins and breaks up, heaviest low and along the eaves
def roof_snow(sx):
    bm = bag('snow'); ridge, down = roof_frame(sx); L = (W + EAVE) / cos(PITCH)
    nrm = Vector((sx * sin(PITCH), 0, cos(PITCH)))
    y0, y1 = FRONT - JET - OVF + .05, D + .45
    nu, nv = 44, 70; grid = {}
    sd = Vector((R.uniform(0, 50), R.uniform(0, 50), 0))
    for i in range(nu + 1):
        for j in range(nv + 1):
            u = .25 + (L - .25) * i / nu; y = y0 + (y1 - y0) * j / nv
            q = Vector((u * 1.2, y * 1.2, 0)) + sd
            cover = noise.noise(q * .7) * .45 + noise.noise(q * 2.5) * .18 + (u / L) * .7 - .12
            th = max(0.0, min(.16, cover * .22)) + noise.noise(q * 6) * .01
            grid[i, j] = (ridge + down * u + Vector((0, y, 0)) + nrm * (.075 + max(th, 0)), cover)
    lay = bm.loops.layers.color['Col']; vs = {}
    for (i, j), (p, cov) in grid.items(): vs[i, j] = bm.verts.new(p)
    for i in range(nu):
        for j in range(nv):
            c = [grid[i, j][1], grid[i + 1, j][1], grid[i + 1, j + 1][1], grid[i, j + 1][1]]
            if min(c) > .02:
                f = bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
                if sx < 0: f.normal_flip()
                for l in f.loops: l[lay] = (1, 1, 1, 1)
roof_snow(-1); roof_snow(1)
# snow lumps on ledges and the step
for p, s in [((0, FRONT - JET - .02, F1 + .42), (6.4, .3, .07)), ((0, FRONT - .75, .2), (1.3, .38, .05))]:
    box('snow', p, s, bev=.03, seg=2)

# lantern on a bracket by the door, and a chimney
beam((.95, FRONT - .02, 2.55), (.95, FRONT - .45, 2.55), .05, .05, m='iron', bev=.008)
box('iron', (.95, FRONT - .45, 2.3), (.18, .18, .03), bev=.008); box('iron', (.95, FRONT - .45, 2.06), (.2, .2, .03), bev=.008)
box('glow', (.95, FRONT - .45, 2.18), (.13, .13, .2), bev=.01)
for sx2 in (-1, 1):
    for sy2 in (-1, 1): box('iron', (.95 + sx2 * .08, FRONT - .45 + sy2 * .08, 2.18), (.015, .015, .24), bev=0)
cz = RIDGE - 1.4
for k in range(9):
    z = cz - 2.0 + k * .4
    for (dx, dy, sx_, sy_) in ((0, -.32, .9, .26), (0, .32, .9, .26), (-.32, 0, .26, .4), (.32, 0, .26, .4)):
        stone((1.2 + dx, 1.9 + dy, z), (sx_ + R.uniform(-.04, .04), sy_, .38), lump=.01)
box('snow', (1.2, 1.9, cz + 1.66), (.98, .98, .08), bev=.04, seg=2)

# ground: snowy, with a trodden path and a few half-buried stones
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=40, location=(0, -6, 0))
g = bpy.context.object
for v in g.data.vertices:
    q = Vector((v.co.x * .35, v.co.y * .35, 0))
    path = math.exp(-((v.co.x) ** 2) / 1.2) * (1 if v.co.y + 6 < -3.5 else 0)
    v.co.z = noise.noise(q) * .12 + noise.noise(q * 4) * .03 - path * .06
g.name = 'Ground'
for k in range(30):
    x, y = R.uniform(-10, 10), R.uniform(-14, -5)
    if abs(x) < 3.5 and y > -5.5: continue
    stone((x, y, -.06), (R.uniform(.3, .9), R.uniform(.3, .8), R.uniform(.2, .45)), rot=(0, 0, R.uniform(0, 3)), lump=.03, round_=.08, res=.15)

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
MATS = {
    'stone': ms_mat('M_Stone_Megascans', 'te0kfe0g', .9),
    'wood_v': mat('M_Wood_Dark_V', (.075, .055, .042), .72, grain=(6, 6, .25), bump=.35, scale=4),
    'wood_dark': mat('M_Wood_Dark', (.07, .052, .04), .7, grain=(1.2, 1.2, 1.2), bump=.3, scale=5),
    'wood_door': mat('M_Wood_Door', (.12, .07, .04), .65, grain=(6, 6, .25), bump=.3, scale=4),
    'shingle': mat('M_Shingle', (.055, .062, .075), .62, bump=.35, scale=9),
    'snow': ms_mat('M_Snow_Megascans', 'uekmbi2dy', 2.0, sss=.1),
    'iron': mat('M_Iron', (.04, .04, .045), .5, metal=.8, bump=.2),
    'glow': mat('M_Glow', (.9, .55, .25), .4, emit=(1.0, .55, .22)),
}
for name, bm in BAGS.items():
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(MATS[name])
    for p in me.polygons: p.use_smooth = True
    try:
        o.modifiers.new('ws', 'WEIGHTED_NORMAL')
    except Exception: pass
    if name == 'snow':
        s = o.modifiers.new('sol', 'SOLIDIFY'); s.thickness = .05; s.offset = -1
        sb = o.modifiers.new('sub', 'SUBSURF'); sb.levels = 2; sb.render_levels = 2
ca = g.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
for d in ca.data: d.color = (1, 1, 1, 1)
g.data.materials.append(MATS['snow'])
for p in g.data.polygons: p.use_smooth = True

# ---------------- light and camera ----------------
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (.42, .5, .62, 1); bg.inputs['Strength'].default_value = .55; sc.world = w
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 1.6; sun.angle = radians(12); sun.color = (.82, .88, 1.0)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (radians(52), radians(10), radians(-150))
for p, e in (((.0, FRONT - 1.2, 1.6), 60), ((.95, FRONT - .9, 2.3), 25)):
    l = bpy.data.lights.new('warm', 'POINT'); l.energy = e; l.color = (1, .6, .3); l.shadow_soft_size = .3
    lo = bpy.data.objects.new('warm', l); sc.collection.objects.link(lo); lo.location = p
cam = bpy.data.cameras.new('c'); cam.lens = 26; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
co.location = (-9.0, -16.5, 2.2)
d = Vector((0.3, 0, 6.2)) - co.location; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 1200
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('tris', sum(len(o.data.polygons) for o in sc.objects if o.type == 'MESH'))
