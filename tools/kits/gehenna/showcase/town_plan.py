"""Gehenna town, laid out on a real gothic town plan: Rothenburg ob der Tauber's old town, scaled down and reworked
for the Gehenna kits. Not a grid and not random placement:
- the castle stands on a spur at the west end; Herrngasse, a wide street, runs east from the castle gate to the market;
- the market square has the town hall (arcade ground floor, tall tower) on its west side;
- the parish church stands north of the market, west front on its own square, and Klingengasse runs north to a gate;
- Hafengasse runs east through an inner gate arch (the old wall line) and becomes Rodergasse out to the east gate;
- Schmiedgasse runs south to the Ploenlein fork: one branch passes an inner gate tower, the other runs down to a gate;
- Galgengasse runs north-west to a gate; a few back lanes connect them;
- houses stand on narrow plots (mostly 1-2 bays, gable to the street) in near-continuous rows; patrician houses on the market;
  the land behind the rows stays open as yards; the town wall follows the edge of the hill with towers at the bends.
Only the Gehenna castle kit and city kit FBX are used; neither kit changes.

Run:  python town_plan.py <castle fbx dir> <city fbx dir> <out dir> [hero|street|ploenlein|all|none]"""
import sys, os, json, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town as T
from town import put
import bpy
from shapely.geometry import LineString, Polygon, Point, box
from shapely.affinity import rotate as srot, translate as smove
from shapely.ops import unary_union

RNG = random.Random(1307)

# ------------------------------------------------------------------ plan (metres; market centre at 0,0; north +y)
WALL = [(-64, -36), (-40, -52), (-12, -70), (20, -80), (46, -62), (62, -32), (70, 6), (58, 40), (28, 62), (-12, 68),
        (-46, 56), (-62, 28), (-64, -4)]          # counter-clockwise; the castle closes (-64,-4) -> (-64,-36)
CASTLE = (-80.0, -20.0, 90.0)                     # ward centre and turn: gate faces east onto Herrngasse
MARKET = [(-12, -10), (13, -9), (12, 11), (-11, 10)]
CHURCH_SQ = [(-26, 15), (-10.5, 15), (-10.5, 31), (-26, 31)]
STREETS = {   # name: (points, width, kind)
    'Herrngasse':   ([(-12, -6), (-26, -11), (-44, -16), (-62.2, -19)], 10.0, 'main'),
    'Schmiedgasse': ([(6, -10), (8, -24), (11, -40)], 7.0, 'main'),
    'Ploenlein_A':  ([(11, -40), (4, -52), (-6, -62), (-16, -66)], 5.0, 'main'),
    'Ploenlein_B':  ([(11, -40), (17, -54), (21, -66), (22, -79)], 5.0, 'main'),
    'Hafengasse':   ([(13, 2), (26, 3), (38, 5)], 7.0, 'main'),
    'Rodergasse':   ([(38, 5), (52, 6), (69.8, 6.5)], 6.0, 'main'),
    'Klingengasse': ([(-14, 31), (-15, 46), (-14, 67.8)], 5.0, 'main'),
    'Galgengasse':  ([(-26, 26), (-38, 38), (-52, 50)], 5.0, 'main'),
    'Kirchgasse':   ([(-4, 10), (-6, 15)], 5.0, 'lane'),
    'Burggasse':    ([(-30, -12), (-28, -26), (-30, -40)], 4.0, 'lane'),
    'Judengasse':   ([(26, 3), (30, -14), (28, -30), (17, -50)], 4.0, 'lane'),
    'Wenggasse':    ([(4, 11), (8, 30), (24, 44)], 4.0, 'lane'),
    'Georgengasse': ([(13, 8), (30, 20), (46, 30)], 4.0, 'lane'),
    'Alter_Graben': ([(-6.6, 35.4), (7.9, 35.2), (21.2, 29.5), (31.5, 19.2), (37.2, 5.9), (37.4, -8.6), (32.2, -22.1), (22.3, -32.7), (9.2, -38.9), (-5.3, -39.6), (-19.0, -34.9)], 4.0, 'lane'),
    'Schuttgasse':  ([(-26, -11), (-36, 8), (-40, 22)], 4.0, 'lane'),
    'Buegelgasse':  ([(-29, -30), (-14, -42), (2, -50)], 4.0, 'lane'),
}
GATES = {'Rodergasse': 'end', 'Klingengasse': 'end', 'Ploenlein_A': 'end', 'Ploenlein_B': 'end', 'Galgengasse': 'end'}

