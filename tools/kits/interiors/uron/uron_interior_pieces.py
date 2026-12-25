"""Uron longhall INTERIOR kit pieces. Reuses the approved v6 exterior code (tools/kits/uron).

Same conventions as the exterior kit: centimetres, grid cell 400, pivot ground centre, material slots
0 Wall, 1 Roof, 2 Timber, 3 Stone, 4 Iron, 5 Paint, 6 Cloth.

Walls: INNER LININGS. The centre line is the wall line (y=0) like the exterior wall pieces; the lining sits
on the +y side (the room is at +y). Rotate 180 for the opposite wall, 90/270 for gable walls. Linings are 12 cm thick
and sit on the inside face of the exterior wall (which is 36 cm thick, so inside face = y 18).
Floors: top at z=0, one cell. Roof truss: one frame across a two-cell (800) span, at x=0.
Roof underside: one 400 cell, same local frame as roof_slope_shingle_400 (eave at y=-200).
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "uron"))
from mathutils import Vector as V, Matrix
from uron_lib import *
import uron_sculpt as SC
import uron_pieces as UP
from uron_pieces import new, _dragon, _surface_z, SLOPE, TH

PIECES = {}
# Extra material markers (not slots of the exterior kit). The exporter turns every marker into the interior slot
# named M_UronInt_<...> (see SLOT_OF in uron_interior_kit.py).
GLOW_, FUR_, FLOOR_, STRAW_, POT_, FOL_ = 20, 21, 22, 23, 24, 25


def piece(name):
    def deco(fn):
        PIECES[name] = fn
        return fn
    return deco


Y0 = 18.0   # inside face of the exterior wall


def _relief_in(s, hm, x_right, y, z0, w, h, mat=TIMB):
    """Carved panel on a +y facing surface, reading left to right as seen from inside the room."""
    SC.relief(s, hm, (x_right, y, z0), (-1, 0, 0), (0, 0, 1), (0, 1, 0), w, h, mat)


def _stone_course_in(s, z0, z1, xa, xb, y0=Y0, th=12.0):
    """One course of rough rubble: every stone has its own width, height, depth and lean, set in a dark recessed bed
    so the gaps read as shadowed mortar. Big bevels, heavy lumps and chipped edges."""
    rr = s.rnd
    x = xa
    while x < xb - 1:
        w = rr.uniform(28, 84)
        if xb - (x + w) < 24:
            w = xb - x
        ztop = z1 - 0.8 + rr.uniform(-4.5, 2.0)
        zbot = z0 + 0.8 + rr.uniform(-1.5, 3.0)
        d = rr.uniform(-2.2, 2.6)
        s.box(x + 1.0, x + w - 1.0, y0 + d, y0 + th + d * 0.5, zbot, ztop, STONE, 4.8, seg=2, chips=1.1, res=70, lump=2.0)
        if rr.random() < 0.45 and ztop < z1 - 3:      # a small chinking stone in the gap above
            cw = rr.uniform(10, 22)
            cx = x + rr.uniform(4, max(5, w - cw - 4))
            s.box(cx, cx + cw, y0 + 1, y0 + th - 3, ztop - 1, z1 - 0.5, STONE, 2.6, seg=2, chips=0.8, res=50, lump=1.4)
        x += w


def _lining(name, opening=None, stone=False):
    s = new(name)
    rr = s.rnd
    xo = opening
    ZF0, ZF1 = 258.0, 294.0
    s.box(-200, 200, Y0 - 2, Y0 + (1 if stone else 2), 0, 300, STONE if stone else WALL, 0, plain=True)     # backing: a dark bed behind the rubble
    if stone:
        hs, zc = [], 6.0
        while zc < 256:
            h_ = rr.uniform(17, 31)
            if 256 - (zc + h_) < 17:
                h_ = 256 - zc
            hs.append((zc, zc + h_)); zc += h_
        for z0, z1 in hs:
            if xo and xo[2] < z1 - 1 and xo[3] > z0 + 1:
                if xo[0] > -199:
                    _stone_course_in(s, z0, z1, -200, xo[0])
                if xo[1] < 199:
                    _stone_course_in(s, z0, z1, xo[1], 200)
            else:
                _stone_course_in(s, z0, z1, -200, 200)
        s.box(-200, 200, Y0, Y0 + 14, 0, 12, TIMB, 2.0, seg=2, chips=0.3, res=110)       # skirting
    else:
        # skirting, dado rail, upright staves (honey wood) between carved posts
        s.box(-200, 200, Y0, Y0 + 12, 0, 22, TIMB, 2.2, seg=2, chips=0.3, res=110)
        s.box(-200, 200, Y0, Y0 + 11, 112, 124, TIMB, 2.2, seg=2, chips=0.3, res=110)
        nst = 22
        w_ = 400 / nst
        for k in range(nst):
            xa, xb = -200 + k * w_ + 0.6, -200 + (k + 1) * w_ - 0.6
            z0, z1 = 22, 258
            if xo and xb > xo[0] - 12 and xa < xo[1] + 12:
                if xo[2] > 40:
                    s.box(xa, xb, Y0 + 1, Y0 + 9, 22, xo[2] - 8, WALL, 1.4, seg=2, chips=0.3, res=90)
                z0 = max(22, xo[3] + 24)
                if z0 >= z1 - 8:
                    continue
            s.box(xa, xb, Y0 + rr.uniform(0, 1), Y0 + 9 + rr.uniform(-1, 1), z0, z1, WALL, 1.5, seg=2, chips=0.4, res=90)
        # painted band under the frieze, studded with iron nails
        s.box(-200, 200, Y0, Y0 + 11, 246, 258, PAINT, 1.2, seg=2, res=110)
        for k in range(40):
            if xo and xo[0] - 20 < -195 + k * 10 < xo[1] + 20 and xo[3] > 240:
                continue
            s.blob((-195 + k * 10, Y0 + 11.3, 252), (1.6, 0.9, 1.6), IRON, sub=1, noise=0)
    # carved frieze (the same scrollwork as the outside) and top beam
    s.box(-200, 200, Y0, Y0 + 9, ZF0 - 2, ZF1 + 2, TIMB, 2.4, seg=2, chips=0.3, res=110, plain=True)
    s.box(-200, 200, Y0 - 1, Y0 + 15, 294, 306, TIMB, 2.4, seg=2, chips=0.3, res=110)
    spans = [(-196, 196)]
    if xo and xo[3] + 28 > ZF0:
        spans = [(a, b) for a, b in ((-196, xo[0] - 20), (xo[1] + 20, 196)) if b - a > 30]
    for a, b in spans:
        hm = SC.scroll_panel(b - a, ZF1 - ZF0, seed=int(a + 900))
        _relief_in(s, hm, b, Y0 + 8, ZF0, b - a, ZF1 - ZF0)
    if xo:
        x0, x1, z0, z1 = xo
        for xe, sg in ((x0, -1), (x1, 1)):
            px = xe + sg * 8
            s.box(px - 9, px + 9, Y0 - 1, Y0 + 17, z0, z1 + 22, TIMB, 2.8, seg=2, chips=0.35, res=100, plain=True)
        s.box(x0 - 18, x1 + 18, Y0 - 1, Y0 + 18, z1, z1 + 24, TIMB, 3.0, seg=2, chips=0.35, res=110, plain=True)
        lw = x1 - x0 + 32
        hm = SC.plait(lw, 20, 3, seed=17)
        _relief_in(s, hm, x1 + 16, Y0 + 18, z1 + 2, lw, 20)
        jh = z1 + 20 - z0 - 4
        hmj = SC.plait(jh, 15, 2, seed=19)
        for xe, sg in ((x0, -1), (x1, 1)):
            px = xe + sg * 8
            SC.relief(s, hmj, (px - 7.5 if sg > 0 else px + 7.5, Y0 + 17, z0 + 2), (0, 0, 1), (-1 if sg > 0 else 1, 0, 0), (0, 1, 0), jh, 15, TIMB)
        if z0 > 40:          # window: deep sill and shutter pegs
            s.box(x0 - 14, x1 + 14, Y0 - 1, Y0 + 24, z0 - 10, z0, TIMB, 2.4, seg=2, chips=0.3)
        for hx in (-1, 1):
            s.blob((hx * (x1 - x0) / 2 * 0.92 + (x0 + x1) / 2, Y0 + 18.5, (z0 + z1) / 2 + 14), (2.2, 1.2, 5), IRON, sub=1, noise=0)
    s.clamp_x(-200, 200)
    return s.finish()


@piece("int_wall_plank_400")
def _():
    return _lining("int_wall_plank_400")


@piece("int_wall_plank_door_400")
def _():
    return _lining("int_wall_plank_door_400", (-75, 75, 0, 250))


@piece("int_wall_plank_window_400")
def _():
    return _lining("int_wall_plank_window_400", (-60, 60, 130, 226))


@piece("int_wall_stone_400")
def _():
    return _lining("int_wall_stone_400", stone=True)


@piece("int_wall_stone_door_400")
def _():
    return _lining("int_wall_stone_door_400", (-75, 75, 0, 250), stone=True)


# ======================= FLOORS (top at z=0) =======================
@piece("int_floor_plank_wide_400")
def _():
    s = new("int_floor_plank_wide_400")
    rr = s.rnd
    for k in range(3):
        s.log((-200, -150 + k * 150, -24), (200, -150 + k * 150, -24), 12, mat=TIMB, seg=8, spacing=100)
    s.box(-200, 200, -200, 200, -16, -10, TIMB, 0, plain=True)
    n = 8
    w = 400 / n
    for i in range(n):
        y0 = -200 + i * w + 0.5
        # one broad plank, in two lengths with a joint over a joist on half of them
        cut = rr.choice([None, -75, 75]) if i % 2 else None
        spans = [(-200, 200)] if cut is None else [(-200, cut - 0.4), (cut + 0.4, 200)]
        for xa, xb in spans:
            s.box(xa, xb, y0, y0 + w - 1.0, -9, rr.uniform(-0.4, 0.2), TIMB, 1.3, seg=2, res=120, chips=0.2)
            for px in (xa + 9, xb - 9):
                if abs(px) < 195:
                    for yy in (y0 + 6, y0 + w - 7):
                        s.blob((px, yy, 0.25), (1.1, 1.1, 0.5), IRON, sub=1, noise=0)
    return s.finish()


@piece("int_floor_flagstone_400")
def _():
    s = new("int_floor_flagstone_400")
    rr = s.rnd
    s.box(-200, 200, -200, 200, -20, -8, STONE, 0, plain=True)
    ys = [-200]
    while ys[-1] < 200:
        ys.append(min(200, ys[-1] + rr.uniform(52, 84)))
    if ys[-1] - ys[-2] < 36:
        ys.pop(-2)
    for r in range(len(ys) - 1):
        xs = [-200]
        while xs[-1] < 200:
            xs.append(min(200, xs[-1] + rr.uniform(50, 95)))
        if xs[-1] - xs[-2] < 34:
            xs.pop(-2)
        for a, b in zip(xs[:-1], xs[1:]):
            s.box(a + 1.8, b - 1.8, ys[r] + 1.8, ys[r + 1] - 1.8, -12, rr.uniform(-1.8, 1.0), STONE, 4.2, seg=2, res=60, chips=0.9, lump=1.8)
    return s.finish()


def _hearth(name, posts):
    """HALF of a long open hearth: this cell holds the near half of the pit along its y=+200 edge. Place one,
    and a second copy turned 180 on the cell across the line (use the _plain one there), and the two halves
    close into one long fire pit 400 long and 112 wide, set in flagstones: rough stone kerb, ash and embers, iron fire
    dogs; the first copy also has two forked posts, a spit bar and a hanging iron cauldron."""
    s = new(name)
    rr = s.rnd
    PY = 144.0            # pit starts here, runs to the cell edge at 200
    s.box(-200, 200, -200, 200, -20, -8, STONE, 0, plain=True)
    # flagstones round the pit
    for (xa, xb, ya, yb) in [(-200, 200, -200, PY - 10), (-200, -178, PY - 10, 200), (178, 200, PY - 10, 200)]:
        y = ya
        while y < yb - 1:
            hy = min(yb, y + rr.uniform(50, 78))
            if yb - hy < 30:
                hy = yb
            x = xa
            while x < xb - 1:
                w = min(xb - x, rr.uniform(55, 100))
                if xb - (x + w) < 34 and xb - x < 130:
                    w = xb - x
                s.box(x + 1.8, x + w - 1.8, y + 1.8, hy - 1.8, -12, rr.uniform(-1.8, 1.0), STONE, 4.0, seg=2, res=60, chips=0.9, lump=1.7)
                x += w
            y = hy
    # kerb of hand-cut blocks round the pit: squared faces, crisp bevels, chipped corners, each turned a few degrees
    def block(cx, cy, w, d, h, yaw):
        ex = V((math.cos(yaw), math.sin(yaw), 0)); ey = V((-math.sin(yaw), math.cos(yaw), 0))
        s.obox((cx, cy, h / 2 - 3), (w, d, h + 6), (ex, ey, V((0, 0, 1))), STONE, 2.4, seg=2, chips=0.7, res=36, lump=0.7)
    x = -182
    while x < 178:
        w = rr.uniform(30, 52)
        block(x + w / 2, PY - 12 + rr.uniform(-1.5, 1.5), w - 1.5, rr.uniform(22, 28), rr.uniform(16, 24), rr.uniform(-0.1, 0.1))
        x += w
    for xx in (-190, 190):
        y = PY + 4
        while y < 196:
            d = rr.uniform(28, 44)
            block(xx + rr.uniform(-1, 1), min(196, y + d / 2), rr.uniform(22, 28), d - 1.5, rr.uniform(16, 24), rr.uniform(-0.08, 0.08))
            y += d
    # ash bed with glowing coals (Paint slot = ember colour) and half-burnt logs
    s.box(-172, 172, PY + 2, 200, -14, -2, STONE, 0, plain=True)
    for i in range(20):
        s.blob((rr.uniform(-150, 150), rr.uniform(PY + 8, 198), rr.uniform(-2, 4)), (rr.uniform(6, 11), rr.uniform(6, 10), rr.uniform(4, 8)), GLOW_, sub=1, noise=0.3)
    for i in range(7):
        x = -140 + i * 46
        s.log((x, PY + rr.uniform(12, 50), 7), (x + 32, PY + rr.uniform(12, 50), 10), 7, 6, mat=TIMB, seg=8, spacing=40, bend=2)
    for fx in (-120, 120):
        s.log((fx, PY + 8, 0), (fx, PY + 8, 26), 2.5, mat=IRON, seg=6, noise=0, spacing=60)
        s.log((fx, PY + 8, 24), (fx, 198, 24), 2.5, mat=IRON, seg=6, noise=0, spacing=60)
    if posts:
        for fx in (-190, 190):
            s.log((fx, 200, -4), (fx, 200, 150), 6.5, 5.5, mat=TIMB, seg=8, spacing=60)
            sg = 1 if fx > 0 else -1
            for dy in (-14, 14):
                s.log((fx, 200, 140), (fx - sg * 12, 200 + dy, 164), 3.5, 2.8, mat=TIMB, seg=6, spacing=40)
        s.log((-190, 200, 150), (190, 200, 150), 3.6, mat=IRON, seg=8, noise=0, spacing=80, chamfer=False)
        s.log((-20, 200, 150), (-20, 200, 112), 1.6, mat=IRON, seg=6, noise=0, spacing=60)
        s.blob((-20, 200, 86), (30, 30, 26), IRON, sub=3, noise=0.04, flat_bottom=62)
        s.log((-20, 200, 112), (-20, 200, 114), 31, 32, mat=IRON, seg=16, noise=0, rough=0, bark=0, chamfer=False)
    s.clamp_x(-200, 200)
    return s.finish()


@piece("int_hearth_half_400")
def _():
    return _hearth("int_hearth_half_400", True)


@piece("int_hearth_half_plain_400")
def _():
    return _hearth("int_hearth_half_plain_400", False)


# ======================= CEILING AND ROOF TRUSS =======================
def _zu(y):
    """Underside of the roof slab at world y over a two-cell span (walls at y=+-400)."""
    return 300.0 + SLOPE * (400.0 - abs(y))


@piece("int_truss_800")
def _():
    """One roof truss across the 800 hall: tie beam, king post, struts, collar beam and curved knee braces,
    knotwork on every face, and two carved dragon heads looking down the hall from the king post."""
    s = new("int_truss_800")
    s.warp_amp = 0.0
    ZT = 330.0
    s.box(-16, 16, -396, 396, ZT - 14, ZT + 14, TIMB, 3.0, seg=2, chips=0.35, res=100, plain=True)
    hm = SC.plait(780, 22, 3, seed=61)
    # plait band on both faces of the tie beam
    for sg in (-1, 1):
        SC.relief(s, hm, (sg * 15.6, -390 * sg, ZT - 11), (0, sg, 0), (0, 0, 1), (sg, 0, 0), 780, 22, TIMB)
    # king post
    ztop = _zu(0) - 6
    s.box(-14, 14, -14, 14, ZT + 12, ztop, TIMB, 3.0, seg=2, chips=0.35, res=100, plain=True)
    hmk = SC.plait(ztop - ZT - 20, 26, 2, seed=63)
    for k in range(4):
        a = k * math.pi / 2
        n = V((math.sin(a), -math.cos(a), 0))
        side = V((math.cos(a), math.sin(a), 0))
        SC.relief(s, hmk, n * 14.4 - side * 13 + V((0, 0, ZT + 24)), (0, 0, 1), side, n, ztop - ZT - 20, 26, TIMB)
    # rafters (principal), struts from king post to tie beam and the collar beam
    for sg in (-1, 1):
        p0 = V((0, sg * 396, _zu(sg * 396) + 6))
        p1 = V((0, 0, _zu(0) + 6))
        d = (p1 - p0).normalized()
        ex = V((1, 0, 0))
        ez = d.cross(ex).normalized()
        L = (p1 - p0).length
        s.obox((p0 + p1) / 2, (30, L, 18), (ex, d, ez), TIMB, 2.8, seg=2, chips=0.35, plain=True)
        # strut
        a = V((0, sg * 150, ZT + 12)); b = V((0, sg * 24, ZT + 190))
        s.log(a, b, 7.5, mat=TIMB, seg=8, spacing=50)
        # curved knee brace (wall to tie beam) as a bent chain
        pts = [V((0, sg * 395, 262)), V((0, sg * 360, 296)), V((0, sg * 322, 322)), V((0, sg * 296, ZT - 12))]
        s.tube(pts, [9, 9, 9, 8], TIMB, 8, 0.03, (True, True))
        # carved collar tip
    ycol = 160.0
    zcol = _zu(ycol) - 38
    s.obox((0, 0, zcol), (26, 2 * ycol - 24, 16), None, TIMB, 2.6, seg=2, chips=0.3, plain=True)
    # dragon heads on the king post, looking out along the hall (+x and -x)
    for sg in (1, -1):
        _dragon(s, (sg * 14, 0, ZT + 14), 0 if sg > 0 else 180, 0.62)
    # painted wedge pegs
    for sg in (-1, 1):
        s.blob((0, sg * 300, ZT + 14.4), (4, 4, 1.4), PAINT, sub=1, noise=0)
    return s.finish()


@piece("int_ceiling_joists_400")
def _():
    """Flat ceiling for a storey with a loft above: carved joists under boards. Hangs from z=300 down."""
    s = new("int_ceiling_joists_400")
    rr = s.rnd
    s.box(-200, 200, -200, 200, 290, 300, WALL, 0, plain=True)
    for i in range(20):
        y0 = -200 + i * 20 + 0.4
        s.box(-200, 200, y0, y0 + 19.2, 290 + rr.uniform(-0.2, 0.2), 297, TIMB, 0.9, res=150, chips=0.15)
    for k in range(4):
        y = -150 + k * 100
        s.box(-200, 200, y - 11, y + 11, 262, 292, TIMB, 3.0, seg=2, chips=0.4, res=100, plain=True)
        hm = SC.plait(398, 20, 2, seed=70 + k)
        SC.relief(s, hm, (-199, y - 11.8, 266), (1, 0, 0), (0, 0, 1), (0, -1, 0), 398, 20, TIMB)
        SC.relief(s, hm, (199, y + 11.8, 266), (-1, 0, 0), (0, 0, 1), (0, 1, 0), 398, 20, TIMB)
    return s.finish()


@piece("int_roof_underside_400")
def _():
    """What you see looking up into the roof: dark boards following the slope, carved rafters, one purlin.
    Same local frame as roof_slope_shingle_400 (eave y=-200, ridge y=+200)."""
    s = new("int_roof_underside_400")
    s.warp_amp = 0.0
    d = V((0, math.cos(TH), math.sin(TH)))
    nrm = V((0, math.sin(TH), -math.cos(TH)))           # points down/into the room
    L = 400.0 / math.cos(TH)
    base = V((0, -200, _surface_z(-200) - 24))
    mid = base + d * L / 2
    nb = 10
    w = 400 / nb
    rr = s.rnd
    for i in range(nb):
        c = mid + nrm * 3 + V((-200 + (i + 0.5) * w, 0, 0))
        s.obox(c, (w - 1.0, L, 5), (V((1, 0, 0)), d, nrm), TIMB, 1.0, seg=1, res=100, chips=0.15, lump=0.5)
    for x in (-150, -50, 50, 150):
        c = mid + nrm * 18 + V((x, 0, 0))
        s.obox(c, (16, L, 18), (V((1, 0, 0)), d, nrm), TIMB, 2.4, seg=2, chips=0.35, plain=True)
        hm = SC.plait(L - 20, 14, 2, seed=int(80 + x + 200))
    # purlin across the middle
    c = mid + nrm * 36
    s.box(-200, 200, c.y - 11, c.y + 11, c.z - 11, c.z + 11, TIMB, 2.8, seg=2, chips=0.35, res=100, plain=True)
    return s.finish()


# ======================= PILLARS =======================
def _pillar(name, dragon):
    s = new(name)
    s.warp_amp = 0.4
    s.box(-34, 34, -34, 34, -14, 38, STONE, 5.0, seg=2, chips=0.6, lump=1.0, res=45)
    s.box(-20, 20, -20, 20, 36, 330, TIMB, 3.4, seg=2, chips=0.45, res=90, plain=True)
    for z in (74, 292):
        s.box(-24, 24, -24, 24, z, z + 12, TIMB, 2.6, seg=2, chips=0.3)
    hm = SC.plait(200, 36, 2, seed=91)
    for k in range(4):
        a = k * math.pi / 2
        n = V((math.sin(a), -math.cos(a), 0))
        side = V((math.cos(a), math.sin(a), 0))
        SC.relief(s, hm, n * 20 - side * 18 + V((0, 0, 90)), (0, 0, 1), side, n, 200, 36, TIMB)
    # painted collar and wedge-shaped capital with plaited faces
    s.box(-26, 26, -26, 26, 234, 246, PAINT, 1.8, seg=2, res=100)
    s.box(-30, 30, -30, 30, 322, 346, TIMB, 3.0, seg=2, chips=0.3, plain=True)
    hmc = SC.plait(54, 20, 2, seed=95)
    for k in range(4):
        a = k * math.pi / 2
        n = V((math.sin(a), -math.cos(a), 0))
        side = V((math.cos(a), math.sin(a), 0))
        SC.relief(s, hmc, n * 30 - side * 27 + V((0, 0, 324)), side, (0, 0, 1), n, 54, 20, TIMB)
    s.box(-36, 36, -36, 36, 346, 360, TIMB, 3.0, seg=2, chips=0.3, plain=True)
    # squash the shaft so the capital top sits just under a truss tie beam (z=316); the stone foot keeps its size
    for v in s.bm.verts:
        if v.co.z > 36:
            v.co.z = 36 + (v.co.z - 36) * 0.87
    if dragon:
        for sg in (-1, 1):
            _dragon(s, (0, sg * 30, 286), 90 if sg > 0 else -90, 0.42)
    return s.finish()


@piece("int_pillar_carved")
def _():
    return _pillar("int_pillar_carved", False)


@piece("int_pillar_dragon")
def _():
    return _pillar("int_pillar_dragon", True)


# ======================= FURNITURE =======================
@piece("int_high_seat")
def _():
    """The lord's high seat (facing -y): carved back panel, two tall posts topped with dragon heads, fur-covered seat."""
    s = new("int_high_seat")
    s.warp_amp = 0.5
    s.box(-60, 60, -40, 40, 0, 12, STONE, 3.0, seg=2, chips=0.5, res=60)          # dais stone
    s.box(-48, 48, -30, 34, 12, 50, TIMB, 2.6, seg=2, chips=0.3, res=80)           # seat box
    s.box(-48, 48, 28, 36, 50, 190, TIMB, 2.6, seg=2, chips=0.3, res=80, plain=True)   # back panel
    hm = SC.scroll_panel(76, 130, seed=101)
    SC.relief(s, hm, (38, 28, 56), (-1, 0, 0), (0, 0, 1), (0, -1, 0), 76, 130, TIMB)
    for sx in (-1, 1):
        s.box(sx * 52 - 8, sx * 52 + 8, -34, 40, 12, 96, TIMB, 3.0, seg=2, chips=0.3, res=80, plain=True)       # arms
        s.box(sx * 52 - 9, sx * 52 + 9, 24, 40, 12, 230, TIMB, 3.2, seg=2, chips=0.35, res=80, plain=True)      # high posts
        hmp = SC.plait(210, 17, 2, seed=105 + sx)
        _dragon(s, (sx * 52, 32, 230), -90, 0.5)
        s.log((sx * 52, -30, 96), (sx * 52, -34, 96), 9, mat=IRON, seg=10, noise=0, rough=0, bark=0, chamfer=False)
    # furs over the seat and back
    _fur(s, V((0, 2, 50)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), 46, 32, 'rect', 4.0, 6.0, 5.0, 301,
         drape=lambda u, v: -max(0.0, -v - 18) * 1.3, lob=0.0, p=4.0)
    _fur(s, V((0, 27, 120)), V((1, 0, 0)), V((0, 0, 1)), V((0, -1, 0)), 44, 62, 'lobed', 3.0, 7.0, 6.0, 302, lob=0.1)
    s.box(-48, 48, -30, -26, 12, 48, PAINT, 1.0, seg=2, res=80)
    return s.finish()


