"""Olympus city: streets, plazas, fountains, statues, lamps, gardens, market. Grid 8 m; pivot at the middle of the foot (paving: top at z = 0)."""
from common import *
from city_ext import block_wall, steps_front

REG = []


def gp(name, group='streets'):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


# ------------------------------------------------------------------ paving
def paved(P, size=8.0, rows=(2.0, 1.6, 2.0, 1.6), rowh=1.0, seed=3, mat='floor', depth=0.016, gw=0.02, heights=0.006):
    """Slab paving on a size x size tile: running bond rows of slabs, V-chamfered joints, every slab dished and tilted a little.
    Joints line up across tiles on all four edges. rows = slab length per course (must divide `size`)."""
    rng = random.Random(seed)
    h = size / 2
    nrow = int(round(size / rowh))
    joints_u = []
    for r in range(nrow):
        L = rows[r % len(rows)]
        off = 0.5 * L if r % 2 else 0.0
        k = np.arange(-h + off, h + 1e-6, L)
        joints_u.append(k)
    allu = np.unique(np.round(np.concatenate(joints_u), 6))
    allv = np.arange(-h, h + 1e-6, rowh)
    us = samples(-h, h, 0.08, points=list(allu))
    vs = samples(-h, h, 0.08, points=list(allv))
    tilt = {}
    for r in range(nrow):
        for i in range(40):
            tilt[(r, i)] = (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))

    def field(U, V):
        r = np.clip(np.floor((V + h) / rowh + 1e-9).astype(int), 0, nrow - 1)
        dv = np.minimum(V + h - r * rowh, (r + 1) * rowh - (V + h))
        dv = np.where(np.abs(dv) < 0, 0, dv)
        L = np.array([rows[i % len(rows)] for i in range(nrow)])[r]
        off = np.where(r % 2 == 1, 0.5 * L, 0.0)
        q = (U + h - off) / L
        ci = np.floor(q + 1e-9).astype(int)
        du = np.minimum(q - ci, ci + 1 - q) * L
        d = np.minimum(dv, du)
        g = 1.0 - smooth(0.0, gw, d)
        cx = (ci + 0.5) * L + off - h
        cy = (r + 0.5) * rowh - h
        idx = (r * 7 + ci * 13) % 40
        tx = np.array([[tilt[(rr, ii % 40)][0] for ii in range(0, 1)] for rr in range(1)])  # placeholder to keep numpy import used
        a = np.array([tilt[(0, i)][0] for i in range(40)])[idx]
        b = np.array([tilt[(0, i)][1] for i in range(40)])[idx]
        c = np.array([tilt[(0, i)][2] for i in range(40)])[idx]
        plane = heights * (a * (U - cx) / L * 2 + b * (V - cy) / rowh * 2) + heights * c
        dish = -0.004 * (1 - np.clip(np.hypot((U - cx) / (L / 2), (V - cy) / (rowh / 2)), 0, 1) ** 2) * (0.5 + 0.5 * c)
        return -depth * g + (plane - 1.6 * heights + dish) * (1 - g)     # slabs sit between -0.02 and 0, so a tile's high points stay flush at z = 0

    pos = lambda U, V: np.stack([U, V, field(U, V)], -1)
    sheet(P, us, vs, pos, back=lambda U, V: np.stack([U, V, -0.6 + 0 * U], -1), mat=mat)
    P.hull_box(-h, -h, -0.6, h, h, 0.0)


@gp('SM_OC_Paving_Street_8x8')
def paving_street(P):
    """Street paving, 8 x 8 m tile of long slabs in running bond (top z = 0, 0.6 m deep). Tiles butt flush, joints align across edges."""
    paved(P, seed=11)


@gp('SM_OC_Paving_Agora_8x8')
def paving_agora(P):
    """Agora / plaza paving: 2 m square slabs, dark inlaid lozenges at the joint crossings. Flush on all edges."""
    paved(P, rows=(2.0, 2.0, 2.0, 2.0), rowh=2.0, seed=12, depth=0.02, gw=0.024)
    for x in (-4, -2, 0, 2, 4):
        for y in (-4, -2, 0, 2, 4):
            if abs(x) == 4 or abs(y) == 4:
                continue
            P.push(rot=np.array([[0.7071, -0.7071, 0], [0.7071, 0.7071, 0], [0, 0, 1]]), move=(x, y, 0.0))
            P.box(-0.17, -0.17, -0.02, 0.17, 0.17, 0.006, 'inlay', bevel=0.004)
            P.pop()
    for x in (-4, 4):
        for y in (-4, 4):
            pass


