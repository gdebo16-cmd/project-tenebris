"""Dwarf CASTLE kit, interior: great hall, keep floors, stairs, hearths, furniture (dressed dark stone, heavy carved timber, iron, bronze trim).
python interior.py <outdir> [name filters...]
Grid (same as the orc interior kit): 4 m cell, 3 m storey. Walls run along x, pivot at the middle of the foot, outside face -y, room face +y.
Floor tops are at z = 0 (an upper floor is placed at z = 3); ceilings, trusses and rails are already at their z. Wall-hung pieces have their
back at y = 0 and face +y. Rotate 180 for the far wall. Slots: M_DwarfCastleInt_Stone/Floor/Timber/Metal/Fabric/Fur/Glow/Trim/Pottery."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import lib
from hmap import plait, scroll_panel

bpy.ops.wm.read_factory_settings(use_empty=True)
args = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])]
OUT = args[0] if args else '/tmp/dcint'
ONLY = args[1:] or None
H = 3.0; CELL = 4.0; WT = .9; FACE = .3
lib.FACET = .016


def tn(): return (R.uniform(.75, 1.08),) * 3


def solid(m, bot, top, tint=(1, 1, 1)):
    """Closed prism from a bottom loop and a top loop of the same length (loops counter-clockwise seen from above)."""
    n = len(bot)
    quad(m, top, tint); quad(m, bot[::-1], tint)
    for i in range(n):
        j = (i + 1) % n
        quad(m, [bot[i], bot[j], top[j], top[i]], tint)


def carve_x(m, kind, x0, x1, y, zc, h, sgn, seed=1, scale=.012):
    w = x1 - x0
    hm = plait(w * 100, h * 100, strands=2, seed=seed) if kind == 'plait' else scroll_panel(w * 100, h * 100, seed=seed) if kind == 'scroll' else rune_band(w * 100, h * 100, seed)
    if sgn > 0: relief(m, hm, (x0, y, zc - h / 2), (1, 0, 0), (0, 0, 1), (0, 1, 0), w, h, scale=scale)
    else: relief(m, hm, (x1, y, zc - h / 2), (-1, 0, 0), (0, 0, 1), (0, -1, 0), w, h, scale=scale)


def carve_post(m, x, y, z0, z1, half, kind='plait', width=.2, seed=1):
    zc = (z0 + z1) / 2; L = z1 - z0
    for k, (nx_, ny_) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        n = Vector((nx_, ny_, 0)); across = Vector((-ny_, nx_, 0))
        hm = plait(L * 100, width * 100, strands=2, seed=seed + k) if kind == 'plait' else rune_band(L * 100, width * 100, seed + k)
        origin = Vector((x + nx_ * half, y + ny_ * half, z0)) - across * (width / 2)
        relief(m, hm, origin, (0, 0, 1), across, n, L, width, scale=.01)


# =============================================================== walls
def wall(kind='plain'):
    holes = []; hin = None
    if kind == 'door': holes = [arch_hole(0, 1.75, 1.2, rin=.85)]
    if kind == 'window': holes = [arch_hole(0, 1.95, .8, zlo=.95, rin=.5)]; hin = [arch_hole(0, 2.0, 1.1, zlo=.85, rin=.8)]
    if kind == 'arch': holes = [arch_hole(0, 1.2, 1.9, rin=1.4)]
    if kind == 'half': wall_shell(-2, 2, 0, 1.15, WT, face=FACE, ch=(.3, .4)); \
        [box('stone', (x, 0, 1.2), (.99, WT + .12, .16), bev=.03, tint=tn()) for x in (-1.5, -.5, .5, 1.5)]; return
    wall_shell(-2, 2, 0, H, WT, holes, face=FACE, holes_in=hin, ch=(.3, .42), ln=(.6, 1.0), res=.13)
    if kind == 'door':
        arch(0, 1.75, .85, 1.2, -WT / 2 + FACE / 2, FACE); arch(0, 1.75, .85, 1.2, WT / 2 - FACE / 2, FACE)
        soffit(0, 1.75, .85, -WT / 2 + FACE, WT / 2 - FACE, flat_to=0.0)
        carve_x('stone', 'rune', -.8, .8, WT / 2 + .0, 2.52 + .12, .3, 1, seed=4) if False else None
    if kind == 'arch':
        arch(0, 1.2, 1.4, 1.9, -WT / 2 + FACE / 2, FACE); arch(0, 1.2, 1.4, 1.9, WT / 2 - FACE / 2, FACE)
        soffit(0, 1.2, 1.4, -WT / 2 + FACE, WT / 2 - FACE, flat_to=0.0)
    if kind == 'window':
        arch(0, 1.95, .5, .8, -WT / 2 + FACE / 2, FACE); arch(0, 1.95, .5, .8, WT / 2 - FACE / 2, FACE)
        soffit(0, 1.95, .5, -WT / 2 + FACE, WT / 2 - FACE, flat_to=.95)
        quad('stone', [(-.5, -WT / 2 + FACE, .95), (.5, -WT / 2 + FACE, .95), (.5, WT / 2 - FACE, .95), (-.5, WT / 2 - FACE, .95)][::-1], (.5,) * 3)
        box('stone', (0, WT / 2 - .02, .9), (1.4, .26, .12), bev=.03)
        for xx in (-.5, .5): box('iron', (xx, 0, 1.8), (.03, .03, 1.7), bev=.004)
        box('iron', (0, 0, 1.55), (1.0, .03, .03), bev=.004)


def pillar(kind='stout'):
    """Free-standing carved stone pillar 3 m, 0.7 m square, moulded base and capital; pivot at the foot centre."""
    box('stone', (0, 0, .16), (.95, .95, .32), bev=.05, tint=tn())
    s = .7 if kind == 'stout' else .55
    for k in range(7):
        box('stone', (0, 0, .32 + .36 * k + .18), (s - .01, s - .01, .36 - .012), bev=.025, tint=tn())
    box('stone', (0, 0, H - .32), (.9, .9, .12), bev=.04, tint=tn()); box('stone', (0, 0, H - .13), (1.05, 1.05, .26), bev=.05, tint=tn())
    carve_post('stone', 0, 0, .5, 2.3, s / 2 + .005, 'plait', s * .8, 31)


def arcade():
    """A 4 m bay: stout pillar at x = -2 and a round arch spanning to the next pillar, with spandrel wall above; pivot: pillar centre."""
    pillar()
    arch(2.0, 2.2, 1.2, 1.55, 0, .7) if False else None
    # arch springing from the pillar capitals at z = 2.55
    zs = 2.45
    arch(2.0, zs, 1.35, 1.75, 0.0, .8)
    for sx in (0,):
        pass
    # spandrel fill above the arch up to 3 m is not needed: the next storey wall sits above (floor at z = 3)
    box('stone', (1.0, 0, 3.0 - .02), (2.0, .8, .04), bev=0, tint=(.6,) * 3) if False else None


# =============================================================== floors and ceilings
def floor_flag():
    """4 x 4 m seamless sculpted flagstone floor, top at z = 0: periodic Voronoi, every stone tilted and rounded, deep joints, tool marks."""
    rng = np.random.default_rng(7); g = 6
    pts = np.array([[(i + .15 + .7 * rng.random()) / g, (j + .15 + .7 * rng.random()) / g] for i in range(g) for j in range(g)])
    off = rng.uniform(-.012, 0, len(pts)); tilt = rng.normal(0, .012, (len(pts), 2))
    N = 100; xs = np.arange(N + 1) / N; X, Y = np.meshgrid(xs, xs)
    D = np.full((N + 1, N + 1, len(pts)), 9.0)
    for k, (px, py) in enumerate(pts):
        dx = np.abs(X - px); dx = np.minimum(dx, 1 - dx); dy = np.abs(Y - py); dy = np.minimum(dy, 1 - dy)
        D[:, :, k] = np.sqrt(dx * dx + dy * dy)
    order = np.argsort(D, axis=2)
    d1 = np.take_along_axis(D, order[:, :, :1], 2)[:, :, 0]; d2 = np.take_along_axis(D, order[:, :, 1:2], 2)[:, :, 0]
    cell = order[:, :, 0]; edge = (d2 - d1) * 4.0
    t = np.clip(edge / .05, 0, 1); rd = t * t * (3 - 2 * t)
    nz = np.zeros_like(X)
    for sc_, am in ((6, .006), (19, .003), (47, .0015)):
        ph = rng.uniform(0, 6.28, 4)
        nz += am * (np.sin(X * sc_ * 6.28 + ph[0]) * np.sin(Y * sc_ * 6.28 + ph[1]) + np.sin((X + Y) * sc_ * 4.1 + ph[2]) * .6)
    ddx = X - pts[cell, 0]; ddx -= np.round(ddx); ddy = Y - pts[cell, 1]; ddy -= np.round(ddy)
    top = off[cell] + tilt[cell, 0] * ddx * 4 + tilt[cell, 1] * ddy * 4 + nz
    Z = np.minimum(-.07 * (1 - rd) ** 1.5 + top * rd - .02 * (1 - rd), 0.0)
    Z[-1, :] = Z[0, :]; Z[:, -1] = Z[:, 0]
    box('floor', (0, 0, -.23), (4.0, 4.0, .24), bev=0, tint=(.6,) * 3)
    for j in range(N):
        for i in range(N):
            q = [(-2 + 4 * xs[i], -2 + 4 * xs[j], Z[j, i]), (-2 + 4 * xs[i + 1], -2 + 4 * xs[j], Z[j, i + 1]),
                 (-2 + 4 * xs[i + 1], -2 + 4 * xs[j + 1], Z[j + 1, i + 1]), (-2 + 4 * xs[i], -2 + 4 * xs[j + 1], Z[j + 1, i])]
            k = .55 + .45 * float(rd[j, i]) * (.82 + .18 * ((cell[j, i] * 37) % 7) / 6)
            quad('floor', q[::-1], (k, k, k * .97))


def floor_plank(hole=None, trim=False):
    """4 x 4 m heavy timber floor, top at z = 0: 0.28 m planks, joists underneath, dark gaps. hole = (x0,x1,y0,y1) leaves a stair opening."""
    n = 14; pw = 4.0 / n
    for i in range(n):
        x = -2 + (i + .5) * pw
        segs = [(-2, 2)]
        if hole and hole[0] - .001 <= x <= hole[1] + .001:
            segs = [(-2, hole[2]), (hole[3], 2)]
        for a, b in segs:
            if b - a < .05: continue
            box('floor', (x, (a + b) / 2, -.07), (pw - .012, b - a - .0, .14), bev=.014, warp=.002, tint=(R.uniform(.72, 1.05),) * 3)
    for y in (-1.6, -.5, .6, 1.7):
        yy = y
        if hole and hole[2] - .1 < y < hole[3] + .1: continue
        box('timber', (0, yy, -.32), (4.0, .22, .36), bev=.025, tint=tn())
    if hole:
        box('timber', (hole[0] - .12, (hole[2] + hole[3]) / 2, -.2), (.2, hole[3] - hole[2] + .4, .3), bev=.02)
        box('timber', (hole[1] + .12, (hole[2] + hole[3]) / 2, -.2), (.2, hole[3] - hole[2] + .4, .3), bev=.02)


def ceiling_beams():
    """4 x 4 m timber ceiling at z = 3: two carved main beams across and boards between."""
    for x in (-1.0, 1.0):
        box('timber', (x, 0, H - .22), (.34, 4.0, .44), bev=.03, tint=tn(), cuts=3)
        carve_beam_y('timber', -1.75, 1.75, x - .17, H - .25, -1, .34, 51)
        carve_beam_y('timber', -1.75, 1.75, x + .17, H - .25, 1, .34, 52)
    for i in range(14):
        box('floor', (-2 + (i + .5) * 4 / 14, 0, H + .04), (4 / 14 - .012, 4.0, .09), bev=.01, tint=(R.uniform(.7, 1.0),) * 3)
    for y in (-2, 2):
        box('timber', (0, y, H - .15), (4.0, .22, .3), bev=.025, tint=tn())


def carve_beam_y(m, y0, y1, x, zc, sgn, h, seed):
    L = y1 - y0
    hm = scroll_panel(L * 100, h * 100, seed=seed)
    n = (sgn, 0, 0)
    relief(m, hm, (x, y0, zc - h / 2), (0, 1, 0), (0, 0, 1), n, L, h, scale=.01)


def ceiling_vault():
    """4 x 4 m segmental barrel vault in laid stone (rise 1 m, radius 2.5 m) springing at z = 2.5, apex underside z = 3.5, with a thick stone
    haunch above; for a hall with no floor above. Pivot: cell centre."""
    zs = 2.5; rise = 1.0; Rr = (4.0 + rise * rise) / (2 * rise) * 1.0
    Rr = (2.0 ** 2 + rise ** 2) / (2 * rise); zc = zs + rise - Rr
    a_max = asin(2.0 / Rr); n = 13
    for k in range(10):
        y0 = -2 + k * .4; yc = y0 + .2
        for i in range(n):
            a0 = -a_max + 2 * a_max * i / n; a1 = -a_max + 2 * a_max * (i + 1) / n; am = (a0 + a1) / 2
            rm = Rr + .17
            c = (rm * sin(am), yc, zc + rm * cos(am))
            wd = (a1 - a0) * rm
            stone(c, (wd - .012, .4 - .012 + (.04 if k % 2 else -.0), .34), rot=(0, am, 0), lump=.006, res=.2, round_=.025, tint=tn())
    for sx in (-1, 1):
        box('stone', (sx * 2.15, 0, zs - .15), (.3, 4.0, .6), bev=.04, tint=(.6,) * 3)
    # ribs
    for y in (-2.0, 0.0, 2.0):
        for i in range(n):
            a0 = -a_max + 2 * a_max * i / n; a1 = -a_max + 2 * a_max * (i + 1) / n; am = (a0 + a1) / 2
            rm = Rr - .03
            box('stone', None, ((a1 - a0) * rm - .012, .3, .14), frame((rm * sin(am), y, zc + rm * cos(am)), (cos(am), 0, -sin(am)), (0, 1, 0)), bev=.025, tint=(.85,) * 3)


def atan2z(am):
    # rotation about y so a block's local z follows the ellipse normal (approx circle): normal direction angle
    return pi / 2 - am


def truss(span=8.0):
    """Hammerbeam roof truss for the great hall (span 8 m, wall plates at z = 6, ridge at 9.6); heavy carved timbers with iron bands.
    Pivot: centre of the truss line, placed on the wall tops of a double-height hall; pieces lie in the x-z plane."""
    hs = span / 2; zp = 6.0
    def b(a, c, w=.34, d=.4, bev=.03): beam((a[0], 0, a[1]), (c[0], 0, c[1]), d, w, bev=bev, warp=.004)
    ridge = (0, zp + 3.6)
    b((-hs, zp + .4), (-hs + 1.4, zp + .4), .4, .5)                 # hammer beams
    b((hs, zp + .4), (hs - 1.4, zp + .4), .4, .5)
    b((-hs + 1.4, zp + .4), (-hs + 1.4, zp + 2.0))                   # hammer posts
    b((hs - 1.4, zp + .4), (hs - 1.4, zp + 2.0))
    b((-hs, zp), (-.0, zp + 3.6), .34, .42)                           # rafters
    b((hs, zp), (0, zp + 3.6), .34, .42)
    b((-hs + 1.4, zp + 2.0), (-.9, zp + 2.9), .3, .36); b((hs - 1.4, zp + 2.0), (.9, zp + 2.9), .3, .36)   # arch braces
    b((-hs + 1.4, zp + .4), (-hs + .1, zp - .9), .3, .38); b((hs - 1.4, zp + .4), (hs - .1, zp - .9), .3, .38)  # wall braces
    box('timber', (0, 0, zp + 3.45), (.5, .5, .3), bev=.04)           # king post head
    # carved faces on every main member (plait on rafters and posts, scroll on beams and braces)
    def carve_member(a, c, w, d, seed, kind='plait'):
        a, c = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1])); L = (c - a).length; dv = (c - a) / L
        perp = Vector((-dv.z, 0, dv.x)); span = L * .84; hw = w * .7
        hm = plait(span * 100, hw * 100, strands=2, seed=seed) if kind == 'plait' else scroll_panel(span * 100, hw * 100, seed=seed)
        for sy in (-1, 1):
            o = (a + c) / 2 - dv * span / 2 - perp * hw / 2 + Vector((0, sy * (d / 2), 0))
            relief('timber', hm, o, dv, perp, (0, sy, 0), span, hw, scale=.012)
    carve_member((-hs, zp), (0, zp + 3.6), .42, .34, 81)
    carve_member((hs, zp), (0, zp + 3.6), .42, .34, 82)
    carve_member((-hs + 1.4, zp + 2.0), (-.9, zp + 2.9), .36, .3, 83, 'scroll')
    carve_member((hs - 1.4, zp + 2.0), (.9, zp + 2.9), .36, .3, 84, 'scroll')
    carve_member((-hs + 1.4, zp + .4), (-hs + .1, zp - .9), .38, .3, 85)
    carve_member((hs - 1.4, zp + .4), (hs - .1, zp - .9), .38, .3, 86)
    carve_member((-hs + 1.4, zp + .4), (-hs + 1.4, zp + 2.0), .34, .4, 87, 'scroll')
    carve_member((hs - 1.4, zp + .4), (hs - 1.4, zp + 2.0), .34, .4, 88, 'scroll')
    # carved faces on the hammer beams
    for sx in (-1, 1):
        hm = scroll_panel(140, 34, seed=70 + sx)
        x0 = -hs if sx < 0 else hs - 1.4
        relief('timber', hm, (x0, -.2, zp + .4 - .17), (1, 0, 0), (0, 0, 1), (0, -1, 0), 1.4, .34, scale=.01)
        relief('timber', hm, (x0, .2, zp + .4 - .17), (1, 0, 0), (0, 0, 1), (0, 1, 0), 1.4, .34, scale=.01)
    # pendant drops and iron bands
    for sx in (-1, 1):
        box('timber', (sx * (hs - 1.4), 0, zp - .1), (.34, .34, .5), bev=.05); box('iron', (sx * (hs - 1.4), 0, zp + .35), (.4, .46, .06), bev=.01)
    for sx in (-1, 1):
        box('stone', (sx * hs, 0, zp - .12), (.7, .7, .25), bev=.04)                       # corbel stones the truss rests on


# =============================================================== stairs
def stair_steps(rise, steps, run, width, m='stone', wall=True, y0=0.0):
    tr = run / steps; rh = rise / steps
    for i in range(steps):
        box(m, (tr * (i + .5), y0, rh * (i + 1) / 2), (tr + .008, width, rh * (i + 1)), bev=.022, tint=tn())
        box(m, (tr * (i + .5), y0, rh * (i + 1) - .01), (tr + .014, width + .02, .05), bev=.02, tint=(.95,) * 3)


def stair_straight():
    """Straight stone stair, 3 m rise over 4 m run (16 steps), 1.4 m wide, with a carved timber hand-rail; foot at x = 0, pivot centre of the foot, rises +x."""
    stair_steps(3.0, 16, 4.0, 1.4)
    for sy in (-1, 1):
        box('stone', (2.0, sy * .8, 1.7), (4.0, .22, 3.4), bev=0, tint=(.6,) * 3) if False else None
        beam((0, sy * .76, 1.0), (4.0, sy * .76, 4.0), .08, .08, bev=.012, warp=0)
        for k in range(0, 17, 4):
            box('timber', (k * .25, sy * .76, k * .1875 + .5), (.07, .07, 1.0), bev=.01)
    # stringer faces: carved stone cheeks
    for sy in (-1, 1):
        for i in range(16):
            tr = .25; rh = .1875
            box('stone', (tr * (i + .5), sy * (.7 + .1), (rh * (i + 1)) / 2), (tr + .006, .2, rh * (i + 1) + .01), bev=.02, tint=tn())


def stair_switch():
    """U-turn stair in a 4 x 4 m well: 3 m rise, two flights of 8 steps either side of a central wall plus a stone landing; foot at x = -1.6..., rises along +x then back."""
    # first flight along +x at y = -1.0 from x=-1.9 to x=.3 (8 steps rise 1.5), landing 1.6 wide at z=1.5 x .3..1.9 spanning y -1.9..1.9, second flight back along -x at y=+1.0
    rh = 3.0 / 16; tr = .26
    for i in range(8):
        box('stone', (-1.9 + tr * (i + .5) + .0, -1.05, rh * (i + 1) / 2), (tr + .008, 1.3, rh * (i + 1)), bev=.022, tint=tn())
    for i in range(8):
        box('stone', (1.9 - tr * (i + .5) - .0, 1.05, 1.5 + rh * (i + 1) / 2 + 0), (tr + .008, 1.3, 1.5 + rh * (i + 1)), bev=.022, tint=tn())
    box('stone', (-1.9 + tr * 8 + (3.8 - 2 * tr * 8) / 2 + .0 + .01, 0, 1.5 / 2 + .0), (3.8 - 2 * tr * 8 + .0, 3.7, 1.5), bev=.02, tint=(.65,) * 3) if False else None
    # landing slab at the turn (x from first flight end to the end wall)
    lx0 = -1.9 + tr * 8; lx1 = 1.9
    box('stone', ((lx0 + lx1) / 2, 0, .75 + .0), (lx1 - lx0, 3.7, 1.5), bev=0, tint=(.6,) * 3)
    for i in range(int((lx1 - lx0) / .95) + 1):
        for yy in (-.95, .95):
            box('stone', (lx0 + .48 + i * .95, yy, 1.45), (.94, .93, .1), bev=.02, tint=tn())
    # newel wall between flights
    masonry(-1.9, lx0 + .3, 0, 3.0, 0, .3, (), ch=(.3, .4), ln=(.6, 1), res=.3) if False else None
    for i in range(8):
        pass
    box('stone', (-.9, 0, 1.4), (2.0, .3, 2.8), bev=.03, tint=(.45,) * 3) if False else None
    # rail posts
    for yy in (-1.8, 1.8):
        beam((-1.9, yy, 1.0), (lx0, yy, 1.0 + 1.5), .07, .07, bev=.01, warp=0) if yy < 0 else beam((1.9, yy, 2.5), (lx0, yy, 1.0 + 1.5 + .0), .07, .07, bev=.01, warp=0)


def wedge(m, r0, r1, a0, a1, z0, z1, tint=(1, 1, 1)):
    pb = lambda r, a, z: (r * cos(a), r * sin(a), z)
    bot = [pb(r0, a0, z0), pb(r1, a0, z0), pb(r1, a1, z0), pb(r0, a1, z0)]
    top = [pb(r0, a0, z1), pb(r1, a0, z1), pb(r1, a1, z1), pb(r0, a1, z1)]
    quad(m, top[::-1], tint) if False else None
    quad(m, top, tint); quad(m, bot[::-1], tint)
    quad(m, [bot[0], bot[3], top[3], top[0]], tint); quad(m, [bot[1], top[1], top[2], bot[2]], tint)
    quad(m, [bot[0], bot[1], top[1], top[0]], tint); quad(m, [bot[3], top[3], top[2], bot[3] if False else bot[2]][::-1], tint)
    quad(m, [bot[2], top[2], top[3], bot[3]], tint)


def stair_spiral():
    """Turnpike (spiral) stair for a 4 x 4 stairwell, 3 m rise in one full turn (16 steps, anticlockwise going up), carved newel; pivot: newel centre at the foot."""
    n = 16; rh = 3.0 / n; da = 2 * pi / n
    for i in range(n):
        a0 = i * da - .01; a1 = (i + 1) * da + .01
        z1 = rh * (i + 1)
        wedge('stone', .26, 1.55, a0, a1, z1 - .26, z1, tint=tn())
        wedge('stone', .26, .55, a0, a1, z1 - .62, z1 - .26, tint=(.7,) * 3) if False else None
        # newel drum under each step (a stone with the step), so the column is solid
        wedge('stone', .0 + .001, .34, a0, a1, rh * i - .02 if i else 0.0, z1, tint=(.9,) * 3) if False else None
    lathe('stone', [(.3, 0), (.3, .5), (.26, .5), (.26, 3.2), (.3, 3.2), (.3, 3.3)], seg=16)
    # carved band round the newel
    def wrap_band(z0, h, kind, seed, r=.265):
        wcm = 2 * pi * r * 100
        hm = plait(wcm, h * 100, strands=2, seed=seed) if kind == 'plait' else rune_band(wcm, h * 100, seed)
        nxs, nzs = 110, max(2, int(h / .014))
        pts = [[None] * (nxs + 1) for _ in range(nzs + 1)]
        for jz in range(nzs + 1):
            for ix in range(nxs + 1):
                a = 2 * pi * ix / nxs; dd = hm.sample(wcm * ix / nxs, h * 100 * jz / nzs) * .01
                pts[jz][ix] = ((r + .004 + dd) * cos(a), (r + .004 + dd) * sin(a), z0 + h * jz / nzs)
        for jz in range(nzs):
            for ix in range(nxs):
                k = .6 + .4 * min(1, max(0, (hm.sample(wcm * ix / nxs, h * 100 * jz / nzs) / 1.9)))
                quad('stone', [pts[jz][ix], pts[jz][ix + 1], pts[jz + 1][ix + 1], pts[jz + 1][ix]][::-1], (k, k, k))
    wrap_band(.7, .3, 'plait', 9); wrap_band(1.45, .3, 'rune', 10); wrap_band(2.2, .3, 'plait', 11); wrap_band(2.85, .26, 'rune', 12)
    # a carved rune band across the front (riser) of every step, plus iron-shod nosings
    for ii in range(n):
        a0 = ii * da; a1 = (ii + 1) * da; z1 = rh * (ii + 1)
        hmr = rune_band(26, 12, 40 + ii, depth=1.5)
        am = (a0 + a1) / 2; ro = 1.55
        o = Vector((ro * cos(a0 + .02), ro * sin(a0 + .02), z1 - .22))
        ex = Vector((-sin(a0 + .02), cos(a0 + .02), 0)); relief('stone', hmr, o, ex, (0, 0, 1), (cos(a0), sin(a0), 0), .22 * 1.1 if False else .3, .17, scale=.008) if False else None
    seg = 64
    for k in range(seg):
        a = 2 * pi * k / seg; b = 2 * pi * (k + 1) / seg
        for z in np.arange(1.2, 1.2 + .24, .02):
            pass
    # handrail on the open side following the steps
    for i in range(n):
        a = (i + .5) * da; z = rh * (i + 1)
        box('timber', (1.5 * cos(a), 1.5 * sin(a), z + .5), (.05, .05, 1.0), bev=.008) if i % 2 == 0 else None
        box('iron', (1.5 * cos(a), 1.5 * sin(a), z + 1.0), (.1, .1, .04), bev=.01) if i % 2 == 0 else None


def stair_grand():
    """Grand hall stair: 3 m wide, 3 m rise over 5 m run (16 steps), solid carved side walls 0.6 m thick with a stepped top; foot at x = 0, pivot centre of the foot."""
    stair_steps(3.0, 16, 5.0, 3.0)
    for sy in (-1, 1):
        for i in range(16):
            tr = 5.0 / 16; rh = 3.0 / 16
            box('stone', (tr * (i + .5), sy * 1.8, (rh * (i + 1) + .9) / 2), (tr + .006, .6, rh * (i + 1) + .9), bev=.03, tint=tn())
        # carved rune band on the inner face
        hm = rune_band(500, 40, seed=13 + sy)
        n = (0, -sy, 0)
        relief('stone', hm, (0, sy * 1.5 - 0, .4), (1, 0, .6) if False else (1, 0, 0), (0, 0, 1), n, 4.5, .4, scale=.012) if False else None
        # newel posts topped with iron-bound caps
        for x in (.1, 4.9):
            zt = 3.0 * x / 5.0 + .9
            box('stone', (x, sy * 1.8, zt / 2 + .3), (.7, .7, zt + .6), bev=.04, tint=tn())
            box('iron', (x, sy * 1.8, zt + .65), (.5, .5, .08), bev=.01); box('trim', (x, sy * 1.8, zt + .82), (.26, .26, .22), bev=.05)


def stair_loft():
    """Steep open timber stair (3 m rise over 2.4 m run, 0.9 m wide) with two stringers and rope-wrapped rail."""
    n = 16; rh = 3.0 / n; tr = 2.4 / n
    for i in range(n):
        box('timber', (tr * (i + .5), 0, rh * (i + 1) - .05), (tr + .12, .9, .08), bev=.015, tint=tn())
    for sy in (-1, 1):
        beam((0, sy * .45, .1), (2.4, sy * .45, 3.0 - .1), .08, .26, bev=.015, warp=0)
        beam((0, sy * .5, 1.0), (2.4, sy * .5, 4.0), .06, .06, bev=.01, warp=0)


# =============================================================== hearth and lights
def hearth_great():
    """Great wall hearth, 4 m wide, full 3 m height, 0.8 m deep, back at y = 0 facing +y. Opening 2.2 x 1.5, corbelled hood, carved rune frieze, andirons, logs, embers."""
    wd = 4.0; d = .8
    # breast wall: faced stone with the opening cut out
    h = [rect_hole(-1.1, 1.1, 0.0, 1.55)]
    for z0, z1 in ((0, 1.55),):
        pass
    for sx in (-1, 1):
        masonry(sx * 1.1 if sx > 0 else -2.0, 2.0 if sx > 0 else -1.1, 0, H, d - .15, .3, (), ch=(.28, .4), ln=(.5, .9), res=.22)
    masonry(-1.1, 1.1, 1.55, H, d - .15, .3, (), ch=(.28, .4), ln=(.5, .9), res=.22)
    box('stone', (0, d / 2 - .1, 1.55 + .0), (2.5, d, .3), bev=.04, tint=(.6,) * 3)                 # lintel
    # fire back (dark, sooty) and hearth slab
    box('stone', (0, .08, .78), (2.4, .16, 1.56), bev=.02, tint=(.18,) * 3)
    for sx in (-1, 1): box('stone', (sx * 1.2, d / 2 - .05, .77), (.3, d - .1, 1.54), bev=.03, tint=tn())
    box('stone', (0, d / 2, .05), (2.5, d, .1), bev=.03, tint=(.5,) * 3); box('stone', (0, d + .22, .04), (2.9, .5, .08), bev=.03, tint=(.5,) * 3)
    # hood: corbel steps up to the chimney breast, carved frieze under it
    for k, (zz, pr) in enumerate(((1.7, .0), (1.95, .06), (2.2, .12))):
        box('stone', (0, d - .05 + pr / 2, zz + .12), (3.0 - .2 * (2 - k), d + pr, .25), bev=.035, tint=tn())
    hm = rune_band(250, 28, seed=44)
    relief('stone', hm, (-1.25, d + .09, 1.76), (1, 0, 0), (0, 0, 1), (0, 1, 0), 2.5, .28, scale=.012)
    # fire: andirons, logs, embers
    for sx in (-1, 1):
        box('iron', (sx * .8, .35, .3), (.08, .7, .4), bev=.01)
        for yy in (.1, .6): box('iron', (sx * .8, yy, .12), (.1, .1, .24), bev=.02)
        box('iron', (sx * .8, .35, .52), (.09, .09, .1), bev=.02)
    for i in range(4):
        beam((-.7, .2 + .1 * i, .24 + .12 * (i % 2)), (.7, .25 + .1 * i, .24 + .12 * (i % 2)), .16 + R.uniform(0, .05), .16, bev=.04, warp=.02)
    box('glow', (0, .35, .12), (1.3, .5, .08), bev=.02); box('glow', (0, .3, .3), (.9, .3, .1), bev=.03)
    # tools beside
    for sx in (-1,):
        beam((1.6, .95, .1), (1.45, .95, 1.1), .03, .03, bev=0, warp=0)


def forge():
    """Dwarf forge hearth: waist-high stone forge with a hooded chimney, bellows and an anvil beside it; back at y = 0, 2.4 m wide."""
    box('stone', (0, .5, .5), (2.4, 1.0, 1.0), bev=.05, tint=tn())
    masonry(-1.2, 1.2, 0, 1.0, 1.0 - .08, .16, (), ch=(.25, .35), ln=(.5, .8), res=.25)
    box('stone', (0, .5, 1.02), (2.46, 1.06, .1), bev=.03, tint=(.5,) * 3)
    box('glow', (0, .45, 1.08), (1.0, .55, .04), bev=.01); 
    box('iron', (0, .45, 1.03), (1.2, .7, .04), bev=.01, tint=(.5,) * 3) if False else None
    # hood
    for k in range(5):
        w = 2.2 - k * .34; d = .95 - k * .12
        box('stone', (0, d / 2, 1.9 + k * .22), (w, d, .24), bev=.03, tint=tn())
    box('stone', (0, .3, 3.0), (.7, .6, .5), bev=.03)
    box('iron', (0, .55, 1.62), (2.1, .06, .08), bev=.01)
    # bellows
    for sy in (-1, 1):
        box('timber', (-1.5, .3, .6 + sy * .0), (.1, .6, .75), bev=.02) if False else None
    box('door', (1.5, .35, .65), (.5, .9, .1), bev=.02); box('fabric', (1.5, .35, .85), (.42, .8, .3), bev=.05)
    box('iron', (1.5, .8, .82), (.06, .3, .06), bev=.01)
    # anvil on a log
    lathe('timber', [(.3, 0), (.32, .4), (.3, .75)], seg=14, c=(-1.9, 1.2, 0), wob=.02)
    box('iron', (-1.9, 1.2, .83), (.75, .22, .12), bev=.03); box('iron', (-1.9, 1.2, .93), (.4, .24, .08), bev=.02); box('iron', (-1.9, 1.2, .78), (.25, .2, .12), bev=.02)
    box('iron', (-1.58, 1.2, .9), (.2, .12, .06), bev=.02)
    # quench trough
    box('timber', (-.1, 1.5, .24), (.9, .4, .46), bev=.03); box('glow', (-.1, 1.5, .44), (.8, .3, .02), bev=0, tint=(.1, .2, .3))


def brazier():
    lathe('iron', [(.06, 0), (.07, .5), (.3, .7), (.34, .9), (.3, .9)], seg=14, cap=False)
    lathe('iron', [(.05, 0), (.05, .55)], seg=6)
    for k in range(3):
        a = 2 * pi * k / 3; beam((0, 0, .55), (.38 * cos(a), .38 * sin(a), 0), .05, .05, bev=.01, warp=0)
    box('glow', (0, 0, .87), (.5, .5, .06), bev=.02)
    for k in range(5): box('stone', (R.uniform(-.15, .15), R.uniform(-.15, .15), .9), (.18, .12, .1), bev=.02, tint=(.15,) * 3) if False else None


def sconce():
    """Wall torch bracket in iron, back at y = 0, 1.7 m up."""
    box('iron', (0, .04, 1.7), (.16, .08, .3), bev=.015)
    beam((0, .08, 1.66), (0, .4, 1.8), .05, .05, bev=.01, warp=0)
    lathe('iron', [(.04, 1.72), (.07, 1.8), (.09, 1.95)], seg=10, c=(0, .4, 0), cap=False)
    lathe('timber', [(.05, 1.85), (.05, 2.2)], seg=8, c=(0, .4, 0))
    box('glow', (0, .4, 2.28), (.12, .12, .22), bev=.03)


def chandelier():
    """Iron hoop chandelier, 1.6 m across with 12 candles and chains; pivot at the hanging point, hangs down to z = -1.4."""
    torus('iron', (0, 0, -1.2), .8, .035, seg=28, sseg=6)
    torus('trim', (0, 0, -1.2), .8, .015, seg=28, sseg=4) if False else None
    for k in range(12):
        a = 2 * pi * k / 12
        lathe('trim', [(.045, -1.2), (.04, -1.1), (.05, -1.1)], seg=8, c=(.8 * cos(a), .8 * sin(a), .0), cap=True)
        box('glow', (.8 * cos(a), .8 * sin(a), -1.0), (.045, .045, .07), bev=.01)
        lathe('trim', [(.05, -1.17), (.05, -1.12)], seg=8, c=(.8 * cos(a), .8 * sin(a), 0))
    for k in range(4):
        a = pi / 2 * k
        beam((0, 0, -.1), (.8 * cos(a), .8 * sin(a), -1.2), .02, .02, bev=0, warp=0)
        for z in np.arange(-.15, -1.1, .11): box('iron', (.8 * cos(a) * (-z / 1.2) * .9, .8 * sin(a) * (-z / 1.2) * .9, z), (.04, .04, .07), bev=.01) if False else None
    box('iron', (0, 0, -.1), (.12, .12, .12), bev=.02)
    beam((0, 0, -.05), (0, 0, 0.6), .03, .03, bev=0, warp=0)


# =============================================================== furniture
def table_long():
    """Dwarf feast table 3.6 x 1.0 m, 0.78 m high: two-plank top on carved trestle slabs with a stretcher, iron bands."""
    for k in range(2):
        box('timber', (0, -.25 + .5 * k, .76), (3.6, .5 - .012, .1), bev=.02, warp=.004, tint=tn(), cuts=3)
    for sx in (-1, 1):
        box('timber', (sx * 1.35, 0, .38), (.14, .85, .72), bev=.03, tint=tn())
        box('timber', (sx * 1.35, 0, .05), (.2, 1.0, .1), bev=.03)
        hm = scroll_panel(70, 60, seed=60 + sx)
        relief('timber', hm, (sx * 1.35 + (.07 if sx > 0 else -.07), -.3 if sx > 0 else .3, .1), (0, 1 if sx > 0 else -1, 0), (0, 0, 1), (sx, 0, 0), .6, .6, scale=.01)
    box('timber', (0, 0, .3), (2.8, .1, .12), bev=.02); box('iron', (1.35 * 0 + 0, 0, .3), (.06, .13, .15), bev=.01) if False else None
    for sx in (-1, 1): box('iron', (sx * .5, 0, .72), (.09, 1.02, .03), bev=.006); box('iron', (sx * .5 * -1.6, 0, .72), (.09, 1.02, .03), bev=.006)


def bench():
    box('timber', (0, 0, .46), (3.4, .36, .08), bev=.02, tint=tn(), cuts=3)
    for sx in (-1, 1):
        box('timber', (sx * 1.4, 0, .22), (.1, .34, .44), bev=.02); 
    box('timber', (0, 0, .15), (2.8, .06, .08), bev=.015)


def stool():
    lathe('timber', [(.2, .0), (.17, .1), (.2, .4), (.23, .42), (.23, .5), (.0, .5)], seg=14, wob=.01)
    for k in range(3): pass


def chair():
    box('timber', (0, 0, .46), (.52, .5, .07), bev=.02)
    for sx in (-1, 1):
        for sy in (-1, 1): box('timber', (sx * .22, sy * .2, .22), (.06, .06, .44), bev=.01)
    box('timber', (0, .24, .86), (.52, .06, .8), bev=.02)
    box('fabric', (0, -.0, .51), (.46, .44, .06), bev=.02)


def throne():
    """Dwarf king's seat, carved stone and timber, 1.4 m wide, 2.4 m tall back with a rune frieze; pivot at the seat centre on the floor, faces -y... faces +y like wall pieces (back at y = 0 + .5)."""
    box('stone', (0, .45, .12), (1.7, 1.3, .24), bev=.05, tint=tn()); box('stone', (0, .35, .32), (1.5, 1.1, .16), bev=.04)
    box('timber', (0, .65, .62), (.9, .8, .1), bev=.03); box('fabric', (0, .62, .72), (.82, .7, .1), bev=.06)
    box('stone', (0, 0.0 + .08, 1.35), (1.25, .16, 2.1), bev=.05, tint=tn())
    for sx in (-1, 1):
        box('stone', (sx * .6, .5, .6), (.24, .8, 1.0), bev=.04, tint=tn())
        box('trim', (sx * .6, .85, 1.15), (.28, .2, .2), bev=.05)
        box('stone', (sx * .62, .06, 1.9), (.18, .18, 1.1), bev=.04)
    box('stone', (0, .06, 2.45), (1.55, .22, .24), bev=.06)
    hm = scroll_panel(100, 120, seed=90)
    relief('stone', hm, (-.5, .18, .7), (1, 0, 0), (0, 0, 1), (0, 1, 0), 1.0, 1.2, scale=.014)
    hm2 = rune_band(130, 24, seed=91)
    relief('stone', hm2, (-.65, .18, 2.0), (1, 0, 0), (0, 0, 1), (0, 1, 0), 1.3, .24, scale=.012)


