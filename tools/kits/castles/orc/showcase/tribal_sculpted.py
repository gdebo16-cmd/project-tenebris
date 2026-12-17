"""Rebuilds the tribal-kit pieces the orc town uses with the smooth tube tusks/horns (tube_sweep.py) and the castle kit's baked vertex
colour, for the showcase only. The tribal kit itself (branch claude/project-thread-3jqhja) is untouched; this imports its scripts.
    python tribal_sculpted.py <tribal kit dir containing tribal_kit.py and orc_kit.py> <out fbx dir> [piece-substring ...]"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
kit = sys.argv[1]
sys.path.insert(0, kit)
import bpy
import tube_sweep
import orc_kit
orc_kit.sweep = tube_sweep.sweep                      # before tribal_kit / hero_house copy the name
import hero_house
hero_house.sweep = tube_sweep.sweep
import tribal_kit
tribal_kit.sweep = tube_sweep.sweep
from castle_lib import use, get_mats_for, bake, tube_sweep as _t
import castle_lib
castle_lib.sweep = tube_sweep.sweep

# ---- carved timber: grained, knotted, cracked lap boards and knotwork-carved posts (same relief method as the interior kit) ----
import math
from mathutils import Vector, noise
from carving import carve_post


def grain_sheet(P, origin, ex, ey, n, w, h, seed, res=0.025):
    """One board face as a dense displaced sheet: long grain ridges, a thick lower lap edge, knots with rings, hairline cracks, dents.
    origin/ex/ey/n as in carving.relief (ex along the board, ey up its face, n outward)."""
    r = P.r
    ex, ey, n = Vector(ex).normalized(), Vector(ey).normalized(), Vector(n).normalized()
    nx, ny = max(2, int(w / res)), max(2, int(h / res))
    sd = Vector((seed * 1.7, seed * 0.9, seed * 2.3))
    knots = [(r.uniform(0.15, 0.85) * w, r.uniform(0.25, 0.75) * h, r.uniform(0.03, 0.06)) for _ in range(r.choice((0, 1, 1, 2)))]
    cracks = [(r.uniform(0.1, 0.9) * h, r.uniform(0.2, 0.7) * w, r.uniform(0.2, 0.5) * w) for _ in range(r.choice((0, 1, 1)))]
    rows = []
    for j in range(ny + 1):
        v = h * j / ny
        row = []
        for i in range(nx + 1):
            u = w * i / nx
            warp = noise.noise(Vector((u * 1.6, v * 3.0, 0)) + sd) * 0.9
            d = 0.0032 * math.sin((v + warp * 0.03) * 2 * math.pi / 0.055 + noise.noise(Vector((u * 2.2, 0, 0)) + sd) * 2.0)    # grain ridges
            d += 0.0016 * noise.noise(Vector((u * 9, v * 40, 0)) + sd)                                                            # fine fibres
            d += 0.004 * noise.noise(Vector((u * 1.3, v * 4, 1)) + sd)                                                            # warp / wear
            d += 0.011 * (1 - v / h) ** 2                                                                                        # lap: thick lower edge
            for ku, kv, kr in knots:
                q = math.hypot(u - ku, (v - kv) * 1.4)
                if q < kr * 2.6:
                    d += 0.006 * math.cos(q / kr * math.pi * 2.0) * (1 - q / (kr * 2.6)) - (0.007 if q < kr * 0.55 else 0)
            for cv, c0, c1 in cracks:
                if c0 < u < c1:
                    d -= 0.006 * max(0.0, 1 - abs(v - cv - 0.02 * math.sin(u * 6)) / 0.006)
            e = max(0.0, min(1.0, min(u, w - u, v, h - v) / 0.02)); e = e * e * (3 - 2 * e)
            d = d * e - 0.012 * (1 - e)
            row.append(origin + ex * u + ey * v + n * (0.002 + d))
        rows.append(row)
    kb = r.uniform(0.93, 1.0)                 # one tone per board: no per-quad speckle
    P._keep = True
    for j in range(ny):
        for i in range(nx):
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            nr = (q[1] - q[0]).cross(q[3] - q[0])
            P.shade = (kb, kb, kb)
            P.quad(q if nr.dot(n) > 0 else q[::-1], 'timber')
    P._keep = False


def laps_sculpt(P, length, z0, z1, rot, cx, cy, off=0.0, tilt=7.0):
    """hero_house.laps with every board grained and worn (the plank core stays a thin block under the sheet)."""
    t = math.radians(tilt)
    ax, ay, az = Vector((1, 0, 0)), Vector((0, math.cos(t), -math.sin(t))), Vector((0, math.sin(t), math.cos(t)))
    Q = orc_kit.Piece('t', seed=int(cx * 5 + cy * 3 + z0 * 7) + 2)
    z, row = z0, 0
    while z < z1 - 0.05:
        x = -length / 2 - Q.r.uniform(0.0, 1.6)            # each course starts at a different offset: no brick bond
        h = min(0.3, z1 - z + 0.04)
        while x < length / 2 - 0.02:
            ln = Q.r.uniform(1.8, 3.6)
            if x < -length / 2:
                ln += x + length / 2; x = -length / 2
            ln = min(ln, length / 2 - x)
            if ln > 0.15:
                k = Q.r.uniform(0.9, 1.0)
                c = Vector((x + ln / 2, off, z + h / 2))
                Q.blk(tuple(c), (ln - 0.012, 0.06, h), 'timber', basis=(ax, ay, az), bevel=0.015, lump=0.004, res=1.5, wonky=0.004, chips=0.015, shade=(k, k, k))
                org = c - ax * ((ln - 0.012) / 2) - az * (h / 2) - ay * 0.03
                grain_sheet(Q, org, ax, az, -ay, ln - 0.012, h, int(x * 13 + z * 7))
            x += ln
        z += 0.26
        row += 1
    P.absorb(Q, cx, cy, rot)


def carved_post_sculpt(P, x, y, z0, z1):
    h = z1 - z0
    P.blk((x, y, z0 + h / 2), (0.32, 0.32, h), 'timber', bevel=0.06, lump=0.008, res=0.5, wonky=0.01, chips=0.03)
    carve_post(P, x, y, z0 + 0.25, z1 - 0.35, 0.16, kind='plait' if int(x * 7 + y * 3) % 2 else 'scroll', width=0.2, seed=int(x * 11 + y * 5 + z0 * 3) % 97 + 1)
    for f in (0.22, 0.5, 0.78):
        P.blk((x, y, z0 + h * f), (0.4, 0.4, 0.1), 'timber', bevel=0.03, res=0.5, wonky=0.005)
        P.blk((x, y, z0 + h * f + 0.12), (0.34, 0.34, 0.06), 'hide', bevel=0.02, res=0.5)
    for i, (w, hh) in enumerate(((0.44, 0.14), (0.52, 0.14), (0.62, 0.16))):
        P.blk((x, y, z1 - 0.3 + i * 0.15), (w, w, hh), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.006)


# ---- the rest of the timber: hewn beams, fang friezes, turned and carved gallery rails, grained deck, curled grained shingles ----
def hewn_beam(self, a, b, w, mat, up=(0, 0, 1), j=0.005, sag=0.0):
    """A hewn timber a -> b: rounded-square section, slight bow and adze roughness, blunt ends (replaces the flat box beam)."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    if L < 1e-4:
        return
    d = (b - a) / L
    ay = d.cross(Vector(up))
    if ay.length < 1e-4:
        ay = d.cross(Vector((0, 1, 0)))
    ay.normalize()
    az = d.cross(ay).normalized()
    nseg = max(2, min(7, int(L / 0.45) + 1))
    sides = 6 if w < 0.1 else 8
    seed = Vector((self.r.uniform(0, 40), self.r.uniform(0, 40), self.r.uniform(0, 40)))
    bow = self.r.uniform(-1, 1) * min(0.04, L * 0.012)
    rings = []
    for i in range(nseg + 1):
        t = i / nseg
        c = a.lerp(b, t) + ay * (bow * 4 * t * (1 - t)) - Vector((0, 0, 1)) * (sag * 4 * t * (1 - t))
        rr = w * 0.5 * (1.0 + 0.05 * noise.noise(c * 5 + seed))
        ring = []
        for k in range(sides):
            ang = 2 * math.pi * (k + 0.5) / sides
            sq = 1.0 + 0.16 * math.cos(4 * ang)                      # between round and square: hewn corners
            ring.append(c + (ay * math.cos(ang) + az * math.sin(ang)) * rr * sq * (1 + 0.06 * noise.noise(c * 14 + seed + Vector((k, 0, 0)))))
        rings.append(ring)
    for i in range(nseg):
        for k in range(sides):
            k2 = (k + 1) % sides
            sh = self.r.uniform(0.8, 1.0)
            self.shade = (sh, sh, sh)
            self.quad([rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]], mat)
    self.shade = (0.8, 0.8, 0.8)
    self.quad(rings[0][::-1], mat)
    self.quad(rings[-1], mat)
    self.shade = (1, 1, 1)


