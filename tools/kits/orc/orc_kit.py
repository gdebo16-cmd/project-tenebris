"""Orc building kit for TenebrisUE.

Run:  python orc_kit.py <fbx dir> <render dir>      (needs `pip install bpy`)
  or: blender -b -P orc_kit.py -- <fbx dir> <render dir>

Units: 1 Blender unit = 1 metre = 100 Unreal units. Grid cell = 4 m (400 uu).
Every piece sits on z = 0, pivot at the middle of its footprint (doors: at the hinge).
Material slots (map to Unreal material instances, tint with Custom Primitive Data):
  MI_Orc_Stone (0-2)  MI_Orc_Roof (3-5)  MI_Orc_Timber (6-8)  MI_Orc_Hide  MI_Orc_Iron
"""
import sys, math, random, os
import bpy, bmesh
from mathutils import Vector

CELL = 4.0
MATS = {
    'stone':  ('MI_Orc_Stone',  (0.22, 0.20, 0.18, 1), 0.9),
    'roof':   ('MI_Orc_Roof',   (0.20, 0.11, 0.07, 1), 0.85),
    'timber': ('MI_Orc_Timber', (0.12, 0.07, 0.04, 1), 0.8),
    'hide':   ('MI_Orc_Hide',   (0.35, 0.24, 0.15, 1), 0.9),
    'iron':   ('MI_Orc_Iron',   (0.12, 0.12, 0.13, 1), 0.5),
}
MAT_ORDER = list(MATS)


def get_mats():
    out = []
    for key in MAT_ORDER:
        n, col, rough = MATS[key]
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
        m.use_nodes = True
        b = m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value = col
        b.inputs['Roughness'].default_value = rough
        m.diffuse_color = col
        out.append(m)
    return out