TOWN_POLY = Polygon(WALL + [(-64, -36)])
OCC = []          # footprints placed so far


def occ_add(poly):
    OCC.append(poly)


REJ = {'wall': 0, 'street': 0, 'occ': 0, 'ok': 0}


def free(poly, wall=3.5):
    if not TOWN_POLY.buffer(-wall).contains(poly):
        REJ['wall'] += 1
        return False
    if poly.intersects(STREET_U.buffer(-0.15)):
        REJ['street'] += 1
        return False
    for o in OCC:
        if poly.intersects(o.buffer(-0.12)):
            REJ['occ'] += 1
            return False
    REJ['ok'] += 1
    return True


def local_rect(ox, oy, rot, x0, y0, x1, y1):
    r = box(x0, y0, x1, y1)
    return smove(srot(r, rot, origin=(0, 0)), ox, oy)


# ------------------------------------------------------------------ polyline helpers
def along(pts, t):
    """Point and unit direction at arc length t."""
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if acc + L >= t or b == pts[-1]:
            f = (t - acc) / L if L else 0
            u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), u
        acc += L


def plen(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def pave_line(pts, width, z=0.0):
    m = max(1, int(math.ceil(width / 4.0 - 0.15)))
    L = plen(pts)
    t = 2.0
    while t < L + 1.0:
        (px, py), (ux, uy) = along(pts, min(t, L))
        rot = math.degrees(math.atan2(uy, ux))
        for k in range(m):
            off = (k - (m - 1) / 2.0) * 4.0
            put('SM_GehC_Street_Paving_4x4', px - uy * off, py + ux * off, z, rot)
        t += 4.0


def pave_poly(pts, rot=0.0, z=-0.004, kind='SM_GehC_Street_Plaza_Inlay_4x4'):
    P = Polygon(pts)
    minx, miny, maxx, maxy = P.bounds
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    cx, cy = P.centroid.x, P.centroid.y
    for i in range(-12, 13):
        for j in range(-12, 13):
            x, y = cx + 4 * i * c - 4 * j * s, cy + 4 * i * s + 4 * j * c
            if P.buffer(1.2).contains(Point(x, y)):
                put(kind, x, y, z, rot)


# ------------------------------------------------------------------ buildings
def gothic_tower(x, y, z0=0.0, levels=2, spire=True, rot=0.0):
    """4 x 4 m tower of tall gothic walls (8 m a level) with corner piers, needle spire on top."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    W = lambda lx, ly: (x + c * lx - s * ly, y + s * lx + c * ly)
    for L in range(levels):
        z = z0 + 8 * L
        for (lx, ly, r) in ((0, -2, 0), (0, 2, 180), (2, 0, 90), (-2, 0, -90)):
            wx, wy = W(lx, ly); put('SM_GehC_Wall_Gothic_Tall_4m', wx, wy, z, rot + r)
        for ax in (-2, 2):
            for ay in (-2, 2):
                wx, wy = W(ax, ay)
                put('SM_GehC_Corner_Pier_4m', wx, wy, z, rot); put('SM_GehC_Corner_Pier_4m', wx, wy, z + 4, rot)
    zt = z0 + 8 * levels
    for ax in (-2, 2):
        for ay in (-2, 2):
            wx, wy = W(ax, ay); put('SM_GehC_Pinnacle_Small_3m', wx, wy, zt, rot)
    if spire:
        put('SM_GehC_Spire_Needle_4m', x, y, zt, rot)
    occ_add(Point(x, y).buffer(3.2, join_style=2))


def town_hall():
    """Town hall on the market's west side: arcaded ground floor, great windows above, gable roof, tall tower."""
    ox, oy, rot = -12.6, -8.0, 90.0          # local +x runs north along the market, front faces east
    Tf = T.tf(ox, oy, rot)
    def P(name, lx, ly, z, r=0.0):
        x, y = Tf(lx, ly); put(name, x, y, z, rot + r)
    for i, lx in enumerate((2, 6, 10, 14)):
        P('SM_GehI_Arcade_Bay_4m', lx, 0, 0)
        P('SM_Geh_Wall_Window_Great_4m', lx, 0, 5)
        P('SM_Geh_Wall_Window_4m', lx, 8, 0, 180); P('SM_Geh_Wall_Window_Great_4m', lx, 8, 5, 180)
    for ly in (2, 6):
        for z in (0, 5):
            P('SM_Geh_Wall_4m', 0, ly, z, -90); P('SM_Geh_Wall_4m', 16, ly, z, 90)
    for lx in (0, 16):
        for ly in (0, 8):
            P('SM_Geh_Pier_Corner_5m', lx, ly, 0); P('SM_Geh_Pier_Corner_5m', lx, ly, 5)
            P('SM_Geh_Pinnacle_Great_5m', lx, ly, 10)
    for lx in (4, 8, 12):
        P('SM_Geh_Pinnacle_Small_3m', lx, -0.4, 10)
        P('SM_Geh_Gargoyle_Spout_Demon', lx, 0, 9.0)
    P('SM_Geh_Roof_Gable_End_4m', 2, 4, 10, 180); P('SM_Geh_Roof_Gable_4m', 6, 4, 10)
    P('SM_Geh_Roof_Gable_4m', 10, 4, 10); P('SM_Geh_Roof_Gable_End_4m', 14, 4, 10)
    occ_add(local_rect(ox, oy, rot, -1, -1.5, 17, 9.5))
    tx, ty = Tf(18.6, 4.0)
    gothic_tower(tx, ty, 0, levels=3, rot=rot)          # the town hall tower, the tallest in town


def church():
    """Parish church north of the market: west front on its square, nave east, tower at the north-west."""
    T.chapel(-10.5, 24.0, -90)
    occ_add(box(-11.5, 19.0, 2.5, 29.0))
    gothic_tower(-8.0, 31.2, 0, levels=3)


def gate_tower_over(street, frac):
    """Inner gate tower over the street (city kit gate tower, passage along the street)."""
    pts, w, _ = STREETS[street]
    (px, py), (ux, uy) = along(pts, plen(pts) * frac)
    rot = math.degrees(math.atan2(uy, ux)) - 90
    put('SM_GehC_Gate_Tower_6m', px, py, 0, rot); put('SM_GehC_Gate_Tower_Roof_6m', px, py, 12, rot)
    occ_add(Point(px, py).buffer(4.4, join_style=2))


# ------------------------------------------------------------------ town wall
def town_wall():
    pts = WALL
    gate_pts = []
    for name in GATES:
        p, w, _ = STREETS[name]
        gate_pts.append(tuple(p[-1]))
    tops = ['SM_Geh_Roof_Pyramid_8m', 'SM_Geh_Roof_Spire_Square_6m', 'SM_Geh_Roof_Pyramid_8m', 'SM_Geh_Spire_Needle_4m']
    # towers at the bends (not at the two that join the castle, the castle has its own)
    for i, (x, y) in enumerate(pts):
        if i in (0, len(pts) - 1):
            continue
        T.tower(x, y, tops[i % len(tops)])
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        rot = math.degrees(math.atan2(uy, ux))
        mids = []
        if L > 40:                                   # a middle tower on the long stretches
            mids = [L / 2]
            mx, my = a[0] + ux * L / 2, a[1] + uy * L / 2
            T.tower(mx, my, 'SM_Geh_Roof_Pyramid_8m')
        ts = []
        t = 5.7
        while t <= L - 5.7 + 1e-6:
            ts.append(t); t += 4.0
        if ts and ts[-1] < L - 6.2:
            ts.append(L - 5.7)
        for t in ts:
            x, y = a[0] + ux * t, a[1] + uy * t
            near_gate = any(math.dist(g, (x, y)) < 5.0 for g in gate_pts)
            near_mid = any(abs(t - m) < 5.7 for m in mids)
            if not near_gate and not near_mid:
                put('SM_Geh_Wall_4m', x, y, 0, rot); put('SM_Geh_WallWalk_Battlement_4m', x, y, 5, rot)
        for g in gate_pts:                           # a gate where a street meets this stretch
            if LineString([a, b]).distance(Point(g)) < 1.0:
                put('SM_GehC_Gate_Tower_6m', g[0], g[1], 0, rot); put('SM_GehC_Gate_Tower_Roof_6m', g[0], g[1], 12, rot)
                occ_add(Point(g).buffer(4.4, join_style=2))


# ------------------------------------------------------------------ house rows
def rows_along(name, gap_lane=0.3):
    pts, w, kind = STREETS[name]
    hw = w / 2.0
    L = plen(pts)
    for side in (1, -1):
        t = 1.0 + RNG.uniform(0, 2.5)
        while t < L - 4.0:
            placed = False
            for n in sorted({RNG.choice([1, 2, 2, 3, 3]), 2, 1}, reverse=True):
                if t + 4 * n > L:
                    continue
                (ax, ay), _ = along(pts, t)
                (bx, by), _ = along(pts, t + 4 * n)
                cl = math.dist((ax, ay), (bx, by))
                ux, uy = (bx - ax) / cl, (by - ay) / cl
                nlx, nly = -uy, ux
                sb = hw + RNG.uniform(0.25, 1.0)
                if side > 0:
                    ox, oy = ax + nlx * sb, ay + nly * sb
                    rot = math.degrees(math.atan2(uy, ux))
                else:
                    ox, oy = bx - nlx * sb, by - nly * sb
                    rot = math.degrees(math.atan2(-uy, -ux))
                rot += RNG.uniform(-2.0, 2.0)
                fp = local_rect(ox, oy, rot, 0.05, 0.2, 4.0 * n - 0.05, 8.8)
                if free(fp):
                    st = RNG.choice([2, 3, 3, 3, 4]) if kind == 'main' else RNG.choice([2, 2, 3])
                    T.row(ox, oy, rot, n, RNG.randint(0, 99999), storeys=st)
                    occ_add(fp)
                    t += 4.0 * n + (0.1 if RNG.random() < 0.8 else RNG.uniform(1.5, 3.0))
                    placed = True
                    break
            if not placed:
                t += 0.5


def rows_round(poly_pts, storeys=(3, 4), wide=True, step=2.0):
    """Patrician houses facing into a square: walk its edges clockwise so facades face inwards."""
    pts = list(reversed(poly_pts)) if Polygon(poly_pts).exterior.is_ccw else list(poly_pts)
    pts = pts + [pts[0]]
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        t = 0.5
        while t < L - 4.0:
            n = min(RNG.choice([1, 2, 2, 3]), int((L - t) // 4))
            if n < 1:
                break
            rot = math.degrees(math.atan2(uy, ux))           # clockwise walk: the square is on the right = local -y
            ox, oy = a[0] + ux * t - uy * 0.6, a[1] + uy * t + ux * 0.6
            fp = local_rect(ox, oy, rot, 0.0, -0.4, 4.0 * n, 8.8)
            if free(fp):
                T.row(ox, oy, rot, n, RNG.randint(0, 99999), storeys=RNG.choice(storeys))
                occ_add(fp)
                t += 4.0 * n + 0.15
            else:
                t += step


def build():
    global STREET_U
    STREET_U = unary_union([LineString(p).buffer(w / 2.0, cap_style=2) for p, w, _ in STREETS.values()] +
                           [Polygon(MARKET), Polygon(CHURCH_SQ)])
    # castle on the west spur
    T.XF = CASTLE
    T.castle(0, 0, hall=True)
    T.XF = None
    occ_add(Point(CASTLE[0], CASTLE[1]).buffer(24.0, join_style=2))
    town_wall()
    # paving
    for name, (p, w, k) in STREETS.items():
        pave_line(p, w, z=-0.002 * (list(STREETS).index(name) % 3))
    pave_poly(MARKET, rot=3.0)
    pave_poly(CHURCH_SQ, rot=0.0, kind='SM_GehC_Street_Paving_4x4', z=-0.006)
    # civic buildings and landmarks first
    town_hall()
    church()
    gate_tower_over('Hafengasse', 0.9)        # the inner gate arch on the old wall line (Markusturm/Roderbogen)
    gate_tower_over('Ploenlein_B', 0.32)       # the Siebers tower gate beyond the Ploenlein
    # the Ploenlein house: one narrow tall house in the fork, its gable facing north up Schmiedgasse
    T.row(13.0, -37.2, 180.0, 1, 4242, storeys=4)
    occ_add(local_rect(9.0, -46.0, 0.0, 0, -0.4, 4, 8.8))
    # market square furniture: fountain, stalls, lamps
    put('SM_GehC_Fountain_Plaza', 5.5, -4.5, 0, 12)
    for (x, y, r) in ((-4.5, 5.5, 183), (1.0, 6.5, 178), (6.5, 6.0, 186), (-5.5, -5.0, 2), (0.5, -6.0, -3)):
        put('SM_GehC_Market_Stall_Roofed', x, y, 0, r)
    for (x, y) in ((-9.0, 0.0), (10.5, 1.0), (10.0, -7.5), (-9.5, 8.5)):
        put('SM_GehC_Lamp_Post_Iron', x, y, 0, RNG.uniform(0, 360))
    put('SM_GehC_Well_Roofed', -20.0, 22.0, 0, 8)
    for (x, y, r) in ((-24.0, 18.0, 0), (-24.0, 28.5, 180)):
        put('SM_GehC_Bench_Stone', x, y, 0, r)
    # patrician houses round the market and the church square, then rows along every street
    rows_round(MARKET)
    rows_round(CHURCH_SQ, storeys=(2, 3))
    for name in ('Herrngasse', 'Schmiedgasse', 'Hafengasse', 'Rodergasse', 'Klingengasse', 'Galgengasse',
                 'Ploenlein_A', 'Ploenlein_B', 'Kirchgasse', 'Alter_Graben', 'Burggasse', 'Judengasse', 'Wenggasse',
                 'Georgengasse', 'Schuttgasse', 'Buegelgasse'):
        rows_along(name)
    # houses backed against the town wall (Rothenburg's rows inside the ring), facing into the town
    ring = TOWN_POLY.buffer(-(3.6 + 8.8 + 0.6), join_style=2).simplify(1.0)
    rows_round(list(ring.exterior.coords)[:-1], storeys=(2, 3), step=1.0)
    yards()
    # lamps along the main streets
    for name, (p, w, k) in STREETS.items():
        if k != 'main':
            continue
        L = plen(p); t = 5.0; s = 1
        while t < L - 3:
            (x, y), (ux, uy) = along(p, t)
            off = w / 2.0 - 0.7
            put('SM_GehC_Lamp_Post_Iron', x - uy * off * s, y + ux * off * s, 0, math.degrees(math.atan2(uy, ux)) + (90 if s < 0 else -90))
            t += RNG.uniform(11, 16); s = -s


STREET_U = None


def yards():
    """Hedged and fenced yard edges in the open land behind the rows (kept low: the town is not a grid of houses)."""
    built = unary_union(OCC)
    open_land = TOWN_POLY.buffer(-4.0).difference(built.buffer(1.0)).difference(STREET_U.buffer(0.6))
    inner = open_land.buffer(-0.6, join_style=2).simplify(1.5)
    for p in getattr(inner, 'geoms', [inner]):
        if p.is_empty or p.area < 60:
            continue
        ext = list(p.exterior.coords)
        for a, b in zip(ext, ext[1:]):
            L = math.dist(a, b)
            if L < 4.0:
                continue
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            piece = 'SM_GehC_Hedge_Clipped_4m' if RNG.random() < 0.6 else 'SM_GehC_Fence_Picket_4m'
            for k in range(int(L // 4.0)):
                if RNG.random() < 0.18:
                    continue                      # gaps: gates into the yards
                x, y = a[0] + ux * (4.0 * k + 2.0), a[1] + uy * (4.0 * k + 2.0)
                put(piece, x, y, 0, math.degrees(math.atan2(uy, ux)))


def shoot(out, which):
    scn = bpy.context.scene
    q = os.environ.get('QUICK')
    T.setup(scn, 1200 if q else 2400, 750 if q else 1500, 12 if q else 40)
    T.world_dusk(scn)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.08
    T.ground(-0.02, (0.03, 0.028, 0.03), size=900)
    sun = T.light('SUN', (0, 0, 60), 2.9, (1.0, 0.96, 0.92), rot=(50, 0, 25), size=0.03)
    T.light('SUN', (0, 0, 60), 0.5, (0.5, 0.58, 0.9), rot=(65, 0, 200), size=0.2)
    shots = {'hero': ((96, -128, 112), (-8, -4, 0), 30),
             'street': ((-16.0, -9.6, 1.7), (-64, -19.5, 7.0), 26),
             'ploenlein': ((7.6, -20.0, 1.7), (12.0, -48.0, 7.0), 22)}
    if which in ('plan', 'all'):
        c = T.cam((-15, -6, 300), (-15, -5.99, 0), 50)
        c.data.type = 'ORTHO'; c.data.ortho_scale = 182; c.data.clip_end = 1000
        if sun is not None:                     # a higher, brighter sun so the plan reads from above
            sun.data.energy = 4.5; sun.rotation_euler = (math.radians(32), 0, math.radians(25))
        scn.render.resolution_x, scn.render.resolution_y = (1100, 1100) if q else (2200, 2200)
        scn.render.filepath = os.path.join(out, 'gehenna_town_plan.png'); bpy.ops.render.render(write_still=True)
        scn.render.resolution_x, scn.render.resolution_y = (1200, 750) if q else (2400, 1500)
        if sun is not None:
            sun.data.energy = 2.9; sun.rotation_euler = (math.radians(50), 0, math.radians(25))
    for k, (loc, tgt, lens) in shots.items():
        if which in (k, 'all'):
            T.cam(loc, tgt, lens)
            scn.render.filepath = os.path.join(out, 'gehenna_town_%s.png' % k); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    out = a[2]; os.makedirs(out, exist_ok=True)
    T.TOWN = T.load(a[0], a[1])
    build()
    json.dump({'name': 'Gehenna town (plan after Rothenburg ob der Tauber)', 'units': 'Blender metres; ue_* in Unreal cm/yaw',
               'streets': {k: {'points_m': v[0], 'width_m': v[1]} for k, v in STREETS.items()},
               'pieces': T.LAYOUT}, open(os.path.join(out, 'gehenna_town_layout.json'), 'w'), indent=1)
    print('placed', len(T.LAYOUT), 'pieces')
    if len(a) > 3 and a[3] != 'none':
        shoot(out, a[3])