def spike_round(P, base, tip, w=0.14, mat='timber'):
    base, tip = Vector(base), Vector(tip)
    mid = base.lerp(tip, 0.5)
    tube_sweep.sweep(P, [base, mid, tip], w, 0.02, mat)


def frieze_fangs(P, x0, x1, y, z, face=-1):
    """Hide-wrapped fangs hanging from a carved fascia (was flat pyramids)."""
    x = x0 + 0.2
    k = 0
    while x < x1:
        P.blk((x, y, z + 0.06), (0.36, 0.1, 0.08), 'timber', bevel=0.03, lump=0.004, res=0.4, wonky=0.005, chips=0.01)
        out = -0.05 - 0.04 * (k % 2)
        tube_sweep.sweep(P, [(x, y, z), (x, y + out, z - 0.16), (x, y + out * 2.2, z - 0.4 - 0.05 * (k % 3))], 0.26, 0.015, 'hide')
        P.blk((x, y, z - 0.015), (0.3, 0.12, 0.03), 'bone', bevel=0.012, res=0.4)         # bone ring binding each fang
        x += 0.36
        k += 1


def lattice_rail_sculpt(P, x0, x1, y, z, h=1.0, jet=0.0):
    """Gallery rail: carved top rail (scroll relief), turned balusters, hewn X braces, sill with relief."""
    ln = x1 - x0
    xc = (x0 + x1) / 2
    P.blk((xc, y, z + h), (ln, 0.14, 0.12), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.006, chips=0.01)
    P.blk((xc, y, z + 0.1), (ln, 0.1, 0.1), 'timber', bevel=0.02, res=0.5)
    try:
        import carving
        if ln > 0.8:
            carving.carve_beam_x(P, x0 + 0.05, x1 - 0.05, y - 0.07, z + h, -1, 0.1, seed=int(abs(x0 * 5 + y * 3 + z * 7)) + 2)
    except Exception as e:
        print('rail relief skipped', e)
    n = max(2, int(ln / 0.8))
    st = ln / n
    for k in range(n + 1):
        px = x0 + k * st
        tube_sweep.sweep(P, [(px, y, z + 0.08), (px, y, z + h * 0.35), (px, y, z + h * 0.7), (px, y, z + h - 0.02)], 0.15, 0.1, 'timber')
        P.blk((px, y, z + h * 0.5), (0.17, 0.17, 0.05), 'timber', bevel=0.015, res=0.4)                      # turned collar
    for k in range(n):
        xa, xb = x0 + k * st, x0 + (k + 1) * st
        P.beam((xa, y, z + 0.1), (xb, y, z + h), 0.055, 'timber')
        P.beam((xa, y, z + h), (xb, y, z + 0.1), 0.055, 'timber')


