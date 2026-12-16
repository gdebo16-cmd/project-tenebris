"""Shared helpers for the orc interior kit. Builds on the orc kit's Piece class (tools/kits/orc/orc_kit.py, draft PR 19).

Adds: ellipsoids (skulls, sacks), lathe solids (cauldrons, bowls), wavy hide/cloth sheets, and the vertex-colour bake.
Vertex colour `Col` (RGBA): R soot/grime, G worn edges, B ambient occlusion + cavity, A per-part random.
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
for cand in (os.path.join(HERE, '..', '..', 'orc'), os.path.join(HERE, 'orc_kit_src')):
    if os.path.exists(os.path.join(cand, 'orc_kit.py')):
        sys.path.insert(0, cand)
from orc_kit import *                       # Piece, get_mats, MATS, MAT_ORDER, sweep, tusk, spike, ...
from hero_house import laps, carved_post, frieze
from mathutils.bvhtree import BVHTree

# ---- material slots: Unreal names the coordinator asked for (M_OrcInt_*). Internal keys keep the orc kit's helpers working.
#      key: (slot name, dark, light, noise scale, roughness, bump, metal)
MATS.clear()
MATS.update({
    'stone':   ('M_OrcInt_Stone',   (0.05, 0.055, 0.05), (0.26, 0.27, 0.24), 2.6, 0.92, 1.1, 0.0),
    'timber':  ('M_OrcInt_Timber',  (0.03, 0.015, 0.007), (0.15, 0.08, 0.035), 5.0, 0.7, 0.8, 0.0),
    'wall':    ('M_OrcInt_Wall',    (0.035, 0.02, 0.01), (0.17, 0.095, 0.045), 5.0, 0.75, 0.8, 0.0),
    'floor':   ('M_OrcInt_Floor',   (0.03, 0.02, 0.012), (0.14, 0.09, 0.05), 4.0, 0.78, 0.7, 0.0),
    'iron':    ('M_OrcInt_Metal',   (0.015, 0.016, 0.018), (0.07, 0.07, 0.075), 9.0, 0.45, 0.3, 0.85),
    'fur':     ('M_OrcInt_Fur',     (0.12, 0.07, 0.04), (0.52, 0.36, 0.21), 14.0, 0.95, 0.9, 0.0),
    'fabric':  ('M_OrcInt_Fabric',  (0.10, 0.02, 0.015), (0.32, 0.09, 0.05), 20.0, 0.9, 0.5, 0.0),
    'bone':    ('M_OrcInt_Trim',    (0.30, 0.26, 0.19), (0.78, 0.72, 0.60), 6.0, 0.7, 0.3, 0.0),
    'pottery': ('M_OrcInt_Pottery', (0.12, 0.06, 0.03), (0.42, 0.22, 0.12), 6.0, 0.6, 0.3, 0.0),
    'glow':    ('M_OrcInt_Glow',    (0.9, 0.35, 0.05), (1.0, 0.75, 0.3), 5.0, 0.5, 0.0, 0.0),
    'foliage': ('M_OrcInt_Foliage', (0.04, 0.08, 0.02), (0.16, 0.26, 0.07), 12.0, 0.8, 0.5, 0.0),
    'straw':   ('M_OrcInt_Straw',   (0.25, 0.18, 0.06), (0.62, 0.5, 0.2), 25.0, 0.9, 0.6, 0.0),
})
MAT_ORDER[:] = list(MATS)
ALIAS = {'hide': 'fabric'}          # set by alias(): rename a material while a group of calls build (e.g. timber -> wall for plank walls)


class alias:
    def __init__(self, **kw):
        self.kw = kw
    def __enter__(self):
        self.old = dict(ALIAS)
        ALIAS.update(self.kw)
    def __exit__(self, *a):
        ALIAS.clear()
        ALIAS.update(self.old)


_quad = Piece.quad
def _aliased_quad(self, pts, mat):
    _quad(self, pts, ALIAS.get(mat, mat))
Piece.quad = _aliased_quad
_orig_hexa = Piece.hexa


def strand(P, base, tip, bend, w, mat='fur'):
    """One curved fur strand: two tapering segments bending towards `bend` (a vector) so it droops like real hair."""
    base, tip, bend = Vector(base), Vector(tip), Vector(bend)
    mid = base.lerp(tip, 0.55) + bend * 0.5
    spike(P, base, mid, w, mat)
    spike(P, mid, tip + bend, w * 0.55, mat)


def fur_patch(P, cx, cy, z, rx, ry, h=0.07, density=2600, rot=0.0, droop=0.0, mat='fur'):
    """Thick pelt: a dense field of curved, tapering strands over an oval; long in the middle, combed outwards and shorter at the edge,
    with tonal bands so it does not read as one flat colour."""
    ca, sa = math.cos(rot), math.sin(rot)
    seed = P.r.uniform(0, 60)
    for _ in range(density):
        r = math.sqrt(P.r.random())
        a = P.r.uniform(0, 6.2832)
        u, v = r * math.cos(a), r * math.sin(a)
        x, y = cx + (u * rx * ca - v * ry * sa), cy + (u * rx * sa + v * ry * ca)
        hh = h * (0.6 + 0.55 * (1 - r) + P.r.uniform(-0.15, 0.2))
        comb = Vector((u * 0.5 + P.r.uniform(-0.35, 0.35), v * 0.5 + P.r.uniform(-0.35, 0.35), 0)) * hh
        zz = z - droop * r * r
        band = 0.78 + 0.22 * noise.noise(Vector((x * 5.0, y * 5.0, seed)))
        k = P.r.uniform(0.72, 1.0) * band * (0.8 + 0.2 * (1 - r))
        P.shade = (k, k * 0.94, k * 0.86)
        strand(P, (x, y, zz), (x + comb.x * 0.6, y + comb.y * 0.6, zz + hh), Vector((comb.x * 0.5, comb.y * 0.5, -hh * 0.35)), 0.03, mat)


def fur_surface(P, cx, cy, z, rx, ry, h=0.06, rot=0.0, rings=34, segs=110, mat='fur', wob=0.12, comb=1.0, droop=0.04):
    """Sculpted pelt: a subdivided, double-sided skin over an irregular oval whose top is combed into long radial fur ridges
    (stretched noise along the strand direction), lifted in the middle and drooping to a ragged rim. Reads as plush fur at a distance
    without thousands of loose pieces."""
    ca, sa = math.cos(rot), math.sin(rot)
    seed = P.r.uniform(0, 80)
    def surf(i, j, top=True):
        a = 2 * math.pi * j / segs
        rim = 1.0 + wob * noise.noise(Vector((math.cos(a) * 1.6 + seed, math.sin(a) * 1.6, 0.3))) + 0.05 * math.sin(a * 11 + seed)
        r = i / rings
        u, v = r * rim * math.cos(a), r * rim * math.sin(a)
        x, y = cx + (u * rx * ca - v * ry * sa), cy + (u * rx * sa + v * ry * ca)
        if not top:
            return (x, y, z)
        ridge = noise.noise(Vector((a * 26.0 * comb + seed, r * 2.2, seed * 0.3)))
        ridge2 = noise.noise(Vector((a * 70.0 * comb, r * 5.0 + seed, 1.7)))
        lump = noise.noise(Vector((u * 3.0 + seed, v * 3.0, 0.9)))
        hh = h * (0.55 + 0.45 * (1 - r * r) + 0.35 * ridge + 0.18 * ridge2 + 0.2 * lump)
        zz = z + max(0.004, hh) * min(1.0, (1 - r) * 5 + 0.15) - droop * r ** 3
        return (x, y, zz)
    P._keep = True
    for i in range(rings):
        for j in range(segs):
            j2 = (j + 1) % segs
            k = 0.62 + 0.38 * (noise.noise(Vector((j * 0.9 + seed, i * 0.7, 2.0))) * 0.5 + 0.5) + 0.12 * (1 - i / rings)
            P.shade = (k, k * 0.95, k * 0.88)
            q = [surf(i, j), surf(i, j2), surf(i + 1, j2), surf(i + 1, j)]
            P.quad(q[::-1] if True else q, mat) if i < rings - 1 or True else None
    ring0 = [surf(rings, j, False) for j in range(segs)]
    P.shade = (0.5, 0.5, 0.5)
    P.quad(ring0, mat)
    P._keep = False


def fur_fringe(P, cx, cy, z, rx, ry, rot=0.0, n=90, mat='fur'):
    ca, sa = math.cos(rot), math.sin(rot)
    for k in range(n):
        a = 2 * math.pi * k / n
        u, v = math.cos(a), math.sin(a)
        x, y = cx + (u * rx * ca - v * ry * sa), cy + (u * rx * sa + v * ry * ca)
        spike(P, (x, y, z + 0.01), (x + u * 0.09 * ca, y + v * 0.09, z + 0.01 + P.r.uniform(0.0, 0.03)), 0.04, mat)


H = 3.0      # storey height: floor top to next floor top (matches SM_OrcT_Wall_Lap_* at 3 m)
T = 0.3      # plank wall thickness (room on +y, weather side on -y)


def ell(P, c, r, mat, basis=None, n=(14, 9), amp=0.0, shade=None):
    """A lumpy ellipsoid with radii r=(rx,ry,rz): skulls, sacks, stones."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=n[0], v_segments=n[1], radius=1.0)
    seed = Vector((P.r.uniform(0, 50),) * 3)
    for v in bm.verts:
        p = v.co.copy()
        w = noise.noise(p * 2.2 + seed) * amp
        v.co = Vector((p.x * r[0] * (1 + w), p.y * r[1] * (1 + w), p.z * r[2] * (1 + w)))
    M = Matrix.Translation(Vector(c))
    if basis is not None:
        ax, ay, az = [Vector(a).normalized() for a in basis]
        M = M @ Matrix(((ax.x, ay.x, az.x, 0), (ax.y, ay.y, az.y, 0), (ax.z, ay.z, az.z, 0), (0, 0, 0, 1)))
    bm.transform(M)
    if shade is not None:
        P.shade = shade
    for f in bm.faces:
        P.quad([lv.co for lv in f.verts], mat)
    bm.free()