def bed():
    """Dwarf box bed 2.0 x 1.1 m with carved headboard, straw mattress, wool blanket, fur throw; head at +x."""
    box('timber', (0, 0, .28), (2.0, 1.1, .1), bev=.02)
    for sx in (-1, 1):
        for sy in (-1, 1): box('timber', (sx * .95, sy * .5, .12), (.12, .12, .24), bev=.02)
    for sy in (-1, 1): box('timber', (0, sy * .52, .55), (2.0, .08, .55), bev=.02)
    box('timber', (1.0, 0, .75), (.1, 1.12, 1.0), bev=.03); box('timber', (-1.0, 0, .5), (.08, 1.12, .5), bev=.03)
    hm = scroll_panel(100, 70, seed=33)
    relief('timber', hm, (.93, -.5, .45), (0, 1, 0), (0, 0, 1), (-1, 0, 0), 1.0, .7, scale=.008) if False else None
    box('straw' if False else 'fur', (0, 0, .38), (1.9, 1.0, .13), bev=.05, tint=(.8, .7, .5))
    box('fabric', (-.1, 0, .47), (1.6, 1.04, .08), bev=.04, tint=(.8, .35, .3), warp=.01)
    box('fur', (-.55, 0, .53), (.8, 1.06, .04), bev=.02, warp=.01); box('fabric', (.82, 0, .5), (.35, .6, .12), bev=.06, tint=(.9, .85, .8))


