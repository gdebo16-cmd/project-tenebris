"""Olympus city: buildings. 8 m bay, 5 m storey, outside is -y, pivot at the middle of the foot. Walls are the kit's tight-jointed ashlar."""
from common import *

REG = []


def ex(name, group='buildings'):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


def wall8(P, hole=None, seed=1, storeys=1, **kw):
    ashlar_wall(P, width=8.0, storeys=storeys, hole=hole, seed=seed, **kw)
    wall_collision(P, hole, width=8.0, storeys=storeys)


# ------------------------------------------------------------------ walls (8 m bay)
H_DOOR = dict(cx=0.0, w=2.8, vb=-0.2, vs=3.2)
H_WIN = dict(cx=0.0, w=1.8, vb=1.1, vs=3.3)
H_SHOP = dict(cx=0.0, w=5.2, vb=-0.2, vs=2.6)
H_NICHE = dict(cx=0.0, w=1.6, vb=0.9, vs=3.4)


@ex('SM_OC_Wall_Plain_8m')
def wall_plain(P):
    wall8(P, seed=101)


@ex('SM_OC_Wall_Door_8m')
def wall_door(P):
    wall8(P, H_DOOR, seed=102)


@ex('SM_OC_Wall_Window_8m')
def wall_window(P):
    wall8(P, H_WIN, seed=103, glass=True, sill=True)


@ex('SM_OC_Wall_Shopfront_8m')
def wall_shop(P):
    """Wide arched opening for a shop or workshop (5.2 m), shutters left to the level artist."""
    wall8(P, H_SHOP, seed=104)


@ex('SM_OC_Wall_Relief_8m')
def wall_relief(P):
    wall8(P, seed=105, panels=[dict(kind='roundel', c=(0.0, 2.55), r=1.3),
                               dict(kind='scroll_v', rect=(-3.5, -2.4, 0.9, 4.0)),
                               dict(kind='scroll_v', rect=(2.4, 3.5, 0.9, 4.0))])


@ex('SM_OC_Wall_Upper_Window_8m')
def wall_upper(P):
    """Second storey: tall window with a sill, for stacking on a Door or Shopfront bay (z = 5)."""
    wall8(P, dict(cx=0.0, w=1.5, vb=1.0, vs=3.4), seed=106, glass=True, sill=True)


@ex('SM_OC_Wall_Wide_Window_8m')
def wall_wide(P):
    wall8(P, dict(cx=0.0, w=3.6, vb=1.2, vs=3.0), seed=107, glass=True, sill=True)


@ex('SM_OC_Corner_Pier_5m')
def corner_pier(P):
    E.pier(P, 1.4)


@ex('SM_OC_Wall_Tall_Plain_8x10m')
def wall_tall(P):
    """Two storeys, no openings: a blank temple or granary wall (10 m)."""
    wall8(P, seed=110, storeys=2)


# ------------------------------------------------------------------ balcony and cornice
@ex('SM_OC_Balcony_8m')
def balcony(P):
    """Projecting balcony 8 m wide, 1.6 m deep. Attach at z = 5 on the -y face (slab top at z = 5.0 relative to the wall foot, pivot at z = 0 of the slab)."""
    P.box(-4, -1.6, -0.45, 4, 0.0, 0, 'wall', bevel=0.02)
    P.box(-4.1, -1.7, -0.12, 4.1, 0.05, 0.0, 'trim', bevel=0.03, segs=3)
    for i in range(9):
        x = -3.6 + i * 0.9
        P.box(x - 0.16, -1.45, -1.05, x + 0.16, -0.05, -0.42, 'trim', bevel=0.03)
        P.lathe([(0, -1.05), (0.14, -1.05), (0.14, -1.12), (0.06, -1.2), (0, -1.28)], 'gold', seg=12, cx=x, cy=-1.45)
    with P.at(move=(0, -1.45, 0), rz=0):
        E.balustrade(P, 8.0, y=0.0, z0=0.0)
    for sx in (-1, 1):
        with P.at(move=(sx * 3.95, -0.75, 0), rz=math.pi / 2):
            E.balustrade(P, 1.4, y=0.0, z0=0.0, post_ends=False)
    P.hull_box(-4.1, -1.7, -1.2, 4.1, 0.05, 0)
    P.hull_box(-4.1, -1.7, 0, 4.1, -1.25, 1.0)


