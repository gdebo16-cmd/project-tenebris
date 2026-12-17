"""Olympus city: house interiors. 8 m cell, 5 m storey, floors 0.4 m thick with top at z = 0 (stack storeys 5 m up). Four unique stairs."""
from common import *
from city_ext import wall8, steps_front, entab, block_wall
from city_ground import paved, foliage

REG = []


def ip(name, group='interior'):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


# ------------------------------------------------------------------ floors and ceilings
@ip('SM_OC_Int_Floor_Tile_8x8', 'int_floors')
def floor_tile(P):
    """Upper-floor slab 8 x 8 m, 0.4 m thick, top z = 0: marble slabs in running bond, gold-lined edge. Butts flush."""
    paved(P, rows=(2.0, 1.6, 2.0, 1.6), rowh=1.0, seed=31, depth=0.01, gw=0.015, heights=0.002)
    P.box(-4, -4, -0.4, 4, 4, -0.2, 'wall')
    P.hull_box(-4, -4, -0.4, 4, 4, 0)


@ip('SM_OC_Int_Floor_Mosaic_8x8', 'int_floors')
def floor_mosaic(P):
    """Floor with a central mosaic: a gold 16-point star in a dark ring and an olive-wreath band, on marble slabs."""
    paved(P, rows=(2.0, 2.0, 2.0, 2.0), rowh=2.0, seed=32, depth=0.012, gw=0.016, heights=0.002)
    z0, z1 = -0.012, 0.008
    for k in range(16):
        a0 = 2 * math.pi * k / 16
        w = math.pi / 16
        rin, rout = 0.55, (2.9 if k % 2 == 0 else 1.9)
        pts = [(rin * math.cos(a0 - w), rin * math.sin(a0 - w)), (rin * math.cos(a0 + w), rin * math.sin(a0 + w)), (rout * math.cos(a0), rout * math.sin(a0))]
        V = np.array([(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts])
        P.add_polys(V, [[3, 4, 5], [0, 2, 1], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]], 'gold' if k % 2 == 0 else 'inlay')
    for r0, r1, m in ((0.0, 0.5, 'gold'), (3.0, 3.25, 'inlay'), (3.3, 3.38, 'gold')):
        P.lathe([(r0, z0), (r1, z0), (r1, z1), (r0, z1)], m, seg=96, loop=r0 > 0)
    for k in range(24):         # wreath leaves
        a = 2 * math.pi * k / 24
        P.lathe([(0, z0), (0.16, z0), (0.1, 0.006), (0, 0.01)], 'inlay', seg=10, cx=3.7 * math.cos(a), cy=3.7 * math.sin(a))
    P.box(-4, -4, -0.4, 4, 4, -0.2, 'wall')
    P.hull_box(-4, -4, -0.4, 4, 4, 0)


def well_floor(P, sdf, rim_path, seed):
    paved(P, rows=(2.0, 1.6, 2.0, 1.6), rowh=1.0, seed=seed, depth=0.01, gw=0.015, heights=0.0)


@ip('SM_OC_Int_Floor_Stairwell_Rect_8x8', 'int_floors')
def floor_well_rect(P):
    """Upper floor with a rectangular stair well 3.6 x 6.4 m (x -1.8..1.8, y -3.2..3.2 ... open), balustrade round the well's long sides. Top z = 0, 0.4 thick."""
    hx, hy = 1.8, 3.2
    us = samples(-4, 4, 0.12, points=[-hx, hx] + [-4 + k for k in range(9)])
    vs_ = samples(-4, 4, 0.12, points=[-hy, hy] + [-4 + k for k in range(9)])
    sd = lambda U, V: np.maximum(np.abs(U) - hx, np.abs(V) - hy)
    sheet(P, us, vs_, lambda U, V: np.stack([U, V, 0 * U], -1), back=lambda U, V: np.stack([U, V, -0.4 + 0 * U], -1), sdf=sd, mat='floor', snap_iter=0)
    path = [(-hx, -hy, 0.0), (hx, -hy, 0.0), (hx, hy, 0.0), (-hx, hy, 0.0)]
    P.sweep([(-0.05, -0.06), (-0.05, 0.03), (0.0, 0.05), (0.12, 0.05), (0.15, 0.02), (0.18, 0.0), (0.18, -0.06)], path, 'trim', closed=True, up=(0, 0, 1), a_sign=-1)
    for sx in (-1, 1):
        with P.at(move=(sx * (hx + 0.14), 0, 0), rz=math.pi / 2):
            E.balustrade(P, 2 * hy - 0.3, y=0.0, z0=0.05, post_ends=True)
    P.hull_box(-4, -4, -0.4, -hx, 4, 0)
    P.hull_box(hx, -4, -0.4, 4, 4, 0)
    P.hull_box(-hx, -4, -0.4, hx, -hy, 0)
    P.hull_box(-hx, hy, -0.4, hx, 4, 0)


