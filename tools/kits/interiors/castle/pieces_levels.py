"""Multi-level pieces: balconies and galleries over a hall, balustrades, tower floors, vaults and landings.
Gallery pieces have their back at y = 0 (the room face of the hall wall) and project to +y; their top is z = 0 (place at z = 3 or 6)."""
from lib import *
from stone import *
from shapes import *
from carving import carve_face
import pieces_structure as S
from pieces_structure import _rim_closed


def stone_balustrade(P, a, b, z=0.0, h=1.0, post=True):
    """A cut-stone balustrade between points a and b (x, y) on the floor at z: capped rail, turned balusters, newel posts at the ends."""
    a, b = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
    d = b - a
    L_ = d.length
    ax = d / L_
    ay = Vector((0, 0, 1)).cross(ax).normalized()
    az = ax.cross(ay).normalized()
    mid = (a + b) / 2
    P.blk(mid + Vector((0, 0, h - 0.06)), (L_ + 0.1, 0.26, 0.12), 'stone', basis=(ax, ay, az), bevel=0.04, lump=0.003, res=0.5, wonky=0.002, chips=0.008)
    P.blk(mid + Vector((0, 0, 0.1)), (L_, 0.3, 0.2), 'stone', basis=(ax, ay, az), bevel=0.04, lump=0.003, res=0.5, wonky=0.002, chips=0.008)
    n = max(2, int(L_ / 0.19))
    for k in range(n):
        t = (k + 0.5) / n
        p = a.lerp(b, t)
        prof = [(0.045, 0.0), (0.06, 0.05), (0.035, 0.14), (0.055, 0.3), (0.03, 0.42), (0.05, 0.52), (0.05, h - 0.3), (0.03, h - 0.3)]
        lathe(P, (p.x, p.y, z + 0.2), [(0.0, 0.0), (0.05, 0.0), (0.06, 0.06), (0.032, 0.2), (0.055, 0.34), (0.03, 0.5), (0.05, 0.62), (0.05, h - 0.32), (0.0, h - 0.32)],
              'stone', seg=8, wob=0.003, shade=(0.93, 0.93, 0.93))
    if post:
        for p in (a, b):
            P.blk(p + Vector((0, 0, h / 2)), (0.3, 0.3, h + 0.04), 'stone', bevel=0.04, lump=0.003, res=0.4, wonky=0.003, chips=0.01)
            P.blk(p + Vector((0, 0, h + 0.07)), (0.38, 0.38, 0.1), 'stone', bevel=0.03, res=0.5)
            ell(P, p + Vector((0, 0, h + 0.2)), (0.1, 0.1, 0.12), 'stone', n=(10, 8), amp=0.02)
    P.col(min(a.x, b.x) - 0.15, min(a.y, b.y) - 0.15, z, max(a.x, b.x) + 0.15, max(a.y, b.y) + 0.15, z + h)


def balustrade_4m():
    P = Piece('SM_CastleI_Balustrade_Stone_4m', 201)
    stone_balustrade(P, (-1.85, 0), (1.85, 0))
    return P


def flag_rect(P, x0, x1, y0, y1, thick, seed=3, res=0.025):
    nx, ny = int(round((x1 - x0) / res)), int(round((y1 - y0) / res))
    U, V = np.meshgrid(np.linspace(0, x1 - x0, nx + 1), np.linspace(0, y1 - y0, ny + 1))
    d, k, _ = ashlar_field(U, V, seed, hr=(0.5, 0.8), lr=(0.6, 1.2), joint=0.014, wob=1.2, dome=0.006, ew=(0.02, 0.045))
    d = np.minimum(d, 0.0)
    X, Y = U + x0, V + y0
    surface(P, X, Y, d, np.ones((ny, nx), bool), (k[:-1, :-1] + k[1:, 1:]) / 2, 'stone', flip=False)
    _rim_closed(P, X, Y, d, thick, 'stone')


