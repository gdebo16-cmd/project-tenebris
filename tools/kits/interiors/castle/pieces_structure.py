"""Structure: halls walls, hearth wall, panelled chamber walls, floors, vaults, roof trusses, columns, galleries, tower pieces."""
from lib import *
from stone import *
from shapes import *
from carving import relief, carve_face
from hmap import HMap
import pieces_walls as W

L = CELL
T = WT


# ----------------------------------------------------------------------------- hall walls (two storeys, 6 m)
def ring_xz(P, cx, cz, R, w, depth, mat='stone', n=22):
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        ax = Vector((-math.sin(a), 0, math.cos(a)))
        az = Vector((math.cos(a), 0, math.sin(a)))
        ay = az.cross(ax)
        P.blk((cx + R * math.cos(a), 0, cz + R * math.sin(a)), (2 * math.pi * R / n * 1.02, depth, w), mat, basis=(ax, ay, az), bevel=0.014,
              lump=0.002, res=0.3, wonky=0.0015)


def hall_window_tracery(P, o):
    """Three lancet lights under the big head, a rose above them; mullions and a transom of cut stone, iron saddle bars."""
    mw = o.W / 3
    xs = [o.x0 + mw * k for k in range(4)]
    for x in xs[1:3]:
        P.blk((x, 0, (o.z0 + o.zs) / 2 + 0.4), (0.1, 0.3, o.zs - o.z0 + 0.8), 'stone', bevel=0.02, lump=0.002, res=0.4, wonky=0.002, chips=0.006)
    for k in range(3):
        sub = Opening(xs[k] + 0.05, xs[k + 1] - 0.05, o.z0, o.zs + 0.55, rise=mw * 0.62, kind='pointed')
        sub_zs = o.zs + 0.55
        sub = Opening(xs[k] + 0.05, xs[k + 1] - 0.05, o.z0, sub_zs, rise=mw * 0.62)
        arch_ring(P, sub, 0.3, t=0.075, depth=0.3, label=False)
    ring_xz(P, o.cx, o.zs + 1.35, 0.28, 0.07, 0.3)
    ring_xz(P, o.cx, o.zs + 1.35, 0.13, 0.05, 0.3, n=10)
    for z in (o.z0 + 0.8, o.z0 + 1.5):
        P.blk((o.cx, 0, z), (o.W, 0.04, 0.035), 'iron', bevel=0.008, lump=0, res=0.6)


def hall_window():
    o = Opening(-0.95, 0.95, 2.1, 3.9, rise=1.5)
    P = W.masonry_bay('SM_CastleI_Wall_Hall_Window_Tracery_6m', [o], Hh=6.0, seed=11, extra=lambda P: hall_window_tracery(P, o))
    return P


def hall_plain():
    return W.masonry_bay('SM_CastleI_Wall_Hall_Plain_6m', [], Hh=6.0, seed=12)


def hall_door():
    return W.masonry_bay('SM_CastleI_Wall_Hall_GreatDoor_6m', [Opening(-1.15, 1.15, 0.0, 2.5, rise=1.55)], Hh=6.0, seed=13)


def hall_arcade_6m():
    """Hall wall with an arcade opening at ground level and a pair of lancets in the clerestory above, for hall aisles."""
    os_ = [Opening(-1.4, 1.4, 0.0, 2.2, rise=1.6), Opening(-0.55, -0.15, 4.0, 4.6, rise=0.5), Opening(0.15, 0.55, 4.0, 4.6, rise=0.5)]
    return W.masonry_bay('SM_CastleI_Wall_Hall_Arcade_Clerestory_6m', os_, Hh=6.0, seed=14, label=False)


# ----------------------------------------------------------------------------- hearth wall
def hearth_wall():
    """The great hall fireplace: a 2.6 m opening in a 6 m wall, carved mantel, projecting hood that tapers into the wall, iron fire-back."""
    P = Piece('SM_CastleI_Wall_Hall_Fireplace_6m', 61)
    o = Opening(-1.3, 1.3, 0.0, 1.9, kind='rect', ztop=1.9)
    ashlar_slab(P, -L / 2, L / 2, 0, 6.0, T, [o], seed=15, res=0.02)
    # recess: the opening is closed behind by a fire-back so it is a niche 0.45 m deep from the room face
    P.blk((0, -0.12, 0.95), (2.7, 0.32, 1.95), 'iron', bevel=0.02, lump=0.006, res=0.3, wonky=0.004, chips=0.0)
    for k in range(-4, 5):
        P.blk((k * 0.3, -0.0, 0.95), (0.02, 0.02, 1.8), 'iron', bevel=0.004, lump=0.0, res=0.8)
    # jambs and lintel proud of the room face
    for s in (-1, 1):
        P.blk((s * 1.5, T / 2 + 0.12, 1.0), (0.4, 0.34, 2.05), 'stone', bevel=0.03, lump=0.004, res=0.3, wonky=0.003, chips=0.01)
        P.blk((s * 1.5, T / 2 + 0.12, 2.15), (0.5, 0.42, 0.25), 'stone', bevel=0.04, lump=0.004, res=0.4, wonky=0.003)
    P.blk((0, T / 2 + 0.12, 2.05), (3.5, 0.4, 0.3), 'stone', bevel=0.035, lump=0.004, res=0.4, wonky=0.003, chips=0.01)
    # carved mantel frieze
    P.blk((0, T / 2 + 0.22, 2.35), (3.6, 0.5, 0.22), 'stone', bevel=0.03, lump=0.003, res=0.5, wonky=0.002)
    carve_face(P, 'scroll', (0, T / 2 + 0.47, 2.35), (1, 0, 0), (0, 0, 1), (0, 1, 0), 3.2, 0.16, seed=33, mat='stone')
    # hood: stepped corbelled courses rising to meet the wall at 5 m
    levels = [(2.6, 0.95), (3.0, 0.8), (3.4, 0.62), (3.8, 0.45), (4.2, 0.3), (4.6, 0.16)]
    for z, proj in levels:
        wd = 3.5 - (z - 2.6) * 0.25
        P.blk((0, T / 2 + proj / 2, z), (wd, proj, 0.4), 'stone', bevel=0.03, lump=0.004, res=0.4, wonky=0.003, chips=0.012,
              shade=(P.r.uniform(.85, 1),) * 3)
    P.col(-2.0, -T / 2, 0, -1.3, T / 2 + 0.3, 6.0)
    P.col(1.3, -T / 2, 0, 2.0, T / 2 + 0.3, 6.0)
    P.col(-1.3, -T / 2, 1.9, 1.3, T / 2 + 0.3, 6.0)
    P.col(-1.3, -T / 2, 0, 1.3, -0.2, 1.9)
    # hearthstone and andirons
    P.blk((0, T / 2 + 0.5, 0.05), (3.2, 1.3, 0.1), 'stone', bevel=0.02, lump=0.004, res=0.5, wonky=0.003, chips=0.01)
    for s in (-1, 1):
        P.blk((s * 0.8, 0.45, 0.35), (0.07, 0.07, 0.5), 'iron', bevel=0.015, lump=0.0, res=0.6)
        P.blk((s * 0.8, 0.45, 0.14), (0.06, 0.9, 0.06), 'iron', bevel=0.012, lump=0.0, res=0.6)
        ell(P, (s * 0.8, 0.45, 0.62), (0.06, 0.06, 0.06), 'iron', n=(8, 6))
    for k in range(5):
        P.blk((0, 0.4 + 0.02 * k, 0.12 + 0.1 * (k % 2)), (1.2 - 0.1 * k, 0.12, 0.12), 'timber', bevel=0.03, lump=0.01, res=0.3, wonky=0.01)
    P.blk((0, 0.3, 0.1), (1.0, 0.4, 0.06), 'glow', bevel=0.02, res=0.4, wonky=0.01)
    return P


