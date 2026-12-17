"""Stairs and multi-level pieces. All rises are one storey (3.0 m) unless named; floor tops at z = 0 (the bottom landing).
Straight flights climb along +Y. Pivot at the middle of the foot of the flight."""
from lib import *
from shapes import *
from stone import ashlar_field

RISE = H
N16 = 16


def tread(P, x0, x1, y0, y1, ztop, zbot, mat='stone', worn=True):
    """One cut stone step: bevelled, a little worn in the middle of the tread, from zbot (ground or the stone below) to ztop."""
    k = P.r.uniform(0.82, 1.0)
    P.blk(((x0 + x1) / 2, (y0 + y1) / 2, (zbot + ztop) / 2), (x1 - x0, y1 - y0 + 0.01, ztop - zbot - 0.004), mat, bevel=0.02, lump=0.004,
          res=0.22, wonky=0.0015, chips=0.012, shade=(k, k, k))


def parapet_slope(P, x, y0, y1, z0, z1, w=0.34, h=0.3, mat='stone', rise_above=0.95):
    """A sloping stone parapet along a flight: a long coping stone laid along the slope, on a wall running down the flight."""
    a = Vector((x, y0, z0 + rise_above))
    b = Vector((x, y1, z1 + rise_above))
    d = (b - a)
    L_ = d.length
    ax = d / L_
    ay = Vector((1, 0, 0))
    az = ax.cross(ay).normalized()
    ay = az.cross(ax).normalized()
    # wall body: stepped column under the coping (rises with the flight)
    n = 8
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        ya, yb = y0 + (y1 - y0) * t0, y0 + (y1 - y0) * t1
        zt = z0 + (z1 - z0) * t1 + rise_above - h / 2
        k = P.r.uniform(0.82, 1.0)
        P.blk((x, (ya + yb) / 2, (zt - 0.15 + 0.0) / 2 + (z0 * 0)), (w - 0.06, yb - ya + 0.01, max(zt, 0.3)), mat, bevel=0.02, lump=0.004,
              res=0.4, wonky=0.002, chips=0.01, shade=(k, k, k))
    P.blk((a + b) / 2 + Vector((0, 0, 0)), (L_ + 0.02, w, h), mat, basis=(ax, ay, az), bevel=0.05, lump=0.004, res=0.5, wonky=0.002, chips=0.01,
          shade=(0.92, 0.92, 0.92))


def stone_flight(P, x0, x1, y0, ybase_z, n, rise, going, side_parapets=True, base_z=0.0, mat='stone', y_dir=1):
    """n treads rising `rise` each, `going` deep, starting at y0 (going up in +y), x0..x1 wide. Each step is a solid block down to base_z."""
    for i in range(n):
        ya = y0 + i * going
        zt = ybase_z + (i + 1) * rise
        tread(P, x0, x1, ya, ya + going, zt, base_z, mat)
        P.col(x0, ya, base_z, x1, ya + going, zt)
    if side_parapets:
        yend = y0 + n * going
        for s, xx in ((-1, x0 - 0.17), (1, x1 + 0.17)):
            parapet_slope(P, xx, y0, yend, ybase_z, ybase_z + n * rise)


def stair_straight():
    """Straight stone flight, one storey: 16 treads of 18.75 x 25 cm, 2 m between the parapets, exactly one 4 m cell long."""
    P = Piece('SM_CastleI_Stair_Straight_Stone_3m', 21)
    stone_flight(P, -1.0, 1.0, -2.0, 0.0, N16, RISE / N16, 0.25)
    # landing slab at the top, a threshold stone and a plinth at the foot
    P.blk((0, 2.25, RISE - 0.15), (2.7, 0.5, 0.3), 'stone', bevel=0.03, lump=0.004, res=0.4, wonky=0.003, chips=0.01)
    return P