@gp('SM_OC_Paving_Sun_8x8')
def paving_sun(P):
    """Plaza centrepiece: a gold sunburst medallion (16 rays) in dark inlay rings, on 2 m slabs. Centre of the tile = centre of the sun."""
    paved(P, rows=(2.0, 2.0, 2.0, 2.0), rowh=2.0, seed=13, depth=0.02, gw=0.024)
    z0, z1 = -0.01, 0.012
    P.lathe([(0.0, z0), (1.15, z0), (1.15, z1), (0.0, z1)], 'gold', seg=64)
    P.lathe([(1.2, z0), (1.45, z0), (1.45, z1), (1.2, z1)], 'inlay', seg=64, loop=True) if False else None
    for r0, r1, m in ((1.2, 1.45, 'inlay'), (3.45, 3.62, 'inlay'), (3.72, 3.82, 'gold')):
        n = 96
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        ring = [(r0 * math.cos(t), r0 * math.sin(t)) for t in a] + [(r1 * math.cos(t), r1 * math.sin(t)) for t in a]
        V = np.array([(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring])
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces.append([2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i])        # top
            faces.append([i, n + i, n + j, j])                              # bottom
            faces.append([n + i, 3 * n + i, 3 * n + j, n + j])              # outer
            faces.append([i, j, 2 * n + j, 2 * n + i])                      # inner
        P.add_polys(V, faces, m)
    for k in range(16):
        a0 = 2 * math.pi * k / 16
        w = math.pi / 16 * 0.78
        rin, rout = 1.5, (3.3 if k % 2 == 0 else 2.6)
        pts = [(rin * math.cos(a0 - w * 0.6), rin * math.sin(a0 - w * 0.6)), (rin * math.cos(a0 + w * 0.6), rin * math.sin(a0 + w * 0.6)), (rout * math.cos(a0), rout * math.sin(a0))]
        V = np.array([(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts])
        P.add_polys(V, [[3, 4, 5], [0, 2, 1], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]], 'gold' if k % 2 == 0 else 'inlay')


@gp('SM_OC_Sidewalk_8m')
def sidewalk(P):
    """Raised pavement 8 m long, 3 m deep, 0.22 m above the street, rounded kerb on the street side (-y). Top z = 0.22."""
    block_wall(P, 8.0, 0.0, 0.0, coping=False) if False else None
    P.box(-4, -1.5 - 0.0, 0.0, 4, 1.5, 0.22, 'floor', bevel=0.012)
    P.box(-4, -1.62, 0.0, 4, -1.38, 0.22, 'trim', bevel=0.03, segs=3)
    for i in range(1, 4):
        P.box(-4 + i * 2.0 - 0.006, -1.38, 0.2, -4 + i * 2.0 + 0.006, 1.5, 0.222, 'inlay')
    P.hull_box(-4, -1.62, 0, 4, 1.5, 0.22)


@gp('SM_OC_Kerb_Planter_8m')
def kerb_planter(P):
    block_wall(P, 8.0, 0.55, 0.6, 0.275, seed=21)
    P.box(-3.9, -0.24, 0.4, 3.9, 0.24, 0.56, 'floor')
    P.hull_box(-4, -0.4, 0, 4, 0.4, 0.7)


@gp('SM_OC_Steps_Low_8m', 'terraces')
def steps_low(P):
    """Wide low steps for plazas: 8 m, 3 steps of 0.16 x 0.9. Front at y = 0, top z = 0.48."""
    E.nosed_steps_simple(P, -4, 4, [(0.0, 0.16), (0.9, 0.32), (1.8, 0.48)], 3.3)
    P.hull([(-4, 0, 0), (4, 0, 0), (-4, 2.7, 0.48), (4, 2.7, 0.48), (-4, 3.3, 0.48), (4, 3.3, 0.48), (-4, 3.3, 0), (4, 3.3, 0)])


# ------------------------------------------------------------------ fountains
@gp('SM_OC_Fountain_Basin_8m', 'fountains')
def fountain_basin(P):
    """Round plaza fountain, 8 m across, 4.6 m tall: stepped rim, water (glass slot), three-tier stem with four gilded spouts and a gold finial."""
    P.lathe([(0.0, -0.2), (4.0, -0.2), (4.0, 0.0), (3.9, 0.3), (3.75, 0.62), (3.45, 0.78), (3.3, 0.78), (3.3, 0.6), (0.0, 0.6)], 'wall', seg=96)
    P.lathe([(3.3, 0.6), (3.3, 0.78), (3.45, 0.8), (3.8, 0.66), (3.82, 0.58)], 'trim', seg=96, loop=True) if False else None
    P.lathe([(0.0, 0.58), (3.3, 0.58), (3.3, 0.62), (0.0, 0.62)], 'glass', seg=96)
    P.lathe([(0, 0.6), (1.1, 0.6), (1.0, 0.9), (0.55, 1.1), (0.45, 1.8), (0.9, 2.0), (1.5, 2.15), (1.5, 2.3), (1.05, 2.4), (0.25, 2.5), (0.25, 3.2),
             (0.8, 3.35), (1.0, 3.5), (0.9, 3.58), (0.2, 3.65), (0.2, 4.1), (0.12, 4.5), (0.0, 4.6)], 'column', seg=64,
            rfn=lambda T, Z, Rr, *a: Rr + 0.03 * np.abs(np.sin(T * 8)) * ((Z > 2.0) & (Z < 2.3)) * (Rr > 0.5))
    P.lathe([(0, 3.65), (0.14, 3.65), (0.12, 4.2), (0, 4.6)], 'gold', seg=24) if False else None
    P.lathe([(0, 4.35), (0.2, 4.35), (0.17, 4.5), (0.0, 4.75)], 'gold', seg=24)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        P.tube([(0.9 * math.cos(a), 0.9 * math.sin(a), 2.2), (1.9 * math.cos(a), 1.9 * math.sin(a), 1.9)], 0.05, 'gold', seg=8)
        P.lathe([(0, 1.7), (0.1, 1.7), (0.14, 1.9), (0.0, 2.05)], 'glass', seg=10, cx=2.0 * math.cos(a), cy=2.0 * math.sin(a))
    P.hull([(4 * math.cos(t), 4 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 17)[:-1] for z in (-0.2, 0.8)])
    P.hull([(0.5 * math.cos(t), 0.5 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0.8, 4.6)])


@gp('SM_OC_Fountain_Nymphaeum_8m', 'fountains')
def nymphaeum(P):
    """Wall fountain, 8 m wide, 5.6 m tall: back wall with three arched niches and a cornice, a long basin, three gilded lion spouts.
    Faces -y; the back of the wall is at y = +0.5; basin reaches y = -2.4."""
    with P.at(move=(0, 0.0, 0)):
        block_wall(P, 8.0, 4.6, 1.0, 0.46, seed=31, coping=False)
    P.box(-4.1, -0.62, 4.6, 4.1, 0.55, 4.84, 'trim', bevel=0.03, segs=3)
    P.box(-4.2, -0.8, 4.84, 4.2, 0.6, 5.1, 'trim', bevel=0.04, segs=3)
    P.box(-4.2, -0.78, 5.1, 4.2, 0.55, 5.18, 'gold')
    for x in (-2.6, 0.0, 2.6):
        # arched niche: a dark recess drawn as an inlaid arch, framed in trim
        P.box(x - 0.95, -0.54, 0.7, x + 0.95, -0.46, 2.8, 'inlay', bevel=0.01)
        P.lathe([(0.0, 2.8), (0.95, 2.8), (0.95, 2.82), (0.0, 3.8)], 'inlay', seg=3) if False else None
        P.sweep([(-0.05, 0), (0.05, 0), (0.05, 0.15), (-0.05, 0.15)], [(x - 1.05, -0.55, 0.6), (x - 1.05, -0.55, 2.8)] + [(x - 1.05 * math.cos(t), -0.55, 2.8 + 1.05 * math.sin(t)) for t in np.linspace(0.2, math.pi - 0.2, 14)] + [(x + 1.05, -0.55, 2.8), (x + 1.05, -0.55, 0.6)], 'trim', up=(0, -1, 0))
        P.lathe([(0.0, 1.5), (0.22, 1.5), (0.2, 1.7), (0.0, 1.78)], 'gold', seg=16, cx=x, cy=-0.62)
        P.tube([(x, -0.62, 1.4), (x, -1.0, 1.15), (x, -1.7, 0.95)], 0.07, 'gold', seg=8)
    P.box(-4, -2.4, 0, 4, -0.5, 0.55, 'wall', bevel=0.02)
    P.box(-3.7, -2.1, 0.5, 3.7, -0.7, 0.58, 'glass')
    P.box(-4.05, -2.45, 0.55, 4.05, -2.2, 0.72, 'trim', bevel=0.03)
    P.hull_box(-4, -2.4, 0, 4, -0.5, 0.72)
    P.hull_box(-4, -0.5, 0, 4, 0.5, 5.18)


@gp('SM_OC_Well_Head_Round', 'fountains')
def well(P):
    """Round well head 3 m wide, 1.1 m high, with two posts and a gold-capped beam."""
    P.lathe([(1.2, 0), (1.6, 0), (1.6, 0.25), (1.45, 0.3), (1.4, 0.95), (1.5, 1.0), (1.55, 1.12), (1.2, 1.12), (1.2, 0)], 'wall', seg=64, loop=True)
    P.lathe([(0.0, 0.55), (1.2, 0.55), (1.2, 0.58), (0.0, 0.58)], 'glass', seg=48)
    for sx in (-1, 1):
        P.cyl(sx * 1.45, 0, 1.12, 3.4, 0.12, 'column', seg=16, bevel=0.0)
        P.lathe([(0, 0), (0.17, 0), (0.15, 0.1), (0.0, 0.14)], 'gold', seg=16, cx=sx * 1.45, cy=0) if False else None
    P.cyl(0, 0, 3.4, 3.6, 0.12, 'gold', seg=16) if False else None
    P.box(-1.7, -0.1, 3.4, 1.7, 0.1, 3.58, 'trim', bevel=0.03)
    P.hull([(1.6 * math.cos(t), 1.6 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 13)[:-1] for z in (0, 1.12)])


# ------------------------------------------------------------------ statues and monuments
def figure(P, h=3.2, spear=True, shield=True, helmet=True, scroll=False):
    """A draped standing figure facing -y: robe with carved folds, torso, arms, head, optional helmet, spear, shield."""
    fold = lambda T, Z, Rr, *a: np.where(Rr < 1e-6, Rr, Rr * (1 + 0.045 * np.sin(T * 9 + 2.0 * Z) * (1 - smooth(1.2, 1.7, Z)) + 0.03 * np.abs(np.sin(T * 5 + 1.0)) * (1 - smooth(1.5, 1.9, Z))))
    P.lathe([(0, 0), (0.56, 0), (0.58, 0.05), (0.52, 0.14), (0.46, 0.5), (0.40, 1.0), (0.34, 1.4), (0.30, 1.7), (0.0, 1.7)], 'wall', seg=72, rfn=fold)
    P.push(rot=np.diag([1.0, 0.72, 1.0]))
    P.lathe([(0, 1.65), (0.3, 1.65), (0.27, 1.95), (0.25, 2.25), (0.3, 2.45), (0.22, 2.6), (0.0, 2.62)], 'wall', seg=40)
    P.lathe([(0, 2.55), (0.09, 2.55), (0.08, 2.8), (0.0, 2.8)], 'wall', seg=16)
    P.pop()
    # sash across the chest
    P.tube([(-0.27, -0.12, 2.5), (0.0, -0.2, 2.1), (0.27, -0.1, 1.72)], 0.045, 'wall', seg=8)
    P.lathe([(0, 2.72), (0.14, 2.72), (0.17, 2.84), (0.15, 3.0), (0.07, 3.1), (0, 3.12)], 'wall', seg=28)     # head
    P.lathe([(0, 3.02), (0.18, 2.9), (0.19, 3.02), (0.15, 3.14), (0, 3.2)], 'wall', seg=28) if not helmet else None
    if helmet:
        P.lathe([(0, 2.92), (0.19, 2.92), (0.2, 3.04), (0.17, 3.2), (0, 3.26)], 'gold', seg=28)
        P.tube([(0, 0.17, 3.2), (0, 0.0, 3.5), (0, -0.2, 3.38), (0, -0.27, 3.15)], 0.035, 'gold', seg=8)
    # right arm holds the spear, left arm the shield
    P.tube([(0.30, 0.0, 2.35), (0.46, -0.08, 2.0), (0.58, -0.28, 2.0)], 0.06, 'wall', seg=10, scale=np.array([1.0, 0.9, 0.8]))
    P.lathe([(0, 0), (0.07, 0), (0.07, 0.12), (0, 0.15)], 'wall', seg=12, cx=0.58, cy=-0.3) if False else None
    if spear:
        P.tube([(0.58, -0.3, 0.0), (0.58, -0.3, h + 0.9)], 0.028, 'gold', seg=8)
        P.lathe([(0, h + 0.9), (0.06, h + 0.9), (0.05, h + 1.05), (0.0, h + 1.5)], 'gold', seg=12, cx=0.58, cy=-0.3)
    P.tube([(-0.30, 0.0, 2.35), (-0.48, -0.1, 1.9), (-0.38, -0.34, 1.78)], 0.06, 'wall', seg=10)
    if shield:
        P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(-0.62, -0.18, 1.4))
        P.lathe([(0, 0), (0.46, 0), (0.5, 0.05), (0.38, 0.12), (0.0, 0.2)], 'gold', seg=40)
        P.pop()
    if scroll:
        P.cyl(-0.38, -0.34, 1.7, 2.0, 0.045, 'trim', seg=10)