# ----------------------------------------------------------------------------- panelled chamber walls (oak below, plaster above)
def linenfold(P, x0, z0, w, h, y, seed=1):
    """A carved linenfold panel on the +y face: folds across the width, ends tucked in, the old oak way."""
    nx, nz = int(w / 0.014), int(h / 0.014)
    rows = []
    for j in range(nz + 1):
        row = []
        for i in range(nx + 1):
            u, v = i / nx, j / nz
            fold = 0.5 + 0.5 * math.sin(v * 2 * math.pi * 4 - math.pi / 2)             # 4 folds up the panel
            end = smooth(min(u, 1 - u) / 0.14)                                          # tapered ends
            d = 0.012 * fold * end + 0.004 * end
            d *= 0.7 + 0.3 * math.sin(u * 12)
            row.append((x0 + w * u, y + d, z0 + h * v))
        rows.append(row)
    for j in range(nz):
        for i in range(nx):
            k = 0.7 + 0.3 * ((rows[j][i][1] - y) / 0.016)
            P.shade = (k, k, k)
            P.quad([rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]][::-1], 'timber')


def panelling(P, x0, x1, ztop, skip=None, y=T / 2):
    """Oak wainscot with rail, stiles and linenfold panels on the +y face, between x0..x1 up to ztop."""
    n = max(1, int(round((x1 - x0) / 0.56)))
    pw = (x1 - x0) / n
    P.blk(((x0 + x1) / 2, y + 0.04, 0.09), (x1 - x0, 0.08, 0.18), 'timber', bevel=0.02, lump=0.002, res=0.5, wonky=0.002)          # skirting
    P.blk(((x0 + x1) / 2, y + 0.045, ztop - 0.04), (x1 - x0, 0.1, 0.08), 'timber', bevel=0.025, lump=0.002, res=0.5, wonky=0.002)  # cap rail
    P.blk(((x0 + x1) / 2, y + 0.04, 0.2 + 0.05), (x1 - x0, 0.07, 0.1), 'timber', bevel=0.02, lump=0.002, res=0.5)               # bottom rail
    for i in range(n + 1):
        P.blk((x0 + i * pw, y + 0.04, ztop / 2), (0.09, 0.07, ztop - 0.1), 'timber', bevel=0.018, lump=0.002, res=0.5, wonky=0.002)
    for i in range(n):
        if skip and skip(x0 + (i + 0.5) * pw):
            continue
        linenfold(P, x0 + i * pw + 0.055, 0.31, pw - 0.11, ztop - 0.31 - 0.12, y + 0.02, seed=i)


def plaster(P, x0, x1, z0, z1, y, seed=1, skip=None):
    """Limewash plaster: a thin slab with soft trowel waves, over the stone."""
    nx, nz = int((x1 - x0) / 0.04), int((z1 - z0) / 0.04)
    xs = np.linspace(x0, x1, nx + 1)
    zs = np.linspace(z0, z1, nz + 1)
    X, Z = np.meshgrid(xs, zs)
    d = vnoise(X, Z, seed + 3, scales=((3, 0.006), (9, 0.004), (24, 0.0015))) + 0.01
    Y = y + d
    keep = np.ones((nz, nx), bool)
    if skip:
        cx = (X[:-1, :-1] + X[1:, 1:]) / 2
        cz = (Z[:-1, :-1] + Z[1:, 1:]) / 2
        keep = ~skip(cx, cz)
    surface(P, X, Y, Z, keep, np.full(keep.shape, 0.95), 'wall', flip=True)