@piece("int_table_trestle_400")
def _():
    s = new("int_table_trestle_400")
    s.warp_amp = 0.4
    s.box(-198, 198, -46, 46, 84, 96, TIMB, 1.8, seg=2, chips=0.25, res=120)
    for k in range(5):
        y = -37 + k * 18.5
        s.box(-198, 198, y - 0.4, y + 0.4, 95.5, 96.2, IRON, 0)  # plank joints read as thin lines
    for sx in (-150, 150):
        s.box(sx - 8, sx + 8, -44, 44, 0, 86, TIMB, 2.4, seg=2, chips=0.3, res=80, plain=True)     # board trestle
        hm = SC.plait(80, 14, 2, seed=int(111 + sx + 400))
        s.box(sx - 14, sx + 14, -50, 50, 0, 8, TIMB, 2.4, seg=2, chips=0.3, res=80)
    s.log((-150, 0, 40), (150, 0, 40), 5.5, mat=TIMB, seg=8, spacing=100)
    for sx in (-60, 60):
        s.blob((sx, 0, 42), (3, 3, 3), PAINT, sub=1, noise=0)
    return s.finish()


@piece("int_bench_hall_400")
def _():
    s = new("int_bench_hall_400")
    s.warp_amp = 0.4
    s.box(-198, 198, -22, 22, 48, 58, TIMB, 1.8, seg=2, chips=0.25, res=120)
    for sx in (-170, 0, 170):
        s.box(sx - 7, sx + 7, -18, 18, 0, 50, TIMB, 2.2, seg=2, chips=0.3, res=70, plain=True)
    # carved end boards with a scalloped lower edge
    for sx in (-190, 190):
        s.box(sx - 4, sx + 4, -20, 20, 14, 52, TIMB, 2.2, seg=2, chips=0.3, res=60, plain=True)
        for k in range(4):
            s.blob((sx, -15 + k * 10, 16), (4.5, 5.2, 5.5), TIMB, sub=1, noise=0.05)
    s.box(-198, 198, -23, -21, 49, 57, PAINT, 0.6, seg=1, res=120)
    return s.finish()