@gp('SM_OC_Statue_Athena_Plinth', 'statues')
def statue_athena(P):
    """Armed goddess on a tall plinth: 1.6 m plinth + 3.4 m figure with gold spear (to 7 m), helmet and shield. Footprint 2.4 x 2.4."""
    P.box(-1.2, -1.2, 0, 1.2, 1.2, 0.3, 'wall', bevel=0.03)
    P.box(-1.0, -1.0, 0.3, 1.0, 1.0, 1.25, 'wall', bevel=0.02)
    P.box(-1.12, -1.12, 1.25, 1.12, 1.12, 1.5, 'trim', bevel=0.04, segs=3)
    P.box(-1.0, -1.01, 0.6, 1.0, -0.98, 1.0, 'gold') if False else None
    with P.at(move=(0, 0, 1.5)):
        figure(P)
    P.hull_box(-1.2, -1.2, 0, 1.2, 1.2, 1.5)
    P.hull_box(-0.6, -0.6, 1.5, 0.6, 0.6, 4.9)


@gp('SM_OC_Statue_Orator_Plinth', 'statues')
def statue_orator(P):
    """Unarmed robed figure holding a scroll, on a low plinth, 2.4 m plinth footprint 2 x 2. A smaller civic statue for squares and house gardens."""
    P.box(-1.0, -1.0, 0, 1.0, 1.0, 0.25, 'wall', bevel=0.03)
    P.box(-0.85, -0.85, 0.25, 0.85, 0.85, 0.95, 'wall', bevel=0.02)
    P.box(-0.95, -0.95, 0.95, 0.95, 0.95, 1.15, 'trim', bevel=0.035, segs=3)
    with P.at(move=(0, 0, 1.15)):
        figure(P, spear=False, shield=False, helmet=False, scroll=True)
    P.hull_box(-1, -1, 0, 1, 1, 1.15)
    P.hull_box(-0.6, -0.6, 1.15, 0.6, 0.6, 4.4)