def panelled_bay(name, opening=None, seed=1):
    P = Piece(name, seed)
    os_ = [opening] if opening else []
    ashlar_slab(P, -L / 2, L / 2, 0, H, T, os_, seed=seed, res=0.025)
    for o in os_:
        arch_ring(P, o, T)
        quoins(P, o, T)
    W.plinth(P, -L / 2, L / 2, T, both=False)
    W.col_wall(P, -L / 2, L / 2, H, os_)
    skipf = None
    if opening and opening.z0 < 0.2:                # a door: no panelling over the doorway (with a margin for the quoins)
        skipf = lambda x: opening.x0 - 0.35 < x < opening.x1 + 0.35
        panelling(P, -L / 2 + 0.1, L / 2 - 0.1, 1.45, skip=skipf)
        # door ends of the rail: simply stop at the jamb quoins
    elif opening:                                   # a window: panelling stops under the sill
        panelling(P, -L / 2 + 0.1, L / 2 - 0.1, 0.9)
    else:
        panelling(P, -L / 2 + 0.1, L / 2 - 0.1, 1.45)
    zb = 0.9 if (opening and opening.z0 > 0.2) else 1.45
    shell = (lambda cx, cz: opening.inside(cx, cz, e=0.14) if opening else np.zeros_like(cx, bool))
    plaster(P, -L / 2 + 0.1, L / 2 - 0.1, zb, H - 0.25, T / 2 + 0.02, seed, skip=shell)
    # painted frieze line and cornice stone under the ceiling
    P.blk((0, T / 2 + 0.05, H - 0.1), (L, 0.12, 0.2), 'stone', bevel=0.03, lump=0.003, res=0.5, wonky=0.002)
    return P


def panelled_plain():
    return panelled_bay('SM_CastleI_Wall_Panelled_Plain_4m', None, 71)


def panelled_door():
    return panelled_bay('SM_CastleI_Wall_Panelled_Door_4m', W.door_open(), 72)


def panelled_window():
    return panelled_bay('SM_CastleI_Wall_Panelled_Window_4m', Opening(-0.45, 0.45, 1.0, 1.9, rise=0.75), 73)


# ----------------------------------------------------------------------------- columns and piers
def column_round(h=6.0, name=None, R=0.5):
    """Hall pier: round shaft of coursed drums on a moulded base, capital with a carved leaf collar, springing block."""
    P = Piece(name or ('SM_CastleI_Column_Round_%dm' % h), 81)
    prof = [(R * 1.45, 0.0), (R * 1.45, 0.12), (R * 1.25, 0.22), (R * 1.12, 0.3), (R * 1.0, 0.36)]
    lathe(P, (0, 0, 0), [(0.01, 0.0)] + prof, 'stone', seg=28, wob=0.004, shade=(0.9, 0.9, 0.9))
    P.blk((0, 0, 0.14), (R * 3.0, R * 3.0, 0.28), 'stone', bevel=0.04, lump=0.004, res=0.5, wonky=0.003, chips=0.01)
    z = 0.36
    n = max(2, int((h - 1.4) / 0.62))
    dz = (h - 1.4 - 0.36 + 0.36) / n
    for i in range(n):
        k = P.r.uniform(0.84, 1.0)
        lathe(P, (0, 0, 0), [(R * 0.98, z + 0.0), (R * 1.0, z + 0.015), (R * 1.0, z + dz - 0.015), (R * 0.98, z + dz)], 'stone', seg=28, wob=0.005, shade=(k, k, k))
        z += dz
    # capital: bell with a ring of carved leaves
    zc = h - 1.04
    lathe(P, (0, 0, 0), [(R * 0.98, zc), (R * 1.05, zc + 0.1), (R * 1.18, zc + 0.3), (R * 1.35, zc + 0.5), (R * 1.35, zc + 0.6), (R * 1.5, zc + 0.64),
                         (R * 1.5, zc + 0.9), (R * 1.35, zc + 0.94)], 'stone', seg=28, wob=0.004, shade=(0.92, 0.92, 0.92))
    for k in range(14):
        a = 2 * math.pi * k / 14
        ax = Vector((-math.sin(a), math.cos(a), 0))
        az = Vector((math.cos(a), math.sin(a), 0))
        P.blk((az.x * R * 1.14, az.y * R * 1.14, zc + 0.26), (0.2, 0.1, 0.36), 'stone', basis=(ax, az, (0, 0, 1)), bevel=0.035, lump=0.008, res=0.3,
              wonky=0.01, chips=0.0)
        P.blk((az.x * R * 1.3, az.y * R * 1.3, zc + 0.44), (0.2, 0.1, 0.2), 'stone', basis=(ax, az, (0, 0, 1)), bevel=0.04, lump=0.008, res=0.3, wonky=0.01)
    P.blk((0, 0, h - 0.07), (R * 3.2, R * 3.2, 0.14), 'stone', bevel=0.03, lump=0.003, res=0.5, wonky=0.003)
    P.hulls.append([(R * math.cos(2 * math.pi * k / 12), R * math.sin(2 * math.pi * k / 12), z) for k in range(12) for z in (0.0, h)])
    return P


def column_clustered(h=6.0):
    """A clustered pier: a square core with eight slim shafts (four round, four filleted) so the vault ribs can spring off each."""
    P = Piece('SM_CastleI_Column_Clustered_%dm' % h, 82)
    P.blk((0, 0, 0.2), (1.6, 1.6, 0.4), 'stone', bevel=0.05, lump=0.004, res=0.5, wonky=0.003, chips=0.01)
    P.blk((0, 0, 0.45), (1.34, 1.34, 0.12), 'stone', bevel=0.04, lump=0.003, res=0.5)
    P.blk((0, 0, h / 2), (0.7, 0.7, h), 'stone', bevel=0.04, lump=0.004, res=0.5, wonky=0.003, chips=0.01)
    for k in range(8):
        a = math.pi / 4 * k
        r = 0.46 if k % 2 == 0 else 0.4
        sw = 0.16 if k % 2 == 0 else 0.12
        z = 0.5
        n = int((h - 1.3) / 0.7)
        dz = (h - 1.3 - 0.5) / n if n else 0.7
        for i in range(n):
            kk = P.r.uniform(0.85, 1.0)
            lathe(P, (r * math.cos(a), r * math.sin(a), 0), [(sw * 0.98, z), (sw, z + 0.012), (sw, z + dz - 0.012), (sw * 0.98, z + dz)], 'stone', seg=10, wob=0.004, shade=(kk, kk, kk))
            z += dz
        lathe(P, (r * math.cos(a), r * math.sin(a), 0), [(sw, h - 0.8), (sw * 1.3, h - 0.62), (sw * 1.5, h - 0.35), (sw * 1.6, h - 0.1), (sw * 1.6, h - 0.04)], 'stone', seg=10, wob=0.004)
    P.blk((0, 0, h - 0.07), (1.5, 1.5, 0.14), 'stone', bevel=0.03, lump=0.003, res=0.5, wonky=0.003)
    P.col(-0.7, -0.7, 0, 0.7, 0.7, h)
    return P