# ======================= WALL DRESSING AND CLUTTER (made to hang on the lining: back at y=0, faces +y) =======================
def _shield(s, cx, cz, y, r, paint_k):
    """A round linden shield with a painted face, iron boss and rim. Faces +y."""
    s.log((cx, y, cz), (cx, y + 3.5, cz), r, mat=WALL, seg=24, noise=0, rough=0.0, bark=0, chamfer=False)
    s.log((cx, y + 3.5, cz), (cx, y + 4.4, cz), r * 0.96, mat=PAINT if paint_k % 2 == 0 else TIMB, seg=24, noise=0, rough=0, bark=0, chamfer=False)
    for k in range(8):
        a0 = k * math.pi / 4
        if (k + paint_k) % 2 == 0:
            ps = [(cx + math.cos(a0 + t * math.pi / 4) * r * 0.9, cz + math.sin(a0 + t * math.pi / 4) * r * 0.9) for t in (0, 1)]
            c0 = V((cx, y + 4.6, cz))
            vs = [s.bm.verts.new(c0)] + [s.bm.verts.new((px, y + 4.6, pz)) for px, pz in ps]
            s._face(vs[::-1], WALL)
    s.log((cx, y + 4.2, cz), (cx, y + 8.5, cz), r * 0.2, r * 0.17, mat=IRON, seg=14, noise=0, rough=0, bark=0, chamfer=False)
    s.blob((cx, y + 9.0, cz), (r * 0.12, 1.4, r * 0.12), IRON, sub=1, noise=0)
    ring = [(cx + math.cos(i / 24 * 2 * math.pi) * r, y + 1.8, cz + math.sin(i / 24 * 2 * math.pi) * r) for i in range(25)]
    s.tube(ring, [1.5] * 25, IRON, 5, 0, (False, False))


