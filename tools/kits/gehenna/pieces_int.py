"""Gehenna interiors: floors, rib vaults, clustered piers, arcades, four kinds of stairs, galleries, hearth and furniture.
Cell 4 x 4 m, storey 5 m. Floor tops at z = 0 (an upper floor is placed at z = 5)."""
from glib import *
import pieces_wall as W
from pieces_wall import shell, FRONT, XF
from pieces_tower import masonry_box, lump
from hmap import tracery_panel, HMap


# ---------------------------------------------------------------- relief carving (height map pushed out of a flat face)
def relief(P, hm, origin, ex, ey, n, w, h, mat='trim', res=0.02, scale=0.012):
    origin, ex, ey, n = Vector(origin), Vector(ex).normalized(), Vector(ey).normalized(), Vector(n).normalized()
    nx, ny = max(1, int(w / res)), max(1, int(h / res))
    rows = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            d = hm.sample(w * 100 * i / nx, h * 100 * j / ny) * scale
            row.append(origin + ex * (w * i / nx) + ey * (h * j / ny) + n * (0.004 + d))
        rows.append(row)
    for j in range(ny):
        for i in range(nx):
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            dep = (rows[j][i] - origin).dot(n) / 0.03
            P.shade = 0.6 + 0.4 * max(0.0, min(1.0, dep))
            nrm = (q[1] - q[0]).cross(q[3] - q[0])
            P.quad(q if nrm.dot(n) > 0 else q[::-1], mat)
    P.shade = 1.0


def lathe(P, c, prof, mat, seg=20, shade=None):
    cx, cy, cz = c
    rings_ = [[(cx + rr * math.cos(2 * math.pi * k / seg), cy + rr * math.sin(2 * math.pi * k / seg), cz + z) for k in range(seg)] for rr, z in prof]
    for a, b in zip(rings_, rings_[1:]):
        for k in range(seg):
            P.quad([a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]], mat, shade)
    P.quad(rings_[0][::-1], mat, shade)
    P.quad(rings_[-1], mat, shade)