# ------------------------------------------------------------------ roofs
def roof_tiles(P, x0, x1, y0, z0, run, rise, ridge=True):
    """A pitched roof plane of marble pan-tiles from the eave (y0, z0) climbing +y by run and +z by rise."""
    n = int(round((x1 - x0) / 0.5))
    # slab (thick, with a nosing at the eave)
    prof = [(y0 - 0.25, z0 - 0.1), (y0 - 0.25, z0 + 0.12), (y0, z0 + 0.1), (y0 + run, z0 + rise + 0.1), (y0 + run, z0 + rise - 0.35), (y0, z0 - 0.35 + 0.0)]
    P.sweep(prof, [(x0, 0, 0), (x1, 0, 0)], 'wall', up=(0, 0, 1))
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        # round cover tiles along the slope, and a gold antefix at the eave
        p = [(x, y0 + 0.0 + t * run, z0 + 0.1 + t * rise + 0.02) for t in np.linspace(0, 1, 4)]
        P.tube(p, 0.09, 'trim', seg=10)
        P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(x, y0 - 0.2, z0 + 0.2))
        P.lathe([(0, 0), (0.1, 0), (0.12, 0.03), (0.08, 0.1), (0.04, 0.17), (0, 0.2)], 'gold', seg=12)
        P.pop()


@ex('SM_OC_Roof_Gable_8x8m', 'roofs')
def roof_gable(P):
    """Low Greek gable roof over one 8 x 8 m cell. Ridge runs along x, eaves at y = -4 and +4, eave height z = 0, ridge z = 1.6."""
    roof_tiles(P, -4.0, 4.0, -4.0, 0.0, 4.0, 1.6)
    with P.at(move=(0, 0, 0), rz=math.pi):
        roof_tiles(P, -4.0, 4.0, -4.0, 0.0, 4.0, 1.6)
    P.box(-4.1, -0.22, 1.5, 4.1, 0.22, 1.85, 'trim', bevel=0.05)
    P.hull([(-4, -4.25, 0), (4, -4.25, 0), (-4, 0, 1.85), (4, 0, 1.85), (-4, 4.25, 0), (4, 4.25, 0)])


@ex('SM_OC_Roof_Gable_End_8m', 'roofs')
def roof_gable_end(P):
    """Closing gable (pediment) for the roof's open end: 8 m wide, 1.6 m high, with the sunburst."""
    E.pediment(P, 8.0, 1.6)


@ex('SM_OC_Roof_Hip_8x8m', 'roofs')
def roof_hip(P):
    """Pyramid roof for a square 8 x 8 cell (corner pavilions, shrines). Eave z = 0, apex z = 2.9, 0.3 m overhang, gold finial."""
    for k in range(4):
        a = k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        rot = lambda x, y, z: (x * c - y * s, x * s + y * c, z)
        top = [rot(-4.3, -4.3, 0.1), rot(4.3, -4.3, 0.1), rot(0.0, 0.0, 3.0)]
        bot = [rot(-4.3, -4.3, -0.3), rot(4.3, -4.3, -0.3), rot(0.0, 0.0, 2.65)]
        P.add_polys(np.array(top + bot), [[0, 1, 2], [3, 5, 4], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]], 'wall')
        P.tube([rot(-4.28, -4.28, 0.12), rot(0, 0, 3.0)], 0.09, 'trim', seg=8)
    P.lathe([(0, 2.9), (0.32, 2.9), (0.26, 3.2), (0.12, 3.6), (0, 4.0)], 'gold', seg=16)
    P.hull([(-4.3, -4.3, -0.3), (4.3, -4.3, -0.3), (-4.3, 4.3, -0.3), (4.3, 4.3, -0.3), (0, 0, 3.0)])