def gallery_front_sculpt(P, W, D, door_x, dw, zs, depth=1.1):
    yf = -D / 2
    x = -W / 2 + 0.1
    while x < W / 2 - 0.1:
        wd = min(P.r.uniform(0.28, 0.34), W / 2 - x)
        y0 = yf - depth - 0.3
        P.blk((x + wd / 2, yf - depth / 2 - 0.15, zs + 0.06), (wd - 0.01, depth + 0.3, 0.14), 'timber', bevel=0.02, lump=0.004, res=0.5, wonky=0.006,
              shade=(P.r.uniform(0.75, 0.95),) * 3)
        grain_sheet(P, Vector((x, y0, zs + 0.133)), (0, 1, 0), (1, 0, 0), (0, 0, 1), depth + 0.3, wd - 0.01, int(x * 17) + 3, res=0.03)
        x += wd
    P.blk((0, yf - depth - 0.12, zs - 0.08), (W + 0.2, 0.26, 0.26), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.008)
    nb = max(2, round(W / 2.0))
    stp = W / nb
    py = yf - depth - 0.12
    for k in range(nb + 1):
        px = min(max(-W / 2 + k * stp, -W / 2 + 0.15), W / 2 - 0.15)
        if abs(px - door_x) < dw / 2 + 0.7:
            continue
        carved_post_sculpt(P, px, py, 0.0, zs - 0.1)
    for k in range(nb):
        xa, xb = -W / 2 + k * stp + 0.15, -W / 2 + (k + 1) * stp - 0.15
        if xa < door_x + dw / 2 + 0.7 and xb > door_x - dw / 2 - 0.7:
            continue
        mid = (xa + xb) / 2
        left = [(xa + (mid - xa) * (i / 6), py, zs - 0.55 + 0.7 * (i / 6) ** 1.7) for i in range(7)]
        right = [(xb - (xb - mid) * (i / 6), py, zs - 0.55 + 0.7 * (i / 6) ** 1.7) for i in range(7)]
        tube_sweep.sweep(P, left, 0.16, 0.12, 'timber')
        tube_sweep.sweep(P, right, 0.16, 0.12, 'timber')
    lattice_rail_sculpt(P, -W / 2 + 0.1, W / 2 - 0.1, py, zs + 0.13, h=1.0)
    for sx in (-1, 1):
        Q = orc_kit.Piece('t', seed=sx + 9)
        lattice_rail_sculpt(Q, 0.0, depth + 0.2, 0.0, 0.0, h=1.0)
        P.absorb(Q, sx * (W / 2 - 0.1), py, 90, zs + 0.13)