@gp('SM_OC_Plinth_Tall_2m', 'statues')
def plinth(P):
    """Empty plinth, 1.1 x 1.1 m, 2 m tall, with moulded base and cap and a gold inscription band, to carry any figure."""
    P.box(-0.7, -0.7, 0, 0.7, 0.7, 0.3, 'wall', bevel=0.03)
    P.box(-0.55, -0.55, 0.3, 0.55, 0.55, 1.65, 'wall', bevel=0.02)
    P.box(-0.58, -0.58, 0.7, 0.58, -0.54, 1.2, 'trim', bevel=0.01) if False else None
    P.box(-0.4, -0.575, 0.75, 0.4, -0.55, 1.2, 'gold')
    P.box(-0.65, -0.65, 1.65, 0.65, 0.65, 2.0, 'trim', bevel=0.04, segs=3)
    P.hull_box(-0.7, -0.7, 0, 0.7, 0.7, 2.0)


@gp('SM_OC_Altar_Horned', 'statues')
def altar(P):
    """Sacrificial altar with scrolled horns, gold rim and a swag frieze, 1.6 m tall."""
    P.box(-1.0, -0.8, 0, 1.0, 0.8, 0.25, 'wall', bevel=0.03)
    P.box(-0.85, -0.65, 0.25, 0.85, 0.65, 1.2, 'wall', bevel=0.02)
    P.box(-1.0, -0.8, 1.2, 1.0, 0.8, 1.4, 'trim', bevel=0.04, segs=3)
    P.box(-0.86, -0.67, 1.4, 0.86, 0.67, 1.46, 'gold')
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.tube([(sx * 0.86, sy * 0.65, 1.4), (sx * 0.86, sy * 0.65, 1.62), (sx * 0.72, sy * 0.65, 1.7)], 0.09, 'trim', seg=10)
    for i in range(5):
        x = -0.6 + i * 0.3
        P.lathe([(0, 0.0), (0.12, 0.05), (0.09, 0.3), (0.0, 0.34)], 'trim', seg=14, cx=x, cy=-0.66, theta0=0) if False else None
        P.tube([(x - 0.15, -0.67, 0.95), (x, -0.69, 0.78), (x + 0.15, -0.67, 0.95)], 0.035, 'trim', seg=8)
    P.hull_box(-1, -0.8, 0, 1, 0.8, 1.7)