@piece("int_shield_row_400")
def _():
    s = new("int_shield_row_400")
    s.warp_amp = 0.0
    s.box(-198, 198, 20, 28, 196, 206, TIMB, 1.8, seg=2, chips=0.3, res=110)
    for k in range(6):
        _shield(s, -165 + k * 66, 160, 24, 30, k)
    return s.finish()


@piece("int_shield_single_80")
def _():
    s = new("int_shield_single_80")
    s.warp_amp = 0.0
    _shield(s, 0, 40, 4, 38, 1)
    return s.finish()


@piece("int_tapestry_200")
def _():
    """A woven wall hanging on a carved pole: striped field, painted border, fringe."""
    s = new("int_tapestry_200")
    s.warp_amp = 0.0
    s.log((-108, 22, 270), (108, 22, 270), 4.4, mat=TIMB, seg=10, noise=0, spacing=60)
    for sx in (-108, 108):
        s.blob((sx, 22, 270), (6.5, 6.5, 6.5), TIMB, sub=1, noise=0.05)
    s.box(-94, 94, 22.5, 24.5, 70, 268, CLOTH, 1.0, seg=2, res=24, lump=0.8, wonky=0.0)
    for k, x in enumerate(range(-88, 90, 22)):
        if k % 2 == 0:
            s.box(x, x + 11, 24.4, 25.3, 90, 248, PAINT, 0.3, res=24)
    s.box(-94, 94, 24.4, 25.4, 244, 262, PAINT, 0.5, res=24)
    s.box(-94, 94, 24.4, 25.4, 74, 88, PAINT, 0.5, res=24)
    for k in range(34):
        x = -92 + k * 5.6
        s.log((x, 24, 72), (x, 24, 58), 0.9, 0.5, mat=CLOTH, seg=4, noise=0, rough=0, bark=0, spacing=50, chamfer=False)
    return s.finish()


@piece("int_weapon_rack_wall_200")
def _():
    s = new("int_weapon_rack_wall_200")
    s.warp_amp = 0.0
    s.box(-96, 96, 20, 28, 150, 160, TIMB, 1.8, seg=2, chips=0.3, res=100)
    s.box(-96, 96, 20, 28, 60, 70, TIMB, 1.8, seg=2, chips=0.3, res=100)
    for k, x in enumerate((-70, -22, 26, 74)):
        s.log((x, 32, 20), (x + (3 if k % 2 else -3), 32, 230), 2.4, mat=TIMB, seg=8, noise=0.02, spacing=70)
        s.blob((x + (3 if k % 2 else -3), 32, 244), (2.6, 1.4, 10), IRON, sub=1, noise=0)       # spear head
    for x in (-46, 52):          # axes laid across the rack
        s.log((x, 36, 90), (x + 6, 36, 160), 2.6, mat=TIMB, seg=8, noise=0.02, spacing=50)
        s.blob((x + 7, 36, 158), (11, 1.4, 12), IRON, sub=2, noise=0.04)
    return s.finish()


@piece("int_horn_shelf_200")
def _():
    s = new("int_horn_shelf_200")
    s.warp_amp = 0.0
    s.box(-96, 96, 20, 44, 150, 160, TIMB, 2.0, seg=2, chips=0.3, res=100)
    for sx in (-80, 80):
        s.box(sx - 4, sx + 4, 20, 40, 130, 150, TIMB, 1.8, res=60, plain=True)
    rr = s.rnd
    for k in range(5):
        x = -70 + k * 34
        pts = [V((x, 32, 168)), V((x + 4, 32, 180)), V((x + 6, 31, 190)), V((x + 4, 30, 198))]
        s.tube([V((x - 6, 33, 162)), V((x - 4, 33, 176)), V((x + 0, 33, 190)), V((x + 6, 33, 198))], [2.0, 3.6, 4.2, 4.6], WALL, 8, 0.0, (True, True))
        s.log((x - 6, 33, 163), (x - 6, 33, 165.5), 3.0, 3.1, mat=IRON, seg=10, noise=0, rough=0, bark=0, chamfer=False)
    s.log((60, 32, 160), (60, 32, 176), 8, 9, mat=IRON, seg=12, noise=0, rough=0, bark=0, chamfer=False)
    return s.finish()


