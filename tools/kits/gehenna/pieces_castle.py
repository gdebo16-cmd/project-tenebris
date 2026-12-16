"""Gehenna castle access pieces: wall walks with battlements, wall stairs, stair turret, grand entrance steps, terrace, ramp, arch bridge.
Same grid: bay 4 m, storey 5 m. A curtain wall is the 4 m wall pieces (0.8 thick, centre line y = 0, weather side -y);
its top is z = 5, where the wall-walk pieces sit (their z = 0 is the wall top)."""
from glib import *
from shapely.ops import voronoi_diagram
from shapely.geometry import MultiPoint
import pieces_wall as W
from pieces_wall import shell, arch_ring, FRONT, XF, _Fr
from pieces_tower import masonry_box, weathering, face, pinnacle
from pieces_int import stair_flight, newel, STEP_R, lathe
from pieces_props import candle
from pieces_tower import lump
from pieces_roof import roof_pyramid


def flagstones(P, region, z_of, seed=1, cell=0.55, mat='trim', depth=0.12, joint=0.018):
    """Irregular flagstone paving over `region` (x, y shapely); each stone a bevelled slab whose top follows z_of(x, y)
    (flat or sloping), every stone a little tilted. Voronoi cells so the joints never line up."""
    rng = random.Random(seed)
    x0, y0, x1, y1 = region.bounds
    pts = []
    nx, ny = max(1, int((x1 - x0) / cell)), max(1, int((y1 - y0) / cell))
    for i in range(nx + 1):
        for j in range(ny + 1):
            pts.append((x0 + (i + rng.uniform(0.15, 0.85)) * (x1 - x0) / nx, y0 + (j + rng.uniform(0.15, 0.85)) * (y1 - y0) / ny))
    vd = voronoi_diagram(MultiPoint(pts), envelope=region.buffer(1.0))
    for cellp in vd.geoms:
        q = cellp.intersection(region)
        for p in polys_of(q, 2e-3):
            p = p.buffer(-joint / 2, join_style=2).simplify(0.004)
            for s in polys_of(p, 2e-3):
                ring = list(s.exterior.coords)[:-1]
                tz = rng.uniform(-0.008, 0.004)
                tu, tv = rng.uniform(-0.01, 0.01), rng.uniform(-0.01, 0.01)
                cx, cy = s.centroid.x, s.centroid.y
                top = [Vector((x, y, z_of(x, y) + tz + tu * (x - cx) + tv * (y - cy))) for x, y in ring]
                bot = [Vector((x, y, z_of(x, y) - depth)) for x, y in ring]
                P.part = rng.random()
                P.shade = 0.85 + 0.15 * rng.random()
                if len(ring) >= 3:
                    # bevel by insetting the top ring towards the centroid a little and dropping its rim
                    inset = [Vector((cx + (x - cx) * 0.94, cy + (y - cy) * 0.94, 0)) for x, y in ring]
                    mid = [Vector((x, y, t.z - 0.012)) for (x, y), t in zip(ring, top)]
                    topi = [Vector((i.x, i.y, z_of(i.x, i.y) + tz + tu * (i.x - cx) + tv * (i.y - cy))) for i in inset]
                    n = len(ring)
                    mi = MAT_ORDER.index(mat)
                    T = [P.bm.verts.new(v) for v in topi]
                    M = [P.bm.verts.new(v) for v in mid]
                    B = [P.bm.verts.new(v) for v in bot]
                    faces = [T, B[::-1]] + [[T[i], M[i], M[(i + 1) % n], T[(i + 1) % n]] for i in range(n)] + \
                            [[M[i], B[i], B[(i + 1) % n], M[(i + 1) % n]] for i in range(n)]
                    for vs in faces:
                        try:
                            f = P.bm.faces.new(vs)
                        except ValueError:
                            continue
                        f[P.lm] = mi; f[P.lk] = P.shade; f[P.la] = P.part
    P.shade = 1.0