@gp('SM_OC_Stele_Inscribed', 'statues')
def stele(P):
    """Tall inscribed slab (stele) 1.2 x 0.3 m, 3 m tall, crowned by a palmette and a gold text field."""
    P.box(-0.75, -0.4, 0, 0.75, 0.4, 0.25, 'wall', bevel=0.03)
    P.box(-0.55, -0.15, 0.25, 0.55, 0.15, 2.7, 'wall', bevel=0.02)
    P.box(-0.4, -0.16, 0.9, 0.4, -0.15, 2.3, 'gold')
    P.lathe([(0, 0), (0.5, 0), (0.45, 0.2), (0.25, 0.42), (0.0, 0.5)], 'trim', seg=16, cx=0, cy=0) if False else None
    P.sweep([(-0.55, 0), (0.55, 0), (0.45, 0.35), (0.2, 0.6), (0.0, 0.65), (-0.2, 0.6), (-0.45, 0.35)], [(0, -0.17, 2.7), (0, 0.17, 2.7)], 'trim', up=(0, 0, 1))
    P.hull_box(-0.75, -0.4, 0, 0.75, 0.4, 3.35)


# ------------------------------------------------------------------ lamps and braziers
@gp('SM_OC_Lamp_Post_Bronze', 'lamps')
def lamp_post(P):
    """Street lamp, 3.8 m: marble base, fluted bronze post, two curled arms, glass lanterns (glass slot) and a gold crown."""
    P.box(-0.35, -0.35, 0, 0.35, 0.35, 0.2, 'wall', bevel=0.02)
    P.lathe([(0, 0.2), (0.28, 0.2), (0.26, 0.4), (0.18, 0.55), (0.14, 0.8), (0.12, 3.2), (0.17, 3.3), (0.0, 3.4)], 'bronze', seg=24,
            rfn=lambda T, Z, Rr, *a: Rr - 0.012 * (np.abs(np.sin(T * 6)) > 0.7) * (Z > 0.8) * (Z < 3.1) * (Rr > 0.05))
    for sx in (-1, 1):
        pts = [(sx * 0.1, 0, 3.0), (sx * 0.5, 0, 3.15), (sx * 0.85, 0, 3.0), (sx * 0.9, 0, 2.8)]
        P.tube(pts, 0.035, 'bronze', seg=8)
        P.lathe([(0, 2.35), (0.14, 2.4), (0.17, 2.55), (0.15, 2.75), (0.0, 2.8)], 'glass', seg=16, cx=sx * 0.9, cy=0)
        P.lathe([(0, 2.8), (0.2, 2.8), (0.16, 2.88), (0.0, 2.98)], 'gold', seg=16, cx=sx * 0.9, cy=0)
    P.lathe([(0, 3.4), (0.16, 3.4), (0.1, 3.6), (0.0, 3.85)], 'gold', seg=16)
    P.hull_box(-0.35, -0.35, 0, 0.35, 0.35, 0.3)
    P.hull([(0.15 * math.cos(t), 0.15 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0.3, 3.8)])