@piece("int_chandelier_iron")
def _():
    """Hanging iron wheel with candle spikes and wax candles, on a chain (hang from a truss; origin = ring centre)."""
    s = new("int_chandelier_iron")
    s.warp_amp = 0.0
    ring = [(math.cos(i / 32 * 2 * math.pi) * 42, math.sin(i / 32 * 2 * math.pi) * 42, 0) for i in range(33)]
    s.tube(ring, [2.6] * 33, IRON, 8, 0, (False, False))
    for k in range(8):
        a = k * math.pi / 4
        x, y = math.cos(a) * 42, math.sin(a) * 42
        s.log((x, y, 2), (x, y, 8), 1.4, mat=IRON, seg=6, noise=0, rough=0, bark=0, chamfer=False)
        s.log((x, y, 8), (x, y, 26), 3.0, 2.8, mat=CLOTH, seg=8, noise=0.03, rough=0, bark=0, chamfer=False)
        s.blob((x, y, 27.5), (1.6, 1.6, 2.6), PAINT, sub=1, noise=0)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        s.log((math.cos(a) * 42, math.sin(a) * 42, 0), (0, 0, 70), 1.3, mat=IRON, seg=6, noise=0, spacing=60)
    s.log((0, 0, 70), (0, 0, 200), 1.6, mat=IRON, seg=6, noise=0, spacing=14, chamfer=False)
    s.blob((0, 0, 72), (6, 6, 5), IRON, sub=2, noise=0)
    return s.finish()


@piece("int_loft_rail_400")
def _():
    """Balustrade round a loft edge: carved newel posts and turned balusters. Stand on a loft floor at z=300."""
    s = new("int_loft_rail_400")
    s.warp_amp = 0.0
    for sx in (-190, 190):
        s.box(sx - 8, sx + 8, -8, 8, 296, 400, TIMB, 2.4, seg=2, chips=0.3, res=70, plain=True)
        s.blob((sx, 0, 404), (10, 10, 12), TIMB, sub=2, noise=0.05)
    s.box(-198, 198, -6, 6, 380, 392, TIMB, 2.0, seg=2, chips=0.3, res=110)
    s.box(-198, 198, -5, 5, 302, 312, TIMB, 2.0, seg=2, chips=0.3, res=110)
    for k in range(13):
        x = -165 + k * 27.5
        s.tube([V((x, 0, 311)), V((x, 0, 330)), V((x, 0, 346)), V((x, 0, 362)), V((x, 0, 381))], [3.0, 4.6, 3.2, 4.6, 3.0], TIMB, 8, 0.03, (True, True))
    return s.finish()


# ======================= FUR, STRAW, POTTERY (new in this pass) =======================
import random as _random
from mathutils import noise as _mn


def _spike(s, b, d, L, w, mat, droop=0.2, bend=None):
    """One closed, tapered, slightly bent hair/straw blade: base triangle, middle triangle, tip. Few polygons, real silhouette."""
    d = V(d).normalized()
    a1 = d.cross(V((0, 0, 1)))
    if a1.length < 0.1:
        a1 = d.cross(V((1, 0, 0)))
    a1.normalize()
    a2 = d.cross(a1).normalized()
    mid = V(b) + d * L * 0.5 + (V(bend) if bend else V((0, 0, 0)))
    tip = V(b) + d * L + V((0, 0, -L * droop)) + (V(bend) * 2.0 if bend else V((0, 0, 0)))
    ring0, ring1 = [], []
    for k in range(3):
        ang = 2 * math.pi * k / 3
        o = a1 * math.cos(ang) + a2 * math.sin(ang)
        ring0.append(s.bm.verts.new(V(b) + o * w))
        ring1.append(s.bm.verts.new(mid + o * w * 0.6))
    tv = s.bm.verts.new(tip)
    s._face(ring0[::-1], mat)
    for k in range(3):
        k1 = (k + 1) % 3
        s._face([ring0[k], ring0[k1], ring1[k1], ring1[k]], mat)
        s._face([ring1[k], ring1[k1], tv], mat)


def _fur(s, org, eu, ev, en, hu, hv, shape, thick, tuft, dens, seed, drape=None, mat=None, lob=0.0, p=2.0):
    """A sculpted pelt: a lumpy skin laid on the surface (origin org, axes eu/ev, up en) with thousands of real curved
    hair tufts standing on it, longer and flatter at the rim so the edge is soft instead of a flat cutout."""
    mat = FUR_ if mat is None else mat
    rr = _random.Random(seed)
    org, eu, ev, en = V(org), V(eu), V(ev), V(en)

    def R(a):
        pp = 2.0 if shape == 'oval' else p
        base = (abs(math.cos(a) / hu) ** pp + abs(math.sin(a) / hv) ** pp) ** (-1.0 / pp)
        lobe = 1 + lob * math.cos(4 * a - math.pi) if shape == 'lobed' else 1.0
        return base * lobe * (1 + 0.06 * _mn.noise(V((math.cos(a) * 1.7, math.sin(a) * 1.7, seed * 0.13))))

    def H(r, u, v):
        h = thick * max(0.0, 1 - r ** 4) ** 0.5 * (0.8 + 0.4 * _mn.noise(V((u * 0.05, v * 0.05, seed))))
        return h + (drape(u, v) if drape else 0.0)

    def P(u, v, r):
        return org + eu * u + ev * v + en * H(r, u, v)
    rings, na = 14, 56
    cen = s.bm.verts.new(P(0, 0, 0))
    grid = []
    for k in range(1, rings + 1):
        r = k / rings
        row = []
        for j in range(na):
            a = 2 * math.pi * j / na
            ra = R(a)
            u, v = math.cos(a) * ra * r, math.sin(a) * ra * r
            row.append(s.bm.verts.new(P(u, v, r)))
        grid.append(row)
    faces = []
    for j in range(na):
        faces.append(s._face([cen, grid[0][j], grid[0][(j + 1) % na]], mat, smooth=True))
    for k in range(rings - 1):
        for j in range(na):
            j1 = (j + 1) % na
            faces.append(s._face([grid[k][j], grid[k + 1][j], grid[k + 1][j1], grid[k][j1]], mat, smooth=True))
    for f in faces:
        if f is None:
            continue
        f.normal_update()
        if f.normal.dot(en) < 0:
            f.normal_flip()
        s.keep.append(f)
    area = math.pi * hu * hv
    n = int(area / dens)
    per = 2 * math.pi * (hu + hv) / 2
    nrim = int(per / 2.2)
    for i in range(n + nrim):
        rim = i >= n
        r = (0.93 + 0.07 * rr.random()) if rim else math.sqrt(rr.random()) * 0.96
        a = rr.uniform(0, 2 * math.pi)
        ra = R(a)
        u, v = math.cos(a) * ra * r, math.sin(a) * ra * r
        B = P(u, v, r)
        rd = eu * math.cos(a) + ev * math.sin(a)
        tg = -eu * math.sin(a) + ev * math.cos(a)
        edge = max(0.0, r - 0.7) / 0.3
        d = rd * (0.25 + 0.7 * edge) + tg * rr.uniform(-0.45, 0.45) + en * (1.0 - 0.75 * edge) + V((rr.uniform(-.3, .3), rr.uniform(-.3, .3), 0))
        L = tuft * rr.uniform(0.7, 1.3) * (1 + 0.45 * edge)
        _spike(s, B, d, L, 0.75 if rim else 0.9, mat, droop=0.12 + 0.3 * edge)


@piece("int_rug_fur_bear_240")
def _():
    """A bear pelt rug: four leg lobes, thick pile, sculpted head with ears and snout, iron claws."""
    s = new("int_rug_fur_bear_240")
    s.warp_amp = 0.0
    _fur(s, V((0, 0, 0.6)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), 118, 82, 'lobed', 4.5, 7.5, 2.6, 11, lob=0.2)
    hd = V((124, 0, 7))
    s.blob(hd, (22, 18, 11), FUR_, sub=2, noise=0.08, flat_bottom=1)
    s.blob(hd + V((19, 0, -2)), (13, 9, 6.5), FUR_, sub=2, noise=0.08, flat_bottom=1)
    s.blob(hd + V((31, 0, 1.5)), (3.6, 3.0, 2.6), IRON, sub=1, noise=0)
    for sy in (-1, 1):
        s.blob(hd + V((-12, sy * 16, 6)), (6, 5, 5), FUR_, sub=1, noise=0.1)
        s.blob(hd + V((8, sy * 9, 7)), (2, 2, 2), IRON, sub=1, noise=0)
    for sy in (-1, 1):
        for sx in (-1, 1):
            c = V((sx * 78, sy * 66, 2.5)) if True else None
    for ang in (45, 135, 225, 315):
        a = math.radians(ang)
        c = V((math.cos(a) * 112, math.sin(a) * 78, 2))
        for k in (-1, 0, 1):
            tgt = V((math.cos(a) * (122), math.sin(a) * 86 + k * 6, 1))
            s.log(c + V((0, k * 6, 0)), tgt, 1.6, 0.4, mat=IRON, seg=5, noise=0, rough=0, bark=0, chamfer=False, spacing=40)
    return s.finish()