# ---------------------------------------------------------------- floors
def floor_tile(name='SM_GehI_Floor_Marble_4x4', hole=None, seed=101, dx=4.0, dy=4.0):
    """Polished inlaid floor: black marble and veined-grey diamonds, a brass border band and a brass rose in the middle. Top at z = 0."""
    P = Piece(name, seed, 'int')
    hx, hy = dx / 2, dy / 2
    area = sbox(-hx, -hy, hx, hy)
    if hole is not None:
        area = area.difference(hole)
    h = 0.5
    fr = Frame((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    n = int(max(dx, dy) / h) + 3
    medal = circle(0, 0, 1.15)
    border = area.difference(area.buffer(-0.12, join_style=2)) if hole is None else None
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            if (i + j) % 2:
                continue
            d = Polygon([(i * h - h, j * h), (i * h, j * h - h), (i * h + h, j * h), (i * h, j * h + h)]).buffer(-0.006, join_style=2)
            q = d.intersection(area)
            if hole is None:
                q = q.difference(border).difference(medal.buffer(0.0))
            mat = 'floor' if (i // 1) % 4 in (0, 1) and ((i - j) // 2) % 2 == 0 else 'trim'
            mat = 'floor' if ((i + j) // 2 + i) % 2 == 0 else 'trim'
            for p in polys_of(q, 2e-3):
                P._new_part(); P.prism(rings(p.simplify(0.003)), fr, -0.06, 0.0, mat, bevel=0.006)
    if hole is None:
        for p in polys_of(border):
            P._new_part(); P.prism(rings(p), fr, -0.06, 0.004, 'metal', bevel=0.004)
        ring = circle(0, 0, 1.15).difference(circle(0, 0, 1.05))
        for p in polys_of(ring):
            P._new_part(); P.prism(rings(p), fr, -0.06, 0.004, 'metal', bevel=0.004)
        for k in range(8):                                       # eight-pointed star inlay
            a = k * math.pi / 4
            tri = Polygon([(0, 0), (math.cos(a - 0.3) * 0.9, math.sin(a - 0.3) * 0.9), (math.cos(a) * 1.04, math.sin(a) * 1.04), (math.cos(a + 0.3) * 0.9, math.sin(a + 0.3) * 0.9)])
            P._new_part(); P.prism(rings(tri.buffer(-0.01, join_style=2)), fr, -0.06, 0.003, 'metal', bevel=0.004)
    # slab body under the tiles
    for p in polys_of(area):
        P._new_part(); P.prism(rings(p), fr, -0.4, -0.06, 'marble', shade=0.5)
    P.col_box(-hx, -hy, -0.4, hx, hy, 0.0) if hole is None else (P.col_box(-hx, -hy, -0.4, hx, hole.bounds[1], 0.0), P.col_box(-hx, hole.bounds[3], -0.4, hx, hy, 0.0))
    return P


def floor_marble():
    return floor_tile()


def floor_opening():
    P = floor_tile('SM_GehI_Floor_Marble_Opening_4x4', hole=sbox(-1.85, -2.0, 1.85, 1.4), seed=102)
    # moulded kerb round the opening
    return P


# ---------------------------------------------------------------- vault
def vault_h(t, a=2.0, H=1.3):
    u = min(1.0, abs(t) / a)
    return H * (1 - u) ** 0.55


def vault_ceiling():
    """Rib vault for one 4 x 4 bay. Spring line z = 3.3; apex at 4.6; slab above up to 4.75. Four pointed wall arches, diagonal ribs and a boss."""
    P = Piece('SM_GehI_Ceiling_RibVault_4x4', 111, 'int')
    zs, a, N = 3.3, 2.0, 36
    ts = [-a + 2 * a * i / N for i in range(N + 1)]
    def z(x, y):
        return zs + max(vault_h(x), vault_h(y))
    for i in range(N):
        for j in range(N):
            q = [(ts[i], ts[j]), (ts[i + 1], ts[j]), (ts[i + 1], ts[j + 1]), (ts[i], ts[j + 1])]
            bot = [Vector((x, y, z(x, y))) for x, y in q]
            top = [p + Vector((0, 0, 0.28)) for p in bot]
            P.shade = 0.8
            P.quad(bot[::-1], 'trim')
            P.quad(top, 'marble')
    for k in range(N):                                           # rim faces
        for (x0, y0, x1, y1) in ((ts[k], -a, ts[k + 1], -a), (ts[k], a, ts[k + 1], a), (-a, ts[k], -a, ts[k + 1]), (a, ts[k], a, ts[k + 1])):
            b0, b1 = Vector((x0, y0, z(x0, y0))), Vector((x1, y1, z(x1, y1)))
            P.quad([b0, b1, b1 + Vector((0, 0, 0.28)), b0 + Vector((0, 0, 0.28))], 'marble')
    P.shade = 1.0
    prof = [(0.11, 0.0), (0.11, -0.05), (0.07, -0.15), (-0.07, -0.15), (-0.11, -0.05), (-0.11, 0.0)]
    # diagonal ribs and wall ribs (each a moulded rib hanging under the surface)
    for sx, sy in ((1, 1), (1, -1)):
        pts = [Vector((sx * t, sy * t, z(t, t) - 0.01)) for t in np.linspace(-a, a, 40)]
        P.sweep(pts, prof, 'trim', up=(0, 0, 1))
    for edge in range(4):
        pts = []
        for t in np.linspace(-a, a, 36):
            pts.append(Vector([(t, -a), (t, a), (-a, t), (a, t)][edge] + (z(*[(t, -a), (t, a), (-a, t), (a, t)][edge]) - 0.01,)))
        P.sweep(pts, prof, 'trim', up=(0, 0, 1))
    c = Vector((0, 0, z(0, 0)))
    lathe(P, (0, 0, c.z - 0.22), [(0.04, 0.0), (0.26, 0.04), (0.3, 0.12), (0.2, 0.22)], 'trim', seg=16)
    P.spike(c + Vector((0, 0, -0.18)), c + Vector((0, 0, -0.55)), 0.09, 'metal', 0.0, n=6)
    for k in range(4):
        aa = k * math.pi / 2 + math.pi / 4
        P.spike(c + Vector((math.cos(aa) * 0.2, math.sin(aa) * 0.2, -0.15)), c + Vector((math.cos(aa) * 0.32, math.sin(aa) * 0.32, -0.34)), 0.05, 'trim', 0.01, n=5)
    P.col_box(-2, -2, 3.3, 2, 2, 4.8)
    return P


# ---------------------------------------------------------------- piers and arcade
def pier_cluster():
    """Clustered pier: core + 8 shafts, moulded base, stiff-leaf capital, rib stubs springing into a vault. Up to z = 5 (vault spring at 3.3)."""
    P = Piece('SM_GehI_Pier_Cluster_5m', 121, 'int')
    P.box(-0.62, -0.62, 0, 0.62, 0.62, 0.3, 'trim', bevel=0.04)
    P.cyl((0, 0), 0.58, 0.3, 0.55, 'trim', n=8, r1=0.46)
    P.cyl((0, 0), 0.4, 0.3, 3.3, 'marble', n=16)
    shafts = [(math.cos(k * math.pi / 4) * (0.44 if k % 2 == 0 else 0.4), math.sin(k * math.pi / 4) * (0.44 if k % 2 == 0 else 0.4), 0.15 if k % 2 == 0 else 0.1) for k in range(8)]
    for (x, y, r) in shafts:
        P.cyl((x, y), r, 0.55, 3.3, 'marble', n=12)
        P.cyl((x, y), r + 0.025, 1.45, 1.55, 'trim', n=12)           # annulet bands
        P.cyl((x, y), r + 0.025, 2.4, 2.5, 'trim', n=12)
        P.cyl((x, y), r + 0.04, 0.4, 0.6, 'trim', n=12)
    for k in range(16):                                              # stiff-leaf capital: ring of curled leaf spikes
        a = k * math.pi / 8
        for lev, rr in ((3.3, 0.6), (3.45, 0.66)):
            p = Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, lev))
            P.spike(p, p + Vector((math.cos(a) * (rr - 0.5) * 0.7, math.sin(a) * (rr - 0.5) * 0.7, 0.13)), 0.06, 'trim', 0.015, n=5)
    P.cyl((0, 0), 0.72, 3.55, 3.75, 'trim', n=8)
    P.box(-0.75, -0.75, 3.75, 0.75, 0.75, 3.95, 'trim', bevel=0.03)
    prof = [(0.1, 0.0), (0.1, -0.1), (0.05, -0.15), (-0.05, -0.15), (-0.1, -0.1), (-0.1, 0.0)]
    for k in range(8):                                               # rib stubs fanning up from the capital
        a = k * math.pi / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        pts = [Vector((0, 0, 3.95)) + d * (0.5 + 0.5 * t) + Vector((0, 0, 0.9 * math.sqrt(t))) + d * 0.0 for t in np.linspace(0, 1, 10)]
        P.sweep(pts, prof, 'trim', up=(0, 0, 1))
    P.col_box(-0.62, -0.62, 0, 0.62, 0.62, 4.9)
    return P


def column_round():
    P = Piece('SM_GehI_Column_Fluted_5m', 122, 'int')
    P.cyl((0, 0), 0.66, 0, 0.35, 'trim', n=16)
    lathe(P, (0, 0, 0.35), [(0.56, 0), (0.5, 0.12), (0.46, 0.3)], 'trim', seg=24)
    P.cyl((0, 0), 0.44, 0.65, 4.2, 'marble', n=24)
    for k in range(12):                                          # spiral rope-flutes
        pts = [Vector((math.cos(a + k * math.pi / 6) * 0.45, math.sin(a + k * math.pi / 6) * 0.45, 0.65 + 3.55 * a / 5.0)) for a in np.linspace(0, 5.0, 60)]
        P.sweep(pts, [(0.045 * math.cos(2 * math.pi * i / 6), 0.045 * math.sin(2 * math.pi * i / 6)) for i in range(6)], 'trim', cap=False)
    lathe(P, (0, 0, 4.2), [(0.46, 0), (0.58, 0.12), (0.72, 0.4), (0.76, 0.56), (0.76, 0.78)], 'trim', seg=24)
    P.col_box(-0.5, -0.5, 0, 0.5, 0.5, 5.0)
    return P


def arcade_bay():
    """Wall with a big pointed arch (3 m wide, 4.85 high) through it: an arcade bay or a cathedral-style opening."""
    P = Piece('SM_GehI_Arcade_Bay_4m', 123, 'int')
    O = pointed(-1.5, 1.5, 0, 2.0, r=3.45)
    shell(P, [O], plinth=True, string=False, cornice=True, ring=True)
    W.walls_collision(P, [O])
    return P


# ---------------------------------------------------------------- stairs
STEP_R, STEP_T = 5.0 / 26, 0.3


def stair_flight(P, x0, x1, y0, z0, n, run, direction=1, mat='trim', bevel=0.012, under=0.5):
    """n steps from (y0, z0) rising along +y (direction=1) or -y (-1). Treads are bevelled slabs on a solid stepped mass with a sloping soffit."""
    rise = STEP_R
    fr = Frame((x0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    prof = []
    for i in range(n):
        ya = y0 + direction * run * i
        yb = y0 + direction * run * (i + 1)
        zt = z0 + rise * (i + 1)
        P._new_part()
        P.prism([[(ya, zt - rise - under * 0.0), (yb, zt - rise - under * 0.0), (yb, zt), (ya, zt)]], fr, 0.0, x1 - x0, mat, bevel=bevel, bevel_back=True) if False else None
        P.blk(((x0 + x1) / 2, (ya + yb) / 2, zt - 0.09), (x1 - x0, abs(yb - ya) + 0.04, 0.18), mat, bevel=bevel)
    # soffit: sloping slab under the flight
    ye = y0 + direction * run * n
    ze = z0 + rise * n
    poly = Polygon([(y0, z0), (ye, ze), (ye, ze - 0.2 - under), (y0, z0 - 0.2)]).buffer(0)
    pts = [(y0, z0 - 0.18), (ye, ze - 0.18), (ye, ze - 0.18 - under), (y0, z0 - 0.18 - under)]
    # stepped solid mass beneath treads
    mass = []
    for i in range(n):
        ya = y0 + direction * run * i
        yb = y0 + direction * run * (i + 1)
        zt = z0 + rise * (i + 1)
        mass.append(sbox(min(ya, yb), z0 - 0.3, max(ya, yb), zt - 0.18))
    solid = unary_union(mass)
    cut = Polygon([(y0, z0 - 0.3), (ye, ze - 0.18 - under), (ye, ze + 1), (y0 + direction * (-1 if False else 0), z0 - 0.3 - 5)]).buffer(0)
    soffit = Polygon([(y0, z0 - 0.3 - 0.0), (ye, ze - 0.18 - under), (ye + 10 * direction, ze - 0.18 - under), (ye + 10 * direction, -10), (y0, -10)]).buffer(0)
    keep = solid.difference(Polygon([(y0 - 1 * direction, z0 - 0.35), (ye, ze - 0.2 - under), (ye + 5 * direction, ze - under - 0.2), (ye + 5 * direction, z0 - 3), (y0 - 1 * direction, z0 - 3)]))
    for p in polys_of(keep, 1e-3):
        P._new_part(); P.prism(rings(p), fr, 0.04, x1 - x0 - 0.04, 'marble', shade=0.7)


def newel(P, x, y, z, h=1.3, mat='trim'):
    P.box(x - 0.14, y - 0.14, z, x + 0.14, y + 0.14, z + h, mat, bevel=0.02)
    P.spike((x, y, z + h), (x, y, z + h + 0.38), 0.12, mat, 0.0, n=4)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        P.spike((x + math.cos(a) * 0.1, y + math.sin(a) * 0.1, z + h + 0.05), (x + math.cos(a) * 0.2, y + math.sin(a) * 0.2, z + h + 0.22), 0.03, mat, 0.008, n=4)


def rail_run(P, a, b, h=0.95, mat='trim', balusters=True):
    """Gothic handrail along a ramp from a to b (3D points at floor level) with pointed-arch tracery panels as balusters."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    P.sweep([a + Vector((0, 0, h)), b + Vector((0, 0, h))], [(-0.06, -0.04), (0.06, -0.04), (0.06, 0.04), (-0.06, 0.04)], mat)
    P.sweep([a + Vector((0, 0, 0.12)), b + Vector((0, 0, 0.12))], [(-0.05, -0.05), (0.05, -0.05), (0.05, 0.05), (-0.05, 0.05)], mat)
    n = max(2, int(L / 0.28))
    for i in range(n):
        t = (i + 0.5) / n
        p = a + d * t
        P.spike(p + Vector((0, 0, 0.12)), p + Vector((0, 0, h)), 0.022, 'metal', 0.016, n=6)


def stairs_straight(width=2.4, name='SM_GehI_Stairs_Straight_5m', seed=131, grand=False):
    """26 steps, 5 m rise over 9.6 m. Starts at y = 0 (z = 0), arrives at y = 9.6 (z = 5). Carved side walls with spiked newels."""
    P = Piece(name, seed, 'int')
    n, run = 26, 0.37
    x0, x1 = -width / 2, width / 2
    stair_flight(P, x0, x1, 0.0, 0.0, n, run)
    L = n * run
    for s in (-1, 1):
        x = s * (width / 2 + 0.17)
        side = [(0, 0), (L, 5.0), (L, 5.0 + 1.0), (0, 1.0)]
        P._new_part()
        P.prism(rings(Polygon([(0, -0.5), (L, 4.5), (L, 5.0 + 0.9), (0, 0.9)])), Frame((x - 0.17, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.34, 'marble', bevel=0.025, shade=0.8)
        P._new_part()
        P.prism(rings(Polygon([(0, 0.9), (L, 5.9), (L, 6.02), (0, 1.02)])), Frame((x - 0.22, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.44, 'trim', bevel=0.02)
        newel(P, x, 0.15, 0.0, 1.0)
        newel(P, x, L - 0.15, 5.0, 1.0)
        if grand:
            newel(P, x, L * 0.5, 2.5, 1.0)
    for k in range(10):                      # blind tracery on the outer side walls
        pass
    P.col_box(x0 - 0.4, 0, 0, x1 + 0.4, L, 0.2)
    ang = math.atan2(5.0, L)
    P.col_box(x0, 0, 0, x1, L, 0.4)
    return P


def stairs_grand():
    return stairs_straight(4.0, 'SM_GehI_Stairs_Grand_Straight_5m', 132, grand=True)


def stairs_switchback():
    """Two flights with a landing, footprint 4 x 5.2 m. Foot at the middle of y = 0; lower flight on x < 0 climbing to the landing at y ~ 3.4
    (z = 2.5), upper flight on x > 0 coming back to the floor edge at y = 0 (z = 5)."""
    P = Piece('SM_GehI_Stairs_Switchback_5m', 133, 'int')
    n, run = 13, 0.28
    L = n * run
    stair_flight(P, -1.85, -0.2, 0.0, 0.0, n, run)
    stair_flight(P, 0.2, 1.85, L + 1.5, 2.5, n, run, direction=-1)
    # landing
    P._new_part(); P.prism([[(-2, 0), (2, 0), (2, 1.9), (-2, 1.9)]], Frame((0, L, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 2.15, 2.5, 'trim', bevel=0.02)
    P._new_part(); P.prism([[(-2, 0), (2, 0), (2, 1.9), (-2, 1.9)]], Frame((0, L, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.0, 2.15, 'marble', shade=0.6)
    # a central dividing wall carved with blind arcading, with newels
    P._new_part()
    P.prism(rings(Polygon([(0, 0), (L, 0), (L, 2.5 + 0.9), (0, 5.9)] if False else [(0, 0), (L + 1.5, 0), (L + 1.5, 3.4), (L, 3.4), (0, 5.9 + 0)])), Frame((-0.12, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.24, 'marble', bevel=0.02) if False else None
    for xx in (-1.97, 1.97):
        newel(P, xx, 0.15, 0.0, 1.0)
    newel(P, -1.97, L + 1.7, 2.5, 1.0); newel(P, 1.97, L + 1.7, 2.5, 1.0)
    rail_run(P, (-1.97, 0, 0), (-1.97, L, 2.5)); rail_run(P, (1.97, L + 1.5, 2.5), (1.97, L + 1.5 - L, 5.0 + 0.0))
    rail_run(P, (-0.03, 0, 0), (-0.03, L, 2.5)); rail_run(P, (0.03, L + 1.5, 2.5), (0.03, 1.5, 5.0))
    rail_run(P, (-1.97, L + 1.9, 2.5), (1.97, L + 1.9, 2.5))
    P.col_box(-2, 0, 0, 0, L, 1.3); P.col_box(0, 1.5, 0, 2, L + 1.9, 3.8); P.col_box(-2, L, 0, 2, L + 1.9, 2.5)
    return P


def stairs_spiral(open_=False):
    """Spiral stair, one turn up 5 m (26 steps). Newel version: solid carved newel; open version: hollow well with a spiked iron helix rail."""
    P = Piece('SM_GehI_Stairs_Spiral_Open_5m' if open_ else 'SM_GehI_Stairs_Spiral_Newel_5m', 134 + open_, 'int')
    n = 26
    ri, ro = (0.95, 2.0) if open_ else (0.42, 2.1)
    da = 2 * math.pi / n
    for i in range(n):
        a0, a1 = i * da - 0.01, (i + 1) * da + 0.01
        zt = STEP_R * (i + 1)
        pts = [(math.cos(a) * r, math.sin(a) * r) for r, aa in ((ri, (a0, a1)), (ro, (a1, a0))) for a in aa]
        ring = [(math.cos(a0) * ri, math.sin(a0) * ri), (math.cos(a1) * ri, math.sin(a1) * ri), (math.cos(a1) * ro, math.sin(a1) * ro), (math.cos(a0) * ro, math.sin(a0) * ro)]
        P._new_part()
        P.prism([ring], Frame((0, 0, zt - 0.2), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.2, 'trim', bevel=0.015, bevel_back=True)
        if not open_:
            P._new_part()
            ring2 = [(math.cos(a0) * ri, math.sin(a0) * ri), (math.cos(a1) * ri, math.sin(a1) * ri), (math.cos(a1) * (ro - 0.0), math.sin(a1) * ro), (math.cos(a0) * ro, math.sin(a0) * ro)]
        else:
            ring2 = None
    if not open_:
        P.cyl((0, 0), ri + 0.02, 0, 5.2, 'marble', n=16)
        for k in range(5):
            P.cyl((0, 0), ri + 0.07, 0.5 + k * 1.0, 0.62 + k * 1.0, 'trim', n=16)
        P.cyl((0, 0), ri + 0.18, 0, 0.3, 'trim', n=16)
        # handrail on the wall side is the tower wall; an iron rail on the newel side
        pts = [Vector((math.cos(a) * (ri + 0.12), math.sin(a) * (ri + 0.12), 0.95 + 5.0 * a / (2 * math.pi))) for a in np.linspace(0, 2 * math.pi, 80)]
        P.sweep(pts, [(0.03 * math.cos(2 * math.pi * k / 6), 0.03 * math.sin(2 * math.pi * k / 6)) for k in range(6)], 'metal')
    else:
        R = ri
        pts = [Vector((math.cos(a) * R, math.sin(a) * R, 1.0 + 5.0 * a / (2 * math.pi))) for a in np.linspace(0, 2 * math.pi, 96)]
        P.sweep(pts, [(0.05, -0.04), (0.05, 0.04), (-0.05, 0.04), (-0.05, -0.04)], 'trim')
        lo = [Vector((math.cos(a) * R, math.sin(a) * R, 0.1 + 5.0 * a / (2 * math.pi))) for a in np.linspace(0, 2 * math.pi, 96)]
        P.sweep(lo, [(0.04, -0.04), (0.04, 0.04), (-0.04, 0.04), (-0.04, -0.04)], 'trim')
        for i in range(n * 2):
            a = i * da / 2 + 0.05
            z0 = 0.1 + 5.0 * a / (2 * math.pi)
            p = Vector((math.cos(a) * R, math.sin(a) * R, z0))
            P.spike(p, p + Vector((0, 0, 0.9)), 0.022, 'metal', 0.012, n=5)
            if i % 2 == 0:
                P.spike(p + Vector((0, 0, 0.9)), p + Vector((0, 0, 1.08)), 0.05, 'metal', 0.0, n=4)
        # central iron-bound post at the bottom
        newel(P, ri, 0, 0.0, 1.3)
    P.col_box(-ro, -ro, 0, ro, ro, 0.4)
    P.col_box(-ri, -ri, 0, ri, ri, 5.2) if not open_ else None
    return P


# ---------------------------------------------------------------- balustrade, gallery
def balustrade():
    """4 m pierced tracery rail, 1.1 m tall, standing on its plinth. Pivot at the middle of the foot; runs along x."""
    P = Piece('SM_GehI_Balustrade_Tracery_4m', 141, 'int')
    holes = []
    for k in range(8):
        x = -1.75 + k * 0.5
        holes.append(pointed(x - 0.17, x + 0.17, 0.34, 0.62, r=0.4))
        holes.append(circle(x, 0.9, 0.09))
    region = sbox(-2, 0, 2, 1.12).difference(unary_union(holes))
    fr = Frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
    for p in polys_of(region, 1e-4):
        P._new_part(); P.prism(rings(p.simplify(0.002)), fr, -0.07, 0.07, 'marble', bevel=0.012, shade=0.9)
    P.box(-2, -0.12, 0, 2, 0.12, 0.2, 'trim', bevel=0.025)
    P.box(-2, -0.1, 1.04, 2, 0.1, 1.16, 'trim', bevel=0.03)
    P.col_box(-2, -0.12, 0, 2, 0.12, 1.16)
    return P


def balcony():
    """Cantilevered balcony, 4 m wide, projecting 1.3 m from a wall face at y = 0 (towards -y), floor at z = 0, on three-step stone corbels."""
    P = Piece('SM_GehI_Balcony_Corbelled_4m', 142, 'int')
    P.box(-2, -1.3, -0.3, 2, 0.0, 0.0, 'trim', bevel=0.03)
    P.box(-2, -1.3, -0.3, 2, 0.0, 0.0, 'marble', bevel=0.0) if False else None
    for i in range(-3, 4):
        x = i * 0.55
        for j, (d, z0, h) in enumerate(((0.45, -0.6, 0.3), (0.85, -0.9, 0.3), (1.15, -1.18, 0.28))):
            P.blk((x, -d / 2 - 0.0, z0 + h / 2), (0.34 - j * 0.04, d, h), 'trim', bevel=0.03)
        P.spike((x, -0.55, -1.25), (x, -0.5, -1.7), 0.09, 'trim', 0.0, n=4)
    for k in range(4):
        pass
    P.col_box(-2, -1.3, -0.3, 2, 0, 0.0)
    P.col_box(-2, -1.35, 0, 2, -1.2, 1.15)
    # tracery rail along the front and the two sides
    holes = unary_union([pointed(-1.75 + k * 0.5 - 0.17, -1.75 + k * 0.5 + 0.17, 0.34, 0.62, r=0.4) for k in range(8)] + [circle(-1.75 + k * 0.5, 0.9, 0.09) for k in range(8)])
    reg = sbox(-2, 0, 2, 1.12).difference(holes)
    for p in polys_of(reg, 1e-4):
        P._new_part(); P.prism(rings(p.simplify(0.002)), Frame((0, -1.25, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), -0.07, 0.07, 'marble', bevel=0.012)
    P.box(-2, -1.37, 0, 2, -1.13, 0.2, 'trim', bevel=0.025)
    P.box(-2, -1.35, 1.04, 2, -1.15, 1.16, 'trim', bevel=0.03)
    for s in (-1, 1):
        P.box(s * 1.94 - 0.06, -1.3, 0, s * 1.94 + 0.06, 0.0, 0.2, 'trim', bevel=0.02)
        P.box(s * 1.94 - 0.06, -1.3, 1.04, s * 1.94 + 0.06, 0.0, 1.16, 'trim', bevel=0.02)
        newel(P, s * 1.94, -1.25, 0.0, 1.2)
    return P