def stair_straight_timber():
    """An open oak stair for solars and keep chambers: two cut stringers, plank treads, turned newels, rail and balusters."""
    P = Piece('SM_CastleI_Stair_Straight_Timber_3m', 22)
    n, going, rise = 16, 0.25, RISE / 16
    for sx in (-1, 1):
        a, b = Vector((sx * 0.62, -2.0, 0.0)), Vector((sx * 0.62, 2.0, RISE))
        d = b - a
        L_ = d.length
        ax = d / L_
        ay = Vector((1, 0, 0))
        az = ax.cross(ay).normalized()
        ay = az.cross(ax).normalized()
        P.blk((a + b) / 2 + Vector((0, 0, -0.1)), (L_ + 0.3, 0.1, 0.36), 'timber', basis=(ax, ay, az), bevel=0.02, lump=0.004, res=0.3, wonky=0.003, chips=0.015)
    for i in range(n):
        ya = -2.0 + i * going
        zt = (i + 1) * rise
        P.blk((0, ya + going / 2 + 0.01, zt - 0.02), (1.3, going + 0.04, 0.045), 'timber', bevel=0.012, lump=0.003, res=0.3, wonky=0.002, chips=0.01)
        P.blk((0, ya + going - 0.01, zt - rise / 2), (1.26, 0.02, rise - 0.045), 'timber', bevel=0.006, lump=0.002, res=0.5)
        P.col(-0.65, ya, zt - 0.06, 0.65, ya + going, zt)
    for sx in (-1, 1):
        x = sx * 0.66
        for yy, zz in ((-2.05, 0.0), (2.05, RISE)):
            P.blk((x, yy, zz + 0.65), (0.13, 0.13, 1.3), 'timber', bevel=0.02, lump=0.003, res=0.3, wonky=0.002)
            P.blk((x, yy, zz + 1.36), (0.17, 0.17, 0.1), 'timber', bevel=0.02, res=0.4)
        a, b = Vector((x, -2.05, 1.05)), Vector((x, 2.05, RISE + 1.05))
        d = b - a
        L_ = d.length
        ax = d / L_
        ay = Vector((1, 0, 0))
        az = ax.cross(ay).normalized()
        ay = az.cross(ax).normalized()
        P.blk((a + b) / 2, (L_, 0.09, 0.08), 'timber', basis=(ax, ay, az), bevel=0.02, lump=0.002, res=0.4, wonky=0.002)
        for k in range(1, 16):
            t = k / 16
            y = -2.05 + 4.1 * t
            z = (t * RISE) + 0.12
            P.blk((x, y, z + 0.5), (0.045, 0.045, 0.85), 'timber', bevel=0.012, lump=0.0, res=0.5)
    return P


def stair_quarter_turn():
    """L stair: 8 treads, a 2 x 2 m landing, 8 more treads turning left. Footprint 4 x 4 m; total rise one storey."""
    P = Piece('SM_CastleI_Stair_QuarterTurn_Stone_3m', 23)
    r = RISE / 17
    # first flight along +y at x = -1 .. 1 ... from y=-2 to y=0 (8 treads of .25), landing y 0..2? keep within 4 x 4:
    # flight A: x in [-2,0], going +y from y=-2 (8 treads)
    for i in range(8):
        ya = -2.0 + i * 0.25
        tread(P, -2.0, 0.0, ya, ya + 0.25, (i + 1) * r, 0.0)
        P.col(-2.0, ya, 0, 0.0, ya + 0.25, (i + 1) * r)
    zl = 9 * r
    # landing: x -2..0, y 0..2 (full block)
    P.blk((-1.0, 1.0, zl / 2), (2.0, 2.0, zl), 'stone', bevel=0.025, lump=0.005, res=0.4, wonky=0.003, chips=0.01)
    P.col(-2.0, 0.0, 0, 0.0, 2.0, zl)
    # flight B: from the landing, turning to +x, y in [0,2]... treads along +x from x=0
    for i in range(8):
        xa = 0.0 + i * 0.25
        tread(P, xa, xa + 0.25, 0.0, 2.0, zl + (i + 1) * r, 0.0)
        P.col(xa, 0.0, 0, xa + 0.25, 2.0, zl + (i + 1) * r)
    # parapets: outer sides
    for (a, b) in (((-2.15, -2.0, 0.0), (-2.15, 0.0, 8 * r)), ((-2.15, 0.0, 9 * r), (-2.15, 2.15, 9 * r)),
                   ((-2.0, 2.15, 9 * r), (2.0, 2.15, 17 * r))):
        a, b = Vector(a), Vector(b)
        a.z += 0.95
        b.z += 0.95
        d = b - a
        L_ = d.length
        ax = d / L_
        ay = Vector((0, 0, 1)).cross(ax)
        if ay.length < 1e-4:
            ay = Vector((1, 0, 0))
        ay.normalize()
        az = ax.cross(ay).normalized()
        P.blk((a + b) / 2 - Vector((0, 0, 0.45)), (L_ + 0.1, 0.34, 0.95), 'stone', basis=(ax, ay, az), bevel=0.03, lump=0.004, res=0.5,
              wonky=0.003, chips=0.01)
        P.blk((a + b) / 2 + Vector((0, 0, 0.05)), (L_ + 0.14, 0.42, 0.12), 'stone', basis=(ax, ay, az), bevel=0.04, lump=0.003, res=0.5)
    return P