@piece("int_rug_fur_sheep_150")
def _():
    s = new("int_rug_fur_sheep_150")
    s.warp_amp = 0.0
    _fur(s, V((0, 0, 0.5)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), 72, 58, 'lobed', 3.0, 6.0, 2.0, 21, lob=0.1)
    return s.finish()


@piece("int_bed_furs_220")
def _():
    """A carved bed: dragon-post headboard, rails and slats, a straw tick with straws poking out, a linen sheet, a wolf pelt
    blanket draped over the sides (real hair tufts) and a rolled bearskin at the foot. Head at -x."""
    s = new("int_bed_furs_220")
    s.warp_amp = 0.0
    for sx, h in ((-108, 120), (108, 62)):
        for sy in (-50, 50):
            s.box(sx - 7, sx + 7, sy - 7, sy + 7, 0, h, TIMB, 2.6, seg=2, chips=0.35, res=70, plain=True)
    s.box(-112, -102, -52, 52, 40, 112, TIMB, 2.6, seg=2, chips=0.3, res=80, plain=True)
    hm = SC.scroll_panel(96, 66, seed=121)
    SC.relief(s, hm, (-100.8, 48, 46), (0, -1, 0), (0, 0, 1), (1, 0, 0), 96, 66, TIMB)
    for sy in (-50, 50):
        _dragon(s, (-108, sy, 120), 0 if False else 180, 0.34)
    s.box(-108, 108, -52, -46, 30, 44, TIMB, 2.4, seg=2, chips=0.3, res=90)
    s.box(-108, 108, 46, 52, 30, 44, TIMB, 2.4, seg=2, chips=0.3, res=90)
    s.box(108 - 5, 108 + 5, -52, 52, 30, 58, TIMB, 2.4, seg=2, chips=0.3, res=80)
    for k in range(11):
        s.box(-104 + k * 20, -104 + k * 20 + 14, -48, 48, 38, 42, TIMB, 1.2, res=80)
    # straw tick
    s.box(-104, 104, -46, 46, 42, 52, STRAW_, 3.0, seg=2, chips=0.1, res=22, lump=2.2)
    rr = s.rnd
    for i in range(1100):
        u, v = rr.uniform(-104, 104), rr.uniform(-46, 46)
        ang = rr.uniform(0, 2 * math.pi)
        _spike(s, V((u, v, 51 + rr.uniform(-1, 1))), V((math.cos(ang), math.sin(ang), rr.uniform(0.1, 0.6))), rr.uniform(9, 20), 0.3, STRAW_, droop=0.2)
    for i in range(160):
        e = rr.choice((-1, 1))
        ang = math.pi / 2 * e + rr.uniform(-0.5, 0.5)
        _spike(s, V((rr.uniform(-100, 100), e * 46, 48)), V((rr.uniform(-.3, .3), e, -0.2)), rr.uniform(10, 22), 0.3, STRAW_, droop=0.6)
    # linen sheet and pillow
    s.box(-98, 40, -42, 42, 52.2, 55, CLOTH, 1.2, seg=2, res=14, lump=0.9, wonky=0.0)
    s.blob((-82, 0, 60), (22, 30, 8), CLOTH, sub=3, noise=0.12, flat_bottom=54)
    # wolf pelt blanket over the lower body, hanging down both sides
    _fur(s, V((22, 0, 56)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), 78, 60, 'rect', 4.5, 7.0, 3.2, 131,
         drape=lambda u, v: -max(0.0, abs(v) - 40) * 1.5, lob=0.0, p=3.0)
    # rolled bear pelt at the foot
    s.log((96, -42, 66), (96, 42, 66), 9, 9, mat=FUR_, seg=14, noise=0.05, rough=0.0, bark=0, chamfer=False, spacing=30)
    for k in range(400):
        y = rr.uniform(-42, 42)
        a = rr.uniform(0, 2 * math.pi)
        c = V((96 + math.cos(a) * 9, y, 66 + math.sin(a) * 9))
        _spike(s, c, V((math.cos(a), rr.uniform(-.3, .3), math.sin(a))), rr.uniform(4, 8), 0.8, FUR_, droop=0.25)
    return s.finish()


def _lathe(s, z_r, x, y, mat, seg=14):
    pts = [V((x, y, z)) for z, r in z_r]
    rad = [max(r, 0.4) for z, r in z_r]
    s.tube(pts, rad, mat, seg, 0.0, (True, True), rough=0.0, bark=0.0)


@piece("int_table_set_100")
def _():
    """Things for a table top (origin on the table surface): jug, cups, bowls, bread, candle in an iron stick, a horn."""
    s = new("int_table_set_100")
    s.warp_amp = 0.0
    jug = [(0, 4.5), (5, 8), (13, 9.5), (22, 8), (28, 5), (31, 4.6), (34, 5.8)]
    _lathe(s, jug, -34, 8, POT_)
    s.tube([V((-34 + 7, 8, 28)), V((-34 + 14, 8, 24)), V((-34 + 14, 8, 14)), V((-34 + 8, 8, 8))], [1.4, 1.6, 1.6, 1.4], POT_, 6, 0, (True, True))
    for cx in (-6, 6):
        _lathe(s, [(0, 3), (2, 3.6), (9, 4.8), (10, 5.0)], cx, -14, POT_, 12)
    for cx, cy, sc_ in ((26, 6, 1.0), (28, -12, 0.8)):
        _lathe(s, [(0, 5 * sc_), (2, 8 * sc_), (5, 12 * sc_), (7, 13 * sc_)], cx, cy, POT_, 16)
    s.blob((46, 12, 4.5), (13, 7, 5), WALL, sub=2, noise=0.12, flat_bottom=0)
    s.blob((-6, 18, 5), (9, 9, 4), STRAW_, sub=2, noise=0.1, flat_bottom=0)
    s.log((-12, -30, 0), (-12, -30, 22), 3.2, 2.0, mat=IRON, seg=8, noise=0, rough=0, bark=0, chamfer=False)
    s.log((-12, -30, 0), (-12, -30, 2), 7, 7, mat=IRON, seg=12, noise=0, rough=0, bark=0, chamfer=False)
    s.log((-12, -30, 22), (-12, -30, 40), 2.4, 2.2, mat=CLOTH, seg=8, noise=0.03, rough=0, bark=0, chamfer=False)
    s.blob((-12, -30, 42), (1.8, 1.8, 3.2), GLOW_, sub=1, noise=0)
    s.tube([V((10, -30, 5)), V((22, -30, 8)), V((34, -30, 14)), V((42, -30, 24))], [4.4, 3.8, 2.8, 1.2], WALL, 10, 0.02, (True, True))
    s.log((9, -30, 4), (9, -30, 6), 4.8, 5, mat=IRON, seg=10, noise=0, rough=0, bark=0, chamfer=False)
    return s.finish()


@piece("int_herb_bundles_200")
def _():
    """A drying rail on the wall with seven hanging herb and onion-grass bundles, each tied with cord."""
    s = new("int_herb_bundles_200")
    s.warp_amp = 0.0
    s.log((-96, 30, 210), (96, 30, 210), 2.6, mat=TIMB, seg=8, noise=0.02, spacing=60)
    for sx in (-96, 96):
        s.box(sx - 3, sx + 3, 20, 32, 204, 216, TIMB, 1.0, res=40, plain=True)
    rr = s.rnd
    for k in range(7):
        x = -80 + k * 27
        for i in range(70):
            a = rr.uniform(0, 2 * math.pi)
            sp = 0.55
            d = V((math.cos(a) * sp, math.sin(a) * sp, -1.0))
            _spike(s, V((x + math.cos(a) * 1.2, 30 + math.sin(a) * 1.2, 205)), d, rr.uniform(22, 36), 0.5, FOL_ if k % 3 else STRAW_, droop=0.0)
        s.log((x, 30, 196), (x, 30, 199), 3.6, 3.2, mat=CLOTH, seg=8, noise=0, rough=0, bark=0, chamfer=False)
    return s.finish()


