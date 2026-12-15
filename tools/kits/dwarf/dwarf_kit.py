"""Dwarf ("shipwright stone") modular kit for TenebrisUE.

Run:  blender -b -P dwarf_kit.py -- <fbx dir> <render dir> [--no-render]
  or: python dwarf_kit.py <fbx dir> <render dir>      (with `pip install bpy`)

Units: 1 Blender unit = 1 Unreal unit (cm). Pivot is on the ground, centred on the piece.
Grid: walls/towers 400 wide, stack every 400. House storeys are 300 (Small folk: lower ceilings).
Material slots (names carry over to Unreal): 0 M_Dwarf_Stone (walls, CPD 0-2), 1 M_Dwarf_Timber (CPD 6-8),
2 M_Dwarf_Roof (CPD 3-5), 3 M_Dwarf_Iron (untinted), 4 M_Dwarf_Brass (untinted).
"""
import bpy, bmesh, math, random, sys, os, json
from math import sin, cos, pi, sqrt
from mathutils import Matrix, Euler, Vector, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
args = [a for a in argv if not a.startswith('--')]
FBX_DIR = args[0] if args else 'out/fbx'
REN_DIR = args[1] if len(args) > 1 else 'out/render'
NO_RENDER = '--no-render' in argv
os.makedirs(FBX_DIR, exist_ok=True); os.makedirs(REN_DIR, exist_ok=True)

STONE, TIMBER, ROOF, IRON, BRASS, TURF, PLASTER, SLATE = range(8)
MATS = ['M_Dwarf_Stone', 'M_Dwarf_Timber', 'M_Dwarf_Roof', 'M_Dwarf_Iron', 'M_Dwarf_Brass', 'M_Dwarf_Turf', 'M_Dwarf_Plaster', 'M_Dwarf_Slate']
PIECES = []   # (name, bmesh)


class P:
    def __init__(s, name):
        s.name = name; s.bm = bmesh.new(); s.r = random.Random(name)


DETAIL_RES = 30.0   # cm between slices on the visible faces of a worked stone


def worked(p, cx, cy, cz, sx, sy, sz, m, rot, bev, dax):
    """A hand-worked solid, same approach as the human kit's block(): sliced, rounded
    edges, lumpy faces and chipped corners. The face normal to `dax` is left coarse (hidden/side)."""
    r = p.r; size = (sx, sy, sz)
    stone = m == STONE
    lump, chips, wonky = {STONE: (0.9, 2.2, 0.55), TIMBER: (0.45, 0.7, 0.2), TURF: (2.0, 3.5, 1.2), PLASTER: (1.3, 1.4, 0.5)}[m]
    t = bmesh.new()
    bmesh.ops.create_cube(t, size=1.0)
    bmesh.ops.scale(t, vec=size, verts=t.verts)
    for v in t.verts: v.co += Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * wonky
    rad = min(bev, min(size) * 0.45)
    if dax is None: dax = min(range(3), key=lambda i: size[i])
    for axis in range(3):
        h = size[axis] / 2
        cuts = [-h + rad, h - rad, -h + rad * 0.4, h - rad * 0.4]
        if axis != dax:
            n = int(size[axis] / DETAIL_RES)
            cuts += [-h + size[axis] * i / (n + 1) for i in range(1, n + 1)]
        nrm = Vector([1 if i == axis else 0 for i in range(3)])
        for c in sorted(set(round(c, 3) for c in cuts)):
            bmesh.ops.bisect_plane(t, geom=t.verts[:] + t.edges[:] + t.faces[:], plane_co=nrm * c, plane_no=nrm)
    half = Vector(size) / 2
    seed = Vector((r.uniform(0, 99), r.uniform(0, 99), r.uniform(0, 99)))
    t.normal_update()
    moves = []
    for v in t.verts:
        q = v.co.copy()
        inner = Vector([max(-half[i] + rad, min(half[i] - rad, q[i])) for i in range(3)])
        d = q - inner
        edge = sum(1 for i in range(3) if abs(q[i]) > half[i] - rad * 1.1)
        if d.length > rad: q = inner + d.normalized() * rad
        nn = d.normalized() if d.length > 1e-5 else v.normal.copy()
        wave = noise.noise(q * 0.09 + seed) + 0.45 * noise.noise(q * 0.3 + seed)
        chip = max(0.0, noise.noise(q * 0.2 + seed * 3) - 0.2) * chips if edge >= 2 else 0.0
        moves.append((v, q + nn * (wave * lump - chip)))
    for v, q in moves: v.co = q
    M = Matrix.Translation((cx, cy, cz))
    if rot: M = M @ Euler(rot).to_matrix().to_4x4()
    t.transform(M)
    bm = p.bm
    lay = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
    tint = r.uniform(0.72, 1.0) if stone else r.uniform(0.8, 1.0)
    vm = {v: bm.verts.new(v.co) for v in t.verts}
    for f in t.faces:
        nf = bm.faces.new([vm[v] for v in f.verts]); nf.material_index = m
        for l in nf.loops: l[lay] = (tint, tint, tint, 1.0)
    t.free()


def bx(p, cx, cy, cz, sx, sy, sz, m, rot=None, bev=1.0, dax=None):
    if m in (STONE, TIMBER, TURF, PLASTER) and bev >= 0.8 and max(sx, sy, sz) >= 18 and min(sx, sy, sz) >= 6:
        return worked(p, cx, cy, cz, sx, sy, sz, m, rot, max(bev, 1.4 if m == TIMBER else (1.6 if m == PLASTER else 2.2)), dax)
    bm = p.bm
    verts = bmesh.ops.create_cube(bm, size=1.0)['verts']
    mat = Matrix.Translation((cx, cy, cz))
    if rot: mat = mat @ Euler(rot).to_matrix().to_4x4()
    mat = mat @ Matrix.Diagonal((sx, sy, sz, 1))
    bmesh.ops.transform(bm, matrix=mat, verts=verts)
    edges = list({e for v in verts for e in v.link_edges})
    for f in {f for v in verts for f in v.link_faces}: f.material_index = m
    b = min(bev, min(sx, sy, sz) * 0.3)
    allf = {f for v in verts for f in v.link_faces}
    if b > 0.3:
        res = bmesh.ops.bevel(bm, geom=edges, offset=b, segments=1, affect='EDGES')
        for f in res['faces']: f.material_index = m
        allf = {f for f in allf if f.is_valid} | set(res['faces'])
    lay = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
    t = p.r.uniform(0.72, 1.0) if m == STONE else p.r.uniform(0.8, 1.0)
    for f in allf:
        for l in f.loops: l[lay] = (t, t, t, 1.0)


def bb(p, x0, x1, y0, y1, z0, z1, m, bev=1.0):
    bx(p, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0, m, bev=bev)


def prism(p, pts, x0, x1, m):
    """Extrude a convex polygon given as (y,z) points along X."""
    bm = p.bm
    a = [bm.verts.new((x0, y, z)) for y, z in pts]
    b = [bm.verts.new((x1, y, z)) for y, z in pts]
    n = len(pts)
    fs = [bm.faces.new(a[::-1]), bm.faces.new(b)]
    for i in range(n):
        j = (i + 1) % n
        fs.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    for f in fs: f.material_index = m


def lathe(p, cx, cy, z0, prof, seg, m, cap=True):
    bm = p.bm; rings = []
    for r, z in prof:
        rings.append([bm.verts.new((cx + r * cos(2 * pi * k / seg), cy + r * sin(2 * pi * k / seg), z0 + z)) for k in range(seg)])
    fs = []
    for i in range(len(rings) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            fs.append(bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k])))
    if cap:
        fs.append(bm.faces.new(rings[0][::-1])); fs.append(bm.faces.new(rings[-1]))
    for f in fs: f.material_index = m


def torus(p, cx, cy, cz, R, r, m, seg=24, tube=8):
    prof = []
    bm = p.bm
    ring_c = [(R + r * cos(2 * pi * t / tube), r * sin(2 * pi * t / tube)) for t in range(tube)]
    rings = [[bm.verts.new((cx + (R + r * cos(2 * pi * t / tube)) * cos(2 * pi * k / seg), cy + (R + r * cos(2 * pi * t / tube)) * sin(2 * pi * k / seg), cz + r * sin(2 * pi * t / tube))) for t in range(tube)] for k in range(seg)]
    for k in range(seg):
        k2 = (k + 1) % seg
        for t in range(tube):
            t2 = (t + 1) % tube
            f = bm.faces.new((rings[k][t], rings[k2][t], rings[k2][t2], rings[k][t2])); f.material_index = m


# ---------- masonry ----------
def subtract(lo, hi, cuts):
    segs = [(lo, hi)]
    for a, b in cuts:
        out = []
        for s0, s1 in segs:
            if b <= s0 or a >= s1: out.append((s0, s1)); continue
            if a > s0: out.append((s0, a))
            if b < s1: out.append((b, s1))
        segs = out
    return [s for s in segs if s[1] - s[0] > 0.5]


def at(axis, u, w): return (u, w) if axis == 'x' else (w, u)


def masonry(p, u0, u1, z0, z1, w0, w1, axis='x', holes=None, course=46, m=STONE, rough=4.5, avg=95, keep_ends=True, bevr=(2.6, 4.6)):
    """Running-bond stone courses along axis. holes(zmid)->[(a,b)] along u. Blocks fit exactly between u0 and u1."""
    r = p.r
    n = max(1, round((z1 - z0) / course))
    hs = [r.uniform(0.7, 1.35) for _ in range(n)]; tot = sum(hs); zc = z0; zlist = []
    for h in hs:
        zlist.append((zc, zc + (z1 - z0) * h / tot)); zc += (z1 - z0) * h / tot
    for i in range(n):
        za, zb = zlist[i]
        zm = (za + zb) / 2
        cuts = holes(zm) if holes else []
        for s0, s1 in subtract(u0, u1, cuts):
            L = s1 - s0
            k = max(1, round(L / avg))
            ws = [r.uniform(0.45, 1.6) for _ in range(k)]; t = sum(ws); ws = [w * L / t for w in ws]
            u = s0
            for w in ws:
                f = r.uniform(0, rough); bk = r.uniform(0, rough)
                cx, cy = at(axis, u + w / 2, (w0 + w1) / 2 + (bk - f) / 2)
                sx, sy = (w, (w1 - w0) + f + bk) if axis == 'x' else ((w1 - w0) + f + bk, w)
                skew = r.uniform(-0.012, 0.012)
                rot = (0, skew, 0) if axis == 'x' else (skew, 0, 0)
                bx(p, cx, cy, (za + zb) / 2, sx, sy, zb - za, m, rot=rot, bev=r.uniform(*bevr), dax=(1 if axis == 'x' else 0))
                if r.random() < 0.10:   # a chipped or tall-set stone sits proud
                    pass
                u += w
        # recessed core so no light leaks through the joints
        for s0, s1 in subtract(u0, u1, cuts):
            cx, cy = at(axis, (s0 + s1) / 2, (w0 + w1) / 2)
            sx, sy = (s1 - s0, (w1 - w0) - 6) if axis == 'x' else ((w1 - w0) - 6, s1 - s0)
            bx(p, cx, cy, zm, sx, sy, zb - za - 1, m, bev=0)