def balcony_stone(name='SM_CastleI_Gallery_Balcony_Stone_4m', corner=False):
    """A corbelled stone gallery along a hall wall: 4 m long, 1.6 m deep, flagged top, three stepped courses of corbels under it, balustrade
    on the open edges. Back at y = 0."""
    P = Piece(name, 202)
    D = 1.6
    flag_rect(P, -2.0, 2.0, 0.0, D, 0.32, seed=8)
    # string course along the front edge, and stepped corbel brackets every metre under it
    P.blk((0, D - 0.06, -0.2), (4.0, 0.26, 0.16), 'stone', bevel=0.04, lump=0.003, res=0.5, wonky=0.002, chips=0.008)
    for x in (-1.5, -0.5, 0.5, 1.5):
        for i, (dz, proj, w) in enumerate(((0.0, 1.5, 0.55), (-0.3, 1.2, 0.5), (-0.6, 0.85, 0.42), (-0.9, 0.5, 0.34))):
            P.blk((x, proj / 2, -0.4 + dz * 0.8), (w, proj, 0.3), 'stone', bevel=0.04, lump=0.004, res=0.4, wonky=0.003, chips=0.012)
    # moulded corbel table under the front
    P.blk((0, D - 0.12, -0.45), (4.0, 0.2, 0.2), 'stone', bevel=0.04, lump=0.002, res=0.5, wonky=0.002)
    P.col(-2.0, 0.0, -0.32, 2.0, D, 0.0)
    stone_balustrade(P, (-1.85, D - 0.15), (1.85, D - 0.15))
    if not corner:
        for s in (-1, 1):
            stone_balustrade(P, (s * 1.85, 0.05), (s * 1.85, D - 0.15), post=False) if False else None
    return P


def balcony_corner():
    """The outside corner of a gallery that turns a corner of the hall: a 1.6 x 1.6 m square with two balustrade sides."""
    P = Piece('SM_CastleI_Gallery_Balcony_Corner_1m6', 203)
    D = 1.6
    flag_rect(P, 0.0, D, 0.0, D, 0.32, seed=9)
    P.blk((D / 2, D - 0.06, -0.2), (D, 0.26, 0.16), 'stone', bevel=0.04, lump=0.003, res=0.5, wonky=0.002)
    P.blk((D - 0.06, D / 2, -0.2), (0.26, D, 0.16), 'stone', bevel=0.04, lump=0.003, res=0.5, wonky=0.002)
    for i, (dz, proj, w) in enumerate(((0.0, 1.2, 0.5), (-0.3, 0.95, 0.44), (-0.6, 0.7, 0.38), (-0.9, 0.45, 0.3))):
        ax = Vector((1, 1, 0)).normalized()
        P.blk((D - proj / 1.2 * 0.55 - 0.1, D - proj / 1.2 * 0.55 - 0.1, -0.4 + dz * 0.8), (w, w + proj * 0.8, 0.3), 'stone',
              basis=((0.7071, -0.7071, 0), (0.7071, 0.7071, 0), (0, 0, 1)), bevel=0.04, lump=0.004, res=0.4, wonky=0.003, chips=0.012)
    stone_balustrade(P, (0.15, D - 0.15), (D - 0.15, D - 0.15))
    stone_balustrade(P, (D - 0.15, 0.15), (D - 0.15, D - 0.15), post=False)
    P.col(0, 0, -0.32, D, D, 0.0)
    return P


def gallery_timber():
    """A minstrels' gallery: oak boards on projecting joists, carved front panel with arcading, rail and posts. 4 m long, 1.8 m deep."""
    P = Piece('SM_CastleI_Gallery_Minstrel_Oak_4m', 204)
    D = 1.8
    for i in range(9):
        y = (i + 0.5) * D / 9
        P.blk((0, y, -0.035), (4.0, D / 9 - 0.006, 0.07), 'floor', bevel=0.01, lump=0.002, res=0.3, wonky=0.0012, chips=0.004, shade=(P.r.uniform(.72, 1),) * 3)
    for x in (-1.8, -0.9, 0.0, 0.9, 1.8):
        P.blk((x, D / 2 - 0.05, -0.2), (0.18, D + 0.1, 0.26), 'timber', bevel=0.02, lump=0.004, res=0.3, wonky=0.003, chips=0.01)
        P.beam((x, 0.05, -0.9), (x, D - 0.4, -0.3), 0.14, 'timber', up=(1, 0, 0))               # braces back to the wall
    P.blk((0, D + 0.04, -0.2), (4.1, 0.16, 0.3), 'timber', bevel=0.03, lump=0.004, res=0.3, wonky=0.003, chips=0.01)
    # arcaded front: posts and little pointed arches, with linenfold-carved panels below the rail
    for i in range(9):
        x = -2.0 + i * 0.5
        P.blk((x, D + 0.1, 0.55), (0.11, 0.1, 1.1), 'timber', bevel=0.02, lump=0.003, res=0.4, wonky=0.002)
    P.blk((0, D + 0.1, 1.12), (4.1, 0.14, 0.1), 'timber', bevel=0.03, lump=0.003, res=0.4, wonky=0.002)
    P.blk((0, D + 0.1, 0.18), (4.0, 0.1, 0.14), 'timber', bevel=0.02, lump=0.003, res=0.4, wonky=0.002)
    for i in range(8):
        x = -1.75 + i * 0.5
        carve_face(P, 'scroll', (x, D + 0.17, 0.62), (0, 0, 1), (1, 0, 0), (0, 1, 0), 0.7, 0.34, seed=20 + i)
        P.beam((x - 0.2, D + 0.1, 0.96), (x, D + 0.1, 1.06), 0.04, 'timber')
        P.beam((x + 0.2, D + 0.1, 0.96), (x, D + 0.1, 1.06), 0.04, 'timber')
    P.col(-2.0, 0, -0.35, 2.0, D, 0.0)
    return P