def chest():
    box('timber', (0, 0, .25), (1.0, .55, .5), bev=.03, tint=tn())
    box('timber', (0, 0, .56), (1.0, .55, .12), bev=.05, tint=tn())
    for x in (-.35, .35): box('iron', (x, 0, .3), (.08, .58, .62), bev=.008)
    box('trim', (0, -.29, .42), (.12, .03, .14), bev=.01)


def weapon_rack():
    """Wall rack: iron-banded timber rail with four axes and two spears, back at y = 0."""
    box('timber', (0, .06, 1.2), (2.0, .08, .3), bev=.02); box('timber', (0, .06, .5), (2.0, .08, .14), bev=.02)
    for k, x in enumerate((-.7, -.25, .25, .7)):
        beam((x, .16, .35), (x, .16, 1.5), .04, .04, bev=.008, warp=0.006)
        box('iron', (x + .0, .16, 1.42), (.3, .03, .2), bev=.015); box('iron', (x - .1, .16, 1.42), (.08, .03, .3), bev=.01)
    for x in (-1.0, 1.0):
        beam((x, .2, .25), (x, .2, 2.1), .035, .035, bev=.005, warp=.004); box('iron', (x, .2, 2.18), (.06, .02, .26), bev=.01)
    box('iron', (0, .12, 1.2), (2.0, .01, .05), bev=0)