def pilaster_shafts(h=6.0):
    """Wall shafts that carry the vault ribs: a triple shaft on a corbel stone, back flat against the wall (y = 0 at the wall's room face)."""
    P = Piece('SM_CastleI_WallShaft_Triple_%dm' % h, 83)
    P.blk((0, 0.18, 0.15), (0.9, 0.36, 0.3), 'stone', bevel=0.04, lump=0.004, res=0.5, wonky=0.003, chips=0.01)
    for dx, r in ((-0.22, 0.09), (0, 0.13), (0.22, 0.09)):
        z = 0.3
        n = max(2, int((h - 1.0) / 0.55))
        dz = (h - 1.0 - 0.3) / n
        for i in range(n):
            kk = P.r.uniform(0.85, 1.0)
            lathe(P, (dx, 0.18, 0), [(r * 0.97, z), (r, z + 0.01), (r, z + dz - 0.01), (r * 0.97, z + dz)], 'stone', seg=12, wob=0.004, shade=(kk, kk, kk))
            z += dz
        lathe(P, (dx, 0.18, 0), [(r, h - 0.7), (r * 1.4, h - 0.5), (r * 1.7, h - 0.25), (r * 1.8, h - 0.05)], 'stone', seg=12, wob=0.004)
    P.blk((0, 0.18, h - 0.06), (0.9, 0.36, 0.12), 'stone', bevel=0.03, lump=0.003, res=0.5)
    P.col(-0.45, 0, 0, 0.45, 0.36, h)
    return P


def free_arch(W_=4.0, rise=3.0):
    """A free-standing pointed archway 4 m clear, the arcade arch between hall piers. Origin on the spring line centre; top at rise + ring."""
    P = Piece('SM_CastleI_Arch_Pointed_Free_4m', 84)
    o = Opening(-W_ / 2, W_ / 2, 0.0, 0.0, rise=rise)
    arch_ring(P, o, 0.9, t=0.4, label=False, depth=0.9)
    for s in (-1, 1):
        P.hulls.append([(s * (W_ / 2 + 0.4), -0.45, 0), (s * W_ / 2, -0.45, 0), (s * W_ / 2, 0.45, 0), (s * (W_ / 2 + 0.4), 0.45, 0),
                        (s * (W_ / 2 + 0.4), -0.45, 0.6), (s * W_ / 2, -0.45, 0.6), (s * W_ / 2, 0.45, 0.6), (s * (W_ / 2 + 0.4), 0.45, 0.6)])
    return P


# ----------------------------------------------------------------------------- floors
def _rim_closed(P, X, Y, Z, thick, mat='stone'):
    """Close a heightfield slab: walls down from the rim of the top surface to z = -thick, and a bottom n-gon."""
    n_z, n_x = X.shape
    rim = []
    for i in range(n_x):                      # bottom edge, left to right
        rim.append((0, i))
    for j in range(1, n_z):
        rim.append((j, n_x - 1))
    for i in range(n_x - 2, -1, -1):
        rim.append((n_z - 1, i))
    for j in range(n_z - 2, 0, -1):
        rim.append((j, 0))
    top = [(X[a, b], Y[a, b], Z[a, b]) for a, b in rim]
    low = [(x, y, -thick) for x, y, _ in top]
    P.shade = (0.5, 0.5, 0.5)
    for k in range(len(top)):
        k2 = (k + 1) % len(top)
        P.quad([top[k], top[k2], low[k2], low[k]], mat)
    P.quad(low[::-1], mat)


def floor_flagstone(name='SM_CastleI_Floor_Flagstone_4x4', seed=5, size=4.0, hr=(0.5, 0.9), lr=(0.6, 1.3), thick=0.4, res=0.025, holes=(), mat='stone'):
    """Cut flagstones laid in coursed bond, every stone a little tilted and pillowed, joints closed. Edges are joint lines, so tiles butt flush."""
    P = Piece(name, seed)
    n = int(round(size / res))
    xs = np.linspace(0, size, n + 1)
    U, V = np.meshgrid(xs, xs)
    d, k, _ = ashlar_field(U, V, seed, hr=hr, lr=lr, joint=0.014, wob=1.2, dome=0.006, ew=(0.02, 0.045))
    d = np.minimum(d, 0.0)
    X, Y = U - size / 2, V - size / 2
    keep = np.ones((n, n), bool)
    if holes:
        cx = (X[:-1, :-1] + X[1:, 1:]) / 2
        cy = (Y[:-1, :-1] + Y[1:, 1:]) / 2
        for hfn in holes:
            keep &= ~hfn(cx, cy)
    kc = (k[:-1, :-1] + k[1:, 1:]) / 2
    surface(P, X, Y, d, keep, kc, mat, flip=False)
    if not holes:
        _rim_closed(P, X, Y, d, thick, mat)
    else:
        # closed bottom under the kept area, rim walls where a cell is kept next to a removed one
        kp = np.pad(keep, 1, constant_values=False)
        P.shade = (0.5, 0.5, 0.5)
        for j in range(n):
            for i in range(n):
                if not keep[j, i]:
                    continue
                P.quad([(X[j, i], Y[j, i], -thick), (X[j + 1, i], Y[j + 1, i], -thick), (X[j + 1, i + 1], Y[j + 1, i + 1], -thick), (X[j, i + 1], Y[j, i + 1], -thick)], mat)
                for (dj, di, a, b) in ((0, -1, (j + 1, i), (j, i)), (0, 1, (j, i + 1), (j + 1, i + 1)), (-1, 0, (j, i), (j, i + 1)), (1, 0, (j + 1, i + 1), (j + 1, i))):
                    if not kp[j + 1 + dj, i + 1 + di]:
                        P.quad([(X[a], Y[a], d[a]), (X[b], Y[b], d[b]), (X[b], Y[b], -thick), (X[a], Y[a], -thick)], mat)
    P.col(-size / 2, -size / 2, -thick, size / 2, size / 2, 0.0) if not holes else None
    return P