@gp('SM_OC_Lamp_Wall_Bracket', 'lamps')
def lamp_bracket(P):
    """Wall bracket lamp: plate on the wall (back at y = 0), curved bronze arm, glass lantern. Mount about 3 m up."""
    P.box(-0.14, -0.04, -0.2, 0.14, 0.0, 0.2, 'bronze', bevel=0.01)
    P.tube([(0, -0.02, 0.0), (0, -0.4, 0.0), (0, -0.62, 0.12), (0, -0.62, 0.3)], 0.03, 'bronze', seg=8)
    P.lathe([(0, 0.3), (0.12, 0.3), (0.15, 0.45), (0.13, 0.62), (0.0, 0.66)], 'glass', seg=14, cx=0, cy=-0.62)
    P.lathe([(0, 0.62), (0.17, 0.62), (0.12, 0.7), (0.0, 0.8)], 'gold', seg=14, cx=0, cy=-0.62)
    P.hull_box(-0.15, -0.8, -0.2, 0.15, 0.0, 0.85)


@gp('SM_OC_Brazier_Stone_Pedestal', 'lamps')
def brazier_stone(P):
    """Marble pedestal brazier, 1.6 m: fluted stem, gold bowl with flame (glass slot)."""
    P.lathe([(0, 0), (0.45, 0), (0.43, 0.12), (0.3, 0.2), (0.22, 0.3), (0.2, 0.9), (0.28, 1.0), (0.5, 1.1), (0.0, 1.1)], 'wall', seg=32,
            rfn=lambda T, Z, Rr, *a: Rr - 0.015 * (np.abs(np.sin(T * 8)) > 0.6) * (Z > 0.35) * (Z < 0.85) * (Rr > 0.05))
    P.lathe([(0, 1.0), (0.6, 1.2), (0.65, 1.36), (0.55, 1.34), (0.0, 1.15)], 'gold', seg=32)
    P.lathe([(0, 1.25), (0.38, 1.3), (0.2, 1.8), (0.08, 2.3), (0, 2.6)], 'glass', seg=20)
    P.hull([(0.5 * math.cos(t), 0.5 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, 1.4)])


# ------------------------------------------------------------------ gardens and street furniture
def foliage(P, c, r, rough=0.12, seed=1, mat='leaf', seg=24):
    """A leafy mass: a lumpy ellipsoid made by a lathe with noise on its radius."""
    rng = random.Random(seed)
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    prof = [(0.0, c[2] - r[2])] + [(r[0] * math.sin(a), c[2] - r[2] * math.cos(a)) for a in np.linspace(0.12, math.pi - 0.12, 14)] + [(0.0, c[2] + r[2])]
    P.lathe(prof, mat, seg=seg, cx=c[0], cy=c[1],
            rfn=lambda T, Z, Rr, *a: np.where(Rr < 1e-6, Rr, Rr * (1 + rough * np.sin(T * 5 + ph[0] + Z * 4) * np.cos(T * 3 + ph[1]) + 0.5 * rough * np.sin(Z * 9 + ph[2]))))


@gp('SM_OC_Planter_Trough_4m', 'gardens')
def planter_trough(P):
    """Marble trough 4 m x 0.9 x 0.8 with moulded rim, clipped box hedge and lavender mounds (foliage slot)."""
    P.box(-2, -0.45, 0, 2, 0.45, 0.2, 'wall', bevel=0.03)
    P.box(-1.9, -0.4, 0.2, 1.9, 0.4, 0.62, 'wall', bevel=0.02)
    P.box(-2.05, -0.5, 0.62, 2.05, 0.5, 0.8, 'trim', bevel=0.035, segs=3)
    P.box(-1.85, -0.35, 0.78, 1.85, 0.35, 0.84, 'floor') if False else None
    for i in range(6):
        foliage(P, (-1.6 + i * 0.64, 0, 1.0), (0.42, 0.35, 0.3), 0.14, seed=i)
    P.hull_box(-2.05, -0.5, 0, 2.05, 0.5, 0.8)