def armor_stand():
    """Plate harness on a wooden stand: breastplate, pauldrons, helm and tassets (stand-in shapes, for dressing a hall)."""
    box('timber', (0, 0, .04), (.7, .7, .08), bev=.02); beam((0, 0, .08), (0, 0, 1.6), .08, .08, bev=.015, warp=0)
    box('iron', (0, 0, 1.25), (.5, .3, .6), bev=.06); box('iron', (0, 0, .85), (.56, .32, .3), bev=.05)
    for sx in (-1, 1):
        ell('iron', (sx * .3, 0, 1.5), (.17, .16, .1), amp=.02); box('iron', (sx * .33, 0, .55), (.2, .2, .4), bev=.04) 
    ell('iron', (0, 0, 1.76), (.13, .16, .17), amp=.01); box('iron', (0, -.1, 1.76), (.18, .03, .03), bev=.005, tint=(.2,) * 3)
    box('trim', (0, -.17, 1.26), (.08, .02, .5), bev=.005)


def anvil_block(): pass


def barrel():
    lathe('timber', [(.0, 0), (.3, 0), (.36, .25), (.4, .45), (.36, .7), (.3, .9), (.0, .9)], seg=18, wob=.006, cap=False)
    lathe('timber', [(.3, .9), (.0, .9)], seg=18)
    for z, r in ((.12, .31), (.34, .39), (.62, .39), (.8, .32)):
        lathe('iron', [(r + .012, z - .03), (r + .015, z + .03)], seg=18, cap=False)