@ip('SM_OC_Int_Floor_Stairwell_Round_8x8', 'int_floors')
def floor_well_round(P):
    """Upper floor with a round stair well of radius 3.7 m for the spiral stair, gold-lined rim."""
    R = 3.7
    us = samples(-4, 4, 0.1, points=[-4 + k for k in range(9)])
    sd = lambda U, V: np.hypot(U, V) - R
    sheet(P, us, us, lambda U, V: np.stack([U, V, 0 * U], -1), back=lambda U, V: np.stack([U, V, -0.4 + 0 * U], -1), sdf=sd, mat='floor', snap_iter=3)
    a = np.linspace(0, 2 * math.pi, 96, endpoint=False)
    P.sweep([(-0.05, -0.06), (-0.05, 0.03), (0.0, 0.05), (0.12, 0.05), (0.15, 0.02), (0.18, 0.0), (0.18, -0.06)], [(R * math.cos(t), R * math.sin(t), 0.0) for t in a], 'trim', closed=True, up=(0, 0, 1), a_sign=-1)
    P.hull_box(-4, -4, -0.4, 4, -R * 0.75, 0)
    P.hull_box(-4, R * 0.75, -0.4, 4, 4, 0)
    P.hull_box(-4, -R * 0.75, -0.4, -R * 0.75, R * 0.75, 0)
    P.hull_box(R * 0.75, -R * 0.75, -0.4, 4, R * 0.75, 0)


@ip('SM_OC_Int_Ceiling_Beams_8x8', 'int_floors')
def ceiling_beams(P):
    """Coffered beam ceiling 8 x 8 m, underside at z = 0 (hang it at 5 m): four-by-four deep coffers with gold rosettes. 0.6 m of stone above."""
    pitch = 2.0
    us = samples(-4, 4, 0.04, points=[-4 + pitch * k for k in range(5)])

    def depth(U, V):
        cu = (U + 4) % pitch - pitch / 2
        cv = (V + 4) % pitch - pitch / 2
        dd = np.minimum(pitch / 2 - np.abs(cu), pitch / 2 - np.abs(cv))
        rim = 0.03 * smooth(0.0, 0.03, dd) * (1 - smooth(0.05, 0.08, dd))
        coffer = 0.22 * smooth(0.13, 0.22, dd)
        step = 0.07 * smooth(0.24, 0.28, dd)
        rose = 0.06 * np.clip(1 - (np.hypot(cu, cv) / 0.3) ** 2, 0, 1) ** 0.6
        return rim + coffer + step - rose

    sheet(P, us, us, lambda U, V: np.stack([U, V, depth(U, V)], -1), back=lambda U, V: np.stack([U, V, 0.6 + 0 * U], -1), mat='trim')
    for i in range(4):
        for j in range(4):
            cx, cy = -4 + pitch * (i + 0.5), -4 + pitch * (j + 0.5)
            P.lathe([(0.0, 0.3), (0.2, 0.3), (0.18, 0.27), (0.1, 0.23), (0.0, 0.2)], 'gold', seg=20, cx=cx, cy=cy)
    P.hull_box(-4, -4, 0, 4, 4, 0.6)