# ---------------------------------------------------------------- wall walk
def wall_walk():
    """Sits on a curtain wall top (z = 0 here = wall top at 5 m). Flagstone walk 2 m deep on inner corbels, battlements on the
    weather side: merlons with arrow slits and gabled caps, crenels between."""
    P = Piece('SM_Geh_WallWalk_Battlement_4m', 201)
    # deck: wall top (y -0.62 .. 0.4) plus a corbelled shelf into the bailey to y = 1.6
    P.box(-2, -0.62, -0.3, 2, 1.6, -0.12, 'marble', shade=0.6)
    flagstones(P, sbox(-2, -0.32, 2, 1.6), lambda x, y: 0.0, seed=3, cell=0.6)
    for i in range(8):
        x = -1.75 + i * 0.5
        for j, (d, z0, h) in enumerate(((0.45, -0.6, 0.3), (0.85, -0.9, 0.3), (1.15, -1.2, 0.3))):
            P.blk((x, 0.4 + (1.2 - d) * 0 + d / 2 - 0.0 - (1.2 - 1.2), z0 + h / 2), (0.32 - j * 0.04, d, h), 'trim', bevel=0.03) if False else \
                P.blk((x, 0.4 + 1.2 - d / 2 - (1.2 - d) * 1.0 if False else 0.4 + d / 2, z0 + h / 2 + 0.3), (0.32 - j * 0.04, d * 1.0, h), 'trim', bevel=0.03)
    P.box(-2, 1.45, -0.3, 2, 1.62, -0.02, 'trim', bevel=0.02)
    # battlement wall on the outer edge
    merlons = []
    x = -2.0
    pattern = [(0.0, 0.25, 'c'), (0.25, 1.25, 'm'), (1.25, 1.95, 'c'), (1.95, 2.95, 'm'), (2.95, 3.75, 'c'), (3.75, 4.0, 'm')]
    base = sbox(-2, 0, 2, 0.95)
    region = base
    for a, b, k in pattern:
        if k == 'm':
            region = region.union(sbox(-2 + a, 0.95, -2 + b, 2.15))
    slits = []
    for a, b, k in pattern:
        if k == 'm' and b - a > 0.5:
            cx = -2 + (a + b) / 2
            slits.append(sbox(cx - 0.05, 1.1, cx + 0.05, 1.85).union(sbox(cx - 0.17, 1.4, cx + 0.17, 1.5)))
    region = region.difference(unary_union(slits))
    fo = Frame((0, -0.32, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0))
    fi = Frame((0, 0.0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
    P.masonry(region, fo, 0, 0.3, 'marble', courses=(0.3, 0.42), widths=(0.5, 0.95))
    for q in polys_of(region):
        P._new_part(); P.prism(rings(q), Frame((0, -0.32, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.02, 'marble', shade=0.6)
    P.masonry(region, Frame((0, -0.3, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.3, 'marble', courses=(0.3, 0.42), widths=(0.5, 0.95))
    # copings: crenel sills and gabled merlon caps
    for a, b, k in pattern:
        xa, xb = -2 + a, -2 + b
        if k == 'c':
            pg = Polygon([(-0.7, 0.95), (0.08, 0.95), (0.08, 1.02), (-0.7, 1.08)])
            P._new_part(); P.prism(rings(pg), Frame((xa, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, xb - xa, 'trim', bevel=0.02)
        else:
            pg = Polygon([(-0.7, 2.12), (0.08, 2.12), (-0.31, 2.4)])
            P._new_part(); P.prism(rings(pg), Frame((xa, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, xb - xa, 'trim', bevel=0.015)
    # machicolation corbels on the outside under the battlement
    for i in range(8):
        xx = -1.75 + i * 0.5
        P.blk((xx, -0.8, -0.35), (0.3, 0.36, 0.42), 'trim', bevel=0.03)
    P.box(-2, -1.0, -0.12, 2, -0.6, 0.0, 'trim', bevel=0.02)
    P.col_box(-2, -0.62, -0.3, 2, 1.6, 0.0)
    P.col_box(-2, -0.62, 0.0, 2, -0.02, 2.2)
    return P


# ---------------------------------------------------------------- wall stair
def wall_stair():
    """A stone stair climbing along the bailey face of a curtain wall: foot at x = 0 (z = 0), top landing at x = 9.6 (z = 5) on the
    wall walk. Wall face at y = 0.4, stair 1.4 wide, carried on a solid flank pierced by two pointed arches, sloping parapet."""
    P = Piece('SM_Geh_Stairs_WallWalk_5m', 202)
    n, run = 26, 0.37
    L = n * run
    y0, y1 = 0.4, 1.8
    fr = Frame((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    for i in range(n):
        xa, xb = run * i, run * (i + 1)
        zt = STEP_R * (i + 1)
        P.blk(((xa + xb) / 2, (y0 + y1) / 2 + 0.0, zt - 0.09), (run + 0.04, y1 - y0, 0.18), 'trim', bevel=0.012)
    # flank: masonry triangle under the steps, with two pointed arch openings
    top = [(0, -0.0)] + [(run * i, STEP_R * i - 0.18) for i in range(n + 1)]
    flank = Polygon([(0, 0)] + [(run * (i + 1), STEP_R * (i + 1) - 0.18) for i in range(n)] + [(L, 0)]).buffer(0)
    holes = [pointed(3.4, 5.0, 0, 1.3, r=1.6), pointed(6.2, 8.0, 0, 2.6, r=1.8)]
    flank = flank.difference(unary_union(holes))
    fo = Frame((0, y1, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0))
    P.masonry(flank, fo, 0, 0.3, 'marble', courses=(0.3, 0.45), widths=(0.5, 0.95))
    for q in polys_of(flank):
        P._new_part(); P.prism(rings(q), Frame((0, y0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, y1 - y0 - 0.3, 'marble', shade=0.55)
    for h in holes:
        for q in polys_of(h.buffer(0.18, join_style=1, resolution=6).difference(h).intersection(flank.buffer(0.01)), 1e-3):
            P._new_part(); P.prism(rings(q.simplify(0.003)), fo, 0.28, 0.36, 'trim', bevel=0.015)
    # sloping parapet on the open side
    par = Polygon([(0, 0.6), (L, 5.0 + 0.6), (L, 5.0 + 1.05), (0, 1.05)])
    par = Polygon([(0, 0.0), (L, 5.0 - 0.0), (L, 5.95), (0, 0.95)]).difference(Polygon([(0, -1), (L, 4.0), (L, -1)])).buffer(0)
    ppts = []
    for q in polys_of(Polygon([(0.0, 0.0), (L, 5.0), (L, 5.95), (0.0, 0.95)])):
        P._new_part(); P.prism(rings(q), Frame((0, y1 - 0.02, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.28, 'marble', bevel=0.02, shade=0.85)
    P._new_part(); P.prism(rings(Polygon([(0, 0.95), (L, 5.95), (L, 6.07), (0, 1.07)])), Frame((0, y1 - 0.06, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.36, 'trim', bevel=0.02)
    newel(P, 0.15, y1 + 0.12, 0.0, 1.0)
    for i in range(1, 8):
        x = L * i / 8
        z = 5.0 * i / 8
        P.spike((x, y1 + 0.12, z + 1.07), (x, y1 + 0.12, z + 1.3), 0.06, 'trim', 0.0, n=4)
    P.col_box(0, y0, 0, L, y1 + 0.3, 1.0)
    for k in range(4):
        P.col_box(L * k / 4, y0, 0, L * (k + 1) / 4, y1 + 0.3, 5.0 * (k + 1) / 4)
    return P


# ---------------------------------------------------------------- stair turret
TT = 3.6


def stair_turret(name='SM_Geh_StairTurret_Square_5m', door=True, seed=203):
    """Square stair turret 3.6 x 3.6 m, 5 m tall (stacks), walls 0.6, slit windows, a spiral stair inside (one turn per storey).
    The door is on the -y face at the bottom piece only."""
    P = Piece(name, seed)
    for k in range(4):
        face(90 * k, -(TT / 2 - 0.4))
        ops = []
        if k == 0 and door:
            ops = [pointed(-0.55, 0.55, 0, 1.7, r=1.2)]
        else:
            ops = [pointed(-0.1, 0.1, 1.6 + 0.9 * k * 0.0 + (k % 2) * 1.2, 2.6 + (k % 2) * 1.2, r=0.22)]
        W.shell(P, ops, Wd=TT, Ht=5.0, plinth=door, string=False, cornice=False, interior=False, ring=True)
        face(0, 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * TT / 2, sy * TT / 2)
            masonry_box(P, c[0] - 0.36, c[1] - 0.36, 0, c[0] + 0.36, c[1] + 0.36, 4.72, depth=0.18)
            P.box(c[0] - 0.42, c[1] - 0.42, 4.72, c[0] + 0.42, c[1] + 0.42, 5.0, 'trim', bevel=0.03)
    # spiral inside: 22 steps a turn
    n, ri, ro = 26, 0.22, 1.35
    da = 2 * math.pi / n
    for i in range(n):
        a0, a1 = -math.pi / 2 + i * da - 0.01, -math.pi / 2 + (i + 1) * da + 0.01
        zt = STEP_R * (i + 1)
        ring = [(math.cos(a0) * ri, math.sin(a0) * ri), (math.cos(a1) * ri, math.sin(a1) * ri), (math.cos(a1) * ro, math.sin(a1) * ro), (math.cos(a0) * ro, math.sin(a0) * ro)]
        P._new_part(); P.prism([ring], Frame((0, 0, zt - 0.2), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.2, 'trim', bevel=0.012, bevel_back=True)
    P.cyl((0, 0), ri + 0.02, 0, 5.0, 'marble', n=12)
    pts = [Vector((math.cos(a) * (ri + 0.1), math.sin(a) * (ri + 0.1), 0.95 + 5.0 * (a + math.pi / 2) / (2 * math.pi))) for a in np.linspace(-math.pi / 2, 1.5 * math.pi, 60)]
    P.sweep(pts, [(0.03 * math.cos(2 * math.pi * k / 6), 0.03 * math.sin(2 * math.pi * k / 6)) for k in range(6)], 'metal')
    h = TT / 2 + 0.42
    P.col_box(-h, -h, 0, -TT / 2 + 0.6, h, 5.0); P.col_box(TT / 2 - 0.6, -h, 0, h, h, 5.0)
    P.col_box(-TT / 2 + 0.6, TT / 2 - 0.6, 0, TT / 2 - 0.6, h, 5.0)
    P.col_box(-TT / 2 + 0.6, -h, 1.8 if door else 0, TT / 2 - 0.6, -TT / 2 + 0.6, 5.0)
    return P


def stair_turret_upper():
    return stair_turret('SM_Geh_StairTurret_Square_Upper_5m', door=False, seed=204)


def stair_turret_cap():
    return roof_pyramid('SM_Geh_StairTurret_Spire_4m', 4.6, 7.0, 11, 205, finial=1.4, L=0.44, ds=0.165, hip_r=0.12)


# ---------------------------------------------------------------- entrance
def entrance_steps():
    """Grand entrance steps, 8 m wide, 8 risers (1.52 m) over 3.2 m. Foot edge at y = -3.2, top edge at y = 0 meets a terrace
    or a door sill. Flanked by cheek walls with sloping copings and pedestals carrying fire bowls."""
    P = Piece('SM_Geh_Steps_Entrance_8m', 206)
    n, run, rise = 8, 0.4, 0.19
    for i in range(n):
        y = -3.2 + run * i
        zt = rise * (i + 1)
        P.blk((0, y + run / 2 + 0.02, zt - 0.1), (7.0, run + 0.04, 0.2), 'trim', bevel=0.014)
        P._new_part(); P.box(-3.5, y + 0.06, 0.0, 3.5, y + run, zt - 0.2, 'marble', shade=0.55)
    for s in (-1, 1):
        x = s * 3.85
        cheek = Polygon([(-3.2, 0), (0, 0), (0, 2.25), (-0.6, 2.25), (-3.2, 0.75)])
        fr = Frame((x - 0.35, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
        P.masonry(cheek, Frame((x + s * 0.35, 0, 0), (0, 1, 0), (0, 0, 1), (-s, 0, 0)), 0, 0.3, 'marble', courses=(0.3, 0.45), widths=(0.5, 0.95))
        P.masonry(cheek, Frame((x - s * 0.35, 0, 0), (0, 1, 0), (0, 0, 1), (s, 0, 0)), 0, 0.3, 'marble', courses=(0.3, 0.45), widths=(0.5, 0.95))
        P._new_part(); P.prism(rings(Polygon([(-3.2, 0.75), (-0.6, 2.25), (-0.6, 2.37), (-3.2, 0.87)])), Frame((x - 0.42, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.84, 'trim', bevel=0.02)
        # pedestal + fire bowl at the top and a lower newel at the foot
        masonry_box(P, x - 0.5, -0.7, 0, x + 0.5, 0.3, 2.3, depth=0.18)
        P.box(x - 0.6, -0.8, 2.3, x + 0.6, 0.4, 2.5, 'trim', bevel=0.03)
        lathe(P, (x, -0.2, 2.5), [(0.18, 0), (0.12, 0.15), (0.25, 0.3), (0.55, 0.55), (0.6, 0.62), (0.5, 0.62), (0.4, 0.52), (0.0, 0.5)], 'metal', seg=18)
        for k in range(14):
            a = P.r.uniform(0, 6.28); rr = P.r.uniform(0, 0.35)
            lump(P, (x + math.cos(a) * rr, -0.2 + math.sin(a) * rr, 3.05), (0.09, 0.09, 0.07), mat='glow', amp=0.25, n=(7, 5))
        newel(P, x, -3.05, 0.87 - 0.1, 0.5)
    P.col_box(-4.2, -3.2, 0, 4.2, 0, 0.76); P.col_box(-4.2, -1.6, 0, 4.2, 0, 1.52)
    return P


def terrace():
    """Raised terrace / landing 4 x 4 m, top at 1.52 m (matches the entrance steps), flagstone top, moulded edge on all sides."""
    P = Piece('SM_Geh_Terrace_4x4', 207)
    masonry_box(P, -2, -2, 0, 2, 2, 1.32, depth=0.25)
    P.box(-2.05, -2.05, 0, 2.05, 2.05, 0.35, 'trim', bevel=0.04)
    P.box(-2.06, -2.06, 1.32, 2.06, 2.06, 1.4, 'trim', bevel=0.03)
    flagstones(P, sbox(-2.04, -2.04, 2.04, 2.04), lambda x, y: 1.52, seed=7, cell=0.6)
    P.col_box(-2, -2, 0, 2, 2, 1.52)
    return P


def ramp():
    """Cart ramp 4 m wide, 8 m long, rising 1.52 m along +y, flagstone surface with stone kerbs."""
    P = Piece('SM_Geh_Ramp_Flagstone_8m', 208)
    L, H = 8.0, 1.52
    zf = lambda x, y: max(0.0, min(H, H * y / L))
    flagstones(P, sbox(-1.8, 0, 1.8, L), zf, seed=11, cell=0.5)
    P._new_part(); P.prism(rings(Polygon([(0, 0), (L, H - 0.12), (L, -0.0 + 0.0), ])), Frame((-1.8, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 3.6, 'marble', shade=0.5)
    for s in (-1, 1):
        pg = Polygon([(0, 0.0), (L, H), (L, H + 0.22), (0, 0.22)])
        P._new_part(); P.prism(rings(pg), Frame((s * 1.9 - 0.1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.2, 'trim', bevel=0.025)
        P._new_part(); P.prism(rings(Polygon([(0, -0.3), (L, H - 0.3), (L, H), (0, 0)])), Frame((s * 1.9 - 0.1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.2, 'marble', shade=0.6)
    P.col_box(-2, 0, 0, 2, L / 2, H / 2); P.col_box(-2, L / 2, 0, 2, L, H)
    return P


# ---------------------------------------------------------------- bridge
def bridge():
    """Pointed-arch stone bridge, 8 m long along x, deck 4 m wide with its top at z = 5 (the wall-walk height), pierced parapets."""
    P = Piece('SM_Geh_Bridge_Arch_8m', 209)
    hb = 2.0
    O = pointed(-3.0, 3.0, 0, 0.5, r=4.0)
    region = sbox(-4, 0, 4, 4.7).difference(O)
    for sgn in (-1, 1):
        fr = Frame((0, sgn * (hb - 0.3) + 0.0, 0), (1, 0, 0), (0, 0, 1), (0, sgn, 0))
        P.masonry(region, Frame((0, sgn * (hb - 0.3), 0), (1, 0, 0), (0, 0, 1), (0, sgn, 0)), 0, 0.3, 'marble')
        ring = O.buffer(0.32, join_style=1, resolution=6).difference(O).intersection(sbox(-4, 0, 4, 4.6))
        for q in polys_of(ring, 1e-3):
            P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0, sgn * (hb - 0.02), 0), (1, 0, 0), (0, 0, 1), (0, sgn, 0)), 0, 0.08, 'trim', bevel=0.02)
        P._new_part(); P.prism(rings(sbox(-4, 4.5, 4, 4.72)), Frame((0, sgn * (hb - 0.02), 0), (1, 0, 0), (0, 0, 1), (0, sgn, 0)), 0, 0.18, 'trim', bevel=0.02)
    # core and soffit
    for q in polys_of(region):
        P._new_part(); P.prism(rings(q), Frame((0, -hb + 0.3, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 2 * hb - 0.6, 'marble', shade=0.5)
    flagstones(P, sbox(-4, -1.7, 4, 1.7), lambda x, y: 5.0, seed=13, cell=0.6)
    # parapets
    for sgn in (-1, 1):
        holes = unary_union([W.cusped_quatrefoil(x, 0.55, 0.28) for x in (-3, -1.5, 0, 1.5, 3)])
        reg = sbox(-4, 0, 4, 1.0).difference(holes)
        for q in polys_of(reg, 1e-4):
            P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0, sgn * 1.85, 4.88), (1, 0, 0), (0, 0, 1), (0, 1, 0)), -0.15, 0.15, 'marble', bevel=0.015)
        P.box(-4, sgn * 1.85 - 0.2, 5.88, 4, sgn * 1.85 + 0.2, 6.0, 'trim', bevel=0.03)
    for s in (-1, 1):
        for sgn in (-1, 1):
            masonry_box(P, s * 4 - 0.3 * (1 + s) + 0.0 if False else (3.6 if s > 0 else -4.0), sgn * 1.85 - 0.25, 4.88, (4.0 if s > 0 else -3.6), sgn * 1.85 + 0.25, 6.1, depth=0.12, skin=0.05)
            P.spike(((3.8 if s > 0 else -3.8), sgn * 1.85, 6.1), ((3.8 if s > 0 else -3.8), sgn * 1.85, 6.6), 0.16, 'trim', 0.0, n=4)
    P.col_box(-4, -2, 0, -3, 2, 5.0); P.col_box(3, -2, 0, 4, 2, 5.0); P.col_box(-4, -2, 3.0, 4, 2, 5.0)
    P.col_box(-4, -2.05, 5.0, 4, -1.65, 6.0); P.col_box(-4, 1.65, 5.0, 4, 2.05, 6.0)
    return P