# ======================= GABLE END LINING =======================
def _gable_in(name, flip):
    """The triangle of boards above an end wall, for ONE half (a cell). R rises toward local +x (use rz=90 on the +x
    end of a hall for its south half; the +x end's north half is the L piece, and the -x end swaps them with rz=-90).
    Same z as the exterior gable halves: starts on the wall beam at 306 and rises 460 over the 400 run."""
    s = new(name)
    s.warp_amp = 0.0
    rr = s.rnd
    s.box(-200, 200, Y0 - 2, Y0 + 1, 300, 306 + 1, WALL, 0, plain=True)
    nst = 22
    w_ = 400 / nst
    for k in range(nst):
        xa, xb = -200 + k * w_ + 0.6, -200 + (k + 1) * w_ - 0.6
        zt = 306 + SLOPE * ((xa + xb) / 2 + 200) + 6
        s.box(xa, xb, Y0 + rr.uniform(0, 1), Y0 + 9 + rr.uniform(-1, 1), 306, zt, WALL, 1.5, seg=2, chips=0.4, res=90)
    ang = math.atan(SLOPE)
    d = V((math.cos(ang), 0, math.sin(ang)))
    ez = V((-math.sin(ang), 0, math.cos(ang)))
    ln = 400 / math.cos(ang)
    c = V((0, Y0 + 6, 306 + SLOPE * 200 + 8))
    s.obox(c, (ln, 12, 14), (d, V((0, 1, 0)), ez), TIMB, 2.6, seg=2, chips=0.35, plain=True)
    hm = SC.plait(ln - 20, 12, 2, seed=151)
    # painted band along the slope
    s.obox(c - ez * 17, (ln, 9, 7), (d, V((0, 1, 0)), ez), PAINT, 1.2, seg=1, res=100)
    if flip:
        s.mirror_x()
    s.clamp_x(-200, 200)
    return s.finish()


@piece("int_gable_plank_R_400")
def _():
    return _gable_in("int_gable_plank_R_400", False)


@piece("int_gable_plank_L_400")
def _():
    return _gable_in("int_gable_plank_L_400", True)


@piece("int_rug_woven_200")
def _():
    """A woven rug: wool field, painted border bands, a stepped diamond in the middle (raised weave) and a knotted fringe."""
    s = new("int_rug_woven_200")
    s.warp_amp = 0.0
    W, H = 100, 70
    s.box(-W, W, -H, H, 0, 1.6, CLOTH, 0.5, seg=2, res=10, lump=0.7, wonky=0.0)
    s.box(-W + 4, W - 4, H - 12, H - 5, 1.5, 2.4, PAINT, 0.3, res=10)
    s.box(-W + 4, W - 4, -H + 5, -H + 12, 1.5, 2.4, PAINT, 0.3, res=10)
    s.box(-W + 4, -W + 11, -H + 5, H - 5, 1.5, 2.4, PAINT, 0.3, res=10)
    s.box(W - 11, W - 4, -H + 5, H - 5, 1.5, 2.4, PAINT, 0.3, res=10)
    for i in range(5):
        r = 40 - i * 7
        s.box(-r * 1.1, r * 1.1, -r * 0.7, r * 0.7, 1.6 + i * 0.2, 1.9 + i * 0.2, PAINT if i % 2 == 0 else WALL, 0.15, res=12)
    for sx in (-W, W):
        for k in range(26):
            y = -H + 3 + k * 5.4
            s.log((sx, y, 0.8), (sx + (7 if sx > 0 else -7), y + s.rnd.uniform(-1.5, 1.5), 0.5), 0.8, 0.5, mat=CLOTH, seg=4, noise=0, rough=0, bark=0, spacing=20, chamfer=False)
    return s.finish()


@piece("int_cupboard_tall_100")
def _():
    """A tall carved cupboard with open shelves above, painted doors below, bowls, books and a horn on the shelves.
    Back against +y wall: faces -y."""
    s = new("int_cupboard_tall_100")
    s.warp_amp = 0.3
    s.box(-48, 48, -2, 34, 0, 8, TIMB, 2.0, seg=2, chips=0.3, res=60)
    s.box(-48, -42, 0, 34, 8, 210, TIMB, 2.6, seg=2, chips=0.3, res=70, plain=True)
    s.box(42, 48, 0, 34, 8, 210, TIMB, 2.6, seg=2, chips=0.3, res=70, plain=True)
    s.box(-48, 48, 28, 34, 8, 210, WALL, 1.0, res=80)
    for z in (88, 130, 172):
        s.box(-44, 44, 0, 32, z, z + 4, TIMB, 1.4, res=70)
    s.box(-52, 52, -4, 38, 206, 220, TIMB, 3.0, seg=2, chips=0.3, res=70)
    hm = SC.plait(96, 12, 2, seed=171)
    SC.relief(s, hm, (48, -4.2, 208), (-1, 0, 0), (0, 0, 1), (0, -1, 0), 96, 12, TIMB)
    for sx in (-1, 1):
        s.box(sx * 21 - 20, sx * 21 + 20, -2, 4, 10, 86, TIMB, 2.0, seg=2, chips=0.3, res=60, plain=True)
        hmd = SC.scroll_panel(34, 70, seed=181 + sx)
        SC.relief(s, hmd, (sx * 21 + 17, -2.2, 14), (-1, 0, 0), (0, 0, 1), (0, -1, 0), 34, 70, TIMB)
        s.blob((sx * 5, -3.5, 50), (1.8, 1.4, 1.8), IRON, sub=1, noise=0)
    for cx, z, r in ((-22, 92, 10), (6, 92, 8), (24, 134, 9), (-14, 134, 12)):
        s.tube([V((cx, 14, z + 4)), V((cx, 14, z + 5 + r * 0.3)), V((cx, 14, z + 4 + r * 0.6))], [r * 0.5, r, r * 0.9], POT_, 12, 0.0, (True, True))
    for k in range(5):
        s.box(-36 + k * 5, -32 + k * 5, 8, 24, 176, 176 + 176 + 18 + (k % 3) * 2, PAINT if k % 2 else TIMB, 0.4, res=20)
    return s.finish()


# ======================= STAIRS AND UPPER LEVELS =======================
def _flight(s, start, d2, n, run, rise, w):
    """One flight of timber stairs from `start` along the 2D direction d2: plank treads with painted nosings, risers, two carved
    stringers (plait relief on the outer faces), plaited newel posts with dragon heads at the foot, a log handrail on each side
    with turned balusters, and legs under the middle."""
    start = V(start)
    d = V((d2[0], d2[1], 0)).normalized()
    perp = V((-d.y, d.x, 0))
    zz = V((0, 0, 1))
    ang = math.atan2(rise, run)
    d3 = d * math.cos(ang) + zz * math.sin(ang)
    ez3 = -d * math.sin(ang) + zz * math.cos(ang)
    for i in range(n):
        top = start.z + (i + 1) * rise
        p0 = start + d * (i * run)
        c = p0 + d * (run / 2 - 1.0)
        s.obox((c.x, c.y, top - 2.8), (run + 3.5, w, 5.6), (d, perp, zz), TIMB, 1.6, seg=2, chips=0.3, res=60)
        r = p0 + d * 1.6
        s.obox((r.x, r.y, top - 5.6 - (rise - 5.6) / 2), (2.6, w - 2, rise - 5.6), (d, perp, zz), WALL, 0.8, seg=1, res=60)
        nb = p0 + d * (run + 0.6)
        s.obox((nb.x, nb.y, top - 2.2), (1.2, w - 8, 3.4), (d, perp, zz), PAINT, 0.4, seg=1, res=40)
    Ls = n * run / math.cos(ang) + 24
    for sg in (-1, 1):
        off = perp * sg * (w / 2 + 4)
        c = start + d * (n * run / 2) + zz * (n * rise / 2 - 17) + off
        s.obox(c, (Ls, 8, 38), (d3, perp, ez3), TIMB, 2.4, seg=2, chips=0.3, plain=True)
        hm = SC.plait(Ls - 30, 24, 2, seed=int(200 + n + sg * 7 + start.x))
        o = c - d3 * (Ls / 2 - 15) - ez3 * 12 + perp * sg * 4.2
        ex_ = d3
        SC.relief(s, hm, o, ex_, ez3, perp * sg, Ls - 30, 24, TIMB)
        # newel posts
        for k, (pos, z0, z1) in enumerate(((start, start.z - 2, start.z + 118), (start + d * (n * run - 4) + zz * (n * rise), start.z + n * rise - 90, start.z + n * rise + 112))):
            q = pos + off
            s.box(q.x - 7.5, q.x + 7.5, q.y - 7.5, q.y + 7.5, z0, z1, TIMB, 2.4, seg=2, chips=0.3, res=60, plain=True)
            if k == 0:
                _dragon(s, (q.x, q.y, z1), math.degrees(math.atan2(-d.y, -d.x)), 0.34)
            else:
                s.blob((q.x, q.y, z1 + 5), (9, 9, 11), TIMB, sub=2, noise=0.05)
        # handrail with balusters
        a0 = start + off + zz * 98
        a1 = start + d * (n * run) + off + zz * (98 + n * rise)
        s.log(a0, a1, 3.8, mat=TIMB, seg=10, noise=0.02, spacing=60, chamfer=False)
        m = max(2, int(n / 2))
        for k in range(1, n, 2):
            bp = start + d * (k * run + run / 2) + off + zz * (k * rise + rise / 2)
            s.tube([bp + zz * 17, bp + zz * 38, bp + zz * 56, bp + zz * 76, bp + zz * 94], [2.0, 3.2, 2.2, 3.2, 2.0], TIMB, 8, 0.02, (True, True))
    # legs under the flight
    for f in (0.35, 0.7):
        for sg in (-1, 1):
            q = start + d * (n * run * f) + perp * sg * (w / 2 + 4)
            zt = start.z + n * rise * f - 12
            if zt > 20:
                s.log((q.x, q.y, 0), (q.x, q.y, zt), 6, mat=TIMB, seg=8, spacing=60)