@ip('SM_OC_Int_Atrium_Impluvium_8x8', 'int_floors')
def impluvium(P):
    """Atrium floor with a sunken rainwater pool 3.6 x 3.6 m (water in the glass slot), gold-lined marble rim and four lion-head spouts. Top z = 0."""
    hp = 1.8
    us = samples(-4, 4, 0.12, points=[-hp, hp] + [-4 + k for k in range(9)])
    sd = lambda U, V: np.maximum(np.abs(U) - hp, np.abs(V) - hp)
    sheet(P, us, us, lambda U, V: np.stack([U, V, 0 * U], -1), back=lambda U, V: np.stack([U, V, -0.4 + 0 * U], -1), sdf=sd, mat='floor', snap_iter=0)
    P.box(-hp - 0.12, -hp - 0.12, -0.02, hp + 0.12, -hp, 0.1, 'trim', bevel=0.02)
    P.box(-hp - 0.12, hp, -0.02, hp + 0.12, hp + 0.12, 0.1, 'trim', bevel=0.02)
    P.box(-hp - 0.12, -hp, -0.02, -hp, hp, 0.1, 'trim', bevel=0.02)
    P.box(hp, -hp, -0.02, hp + 0.12, hp, 0.1, 'trim', bevel=0.02)
    P.box(-hp, -hp, -0.9, hp, hp, -0.88, 'wall')
    for (a, b, c, d) in ((-hp, -hp, hp, -hp + 0.001), (-hp, hp - 0.001, hp, hp), (-hp, -hp, -hp + 0.001, hp), (hp - 0.001, -hp, hp, hp)):
        P.box(a, b, -0.9, c, d, -0.0, 'wall') if False else None
    P.box(-hp + 0.02, -hp + 0.02, -0.5, hp - 0.02, hp - 0.02, -0.46, 'glass')
    for sx in (-1, 1):
        P.lathe([(0, 0), (0.16, 0), (0.14, 0.08), (0.0, 0.14)], 'gold', seg=14, cx=sx * hp, cy=0)
    P.hull_box(-4, -4, -0.4, 4, -hp - 0.12, 0)
    P.hull_box(-4, hp + 0.12, -0.4, 4, 4, 0)
    P.hull_box(-4, -hp - 0.12, -0.4, -hp - 0.12, hp + 0.12, 0)
    P.hull_box(hp + 0.12, -hp - 0.12, -0.4, 4, hp + 0.12, 0)


@ip('SM_OC_Int_Gallery_Edge_8m', 'int_floors')
def gallery_edge(P):
    """Gallery landing strip 8 m x 1.8 m (top z = 0) with a balustrade on the open edge (+y); use around a void or atrium on the upper storey."""
    P.box(-4, -0.9, -0.4, 4, 0.9, 0, 'floor', bevel=0.012)
    P.box(-4.02, 0.78, -0.45, 4.02, 0.94, 0.02, 'trim', bevel=0.03)
    E.balustrade(P, 8.0, y=0.78, z0=0.0)
    P.hull_box(-4, -0.9, -0.4, 4, 0.9, 0)
    P.hull_box(-4, 0.6, 0, 4, 0.96, 1.0)


# ------------------------------------------------------------------ interior walls (0.4 m, both faces dressed)
def iwall(P, hole=None, seed=1, **kw):
    ashlar_wall(P, width=8.0, storeys=1, thick=0.4, hole=hole, seed=seed, back_scale=0.9, **kw)
    wall_collision(P, hole, width=8.0, thick=0.4, storeys=1)


@ip('SM_OC_Int_Wall_Plain_8m', 'int_walls')
def iwall_plain(P):
    iwall(P, seed=201)


@ip('SM_OC_Int_Wall_Door_8m', 'int_walls')
def iwall_door(P):
    iwall(P, dict(cx=0.0, w=2.6, vb=-0.2, vs=3.2), seed=202)


@ip('SM_OC_Int_Wall_Arcade_8m', 'int_walls')
def iwall_arcade(P):
    """Wide round archway 4.6 m for opening one room onto the next (peristyle, hall)."""
    iwall(P, dict(cx=0.0, w=4.6, vb=-0.2, vs=3.0), seed=203)


@ip('SM_OC_Peristyle_Column_Ionic_5m', 'int_walls')
def per_col(P):
    """The kit's Ionic column scaled to 5 m for courtyards and atria; stands on its own square plinth."""
    P.push(rot=np.diag([0.625, 0.625, 0.625]))
    O.col_ionic.__wrapped__(P) if hasattr(O.col_ionic, '__wrapped__') else O.col_ionic(P)
    P.pop()


@ip('SM_OC_Peristyle_Beam_8m', 'int_walls')
def per_beam(P):
    """Architrave and frieze for a peristyle: 8 m long, 1.5 m high; sits on columns 4 m apart (column tops at z = 5)."""
    entab(P, 0.0, 0.0, 0.62)