class Piece:
    def __init__(self, name, seed=1):
        self.name = name
        self.v, self.f, self.m = [], [], []
        self.r = random.Random(seed + sum(map(ord, name)))

    def quad(self, pts, mat):
        i = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(i, i + len(pts))))
        self.m.append(MAT_ORDER.index(mat))

    def hexa(self, p, mat):
        """p = 8 points: bottom 0-3 (ccw seen from above), top 4-7."""
        for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.quad([p[i] for i in idx], mat)

    def box(self, x0, y0, z0, x1, y1, z1, mat, j=0.0, topin=0.0):
        r = self.r
        def J():
            return r.uniform(-j, j) if j else 0.0
        t = topin
        p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0 + t, y0 + t, z1), (x1 - t, y0 + t, z1), (x1 - t, y1 - t, z1), (x0 + t, y1 - t, z1)]
        p = [(a + J(), b + J(), c + (J() if c > z0 + 1e-6 else 0)) for a, b, c in p]
        self.hexa(p, mat)

    def obox(self, c, ax, ay, az, hx, hy, hz, mat, j=0.0):
        """Oriented box: centre c, unit axes, half sizes."""
        r = self.r
        c, ax, ay, az = Vector(c), Vector(ax), Vector(ay), Vector(az)
        pts = []
        for sx, sy, sz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                           (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            q = c + ax * (sx * hx) + ay * (sy * hy) + az * (sz * hz)
            if j:
                q += Vector((r.uniform(-j, j), r.uniform(-j, j), r.uniform(-j, j)))
            pts.append(q)
        self.hexa(pts, mat)

    def beam(self, a, b, w, mat, up=(0, 0, 1), j=0.005):
        a, b = Vector(a), Vector(b)
        d = b - a
        L = d.length
        ax = d / L
        up = Vector(up)
        ay = ax.cross(up)
        if ay.length < 1e-4:
            ay = ax.cross(Vector((0, 1, 0)))
        ay.normalize()
        az = ay.cross(ax).normalized()
        self.obox((a + b) / 2, ax, ay, az, L / 2, w / 2, w / 2, mat, j)

    def tri_prism(self, pts2, x0, x1, mat):
        """Prism along x of a polygon given as (y,z) list (ccw seen from +x)."""
        n = len(pts2)
        for k in range(n):
            a, b = pts2[k], pts2[(k + 1) % n]
            self.quad([(x0, *a), (x0, *b), (x1, *b), (x1, *a)], mat)
        self.quad([(x1, *p) for p in pts2], mat)
        self.quad([(x0, *p) for p in reversed(pts2)], mat)

    # --- stone -------------------------------------------------------
    def stone_block(self, xa, xb, za, zb, T, mat='stone'):
        """One full-thickness stone, y in [-T/2, T/2], rough faces on both sides."""
        r = self.r
        h = T / 2
        c = h - 0.09
        self.box(xa, -c, za, xb, c, zb, mat)
        for s in (1, -1):
            i = 0.03
            yb = s * (h - 0.09)
            yt = s * (h - 0.01 + r.uniform(0, 0.05))
            def pt(x, z, y):
                return (x, y, z)
            base = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
            top = [(xa + i, za + i), (xb - i, za + i), (xb - i, zb - i), (xa + i, zb - i)]
            top = [(x + r.uniform(-.012, .012), z + r.uniform(-.012, .012)) for x, z in top]
            yts = [yt + r.uniform(-.015, .015) for _ in top]
            for k in range(4):
                k2 = (k + 1) % 4
                q = [pt(*base[k], yb), pt(*base[k2], yb), pt(*top[k2], yts[k2]), pt(*top[k], yts[k])]
                self.quad(q if s > 0 else q[::-1], mat)
            q = [pt(*top[k], yts[k]) for k in range(4)]
            self.quad(q if s > 0 else q[::-1], mat)

    def stone_wall(self, x0, x1, z0, z1, T, holes=(), mat='stone', bond=0.0):
        """Courses of rough stone filling x0..x1 (flush at the ends), z0..z1.
        holes = [(hx0, hx1, hz0, hz1)] left open (courses break on their edges)."""
        r = self.r
        zs = {z0, z1}
        for hx0, hx1, hz0, hz1 in holes:
            zs |= {hz0, hz1}
        zs = sorted(z for z in zs if z0 - 1e-6 <= z <= z1 + 1e-6)
        edges = [zs[0]]
        for z in zs[1:]:
            while z - edges[-1] > 0.46:
                edges.append(edges[-1] + r.uniform(0.28, 0.42) if z - edges[-1] > 0.75 else (edges[-1] + z) / 2)
            if z - edges[-1] > 1e-6:
                edges.append(z)
        for ci in range(len(edges) - 1):
            za, zb = edges[ci], edges[ci + 1]
            zc = (za + zb) / 2
            x = x0
            first = True
            while x < x1 - 1e-6:
                ln = r.uniform(0.45, 0.95) if not first else r.uniform(0.2, 0.7)
                first = False
                xb = min(x + ln, x1)
                if x1 - xb < 0.3:
                    xb = x1
                xa = x
                x = xb
                for hx0, hx1, hz0, hz1 in holes:
                    if hz0 - 1e-6 <= za and zb <= hz1 + 1e-6 and xb > hx0 and xa < hx1:
                        if (xa + xb) / 2 < (hx0 + hx1) / 2:
                            xb = min(xb, hx0)
                        else:
                            xa = max(xa, hx1)
                if xb - xa > 0.12:
                    self.stone_block(xa, xb, za, zb, T, mat)

    # --- merlons / frames -------------------------------------------
    def merlons(self, x0, x1, y0, y1, z, h=0.75, w=0.9, gap=0.6, mat='stone'):
        n = int((x1 - x0 + gap) // (w + gap))
        span = n * w + (n - 1) * gap
        s = (x1 - x0 - span) / 2 + x0
        for k in range(n):
            a = s + k * (w + gap)
            self.box(a, y0, z, a + w, y1, z + h, 'stone', j=0.012, topin=0.07)

    def frame(self, x0, x1, z0, z1, T, mat='timber', t=0.2):
        """Timber surround for a rectangular opening (posts + lintel)."""
        h = T / 2
        for s in (1, -1):
            yy0, yy1 = (h - 0.02, h + 0.1) if s > 0 else (-h - 0.1, -h + 0.02)
            self.box(x0 - t, yy0, z0, x0, yy1, z1 + t, mat, j=0.006)
            self.box(x1, yy0, z0, x1 + t, yy1, z1 + t, mat, j=0.006)
            self.box(x0 - t, yy0, z1, x1 + t, yy1, z1 + t, mat, j=0.006)

    # --- build -------------------------------------------------------
    def build(self, mats, shade_smooth=False):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        me.update()
        for m in mats:
            me.materials.append(m)
        for p, mi in zip(me.polygons, self.m):
            p.material_index = mi
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        # bevel timber and iron edges
        tim = {MAT_ORDER.index('timber'), MAT_ORDER.index('iron')}
        edges = [e for e in bm.edges if e.link_faces and all(f.material_index in tim for f in e.link_faces) and e.calc_length() > 0.08]
        if edges:
            try:
                bmesh.ops.bevel(bm, geom=edges, offset=0.02, segments=1, affect='EDGES')
            except Exception:
                pass
        # world-aligned box UVs, 1 uv unit = 1 metre
        uv = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                p = l.vert.co
                l[uv].uv = ((p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y))
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = shade_smooth
        return ob


# =====================================================================
# Pieces
# =====================================================================
WT = 1.6        # fortification wall thickness
WH = 3.3        # wall body height; merlons bring it to 4.05
HT = 0.9        # house wall thickness


def merl_top(P, x0, x1, T, outer=1):
    P.merlons(x0, x1, outer * (T / 2 - 0.5) if outer > 0 else -T / 2, T / 2 if outer > 0 else -(T / 2 - 0.5), WH)


def wall_straight(name='SM_Orc_Wall_Straight'):
    P = Piece(name)
    P.stone_wall(-2, 2, 0, WH, WT)
    P.merlons(-2, 2, WT / 2 - 0.5, WT / 2, WH)
    P.box(-2, -WT / 2 + 0.02, WH - 0.001, 2, WT / 2 - 0.55, WH + 0.04, 'timber', j=0.004)  # plank walk edge
    return P


def wall_corner():
    P = Piece('SM_Orc_Wall_Corner')
    # arm along +x (from centre), arm along +y, joined by a square pier
    h = WT / 2
    P.stone_wall(h, 2, 0, WH, WT)                      # +x arm
    P.merlons(h, 2, h - 0.5, h, WH, w=0.8, gap=0.5)
    # +y arm: build along x then rotate by hand (swap x/y) via temp piece
    Q = Piece('tmp', seed=7)
    Q.stone_wall(h, 2, 0, WH, WT)
    Q.merlons(h, 2, h - 0.5, h, WH, w=0.8, gap=0.5)
    P.v += [(-y, x, z) for x, y, z in Q.v]
    P.v = P.v
    base = len(P.v) - len(Q.v)
    P.f += [tuple(i + base for i in f) for f in Q.f]
    P.m += Q.m
    # corner pier, taller with a heavy timber cap
    P.stone_wall(-h, h, 0, WH, 2 * h)
    P.box(-h - 0.05, -h - 0.05, WH, h + 0.05, h + 0.05, WH + 0.3, 'timber', j=0.01)
    P.box(-h + 0.1, -h + 0.1, WH + 0.3, h - 0.1, h - 0.1, WH + 0.55, 'roof', topin=0.2)
    return P


def wall_end():
    P = Piece('SM_Orc_Wall_End')
    P.stone_wall(-2, 2, 0, WH, WT)
    P.merlons(-2, 1.0, WT / 2 - 0.5, WT / 2, WH)
    for s in (-1, 1):
        P.box(1.0 + 0.0, s * 0.3 - 0.2, 0, 1.4, s * 0.3 + 0.2, 0.01, 'stone')
    # buttress pier at the free end
    P.box(1.4, -WT / 2 - 0.2, 0, 2.0, WT / 2 + 0.2, WH + 0.6, 'stone', j=0.015, topin=0.05)
    return P


def wall_hoarded():
    P = Piece('SM_Orc_Wall_Hoarded')
    P.stone_wall(-2, 2, 0, WH, WT)
    # timber gallery on top: posts, plates, boards, shingle shed roof
    for x in (-1.95, -0.65, 0.65, 1.95):
        x = max(min(x, 1.9), -1.9)
        P.box(x - 0.1, -0.7, WH, x + 0.1, -0.5, WH + 1.8, 'timber', j=0.01)
        P.box(x - 0.1, 0.5, WH, x + 0.1, 0.7, WH + 2.2, 'timber', j=0.01)
        P.beam((x, -0.6, WH + 1.8), (x, 0.6, WH + 2.2), 0.18, 'timber')
    P.box(-2, -0.75, WH + 1.55, 2, -0.45, WH + 1.8, 'timber', j=0.006)
    P.box(-2, 0.45, WH + 2.0, 2, 0.75, WH + 2.25, 'timber', j=0.006)
    for k in range(7):                                       # board wall, with firing slits
        zz = WH + 0.05 + k * 0.23
        if k in (3, 4):
            for a, b in ((-2, -1.3), (-0.7, 0.7), (1.3, 2)):
                P.box(a, 0.62, zz, b, 0.7, zz + 0.22, 'timber', j=0.004)
        else:
            P.box(-2, 0.62, zz, 2, 0.7, zz + 0.22, 'timber', j=0.004)
    for k in range(10):                                      # shingle shed roof
        t = k / 9
        P.obox((0, -0.95 + t * 1.9, WH + 1.65 + t * 0.7), (1, 0, 0), (0, 1, 0.0), (0, 0, 1), 2.05, 0.42, 0.03, 'roof', j=0.01)
    return P


def stairs_straight(rise=2.0, name='SM_Orc_Stair_Straight'):
    P = Piece(name)
    n = int(rise / 0.25)
    run = CELL / n
    for k in range(n):
        P.stone_block(-2 + k * run, -2 + (k + 1) * run, 0, (k + 1) * rise / n, 1.6)
    # side checks
    for s in (-1, 1):
        P.box(-2, s * 0.8 - (0.0 if s < 0 else 0.15), 0, 2, s * 0.8 + (0.15 if s < 0 else 0.0), 0.3 + rise, 'stone', j=0.01, topin=0.02)
    return P


def landing(h=2.0):
    P = Piece('SM_Orc_Landing_4x4x2')
    P.stone_wall(-2, 2, 0, h, 4.0)
    P.box(-2, -2, h, 2, 2, h + 0.08, 'timber', j=0.002)
    return P


def add_rot(P, Q, cx, cy, rot, dz=0.0):
    """Copy piece Q into P, turned `rot` degrees about z and moved to (cx, cy)."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P.v += [(x * ca - y * sa + cx, x * sa + y * ca + cy, z + dz) for x, y, z in Q.v]
    b = len(P.v) - len(Q.v)
    P.f += [tuple(i + b for i in f) for f in Q.f]
    P.m += Q.m


def tower_square(kind):
    names = {'base': 'SM_Orc_Tower_Base', 'door': 'SM_Orc_Tower_Base_Door', 'mid': 'SM_Orc_Tower_Mid', 'top': 'SM_Orc_Tower_Top'}
    P = Piece(names[kind])
    H = 4.0
    door = [(-0.9, 0.9, 0, 2.4), (-0.75, 0.75, 2.4, 2.9), (-0.55, 0.55, 2.9, 3.25)]   # corbelled arch
    slit = [(-0.12, 0.12, 1.2, 2.7)]
    front = door if kind == 'door' else slit if kind == 'mid' else []
    side = slit if kind in ('mid', 'top') else []
    # four 1 m thick walls forming a ring: front/back span the full width, sides fit between
    Q = Piece('t', seed=1); Q.stone_wall(-2, 2, 0, H, 1.0, holes=front); add_rot(P, Q, 0, -1.5, 0)
    Q = Piece('t', seed=2); Q.stone_wall(-2, 2, 0, H, 1.0, holes=[]);    add_rot(P, Q, 0, 1.5, 0)
    Q = Piece('t', seed=3); Q.stone_wall(-1, 1, 0, H, 1.0, holes=[]);    add_rot(P, Q, -1.5, 0, 90)
    Q = Piece('t', seed=4); Q.stone_wall(-1, 1, 0, H, 1.0, holes=[]);    add_rot(P, Q, 1.5, 0, 90)
    if kind == 'door':
        Q = Piece('t', seed=5); Q.frame(-0.9, 0.9, 0, 2.4, 1.0); add_rot(P, Q, 0, -1.5, 0)
    for k in range(4):   # tie beams under the floor above
        P.box(-1.0, -1.0 + k * 0.55 - 0.1, H - 0.4, 1.0, -1.0 + k * 0.55 + 0.1, H - 0.2, 'timber', j=0.006)
    if kind == 'top':
        P.box(-1.0, -1.0, H - 0.2, 1.0, 1.0, H, 'timber')
        Q = Piece('t', seed=6)
        Q.merlons(-2, 2, 1.5, 2.0, 0, h=0.8, w=0.8, gap=0.55)
        add_rot(P, Q, 0, 0, 0, H); add_rot(P, Q, 0, 0, 180, H)
        Q = Piece('t', seed=7)
        Q.merlons(-1.5, 1.5, 1.5, 2.0, 0, h=0.8, w=0.8, gap=0.55)
        add_rot(P, Q, 0, 0, 90, H); add_rot(P, Q, 0, 0, 270, H)
    return P


def tower_roof():
    P = Piece('SM_Orc_Tower_Roof_Hip')
    oh = 0.7
    half = 2 + oh
    ht = 3.6
    # shingle rows on four planes
    pyramid(P, half, ht, 0.02)
    # timber wall plate under the eaves
    P.box(-2.1, -2.1, 0, 2.1, -1.9, 0.3, 'timber', j=0.005)
    P.box(-2.1, 1.9, 0, 2.1, 2.1, 0.3, 'timber', j=0.005)
    P.box(-2.1, -1.9, 0, -1.9, 1.9, 0.3, 'timber', j=0.005)
    P.box(1.9, -1.9, 0, 2.1, 1.9, 0.3, 'timber', j=0.005)
    P.beam((0, 0, ht - 0.1), (0, 0, ht + 1.4), 0.18, 'timber')
    P.box(-0.35, -0.35, ht + 1.0, 0.35, 0.35, ht + 1.12, 'iron')
    return P


def pyramid(P, half, ht, z0):
    # solid volume
    apex = (0, 0, ht)
    c = [(-half, -half, z0), (half, -half, z0), (half, half, z0), (-half, half, z0)]
    for k in range(4):
        P.quad([c[k], c[(k + 1) % 4], apex], 'timber')
    P.quad(c[::-1], 'timber')
    S = math.hypot(half, ht)
    rows = int(S / 0.38)
    r = P.r
    for side in range(4):
        ang = side * math.pi / 2
        ca, sa = math.cos(ang), math.sin(ang)
        def rot(x, y):
            return (x * ca - y * sa, x * sa + y * ca)
        up = Vector((0, 0, 1))
        sdir = Vector((0, ht, half)).normalized() * -1  # placeholder (overwritten below)
        # in side-local frame: eave at y=-half going up toward +y,z
        d = Vector((0, half, ht)).normalized()                   # up-slope
        nrm = Vector((0, -ht, half)).normalized()                # outward normal
        for k in range(rows):
            t = k * 0.38 + 0.19
            frac = 1 - t / S
            w = half * frac
            if w < 0.2:
                continue
            x = -w
            while x < w - 0.05:
                sw = r.uniform(0.26, 0.38)
                x1 = min(x + sw, w)
                xm = (x + x1) / 2
                base = Vector((xm, -half * frac if False else -half + (half * t / S) * 1.0, 0))
                # point on slope
                y = -half + t * (half / S)
                z = z0 + t * (ht / S)
                cen = Vector((xm, y, z)) + nrm * 0.03
                ax = Vector((1, 0, 0))
                cw = rotv(cen, ca, sa)
                P.obox(cw, rotv(ax, ca, sa), rotv(nrm, ca, sa), rotv(d, ca, sa), (x1 - x) / 2 - 0.006, 0.03, 0.26, 'roof', j=0.008)
                x = x1


def rotv(v, ca, sa):
    return Vector((v[0] * ca - v[1] * sa, v[0] * sa + v[1] * ca, v[2]))


def roof_gable(W, D, name, oh=0.6, pitch=42, hall=False):
    """Roof on a W x D footprint (ridge along x). Pivot: centre, at the wall top."""
    P = Piece(name)
    r = P.r
    hd = D / 2 + oh
    hw = W / 2 + 0.4
    rise = (D / 2 + oh) * math.tan(math.radians(pitch))
    ht = rise - oh * math.tan(math.radians(pitch)) * 0
    ez = -0.3
    # solid roof volume
    poly = [(-hd, ez), (0, ez + rise), (hd, ez), (hd - 0.15, 0.0), (-hd + 0.15, 0.0)]
    poly = [(-hd, ez), (-hd + 0.0, ez), (-(D / 2), 0.0), (D / 2, 0.0), (hd, ez), (0, ez + rise)]
    P.tri_prism(poly[::-1] if False else [(-hd, ez), (0, ez + rise), (hd, ez), (D / 2, 0.0), (-D / 2, 0.0)], -hw, hw, 'timber')
    # shingles on both slopes
    S = math.hypot(hd, rise)
    d = Vector((0, hd, rise)).normalized()
    for side in (1, -1):
        dd = Vector((0, side * d.y, d.z))
        nn = Vector((0, -side * -d.z * -1, 0))
        nrm = Vector((0, side * rise, hd)).normalized()
        rows = int(S / 0.4)
        for k in range(rows):
            t = k * 0.4 + 0.2
            y = side * (hd - t * hd / S)
            z = ez + t * rise / S
            x = -hw
            off = 0.0 if k % 2 else 0.17
            x += off
            while x < hw - 0.05:
                sw = r.uniform(0.27, 0.4)
                x1 = min(x + sw, hw)
                if x1 - x > 0.08:
                    cen = Vector(((x + x1) / 2, y, z)) + nrm * 0.03
                    P.obox(cen, (1, 0, 0), nrm, Vector((0, -side * hd, rise)).normalized(), (x1 - x) / 2 - 0.006, 0.03, 0.27, 'roof', j=0.008)
                x = x1
    # ridge cap
    P.box(-hw - 0.1, -0.12, ez + rise - 0.05, hw + 0.1, 0.12, ez + rise + 0.2, 'timber', j=0.006)
    # eave fascia boards
    for s in (1, -1):
        P.box(-hw, s * hd - 0.05 if s > 0 else -hd - 0.05, ez - 0.14, hw, s * hd + 0.05 if s > 0 else -hd + 0.05, ez + 0.12, 'timber', j=0.004)
    # upswept ridge ends (bargeboard 'horns'), gentle curve
    for s in (1, -1):
        prev = Vector((s * (hw + 0.1), 0, ez + rise + 0.07))
        for k in range(1, 6):
            t = k / 5
            nxt = Vector((s * (hw + 0.1 + 0.55 * t), 0, ez + rise + 0.07 + 0.75 * t * t))
            P.beam(prev, nxt, 0.22 * (1 - 0.55 * t) + 0.06, 'timber')
            prev = nxt
    # smoke louver on halls
    if hall:
        z0 = ez + rise
        for dx in (-0.3, 0.3):
            P.box(dx - 0.06, -0.45, z0, dx + 0.06, 0.45, z0 + 0.5, 'timber', j=0.004)
        P.box(-0.55, -0.55, z0 + 0.5, 0.55, 0.55, z0 + 0.65, 'roof', topin=0.15)
    return P


def house_shell(W, D, name, door_x=0.0, windows=(), hall=False):
    """Hollow stone shell, 4 m tall, pivot centre, z=0. Door on the front (y = -D/2)."""
    P = Piece(name)
    H = 4.0
    T = HT
    dw = 1.0 if not hall else 1.6
    dh = 2.5 if not hall else 3.3
    front_holes = [(door_x - dw / 2, door_x + dw / 2, 0, dh * 0.8),
                   (door_x - dw / 2 + 0.15, door_x + dw / 2 - 0.15, dh * 0.8, dh)]
    for wx in windows:
        front_holes.append((wx - 0.35, wx + 0.35, 1.5, 2.5))
    back_holes = [(wx - 0.35, wx + 0.35, 1.5, 2.5) for wx in windows]
    def wall(length, holes, cx, cy, rot):
        Q = Piece('t', seed=int(cx * 3 + cy * 5 + length) + 9)
        Q.stone_wall(-length / 2, length / 2, 0, H, T, holes=holes)
        for hx0, hx1, hz0, hz1 in holes:
            pass
        ca, sa = (1, 0) if rot == 0 else (0, 1)
        P.v += [(x * ca - y * sa + cx, x * sa + y * ca + cy, z) for x, y, z in Q.v]
        b = len(P.v) - len(Q.v)
        P.f += [tuple(i + b for i in f) for f in Q.f]
        P.m += Q.m
    wall(W, front_holes, 0, -D / 2 + T / 2, 0)
    wall(W, back_holes, 0, D / 2 - T / 2, 0)
    wall(D - 2 * T, [], -W / 2 + T / 2, 0, 90)
    wall(D - 2 * T, [], W / 2 - T / 2, 0, 90)
    # door frame and lintel beam in front; window shutters/sills
    yf = -D / 2
    P.box(door_x - dw / 2 - 0.2, yf - 0.1, 0, door_x - dw / 2, yf + T + 0.02, dh + 0.2, 'timber', j=0.006)
    P.box(door_x + dw / 2, yf - 0.1, 0, door_x + dw / 2 + 0.2, yf + T + 0.02, dh + 0.2, 'timber', j=0.006)
    P.box(door_x - dw / 2 - 0.2, yf - 0.12, dh, door_x + dw / 2 + 0.2, yf + T + 0.02, dh + 0.2, 'timber', j=0.006)
    for wx in windows:
        for yy in (yf, D / 2 - T):
            P.box(wx - 0.5, yy - 0.06, 1.4, wx + 0.5, yy + T + 0.06, 1.5, 'stone', j=0.01)    # sill
            P.box(wx - 0.45, yy - 0.08, 2.5, wx + 0.45, yy + T + 0.08, 2.75, 'timber', j=0.006)
    # top plate (the roof rests on it)
    P.box(-W / 2 - 0.05, -D / 2 - 0.05, H, W / 2 + 0.05, -D / 2 + 0.2, H + 0.18, 'timber', j=0.005)
    P.box(-W / 2 - 0.05, D / 2 - 0.2, H, W / 2 + 0.05, D / 2 + 0.05, H + 0.18, 'timber', j=0.005)
    if hall:  # buttress piers on the long walls
        for k in range(1, int(W // 4)):
            x = -W / 2 + k * 4
            for s in (-1, 1):
                y0, y1 = (-D / 2 - 0.5, -D / 2 + 0.05) if s < 0 else (D / 2 - 0.05, D / 2 + 0.5)
                P.box(x - 0.35, y0, 0, x + 0.35, y1, H - 0.4, 'stone', j=0.02, topin=0.12)
    return P


def floor_slab():
    P = Piece('SM_Orc_Floor_Plank_4x4')
    for k in range(10):
        w = 0.4
        P.box(-2 + k * w, -2, -0.02, -2 + (k + 1) * w - 0.012, 2, 0.12, 'timber', j=0.004)
    for y in (-1.2, 1.2):
        P.box(-2, y - 0.12, -0.3, 2, y + 0.12, -0.02, 'timber')
    return P


def hall_arch():
    """A timber bent for the great hall: two posts and a curved cruck-like arch across 8 m."""
    P = Piece('SM_Orc_Hall_Arch_8m')
    for s in (-1, 1):
        P.box(s * 3.8 - 0.25, -0.25, 0, s * 3.8 + 0.25, 0.25, 3.8, 'timber', j=0.01)
        P.box(s * 3.8 - 0.4, -0.4, 0, s * 3.8 + 0.4, 0.4, 0.5, 'stone', j=0.01, topin=0.06)
    prev = Vector((-3.8, 0, 3.7))
    for k in range(1, 13):
        t = k / 12
        x = -3.8 + 7.6 * t
        z = 3.7 + 1.9 * math.sin(math.pi * t) ** 0.85
        nxt = Vector((x, 0, z))
        P.beam(prev, nxt, 0.36, 'timber', up=(0, 1, 0))
        prev = nxt
    P.beam((-1.2, 0, 4.6), (1.2, 0, 4.6), 0.2, 'timber')
    return P


def gatehouse():
    """Gatehouse 8 wide x 4 deep x 4 tall with a corbelled-arch passage; set a wall-top on it."""
    P = Piece('SM_Orc_Gatehouse')
    holes = []
    z = 0.0
    wd = 1.7
    steps = [(0, 2.4, 1.7), (2.4, 2.9, 1.6), (2.9, 3.3, 1.35), (3.3, 3.65, 0.95)]
    for a, b, hw in steps:
        holes.append((-hw, hw, a, b))
    Q = Piece('t', seed=88)
    Q.stone_wall(-4, 4, 0, 4.0, 4.0, holes=holes)
    P.v += Q.v
    P.f += Q.f
    P.m += Q.m
    for s in (-1, 1):                 # heavy timber frame at both faces
        y0, y1 = (2.0 - 0.02, 2.14) if s > 0 else (-2.14, -2.0 + 0.02)
        P.box(-1.9, y0, 0, -1.7, y1, 2.55, 'timber', j=0.006)
        P.box(1.7, y0, 0, 1.9, y1, 2.55, 'timber', j=0.006)
        P.box(-1.9, y0, 2.4, 1.9, y1, 2.6, 'timber', j=0.006)
    for k in range(7):                # ceiling beams across the passage
        P.box(-1.6, -2 + 0.3 + k * 0.55 - 0.12, 3.55, 1.6, -2 + 0.3 + k * 0.55 + 0.12, 3.75, 'timber', j=0.006)
    P.stone_wall(-4, 4, 4.0, 4.0 + 0.001, 4.0)
    P.merlons(-4, 4, 1.5, 2.0, 4.0, h=0.75, w=1.0, gap=0.7)
    P.merlons(-4, 4, -2.0, -1.5, 4.0, h=0.75, w=1.0, gap=0.7)
    return P


def gate_doors():
    """Two leaves, pivot at the hinge line (middle of the opening, bottom). Closed."""
    P = Piece('SM_Orc_Gate_Doors')
    for s in (-1, 1):
        x0 = 0.02 if s > 0 else -1.62
        for k in range(8):
            xa = x0 + k * 0.2
            P.box(xa, -0.15, 0, xa + 0.19, 0.15, 2.35 + (0.0 if k % 2 else 0.04), 'timber', j=0.006)
        for z in (0.5, 1.2, 1.9):
            P.box(x0, -0.2, z, x0 + 1.6, 0.2, z + 0.16, 'iron', j=0.004)
        P.box(x0 + (1.2 if s > 0 else 0.25), -0.24, 1.1, x0 + (1.3 if s > 0 else 0.35), 0.24, 1.2, 'iron')
    return P


def barrel():
    P = Piece('SM_Orc_Barrel')
    n = 12
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        prof = [(0.0, 0.34), (0.2, 0.39), (0.45, 0.43), (0.7, 0.39), (0.9, 0.34)]
        for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
            P.quad([(r0 * math.cos(a0), r0 * math.sin(a0), z0), (r0 * math.cos(a1), r0 * math.sin(a1), z0),
                    (r1 * math.cos(a1), r1 * math.sin(a1), z1), (r1 * math.cos(a0), r1 * math.sin(a0), z1)], 'timber')
        P.quad([(0.3 * math.cos(a1), 0.3 * math.sin(a1), 0.9), (0.3 * math.cos(a0), 0.3 * math.sin(a0), 0.9), (0, 0, 0.9)], 'timber')
    for z, rr in ((0.15, 0.4), (0.7, 0.4)):
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            P.quad([(rr * math.cos(a0), rr * math.sin(a0), z), (rr * math.cos(a1), rr * math.sin(a1), z),
                    (rr * math.cos(a1) * 1.02, rr * math.sin(a1) * 1.02, z + 0.07), (rr * math.cos(a0) * 1.02, rr * math.sin(a0) * 1.02, z + 0.07)], 'iron')
    return P


def crate():
    P = Piece('SM_Orc_Crate')
    P.box(-0.4, -0.4, 0, 0.4, 0.4, 0.8, 'timber', j=0.008)
    for x in (-0.42, 0.34):
        for y in (-0.42, 0.34):
            P.box(x, y, 0, x + 0.08, y + 0.08, 0.8, 'timber', j=0.004)
    P.box(-0.43, -0.43, 0.36, 0.43, 0.43, 0.44, 'iron')
    return P


def hide_rack():
    P = Piece('SM_Orc_Hide_Rack')
    for x in (-1.0, 1.0):
        P.box(x - 0.08, -0.08, 0, x + 0.08, 0.08, 2.1, 'timber', j=0.006)
        P.beam((x, -0.5, 0), (x, 0, 1.6), 0.08, 'timber')
        P.beam((x, 0.5, 0), (x, 0, 1.6), 0.08, 'timber')
    P.box(-1.1, -0.06, 1.95, 1.1, 0.06, 2.1, 'timber', j=0.005)
    for x0, x1, z0 in ((-0.85, -0.1, 0.55), (0.1, 0.85, 0.7)):
        P.box(x0, -0.015, z0, x1, 0.015, 1.95, 'hide', j=0.03)
    return P


def weapon_rack():
    P = Piece('SM_Orc_Weapon_Rack')
    for x in (-0.9, 0.9):
        P.box(x - 0.07, -0.25, 0, x + 0.07, -0.11, 1.6, 'timber', j=0.006)
        P.box(x - 0.07, 0.11, 0, x + 0.07, 0.25, 1.6, 'timber', j=0.006)
    for z in (0.6, 1.2):
        P.box(-0.95, -0.04, z, 0.95, 0.04, z + 0.07, 'timber', j=0.004)
    for k, x in enumerate((-0.6, -0.2, 0.2, 0.6)):
        P.beam((x, 0, 0.2), (x + 0.05, 0.0, 1.9), 0.05, 'timber', up=(0, 1, 0))
        P.box(x - 0.06, -0.02, 1.85, x + 0.07, 0.02, 2.05, 'iron')
    return P


def fire_pit():
    P = Piece('SM_Orc_Fire_Pit')
    n = 10
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = 0.9 * math.cos(a), 0.9 * math.sin(a)
        P.box(x - 0.2, y - 0.17, 0, x + 0.2, y + 0.17, 0.32, 'stone', j=0.04, topin=0.04)
    P.box(-0.5, -0.04, 0.05, 0.5, 0.04, 0.18, 'timber', j=0.01)
    P.box(-0.04, -0.5, 0.05, 0.04, 0.5, 0.18, 'timber', j=0.01)
    return P


def fence():
    P = Piece('SM_Orc_Fence_Timber_4')
    for x in (-1.95, 0.0, 1.95):
        P.box(x - 0.1, -0.1, 0, x + 0.1, 0.1, 1.45, 'timber', j=0.01, topin=0.03)
    for z in (0.45, 0.95):
        P.box(-2, -0.05, z, 2, 0.05, z + 0.14, 'timber', j=0.008)
    return P


def bench():
    P = Piece('SM_Orc_Bench')
    P.box(-0.9, -0.2, 0.45, 0.9, 0.2, 0.55, 'timber', j=0.005)
    for x in (-0.7, 0.7):
        P.box(x - 0.08, -0.14, 0, x + 0.08, 0.14, 0.45, 'timber', j=0.006)
    return P


def firewood():
    P = Piece('SM_Orc_Firewood_Stack')
    r = P.r
    for row in range(5):
        for k in range(7 - row // 2 * 0):
            x = -0.9 + k * 0.27 + (0.13 if row % 2 else 0)
            if x > 0.95:
                continue
            P.box(x - 0.12, -0.3, row * 0.22, x + 0.12, 0.3, row * 0.22 + 0.21, 'timber', j=0.01, topin=0.02)
    return P


# =====================================================================
def sheet(objs, outdir, w=2400, h=1500):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = 24
    scn.cycles.device = 'CPU'
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.render.filepath = os.path.join(outdir, 'orc_kit_sheet.png')
    world = bpy.data.worlds.new('w') if not scn.world else scn.world
    scn.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.72, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 0.45
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=300, location=(30, 20, -0.02))
    g = bpy.context.object
    gm = bpy.data.materials.new('g')
    gm.diffuse_color = (0.25, 0.27, 0.2, 1)
    gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.25, 0.27, 0.2, 1)
    g.data.materials.append(gm)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 66
    cam.location = (31, -58, 60)
    cam.rotation_euler = (math.radians(55), 0, 0)
    scn.view_settings.view_transform = 'Standard'
    scn.camera = cam
    bpy.ops.render.render(write_still=True)


def main(fbxdir, rdir):
    os.makedirs(fbxdir, exist_ok=True)
    os.makedirs(rdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = get_mats()
    pieces = [
        ('walls', wall_straight()), ('walls', wall_corner()), ('walls', wall_end()), ('walls', wall_hoarded()),
        ('walls', gatehouse()), ('walls', gate_doors()),
        ('stairs', stairs_straight()), ('stairs', landing()),
        ('towers', tower_square('base')), ('towers', tower_square('door')), ('towers', tower_square('mid')),
        ('towers', tower_square('top')), ('towers', tower_roof()),
        ('houses', house_shell(8, 4, 'SM_Orc_House_Small_8x4', 0.0, (-2.5, 2.5))),
        ('houses', house_shell(12, 4, 'SM_Orc_House_Long_12x4', -2.0, (-5, 1.5, 4.5))),
        ('houses', house_shell(16, 8, 'SM_Orc_Hall_Great_16x8', 0.0, (-6, -3, 3, 6), hall=True)),
        ('houses', roof_gable(8, 4, 'SM_Orc_Roof_Gable_8x4')),
        ('houses', roof_gable(12, 4, 'SM_Orc_Roof_Gable_12x4')),
        ('houses', roof_gable(16, 8, 'SM_Orc_Roof_Gable_Hall_16x8', oh=0.8, pitch=38, hall=True)),
        ('houses', hall_arch()), ('houses', floor_slab()),
        ('clutter', barrel()), ('clutter', crate()), ('clutter', hide_rack()), ('clutter', weapon_rack()),
        ('clutter', fire_pit()), ('clutter', fence()), ('clutter', bench()), ('clutter', firewood()),
    ]
    objs = {}
    for grp, P in pieces:
        objs[P.name] = (grp, P.build(mats))
    # export each piece as its own FBX (pivot & ground as built)
    for name, (grp, ob) in objs.items():
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        d = os.path.join(fbxdir, grp)
        os.makedirs(d, exist_ok=True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(d, name + '.fbx'), use_selection=True,
                                 axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
                                 add_leaf_bones=False, bake_space_transform=False)
    # lay out the preview sheet (not exported): roofs sit on their shells
    rows = {'walls': 0, 'stairs': 7, 'towers': 16, 'houses': 30, 'clutter': 44}
    nxt = {k: 0.0 for k in rows}
    shell_of = {'SM_Orc_Roof_Gable_8x4': 'SM_Orc_House_Small_8x4', 'SM_Orc_Roof_Gable_12x4': 'SM_Orc_House_Long_12x4',
                'SM_Orc_Roof_Gable_Hall_16x8': 'SM_Orc_Hall_Great_16x8', 'SM_Orc_Tower_Roof_Hip': 'SM_Orc_Tower_Top'}
    for name, (grp, ob) in objs.items():
        if name in shell_of:
            continue
        bb = [Vector(c) for c in ob.bound_box]
        w = max(c.x for c in bb) - min(c.x for c in bb)
        ob.location = (nxt[grp] + w / 2, rows[grp], 0)
        nxt[grp] += w + 3
    for rn, sn in shell_of.items():
        objs[rn][1].location = objs[sn][1].location + Vector((0, 0, 4.0))
    sheet(objs, rdir)
    stats = {n: (len(o.data.polygons)) for n, (g, o) in objs.items()}
    for n, c in stats.items():
        print('%-34s %6d faces' % (n, c))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(argv[0], argv[1])
