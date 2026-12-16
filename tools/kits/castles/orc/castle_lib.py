"""Shared setup for the orc castle kit: finds the orc kit helpers, owns the two material sets, bakes vertex colour.

Exterior slots (same as the orc kit): MI_Orc_Stone, MI_Orc_Roof, MI_Orc_Timber, MI_Orc_Hide, MI_Orc_Iron, MI_Orc_Bone.
Interior slots: M_OrcCastleInt_{Stone,Timber,Wall,Floor,Metal,Fabric,Fur,Trim,Pottery,Glow,Foliage,Straw}.
Vertex colour `Col`: R grime (exterior: ground splash and soot under overhangs; interior: soot), G worn edges, B occlusion+cavity, A part random.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'vendor_orc'))
from lib import *                      # Piece, spike, tusk, sweep, rubble_wall, panel, ... (also sets lib's own M_OrcInt_ materials)
from preview_mat import mk_interior_material
import tube_sweep
tube_sweep.install()
sweep = tube_sweep.sweep

INT_MATS = {k: ('M_OrcCastleInt_' + v[0].split('_')[-1],) + tuple(v[1:]) for k, v in dict(MATS).items()}
# castle stone is colder and darker than a longhouse's
INT_MATS['stone'] = ('M_OrcCastleInt_Stone', (0.04, 0.045, 0.045), (0.23, 0.24, 0.23), 2.6, 0.92, 1.1, 0.0)
INT_MATS['floor'] = ('M_OrcCastleInt_Floor', (0.035, 0.035, 0.035), (0.20, 0.20, 0.19), 4.0, 0.85, 0.9, 0.0)
EXT_MATS = {
    'stone':  ('MI_Orc_Stone',  (0.05, 0.055, 0.05), (0.27, 0.275, 0.25), 2.6, 0.92, 1.1, 0.0),
    'roof':   ('MI_Orc_Roof',   (0.03, 0.02, 0.014), (0.20, 0.11, 0.06), 4.0, 0.8, 0.6, 0.0),
    'timber': ('MI_Orc_Timber', (0.03, 0.015, 0.007), (0.15, 0.08, 0.035), 5.0, 0.7, 0.8, 0.0),
    'hide':   ('MI_Orc_Hide',   (0.13, 0.08, 0.045), (0.36, 0.25, 0.15), 6.0, 0.9, 0.5, 0.0),
    'iron':   ('MI_Orc_Iron',   (0.015, 0.016, 0.018), (0.07, 0.07, 0.075), 9.0, 0.45, 0.3, 0.85),
    'bone':   ('MI_Orc_Bone',   (0.30, 0.26, 0.19), (0.78, 0.72, 0.60), 6.0, 0.7, 0.3, 0.0),
}
# exterior pieces say 'wall' / 'floor' / 'fabric' etc. only in the interior set; map exterior-only helpers' keys defensively
ACTIVE = {'name': None}


def use(kind):
    """Switch which material set pieces are built with ('ext' or 'int'). Call before calling a piece function."""
    tab = EXT_MATS if kind == 'ext' else INT_MATS
    MATS.clear(); MATS.update(tab)
    MAT_ORDER[:] = list(tab)
    ALIAS.clear()
    if kind == 'int':
        ALIAS['hide'] = 'fabric'
    ACTIVE['name'] = kind


def get_mats_for(kind):
    tab = EXT_MATS if kind == 'ext' else INT_MATS
    return [mk_interior_material(tab[k][0], *tab[k][1:]) for k in tab]


def roughen(bm, stone_idx, amp=1.0, flush_ends='x'):
    """Hewn-stone surface: push the stone faces' vertices along their normals by layered noise (broad swell, pitting, chisel marks).
    Vertices on the piece's flush faces (its ends, and the foot) stay put so neighbouring pieces still butt without gaps."""
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    lo = Vector((min(xs), min(ys), min(zs))); hi = Vector((max(xs), max(ys), max(zs)))
    verts = {}
    for f in bm.faces:
        if f.material_index == stone_idx:
            for v in f.verts:
                verts[v.index] = v
    moves = []
    for v in verts.values():
        p = v.co
        if p.z < lo.z + 0.03:
            continue
        if ('x' in flush_ends and (abs(p.x - lo.x) < 0.03 or abs(p.x - hi.x) < 0.03)) or ('y' in flush_ends and (abs(p.y - lo.y) < 0.03 or abs(p.y - hi.y) < 0.03)):
            continue
        broad = noise.noise(p * 3.3) * 0.030 + noise.noise(p * 7.0 + Vector((9, 4, 1))) * 0.016
        pit = max(0.0, noise.noise(p * 21.0 + Vector((3, 7, 2)))) ** 2 * -0.03
        chisel = noise.noise(Vector((p.x * 55, p.y * 55, p.z * 7))) * 0.006
        moves.append((v, v.normal * (broad + pit + chisel) * amp))
    for v, d in moves:
        v.co += d