def crates():
    for (x, y, z, s, r) in ((0, 0, 0, .7, .05), (.75, .1, 0, .6, -.1), (.1, .05, .7, .55, .3)):
        box('timber', None, (s, s, s), Matrix.Translation((x, y, z + s / 2)) @ Euler((0, 0, r)).to_matrix().to_4x4(), bev=.02, cuts=2, tint=tn())
        box('iron', None, (s + .02, s + .02, .04), Matrix.Translation((x, y, z + s * .2)) @ Euler((0, 0, r)).to_matrix().to_4x4(), bev=.005)


def banner():
    """Hanging wall banner, back at y = 0: 1.1 x 2.6 m red wool with a bronze rune and gold fringe, iron rod; pivot at the top centre."""
    box('iron', (0, .05, 0), (1.3, .05, .05), bev=.01)
    for sx in (-1, 1): box('trim', (sx * .66, .05, 0), (.1, .1, .1), bev=.03)
    seg = 12
    for i in range(seg):
        z0 = -i * 2.6 / seg; z1 = -(i + 1) * 2.6 / seg
        wob = sin(i * .8) * .015
        quad('fabric', [(-.55, .06 + wob, z0), (.55, .06 + wob, z0), (.55, .06 + sin((i + 1) * .8) * .015, z1), (-.55, .06 + sin((i + 1) * .8) * .015, z1)], (.8, .25, .22))
        quad('fabric', [(-.55, .05 + wob, z0), (-.55, .05 + sin((i + 1) * .8) * .015, z1), (.55, .05 + sin((i + 1) * .8) * .015, z1), (.55, .05 + wob, z0)], (.5, .15, .13))
    for k in range(11): box('trim', (-.5 + k * .1, .06, -2.64), (.04, .02, .14), bev=.003)
    box('trim', (0, .07, -1.3), (.12, .02, .8), bev=.005); box('trim', (0, .07, -1.1), (.5, .02, .1), bev=.005)