def lathe(P, c, prof, mat, seg=20, wob=0.0, shade=None):
    """Solid of revolution about a vertical axis at c. prof = [(radius, z)] from bottom to top; closed with flat ends."""
    if shade is not None:
        P.shade = shade
    cx, cy, cz = c
    ph = [P.r.uniform(0, 6.28) for _ in prof]
    ring = []
    for (rr, z), p in zip(prof, ph):
        ring.append([(cx + rr * (1 + wob * math.sin(k * 3 + p)) * math.cos(2 * math.pi * k / seg),
                      cy + rr * (1 + wob * math.sin(k * 3 + p)) * math.sin(2 * math.pi * k / seg), cz + z) for k in range(seg)])
    for a, b in zip(ring, ring[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            P.quad([a[k], a[k2], b[k2], b[k]], mat)
    P.quad(ring[0][::-1], mat)
    P.quad(ring[-1], mat)


def hide_sheet(P, c, w, h, mat='fur', basis=None, amp=0.03, thick=0.02, nx=10, ny=10, edge=0.0, shade=None):
    """A flat wavy sheet (hide, cloth) in its own x (width) / z (height) plane, hanging toward -z, thin. Ragged lower edge if edge>0."""
    ax, ay, az = [Vector(a) for a in (basis or ((1, 0, 0), (0, 1, 0), (0, 0, 1)))]
    c = Vector(c)
    seed = P.r.uniform(0, 40)
    def pt(i, j, side):
        u = (i / nx - 0.5) * w
        v = (j / ny - 0.5) * h
        if edge and j == 0:
            v += P.r.uniform(0, edge)
        off = (noise.noise(Vector((u * 2.2, v * 2.2, seed))) * amp) + math.sin(u * 5.0) * amp * 0.6
        return c + ax * u + az * v + ay * (off + side * thick)
    if shade is not None:
        P.shade = shade
    for side, rev in ((1, False), (-1, True)):
        for i in range(nx):
            for j in range(ny):
                q = [pt(i, j, side), pt(i + 1, j, side), pt(i + 1, j + 1, side), pt(i, j + 1, side)]
                P.quad(q[::-1] if rev else q, mat)
    for i in range(nx):
        P.quad([pt(i, 0, 1), pt(i + 1, 0, 1), pt(i + 1, 0, -1), pt(i, 0, -1)], mat)
        P.quad([pt(i, ny, -1), pt(i + 1, ny, -1), pt(i + 1, ny, 1), pt(i, ny, 1)], mat)


def ring_beam(P, c, R, z, w, mat='timber', n=18, hh=None):
    """A circular timber hoop (chandelier ring, wagon-wheel)."""
    hh = hh or w
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        t = (-math.sin(a), math.cos(a), 0)
        P.blk((c[0] + R * math.cos(a), c[1] + R * math.sin(a), z), (2 * math.pi * R / n + 0.02, w, hh), mat,
              basis=(t, (math.cos(a), math.sin(a), 0), (0, 0, 1)), bevel=0.02, lump=0.004, res=0.3, wonky=0.004)


def dentils(P, a, b, w=0.07, gap=0.2, drop=0.09, mat='timber', up=(0, 0, 1)):
    """A row of small carved blocks (dentil course) hanging under the line a-b: the 'carved' look on beams, rafters and mantels."""
    a, b = Vector(a), Vector(b)
    L_ = (b - a).length
    ax = (b - a) / L_
    ay = ax.cross(Vector(up))
    if ay.length < 1e-4:
        ay = ax.cross(Vector((0, 1, 0)))
    ay.normalize()
    az = ay.cross(ax).normalized()
    n = int(L_ / gap)
    for i in range(n):
        p = a + ax * ((i + 0.5) * L_ / n) - az * drop / 2
        P.blk(p, (gap * 0.55, w, drop), mat, basis=(ax, ay, az), bevel=0.015, lump=0.003, res=0.5, wonky=0.004)


def rubble_wall(P, x0, x1, z0, z1, T_, holes=(), mat='stone', seed=3):
    """Hand-laid rubble stonework like the church-ruin stone: many small irregular stones in wandering courses, a few long throughs,
    chinking pebbles in the joints. Holes left open; stones break on their edges."""
    r = random.Random(seed + len(holes))
    z = z0
    while z < z1 - 1e-6:
        hgt = min(r.uniform(0.26, 0.5), z1 - z)
        if z1 - (z + hgt) < 0.2:
            hgt = z1 - z
        za, zb = z, z + hgt
        x = x0
        while x < x1 - 1e-6:
            ln = r.uniform(0.35, 0.95) if r.random() > 0.12 else r.uniform(1.0, 1.4)
            xb = min(x + ln, x1)
            if x1 - xb < 0.3:
                xb = x1
            xa = x
            x = xb
            for hx0, hx1, hz0, hz1 in holes:
                if za >= hz0 - 1e-6 and zb <= hz1 + 1e-6 and xb > hx0 and xa < hx1:
                    if (xa + xb) / 2 < (hx0 + hx1) / 2:
                        xb = min(xb, hx0)
                    else:
                        xa = max(xa, hx1)
            if xb - xa > 0.18:
                ba = za - (r.uniform(0, 0.06) if za > z0 + 1e-6 else 0)
                bb = zb + (r.uniform(0, 0.06) if zb < z1 - 1e-6 else 0)
                P.stone_block(xa, xb, ba, bb, T_, mat, edge=(abs(xa - x0) < 1e-6 or abs(xb - x1) < 1e-6))
        z = zb


# ---------------------------------------------------------------- panels
def panel(P, xa, xb, za, zb, inner='planks', outer='laps', stone=False):
    """One plank-wall panel between x=xa..xb, z=za..zb: core slab, lap siding on the -y (weather) face, vertical planks on the +y (room) face."""
    L = xb - xa
    if L < 0.05 or zb - za < 0.05:
        return
    cx = (xa + xb) / 2
    with alias(timber='wall'):
        P.box(xa, -T / 2, za, xb, T / 2 - 0.02, zb, 'timber', j=0.004)
        if outer == 'laps':
            laps(P, max(L - 0.02, 0.1), za, zb, 0, cx, -0.2)
        if inner == 'planks':
            planks(P, xa, xb, za, zb, T / 2)


def planks(P, xa, xb, za, zb, y, mat='timber', w=0.21):
    """Vertical boards facing +y, each slightly warped, with a dark gap between them."""
    n = max(1, int(round((xb - xa) / w)))
    bw = (xb - xa) / n
    for i in range(n):
        x = xa + (i + 0.5) * bw
        k = P.r.uniform(0.7, 1.0)
        dz = P.r.uniform(-0.01, 0.01)
        P.blk((x, y + 0.025, (za + zb) / 2 + dz), (bw - 0.014, 0.05, zb - za), mat, bevel=0.012, lump=0.003, res=0.35, wonky=0.003, chips=0.01,
              shade=(k, k, k))


def inner_trim(P, x0, x1, z0=H, base=True, rail=True, teeth=True, y=T / 2 + 0.05):
    """Skirting board, chair rail and the red tooth frieze under the ceiling on the room face."""
    if base:
        P.blk(((x0 + x1) / 2, y + 0.03, 0.1), (x1 - x0, 0.07, 0.2), 'timber', bevel=0.02, lump=0.003, res=0.5, wonky=0.003)
    if rail:
        P.blk(((x0 + x1) / 2, y + 0.04, 1.0), (x1 - x0, 0.09, 0.09), 'timber', bevel=0.025, lump=0.003, res=0.5, wonky=0.003)
    if teeth:
        P.blk(((x0 + x1) / 2, y + 0.04, z0 - 0.12), (x1 - x0, 0.1, 0.1), 'timber', bevel=0.025, lump=0.003, res=0.5, wonky=0.003)
        x = x0 + 0.18
        while x < x1 - 0.1:
            spike(P, (x, y + 0.05, z0 - 0.17), (x, y + 0.05, z0 - 0.5), 0.26, 'bone')
            x += 0.36


def pilaster(P, x, z0, z1, y=T / 2 + 0.08, w=0.26):
    h = z1 - z0
    P.blk((x, y, z0 + h / 2), (w, w * 0.8, h), 'timber', bevel=0.05, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
    for f in (0.2, 0.55):
        P.blk((x, y, z0 + h * f), (w + 0.08, w * 0.8 + 0.08, 0.09), 'timber', bevel=0.025, res=0.5)
        P.blk((x, y, z0 + h * f + 0.1), (w + 0.03, w * 0.8 + 0.03, 0.06), 'hide', bevel=0.02, res=0.5)
    for i, (ww, hh) in enumerate(((w + 0.1, 0.13), (w + 0.2, 0.13))):
        P.blk((x, y, z1 - 0.28 + i * 0.14), (ww, ww * 0.8, hh), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.005)


def opening_frame(P, x0, x1, z0, z1, sill=False, y=T / 2):
    """Timber jambs and lintel with carved ends round a rectangular opening, on both faces."""
    t = 0.14
    for s in (-1, 1):
        yy = s * (T / 2 + 0.03)
        P.blk((x0 - t / 2, yy, (z0 + z1) / 2 + t / 2), (t, 0.1, z1 - z0 + t), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.005, chips=0.015)
        P.blk((x1 + t / 2, yy, (z0 + z1) / 2 + t / 2), (t, 0.1, z1 - z0 + t), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.005, chips=0.015)
        P.blk(((x0 + x1) / 2, yy, z1 + t / 2), (x1 - x0 + 2.8 * t, 0.12, t + 0.04), 'timber', bevel=0.035, lump=0.005, res=0.5, wonky=0.006, chips=0.02)
        for sx in (-1, 1):   # horn-cut lintel ends
            P.blk(((x0 - t) if sx < 0 else (x1 + t), yy, z1 + t / 2), (0.16, 0.13, t + 0.12), 'timber', bevel=0.04, res=0.5, wonky=0.008)
        if sill:
            P.blk(((x0 + x1) / 2, yy + s * 0.04, z0 - 0.04), (x1 - x0 + 0.3, 0.2, 0.08), 'timber', bevel=0.025, lump=0.004, res=0.5, wonky=0.005)


# ---------------------------------------------------------------- vertex-colour bake
def bake_shade(ob, soot_at=None, rays=12, reach=1.1, seed=3):
    """Replace the `Col` layer with R soot, G edge wear, B occlusion+cavity, A per-part random (kept from the build)."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    for _ in range(3):                                   # more vertices on big flat faces, so the bake is smooth
        longs = [e for e in bm.edges if e.calc_length() > 0.32 and all(len(f.verts) == 4 for f in e.link_faces)]
        if not longs:
            break
        bmesh.ops.subdivide_edges(bm, edges=longs, cuts=1, use_grid_fill=True)
    bm.verts.index_update()
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    rnd = random.Random(seed)
    zs = [v.co.z for v in bm.verts]
    zmax = max(zs) if zs else 1.0
    ao, cav, soot = {}, {}, {}
    for v in bm.verts:
        n = v.normal
        if n.length < 1e-6:
            n = Vector((0, 0, 1))
        t1 = n.cross(Vector((0.3, 0.7, 0.2)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
        t2 = n.cross(t1)
        o = v.co + n * 0.05
        hit = 0
        for i in range(rays):
            a = 2 * math.pi * i / rays + 0.37
            e = 0.25 + 0.7 * ((i % 4) / 3.0)
            d = (t1 * math.cos(a) + t2 * math.sin(a)) * math.sqrt(1 - e * e) + n * e
            loc, _, _, dist = tree.ray_cast(o, d.normalized(), reach)
            if loc is not None:
                hit += 1 - dist / reach
        ao[v.index] = 1.0 - hit / rays
        nb = [e.other_vert(v).co for e in v.link_edges]
        if nb:
            mean = sum(nb, Vector()) / len(nb)
            cav[v.index] = (mean - v.co).dot(n)            # > 0 : convex edge / peak  (neighbours lie below)
        else:
            cav[v.index] = 0.0
        # soot: rises towards the ceiling, collects round the hearth
        s = 0.12 + 0.5 * max(0.0, (v.co.z - 1.6) / max(zmax - 1.6, 1.0)) if zmax > 2.0 else 0.1 + 0.2 * (1 - ao[v.index])
        if soot_at is not None:
            d = (Vector((v.co.x, v.co.y, 0)) - Vector((soot_at[0], soot_at[1], 0))).length
            s += 0.5 * max(0.0, 1 - d / soot_at[2]) * (0.5 + 0.5 * min(1, v.co.z / 1.5))
        soot[v.index] = min(1.0, s )
    for _ in range(2):                                   # smooth the vertex values over neighbours
        for d in (ao, cav, soot):
            new = {}
            for v in bm.verts:
                nb = [d[e.other_vert(v).index] for e in v.link_edges]
                new[v.index] = 0.5 * d[v.index] + 0.5 * (sum(nb) / len(nb)) if nb else d[v.index]
            d.update(new)
    col = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
    for f in bm.faces:
        for l in f.loops:
            i = l.vert.index
            a = l[col][0]                                   # per-part random from the build
            g = max(0.0, min(1.0, cav[i] * 14.0))
            l[col] = (soot[i], g, 0.25 + 0.75 * ao[i], a)
    bm.to_mesh(me)
    bm.free()