# ------------------------------------------------------------------ four unique stairs
def flight(P, w, steps, rise, tread, cheek=0.3, y0=0.0, rail_h=1.0, under=0.0, soffit=None):
    """The kit's stair flight, with an optional flat/sloped underside: under = depth (m) the stair body continues below its first step,
    soffit = (y_start, z_end_drop) gives a sloping underside from y_start up to the top."""
    zt = steps * rise
    L = steps * tread
    prof = [(y0, -under)]
    for i in range(steps):
        yf = y0 + i * tread
        z = (i + 1) * rise
        prof += [(yf, z), (yf + tread, z)]
    prof += [(y0 + L, -under)]
    if soffit is not None:
        ys, drop = soffit
        prof = prof[:-1] + [(y0 + L, zt - drop), (y0 + ys, 0.0), (y0, 0.0)]
    P.sweep(prof, [(-w / 2, 0, 0), (w / 2, 0, 0)], 'wall', up=(0, 0, 1))
    for sx in (-1, 1):
        xc = sx * (w / 2 + cheek / 2)
        bot = -under if soffit is None else 0.0
        P.sweep([(y0 - 0.5, bot), (y0 - 0.5, 0.22), (y0, 0.22), (y0 + L, zt + 0.22), (y0 + L, bot)] if soffit is None else
                [(y0 - 0.5, 0.0), (y0 - 0.5, 0.22), (y0, 0.22), (y0 + L, zt + 0.22), (y0 + L, zt - soffit[1]), (y0 + soffit[0], 0.0)],
                [(xc - cheek / 2, 0, 0), (xc + cheek / 2, 0, 0)], 'wall', up=(0, 0, 1))
        P.sweep([(y0 - 0.52, 0.2), (y0 - 0.52, 0.27), (y0, 0.27), (y0 + L, zt + 0.27), (y0 + L, zt + 0.2), (y0, 0.2)], [(xc - cheek / 2 - 0.04, 0, 0), (xc + cheek / 2 + 0.04, 0, 0)], 'trim', up=(0, 0, 1))
        for i in range(steps):
            E.baluster(P, xc, y0 + (i + 0.5) * tread, 0.27 + (i + 0.5) * rise, height=rail_h - 0.37, r=0.07)
        P.sweep(E.RAIL, [(xc, y0 - 0.5, rail_h), (xc, y0, rail_h), (xc, y0 + L, zt + rail_h)], 'trim', up=(0, 0, 1))
        E.newel(P, xc, y0 - 0.5, 0.0, rail_h + 0.35)
        E.newel(P, xc, y0 + L, zt, rail_h + 0.35)


def flight_hull(P, w, steps, rise, tread, y0=0.0, under=0.0, cheek=0.3):
    h = w / 2 + cheek
    zt = steps * rise
    L = steps * tread
    P.hull([(-h, y0, -under), (h, y0, -under), (-h, y0 + L, zt), (h, y0 + L, zt), (-h, y0 + L, -under), (h, y0 + L, -under)])