def balustrade_timber():
    P = Piece('SM_CastleI_Balustrade_Oak_4m', 205)
    P.blk((0, 0, 1.0), (4.0, 0.12, 0.08), 'timber', bevel=0.025, lump=0.002, res=0.4, wonky=0.002)
    P.blk((0, 0, 0.1), (4.0, 0.14, 0.14), 'timber', bevel=0.025, lump=0.002, res=0.4, wonky=0.002)
    for i in range(21):
        x = -1.9 + i * 0.19
        lathe(P, (x, 0, 0.17), [(0.0, 0.0), (0.04, 0.0), (0.045, 0.06), (0.03, 0.2), (0.05, 0.38), (0.03, 0.55), (0.04, 0.7), (0.04, 0.74), (0.0, 0.74)], 'timber', seg=8, wob=0.003)
    for x in (-2.0, 2.0):
        P.blk((x * 0.99, 0, 0.55), (0.14, 0.14, 1.1), 'timber', bevel=0.02)
        ell(P, (x * 0.99, 0, 1.16), (0.07, 0.07, 0.08), 'timber', n=(8, 6))
    P.col(-2.0, -0.08, 0, 2.0, 0.08, 1.05)
    return P


# ------------------------------------------------------------------ tower pieces (interior 4.6 m square, walls 0.6)
TW = 4.6


def tower_floor(stair_hole=None, name='SM_CastleI_Tower_Floor_Flagstone_4m6', seed=12):
    holes = []
    if stair_hole == 'full':
        holes.append(lambda x, y: x * x + y * y < 2.15 ** 2)
    elif stair_hole == 'landing':
        # a stair opening that leaves the last step's sector solid (the landing at the top)
        def hole(x, y):
            a = np.degrees(np.arctan2(y, x))
            return (x * x + y * y < 2.15 ** 2) & ~((a > -115) & (a < -55))
        holes.append(hole)
    P = S.floor_flagstone(name, seed, size=TW, holes=tuple(holes), hr=(0.45, 0.75), lr=(0.5, 1.0), thick=0.35)
    if stair_hole:                                     # collision: four corner blocks and four edge strips round the stair well
        h = TW / 2
        for sx in (-1, 1):
            for sy in (-1, 1):
                P.col(min(sx * 1.45, sx * h), min(sy * 1.45, sy * h), -0.35, max(sx * 1.45, sx * h), max(sy * 1.45, sy * h), 0.0)
        for (x0, y0, x1, y1) in ((-1.5, 2.15, 1.5, h), (-1.5, -h, 1.5, -2.15), (2.15, -1.5, h, 1.5), (-h, -1.5, -2.15, 1.5)):
            P.col(x0, y0, -0.35, x1, y1, 0.0)
        if stair_hole == 'landing':
            P.col(-1.2, -2.15, -0.35, 1.2, -1.0, 0.0)
    return P


def tower_vault():
    return S.vault_groin('SM_CastleI_Tower_Ceiling_Vault_4m6', span=TW, rise=2.3, seed=25)


def tower_landing_door():
    """A 4.6 m tower wall face with a pointed door, for stepping from the spiral to a gallery or a chamber (0.6 m thick)."""
    from pieces_walls import masonry_bay
    import pieces_walls as W
    o = Opening(-0.75, 0.75, 0.0, 1.55, rise=1.0)
    P = Piece('SM_CastleI_Tower_Wall_Door_4m6', 26)
    ashlar_slab(P, -TW / 2, TW / 2, 0, H, 0.6, [o], seed=26, res=0.025)
    arch_ring(P, o, 0.6)
    quoins(P, o, 0.6)
    plinth(P, -TW / 2, TW / 2, 0.6)
    W.col_wall(P, -TW / 2, TW / 2, H, [o], T_=0.6)
    return P


def tower_wall_plain():
    P = Piece('SM_CastleI_Tower_Wall_Plain_4m6', 27)
    ashlar_slab(P, -TW / 2, TW / 2, 0, H, 0.6, [], seed=27, res=0.025)
    plinth(P, -TW / 2, TW / 2, 0.6)
    P.col(-TW / 2, -0.3, 0, TW / 2, 0.3, H)
    return P