def rug():
    """Woven wool rug 2.4 x 1.6 m with a rune border (flat, z = 0.02)."""
    nx, ny = 24, 16
    for i in range(nx):
        for j in range(ny):
            border = i in (0, nx - 1) or j in (0, ny - 1) or i in (2, nx - 3) and 2 <= j <= ny - 3 or j in (2, ny - 3) and 2 <= i <= nx - 3
            c = (.55, .13, .1) if border else ((.12, .1, .14) if (i + j) % 2 else (.2, .15, .1))
            if abs(i - nx / 2 + .5) + abs((j - ny / 2 + .5) * 1.5) < 4: c = (.7, .5, .2)
            box('fabric', (-1.2 + (i + .5) * 2.4 / nx, -.8 + (j + .5) * 1.6 / ny, .015 + R.uniform(0, .004)), (2.4 / nx - .002, 1.6 / ny - .002, .03), bev=.004, tint=c)


def shelf():
    """Wall shelf unit, 2 m wide x 2.2 m tall, back at y = 0: three planks, tankards, jars, books."""
    for z in (.5, 1.15, 1.8):
        box('timber', (0, .18, z), (2.0, .34, .06), bev=.015, tint=tn())
    for sx in (-1, 1): box('timber', (sx * .98, .17, 1.1), (.06, .34, 2.2), bev=.015)
    box('timber', (0, .02, 1.1), (2.0, .04, 2.2), bev=0, tint=(.5,) * 3)
    x = -.85
    while x < .85:
        k = R.choice(('tank', 'jar', 'book'))
        if k == 'tank':
            lathe('trim', [(.06, 0), (.07, .08), (.07, .17), (.065, .17)], seg=10, c=(x, .18, .53), cap=True); x += .2
        elif k == 'jar':
            lathe('pottery', [(.05, 0), (.09, .06), (.09, .16), (.05, .2), (.04, .24)], seg=10, c=(x, .18, .53)); x += .24
        else:
            for _ in range(R.randint(3, 6)):
                bw = R.uniform(.03, .06)
                box('fabric', (x + bw / 2, .18, .56 + .0 + .12), (bw, .2, R.uniform(.2, .28)), bev=.004, tint=(R.uniform(.2, .8), R.uniform(.1, .4), R.uniform(.05, .3))); x += bw + .004
            x += .08
    for z, xs in ((1.18, (-.6, .0, .55)), (1.83, (-.5, .3))):
        for xx in xs: lathe('pottery', [(.1, 0), (.15, .12), (.13, .3), (.08, .38)], seg=12, c=(xx, .18, z))