@ip('SM_OC_Stair_Spiral_Colonnade_5m', 'int_stairs')
def stair_spiral(P):
    """Spiral stair of 28 wedge treads round a fluted core, a ring of slim columns on the outside and a gilded hand rail. Rises 5 m.
    Fits the Round Stairwell floor. Enter at the bottom on the -y side (angle -90 degrees); the top tread meets the upper floor at z = 5."""
    n, R0, R1, rise = 28, 0.85, 3.3, 5.0 / 28
    a0, sweep_ = -math.pi / 2, math.radians(285)
    step_a = sweep_ / n
    for i in range(n):
        t0 = a0 + i * step_a
        t1 = t0 + step_a * 1.03
        z = (i + 1) * rise
        m = 4
        ang = np.linspace(t0, t1, m)
        top = [(R0 * math.cos(a), R0 * math.sin(a), z) for a in ang] + [(R1 * math.cos(a), R1 * math.sin(a), z) for a in ang[::-1]]
        bot = [(x, y, z - 0.3) for x, y, _ in top]
        V = np.array(top + bot)
        k = len(top)
        faces = [list(range(k)), list(range(2 * k - 1, k - 1, -1))] + [[j, (j + 1) % k, k + (j + 1) % k, k + j] for j in range(k)]
        P.add_polys(V, faces, 'wall')
        P.hull([(x, y, zz) for x, y, zz in top[:2] + top[m - 1:m + 1]] + [(x, y, zz) for x, y, zz in bot[:2] + bot[m - 1:m + 1]])
        # nosing line in trim along the outer edge
        a = t0
    # core
    fl = E.flutes(16, 0.03, 0.2, 4.8, arris=0.12)
    P.lathe([(0, 0), (0.95, 0), (0.95, 0.2), (0.85, 0.3), (0.82, 0.4), (0.8, 4.7), (0.9, 4.85), (1.0, 5.0), (0, 5.0)], 'column', seg=96, rfn=lambda T, Z, Rr, *a: np.where(Rr < 1e-6, Rr, fl(T, Z, Rr)))
    P.hull([(0.85 * math.cos(t), 0.85 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 13)[:-1] for z in (0, 5)])
    # handrail and balusters on the outer edge
    rail = []
    for i in range(n * 3 + 1):
        a = a0 + sweep_ * i / (n * 3)
        z = 0.1 + rise * (i / 3.0) + 1.0 + rise
        rail.append(((R1 - 0.12) * math.cos(a), (R1 - 0.12) * math.sin(a), z - rise))
    P.tube(rail, 0.045, 'trim', seg=8)
    for i in range(n):
        a = a0 + step_a * (i + 0.5)
        E.baluster(P, (R1 - 0.12) * math.cos(a), (R1 - 0.12) * math.sin(a), (i + 1) * rise, height=0.96, r=0.07)
        if i % 4 == 0:
            P.lathe([(0, (i + 1) * rise - 0.3), (0.1, (i + 1) * rise - 0.3), (0.1, (i + 1) * rise), (0.0, (i + 1) * rise)], 'wall', seg=12, cx=R1 * math.cos(a), cy=R1 * math.sin(a)) if False else None
    # ring of slim columns past the outer rail, none across the entrance and the exit
    for k in range(18):
        a = 2 * math.pi * k / 18
        d0 = abs(((a - a0 + math.pi) % (2 * math.pi)) - math.pi)
        d1 = abs(((a - (a0 + sweep_) + math.pi) % (2 * math.pi)) - math.pi)
        if d0 < 0.45 or d1 < 0.45:
            continue
        x, y = 3.55 * math.cos(a), 3.55 * math.sin(a)
        P.lathe([(0, 0), (0.24, 0), (0.22, 0.12), (0.17, 0.22), (0.15, 4.5), (0.22, 4.7), (0.26, 4.9), (0, 5.0)], 'column', seg=20, cx=x, cy=y,
                rfn=lambda T, Z, Rr, *a_: Rr - 0.012 * (np.abs(np.sin(T * 6)) > 0.7) * (Z > 0.3) * (Z < 4.4) * (Rr > 0.05))
        P.hull([(x + 0.2 * math.cos(t), y + 0.2 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 7)[:-1] for z in (0, 5)])


@ip('SM_OC_Stair_Quarter_Landing_5m', 'int_stairs')
def stair_quarter(P):
    """L-shaped stair: a flight north (+y) of 13 steps to a square landing, a quarter turn, then a flight east (+x) to the upper floor at z = 5.
    Foot of the first flight at (-2, -4); the top step ends at x = 3.9 (upper floor 5 m up)."""
    rise = 2.5 / 13
    w = 2.6
    with P.at(move=(-2.0, -4.0, 0)):
        flight(P, w, 13, rise, 0.3, under=0.0)
        flight_hull(P, w, 13, rise, 0.3)
    # landing 3.4 x 3.4, supported to the floor
    P.box(-3.7, -0.1, 0, -0.3, 3.3, 2.5, 'wall', bevel=0.012)
    P.box(-3.78, -0.18, 2.46, -0.22, 3.38, 2.56, 'trim', bevel=0.03)
    P.hull_box(-3.7, -0.1, 0, -0.3, 3.3, 2.5)
    with P.at(move=(-3.75, 1.6, 2.56), rz=-math.pi / 2):
        E.balustrade(P, 3.3, y=0.0, z0=0.0)
    with P.at(move=(-2.0, 3.35, 2.56), rz=math.pi):
        E.balustrade(P, 3.3, y=0.0, z0=0.0)
    with P.at(move=(-0.3, 1.6, 2.5), rz=-math.pi / 2):
        flight(P, w, 13, rise, 0.3, under=2.5)
        flight_hull(P, w, 13, rise, 0.3, under=2.5)