@ex('SM_OC_Roof_Terrace_8x8m', 'roofs')
def roof_terrace(P):
    """Flat roof terrace slab 8 x 8 m with a balustrade on the front edge (-y) and a gold edge line. Top z = 0."""
    # the paving top is a finely subdivided sheet (0.25 m grid) so the baked ambient occlusion has vertices all over it, not only at the corners
    us = samples(-4, 4, 0.25)
    sheet(P, us, us, lambda U, V: np.stack([U, V, 0 * U], -1), back=lambda U, V: np.stack([U, V, -0.7 + 0 * U], -1), mat='wall')
    # moulded edge as four boxes OUTSIDE the slab (they only touch it, they do not overlap its top: an overlapping box gave a black top)
    for sx in (-1, 1):
        P.box(min(sx * 4.0, sx * 4.1), -4.12, -0.32, max(sx * 4.0, sx * 4.1), 4.1, 0.0, 'trim', bevel=0.03, segs=3)
    P.box(-4.0, -4.12, -0.32, 4.0, -4.0, 0.0, 'trim', bevel=0.03, segs=3)
    P.box(-4.0, 4.0, -0.32, 4.0, 4.1, 0.0, 'trim', bevel=0.03, segs=3)
    P.box(-4.105, -4.125, -0.1, 4.105, -4.09, -0.06, 'gold')
    E.balustrade(P, 8.0, y=-3.9, z0=0.0)
    P.hull_box(-4.1, -4.1, -0.7, 4.1, 4.1, 0)
    P.hull_box(-4, -4.1, 0, 4, -3.7, 1.0)


# ------------------------------------------------------------------ colonnades (stoa, porch, propylaea)
def entab(P, y, z, sc=1.0, x=0.0):
    """The kit's 8 m Doric entablature (2.4 m tall) scaled by sc and set on top of columns at height z, centred at (x, y)."""
    with P.at(move=(x, y, z)):
        P.push(rot=np.diag([1.0, sc, sc]))
        O.ent_doric(P)
        P.pop()


def steps_front(P, x0, x1, y_edge, n, rise, tread, mat='wall'):
    """n steps along x from x0 to x1 climbing +y; the front tread edge is at y_edge. Top z = n * rise."""
    st = [(y_edge + i * tread, rise * (i + 1)) for i in range(n)]
    E.nosed_steps_simple(P, x0, x1, st, y_edge + n * tread + 0.4, mat)


@ex('SM_OC_Stoa_Bay_8m', 'colonnades')
def stoa_bay(P):
    """One 8 m bay of a market stoa: a Doric colonnade (two columns, 4 m apart) on two steps, 6 m deep covered floor, coffered beams.
    Colonnade line at y = 0, columns at x = -2 and +2 (4 m rhythm continues across bays). Column top z = 5.4, entablature to 6.84.
    The back wall (Wall_Shopfront / Door) stands at y = 6.0, its outside facing the colonnade."""
    base = 0.4
    steps_front(P, -4, 4, -1.5, 2, 0.2, 0.45)
    P.box(-4, -0.1, 0, 4, 6.3, base, 'floor', bevel=0.01)
    for x in (-2.0, 2.0):
        with P.at(move=(x, 0, base)):
            O.doric(P, R=0.46, H=5.0, n=20)
    entab(P, 0.0, base + 5.0, 0.6)
    # beam ceiling: marble beams across to the back wall, with a carved lower edge
    for i in range(7):
        y = 0.9 + i * 0.85
        P.box(-3.98, y - 0.18, base + 4.55, 3.98, y + 0.18, base + 5.0, 'trim', bevel=0.02)
        P.box(-3.98, y - 0.22, base + 4.5, 3.98, y + 0.22, base + 4.56, 'gold') if i % 3 == 1 else None
    P.box(-4, 0.4, base + 5.0, 4, 6.3, base + 5.15, 'wall', bevel=0.01)
    P.hull_box(-4, -1.5, 0, 4, 0.1, base)
    P.hull_box(-4, 0.1, 0, 4, 6.3, base)
    P.hull_box(-4, 0.4, base + 4.5, 4, 6.3, base + 5.15)