def shingle_sculpt(self, c, ax, nrm, d, w, l, mat='roof', moss=0.0, thick=1.0):
    """A roof tab as a curled, grained, chip-cornered slab (3 x 4 grid) instead of a flat 6-sided plate."""
    r = self.r
    c, ax, nrm, d = Vector(c), Vector(ax), Vector(nrm), Vector(d)
    hw, hl = w / 2, l / 2
    nw, nl = 3, 4
    curl = r.uniform(0.0, 0.035)
    tilt = r.uniform(-0.01, 0.01)
    sd = Vector((r.uniform(0, 30), r.uniform(0, 30), 0))
    cut = r.uniform(0.0, 0.07)
    top, bot = [], []
    for j in range(nl + 1):
        t = j / nl                                         # 0 head .. 1 tip
        v = hl - l * t
        rowt, rowb = [], []
        for i in range(nw + 1):
            s_ = i / nw
            u = -hw + w * s_
            if t > 0.8:
                u *= 1 - cut * (t - 0.8) * 5 * (1 if abs(s_ - 0.5) > 0.3 else 0.3)   # chipped tip corners
            out = (0.012 + 0.03 * t + curl * t * t) * thick + 0.0035 * math.sin(s_ * math.pi * 5 + sd.x) + 0.003 * noise.noise(Vector((u * 20, v * 20, 0)) + sd) + tilt * u
            base = c + ax * u + d * v
            rowt.append(base + nrm * out)
            rowb.append(base - nrm * 0.012)
        top.append(rowt); bot.append(rowb)
    sh = r.uniform(0.55, 1.0)
    self.shade = (sh, sh, sh) if r.random() > moss else (sh * 0.7, sh * 0.9, sh * 0.6)
    for j in range(nl):
        for i in range(nw):
            self.quad([top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]], mat)
    self.quad([bot[0][0], bot[nl][0], bot[nl][nw], bot[0][nw]], mat)
    for i in range(nw):
        self.quad([top[0][i], bot[0][i], bot[0][i + 1], top[0][i + 1]], mat)
        self.quad([top[nl][i + 1], bot[nl][i + 1], bot[nl][i], top[nl][i]], mat)
    for j in range(nl):
        self.quad([top[j][0], top[j + 1][0], bot[j + 1][0], bot[j][0]], mat)
        self.quad([top[j + 1][nw], top[j][nw], bot[j][nw], bot[j + 1][nw]], mat)


orc_kit.Piece.beam = hewn_beam
orc_kit.Piece.shingle = shingle_sculpt
for _m in (orc_kit, hero_house, tribal_kit):
    _m.spike = spike_round
    _m.frieze = frieze_fangs
orc_kit.lattice_rail = lattice_rail_sculpt
for _m in (orc_kit, tribal_kit):
    _m.gallery_front = gallery_front_sculpt

tribal_kit.laps = laps_sculpt
tribal_kit.carved_post = carved_post_sculpt
hero_house.laps = laps_sculpt
hero_house.carved_post = carved_post_sculpt
out = sys.argv[2]
only = sys.argv[3:]
WANT = ('House_Small', 'House_Tall', 'Longhouse', 'Watch_Tower', 'Market_Stall', 'Market_Table', 'Lantern_Post', 'Banner_Pole', 'Totem_Post', 'Well')
bpy.ops.wm.read_factory_settings(use_empty=True)
use('ext')
mats = get_mats_for('ext')
for grp, P in tribal_kit.build_all(mats):
    if not any(w in P.name for w in WANT) or (only and not any(o in P.name for o in only)):
        continue
    ob = P.build(mats)
    bake(ob, 'ext', rays=8, big=len(ob.data.polygons) > 60000)
    castle_lib.orient_open_sheets(ob)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    d = os.path.join(out, grp); os.makedirs(d, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(d, P.name + '.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z',
                             mesh_smooth_type='FACE', add_leaf_bones=False, bake_space_transform=False)
    print(P.name, len(ob.data.polygons), flush=True)