@ip('SM_OC_Stair_Imperial_Split_5m', 'int_stairs')
def stair_imperial(P):
    """Imperial stair: one broad central flight to a landing, then it splits into two flights that return along the side walls to the upper floor
    (z = 5, y = -4). 8 m wide; landing at z = 2.5."""
    rise = 2.5 / 13
    with P.at(move=(0, -4.0, 0)):
        flight(P, 3.2, 13, rise, 0.3, cheek=0.3)
        flight_hull(P, 3.2, 13, rise, 0.3)
    P.box(-4.0, -0.1, 0, 4.0, 2.8, 2.5, 'wall', bevel=0.012)
    P.box(-4.05, -0.1, 2.46, 4.05, 2.86, 2.56, 'trim', bevel=0.03)
    P.hull_box(-4, -0.1, 0, 4, 2.8, 2.5)
    with P.at(move=(0, 2.8, 2.56), rz=math.pi):
        E.balustrade(P, 8.0, y=0.0, z0=0.0)
    for sx in (-1, 1):
        # side flights turn through 180 degrees: they climb toward -y from the landing's front
        with P.at(move=(sx * 3.0, -0.1, 2.5), rz=math.pi):
            flight(P, 1.5, 13, rise, 0.3, cheek=0.25, under=2.5)
            flight_hull(P, 1.5, 13, rise, 0.3, under=2.5, cheek=0.25)
        with P.at(move=(sx * 3.95, 1.2, 2.56), rz=math.pi / 2 * sx * -1):
            E.balustrade(P, 3.0, y=0.0, z0=0.0, post_ends=False)


@ip('SM_OC_Stair_Colonnaded_Straight_5m', 'int_stairs')
def stair_straight(P):
    """Straight 3.2 m flight of 26 steps on a sloping soffit carried by Doric columns, so the space beneath stays open. Foot at y = -4; top at y = +3.8, z = 5."""
    rise, tread = 5.0 / 26, 0.3
    with P.at(move=(0, -3.9, 0)):
        flight(P, 3.2, 26, rise, tread, cheek=0.3, soffit=(1.2, 0.55))
        P.hull([(-1.9, 0, 0), (1.9, 0, 0), (-1.9, 7.8, 4.4), (1.9, 7.8, 4.4), (-1.9, 1.2, 0), (1.9, 1.2, 0)])
    for y in (2.4, 4.1, 5.8, 7.5):
        zs = max(0.0, (y - 1.2) / (7.8 - 1.2) * (5.0 - 0.55)) - 0.15
        for sx in (-1, 1):
            if zs < 0.5:
                continue
            P.lathe([(0, 0), (0.3, 0), (0.28, 0.1), (0.2, 0.2), (0.18, zs - 0.35), (0.27, zs - 0.15), (0.3, zs), (0, zs)], 'column', seg=20, cx=sx * 1.2, cy=-3.9 + y)
            P.hull([(sx * 1.2 + 0.25 * math.cos(t), -3.9 + y + 0.25 * math.sin(t), z) for t in np.linspace(0, 6.28, 7)[:-1] for z in (0, zs)])