def bake(ob, kind, rays=14, reach=1.4, soot_at=None, big=False, rough=True, flush_ends='x'):
    """Bake vertex colour. Exterior: R = ground splash + soot under overhangs, interior: R = soot (see lib.bake_shade)."""
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    # Pieces are built from loose quads (no shared vertices). Weld them, THEN recalculate normals: on loose quads Blender has nothing to
    # orient against, which is what left inside-out faces (holes in Unreal) in the interior kit.
    keep = bm.faces.layers.int.get('keep')
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)       # first only the exact corners of each solid, so every solid is closed on its own
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if not (keep and f[keep])])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.002)      # then weld neighbouring solids, so the bake can smooth over them
    if not big:
        for _ in range(2):
            longs = [e for e in bm.edges if e.calc_length() > 0.34 and all(len(f.verts) == 4 for f in e.link_faces)]
            if not longs: break
            bmesh.ops.subdivide_edges(bm, edges=longs, cuts=1, use_grid_fill=True)
    bm.verts.index_update(); bm.verts.ensure_lookup_table(); bm.normal_update()
    if rough:
        roughen(bm, MAT_ORDER.index('stone'), flush_ends=flush_ends)
        bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    zmax = max((v.co.z for v in bm.verts), default=1.0)
    ao, cav, gr = {}, {}, {}
    for v in bm.verts:
        n = v.normal if v.normal.length > 1e-6 else Vector((0, 0, 1))
        t1 = n.cross(Vector((0.3, 0.7, 0.2)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized(); t2 = n.cross(t1)
        o = v.co + n * 0.06
        hit = 0
        for i in range(rays):
            a = 2 * math.pi * i / rays + 0.37; e = 0.2 + 0.75 * ((i % 4) / 3.0)
            d = (t1 * math.cos(a) + t2 * math.sin(a)) * math.sqrt(1 - e * e) + n * e
            loc, _, _, dist = tree.ray_cast(o, d.normalized(), reach)
            if loc is not None: hit += 1 - dist / reach
        ao[v.index] = 1.0 - hit / rays
        nb = [e.other_vert(v).co for e in v.link_edges]
        cav[v.index] = ((sum(nb, Vector()) / len(nb)) - v.co).dot(n) if nb else 0.0
        if kind == 'int':                                             # soot: rises towards the ceiling, collects round a hearth
            sv = 0.12 + 0.5 * max(0.0, (v.co.z - 1.6) / max(zmax - 1.6, 1.0)) if zmax > 2.0 else 0.1 + 0.2 * (1 - ao[v.index])
            if soot_at is not None:
                dd = (Vector((v.co.x, v.co.y, 0)) - Vector((soot_at[0], soot_at[1], 0))).length
                sv += 0.5 * max(0.0, 1 - dd / soot_at[2]) * (0.5 + 0.5 * min(1, v.co.z / 1.5))
            gr[v.index] = min(1.0, sv)
        else:
            splash = max(0.0, 1.0 - v.co.z / 1.6) ** 1.5 * 0.7          # mud and moss thrown up from the ground
            up = max(0.0, n.z) * 0.12                                     # soot and moss settle on tops
            gr[v.index] = min(1.0, splash + up + (1 - ao[v.index]) * 0.35)
    for _ in range(4):
        for d in (ao, cav, gr):
            new = {}
            for v in bm.verts:
                nb = [d[e.other_vert(v).index] for e in v.link_edges]
                new[v.index] = 0.5 * d[v.index] + 0.5 * (sum(nb) / len(nb)) if nb else d[v.index]
            d.update(new)
    col = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
    for f in bm.faces:
        for l in f.loops:
            i = l.vert.index
            a = l[col][0]
            l[col] = (gr[i], max(0.0, min(1.0, cav[i] * 6.0)), 0.25 + 0.75 * ao[i], a)
    bm.to_mesh(me); bm.free()
    me.set_sharp_from_angle(angle=math.radians(60))


# ---------------------------------------------------------------- face orientation bookkeeping
# Pieces are loose quads. Closed solids get their normals recalculated outward after welding (see bake). Open sheets (carved relief,
# flagstone tops, fur skins) have no inside to orient against, so they keep the winding they were built with: the code that builds
# them sets `P._keep = True` while it adds faces, and those faces are left out of the recalculation.
_q0 = Piece.quad
def _quad_k(self, pts, mat):
    _q0(self, pts, mat)
    if not hasattr(self, 'keep'):
        self.keep = []
    self.keep += [0] * (len(self.f) - 1 - len(self.keep))
    self.keep.append(1 if getattr(self, '_keep', False) else 0)
Piece.quad = _quad_k
_a0 = Piece.absorb
def _absorb_k(self, Q, *a, **k):
    n0 = len(self.f)
    if not hasattr(self, 'keep'):
        self.keep = []
    self.keep += [0] * (n0 - len(self.keep))
    _a0(self, Q, *a, **k)
    qk = list(getattr(Q, 'keep', []))
    self.keep += qk + [0] * (len(Q.f) - len(qk))
Piece.absorb = _absorb_k


def _build(self, mats, shade_smooth=True):
    me = bpy.data.meshes.new(self.name)
    me.from_pydata(self.v, [], self.f)
    me.update()
    for m in mats:
        me.materials.append(m)
    for p, mi in zip(me.polygons, self.m):
        p.material_index = mi
    ob = bpy.data.objects.new(self.name, me)
    bpy.context.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.new('UVMap')
    col = bm.loops.layers.color.new('Col')
    keep = bm.faces.layers.int.new('keep')
    kp = list(getattr(self, 'keep', [])); kp += [0] * (len(self.f) - len(kp))
    for f, sh, k in zip(bm.faces, self.s, kp):
        f[keep] = k
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co
            l[uv].uv = ((p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y))
            l[col] = (*sh, 1.0)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = shade_smooth
    return ob
Piece.build = _build


# ---------------------------------------------------------------- orc castle dressing
def lintel_beam(P, x0, x1, y, z, depth=0.5, h=0.5, seed=1, carve=True):
    """A heavy carved timber lintel with a horn-cut end and tusks."""
    P.blk(((x0 + x1) / 2, y, z), (x1 - x0, depth, h), 'timber', bevel=0.06, lump=0.008, res=0.4, wonky=0.012, chips=0.03)
    for s in (-1, 1):
        tusk(P, ((x1 if s > 0 else x0) - s * 0.1, y, z + h / 2 - 0.05), (s * 0.2, 0, 1), (s, 0, 0.15), 0.8, 0.14)


def corbel_courses(W, d=0.42, c=0.5):
    """How many corbel courses close an opening W wide, and the height they add (the cap stone included)."""
    n = max(1, int((W - 0.4) / (2 * d)))
    return n, (n + 1) * c


def corbel_arch(P, x0, x1, zs, T, d=0.42, c=0.5, mat='stone', y0=None, y1=None, cx=0.0):
    """Corbelled stone vault filling the top of an opening x0..x1 from height zs: each course reaches further in until a cap stone
    closes it. Fills y0..y1 (default the whole wall thickness). Returns the apex height (zs + corbel_courses()[1])."""
    y0 = -T / 2 if y0 is None else y0
    y1 = T / 2 if y1 is None else y1
    W = x1 - x0
    n, h = corbel_courses(W, d, c)
    for k in range(n):
        inset = d * (k + 1)
        z = zs + k * c
        sh = P.r.uniform(0.7, 1.0)
        for xa, xb in ((x0, x0 + inset), (x1 - inset, x1)):
            P.blk(((xa + xb) / 2, (y0 + y1) / 2, z + c / 2), (xb - xa, y1 - y0, c * 0.97), mat, bevel=0.08, lump=0.02, res=0.5, wonky=0.02,
                  chips=0.08, shade=(sh, sh, sh))
    gap = W - 2 * d * n
    P.blk(((x0 + x1) / 2, (y0 + y1) / 2, zs + n * c + c / 2), (gap + 0.5, y1 - y0, c * 0.97), mat, bevel=0.08, lump=0.02, res=0.5, wonky=0.02, chips=0.08)
    return zs + h


def crest_beam(P, x, y, z, w=1.6, lean=1.0):
    """The orc gate crest: a swept beam with two curved tusks."""
    P.blk((x, y, z), (w, 0.36, 0.34), 'timber', bevel=0.06, lump=0.008, res=0.4, wonky=0.012, chips=0.03)
    for s in (-1, 1):
        tusk(P, (x + s * (w / 2 - 0.1), y, z + 0.1), (s * 0.25, 0, 1), (s * lean, 0, 0.3), 1.4, 0.2)


def skull(P, c, s=0.28, facing=(0, -1, 0)):
    """A big orc-trophy skull: dome + jaw + eye sockets, facing the given direction."""
    f = Vector(facing).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized()
    ell(P, c, (s, s, s * 0.85), 'bone', basis=(r, f, (0, 0, 1)), amp=0.06)
    ell(P, Vector(c) + f * s * 0.35 + Vector((0, 0, -s * 0.55)), (s * 0.55, s * 0.5, s * 0.3), 'bone', basis=(r, f, (0, 0, 1)), amp=0.05)
    for sx in (-1, 1):
        ell(P, Vector(c) + f * s * 0.78 + r * sx * s * 0.38 + Vector((0, 0, s * 0.05)), (s * 0.2, s * 0.14, s * 0.2), 'iron', basis=(r, f, (0, 0, 1)), shade=(0.15,) * 3)
    for sx in (-1, 1):
        tusk(P, Vector(c) + f * s * 0.5 + r * sx * s * 0.42 + Vector((0, 0, -s * 0.5)), (sx * 0.3, f.y * 0.2, -0.1), (sx * 0.4, f.y * 0.8, 1), s * 1.3, s * 0.2)


def iron_band(P, c, size, mat='iron'):
    P.blk(c, size, mat, bevel=0.015, lump=0.003, res=0.4, wonky=0.003)


def stud_row(P, x0, x1, y, z, step=0.4):
    x = x0
    while x <= x1 + 1e-6:
        P.blk((x, y, z), (0.07, 0.06, 0.07), 'iron', bevel=0.015, res=0.5)
        x += step


def orient_open_sheets(ob, reach=0.08):
    """Open relief sheets (`keep` faces) lie just above a solid body. Per sheet (connected island), vote with rays:
    the body must be behind the sheet (-normal) and free in front (+normal); flip the island if most faces say otherwise."""
    from mathutils.bvhtree import BVHTree
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    keep = bm.faces.layers.int.get('keep')
    if keep is None:
        bm.free(); return 0
    solid = [f for f in bm.faces if not f[keep]]
    if not solid:
        bm.free(); return 0
    bm.verts.ensure_lookup_table()
    sv = {}
    for f in solid:
        for v in f.verts:
            sv.setdefault(v.index, len(sv))
    verts = [None] * len(sv)
    for i, j in sv.items():
        verts[j] = bm.verts[i].co.copy()
    tris = []
    for f in solid:
        ids = [sv[v.index] for v in f.verts]
        for k in range(1, len(ids) - 1):
            tris.append((ids[0], ids[k], ids[k + 1]))
    tree = BVHTree.FromPolygons(verts, tris)
    seen, flipped = set(), 0
    for f0 in bm.faces:
        if not f0[keep] or f0.index in seen:
            continue
        isl, stack = [], [f0]
        seen.add(f0.index)
        while stack:
            f = stack.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g[keep] and g.index not in seen:
                        seen.add(g.index); stack.append(g)
        good = bad = 0
        for f in isl[::max(1, len(isl) // 400)]:
            c, n = f.calc_center_median(), f.normal
            back = tree.ray_cast(c - n * 1e-4, -n, reach)[0] is not None
            front = tree.ray_cast(c + n * 1e-4, n, reach)[0] is not None
            if back and not front: good += 1
            elif front and not back: bad += 1
        if bad > good:
            for f in isl: f.normal_flip()
            flipped += 1
    bm.to_mesh(me); bm.free(); me.update()
    return flipped