def tableware():
    """Table clutter on a 1 m patch: platters, tankards, a loaf, bone-handled knives and a jug (z = 0 is the table top)."""
    for x, y in ((-.3, .1), (.3, -.15)):
        lathe('trim', [(.0, 0), (.17, .01), (.19, .04), (.0, .02)], seg=18, c=(x, y, 0))
    ell('straw' if False else 'fur', (-.3, .1, .06), (.1, .07, .045), amp=.04, tint=(.8, .6, .3))
    for x, y in ((.55, .25), (-.55, -.25), (.1, .38)):
        lathe('trim', [(.045, 0), (.05, .06), (.05, .13), (.045, .13)], seg=10, c=(x, y, 0))
    lathe('pottery', [(.06, 0), (.1, .09), (.09, .2), (.05, .26)], seg=12, c=(-.05, -.3, 0))
    box('iron', (.25, -.22, .008), (.22, .02, .01), bev=0); box('door', (.38, -.22, .01), (.1, .025, .02), bev=.004)


# =============================================================== multi-storey bits
def gallery():
    """Mezzanine gallery strip, 4 m long x 2 m deep, floor top at z = 0 (placed at z = 3 against a hall wall), carved corbels underneath,
    balustrade on the open edge (y = 2), back at y = 0."""
    for i in range(8):
        box('floor', (-2 + (i + .5) * .5, 1.0, -.07), (.5 - .012, 2.0, .14), bev=.014, tint=(R.uniform(.72, 1.05),) * 3)
    for x in (-1.5, -.5, .5, 1.5):
        box('timber', (x, 1.0, -.28), (.26, 2.0, .28), bev=.025)
    box('timber', (0, 1.93, -.3), (4.0, .22, .34), bev=.03, tint=tn())
    for x in (-1.75, -.25, 1.25):
        for k in range(5):
            box('stone', (x, .15 + k * .0, -.5 - k * .0), (.001, .001, .001), bev=0) if False else None
    for sx in (-1, 1):
        box('stone', (sx * 1.9, 1.0, -.7), (.35, 1.3, .9), bev=.04, tint=tn())     # corbel stones
    rail(4.0)