# ------------------------------------------------------------------ furniture
@ip('SM_OC_Kline_Couch', 'int_props')
def kline(P):
    """Dining or reclining couch (kline), 2.1 m, turned marble legs, a carved headrest and a cushion (fabric slot)."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.lathe([(0, 0), (0.07, 0), (0.06, 0.1), (0.1, 0.18), (0.05, 0.3), (0.08, 0.38), (0.09, 0.44), (0, 0.46)], 'wall', seg=14, cx=sx * 0.95, cy=sy * 0.36)
    P.box(-1.05, -0.45, 0.44, 1.05, 0.45, 0.56, 'trim', bevel=0.03, segs=3)
    P.box(-1.0, -0.4, 0.56, 1.0, 0.4, 0.74, 'fabric', bevel=0.07, segs=3)
    P.box(-1.05, -0.45, 0.56, -0.85, 0.45, 0.95, 'trim', bevel=0.05, segs=3)
    P.lathe([(0, 0), (0.1, 0.0), (0.12, 0.05), (0.0, 0.1)], 'gold', seg=10, cx=-0.95, cy=0.0) if False else None
    P.hull_box(-1.05, -0.45, 0, 1.05, 0.45, 0.95)


@ip('SM_OC_Chair_Klismos', 'int_props')
def klismos(P):
    """Klismos chair: curved splayed legs, a curved back rail, a seat cushion (fabric slot). 0.9 m tall."""
    for sx, sy, dx in ((-1, -1, -1), (1, -1, 1), (-1, 1, -1), (1, 1, 1)):
        yb = 0.3 * sy + (0.12 * sy if sy > 0 else -0.1)
        P.tube([(sx * 0.26 + dx * 0.1, sy * 0.28 + sy * 0.1, 0.0), (sx * 0.24 + dx * 0.04, sy * 0.26 + sy * 0.03, 0.22), (sx * 0.22, sy * 0.24, 0.46)], 0.025, 'column' if False else 'wall', seg=8)
    P.box(-0.3, -0.28, 0.44, 0.3, 0.28, 0.52, 'trim', bevel=0.03)
    P.box(-0.28, -0.26, 0.52, 0.28, 0.26, 0.58, 'fabric', bevel=0.03)
    P.tube([(-0.26, 0.3, 0.5), (-0.28, 0.4, 0.75), (-0.2, 0.46, 0.9)], 0.025, 'wall', seg=8)
    P.tube([(0.26, 0.3, 0.5), (0.28, 0.4, 0.75), (0.2, 0.46, 0.9)], 0.025, 'wall', seg=8)
    P.box(-0.3, 0.33, 0.78, 0.3, 0.5, 0.9, 'trim', bevel=0.03)
    P.hull_box(-0.35, -0.38, 0, 0.35, 0.5, 0.9)


@ip('SM_OC_Table_Tripod_Round', 'int_props')
def table_tripod(P):
    """Round table on three lion-paw legs, 1.2 m across, 0.75 m tall, gold edge."""
    P.lathe([(0, 0.7), (0.6, 0.7), (0.62, 0.72), (0.6, 0.75), (0.0, 0.75)], 'wall', seg=48)
    P.lathe([(0.6, 0.72), (0.63, 0.72), (0.63, 0.74), (0.6, 0.74)], 'gold', seg=48, loop=True)
    for k in range(3):
        a = 2 * math.pi * k / 3
        P.tube([(0.5 * math.cos(a), 0.5 * math.sin(a), 0.0), (0.33 * math.cos(a), 0.33 * math.sin(a), 0.25), (0.25 * math.cos(a), 0.25 * math.sin(a), 0.68)], 0.045, 'wall', seg=10)
        P.lathe([(0, 0), (0.07, 0), (0.06, 0.03), (0, 0.05)], 'gold', seg=10, cx=0.5 * math.cos(a), cy=0.5 * math.sin(a))
    P.hull_box(-0.65, -0.65, 0, 0.65, 0.65, 0.75)


@ip('SM_OC_Amphora_Large', 'int_props')
def amphora(P):
    """Large amphora with two handles on a three-point stand, 1.4 m (terracotta slot)."""
    prof = [(0, 0.3), (0.06, 0.3), (0.12, 0.36), (0.3, 0.55), (0.38, 0.8), (0.36, 1.0), (0.22, 1.12), (0.11, 1.2), (0.12, 1.32), (0.17, 1.38), (0.0, 1.38)]
    P.lathe(prof, 'terracotta', seg=48, rfn=lambda T, Z, Rr, *a: Rr + 0.006 * np.sin(Z * 40) * ((Z > 0.5) & (Z < 1.0)))
    for s in (-1, 1):
        P.tube([(s * 0.12, 0, 1.3), (s * 0.28, 0, 1.28), (s * 0.3, 0, 1.12), (s * 0.2, 0, 1.0)], 0.03, 'terracotta', seg=8)
    P.lathe([(0, 0), (0.28, 0), (0.28, 0.06), (0.12, 0.12), (0.06, 0.28), (0, 0.3)], 'wall', seg=24)
    P.hull([(0.38 * math.cos(t), 0.38 * math.sin(t), z) for t in np.linspace(0, 6.28, 9)[:-1] for z in (0, 1.4)])


@ip('SM_OC_Hearth_Round_Bronze', 'int_props')
def hearth(P):
    """Round hearth: raised marble ring of 1.8 m, a bronze fire bowl on a tripod with embers (gold slot) and a gold rim."""
    P.lathe([(0.0, 0), (0.95, 0), (0.95, 0.12), (0.88, 0.2), (0.88, 0.28), (0.75, 0.3), (0.0, 0.18)], 'wall', seg=48)
    for k in range(3):
        a = 2 * math.pi * k / 3
        P.tube([(0.5 * math.cos(a), 0.5 * math.sin(a), 0.25), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.45), (0.22 * math.cos(a), 0.22 * math.sin(a), 0.65)], 0.04, 'bronze', seg=8)
    P.lathe([(0, 0.55), (0.42, 0.65), (0.5, 0.85), (0.46, 0.86), (0.0, 0.7)], 'bronze', seg=32)
    P.lathe([(0.46, 0.84), (0.52, 0.84), (0.52, 0.88), (0.46, 0.88)], 'gold', seg=32, loop=True)
    P.lathe([(0, 0.7), (0.3, 0.78), (0.2, 1.1), (0.08, 1.4), (0, 1.6)], 'glass', seg=18)
    P.hull([(0.95 * math.cos(t), 0.95 * math.sin(t), z) for t in np.linspace(0, 6.28, 13)[:-1] for z in (0, 0.3)])


@ip('SM_OC_Lampstand_Tall_Bronze', 'int_props')
def lampstand(P):
    """Tall bronze lampstand, 1.7 m, three-footed, with a two-wick oil lamp on top (flame in glass slot)."""
    for k in range(3):
        a = 2 * math.pi * k / 3
        P.tube([(0.3 * math.cos(a), 0.3 * math.sin(a), 0.0), (0.12 * math.cos(a), 0.12 * math.sin(a), 0.2), (0.0, 0.0, 0.34)], 0.025, 'bronze', seg=8)
    P.lathe([(0, 0.3), (0.05, 0.3), (0.03, 0.5), (0.05, 0.8), (0.03, 1.2), (0.06, 1.4), (0.04, 1.5), (0.0, 1.5)], 'bronze', seg=16)
    P.lathe([(0, 1.5), (0.16, 1.5), (0.2, 1.56), (0.1, 1.62), (0.0, 1.62)], 'bronze', seg=20)
    P.lathe([(0, 1.62), (0.05, 1.62), (0.02, 1.78), (0, 1.88)], 'glass', seg=10)
    P.hull([(0.3 * math.cos(t), 0.3 * math.sin(t), z) for t in np.linspace(0, 6.28, 7)[:-1] for z in (0, 0.2)] + [(0.0, 0.0, 1.9)])


@ip('SM_OC_Door_Leaf_Pair_2_8m', 'int_props')
def door_pair(P):
    """Double door leaf pair for the 2.8 m door opening: bronze-studded panelled leaves with a gold handle ring each. Hinge line at y = 0; leaves 0.12 m thick, 3.0 m tall."""
    for sx in (-1, 1):
        P.box(sx * 0.02 if sx > 0 else -1.4, -0.06, 0, 1.4 if sx > 0 else -0.02, 0.06, 3.0, 'bronze', bevel=0.012)
        for r in range(2):
            for c in range(2):
                x0 = (0.12 + c * 0.64) * sx
                x1 = (0.64 + c * 0.64) * sx
                P.box(min(x0, x1), -0.075, 0.2 + r * 1.4, max(x0, x1), 0.0, 1.4 + r * 1.4, 'trim', bevel=0.02)
        P.lathe([(0.0, 0.0), (0.1, 0.0), (0.1, 0.02), (0.0, 0.03)], 'gold', seg=14, cx=sx * 0.2, cy=-0.09) if False else None
        P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(sx * 0.2, -0.08, 1.4))
        P.lathe([(0.1, 0.0), (0.12, 0.0), (0.12, 0.02), (0.1, 0.02)], 'gold', seg=20, loop=True)
        P.pop()
    P.hull_box(-1.4, -0.06, 0, 1.4, 0.06, 3.0)