@ex('SM_OC_Stoa_Roof_8m', 'colonnades')
def stoa_roof(P):
    """Lean-to roof for a Stoa bay: eave over the entablature (y = -0.7, z = 0), rising 1.9 m over 7.6 m toward +y. Sits on z = 5.4 + 1.44 = 6.84."""
    roof_tiles(P, -4.0, 4.0, -0.7, 0.0, 7.6, 1.9)
    P.hull([(-4, -0.95, 0), (4, -0.95, 0), (-4, 6.9, 2.0), (4, 6.9, 2.0), (-4, 6.9, 0), (4, 6.9, 0)])


@ex('SM_OC_Stoa_Corner_Column_5m', 'colonnades')
def stoa_corner(P):
    """A single sturdy Doric column with its plinth and a short stub of entablature, for stoa ends and L-corners (stub reaches +x and +y)."""
    P.box(-1.2, -1.2, 0, 1.2, 1.2, 0.4, 'wall', bevel=0.02)
    with P.at(move=(0, 0, 0.4)):
        O.doric(P, R=0.5, H=5.0, n=20)
    P.hull_box(-1.2, -1.2, 0, 1.2, 1.2, 0.4)


@ex('SM_OC_Porch_Prostyle_8m', 'colonnades')
def porch(P):
    """Villa / temple front porch to stand against a Door wall: four Doric columns, three steps, coffered ceiling, pediment on top.
    The wall's outside face is at y = 0 (the porch sits in front, -y). Depth 4.2 m. Column top z = 0.6 + 5 = 5.6, pediment to 8.9."""
    base = 0.6
    steps_front(P, -4.2, 4.2, -4.8, 3, 0.2, 0.45)
    P.box(-4.1, -3.4, 0, 4.1, 0.25, base, 'floor', bevel=0.012)
    for x in (-3.0, -1.0, 1.0, 3.0):
        with P.at(move=(x, -3.0, base)):
            O.doric(P, R=0.45, H=5.0, n=20)
    entab(P, -3.0, base + 5.0, 0.6)
    for i in range(5):
        y = -2.6 + i * 0.7
        P.box(-3.98, y - 0.15, base + 4.6, 3.98, y + 0.15, base + 5.0, 'trim', bevel=0.02)
    P.box(-4, -3.0, base + 5.0, 4, 0.3, base + 5.15, 'wall', bevel=0.01)
    with P.at(move=(0, -3.0, base + 5.0 + 1.44)):
        E.pediment(P, 8.0, 1.7)
    P.hull_box(-4.2, -4.8, 0, 4.2, 0.25, base)
    P.hull_box(-4, -3.0, base + 4.6, 4, 0.3, base + 5.15)


@ex('SM_OC_Gate_Propylaea_16m', 'colonnades')
def propylaea(P):
    """Ceremonial city gate 16 m wide, 13 m high: two ashlar towers of wall flanking an 8 m open passage, a Doric portico of four
    colossal columns (8 m), a 16 m entablature and a gilded pediment. The passage runs along y; the outside faces -y."""
    for sx in (-1, 1):
        with P.at(move=(sx * 6.0, 1.4, 0)):
            ashlar_wall(P, width=4.0, storeys=2, thick=1.2, seed=120 + sx)
            wall_collision(P, width=4.0, thick=1.2, storeys=2)
        for dx in (-1.0, 1.0):
            with P.at(move=(sx * 6.0 + dx, -0.9, 0)):
                O.doric(P, R=0.75, H=8.0, n=20)
    P.box(-4.05, 0.8, 8.0, 4.05, 2.0, 10.0, 'wall', bevel=0.02)
    for x in (-4.0, 4.0):
        entab(P, -0.9, 8.0, 1.0, x=x)
    with P.at(move=(0, -0.9, 10.4)):
        E.pediment(P, 16.0, 3.0)
    P.box(-4.05, 0.8, 7.4, 4.05, 2.0, 8.0, 'trim', bevel=0.02)
    P.hull_box(-8, 0.8, 0, -4, 2.0, 10)
    P.hull_box(4, 0.8, 0, 8, 2.0, 10)
    P.hull_box(-4, 0.8, 8, 4, 2.0, 10)
    P.hull_box(-8, -1.4, 8, 8, 0.9, 10.4)