def floor_checker(name='SM_CastleI_Floor_Marble_Checker_4x4', seed=6, size=4.0, thick=0.4, res=0.025):
    """Black-and-cream marble in 0.5 m squares, each slab a hair off its neighbour, fine joints, polished (low roughness in the material)."""
    P = Piece(name, seed)
    n = int(round(size / res))
    xs = np.linspace(0, size, n + 1)
    U, V = np.meshgrid(xs, xs)
    sq = 0.5
    fu = (U / sq) % 1.0
    fv = (V / sq) % 1.0
    e = np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) * sq
    t = smooth(e / 0.02)
    rng = np.random.default_rng(seed)
    ci = (np.floor(U / sq + 1e-6).astype(int) % 100) * 100 + (np.floor(V / sq + 1e-6).astype(int) % 100)
    off = rng.uniform(-0.0015, 0.0015, 10000)[ci % 10000]
    d = np.minimum(-0.006 * (1 - t) + off * t + vnoise(U, V, seed, scales=((40, 0.0003),)), 0.0)
    X, Y = U - size / 2, V - size / 2
    # material per cell: floor (dark) / trim (cream marble)
    cxm = (U[:-1, :-1] + U[1:, 1:]) / 2
    cym = (V[:-1, :-1] + V[1:, 1:]) / 2
    chk = ((np.floor(cxm / sq) + np.floor(cym / sq)) % 2).astype(int)
    for j in range(n):
        for i in range(n):
            q = [(X[j, i], Y[j, i], d[j, i]), (X[j, i + 1], Y[j, i + 1], d[j, i + 1]), (X[j + 1, i + 1], Y[j + 1, i + 1], d[j + 1, i + 1]), (X[j + 1, i], Y[j + 1, i], d[j + 1, i])]
            k = 0.88 + 0.12 * math.sin((i // 20) * 3.1 + (j // 20) * 1.7)
            P.shade = (k, k, k)
            P.quad(q, 'floor' if chk[j, i] else 'trim')
    _rim_closed(P, X, Y, d, thick, 'stone')
    P.col(-size / 2, -size / 2, -thick, size / 2, size / 2, 0.0)
    return P


def floor_joisted(name='SM_CastleI_Floor_Joisted_Oak_4x4', hole=None, seed=7):
    """An upper floor: oak boards on exposed joists and a carved summer beam (these are the ceiling of the room below).
    Top of the boards z = 0; joists hang to z = -0.34. `hole` = (x0, x1, y0, y1) leaves a stairwell."""
    P = Piece(name, seed)
    def inhole(x0, x1, y0, y1, m=0.0):
        return hole and x1 > hole[0] - m and x0 < hole[1] + m and y1 > hole[2] - m and y0 < hole[3] + m
    # boards along x, 0.2 wide with a dark seam
    nb = 20
    for i in range(nb):
        y = -2 + (i + 0.5) * (4.0 / nb)
        y0, y1 = y - 4.0 / nb / 2, y + 4.0 / nb / 2
        segs = [(-2.0, 2.0)]
        if hole and y1 > hole[2] and y0 < hole[3]:
            segs = [(-2.0, hole[0]), (hole[1], 2.0)]
        for xa, xb in segs:
            if xb - xa < 0.05:
                continue
            k = P.r.uniform(0.72, 1.0)
            # a few boards are two lengths with a butt joint
            P.blk(((xa + xb) / 2, y, -0.035), (xb - xa - 0.004, 4.0 / nb - 0.008, 0.07), 'floor', bevel=0.01, lump=0.002, res=0.3, wonky=0.0012,
                  chips=0.004, shade=(k, k, k))
    # joists across (along y), 5 at 0.8 m, ends on the walls
    for i in range(5):
        x = -1.6 + i * 0.8
        segs = [(-2.0, 2.0)]
        if hole and hole[0] - 0.12 < x < hole[1] + 0.12:
            segs = [(-2.0, hole[2]), (hole[3], 2.0)]
        for ya, yb in segs:
            if yb - ya < 0.05:
                continue
            P.blk((x, (ya + yb) / 2, -0.07 - 0.13), (0.18, yb - ya, 0.26), 'timber', bevel=0.02, lump=0.004, res=0.3, wonky=0.003, chips=0.01)
    # trimmer joists round a hole
    if hole:
        for (x, y, sx, sy) in ((0.5 * (hole[0] + hole[1]), hole[2] - 0.1, hole[1] - hole[0] + 0.4, 0.2), (0.5 * (hole[0] + hole[1]), hole[3] + 0.1, hole[1] - hole[0] + 0.4, 0.2),
                               (hole[0] - 0.1, 0.5 * (hole[2] + hole[3]), 0.2, hole[3] - hole[2]), (hole[1] + 0.1, 0.5 * (hole[2] + hole[3]), 0.2, hole[3] - hole[2])):
            P.blk((x, y, -0.2), (sx, sy, 0.28), 'timber', bevel=0.02, lump=0.003, res=0.3, wonky=0.002, chips=0.008)
    # summer beam, carved, along x at y = 0 below the joists (only if no hole in the way)
    if not hole:
        P.blk((0, 0, -0.38), (4.0, 0.3, 0.3), 'timber', bevel=0.03, lump=0.004, res=0.3, wonky=0.003, chips=0.012)
        carve_face(P, 'scroll', (0, -0.16, -0.38), (1, 0, 0), (0, 0, 1), (0, -1, 0), 3.6, 0.2, seed=61)
        carve_face(P, 'scroll', (0, 0.16, -0.38), (1, 0, 0), (0, 0, 1), (0, 1, 0), 3.6, 0.2, seed=62)
        P.col(-2, -2, -0.4, 2, 2, 0.0)
    else:
        for (xa, xb, ya, yb) in ((-2, hole[0], -2, 2), (hole[1], 2, -2, 2), (hole[0], hole[1], -2, hole[2]), (hole[0], hole[1], hole[3], 2)):
            if xb - xa > 0.05 and yb - ya > 0.05:
                P.col(xa, ya, -0.4, xb, yb, 0.0)
    return P


def floor_dais(name='SM_CastleI_Floor_Dais_Marble_4x4'):
    """A raised marble platform 4 x 4 m and 0.2 m high with an inlaid border (the high table, a throne room)."""
    P = floor_checker(name, 9)
    return P


# ----------------------------------------------------------------------------- vaults and ceilings (springing line at z = 0)
def arch_h(x, W_, rise):
    c = (rise ** 2 - W_ ** 2 / 4) / W_
    R = c + W_ / 2
    ax = np.abs(x)
    return np.sqrt(np.maximum(R * R - (ax + c) ** 2, 0.0)), c, R


def arch_s(x, W_, rise):
    """Arc length from the springing to x on a pointed arch half (for coursing the web)."""
    z, c, R = arch_h(x, W_, rise)
    ang = np.arctan2(z, np.abs(x) + c)                 # angle seen from the arc's centre (measured from the +x axis through the far centre)
    return R * (np.arctan2(z, W_ / 2 + c) - ang) * -1 + R * 0 + R * (np.arctan2(0, 1) * 0) if False else R * (ang0(W_, c) - ang)


def ang0(W_, c):
    return math.atan2(0.0, W_ / 2 + c)


def vault_groin(name='SM_CastleI_Ceiling_Vault_Groin_Pointed_4x4', span=4.0, rise=2.4, seed=21, thick=0.4, ribs=True, boss=True, res=0.04):
    """A rib-vaulted bay: two pointed barrels crossing, a coursed stone web, moulded diagonal and wall ribs, carved boss at the crown.
    Origin at the centre of the bay on the springing line; the vault rises to z = rise. Four bays butt along the shared wall ribs."""
    P = Piece(name, seed)
    n = int(round(span / res))
    xs = np.linspace(-span / 2, span / 2, n + 1)
    X, Y = np.meshgrid(xs, xs)
    zx, c, R = arch_h(X, span, rise)
    zy, _, _ = arch_h(Y, span, rise)
    base = np.minimum(zx, zy)
    along_x = zx <= zy                               # which barrel carries this part of the web
    # web coursing: a field coordinate U along the barrel, V = distance up the arch (approx. the arc length)
    sx = R * (np.arctan2(1e-9, 1) * 0 + np.arccos(np.clip((np.abs(X) + c) / R, -1, 1)))      # angle from the horizontal at the centre
    sy = R * np.arccos(np.clip((np.abs(Y) + c) / R, -1, 1))
    smax = R * math.acos(c / R)
    Uf = np.where(along_x, Y + span / 2, X + span / 2)
    Vf = np.where(along_x, smax - sx, smax - sy)         # 0 at the crown, grows to the springing
    Vf = Vf - Vf.min()
    d, k, _ = ashlar_field(Uf, np.clip(Vf, 0, None), seed, hr=(0.26, 0.4), lr=(0.4, 0.75), joint=0.011, wob=0.8, dome=0.004, ew=(0.018, 0.035))
    d = np.minimum(d, 0.0)
    Zu = base - d                                    # inward is upward: the web is displaced into the stone
    Zt = base + thick
    kc = (k[:-1, :-1] + k[1:, 1:]) / 2
    keep = np.ones((n, n), bool)
    surface(P, X, Y, Zu, keep, kc, 'stone', flip=True)
    surface(P, X, Y, Zt, keep, np.full((n, n), 0.7), 'stone', flip=False)
    # rim walls
    P.shade = (0.5, 0.5, 0.5)
    for (idx_a, idx_b) in (((0, slice(None)), None),):
        pass
    for edge in ('b', 't', 'l', 'r'):
        for kk in range(n):
            if edge == 'b':
                a, b = (0, kk), (0, kk + 1)
            elif edge == 't':
                a, b = (n, kk + 1), (n, kk)
            elif edge == 'l':
                a, b = (kk + 1, 0), (kk, 0)
            else:
                a, b = (kk, n), (kk + 1, n)
            P.quad([(X[a], Y[a], Zu[a]), (X[b], Y[b], Zu[b]), (X[b], Y[b], Zt[b]), (X[a], Y[a], Zt[a])], 'stone')
    if ribs:
        m = 28
        ts = np.linspace(-span / 2, span / 2, m + 1)
        zc, _, _ = arch_h(ts, span, rise)
        for sgn in (1, -1):                                    # diagonals
            pts = [(t, sgn * t, float(z)) for t, z in zip(ts, zc)]
            _rib(P, pts, 0.26, 0.24)
        for sgn in (-1, 1):                                    # wall ribs along the four edges
            _rib(P, [(sgn * span / 2 * 0.995, t, float(z)) for t, z in zip(ts, zc)], 0.2, 0.2, hug=True)
            _rib(P, [(t, sgn * span / 2 * 0.995, float(z)) for t, z in zip(ts, zc)], 0.2, 0.2, hug=True)
    if boss:
        zb = rise
        lathe(P, (0, 0, 0), [(0.0, zb + 0.02), (0.22, zb - 0.02), (0.3, zb - 0.08), (0.26, zb - 0.16), (0.14, zb - 0.26), (0.08, zb - 0.32), (0.0, zb - 0.34)], 'stone', seg=18, wob=0.006)
        for k in range(8):
            a = 2 * math.pi * k / 8
            ax = Vector((-math.sin(a), math.cos(a), 0))
            az = Vector((math.cos(a), math.sin(a), 0))
            P.blk((az.x * 0.22, az.y * 0.22, zb - 0.1), (0.14, 0.07, 0.16), 'stone', basis=(ax, az, (0, 0, 1)), bevel=0.03, lump=0.006, res=0.3, wonky=0.006)
    P.col(-span / 2, -span / 2, 0, span / 2, span / 2, rise + thick)
    return P


def _rib(P, pts, w, hgt, hug=False):
    """A moulded stone rib along 3D points (hanging just below the web)."""
    for p, q in zip(pts, pts[1:]):
        a, b = Vector(p), Vector(q)
        d = b - a
        L_ = d.length
        if L_ < 1e-4:
            continue
        ax = d / L_
        ay = ax.cross(Vector((0, 0, 1)))
        if ay.length < 1e-4:
            ay = Vector((1, 0, 0))
        ay.normalize()
        az = ay.cross(ax).normalized()
        k = P.r.uniform(0.84, 1.0)
        P.blk((a + b) / 2 - az * (hgt * 0.35 if not hug else hgt * 0.35) * (1 if az.z > 0 else -1) * 0 + Vector((0, 0, -hgt * 0.25)), (L_ * 1.02, w, hgt), 'stone', basis=(ax, ay, az),
              bevel=min(w, hgt) * 0.32, lump=0.002, res=0.4, wonky=0.0015, shade=(k, k, k))


def vault_barrel(name='SM_CastleI_Ceiling_Vault_Barrel_Pointed_4x4', span=4.0, rise=2.4, seed=22, thick=0.4, res=0.04, with_ribs=True):
    """A pointed barrel vault along Y (corridor, aisle), coursed web, a rib at each end."""
    P = Piece(name, seed)
    n = int(round(span / res))
    xs = np.linspace(-span / 2, span / 2, n + 1)
    X, Y = np.meshgrid(xs, xs)
    zx, c, R = arch_h(X, span, rise)
    smax = R * math.acos(c / R)
    sx = R * np.arccos(np.clip((np.abs(X) + c) / R, -1, 1))
    d, k, _ = ashlar_field(Y + span / 2, np.clip(smax - sx, 0, None), seed, hr=(0.26, 0.4), lr=(0.4, 0.75), joint=0.011, wob=0.8, dome=0.004, ew=(0.018, 0.035))
    d = np.minimum(d, 0.0)
    Zu, Zt = zx - d, zx + thick
    keep = np.ones((n, n), bool)
    surface(P, X, Y, Zu, keep, (k[:-1, :-1] + k[1:, 1:]) / 2, 'stone', flip=True)
    surface(P, X, Y, Zt, keep, np.full((n, n), 0.7), 'stone', flip=False)
    P.shade = (0.5, 0.5, 0.5)
    for edge in ('b', 't', 'l', 'r'):
        for kk in range(n):
            if edge == 'b':
                a, b = (0, kk), (0, kk + 1)
            elif edge == 't':
                a, b = (n, kk + 1), (n, kk)
            elif edge == 'l':
                a, b = (kk + 1, 0), (kk, 0)
            else:
                a, b = (kk, n), (kk + 1, n)
            P.quad([(X[a], Y[a], Zu[a]), (X[b], Y[b], Zu[b]), (X[b], Y[b], Zt[b]), (X[a], Y[a], Zt[a])], 'stone')
    if with_ribs:
        ts = np.linspace(-span / 2, span / 2, 28)
        zc, _, _ = arch_h(ts, span, rise)
        for y in (-span / 2 + 0.12, 0.0, span / 2 - 0.12):
            _rib(P, [(t, y, float(z)) for t, z in zip(ts, zc)], 0.2, 0.18)
    P.col(-span / 2, -span / 2, 0, span / 2, span / 2, rise + thick)
    return P


def vault_low(name='SM_CastleI_Ceiling_Vault_Low_4x4', span=4.0, rise=1.15, seed=23, thick=0.35, res=0.04):
    """A low groined ceiling for 3 m rooms: elliptical barrels crossing, a plain moulded rib on each diagonal."""
    P = Piece(name, seed)
    n = int(round(span / res))
    xs = np.linspace(-span / 2, span / 2, n + 1)
    X, Y = np.meshgrid(xs, xs)
    zx = rise * np.sqrt(np.maximum(1 - (X / (span / 2)) ** 2, 0))
    zy = rise * np.sqrt(np.maximum(1 - (Y / (span / 2)) ** 2, 0))
    base = np.minimum(zx, zy)
    Uf = np.where(zx <= zy, Y + span / 2, X + span / 2)
    Vf = np.where(zx <= zy, np.arccos(np.clip(np.abs(X) / (span / 2), 0, 1)), np.arccos(np.clip(np.abs(Y) / (span / 2), 0, 1))) * (span / 2)
    d, k, _ = ashlar_field(Uf, Vf, seed, hr=(0.26, 0.4), lr=(0.4, 0.75), joint=0.011, wob=0.8, dome=0.004, ew=(0.018, 0.035))
    d = np.minimum(d, 0.0)
    Zu, Zt = base - d, base + thick
    keep = np.ones((n, n), bool)
    surface(P, X, Y, Zu, keep, (k[:-1, :-1] + k[1:, 1:]) / 2, 'stone', flip=True)
    surface(P, X, Y, Zt, keep, np.full((n, n), 0.7), 'stone', flip=False)
    P.shade = (0.5, 0.5, 0.5)
    for edge in ('b', 't', 'l', 'r'):
        for kk in range(n):
            if edge == 'b':
                a, b = (0, kk), (0, kk + 1)
            elif edge == 't':
                a, b = (n, kk + 1), (n, kk)
            elif edge == 'l':
                a, b = (kk + 1, 0), (kk, 0)
            else:
                a, b = (kk, n), (kk + 1, n)
            P.quad([(X[a], Y[a], Zu[a]), (X[b], Y[b], Zu[b]), (X[b], Y[b], Zt[b]), (X[a], Y[a], Zt[a])], 'stone')
    ts = np.linspace(-span / 2, span / 2, 24)
    for sgn in (1, -1):
        _rib(P, [(t, sgn * t, float(rise * math.sqrt(max(1 - (t / (span / 2)) ** 2, 0)))) for t in ts], 0.22, 0.18)
    P.col(-span / 2, -span / 2, 0, span / 2, span / 2, rise + thick)
    return P


def ceiling_beamed(name='SM_CastleI_Ceiling_Beamed_Oak_4x4'):
    """Oak ceiling for chambers: a carved main beam, joists, and boards above; underside at z = 0."""
    P = Piece(name, 24)
    for i in range(5):
        x = -1.6 + i * 0.8
        P.blk((x, 0, 0.13), (0.2, 4.0, 0.26), 'timber', bevel=0.02, lump=0.004, res=0.3, wonky=0.003, chips=0.012)
    P.blk((0, 0, 0.09), (4.0, 0.34, 0.3), 'timber', bevel=0.035, lump=0.004, res=0.3, wonky=0.003, chips=0.012)
    for s in (-1, 1):
        carve_face(P, 'scroll', (0, s * 0.175, 0.09), (1, 0, 0), (0, 0, 1), (0, s, 0), 3.6, 0.22, seed=70 + s)
    for k in range(8):
        P.blk((-1.9 + k * 0.5 * 2 / 2 + 0.0, -0.18, 0.0), (0.0001, 0.0001, 0.0001), 'timber', bevel=0.00005) if False else None
    for i in range(20):
        y = -2 + (i + 0.5) * 0.2
        P.blk((0, y, 0.285), (4.0, 0.196, 0.04), 'timber', bevel=0.006, lump=0.001, res=0.4, wonky=0.001)
    P.col(-2, -2, 0, 2, 2, 0.32)
    return P


def truss_hammerbeam(span=8.0, name='SM_CastleI_Truss_Hammerbeam_8m'):
    """Great hall roof truss: wall posts on stone corbels, hammerbeams with carved pendants, arched braces, hammer posts, principals, collar.
    Spans y (8 m), thickness along x (0.4), springing at z = 0 (put it at the top of the 6 m walls)."""
    P = Piece(name, 91)
    hs = span / 2
    def bm(a, b, w=0.36, d=0.4, mat='timber'):
        P.beam(a, b, w, mat, up=(1, 0, 0), j=0.004)
    for s in (-1, 1):
        # stone corbel and wall post
        P.blk((0, s * (hs - 0.2), 0.0), (0.6, 0.5, 0.5), 'stone', bevel=0.04, lump=0.004, res=0.5, wonky=0.003, chips=0.01)
        bm((0, s * (hs - 0.18), 0.3), (0, s * (hs - 0.18), 2.4), 0.34)
        # hammerbeam: horizontal, projects inward
        bm((0, s * (hs - 0.18), 2.35), (0, s * 2.5, 2.35), 0.34)
        # pendant under its end
        lathe(P, (0, s * 2.5, 0), [(0.0, 1.62), (0.07, 1.7), (0.13, 1.85), (0.1, 2.0), (0.17, 2.15), (0.2, 2.35)], 'timber', seg=10, wob=0.01)
        # hammer post up from its end
        bm((0, s * 2.5, 2.35), (0, s * 2.1, 4.7), 0.3)
        # arched brace: from the wall post up to the hammer post (a curve)
        pts = []
        for i in range(9):
            t = i / 8
            y = s * (hs - 0.2 - t * (hs - 2.5 - 0.1))
            z = 0.9 + 2.2 * math.sin(t * math.pi / 2) ** 1.4 + 0.0
            pts.append((0, y, z))
        for p, q in zip(pts, pts[1:]):
            bm(p, q, 0.28)
        # principal rafter from the wall post top to the apex
        bm((0, s * (hs - 0.18), 2.35), (0, 0, 5.55), 0.28)
        # collar between the hammer posts
    bm((0, -2.15, 4.55), (0, 2.15, 4.55), 0.3)
    # king post and braces
    bm((0, 0, 4.55), (0, 0, 5.4), 0.26)
    for s in (-1, 1):
        bm((0, s * 0.1, 4.55), (0, s * 1.5, 3.9), 0.2) if False else None
        # carved angels' wings: pairs of scrolling braces under the collar
        pts = [(0, s * (0.1 + 2.0 * t), 4.55 - 0.7 * math.sin(t * math.pi / 2)) for t in np.linspace(0, 1, 7)]
        for p, q in zip(pts, pts[1:]):
            bm(p, q, 0.18)
    # purlins along x at the rafters
    for s in (-1, 1):
        for (yy, zz) in ((s * 3.1, 3.05), (s * 1.6, 4.35)):
            P.blk((0, yy, zz), (0.4, 0.22, 0.24), 'timber', bevel=0.02, res=0.4) if False else None
    for s in (-1, 1):
        carve_face(P, 'scroll', (0.18, s * 3.2, 2.35), (0, 1, 0), (0, 0, 1), (1, 0, 0), 1.4, 0.26, seed=81 + s) if False else None
        carve_face(P, 'scroll', (0.18, s * 3.55, 2.35), (0, s, 0), (0, 0, 1), (1, 0, 0), 2.1, 0.3, seed=81 + s)
        carve_face(P, 'scroll', (-0.18, s * 3.55, 2.35), (0, s, 0), (0, 0, 1), (-1, 0, 0), 2.1, 0.3, seed=83 + s)
    P.col(-0.2, -hs, 0, 0.2, hs, 0.1)
    return P


def truss_collar(span=6.0, name='SM_CastleI_Truss_Collar_6m'):
    """A plain open collar-beam truss for halls and long chambers, 6 m: tie beam, principals, collar and curved braces."""
    P = Piece(name, 92)
    hs = span / 2
    def bm(a, b, w=0.28):
        P.beam(a, b, w, 'timber', up=(1, 0, 0), j=0.004)
    bm((0, -hs, 0.1), (0, hs, 0.1), 0.3)
    for s in (-1, 1):
        bm((0, s * hs, 0.1), (0, 0, 3.4), 0.26)
        pts = [(0, s * (hs - 0.1 - t * 1.9), 0.1 + 1.6 * math.sin(t * math.pi / 2)) for t in np.linspace(0, 1, 7)]
        for p, q in zip(pts, pts[1:]):
            bm(p, q, 0.18)
    bm((0, -1.35, 2.1), (0, 1.35, 2.1), 0.24)
    bm((0, 0, 0.1), (0, 0, 3.4), 0.2) if False else None
    P.col(-0.2, -hs, 0, 0.2, hs, 0.4)
    return P