@piece("int_stair_straight_400")
def _():
    """A full storey of stairs in one cell: runs +x from x=-200 (z=0) to x=200 (z=300) where it meets a loft floor
    (z=300) in the next cell. 16 steps of 25 x 18.75, 120 wide."""
    s = new("int_stair_straight_400")
    s.warp_amp = 0.0
    _flight(s, V((-200, 0, 0)), (1, 0), 16, 25.0, 18.75, 120)
    return s.finish()


@piece("int_stair_turn_400")
def _():
    """A dog-leg stair in one cell: 8 steps along +x, a square landing at z=150 in the corner, then 10 steps turning to +y,
    arriving at z=300 on the cell's +y edge (y=200), where a loft floor continues."""
    s = new("int_stair_turn_400")
    s.warp_amp = 0.0
    _flight(s, V((-200, -140, 0)), (1, 0), 8, 25.0, 18.75, 110)
    s.box(0, 130, -200, -78, 140, 150, TIMB, 2.4, seg=2, chips=0.3, res=60)
    for k in range(5):
        s.box(0 + 1, 130 - 1, -200 + k * 24.4 + 0.5, -200 + (k + 1) * 24.4 - 0.5, 148, 150.5, TIMB, 0.8, res=70)
    for qx, qy in ((6, -194), (124, -194), (124, -84), (6, -84)):
        s.log((qx, qy, 0), (qx, qy, 140), 6, mat=TIMB, seg=8, spacing=60)
    _flight(s, V((65, -78, 150)), (0, 1), 8, 34.75, 18.75, 110)
    s.blob((130, -197, 190), (8, 8, 10), TIMB, sub=2, noise=0.05)
    return s.finish()


@piece("int_floor_loft_400")
def _():
    """Upper floor: plank boards on carved joists. Top at z=300; the joists show underneath, so it is also the ceiling of the room below."""
    s = new("int_floor_loft_400")
    rr = s.rnd
    for k in range(4):
        y = -150 + k * 100
        s.box(-200, 200, y - 11, y + 11, 252, 294, TIMB, 3.0, seg=2, chips=0.4, res=100, plain=True)
        hm = SC.plait(396, 22, 2, seed=230 + k)
        SC.relief(s, hm, (-198, y - 11.8, 258), (1, 0, 0), (0, 0, 1), (0, -1, 0), 396, 22, TIMB)
        SC.relief(s, hm, (198, y + 11.8, 258), (-1, 0, 0), (0, 0, 1), (0, 1, 0), 396, 22, TIMB)
    for i in range(10):
        y0 = -200 + i * 40
        s.box(-200, 200, y0 + 0.5, y0 + 39.5, 292 + rr.uniform(-0.2, 0.2), 300, FLOOR_, 1.3, seg=2, res=120, chips=0.2)
    return s.finish()


@piece("int_floor_loft_stairwell_400")
def _():
    """Loft floor with a stairwell opening for int_stair_straight_400 below it: boards only from x=-200 to x=-60 across the
    cell and in two side strips (|y|>66) beyond; the opening runs to the +x edge, where the stair lands. Balustrade round the opening."""
    s = new("int_floor_loft_stairwell_400")
    rr = s.rnd
    def boards(xa, xb, ya, yb):
        y = ya
        while y < yb - 0.5:
            h = min(40, yb - y)
            s.box(xa, xb, y + 0.5, y + h - 0.5, 292 + rr.uniform(-0.2, 0.2), 300, FLOOR_, 1.3, seg=2, res=120, chips=0.2)
            y += h
    boards(-200, -60, -200, 200)
    boards(-60, 200, -200, -66)
    boards(-60, 200, 66, 200)
    for y in (-150, 150):
        s.box(-200, 200, y - 11, y + 11, 252, 294, TIMB, 3.0, seg=2, chips=0.4, res=100, plain=True)
    for y in (-66, 66):
        s.box(-60, 200, y - 6 if y < 0 else y, y if y < 0 else y + 6, 252, 294, TIMB, 3.0, seg=2, chips=0.4, res=100, plain=True)
    s.box(-66, -54, -66, 66, 252, 294, TIMB, 3.0, seg=2, chips=0.4, res=100, plain=True)
    # balustrade on the three open edges
    for y in (-61, 61):
        s.box(-60, 196, y - 4, y + 4, 380, 390, TIMB, 2.0, seg=2, chips=0.3, res=100)
        for xp in (-56, 60, 196):
            s.box(xp - 6, xp + 6, y - 6, y + 6, 296, 398, TIMB, 2.4, seg=2, chips=0.3, res=60, plain=True)
            s.blob((xp, y, 402), (8, 8, 9), TIMB, sub=2, noise=0.05)
        for k in range(8):
            x = -40 + k * 28
            s.tube([V((x, y, 300)), V((x, y, 322)), V((x, y, 340)), V((x, y, 358)), V((x, y, 381))], [2.2, 3.6, 2.4, 3.6, 2.2], TIMB, 8, 0.02, (True, True))
    s.box(-62, -54, -61, 61, 380, 390, TIMB, 2.0, seg=2, chips=0.3, res=100)
    for k in range(5):
        y = -48 + k * 24
        s.tube([V((-58, y, 300)), V((-58, y, 322)), V((-58, y, 340)), V((-58, y, 358)), V((-58, y, 381))], [2.2, 3.6, 2.4, 3.6, 2.2], TIMB, 8, 0.02, (True, True))
    return s.finish()


@piece("int_gallery_400")
def _():
    """A hall gallery along a wall: a 140 deep walkway at z=300 held by carved bracket beams ending in dragon heads, a
    carved fascia and a balustrade. Wall line y=0, juts into the room (+y). One bay = 400."""
    s = new("int_gallery_400")
    s.warp_amp = 0.0
    rr = s.rnd
    for i in range(7):
        y0 = 20 + i * 20
        s.box(-200, 200, y0 + 0.5, y0 + 19.5, 292 + rr.uniform(-0.2, 0.2), 300, FLOOR_, 1.3, seg=2, res=120, chips=0.2)
    s.box(-200, 200, 150, 162, 262, 300, TIMB, 3.0, seg=2, chips=0.4, res=100, plain=True)
    hm = SC.scroll_panel(396, 34, seed=241)
    SC.relief(s, hm, (198, 162.8, 264), (-1, 0, 0), (0, 0, 1), (0, 1, 0), 396, 34, TIMB)
    for bx in (-150, 0, 150):
        s.box(bx - 9, bx + 9, 20, 156, 258, 292, TIMB, 3.0, seg=2, chips=0.4, res=80, plain=True)
        s.log((bx, 24, 200), (bx, 140, 258), 7, mat=TIMB, seg=8, spacing=50)
        _dragon(s, (bx, 158, 262), 90, 0.36)
    s.box(-200, 200, 154, 166, 380, 392, TIMB, 2.0, seg=2, chips=0.3, res=100)
    for xp in (-190, -64, 64, 190):
        s.box(xp - 6, xp + 6, 152, 164, 300, 402, TIMB, 2.4, seg=2, chips=0.3, res=60, plain=True)
        s.blob((xp, 158, 406), (8, 8, 9), TIMB, sub=2, noise=0.05)
    for k in range(13):
        x = -165 + k * 27.5
        s.tube([V((x, 158, 300)), V((x, 158, 322)), V((x, 158, 340)), V((x, 158, 358)), V((x, 158, 381))], [2.2, 3.6, 2.4, 3.6, 2.2], TIMB, 8, 0.02, (True, True))
    s.clamp_x(-200, 200)
    return s.finish()