def rail(L, y=1.93):
    """Carved balustrade 1.05 m high along x at y."""
    n = int(L / .22)
    for i in range(n + 1):
        x = -L / 2 + i * L / n
        lathe('timber', [(.04, 0), (.05, .15), (.03, .3), (.05, .55), (.035, .85), (.05, .93)], seg=8, c=(x, y, 0))
    for x in (-L / 2, L / 2):
        box('timber', (x, y, .55), (.14, .14, 1.1), bev=.03); box('trim', (x, y, 1.14), (.12, .12, .08), bev=.03)
    box('timber', (0, y, 1.0), (L, .12, .08), bev=.02, tint=tn()); box('timber', (0, y, .1), (L, .1, .06), bev=.02)


def loft_rail(): rail(4.0, y=0.0)


def hall_pillar_tall():
    """Two-storey stone column for the double-height hall, 6 m tall, 0.8 m square with carved bands and corbelled capital."""
    box('stone', (0, 0, .2), (1.0, 1.0, .4), bev=.05, tint=tn())
    for k in range(14): box('stone', (0, 0, .4 + k * .4 + .2), (.8 - .01, .8 - .01, .4 - .012), bev=.03, tint=tn())
    box('stone', (0, 0, 6.0), (1.1, 1.1, .3), bev=.05); 
    for k, (w, zz) in enumerate(((.9, 5.8), (1.0, 5.65))): box('stone', (0, 0, zz - .1), (w, w, .16), bev=.04)
    carve_post('stone', 0, 0, .7, 2.6, .405, 'plait', .6, 35)
    carve_post('stone', 0, 0, 3.4, 5.4, .405, 'rune', .55, 38)


PIECES = [
    ('DCI_Wall_Stone', lambda: wall('plain')), ('DCI_Wall_Door', lambda: wall('door')), ('DCI_Wall_Window', lambda: wall('window')),
    ('DCI_Wall_Arch_Wide', lambda: wall('arch')), ('DCI_Wall_Half', lambda: wall('half')),
    ('DCI_Pillar_Stout', pillar), ('DCI_Hall_Pillar_6m', hall_pillar_tall),
    ('DCI_Floor_Flagstone_4x4', floor_flag), ('DCI_Floor_Plank_4x4', floor_plank),
    ('DCI_Floor_Plank_Stair_4x4', lambda: floor_plank(hole=(-.8, .8, -1.9, 1.9))),
    ('DCI_Gallery_4m', gallery), ('DCI_Rail_4m', loft_rail),
    ('DCI_Ceiling_Beams_4x4', ceiling_beams), ('DCI_Ceiling_Vault_4x4', ceiling_vault), ('DCI_Truss_Hammerbeam_8m', truss),
    ('DCI_Stair_Straight_3m', stair_straight), ('DCI_Stair_Switchback_3m', stair_switch), ('DCI_Stair_Spiral_3m', stair_spiral),
    ('DCI_Stair_Grand_3m', stair_grand), ('DCI_Stair_Loft_Timber', stair_loft),
    ('DCI_Hearth_Great', hearth_great), ('DCI_Forge', forge), ('DCI_Brazier_Iron', brazier), ('DCI_Sconce_Iron', sconce), ('DCI_Chandelier_Iron', chandelier),
    ('DCI_Table_Long', table_long), ('DCI_Bench', bench), ('DCI_Stool', stool), ('DCI_Chair', chair), ('DCI_Throne', throne),
    ('DCI_Bed_Box', bed), ('DCI_Chest', chest), ('DCI_Shelf_Wall', shelf), ('DCI_Weapon_Rack', weapon_rack), ('DCI_Armor_Stand', armor_stand),
    ('DCI_Barrel', barrel), ('DCI_Crates', crates), ('DCI_Banner_Hanging', banner), ('DCI_Rug_Woven', rug), ('DCI_Tableware', tableware),
]

MATS = {
    'stone': mat('M_DwarfCastleInt_Stone', (.19, .19, .185), .85, bump=.9, scale=3.0),
    'floor': mat('M_DwarfCastleInt_Floor', (.13, .09, .06), .75, grain=(1.5, 6, 1.5), bump=.5, scale=4),
    'timber': mat('M_DwarfCastleInt_Timber', (.09, .055, .032), .65, grain=(1.2, 1.2, 1.2), bump=.4, scale=5),
    'iron': mat('M_DwarfCastleInt_Metal', (.03, .03, .035), .45, metal=.85, bump=.2),
    'fabric': mat('M_DwarfCastleInt_Fabric', (.45, .12, .09), .9, bump=.5, scale=40),
    'fur': mat('M_DwarfCastleInt_Fur', (.35, .26, .16), .95, bump=.8, scale=14),
    'glow': mat('M_DwarfCastleInt_Glow', (.9, .4, .1), .4, emit=(1.0, .5, .15)),
    'trim': mat('M_DwarfCastleInt_Trim', (.5, .36, .14), .35, metal=.9, bump=.2),
    'pottery': mat('M_DwarfCastleInt_Pottery', (.2, .09, .05), .6, bump=.3, scale=6),
    'door': mat('M_DwarfCastleInt_Timber', (.09, .055, .032), .65, grain=(6, 6, .25), bump=.3, scale=4),
}

if __name__ == '__main__':
    objs = run(PIECES, MATS, OUT, 'interior', ONLY)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'interior%s.blend' % ('_' + '_'.join(ONLY) if ONLY else '')))