@gp('SM_OC_Planter_Urn_Olive', 'gardens')
def planter_olive(P):
    """Large marble urn with a gnarled olive tree, 3.8 m tall."""
    P.lathe([(0, 0), (0.4, 0), (0.42, 0.05), (0.3, 0.2), (0.28, 0.35), (0.6, 0.65), (0.78, 0.95), (0.8, 1.1), (0.7, 1.15), (0.0, 1.1)], 'wall', seg=40,
            rfn=lambda T, Z, Rr, *a: Rr + 0.018 * np.abs(np.sin(T * 10)) * ((Z > 0.6) & (Z < 1.0)) * (Rr > 0.05))
    P.lathe([(0, 1.05), (0.7, 1.05), (0.7, 1.12), (0, 1.12)], 'terracotta', seg=32)
    P.tube([(0, 0, 1.1), (0.05, 0.08, 1.7), (-0.12, 0.0, 2.2), (0.0, -0.1, 2.7)], 0.1, 'bronze', seg=10, scale=np.array([1.0, 0.8, 0.7, 0.55]))
    P.tube([(-0.05, 0.0, 1.9), (-0.55, 0.1, 2.3), (-0.9, 0.0, 2.55)], 0.055, 'bronze', seg=8)
    P.tube([(0.0, 0.0, 2.1), (0.6, -0.1, 2.5), (0.95, 0.1, 2.75)], 0.055, 'bronze', seg=8)
    rng = random.Random(9)
    for i in range(34):                       # a crown of small leaf clumps, thicker toward the top, each lumpy
        a_ = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.15, 1.15) * (1.0 - 0.0)
        z = 2.45 + 0.9 * (1 - (rr / 1.2) ** 2) + rng.uniform(-0.12, 0.25)
        r = rng.uniform(0.26, 0.4)
        foliage(P, (rr * math.cos(a_), rr * math.sin(a_), z), (r, r * 0.9, r * 0.6), 0.22, seed=30 + i, seg=14)
    P.hull([(0.8 * math.cos(t), 0.8 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, 1.1)])
    P.hull_box(-1.5, -0.9, 1.1, 1.5, 0.9, 3.8)


@gp('SM_OC_Cypress_Tall_6m', 'gardens')
def cypress(P):
    """Tall slender cypress, 6.5 m, with a short trunk (foliage slot)."""
    P.cyl(0, 0, 0, 0.8, 0.14, 'bronze', seg=12, r1=0.1)
    rng = random.Random(4)
    ph = [rng.uniform(0, 6) for _ in range(3)]
    prof = [(0.0, 0.5)] + [(0.78 * math.sin(math.pi * (t ** 0.8)) ** 0.8 * (1 - 0.35 * t), 0.5 + 6.0 * t) for t in np.linspace(0.02, 0.985, 30)] + [(0.0, 6.5)]
    P.lathe(prof, 'leaf', seg=48, rfn=lambda T, Z, Rr, *a: np.where(Rr < 1e-6, Rr, Rr * (1 + 0.10 * np.sin(T * 7 + Z * 3.1 + ph[0]) * np.cos(Z * 5.3 + ph[1]) + 0.05 * np.sin(T * 17 + Z * 9.0 + ph[2]) + 0.04 * np.sin(Z * 21 + T * 3))))
    P.hull([(0.5 * math.cos(t), 0.5 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, 3.0)])
    P.hull([(0.2 * math.cos(t), 0.2 * math.sin(t), 6.5) for t in np.linspace(0, 2 * math.pi, 5)[:-1]] + [(0.5 * math.cos(t), 0.5 * math.sin(t), 3.0) for t in np.linspace(0, 2 * math.pi, 9)[:-1]])


@gp('SM_OC_Hedge_Box_4m', 'gardens')
def hedge(P):
    """Clipped box hedge 4 m long, 0.8 m wide, 1.1 m high, scalloped top (foliage slot)."""
    for i in range(8):
        foliage(P, (-1.75 + i * 0.5, 0, 0.55), (0.34, 0.4, 0.5), 0.07, seed=40 + i, seg=16)
    P.hull_box(-2, -0.4, 0, 2, 0.4, 1.1)


@gp('SM_OC_Bench_Marble_3m', 'furniture')
def bench_lion(P):
    """Marble bench 3 m with carved lion-paw legs and a thick seat."""
    for sx in (-1, 1):
        P.box(sx * 1.3 - 0.2, -0.3, 0, sx * 1.3 + 0.2, 0.3, 0.14, 'wall', bevel=0.02)
        P.lathe([(0, 0.0), (0.22, 0.0), (0.2, 0.14), (0.12, 0.3), (0.2, 0.44), (0.0, 0.46)], 'wall', seg=16, cx=sx * 1.3, cy=0) if False else None
        P.box(sx * 1.3 - 0.17, -0.27, 0.14, sx * 1.3 + 0.17, 0.27, 0.44, 'wall', bevel=0.04, segs=3)
        P.lathe([(0, 0), (0.11, 0), (0.1, 0.03), (0, 0.12)], 'gold', seg=10, cx=sx * 1.3, cy=-0.28)
    P.box(-1.6, -0.34, 0.44, 1.6, 0.34, 0.6, 'trim', bevel=0.04, segs=3)
    P.hull_box(-1.6, -0.34, 0, 1.6, 0.34, 0.6)