def rect_holes(rects):
    return lambda zm: [(a, b) for a, b, c, d in rects if c < zm < d]


def arch_hole(cx, hw, spring):
    def f(zm):
        if zm < spring: return [(cx - hw, cx + hw)]
        d = zm - spring
        if d >= hw: return []
        h = sqrt(hw * hw - d * d); return [(cx - h, cx + h)]
    return f


def voussoirs(p, cx, spring, R, w0, w1, n=11, depth=26, m=STONE):
    """Arch ring of wedge blocks (axis x walls). Sits over a hole made by arch_hole."""
    for i in range(n):
        a = pi * (i + 0.5) / n
        rad = R + depth / 2
        px, pz = cx + rad * cos(a), spring + rad * sin(a)
        arc = pi * R / n * 1.10
        bx(p, px, (w0 + w1) / 2, pz, depth, (w1 - w0) + 6, arc, m, rot=(0, -(pi / 2 - a) * -1 + 0, 0) if False else (0, (a - pi / 2) * -1 + pi / 2 * 0, 0), bev=1.5)


def planks(p, u0, u1, z0, z1, w0, w1, rects=(), m=TIMBER, board=24):
    """Vertical tarred boards along X, framed. rects (a,b,c,d) are openings."""
    r = p.r
    n = max(1, round((u1 - u0) / board)); bw = (u1 - u0) / n
    for i in range(n):
        a, b = u0 + i * bw, u0 + (i + 1) * bw
        zs = [(z0, z1)]
        for ra, rb, rc, rd in rects:
            if ra < (a + b) / 2 < rb: zs = subtract_z(zs, rc, rd)
        for za, zb in zs:
            segs = [(za, zb)]
            if zb - za > 150 and r.random() < 0.5:   # butt joint
                cut = r.uniform(za + 70, zb - 70); segs = [(za, cut - 0.6), (cut + 0.6, zb)]
            for sa, sb in segs:
                d = r.uniform(0, 2.6)
                bx(p, (a + b) / 2, (w0 + w1) / 2 - d / 2, (sa + sb) / 2, bw - 0.8, (w1 - w0) + d, sb - sa, m,
                   rot=(r.uniform(-0.012, 0.012), 0, r.uniform(-0.004, 0.004)), bev=1.8, dax=1)


def subtract_z(zs, c, d):
    out = []
    for a, b in zs:
        if d <= a or c >= b: out.append((a, b)); continue
        if c > a: out.append((a, c))
        if d < b: out.append((d, b))
    return out


def opening_frame(p, x0, x1, z0, z1, w0, w1, m=TIMBER, t=9, sill=True):
    bb(p, x0 - t, x0, w0 - 3, w1 + 3, z0, z1 + t, m)
    bb(p, x1, x1 + t, w0 - 3, w1 + 3, z0, z1 + t, m)
    bb(p, x0 - t, x1 + t, w0 - 4, w1 + 4, z1, z1 + t, m)
    if sill: bb(p, x0 - t - 4, x1 + t + 4, w0 - 7, w1 + 4, z0 - 7, z0, STONE, bev=1.5)