def stair_spiral(name='SM_CastleI_Stair_Spiral_Newel_3m', R=2.1, rise=RISE, n=16, turns=1.0, ccw=False):
    """A tower spiral, turning clockwise as you go up (the castle way: the defender's sword arm is free). Treads of cut stone run from a
    carved newel out to R; the outer ends sit in the tower wall. 16 treads of 18.75 cm, one full turn per storey."""
    P = Piece(name, 31)
    dz = rise / n
    da = (2 * math.pi * turns / n) * (1 if ccw else -1)
    r0 = 0.28
    a_start = math.radians(-90.0)
    for i in range(n):
        a0 = a_start + i * da
        a1 = a0 + da * 1.08
        lo, hi = (a0, a1) if da > 0 else (a1, a0)
        zt = (i + 1) * dz
        wedge_step(P, r0 - 0.04, R, lo, hi, zt - 0.24, zt, 'stone', shade=P.r.uniform(0.82, 1.0))
        # rounded nosing at the leading edge
        am = a0
        ax = Vector((math.cos(am), math.sin(am), 0))
        ay = Vector((-math.sin(am), math.cos(am), 0))
        P.blk(((r0 + R) / 2 * math.cos(am), (r0 + R) / 2 * math.sin(am), zt - 0.018), (R - r0, 0.05, 0.04), 'stone', basis=(ax, ay, (0, 0, 1)),
              bevel=0.018, res=0.5, lump=0.002)
    # newel: stacked drum with a rope moulding twisting up it
    prof = [(0.36, 0.0), (0.36, 0.1), (0.27, 0.16), (0.27, rise + 0.9), (0.31, rise + 0.96), (0.31, rise + 1.06), (0.0, rise + 1.06)]
    lathe(P, (0, 0, 0), prof, 'stone', seg=18, wob=0.01, shade=(0.9, 0.9, 0.9))
    tw = 1 if not ccw else -1
    for k in range(70):
        t = k / 69
        a = -tw * 2 * math.pi * 3.2 * t
        pt0 = (0.285 * math.cos(a), 0.285 * math.sin(a), 0.25 + t * (rise + 0.5))
        P.blk(pt0, (0.05, 0.05, 0.07), 'stone', bevel=0.015, res=0.5, lump=0.002, shade=(0.95, 0.95, 0.95))
    P.hulls.append([(0.27 * math.cos(2 * math.pi * k / 10), 0.27 * math.sin(2 * math.pi * k / 10), z) for k in range(10) for z in (0.0, rise + 0.9)])
    return P