@gp('SM_OC_Bench_Exedra_Curved', 'furniture')
def exedra(P):
    """Semicircular marble exedra bench, radius 3.2 m, with a high curved back (opens toward -y), for plazas and gardens."""
    n = 28
    th = np.linspace(math.radians(15), math.radians(165), n)
    path = [(3.25 * math.cos(t), 3.25 * math.sin(t), 0.0) for t in th]
    # profile: a = inward distance from the path circle, b = height (seat 0.5 m, back 1.7 m)
    prof = [(-0.35, 0), (0.35, 0), (0.35, 0.14), (0.4, 0.2), (0.4, 0.46), (0.45, 0.5), (0.45, 0.58), (0.3, 0.58), (0.3, 0.5), (0.0, 0.5), (-0.05, 0.6), (-0.08, 1.5),
            (-0.18, 1.58), (-0.2, 1.72), (-0.42, 1.72), (-0.4, 1.58), (-0.35, 1.5), (-0.35, 0.6)]
    prof = [(a, b) for a, b in prof]
    P.sweep(prof, path, 'wall', up=(0, 0, 1), a_sign=1.0)
    P.sweep([(-0.4, 1.72), (-0.1, 1.72), (-0.1, 1.76), (-0.4, 1.76)], path, 'gold', up=(0, 0, 1))
    for t in (th[0], th[-1], math.pi / 2):
        P.lathe([(0, 0), (0.28, 0), (0.25, 0.1), (0.18, 0.5), (0.2, 1.7), (0.3, 1.8), (0, 1.86)], 'column', seg=20, cx=3.55 * math.cos(t), cy=3.55 * math.sin(t))
    P.hull([(r * math.cos(t), r * math.sin(t), z) for t in np.linspace(th[0], th[-1], 9) for r in (2.8, 3.7) for z in (0, 1.8)])


@gp('SM_OC_Market_Stall_4m', 'furniture')
def stall(P):
    """Market stall 4 x 2.4 m: marble counter with a shelf, four gilded posts, striped canopy (fabric slot). 3.2 m tall."""
    P.box(-1.9, -0.5, 0, 1.9, 0.5, 0.2, 'wall', bevel=0.02)
    P.box(-1.8, -0.4, 0.2, 1.8, 0.4, 0.95, 'wall', bevel=0.02)
    P.box(-1.95, -0.52, 0.95, 1.95, 0.52, 1.1, 'trim', bevel=0.04, segs=3)
    P.box(-1.6, 0.52, 0.0, 1.6, 1.0, 0.1, 'wall') if False else None
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.lathe([(0, 0), (0.1, 0), (0.08, 0.1), (0.07, 2.9), (0.1, 3.0), (0.0, 3.05)], 'column', seg=14, cx=sx * 1.85, cy=sy * 1.0)
            P.lathe([(0, 3.0), (0.13, 3.0), (0.1, 3.12), (0.0, 3.22)], 'gold', seg=12, cx=sx * 1.85, cy=sy * 1.0)
    P.hull_box(-2, -0.5, 0, 2, 0.5, 1.1)
    for i in range(10):
        x0 = -2.2 + i * 0.44
        P.sweep([(0, 0), (0.44, 0), (0.44, 0.03), (0, 0.03)], [(x0, -1.3, 3.0), (x0, 0.0, 3.35), (x0, 1.3, 3.0)], 'fabric' if i % 2 == 0 else 'trim', up=(0, 0, 1)) if False else None
        P.add_polys(np.array([(x0, -1.2, 3.02), (x0 + 0.44, -1.2, 3.02), (x0 + 0.44, 0.0, 3.4), (x0, 0.0, 3.4), (x0, -1.2, 2.98), (x0 + 0.44, -1.2, 2.98), (x0 + 0.44, 0.0, 3.36), (x0, 0.0, 3.36)]),
                    [[0, 1, 2, 3], [7, 6, 5, 4], [4, 5, 1, 0], [5, 6, 2, 1], [6, 7, 3, 2], [7, 4, 0, 3]], 'fabric' if i % 2 == 0 else 'trim')
        P.add_polys(np.array([(x0, 1.2, 3.02), (x0 + 0.44, 1.2, 3.02), (x0 + 0.44, 0.0, 3.4), (x0, 0.0, 3.4), (x0, 1.2, 2.98), (x0 + 0.44, 1.2, 2.98), (x0 + 0.44, 0.0, 3.36), (x0, 0.0, 3.36)]),
                    [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], 'fabric' if i % 2 == 0 else 'trim')
    P.hull_box(-2.2, -1.2, 2.95, 2.2, 1.2, 3.45)