def iron_band(p, x0, x1, z, w0, w1, h=7):
    bb(p, x0, x1, w0 - 1.5, w1 + 1.5, z, z + h, IRON, bev=0.6)
    for x in [x0 + 10 + k * 40 for k in range(int((x1 - x0 - 10) // 40))]:
        bx(p, x, w0 - 2.5, z + h / 2, 5, 3, 5, IRON, bev=0.5)


def battened(p, u0, u1, z0, w0, w1, axis='x'):
    pass


def hull_z(y, hw, R_k=1.12, H=None):
    """Ogive ('upturned hull') height at y, zero at +-hw, pointed ridge."""
    R = R_k * hw; c = R - hw
    return sqrt(max(R * R - (abs(y) + c) ** 2, 0)) if False else sqrt(max(R * R - (abs(y) - hw + R) ** 2, 0)) - 0.0


def hull_curve(hw, rise_scale=1.0, n=14, k=1.15):
    """list of (y,z) for y from -hw..hw. z=0 at edges."""
    R = k * hw; c = R - hw
    z0 = sqrt(R * R - c * c)  # not used
    pts = []
    for i in range(n + 1):
        y = -hw + 2 * hw * i / n
        z = (sqrt(max(R * R - (abs(y) + (R - hw) - 0) ** 2, 0)))
        pts.append((y, z))
    # re-map so edge z=0: subtract value at edge
    e = pts[0][1]
    return [(y, (z - e) * rise_scale) for y, z in pts]


def tiles(p, fz, x0, x1, y0, y1, nx, ny, thick=7, m=ROOF):
    """Roof skin of individual lapped copper tiles over the surface z=fz(x,y)."""
    r = p.r; bm = p.bm
    ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]; cw = (x1 - x0) / nx
    for j in range(ny):
        off = (j % 2) * cw / 2
        xs = sorted(set([x0] + [min(x1, max(x0, x0 - off + cw * k)) for k in range(nx + 2)] + [x1]))
        for i in range(len(xs) - 1):
            if xs[i + 1] - xs[i] < 1: continue
            c = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
            zs = [fz(x, y) for x, y in c]
            if max(zs) <= 0.01: continue
            jz = r.uniform(-1.0, 1.6)
            top = [bm.verts.new((x, y, max(z, 0) + jz)) for (x, y), z in zip(c, zs)]
            bot = [bm.verts.new((x, y, max(z, 0) + jz - thick)) for (x, y), z in zip(c, zs)]
            fs = [bm.faces.new(top), bm.faces.new(bot[::-1])]
            for k in range(4): fs.append(bm.faces.new((top[k], top[(k + 1) % 4], bot[(k + 1) % 4], bot[k])))
            lay = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
            tint = r.uniform(0.9, 1.0)
            for f in fs:
                f.material_index = m
                for l in f.loops: l[lay] = (tint, tint, tint, 1.0)


HULL_HW = 270; HULL_RISE = 190


def hull_z(y, hw=HULL_HW, rise=HULL_RISE, k=1.15):
    R = k * hw; z0 = sqrt(R * R - (R - hw) ** 2)
    return rise / z0 * sqrt(max(R * R - (abs(y) + R - hw) ** 2, 0))


# ---------- piece builders ----------
T = 80          # city-wall thickness
PL = 40         # plinth height
def plinth(p, u0, u1, w0, w1, axis='x', holes=None):
    masonry(p, u0, u1, 0, PL, w0 - 8, w1 + 8, axis, holes, course=40, rough=1.5)


def wall_straight(name, holes=None, extra=None, h=400, t=T):
    p = P(name); H = holes
    plinth(p, -200, 200, -t / 2, t / 2, holes=(lambda zm: H(zm) if H else []))
    masonry(p, -200, 200, PL, h, -t / 2, t / 2, holes=H)
    if extra: extra(p)
    PIECES.append((name, p.bm))


def make_walls():
    wall_straight('SM_Dwarf_Wall_Straight')
    # door: 130 wide, 230 tall, timber frame + planked door
    d = rect_holes([(-65, 65, 0, 230)])
    def door(p):
        opening_frame(p, -65, 65, 0, 230, -T / 2, T / 2, sill=False)
        planks(p, -65, 65, 0, 230, -6, 6, m=TIMBER, board=22)
        iron_band(p, -65, 65, 60, -6, 6); iron_band(p, -65, 65, 160, -6, 6)
        bx(p, 45, -9, 115, 8, 5, 8, BRASS)
    wall_straight('SM_Dwarf_Wall_Door', d, door)
    wh = rect_holes([(-45, 45, 140, 260)])
    def win(p):
        opening_frame(p, -45, 45, 140, 260, -T / 2, T / 2)
        for x in (-45, 0, 45): bb(p, x - 2, x + 2, -2, 2, 140, 260, IRON, bev=0.4)
        bb(p, -45, 45, -2, 2, 195, 199, IRON, bev=0.4)
    wall_straight('SM_Dwarf_Wall_Window', wh, win)
    # arched gate wall: opening 240 wide, springs at 220 -> top 340
    ah = arch_hole(0, 120, 220)
    def arch(p):
        voussoirs(p, 0, 220, 120, -T / 2, T / 2, n=11, depth=30)
    wall_straight('SM_Dwarf_Wall_Gate', ah, arch)
    # arrow loop wall: narrow splayed slit
    sh = rect_holes([(-9, 9, 160, 300)])
    def slit(p):
        bb(p, -9, 9, -T / 2 - 1, T / 2 + 1, 150, 160, STONE); bb(p, -9, 9, -T / 2 - 1, T / 2 + 1, 300, 310, STONE)
    wall_straight('SM_Dwarf_Wall_Slit', sh, slit)
    # corner: post at origin, arms run +X and +Y to 200
    p = P('SM_Dwarf_Wall_Corner')
    plinth(p, -T / 2, 200, -T / 2, T / 2); plinth(p, T / 2, 200, -T / 2, T / 2, axis='y')
    masonry(p, -T / 2, 200, PL, 400, -T / 2, T / 2)
    masonry(p, T / 2, 200, PL, 400, -T / 2, T / 2, axis='y')
    for i in range(8):  # alternating long/short quoins
        z = PL + i * 45; L = 70 if i % 2 else 52
        bb(p, -T / 2 - 4, -T / 2 - 4 + L, -T / 2 - 4, T / 2 + 4, z, z + 44, STONE, bev=2)
        bb(p, -T / 2 - 4, T / 2 + 4, -T / 2 - 4 + (52 if i % 2 else 70) , -T / 2 - 4 + (52 if i % 2 else 70) + 0.01, z, z + 0.01, STONE, bev=0) if False else None
    PIECES.append((p.name, p.bm))
    # pier / buttress post for ends and junctions
    p = P('SM_Dwarf_Wall_Pier')
    masonry(p, -70, 70, 0, 380, -70, 70, course=42, avg=70)
    bb(p, -80, 80, -80, 80, 380, 400, STONE, bev=3)
    PIECES.append((p.name, p.bm))
    # sloped buttress against a wall (front, -y)
    p = P('SM_Dwarf_Wall_Buttress')
    for i in range(8):
        z0 = i * 50; d = 120 - i * 11
        bb(p, -50, 50, -T / 2 - d, -T / 2 + 2, z0, z0 + 50, STONE, bev=2.5)
    masonry(p, -200, 200, 0, 400, -T / 2, T / 2)
    PIECES.append((p.name, p.bm))
    # parapet (merlons) on top of a wall: place at z=400
    p = P('SM_Dwarf_Wall_Parapet'); tw = 60
    masonry(p, -200, 200, 0, 60, -tw / 2, tw / 2, course=30)
    gap = 130 / 4; mw = 90; x = -200 + gap
    for i in range(3):
        masonry(p, x, x + mw, 60, 135, -tw / 2, tw / 2, course=38, avg=45)
        x += mw + gap
    bb(p, -200, 200, -tw / 2 - 4, tw / 2 + 4, 56, 62, STONE, bev=1.5)
    PIECES.append((p.name, p.bm))
    # wall walk: place at z=300 behind (inside, +y) the wall
    p = P('SM_Dwarf_Wall_Walk')
    bb(p, -200, 200, T / 2, T / 2 + 170, 70, 100, STONE, bev=2)
    for i in range(4):
        cx = -150 + i * 100
        for k in range(3):
            bb(p, cx - 24, cx + 24, T / 2 + 2, T / 2 + 48 + k * 40, 70 - (k + 1) * 23, 70 - k * 23, STONE, bev=2)
    for z in (88, 98): pass
    PIECES.append((p.name, p.bm))


def tower_ring(p, x0, x1, y0, y1, z0, z1, t, holes_front=None, holes_back=None, holes_side=None, course=46):
    # front/back faces run along X; side faces run along Y between them
    masonry(p, x0, x1, z0, z1, y0, y0 + t, 'x', holes_front, course)
    masonry(p, x0, x1, z0, z1, y1 - t, y1, 'x', holes_back, course)
    masonry(p, y0 + t, y1 - t, z0, z1, x0, x0 + t, 'y', holes_side, course)
    masonry(p, y0 + t, y1 - t, z0, z1, x1 - t, x1, 'y', holes_side, course)


def make_towers():
    S = 200; t = 70
    def tower(name, front=None, side=None, back=None, base=False, extra=None):
        p = P(name)
        z0 = 0
        if base:
            tower_ring(p, -S - 10, S + 10, -S - 10, S + 10, 0, 60, t + 10, course=30)
            z0 = 60
        # batter: base towers are 400 square at the top, widening 10 at ground
        h = 400
        tower_ring(p, -S, S, -S, S, z0, h, t, front, back, side)
        for sx in (-1, 1):
            for sy in (-1, 1):  # corner quoins
                for i in range(int((h - z0) // 50)):
                    L = 62 if i % 2 else 46
                    cx = sx * (S - L / 2 + 3); cy = sy * (S - (46 if i % 2 else 62) / 2 + 3)
                    bx(p, cx, sy * (S - 22 + 3), z0 + 25 + i * 50, L, 46, 46, STONE, bev=2.0) if False else None
        if extra: extra(p)
        PIECES.append((name, p.bm))
    tower('SM_Dwarf_Tower_Base', base=True)
    door = rect_holes([(-60, 60, 0, 220)])
    def d(p):
        opening_frame(p, -60, 60, 60, 220, -S, -S + 70, sill=False)
        planks(p, -60, 60, 60, 220, -S + 28, -S + 40, board=20)
        iron_band(p, -60, 60, 100, -S + 30, -S + 40); iron_band(p, -60, 60, 170, -S + 30, -S + 40)
    tower('SM_Dwarf_Tower_Base_Door', front=rect_holes([(-60, 60, 60, 220)]), base=True, extra=d)
    tower('SM_Dwarf_Tower_Mid')
    tower('SM_Dwarf_Tower_Mid_Slit', front=rect_holes([(-8, 8, 150, 300)]), side=rect_holes([(-8, 8, 150, 300)]))
    def w(p):
        opening_frame(p, -50, 50, 130, 250, -S, -S + 70)
        for x in (-50, 0, 50): bb(p, x - 2, x + 2, -S + 30, -S + 34, 130, 250, IRON, bev=0.4)
    tower('SM_Dwarf_Tower_Mid_Window', front=rect_holes([(-50, 50, 130, 250)]), extra=w)
    # crown: three corbelled courses out to 440, then crenellated parapet
    p = P('SM_Dwarf_Tower_Crown'); O = 220
    for i, d in enumerate((8, 16, 26)):
        e = S + d
        z0, z1 = i * 22, i * 22 + 22
        bb(p, -e, e, -e, e, z0, z1, STONE, bev=2.5)
    bb(p, -O, O, -O, O, 66, 80, STONE, bev=2.5)  # floor slab ring
    tw = 56
    def parap(u0, u1, w0, w1, axis):
        masonry(p, u0, u1, 80, 136, w0, w1, axis, course=28)
        n = 5; gap = 34; mw = ((u1 - u0) - gap * (n + 1)) / n; x = u0 + gap
        for i in range(n):
            masonry(p, x, x + mw, 136, 206, w0, w1, axis, course=35, avg=45); x += mw + gap
    parap(-O, O, -O, -O + tw, 'x'); parap(-O, O, O - tw, O, 'x')
    parap(-O + tw, O - tw, -O, -O + tw, 'y') if False else None
    parap(-O + tw, O - tw, -O, -O + tw, 'y') if False else None
    # side parapets (along Y), between front/back
    for sx in (-1, 1):
        w0, w1 = (-O, -O + tw) if sx < 0 else (O - tw, O)
        masonry(p, -O + tw, O - tw, 80, 136, w0, w1, 'y', course=28)
        n = 4; gap = 34; mw = ((2 * O - 2 * tw) - gap * (n + 1)) / n; y = -O + tw + gap
        for i in range(n):
            masonry(p, y, y + mw, 136, 206, w0, w1, 'y', course=35, avg=45); y += mw + gap
    # drip gargoyle spouts
    for sx in (-1, 1):
        bx(p, sx * 120, -O - 6, 100, 22, 30, 22, STONE, bev=2)
    PIECES.append((p.name, p.bm))
    # hull-pavilion roof: lapped copper bands on a concave sweep, flared eaves
    p = P('SM_Dwarf_Tower_HullRoof'); base = 232; Hh = 330
    def troof(x, y):
        g = min(1.0, max((max(abs(x), abs(y)) - 12) / (base - 12), 0) ** (1 / 1.7))
        return Hh * (1 - g ** 0.62)
    tiles(p, troof, -236, 236, -236, 236, 20, 20, thick=7)
    bb(p, -10, 10, -10, 10, Hh, Hh + 46, BRASS, bev=2); bx(p, 0, 0, Hh + 58, 24, 24, 24, BRASS, bev=5)
    PIECES.append((p.name, p.bm))
    # timber floor for a tower storey (slots inside the 70 thick walls)
    p = P('SM_Dwarf_Tower_Floor')
    bb(p, -130, 130, -130, 130, 0, 22, TIMBER, bev=1.5)
    for i in range(7): bb(p, -130, 130, -125 + i * 40, -125 + i * 40 + 2, 22, 23, IRON, bev=0.2)
    for x in (-110, -40, 40, 110): bb(p, x - 10, x + 10, -140, 140, -26, 0, TIMBER, bev=1.5)
    PIECES.append((p.name, p.bm))


def make_gate():
    p = P('SM_Dwarf_Gatehouse'); D = 480; hd = D / 2; t = 80
    # flanking tower shells (400 x 480) and the passage between them
    for sx in (-1, 1):
        cx = sx * 400
        tower_ring(p, cx - 200, cx + 200, -hd, hd, 0, 800, 80)
    holes = arch_hole(0, 120, 220)
    masonry(p, -200, 200, 0, 800, -hd, -hd + t, 'x', holes)
    masonry(p, -200, 200, 0, 800, hd - t, hd, 'x', holes)
    voussoirs(p, 0, 220, 120, -hd, -hd + t, 11, 30); voussoirs(p, 0, 220, 120, hd - t, hd, 11, 30)
    # passage vault slab
    for k in range(9):
        a = pi * (k + .5) / 9
    bb(p, -200, 200, -hd + t, hd - t, 345, 800 - 400 + 400 - 400 + 400 - 0 - 0 if False else 400, STONE, bev=2)
    # tall room slab inside flanks
    # parapet around the top (z=800)
    O = 600; tw = 56
    def row(u0, u1, w0, w1, axis, n):
        masonry(p, u0, u1, 800, 856, w0, w1, axis, course=28)
        gap = 34; mw = ((u1 - u0) - gap * (n + 1)) / n; x = u0 + gap
        for i in range(n):
            masonry(p, x, x + mw, 856, 926, w0, w1, axis, course=35, avg=45); x += mw + gap
    row(-O, O, -hd, -hd + tw, 'x', 13); row(-O, O, hd - tw, hd, 'x', 13)
    for sx in (-1, 1):
        w0, w1 = (-O, -O + tw) if sx < 0 else (O - tw, O)
        row(-hd + tw, hd - tw, w0, w1, 'y', 3)
    bb(p, -O, O, -hd, hd, 786, 800, STONE, bev=2)
    PIECES.append((p.name, p.bm))
    # portcullis
    p = P('SM_Dwarf_Portcullis'); hw = 112
    for x in [-hw + i * 28 for i in range(9)]:
        bb(p, x - 3, x + 3, -3, 3, 0, 296, IRON, bev=0.5)
        bx(p, x, 0, 0, 7, 7, 14, IRON, rot=(0, 0, 0), bev=0.5)
    for z in range(30, 296, 62): bb(p, -hw - 3, hw + 3, -4, 4, z, z + 8, IRON, bev=0.6)
    bb(p, -hw - 6, hw + 6, -5, 5, 288, 300, IRON, bev=1)
    PIECES.append((p.name, p.bm))
    # gate doors (two leaves, closed)
    p = P('SM_Dwarf_Gate_Doors')
    for s in (-1, 1):
        a, b = (-118, -1) if s < 0 else (1, 118)
        planks(p, a, b, 0, 300 if False else 296, -8, 8, board=22)
        for z in (50, 140, 230): iron_band(p, a, b, z, -8, 8, 9)
        bb(p, a, b, -9, 9, 0, 10, TIMBER, bev=1); bb(p, a, b, -9, 9, 286, 296, TIMBER, bev=1)
    bx(p, 0, -11, 140, 18, 6, 18, BRASS, bev=1.5)
    PIECES.append((p.name, p.bm))
    # drawbridge deck
    p = P('SM_Dwarf_Drawbridge')
    for i in range(14):
        z = i * 0
        bb(p, -112 + 0, 112, -200 + i * 28.5, -200 + i * 28.5 + 27.5, 0, 14, TIMBER, bev=1.0)
    for x in (-96, 0, 96): bb(p, x - 12, x + 12, -200, 200, -22, 0, TIMBER, bev=2)
    for x in (-112, 112): bb(p, x - 6, x + 6, -200, 200, 14, 24, IRON, bev=1); 
    for x in (-112, 112):
        for y in (-190, -100, 0, 100, 190): bb(p, x - 6, x + 6, y - 4, y + 4, 14, 80, TIMBER, bev=1.5)
        bb(p, x - 5, x + 5, -200, 200, 78, 88, TIMBER, bev=1.5)
    bb(p, -120, 120, 190, 204, 0, 22, IRON, bev=1.5)
    PIECES.append((p.name, p.bm))


HT = 60  # house wall thickness

def make_house():
    def hwall(name, rects=(), kind='stone', extra=None):
        p = P(name); h = 300
        if kind == 'stone':
            masonry(p, -200, 200, 0, 38, -HT / 2 - 5, HT / 2 + 5, course=38, rough=1.5)
            masonry(p, -200, 200, 38, h, -HT / 2, HT / 2, holes=rect_holes(rects), course=44, avg=85)
        else:
            planks(p, -200, 200, 18, h - 18, -HT / 2, HT / 2 - 14, rects)
            bb(p, -200, 200, -HT / 2 - 3, HT / 2, 0, 18, TIMBER, bev=2)
            bb(p, -200, 200, -HT / 2 - 3, HT / 2, h - 18, h, TIMBER, bev=2)
            for x in (-200, -100, 100, 200 - 14):
                bb(p, x, x + 14, -HT / 2 - 3, HT / 2, 0, h, TIMBER, bev=2)
            bb(p, -200, 200, -HT / 2 - 2, HT / 2 - 10, 148, 160, TIMBER, bev=1.5)
            for z in (70, 230): iron_band(p, -200, 200, z, -HT / 2 - 3, -HT / 2 + 0, h=5)
        if extra: extra(p)
        PIECES.append((name, p.bm))
    hwall('SM_Dwarf_House_Stone_Wall')
    hwall('SM_Dwarf_House_Stone_Door', [(-50, 50, 0, 210)], extra=lambda p: (opening_frame(p, -50, 50, 0, 210, -HT / 2, HT / 2, sill=False), planks(p, -50, 50, 0, 210, -4, 4, board=20), iron_band(p, -50, 50, 50, -4, 4), iron_band(p, -50, 50, 140, -4, 4)))
    hwall('SM_Dwarf_House_Stone_Window', [(-40, 40, 120, 230)], extra=lambda p: (opening_frame(p, -40, 40, 120, 230, -HT / 2, HT / 2), [bb(p, x - 1.5, x + 1.5, -1.5, 1.5, 120, 230, IRON, bev=.3) for x in (-20, 0, 20)]))
    hwall('SM_Dwarf_House_Timber_Wall', kind='timber')
    def sh(p):
        opening_frame(p, -40, 40, 100, 220, -HT / 2, HT / 2 - 8)
        for s in (-1, 1): bb(p, s * 45 + (0 if s > 0 else -26), s * 45 + (26 if s > 0 else 0), -HT / 2 - 7, -HT / 2 - 3, 100, 220, TIMBER, bev=1.5)
    hwall('SM_Dwarf_House_Timber_Window', [(-40, 40, 100, 220)], kind='timber', extra=sh)
    # corners (post at origin, arms to 200)
    for kind, nm in (('stone', 'Stone'), ('timber', 'Timber')):
        p = P(f'SM_Dwarf_House_{nm}_Corner'); h = 300
        if kind == 'stone':
            plus = 5
            masonry(p, -HT / 2, 200, 0, 38, -HT / 2 - plus, HT / 2 + plus); masonry(p, HT / 2, 200, 0, 38, -HT / 2 - plus, HT / 2 + plus, 'y')
            masonry(p, -HT / 2, 200, 38, h, -HT / 2, HT / 2, course=44); masonry(p, HT / 2, 200, 38, h, -HT / 2, HT / 2, 'y', course=44)
        else:
            planks(p, -HT / 2, 200, 18, h - 18, -HT / 2, HT / 2 - 14)
            planks(p, HT / 2, 200, 18, h - 18, -HT / 2, HT / 2 - 14) if False else None
            bb(p, -HT / 2, 200, -HT / 2 - 3, HT / 2, 0, 18, TIMBER); bb(p, -HT / 2, 200, -HT / 2 - 3, HT / 2, h - 18, h, TIMBER)
            bb(p, -HT / 2, HT / 2, HT / 2, 200, 0, 18, TIMBER); bb(p, -HT / 2, HT / 2, HT / 2, 200, h - 18, h, TIMBER)
            bb(p, -HT / 2 - 4, HT / 2 + 4, -HT / 2 - 4, HT / 2 + 4, 0, h, TIMBER, bev=3)
            for i in range(8): bb(p, -HT / 2 + 4, -HT / 2 + 4 + 0.01, HT / 2, HT / 2 + 0.01, 0, 0.01, TIMBER) if False else None
            planks(p, HT / 2 + 8, 200, 18, h - 18, 0, 0.01, board=24) if False else None
        PIECES.append((p.name, p.bm))
    # floors
    p = P('SM_Dwarf_House_Floor_Plank')
    for i in range(16): bb(p, -200, 200, -200 + i * 25, -200 + (i + 1) * 25 - 0.6, 0, 22, TIMBER, bev=0.7)
    for y in (-150, -50, 50, 150): bb(p, -200, 200, y - 8, y + 8, -30, 0, TIMBER, bev=1.5)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_House_Floor_Stone')
    masonry(p, -200, 200, 0, 20, -200, 200, course=20, avg=55, rough=0.5)
    PIECES.append((p.name, p.bm))
    # hull roofs (ridge along X). span half-width 270, rise 190
    hw = 270; rise = 190
    def roof_pts(n):
        return [(y, z) for y, z in hull_curve(hw, 1, n)]
    pts = roof_pts(18); sc = rise / max(z for y, z in pts); pts = [(y, z * sc) for y, z in pts]
    p = P('SM_Dwarf_Roof_Hull_Straight')
    tiles(p, lambda x, y: hull_z(y), -200, 200, -hw, hw, 10, 40)
    # ridge cap
    bb(p, -200, 200, -9, 9, rise - 2, rise + 8, BRASS, bev=2)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Roof_Hull_Hip')   # square hipped cap, ridge point in the middle (corners / small huts)
    tiles(p, lambda x, y: hull_z(max(abs(x), abs(y))), -hw, hw, -hw, hw, 18, 18)
    bx(p, 0, 0, HULL_RISE + 6, 22, 22, 22, BRASS, bev=4)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Roof_Hull_End')   # rounded prow end: x from 0 (joins a Straight) to 270
    tiles(p, lambda x, y: hull_z(y) * sqrt(max(1 - (x / hw) ** 2, 0)), 0, hw, -hw, hw, 9, 36)
    bb(p, 0, hw * 0.55, -9, 9, 0, 0.01, BRASS) if False else None
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Roof_Hull_Gable')  # closes the end: plank gable + short roof overhang
    prism(p, [(y, z - 10 if False else z) for y, z in pts if abs(y) <= 200] + [], -10, 10, TIMBER) if False else None
    ins = [(y, z) for y, z in pts if abs(y) <= 200]
    poly = [(-200, 0)] + ins + [(200, 0)]
    # convex? yes (ogive); close with flat base
    prism(p, poly, -9, 9, TIMBER)
    for k in range(-190, 200, 24):  # board relief
        zt = max(z for y, z in ins if abs(y - k) <= 12 + 0.01) if any(abs(y - k) <= 12 for y, z in ins) else 60
        bb(p, -12, -9, k - 11, k + 11, 6, zt - 8, TIMBER, bev=0.8)
    PIECES.append((p.name, p.bm))
    # roof with eave beam (support under shell) for placing on wall top
    p = P('SM_Dwarf_Roof_Hull_Rib')   # an interior timber rib like a ship frame
    ins = [(y, z) for y, z in hull_curve(hw, 1, 18)]; ins = [(y, z * sc - 12) for y, z in ins]
    for i in range(len(ins) - 1):
        ya, za = ins[i]; yb, zb = ins[i + 1]
        prism(p, [(ya, za - 18), (yb, zb - 18), (yb, zb), (ya, za)], -7, 7, TIMBER)
    bb(p, -7, 7, -hw + 10, hw - 10, 0, 14, TIMBER, bev=1.5)
    PIECES.append((p.name, p.bm))
    # flat copper roof with lip
    p = P('SM_Dwarf_Roof_Flat')
    bb(p, -200, 200, -200, 200, 0, 22, TIMBER, bev=1.5)
    for i in range(8): bb(p, -200, 200, -200 + i * 50, -200 + i * 50 + 49, 22, 26, ROOF, bev=1.0)
    for s in (-1, 1): bb(p, -200, 200, s * 200 - (8 if s > 0 else 0), s * 200 + (0 if s > 0 else 8), 22, 50, STONE, bev=2)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Hall_Pillar')
    lathe(p, 0, 0, 0, [(26, 0), (26, 12), (20, 14), (18, 30), (18, 270), (20, 286), (26, 288), (26, 300)], 12, TIMBER)
    for z in (28, 150, 260): torus(p, 0, 0, z, 18.5, 3.5, IRON, 12, 5)
    bb(p, -34, 34, -34, 34, -0, 10, STONE, bev=2.5)
    PIECES.append((p.name, p.bm))
    # stairs
    def stairs(name, w, n, rise, run, mat, cheek=True):
        p = P(name); r = rise / n; d = run / n
        for i in range(n): bb(p, -w / 2, w / 2, -run / 2 + i * d, -run / 2 + (i + 1) * d, 0, (i + 1) * r, mat, bev=1.5)
        if cheek:
            for s in (-1, 1):
                bx(p, s * (w / 2 + 6), 0, rise / 2, 12, run, rise, mat, bev=2.0) if False else None
        PIECES.append((name, p.bm))
    stairs('SM_Dwarf_Stairs_House', 130, 15, 300, 400, TIMBER, False)
    stairs('SM_Dwarf_Stairs_Tower', 110, 20, 400, 400, STONE, False)
    p = P('SM_Dwarf_Stairs_Grand'); n = 10
    for i in range(n): bb(p, -200, 200, -200 + i * 40, -200 + (i + 1) * 40, 0, (i + 1) * 20, STONE, bev=1.5)
    for s in (-1, 1):
        for i in range(n): bb(p, s * 200 - (14 if s > 0 else 0) if False else (s * 186 - 14 if s > 0 else s * 186), (s * 200 if s > 0 else s * 200 + 14), -200 + i * 40, -200 + (i + 1) * 40, (i + 1) * 20, (i + 1) * 20 + 38, STONE, bev=2.5)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Landing_Stone'); masonry(p, -200, 200, 0, 30, -200, 200, course=30, avg=70, rough=0.6)
    PIECES.append((p.name, p.bm))


def make_clutter():
    p = P('SM_Dwarf_Crate')
    bb(p, -35, 35, -35, 35, 0, 70, TIMBER, bev=1.5)
    for k in (-35, 35):
        bb(p, k - 3, k + 3, -37, 37, -1, 71, IRON, bev=.6) if False else None
    for s in (-1, 1):
        bb(p, s * 35 - 3, s * 35 + 3, -37, 37, 0, 70, IRON, bev=.8) if False else None
    for z in (8, 56): bb(p, -37, 37, -37, 37, z, z + 6, TIMBER, bev=1)
    for a in (-30, 30): bb(p, a - 4, a + 4, -37, 37, 0, 70, TIMBER, bev=1)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Barrel')
    prof = [(24, 0), (28, 8), (33, 28), (35, 50), (33, 72), (28, 92), (24, 100)]
    lathe(p, 0, 0, 0, prof, 16, TIMBER)
    for z, r in ((14, 29.5), (30, 34.2), (70, 34.2), (86, 29.5)): torus(p, 0, 0, z, r, 1.8, IRON, 16, 4)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Rope_Coil')
    for i in range(5): torus(p, 0, 0, 5 + i * 8, 32 - i * 1.2, 5, TIMBER, 20, 6)
    for i in range(3): torus(p, 0, 0, 5 + 5 * 8, 12 + i * 3, 4, TIMBER, 16, 5) if False else None
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Anchor')  # upright decorative anchor
    bb(p, -6, 6, -6, 6, 0, 190, IRON, bev=2); bb(p, -42, 42, -5, 5, 160, 172, IRON, bev=2)
    torus(p, 0, 0, 200, 11, 3.5, IRON, 12, 6)
    for i in range(12):
        a = pi + pi * i / 11; cx, cz = 55 * cos(a), 60 + 55 * sin(a) + 0
        bx(p, cx, 0, cz + 20, 13, 10, 16, IRON, rot=(0, -(a + pi / 2), 0), bev=1.5)
    for s in (-1, 1): bx(p, s * 62, 0, 82, 30, 9, 20, IRON, rot=(0, s * 0.7, 0), bev=1.5)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Lantern')
    bb(p, -12, 12, -12, 12, 0, 4, BRASS); bb(p, -14, 14, -14, 14, 36, 40, BRASS, bev=2)
    for sx in (-1, 1):
        for sy in (-1, 1): bb(p, sx * 11 - 1, sx * 11 + 1, sy * 11 - 1, sy * 11 + 1, 4, 36, BRASS, bev=.3)
    bb(p, -9, 9, -9, 9, 8, 30, BRASS, bev=1) if False else None
    lathe(p, 0, 0, 40, [(14, 0), (8, 8), (3, 14)], 8, BRASS)
    torus(p, 0, 0, 56, 3, 1.2, BRASS, 8, 4)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Crane')   # quay crane: post + jib + brace + pulley
    bb(p, -16, 16, -16, 16, 0, 360, TIMBER, bev=2); bb(p, -30, 30, -30, 30, 0, 24, STONE, bev=3)
    bb(p, 0, 260, -9, 9, 340, 358, TIMBER, bev=2)
    bx(p, 100, 0, 275, 8, 14, 190, TIMBER, rot=(0, 0.88 * 0 + 0.97, 0), bev=1.2) if False else None
    bx(p, 105, 0, 285, 12, 16, 180, TIMBER, rot=(0, 0.95, 0), bev=1.5)
    for z in (80, 200, 300): iron_band(p, -17, 17, z, -17, 17)
    lathe(p, 250, 0, 340, [(15, 0), (15, 6)], 12, IRON) if False else None
    torus(p, 245, 0, 330, 12, 4, IRON, 12, 5)
    bb(p, 244, 246, -2, 2, 160, 330, TIMBER, bev=.5)
    bb(p, 238, 252, -10, 10, 140, 160, IRON, bev=2)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Bench')  # shipwright bench with vice
    bb(p, -90, 90, -35, 35, 80, 94, TIMBER, bev=2)
    for sx in (-1, 1):
        for sy in (-1, 1): bb(p, sx * 78 - 7, sx * 78 + 7, sy * 28 - 7, sy * 28 + 7, 0, 80, TIMBER, bev=1.5)
    bb(p, -78, 78, -4, 4, 28, 40, TIMBER, bev=1)
    bb(p, 60, 84, -40, -30, 94, 116, IRON, bev=2); bb(p, 70, 74, -58, -30, 100, 106, IRON, bev=1)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Forge')
    masonry(p, -80, 80, 0, 80, -60, 60, course=26, avg=50, rough=1.5); masonry(p, -80, 80, 0, 80, -60, 60, 'y', course=26, avg=50) if False else None
    masonry(p, -45, 45, 80, 260, 8, 55, course=34, avg=45)
    bb(p, -50, 50, 0, 60, 80, 88, IRON, bev=1.5) if False else None
    bb(p, -30, 30, -45, -5, 80, 104, IRON, bev=2)
    bb(p, -80, 80, -40, 20, 80, 90, STONE, bev=2.5) if False else None
    lathe(p, 0, 30, 260, [(32, 0), (22, 30), (16, 60)], 4, STONE) if False else None
    bb(p, -26, 26, 12, 50, 260, 360, STONE, bev=2.5)
    bb(p, 0, 70, -44, -34, 20, 36, IRON, bev=1.5)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Signpost')
    bb(p, -6, 6, -6, 6, 0, 230, TIMBER, bev=2)
    for z, w in ((200, 80), (160, 70)):
        bb(p, 0, w, -2, 2, z - 14, z + 10, TIMBER, bev=1.5); bb(p, w - 18, w, -3, 3, z - 14, z + 10, TIMBER, bev=1) if False else None
        iron_band(p, 4, 8, z - 14, -2, 2, h=24) if False else None
    bb(p, -6, 6, -9, 9, 20, 28, IRON, bev=1)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Bracket_Lamp')  # iron arm for walls, hang a lantern from it
    bb(p, -4, 4, -2, 12, 0, 40, IRON, bev=1); bb(p, -3, 3, 0, 46, 36, 42, IRON, bev=1)
    bx(p, 0, 22, 18, 4, 4, 46, IRON, rot=(0.7, 0, 0), bev=1) if False else None
    PIECES.append((p.name, p.bm))


# ---------- oceanside: Icelandic turf and Scottish harled stone ----------
def plaster_rects(p, x0, x1, z0, z1, w0, w1, hole=None):
    """Lime-harled wall face made of slabs around one rectangular opening."""
    def slab(a, b, c, d):
        if b - a > 2 and d - c > 2: bb(p, a, b, w0, w1, c, d, PLASTER, bev=1.6)
    if hole is None: return slab(x0, x1, z0, z1)
    a, b, c, d = hole
    slab(x0, a, z0, z1); slab(b, x1, z0, z1); slab(a, b, z0, c); slab(a, b, d, z1)


def quoins(p, t, h, z0=40, x=200):
    for i in range(int((h - z0) // 50)):
        L = 66 if i % 2 else 48
        for s in (-1, 1):
            bx(p, s * (x - L / 2), 0, z0 + 25 + i * 50, L, t + 8, 46, STONE, bev=3.0, dax=1)


def surround(p, a, b, c, d, t, door=False):
    jw = 16
    for z in range(int(c), int(d), 40):
        zz = min(40, d - z)
        bx(p, a - jw / 2, 0, z + zz / 2, jw + (6 if (z // 40) % 2 else 0), t + 6, zz - 1.5, STONE, bev=2.6, dax=1)
        bx(p, b + jw / 2, 0, z + zz / 2, jw + (0 if (z // 40) % 2 else 6), t + 6, zz - 1.5, STONE, bev=2.6, dax=1)
    bx(p, (a + b) / 2, 0, d + 11, (b - a) + 2 * jw + 8, t + 8, 22, STONE, bev=3.5, dax=1)
    if not door: bx(p, (a + b) / 2, -2, c - 7, (b - a) + 2 * jw + 4, t + 10, 14, STONE, bev=3, dax=1)


def make_coast():
    # ---- Scottish harled walls (lime-washed rubble, stone quoins and surrounds) ----
    T2 = 64
    def harled(name, hole=None, extra=None):
        p = P(name)
        masonry(p, -200, 200, 0, 40, -T2 / 2 - 4, T2 / 2 + 4, course=40, rough=3, bevr=(3, 6))
        plaster_rects(p, -200, 200, 40, 300, -T2 / 2, T2 / 2, hole)
        quoins(p, T2, 300)
        if extra: extra(p)
        PIECES.append((name, p.bm))
    harled('SM_Dwarf_Harled_Wall_Straight')
    def hdoor(p):
        surround(p, -45, 45, 40, 200, T2, door=True)
        planks(p, -45, 45, 40, 200, -4, 4, board=20); iron_band(p, -45, 45, 80, -4, 4); iron_band(p, -45, 45, 150, -4, 4)
    harled('SM_Dwarf_Harled_Wall_Door', (-45, 45, 40, 200), hdoor)
    def hwin(p):
        surround(p, -34, 34, 130, 230, T2)
        for x in (-17, 0, 17): bb(p, x - 1.5, x + 1.5, -1.5, 1.5, 130, 230, IRON, bev=.3)
        bb(p, -34, 34, -1.5, 1.5, 180, 183, IRON, bev=.3)
    harled('SM_Dwarf_Harled_Wall_Window', (-34, 34, 130, 230), hwin)
    p = P('SM_Dwarf_Harled_Corner')
    masonry(p, -T2 / 2, 200, 0, 40, -T2 / 2 - 4, T2 / 2 + 4, course=40, bevr=(3, 6)); masonry(p, T2 / 2, 200, 0, 40, -T2 / 2 - 4, T2 / 2 + 4, 'y', course=40, bevr=(3, 6))
    bb(p, -T2 / 2, 200, -T2 / 2, T2 / 2, 40, 300, PLASTER, bev=1.6); bb(p, T2 / 2, T2 / 2 + 0.01, T2 / 2, 200, 40, 300, PLASTER, bev=0) if False else None
    bb(p, -T2 / 2, T2 / 2, T2 / 2, 200, 40, 300, PLASTER, bev=1.6)
    for i in range(5):
        L = 66 if i % 2 else 48
        bx(p, -T2 / 2 + 8 + (L - 48) / 2 * 0, -T2 / 2 + L / 2 - 6, 65 + i * 50, 48 + 16, L, 46, STONE, bev=3.0, dax=2) if False else None
        bx(p, 0, 0, 65 + i * 50, T2 + 8 + (18 if i % 2 else 0), T2 + 8 + (0 if i % 2 else 18), 46, STONE, bev=3.2, dax=2)
    PIECES.append((p.name, p.bm))
    # crow-stepped gable end with coping stones
    p = P('SM_Dwarf_Gable_CrowStep'); t = 60; wall = 230; stepH = 38; nst = 6
    masonry(p, -200, 200, 0, 40, -t / 2 - 4, t / 2 + 4, course=40, bevr=(3, 6))
    plaster_rects(p, -200, 200, 40, wall, -t / 2, t / 2, (-30, 30, 120, 190))
    surround(p, -30, 30, 120, 190, t)
    for x in (-18, 0, 18): bb(p, x - 1.5, x + 1.5, -1.5, 1.5, 120, 190, IRON, bev=.3)
    quoins(p, t, wall)
    for k in range(nst):
        hw_ = 200 - 8 - k * (200 - 22) / nst; z0 = wall + k * stepH
        plaster_rects(p, -hw_ + 4, hw_ - 4, z0, z0 + stepH, -t / 2 + 4, t / 2 - 4)
        for sgn in (-1, 1):
            bx(p, sgn * hw_, 0, z0 + stepH - 4, 44, t + 10, 16, STONE, bev=3.4, dax=1)   # coping stone
            bx(p, sgn * (hw_ - 20), 0, z0 + stepH / 2, 22, t + 6, stepH - 2, STONE, bev=3, dax=1)
    hwt = 200 - 8 - (nst - 1) * (200 - 22) / nst
    bx(p, 0, 0, wall + nst * stepH + 6, 40, t + 10, 18, STONE, bev=3.4, dax=1)
    bx(p, -200 + 12, 0, wall - 4, 30, t + 12, 26, STONE, bev=3.4, dax=1); bx(p, 200 - 12, 0, wall - 4, 30, t + 12, 26, STONE, bev=3.4, dax=1)  # skewputts
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Chimney_Stack')
    masonry(p, -38, 38, 0, 150, -38, 38, course=38, avg=40, rough=3, bevr=(2.5, 4)); masonry(p, -38, 38, 0, 150, -38, 38, 'y', course=38, avg=40, rough=3, bevr=(2.5, 4)) if False else None
    bx(p, 0, 0, 160, 92, 92, 18, STONE, bev=4, dax=2)
    for x in (-20, 20): lathe(p, x, 0, 169, [(16, 0), (13, 18), (15, 34)], 8, STONE)
    PIECES.append((p.name, p.bm))
    # slate roof (pitched gable, ridge along X) with stone ridge and skews
    p = P('SM_Dwarf_Roof_Slate_Straight'); hw_ = 250; rise = 240
    tiles(p, lambda x, y: rise * (1 - abs(y) / hw_), -200, 200, -hw_, hw_, 13, 44, thick=5, m=SLATE)
    for i in range(5): bx(p, -160 + i * 80, 0, rise + 8, 78, 26, 18, STONE, bev=3.2, dax=1)
    for sgn in (-1, 1): bb(p, -200, 200, sgn * hw_ - 6, sgn * hw_ + 8, -6, 10, TIMBER, bev=1.5)
    PIECES.append((p.name, p.bm))
    # ---- Icelandic turf: thick walls of cut sods on a boulder footing, grass on top ----
    TT = 110
    def turf_wall(name, rects=(), extra=None):
        p = P(name)
        masonry(p, -200, 200, 0, 60, -TT / 2 - 6, TT / 2 + 6, course=60, rough=10, avg=120, bevr=(7, 12))
        masonry(p, -200, 200, 60, 290, -TT / 2, TT / 2, holes=rect_holes(rects), course=34, avg=75, rough=9, m=TURF, bevr=(5, 9))
        r = p.r
        for _ in range(70):   # grass fringe along the top
            x = r.uniform(-195, 195); y = r.uniform(-TT / 2 + 6, TT / 2 - 6); h = r.uniform(14, 30)
            bx(p, x, y, 290 + h / 2 - 2, r.uniform(2, 4), r.uniform(2, 4), h, TURF, rot=(r.uniform(-.3, .3), r.uniform(-.3, .3), 0), bev=0.5)
        if extra: extra(p)
        PIECES.append((name, p.bm))
    turf_wall('SM_Dwarf_Turf_Wall_Straight')
    def tdoor(p):
        opening_frame(p, -45, 45, 60, 190, -TT / 2, TT / 2, sill=False)
        planks(p, -45, 45, 60, 190, -TT / 2 + 14, -TT / 2 + 24, board=20)
        iron_band(p, -45, 45, 90, -TT / 2 + 14, -TT / 2 + 24); iron_band(p, -45, 45, 160, -TT / 2 + 14, -TT / 2 + 24)
    turf_wall('SM_Dwarf_Turf_Wall_Door', [(-45, 45, 60, 190)], tdoor)
    def twin(p):
        opening_frame(p, -28, 28, 150, 215, -TT / 2, TT / 2)
        for x in (-14, 0, 14): bb(p, x - 1.5, x + 1.5, -TT / 2 + 20, -TT / 2 + 23, 150, 215, IRON, bev=.3)
    turf_wall('SM_Dwarf_Turf_Wall_Window', [(-28, 28, 150, 215)], twin)
    p = P('SM_Dwarf_Turf_Corner')
    masonry(p, -TT / 2, 200, 0, 60, -TT / 2 - 6, TT / 2 + 6, course=60, rough=10, bevr=(7, 12)); masonry(p, TT / 2, 200, 0, 60, -TT / 2 - 6, TT / 2 + 6, 'y', course=60, rough=10, bevr=(7, 12))
    masonry(p, -TT / 2, 200, 60, 290, -TT / 2, TT / 2, course=34, m=TURF, rough=9, bevr=(5, 9)); masonry(p, TT / 2, 200, 60, 290, -TT / 2, TT / 2, 'y', course=34, m=TURF, rough=9, bevr=(5, 9))
    r = p.r
    for _ in range(40):
        x, y = r.uniform(-50, 195), r.uniform(-50, 195)
        if x > 55 and y > 55: continue
        bx(p, x, y, 300, r.uniform(2, 4), r.uniform(2, 4), r.uniform(14, 28), TURF, rot=(r.uniform(-.3, .3), r.uniform(-.3, .3), 0), bev=0.5)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Turf_Roof_Straight'); hw_ = 250; rise = 170
    tiles(p, lambda x, y: rise * (1 - abs(y) / hw_) ** 0.95, -200, 200, -hw_, hw_, 7, 22, thick=24, m=TURF)
    bb(p, -200, 200, -9, 9, rise - 2, rise + 12, TIMBER, bev=2.5)
    for sgn in (-1, 1): bb(p, -200, 200, sgn * hw_ - 8, sgn * hw_ + 6, -4, 14, TIMBER, bev=2)
    r = p.r
    for _ in range(90):
        y = r.uniform(-hw_ + 10, hw_ - 10); x = r.uniform(-195, 195)
        bx(p, x, y, rise * (1 - abs(y) / hw_) ** 0.95 + 14, r.uniform(2, 4), r.uniform(2, 4), r.uniform(12, 26), TURF, rot=(r.uniform(-.3, .3), r.uniform(-.3, .3), 0), bev=0.5)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Turf_Roof_Gable'); hw_ = 250
    prism(p, [(-hw_ + 40, 0), (hw_ - 40, 0), (0, 150)], -9, 9, TIMBER)
    for k in range(-190, 200, 24):
        zt = 150 * (1 - abs(k) / (hw_ - 40)) - 8
        if zt > 12: bx(p, -12, k, 6 + zt / 2, 4, 21, zt - 6, TIMBER, rot=(0, 0, 0), bev=1.2, dax=0)
    bb(p, -14, 14, -4, 4, 70, 120, IRON, bev=.5) if False else None
    PIECES.append((p.name, p.bm))
    # ---- harbour and shore ----
    p = P('SM_Dwarf_SeaWall_Straight')
    for i in range(4):
        masonry(p, -200, 200, i * 62, (i + 1) * 62, -108 + i * 12, 70, course=62, rough=14, avg=135, bevr=(9, 15))
    for k in range(4):
        bx(p, -150 + k * 100 + p.r.uniform(-6, 6), -88, 256, 98, 170, 22, STONE, bev=9, dax=2)   # overhanging coping
    for x in (-110, 110): torus(p, x, -84, 120, 11, 3.2, IRON, 12, 6)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Harbour_Steps')
    for i in range(8):
        bx(p, 0, -200 + i * 45 + 25, (i + 1) * 15, 260 - (i % 3) * 6, 50, (i + 1) * 30, STONE, bev=5, dax=1)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Bollard')
    bx(p, 0, 0, 12, 64, 64, 24, STONE, bev=5, dax=2)
    lathe(p, 0, 0, 24, [(22, 0), (22, 56), (16, 62), (16, 74), (25, 80), (25, 92)], 10, IRON)
    torus(p, 0, 0, 52, 22.5, 3, IRON, 12, 5)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Fish_Rack')   # drying house frame hung with fish
    for sx in (-1, 1):
        for sy in (-1, 1): bx(p, sx * 188, sy * 48, 100, 16, 16, 200, TIMBER, bev=2.2, dax=0)
    for z in (60, 130, 196):
        for sy in (-1, 1): bx(p, 0, sy * 48, z, 392, 10, 12, TIMBER, bev=1.8, dax=1)
    for k in range(18):
        bx(p, -176 + k * 20.6, -48, 100, 8, 5, 190, TIMBER, rot=(0, 0, 0), bev=1.2) if False else None
        bx(p, -170 + k * 20, 48, 100, 7, 5, 186, TIMBER, bev=1.0)
    r = p.r
    for k in range(14):
        for z in (100, 165):
            bx(p, -170 + k * 26 + r.uniform(-3, 3), r.uniform(-18, 18), z + r.uniform(-8, 4), 9, 4, 44, TIMBER, rot=(r.uniform(-.25, .25), 0, r.uniform(-.15, .15)), bev=1.0) if False else bx(p, -170 + k * 26 + r.uniform(-3, 3), r.uniform(-18, 18), z + r.uniform(-8, 4), 9, 4, 44, IRON, rot=(r.uniform(-.25, .25), 0, r.uniform(-.15, .15)), bev=1.0)
    for sy in (-1, 1): bx(p, 0, sy * 52, 214, 400, 120, 6, TIMBER, rot=(sy * 0.55, 0, 0), bev=1.4, dax=2)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Boat_Upturned'); L = 200
    tiles(p, lambda x, y: hull_z(y, 95, 90, 1.1) * max(1 - abs(x / L) ** 1.7, 0), -L, L, -95, 95, 12, 12, thick=5, m=TIMBER)
    bx(p, 0, 0, 94, 396, 8, 10, TIMBER, bev=2.5, dax=1)
    for sgn in (-1, 1): bx(p, sgn * 184, 0, 58, 12, 8, 70, TIMBER, rot=(0, sgn * 0.3, 0), bev=2.2)
    for sgn in (-1, 1): bx(p, sgn * 110, 0, 10, 70, 60, 20, STONE, bev=5, dax=2)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Peat_Stack'); r = p.r
    for row in range(6):
        for k in range(8 - row):
            bx(p, -70 + k * 17.5 + row * 8.5, r.uniform(-4, 4), 7 + row * 14, 16, 70, 12, TURF, rot=(0, r.uniform(-.06, .06), r.uniform(-.04, .04)), bev=1.6, dax=1) if False else None
        for k in range(7 - row):
            for dy in (-22, 22):
                bx(p, -52 + k * 18 + row * 9 + r.uniform(-1.5, 1.5), dy + r.uniform(-2, 2), 7 + row * 14, 17, 34, 13, TURF, bev=1.8)
    PIECES.append((p.name, p.bm))


# ---------- Nordic harbour: dark timber houses, steep shingle roofs, docks, longship ----------
def disc_y(p, x, y, z, R, th, m, n=16):
    bm = p.bm
    a = [bm.verts.new((x + R * cos(2 * pi * k / n), y - th / 2, z + R * sin(2 * pi * k / n))) for k in range(n)]
    b = [bm.verts.new((x + R * cos(2 * pi * k / n), y + th / 2, z + R * sin(2 * pi * k / n))) for k in range(n)]
    fs = [bm.faces.new(a[::-1]), bm.faces.new(b)]
    for k in range(n): fs.append(bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])))
    for f in fs: f.material_index = m


def arc_chain(p, pts, w, d, m, bev=2.5):
    """Beam following a polyline in the XZ plane (x, z)."""
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        ang = math.atan2(z1 - z0, x1 - x0); L = math.hypot(x1 - x0, z1 - z0)
        bx(p, (x0 + x1) / 2, 0, (z0 + z1) / 2, L * 1.04, d, w, m, rot=(0, -ang, 0), bev=bev)


def dragon_head(p, x0, z0, sgn=1, S=1.0):
    """Carved prow beast: curling neck, wedge head, open jaw, horns. Faces +x*sgn."""
    neck = [(0, 0), (6, 40), (14, 85), (36, 120), (70, 135), (98, 125)]
    arc_chain(p, [(x0 + sgn * a * S, z0 + b * S) for a, b in neck], 20 * S, 16 * S, TIMBER, bev=3)
    hx, hz = x0 + sgn * 112 * S, z0 + 122 * S
    bx(p, hx + sgn * 14 * S, 0, hz - 2 * S, 70 * S, 22 * S, 26 * S, TIMBER, rot=(0, sgn * -0.12, 0), bev=4)            # skull and snout
    bx(p, hx + sgn * 20 * S, 0, hz - 26 * S, 54 * S, 18 * S, 12 * S, TIMBER, rot=(0, sgn * 0.22, 0), bev=3, dax=1)     # lower jaw
    for sy in (-1, 1):
        bx(p, hx - sgn * 6 * S, sy * 14 * S, hz + 22 * S, 8 * S, 6 * S, 40 * S, BRASS, rot=(sy * 0.3, sgn * -0.5, 0), bev=1.5)   # horns
        bx(p, hx + sgn * 6 * S, sy * 12 * S, hz + 6 * S, 7 * S, 5 * S, 7 * S, BRASS, bev=1.4)      # eyes


def make_harbour():
    HT2 = 72
    def hwall(name, rects=(), extra=None):
        p = P(name)
        masonry(p, -200, 200, 0, 50, -HT2 / 2 - 4, HT2 / 2 + 4, course=50, rough=4, avg=100, bevr=(4, 8))
        planks(p, -190, 190, 50, 296, -HT2 / 2, HT2 / 2 - 14, rects, board=26)
        for x in (-200 + 14, 200 - 14): bx(p, x, -6, 175, 28, HT2 - 4, 250, TIMBER, bev=3.5, dax=1)
        bx(p, 0, -HT2 / 2 - 2, 292, 400, 18, 22, TIMBER, bev=3, dax=1); bx(p, 0, -HT2 / 2 - 2, 54, 400, 16, 14, TIMBER, bev=3, dax=1)
        bx(p, 0, -HT2 / 2 - 3, 176, 400, 14, 14, TIMBER, bev=3, dax=1)
        for sgn in (-1, 1): arc_chain(p, [(sgn * 178, 230), (sgn * 120, 292)], 11, 10, TIMBER, 2) if False else None
        for z in (96, 240): iron_band(p, -190, 190, z, -HT2 / 2 - 1, -HT2 / 2 + 1, h=5)
        if extra: extra(p)
        PIECES.append((name, p.bm))
    hwall('SM_Dwarf_Harbour_House_Straight')
    def door(p):   # pointed arch opening
        for sgn in (-1, 1):
            bx(p, sgn * 58, -HT2 / 2 - 1, 140, 18, 20, 180, TIMBER, bev=3.5, dax=1)
            arc_chain(p, [(sgn * 50, 214), (sgn * 28, 246), (0, 266)], 16, 20, TIMBER, 3)
        prism(p, [(-50 + 0, 0), (50, 0), (50, 160), (0, 214), (-50, 160)], -HT2 / 2 + 10, -HT2 / 2 + 24, TIMBER) if False else None
        door_pts = [(-44, 52), (44, 52), (44, 180), (0, 236), (-44, 180)]
        bm = p.bm
        def poly(y):
            vs = [bm.verts.new((x, y, z)) for x, z in door_pts]; return vs
        a = poly(-HT2 / 2 + 8); b = poly(-HT2 / 2 + 22)
        fs = [bm.faces.new(a), bm.faces.new(b[::-1])]
        for k in range(5): fs.append(bm.faces.new((a[k], b[k], b[(k + 1) % 5], a[(k + 1) % 5])))
        for f in fs: f.material_index = TIMBER
        for k in range(-40, 44, 20): bx(p, k, -HT2 / 2 + 5, 118, 6, 5, 124, TIMBER, bev=1.2)
        for z in (90, 150): iron_band(p, -44, 44, z, -HT2 / 2 + 2, -HT2 / 2 + 6, h=7)
    hwall('SM_Dwarf_Harbour_House_Door', [(-50, 50, 50, 296)], door)
    def win(p):
        opening_frame(p, -32, 32, 150, 230, -HT2 / 2, HT2 / 2 - 14)
        for sgn in (-1, 1): bx(p, sgn * 46, -HT2 / 2 - 3, 190, 26, 6, 84, TIMBER, rot=(0, 0, 0), bev=1.6)
        for k in range(-24, 28, 16): bb(p, k - 1, k + 1, -HT2 / 2 + 8, -HT2 / 2 + 11, 150, 230, IRON, bev=.3)
    hwall('SM_Dwarf_Harbour_House_Window', [(-32, 32, 150, 230)], win)
    p = P('SM_Dwarf_Harbour_House_Corner')
    masonry(p, -HT2 / 2, 200, 0, 50, -HT2 / 2 - 4, HT2 / 2 + 4, course=50, bevr=(4, 8)); masonry(p, HT2 / 2, 200, 0, 50, -HT2 / 2 - 4, HT2 / 2 + 4, 'y', course=50, bevr=(4, 8))
    planks(p, -HT2 / 2, 200, 50, 296, -HT2 / 2, HT2 / 2 - 14, board=26)
    bx(p, 0, 0, 175, HT2 + 10, HT2 + 10, 252, TIMBER, bev=4, dax=2)
    bb(p, -HT2 / 2, HT2 / 2, HT2 / 2, 200, 50, 296, TIMBER, bev=2) if False else None
    PIECES.append((p.name, p.bm))
    # steep gable end with carved bargeboards and a beast on the ridge
    p = P('SM_Dwarf_Harbour_Gable'); rise = 300; HT3 = 64
    masonry(p, -200, 200, 0, 50, -HT3 / 2 - 4, HT3 / 2 + 4, course=50, rough=4, bevr=(4, 8))
    planks(p, -190, 190, 50, 296, -HT3 / 2, HT3 / 2 - 14, board=26)
    for x in (-186, 186): bx(p, x, -6, 175, 28, HT3 - 4, 250, TIMBER, bev=3.5, dax=1)
    bm = p.bm
    pts = [(-200, 296), (200, 296), (0, 296 + rise)]
    ga = [bm.verts.new((x, -HT3 / 2 + 14, z)) for x, z in pts]; gb = [bm.verts.new((x, HT3 / 2 - 14, z)) for x, z in pts]
    fs = [bm.faces.new(ga), bm.faces.new(gb[::-1])]
    for k in range(3): fs.append(bm.faces.new((ga[k], gb[k], gb[(k + 1) % 3], ga[(k + 1) % 3])))
    for f in fs: f.material_index = TIMBER
    for xk in range(-180, 190, 26):
        h = (rise * (1 - abs(xk) / 200)) - 14
        if h > 10: bx(p, xk, -HT3 / 2 + 8, 296 + h / 2, 22, 5, h, TIMBER, rot=(0, 0, 0), bev=1.4, dax=1)
    ang = math.atan2(rise, 200)
    for sgn in (-1, 1):
        L = math.hypot(200, rise) + 30
        bx(p, sgn * 100, -HT3 / 2 - 4, 296 + rise / 2 + 6, L, 14, 26, TIMBER, rot=(0, sgn * ang, 0), bev=3.5, dax=1)   # carved barge board
        for k in range(8):
            t = (k + 0.5) / 8; bx(p, sgn * (200 - 190 * t), -HT3 / 2 - 8, 296 + rise * t - 20, 9, 8, 22, TIMBER, rot=(0, sgn * ang, 0), bev=1.5)  # drip points
    opening_frame(p, -26, 26, 400, 470, -HT3 / 2 - 2, HT3 / 2 - 14)
    bx(p, 0, 0, 296 + rise + 8, 26, 24, 24, TIMBER, bev=4)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Ridge_Finial'); dragon_head(p, 0, 0, 1, 0.8); PIECES.append((p.name, p.bm))
    # steep shingle roof (dark wood shingles with a ridge board)
    p = P('SM_Dwarf_Roof_Shingle_Steep'); hw_ = 235; rise = 300
    tiles(p, lambda x, y: rise * (1 - abs(y) / hw_), -200, 200, -hw_, hw_, 16, 50, thick=6, m=SLATE)
    bx(p, 0, 0, rise + 6, 404, 20, 20, TIMBER, bev=3.5, dax=1)
    for sgn in (-1, 1): bx(p, 0, sgn * (hw_ + 6), 2, 404, 14, 18, TIMBER, bev=2.5, dax=2)
    ang = math.atan2(rise, hw_)
    for xs_ in (-203, 203):
        for sgn in (-1, 1):
            bx(p, xs_, sgn * hw_ / 2, rise / 2 + 6, 12, math.hypot(hw_, rise) + 26, 24, TIMBER, rot=(-sgn * ang, 0, 0), bev=3, dax=0)
    PIECES.append((p.name, p.bm))
    # ---- timber docks ----
    p = P('SM_Dwarf_Dock_Straight'); r = p.r
    for sx in (-1, 1):
        for sy in (-1, 1): bx(p, sx * 170 + r.uniform(-4, 4), sy * 84, 50, 26, 26, 110, TIMBER, rot=(r.uniform(-.03, .03), r.uniform(-.03, .03), 0), bev=3.5, dax=2)
    for y in (-84, 84): bx(p, 0, y, 78, 400, 18, 20, TIMBER, bev=2.5, dax=1)
    for i in range(14): bx(p, -186 + i * 28.6, r.uniform(-2, 2), 92, 26.5, 200, 12, TIMBER, rot=(0, r.uniform(-.015, .015), 0), bev=1.8, dax=2)
    PIECES.append((p.name, p.bm))
    p = P('SM_Dwarf_Dock_Post')
    lathe(p, 0, 0, 0, [(17, 0), (16, 40), (18, 60), (18, 130), (13, 140), (13, 150), (20, 158), (20, 170)], 10, TIMBER)
    for z in (96, 108, 120): torus(p, 0, 0, z, 18.5, 3.6, TIMBER, 12, 5)
    PIECES.append((p.name, p.bm))
    # ---- market stall with canvas awning ----
    p = P('SM_Dwarf_Market_Stall')
    for sx in (-1, 1):
        bx(p, sx * 90, -45, 100, 12, 12, 200, TIMBER, bev=2.2, dax=0); bx(p, sx * 90, 45, 80, 12, 12, 160, TIMBER, bev=2.2, dax=0)
    bx(p, 0, 0, 160, 210, 120, 6, PLASTER, rot=(0.17, 0, 0), bev=1.2) if False else None
    bx(p, 0, 0, 175, 214, 124, 5, PLASTER, rot=(-0.22, 0, 0), bev=1.0)
    for k in range(-90, 100, 30): bx(p, k, 4, 172, 3, 126, 3, TIMBER, rot=(-0.22, 0, 0), bev=0.5)
    bx(p, 0, -30, 52, 190, 40, 8, TIMBER, bev=2.2, dax=2)
    for sx in (-1, 1): bx(p, sx * 84, -30, 26, 10, 36, 52, TIMBER, bev=2, dax=1)
    PIECES.append((p.name, p.bm))
    # ---- longship, 1200 long, dragon at the bow ----
    p = P('SM_Dwarf_Longship'); bm = p.bm; N = 26; K = 12; Lh = 600
    lay = bm.loops.layers.color.new('Col') if not bm.loops.layers.color.get('Col') else bm.loops.layers.color.get('Col')
    def station(x):
        u = abs(x) / Lh
        hw_ = 92 * (max(1 - u ** 2.4, 0.0)) ** 0.7 + 3
        top = 74 + 120 * u ** 2.6
        return hw_, top
    outer = []; inner = []
    for i in range(N + 1):
        x = -Lh + 2 * Lh * i / N
        hw_, top = station(x)
        ro = []; ri = []
        for j in range(2 * K + 1):
            a = -pi / 2 + pi * j / (2 * K)
            lip = 2.5 if j % 2 else 0.0
            ro.append(bm.verts.new((x, (hw_ + lip) * sin(a), top * (1 - cos(a)) - lip * 0.4)))
            ri.append(bm.verts.new((x, (hw_ - 7) * sin(a), 6 + (top - 6) * (1 - cos(a)) * 1.0)))
        outer.append(ro); inner.append(ri)
    fs = []
    for i in range(N):
        for j in range(2 * K):
            fs.append(bm.faces.new((outer[i][j], outer[i + 1][j], outer[i + 1][j + 1], outer[i][j + 1])))
            fs.append(bm.faces.new((inner[i][j + 1], inner[i + 1][j + 1], inner[i + 1][j], inner[i][j])))
        for j in (0, 2 * K):   # gunwale rim joining outer and inner
            if j == 0: fs.append(bm.faces.new((outer[i][0], inner[i][0], inner[i + 1][0], outer[i + 1][0])))
            else: fs.append(bm.faces.new((outer[i][j], outer[i + 1][j], inner[i + 1][j], inner[i][j])))
    for ring_o, ring_i in ((outer[0], inner[0]), (outer[N], inner[N])):
        pass
    for f in fs:
        f.material_index = TIMBER
        for l in f.loops: l[lay] = (0.8 + 0.2 * ((f.index // 2) % 3) / 2,) * 3 + (1.0,)
    # deck cross-beams, keel strip, gunwale rail, thwarts
    for i in range(1, 11):
        x = -440 + i * 80; hw_, top = station(x)
        bx(p, x, 0, 54, 14, 2 * hw_ - 14, 12, TIMBER, bev=2.5, dax=0)
    bx(p, 0, 0, -2, 1190, 12, 10, TIMBER, bev=2.5, dax=1)
    for sgn in (-1, 1):
        for i in range(N):
            x0 = -Lh + 2 * Lh * i / N; x1 = -Lh + 2 * Lh * (i + 1) / N; h0, t0 = station(x0); h1, t1 = station(x1)
            bx(p, (x0 + x1) / 2, sgn * (h0 + h1) / 2, (t0 + t1) / 2 + 3, math.hypot(x1 - x0, t1 - t0) * 1.06, 10, 9, TIMBER, rot=(0, -math.atan2(t1 - t0, x1 - x0), 0), bev=2.2, dax=1) if False else None
    # mast, yard, shields
    lathe(p, -40, 0, 50, [(11, 0), (9, 200), (7, 440)], 10, TIMBER)
    bx(p, -40, 0, 420, 8, 300, 8, TIMBER, bev=2, dax=0)
    for i, x in enumerate(range(-320, 330, 70)):
        hw_, top = station(x)
        for sgn in (-1, 1): disc_y(p, x, sgn * (hw_ + 6), top * 0.92 + 12, 28, 6, BRASS if i % 2 else ROOF)
    dragon_head(p, 604, 118, 1, 1.15)
    arc_chain(p, [(-604, 118), (-640, 160), (-660, 215), (-646, 262), (-620, 280)], 14, 14, TIMBER, 3)   # stern curl
    PIECES.append((p.name, p.bm))


# ---------- assemble ----------
def uv_world(me):
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            if ax == 0: u, w = v.y, v.z
            elif ax == 1: u, w = v.x, v.z
            else: u, w = v.x, v.y
            uv.data[li].uv = (u / 100.0, w / 100.0)


def jitter(name, bm):
    r = random.Random('j' + name)
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    lo = (min(xs), min(ys), min(zs)); hi = (max(xs), max(ys), max(zs))
    for v in bm.verts:
        if not all(f.material_index == STONE for f in v.link_faces): continue
        for a in range(3):
            if v.co[a] - lo[a] > 4 and hi[a] - v.co[a] > 4: v.co[a] += r.uniform(-2.6, 2.6)


def build_scene():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    mats = {}
    cols = {'M_Dwarf_Stone': (0.21, 0.22, 0.235), 'M_Dwarf_Timber': (0.16, 0.10, 0.065), 'M_Dwarf_Roof': (0.10, 0.36, 0.33), 'M_Dwarf_Iron': (0.05, 0.05, 0.06), 'M_Dwarf_Brass': (0.75, 0.52, 0.17), 'M_Dwarf_Turf': (0.17, 0.17, 0.075), 'M_Dwarf_Plaster': (0.62, 0.60, 0.54), 'M_Dwarf_Slate': (0.13, 0.15, 0.19)}
    for nme in MATS:
        m = bpy.data.materials.new(nme); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        tc = nt.nodes.new('ShaderNodeTexCoord'); no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 7; no.inputs['Detail'].default_value = 10
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        mix.inputs['A'].default_value = (*[c * 0.55 for c in cols[nme]], 1); mix.inputs['B'].default_value = (*[min(c * 1.3, 1) for c in cols[nme]], 1)
        nt.links.new(tc.outputs['Object'], no.inputs['Vector']); nt.links.new(no.outputs['Fac'], mix.inputs['Factor'])
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
        nt.links.new(mix.outputs['Result'], mul.inputs['A']); nt.links.new(vc.outputs['Color'], mul.inputs['B'])
        nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35
        nt.links.new(no.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
        b.inputs['Roughness'].default_value = {'M_Dwarf_Iron': 0.45, 'M_Dwarf_Brass': 0.3, 'M_Dwarf_Slate': 0.55}.get(nme, 0.85)
        if nme in ('M_Dwarf_Iron', 'M_Dwarf_Brass'): b.inputs['Metallic'].default_value = 1.0
        m.diffuse_color = (*cols[nme], 1)
        mats[nme] = m
    objs = []
    for name, bm in PIECES:
        jitter(name, bm)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        for n in MATS: me.materials.append(mats[n])
        uv_world(me)
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
        except Exception: pass
        o.select_set(False); objs.append(o)
    return objs


def export(objs):
    sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
    manifest = []
    for o in objs:
        for x in objs: x.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, o.name + '.fbx'), use_selection=True, apply_unit_scale=True, global_scale=1.0,
                                 axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE' if False else 'EDGE', add_leaf_bones=False, bake_space_transform=False, object_types={'MESH'})
        d = o.dimensions; bbv = [o.matrix_world @ Vector(c) for c in o.bound_box]
        manifest.append({'name': o.name, 'size': [round(d.x, 1), round(d.y, 1), round(d.z, 1)], 'tris': len(o.data.polygons)})
    json.dump(manifest, open(os.path.join(FBX_DIR, 'manifest.json'), 'w'), indent=1)
    return manifest


def render(objs, path, res=(4000, 2500)):
    sc = bpy.context.scene
    # arrange in rows, left to right
    x = y = 0; rowh = 0; maxw = 3600 if res[0] < 4000 else 7200; gap = 260; rows = []
    cur = []
    for o in objs:
        d = o.dimensions; w = max(d.x, d.y) + 40; h = max(d.y, d.x)
        if x + w > maxw: rows.append(cur); cur = []; x = 0
        cur.append((o, w)); x += w + gap
    rows.append(cur)
    y = 0
    for row in rows:
        x = 0; rh = 0
        for o, w in row:
            bbv = [Vector(c) for c in o.bound_box]; cx = (min(v.x for v in bbv) + max(v.x for v in bbv)) / 2; cy = (min(v.y for v in bbv) + max(v.y for v in bbv)) / 2
            o.location = (x + w / 2 - cx, y - cy, 0); x += w + gap; rh = max(rh, w)
        y -= rh + gap * 0.9
    total_w = maxw; total_h = -y
    bpy.ops.mesh.primitive_plane_add(size=1, location=(maxw / 2, y / 2 + 100, -1)); g = bpy.context.object
    g.scale = (maxw * 1.4, -y * 1.6 + 2000, 1)
    gm = bpy.data.materials.new('ground'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.23, 0.26, 1); g.data.materials.append(gm)
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    allv = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mnx, mxx = min(v.x for v in allv), max(v.x for v in allv); mny, mxy = min(v.y for v in allv), max(v.y for v in allv)
    tx, ty, tz = (mnx + mxx) / 2, (mny + mxy) / 2, 150
    pitch = math.radians(56)
    cam.type = 'ORTHO'; cam.clip_start = 10; cam.clip_end = 400000
    cam.ortho_scale = max((mxx - mnx) * 1.04, ((mxy - mny) * sin(pitch) + 1000) * res[0] / res[1] * 1.04)
    D = 60000
    co.location = (tx, ty - D * sin(pitch), tz + D * cos(pitch)); co.rotation_euler = (pitch, 0, 0)
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 2.6; sun.angle = math.radians(5); so = bpy.data.objects.new('s', sun); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-35))
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.65, 0.78, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9; sc.world = w
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    try:
        sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
        bpy.ops.render.render(write_still=True)
    except Exception as e:
        print('cycles failed', e)
        sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    make_walls(); make_towers(); make_gate(); make_house(); make_clutter(); make_coast(); make_harbour()
    objs = build_scene()
    man = export(objs)
    print('pieces', len(man))
    only = [x.split('=', 1)[1] for x in argv if x.startswith('--only=')]
    if only:
        keys = only[0].split(',')
        for o in objs: o.hide_render = not any(k in o.name for k in keys)
        objs = [o for o in objs if not o.hide_render]
        name, res = 'dwarf_coast_sheet.png', (3600, 2000)
    else:
        name, res = 'dwarf_kit_sheet.png', (4000, 2500)
    if not NO_RENDER: render(objs, os.path.join(REN_DIR, name), res)