# ------------------------------------------------------------------ stairs, terraces, block walls
def block_wall(P, w, h, thick, course=0.5, seed=1, mat='wall', coping=True, along='x'):
    """Running-bond ashlar of bevelled blocks (cheap and clean) for retaining walls, kerbs and basin rims. Front face is -y."""
    rng = random.Random(seed)
    n = max(1, int(round(h / course)))
    ch = h / n
    for r in range(n):
        x = -w / 2
        off = (0.0 if r % 2 == 0 else -0.5 * rng.uniform(0.7, 1.2))
        x += off
        while x < w / 2 - 0.02:
            L = rng.uniform(0.9, 1.5)
            x0, x1 = max(x, -w / 2), min(x + L, w / 2)
            if x1 - x0 > 0.15:
                P.box(x0 + 0.004, -thick / 2, r * ch + 0.004, x1 - 0.004, thick / 2, (r + 1) * ch - 0.004, mat, bevel=0.014)
            x += L
    if coping:
        P.box(-w / 2 - 0.02, -thick / 2 - 0.1, h, w / 2 + 0.02, thick / 2 + 0.1, h + 0.14, 'trim', bevel=0.03, segs=3)


@ex('SM_OC_Terrace_Wall_8m', 'terraces')
def terrace_wall(P):
    """Retaining wall of a stepped terrace: 8 m long, 2 m high plus moulded coping, 1 m thick. Front (-y) is the wall face."""
    block_wall(P, 8.0, 2.0, 1.0, 0.5, seed=7)
    P.hull_box(-4, -0.6, 0, 4, 0.6, 2.14)


@ex('SM_OC_Terrace_Wall_Corner', 'terraces')
def terrace_corner(P):
    block_wall(P, 1.6, 2.0, 1.0, 0.5, seed=8)
    P.box(-0.5, -0.5, 2.14, 0.5, 0.5, 2.4, 'trim', bevel=0.04)
    P.hull_box(-0.8, -0.6, 0, 0.8, 0.6, 2.4)


@ex('SM_OC_Terrace_Stairs_8m', 'terraces')
def terrace_stairs(P):
    """Wide terrace stair: 8 m, 10 steps (rise 0.2, tread 0.4) = 2 m up over 4 m, with low cheek walls. Bottom at y = 0, climbs +y; cheeks add 1 m each side."""
    E.step_solid(P, 8.0, 10, 0.2, 0.4)
    for sx in (-1, 1):
        xc = sx * 4.5
        P.sweep([(-0.4, 0.0), (-0.4, 0.5), (0.0, 0.5), (4.0, 2.55), (4.0, 0.0)], [(xc - 0.5, 0, 0), (xc + 0.5, 0, 0)], 'wall', up=(0, 0, 1))
        P.sweep([(-0.45, 0.45), (-0.45, 0.58), (0.0, 0.58), (4.05, 2.68), (4.05, 2.55), (0.0, 0.45)], [(xc - 0.58, 0, 0), (xc + 0.58, 0, 0)], 'trim', up=(0, 0, 1))
    P.hull([(-4, 0, 0), (4, 0, 0), (-4, 4, 2), (4, 4, 2), (-4, 4, 0), (4, 4, 0)])


@ex('SM_OC_Terrace_Stairs_Grand_16m', 'terraces')
def terrace_stairs_grand(P):
    """Grand civic stair, 16 m wide, 30 steps of 0.15 x 0.45 = 4.5 m up over 13.5 m, with gilded newel balls. Climbs +y from y = 0."""
    E.flight_with_cheeks(P, 15.0, 30, 0.15, 0.45, cheek=0.7, rail_h=1.1)
    P.hull([(-7.5, 0, 0), (7.5, 0, 0), (-7.5, 13.5, 4.5), (7.5, 13.5, 4.5), (-7.5, 13.5, 0), (7.5, 13.5, 0)])