def stair_grand():
    """The grand staircase: a 4 m wide central flight rising half a storey to a landing, then two flights doubling back left and right
    up to a gallery landing a full storey up. 8 m wide, 7 m deep (y from -3 to +4). The upper gallery is along y = 4 (back wall)."""
    P = Piece('SM_CastleI_Stair_Grand_Imperial_8x7', 41)
    half = RISE / 2
    r = half / 8
    going = 0.30
    # lower flight: x -2..2, y -3 .. -0.6, 8 treads
    for i in range(8):
        ya = -3.0 + i * going
        zt = (i + 1) * r
        tread(P, -2.0, 2.0, ya, ya + going, zt, 0.0)
        P.col(-2.0, ya, 0, 2.0, ya + going, zt)
    y_land0 = -3.0 + 8 * going                        # -0.6
    # mid landing: full width, y from -0.6 to 1.4
    land_d = 2.0
    P.blk((0, y_land0 + land_d / 2, half / 2), (8.0, land_d, half), 'stone', bevel=0.03, lump=0.005, res=0.5, wonky=0.003, chips=0.01)
    P.col(-4, y_land0, 0, 4, y_land0 + land_d, half)
    # side flights: go up in +y at x in [2,4] and [-4,-2], 8 treads from the landing
    ys = y_land0 + land_d
    for sx in (-1, 1):
        xa, xb = (2.0, 4.0) if sx > 0 else (-4.0, -2.0)
        for i in range(8):
            ya = ys + i * going
            zt = half + (i + 1) * r
            tread(P, xa, xb, ya, ya + going, zt, 0.0)
            P.col(xa, ya, 0, xb, ya + going, zt)
    # upper gallery landing across the back, at z = RISE
    yg = ys + 8 * going
    P.blk((0, yg + 0.6, RISE - 0.2), (8.0, 1.2, 0.4), 'stone', bevel=0.03, lump=0.005, res=0.5, wonky=0.003, chips=0.01)
    P.col(-4, yg, RISE - 0.4, 4, yg + 1.2, RISE)
    # balustrades: along the front of the mid landing, the central flight's two sides, the gallery edge, the stairwell edges
    def balustrade(a, b, z_a, z_b):
        a, b = Vector((a[0], a[1], z_a + 0.5)), Vector((b[0], b[1], z_b + 0.5))
        d = b - a
        L_ = d.length
        ax = d / L_
        ay = Vector((0, 0, 1)).cross(ax)
        if ay.length < 1e-4:
            ay = Vector((1, 0, 0))
        ay.normalize()
        az = ax.cross(ay).normalized()
        P.blk((a + b) / 2 + Vector((0, 0, 0.4)), (L_ + 0.02, 0.3, 0.16), 'stone', basis=(ax, ay, az), bevel=0.05, lump=0.003, res=0.5, wonky=0.002)
        P.blk((a + b) / 2 - Vector((0, 0, 0.45)), (L_ + 0.02, 0.34, 0.14), 'stone', basis=(ax, ay, az), bevel=0.04, lump=0.003, res=0.5, wonky=0.002)
        n = max(3, int(L_ / 0.2))
        for k in range(n):
            t = (k + 0.5) / n
            p = a.lerp(b, t) - Vector((0, 0, 0.02))
            dz = (b.z - a.z)
            # turned baluster: a small lathe (two bulges)
            prof = [(0.045, -0.3), (0.06, -0.24), (0.03, -0.15), (0.05, -0.04), (0.03, 0.06), (0.045, 0.14), (0.045, 0.3)]
            lathe(P, (p.x, p.y, p.z), prof, 'stone', seg=8, shade=(0.93, 0.93, 0.93))
    z_mid = half
    balustrade((-2.0, -3.0), (-2.0, y_land0), 0.0, half)           # central flight sides
    balustrade((2.0, -3.0), (2.0, y_land0), 0.0, half)
    balustrade((-4.0, y_land0 + 0.1), (-2.0, y_land0 + 0.1), half, half)          # landing front, either side
    balustrade((2.0, y_land0 + 0.1), (4.0, y_land0 + 0.1), half, half)
    balustrade((-4.0, y_land0 + 0.1), (-4.0, yg), half, RISE)         # outer sides of the upper flights
    balustrade((4.0, y_land0 + 0.1), (4.0, yg), half, RISE)
    balustrade((-2.0, ys), (-2.0, yg), half, RISE)                    # inner sides of the upper flights
    balustrade((2.0, ys), (2.0, yg), half, RISE)
    balustrade((-2.0, yg), (2.0, yg), RISE, RISE)                     # gallery rail across the well
    return P


def stair_dais():
    """Three broad steps, the throne dais: 6 m wide, 2.4 m deep, 0.6 m high, with a brass-and-marble nosing on each step."""
    P = Piece('SM_CastleI_Dais_Steps_6m', 51)
    for i in range(3):
        y0 = 0.6 * i
        depth = 2.4 - y0
        zt = (i + 1) * 0.2
        P.blk((0, y0 + depth / 2, zt / 2), (6.0, depth, zt - 0.004), 'stone', bevel=0.03, lump=0.003, res=0.5, wonky=0.003, chips=0.01)
        P.blk((0, y0 + 0.02, zt - 0.03), (6.0, 0.06, 0.05), 'trim', bevel=0.015, lump=0.0, res=0.6)
        P.col(-3.0, y0, 0.0, 3.0, 2.4, zt)
    return P
