"""Every Uron kit piece. Each @piece function builds one mesh. Grid = 400 cm. Pivot = ground centre.

Wall pieces: centre line on the cell EDGE (y=0), 400 long along x, 300 tall, 30 thick (log rows).
Roof pieces: one 400x400 cell; eave at y=-200 (meets the wall line), ridge at y=+200.
Tower, floor, palisade pieces: centred in their cell.
"""
import math
from mathutils import Vector as V, Matrix
from uron_lib import *
import uron_sculpt as SC
SCULPT = True

PIECES = {}
RISE = 460.0          # roof rise over a 400 run: very steep, about 49 degrees (tall Norse gables)
SLOPE = RISE / 400.0
TH = math.atan(SLOPE)
ROOF_BASE = 300.0     # underside of roof at the wall line


def piece(name):
    def deco(fn):
        PIECES[name] = fn
        return fn
    return deco


def new(name):
    s = Piece(name)
    s.sculpt = SCULPT
    return s


# ======================= WALLS (stone ground floor, carved timber above) =======================
PLINTH = 100.0


def _stone_course(s, z0, z1, xa, xb, y=17.0):
    """One course of hand-cut rubble stone between xa and xb (front and back faces share the blocks)."""
    rr = s.rnd
    x = xa
    while x < xb - 1:
        w = rr.uniform(36, 70)
        if xb - (x + w) < 28:
            w = xb - x
        s.box(x + 0.8, x + w - 0.8, -y + rr.uniform(-1, 1), y + rr.uniform(-1, 1), z0 + 0.8, z1 - 0.8 + rr.uniform(-1.5, 1.5), STONE, 3.4, seg=2, chips=0.5, res=110, lump=0.9)
        x += w


def _stone_base(s, xo=None, top=PLINTH):
    n = int(top / 25)
    ch = top / n
    for c in range(n):
        z0, z1 = c * ch, (c + 1) * ch
        if xo and xo[2] < z1 - 1 and xo[3] > z0 + 1:
            if xo[0] > -199:
                _stone_course(s, z0, z1, -200, xo[0])
            if xo[1] < 199:
                _stone_course(s, z0, z1, xo[1], 200)
        else:
            _stone_course(s, z0, z1, -200, 200)


def _brace(s, x, z, sx, size=34):
    for sy in (-1, 1):
        pts = [(x, z), (x + sx * size, z), (x, z - size)]
        xz_prism(s, pts, sy * 14, sy * 20, TIMB)


def _wall(name, opening=None, frame=True, bars=0, stone=False):
    s = new(name)
    rr = s.rnd
    xo = opening
    if stone:
        n = 12
        ch = 300 / n
        for c in range(n):
            z0, z1 = c * ch, (c + 1) * ch
            if xo and xo[2] < z1 - 1 and xo[3] > z0 + 1:
                if xo[0] > -199:
                    _stone_course(s, z0, z1, -200, xo[0])
                if xo[1] < 199:
                    _stone_course(s, z0, z1, xo[1], 200)
            else:
                _stone_course(s, z0, z1, -200, 200)
        if xo:
            x0, x1, z0, z1 = xo
            s.box(x0 - 16, x1 + 16, -20, 20, z1, z1 + 26, TIMB, 3.0, seg=2, chips=0.3)
            s.box(x0, x1, -9, 9, z1 + 26, 300, STONE, 0)
        s.box(-200, 200, -17, 17, 296, 306, TIMB, 2.4, seg=2, chips=0.3, res=110)
        for k in range(20):
            for sy in (-1, 1):
                s.blob((-190 + k * 20, sy * 17.5, 300.5), (4.2, 1.6, 3.5), TIMB, sub=1, noise=0.1)
    else:
        # ground floor: cut stone to the plinth line
        _stone_base(s, xo)
        s.box(-200, 200, -9, 9, 0, 110, STONE, 0)
        if xo and xo[2] < 100:
            s.box(xo[0], xo[1], -10, 10, 0, 0.1, STONE, 0)
        # timber frame above: sill, posts, top rail
        ZB, ZT = PLINTH + 14, 244.0
        s.box(-200, 200, -19, 19, PLINTH, ZB, TIMB, 2.6, seg=2, chips=0.35, res=110)
        for i in range(5):
            xp = -200 + i * 100 if i else -200
            if i in (0, 4):
                continue
            if xo and xo[0] - 8 < -200 + i * 100 < xo[1] + 8 and xo[2] <= PLINTH + 20:
                continue
            s.box(-200 + i * 100 - 7, -200 + i * 100 + 7, -16, 16, ZB, ZT, TIMB, 2.4, seg=2, chips=0.3, res=100)
        s.box(-200, 200, -18, 18, ZT, ZT + 14, TIMB, 2.6, seg=2, chips=0.35, res=110)
        # panels: honey-coloured upright staves, a diagonal brace in every other panel
        for i in range(4):
            xa, xb = -200 + i * 100 + 8, -200 + (i + 1) * 100 - 8
            hole = xo and xb > xo[0] and xa < xo[1]
            if hole:
                x0, x1, z0, z1 = xo
                if z0 > PLINTH:
                    s.box(max(xa, x0), min(xb, x1), -8, 8, ZB, z0 - 6, WALL, 1.4, seg=2, chips=0.3)
                zbase = max(ZB, z1 + 24)
                if zbase >= ZT - 12:
                    continue
            else:
                zbase = ZB
            nst = int((xb - xa) / 17)
            sw_ = (xb - xa) / nst
            for k in range(nst):
                s.box(xa + k * sw_ + 0.5, xa + (k + 1) * sw_ - 0.5, -8 + rr.uniform(-1, 1), 8, zbase, ZT, WALL, 1.6, seg=2, chips=0.4, res=90)
            if not hole and i % 2 == 0:
                ang = math.atan2(ZT - ZB, 100.0 - 16)
                ex = V((math.cos(ang), 0, math.sin(ang)))
                ez = V((-math.sin(ang), 0, math.cos(ang)))
                ln = math.hypot(100.0 - 16, ZT - ZB)
                for sy in (-1, 1):
                    s.obox(((xa + xb) / 2, sy * 12, (ZB + ZT) / 2), (ln, 6, 12), (ex, V((0, 1, 0)), ez), TIMB, 1.8, seg=2, chips=0.3)
        # frieze above the frame: carved scrollwork
        s.box(-200, 200, -15, 15, ZT + 14, 296, TIMB, 2.6, seg=2, chips=0.3, res=110, plain=True)
        s.box(-200, 200, -17, 17, 296, 306, TIMB, 2.4, seg=2, chips=0.3, res=110)
        zf0, zf1 = ZT + 16, 294
        spans = [(-196, 196)]
        if xo and xo[3] + 24 > zf0:
            spans = [(a_, b_) for a_, b_ in ((-196, xo[0] - 20), (xo[1] + 20, 196)) if b_ - a_ > 30]
        for a_, b_ in spans:
            hm = SC.scroll_panel(b_ - a_, zf1 - zf0, seed=int(a_ + 500))
            SC.relief(s, hm, (a_, -15, zf0), (1, 0, 0), (0, 0, 1), (0, -1, 0), b_ - a_, zf1 - zf0, TIMB)
            SC.relief(s, hm, (b_, 15, zf0), (-1, 0, 0), (0, 0, 1), (0, 1, 0), b_ - a_, zf1 - zf0, TIMB)
        for sy in (-1, 1):
            for k in range(30):
                s.blob((-195 + k * 13.5, sy * 17.5, 300.5), (3.6, 1.6, 3.5), TIMB, sub=1, noise=0.1)
    # core
    if xo:
        x0, x1, z0, z1 = xo
        s.box(-200, x0, -6, 6, 20, 250, WALL, 0)
        s.box(x1, 200, -6, 6, 20, 250, WALL, 0)
        s.box(x0, x1, -6, 6, z1, 250, WALL, 0)
        if z0 > 0:
            s.box(x0, x1, -6, 6, 20, z0, WALL, 0)
    else:
        s.box(-200, 200, -6, 6, 20, 250, WALL, 0)
    # opening frame
    if xo:
        x0, x1, z0, z1 = xo
        if frame:
            for sx_, xe in ((-1, x0), (1, x1)):
                px = xe - 8 if sx_ < 0 else xe + 8
                s.box(px - 9, px + 9, -21, 21, z0, z1 + 22, TIMB, 2.8, seg=2, chips=0.35, res=100, plain=True)
            s.box(x0 - 18, x1 + 18, -22, 22, z1, z1 + 24, TIMB, 3.0, seg=2, chips=0.35, res=110, plain=True)
            lw = x1 - x0 + 32
            hm = SC.plait(lw, 20, 3, seed=7)
            SC.relief(s, hm, (x0 - 16, -22, z1 + 2), (1, 0, 0), (0, 0, 1), (0, -1, 0), lw, 20, TIMB)
            SC.relief(s, hm, (x1 + 16, 22, z1 + 2), (-1, 0, 0), (0, 0, 1), (0, 1, 0), lw, 20, TIMB)
            jh = z1 + 20 - z0 - 4
            hmj = SC.plait(jh, 15, 2, seed=9)
            for xe, px in ((x0, x0 - 8), (x1, x1 + 8)):
                SC.relief(s, hmj, (px + 7.5, -21, z0 + 2), (0, 0, 1), (-1, 0, 0), (0, -1, 0), jh, 15, TIMB)
                SC.relief(s, hmj, (px - 7.5, 21, z0 + 2), (0, 0, 1), (1, 0, 0), (0, 1, 0), jh, 15, TIMB)
            if z0 <= 0:
                _brace(s, x0 - 6, z1 + 4, -1, 30)
                _brace(s, x1 + 6, z1 + 4, 1, 30)
            else:
                s.box(x0 - 10, x1 + 10, -24, 24, z0 - 12, z0, TIMB, 2.4, seg=2, chips=0.3)
        for k in range(bars):
            bx = x0 + (x1 - x0) * (k + 1) / (bars + 1)
            s.box(bx - 3, bx + 3, -4, 4, z0, z1, TIMB, 1.2)
    s.clamp_x(-200, 200)
    return s.finish()


@piece("wall_log_solid_400")
def _():
    return _wall("wall_log_solid_400")


@piece("wall_log_door_400")
def _():
    return _wall("wall_log_door_400", (-75, 75, 0, 250))


@piece("wall_log_hall_door_400")
def _():
    return _wall("wall_log_hall_door_400", (-130, 130, 0, 280))


@piece("wall_log_window_400")
def _():
    return _wall("wall_log_window_400", (-60, 60, 130, 226), bars=2)


@piece("wall_log_slit_400")
def _():
    return _wall("wall_log_slit_400", (-8, 8, 120, 230), frame=False)


@piece("wall_stone_solid_400")
def _():
    return _wall("wall_stone_solid_400", stone=True)


@piece("wall_stone_door_400")
def _():
    return _wall("wall_stone_door_400", (-75, 75, 0, 250), stone=True)


@piece("post_corner")
def _():
    """Corner post: stone foot, hewn carved timber, scroll collar and a turned cap."""
    s = new("post_corner")
    s.warp_amp = 0.5
    s.box(-31, 31, -31, 31, -20, 70, STONE, 5.0, seg=2, chips=0.6, lump=1.0, res=45)
    s.box(-19, 19, -19, 19, 70, 330, TIMB, 3.5, seg=2, chips=0.45, res=90, plain=True)
    for z in (96, 300):
        s.box(-23, 23, -23, 23, z, z + 12, TIMB, 2.6, seg=2, chips=0.3)
    hm = SC.plait(180, 34, 2, seed=11)
    for k in range(4):
        a = k * math.pi / 2
        n = V((math.sin(a), -math.cos(a), 0))
        side = V((math.cos(a), math.sin(a), 0))
        SC.relief(s, hm, n * 19 - side * 17 + V((0, 0, 112)), (0, 0, 1), side, n, 180, 34, TIMB)
    # carved capital: plaited band on four faces, then a sculpted bud finial
    s.box(-24, 24, -24, 24, 312, 340, TIMB, 2.6, seg=2, chips=0.3, plain=True)
    hmc = SC.plait(46, 26, 2, seed=41)
    for k in range(4):
        a = k * math.pi / 2
        n = V((math.sin(a), -math.cos(a), 0))
        side = V((math.cos(a), math.sin(a), 0))
        SC.relief(s, hmc, n * 24 - side * 23 + V((0, 0, 313)), side, (0, 0, 1), n, 46, 26, TIMB)
    E = SC._chain([V((0, 0, 340)), V((0, 0, 356)), V((0, 0, 372)), V((0, 0, 392)), V((0, 0, 410))], [17, 20, 15, 8, 3])
    SC.meta_add(s, E, TIMB, carve=0.6, seed=43)
    return s.finish()


@piece("post_gable_tall")
def _():
    s = new("post_gable_tall")
    s.box(-15, 15, -15, 15, -30, 600, TIMB, 3.0, seg=2, chips=0.4, res=120)
    for z in (140, 320, 500):
        s.box(-19, 19, -19, 19, z, z + 10, TIMB, 2.4, seg=2)
    _dragon(s, (0, 0, 606), -90, 0.62)
    return s.finish()


def _gable(name, flip):
    """Gable: upright staves under the roof line, an arched window, scrollwork, and a curled barge board."""
    s = new(name)
    rr = s.rnd
    ang = math.atan2(RISE, 400)
    s.box(-200, 200, -17, 17, 296, 306, TIMB, 2.4, seg=2, chips=0.3, res=110)
    n = 18
    sw = 400.0 / n
    for i in range(n):
        xa, xb = -200 + i * sw + 0.6, -200 + (i + 1) * sw - 0.6
        top = 300 + RISE * ((xa + 200) / 400.0) - 12
        if top < 312:
            continue
        s.box(xa, xb, -8, 8, 306, top, WALL, 1.8, seg=2, chips=0.4, res=100)
    pts = [(-200, 300), (200, 300), (200, 300 + RISE - 14)]
    xz_prism(s, pts, -6, 6, WALL)
    # arched window with a carved frame
    wx, wz, ww, wh = 90, 420, 64, 150
    arch = [(wx - ww / 2, wz)] + [(wx + math.cos(math.pi - a * math.pi / 8) * ww / 2, wz + wh - ww / 2 + math.sin(a * math.pi / 8) * ww / 2) for a in range(0, 9)] + [(wx + ww / 2, wz)]
    arch = [(wx - ww / 2, wz), (wx + ww / 2, wz)] + [(wx + math.cos(a * math.pi / 8) * ww / 2, wz + wh - ww / 2 + math.sin(a * math.pi / 8) * ww / 2) for a in range(0, 9)]
    xz_prism(s, arch, -9.5, 9.5, IRON)
    for sy in (-1, 1):
        pts_f = [V((wx + math.cos(a * math.pi / 14) * (ww / 2 + 7), sy * 11, wz + wh - ww / 2 + math.sin(a * math.pi / 14) * (ww / 2 + 7))) for a in range(0, 15)]
        s.tube(pts_f, [4.2] * 15, TIMB, seg=6, noise=0.0, bark=0.0, rough=0.0)
        s.tube([V((wx - ww / 2 - 7, sy * 11, wz - 6)), V((wx - ww / 2 - 7, sy * 11, wz + wh - ww / 2))], [4.2, 4.2], TIMB, seg=6, noise=0.0, bark=0.0, rough=0.0)
        s.tube([V((wx + ww / 2 + 7, sy * 11, wz - 6)), V((wx + ww / 2 + 7, sy * 11, wz + wh - ww / 2))], [4.2, 4.2], TIMB, seg=6, noise=0.0, bark=0.0, rough=0.0)
        s.box(wx - ww / 2 - 12, wx + ww / 2 + 12, sy * 11 - 3, sy * 11 + 3, wz - 12, wz - 4, TIMB, 1.8, seg=2)
        s.box(wx - 3, wx + 3, sy * 10 - 1, sy * 10 + 1, wz, wz + wh - 8, TIMB, 1)
        scroll_pair(s, wx, wz - 38, sy * 10, R=11, r=2.0, flip=sy)
    ex = V((math.cos(ang), 0, math.sin(ang)))
    ez = V((-math.sin(ang), 0, math.cos(ang)))
    L = math.hypot(400, RISE)
    mid = V((0, 0, 300 + RISE / 2))
    s.obox(mid - ez * 12, (L + 36, 38, 28), (ex, V((0, 1, 0)), ez), TIMB, 3.0, seg=2, chips=0.35, res=120, plain=True)
    hmb = SC.plait(L + 30, 24, 3, seed=13)
    SC.relief(s, hmb, mid - ez * 24 - ex * ((L + 30) / 2) + V((0, -19, 0)), ex, ez, (0, -1, 0), L + 30, 24, TIMB)
    SC.relief(s, hmb, mid - ez * 24 + ex * ((L + 30) / 2) + V((0, 19, 0)), -ex, ez, (0, 1, 0), L + 30, 24, TIMB)
    for sy in (-1, 1):
        for kk in range(15):
            t = (kk + 0.5) / 15
            u = -L / 2 + L * t
            pos = mid - ez * 29 + ex * u + V((0, sy * 7, 0))
            s.blob(pos, (6.5, 3, 11), TIMB, sub=1, noise=0.1)
    # carved scroll board across the gable foot
    s.box(-60, 190, -11, 11, 312, 380, TIMB, 2.4, seg=2, chips=0.3, plain=True)
    hmg = SC.scroll_panel(246, 64, seed=17)
    SC.relief(s, hmg, (-58, -11, 314), (1, 0, 0), (0, 0, 1), (0, -1, 0), 246, 64, TIMB)
    SC.relief(s, hmg, (188, 11, 314), (-1, 0, 0), (0, 0, 1), (0, 1, 0), 246, 64, TIMB)
    # curled foot of the barge board
    foot = V((-200, 0, 300)) + V((-14, 0, 6))
    for sy in (-1, 1):
        scroll(s, foot.x - 12, foot.z - 2, sy * 12, 17, 1, 4.0, turns=1.25, mat=TIMB)
    if flip:
        s.mirror_x()
    return s.finish()


@piece("gable_half_R_400")
def _():
    return _gable("gable_half_R_400", False)


@piece("gable_half_L_400")
def _():
    return _gable("gable_half_L_400", True)


# ======================= FOUNDATION / FLOORS =======================
@piece("foundation_stone_400")
def _():
    s = new("foundation_stone_400")
    rr = s.rnd
    x = -230
    while x < 230:
        w = rr.uniform(48, 74)
        h = rr.uniform(26, 38)
        s.blob((x + w / 2, rr.uniform(-4, 4), 4 - h * 0.15), (w / 2, rr.uniform(26, 32), h), STONE, sub=2, noise=0.22)
        x += w * 0.82
    for i in range(7):
        x = -190 + i * 63 + rr.uniform(-8, 8)
        s.blob((x, rr.uniform(-6, 6), -28), (40, 30, 26), STONE, sub=2, noise=0.2)
    s.clamp_x(-200, 200)
    return s.finish()


@piece("floor_plank_400")
def _():
    s = new("floor_plank_400")
    rr = s.rnd
    for k in range(3):
        s.log((-200, -150 + k * 150, -22), (200, -150 + k * 150, -22), 11, mat=TIMB, seg=8, spacing=100)
    s.box(-200, 200, -200, 200, -14, -10, TIMB, 0)
    n = 20
    w = 400 / n
    for i in range(n):
        y0 = -200 + i * w + 0.35
        y1 = y0 + w - 0.7
        s.box(-200, 200, y0, y1, -8 + rr.uniform(-0.2, 0.2), 0, TIMB, 0.9, res=150, chips=0.15)
    return s.finish()


@piece("floor_flagstone_400")
def _():
    s = new("floor_flagstone_400")
    rr = s.rnd
    s.box(-200, 200, -200, 200, -18, -6, STONE, 0)
    ys = [-200, -105, 5, 110, 200]
    for r in range(4):
        xs = [-200]
        while xs[-1] < 200:
            xs.append(min(200, xs[-1] + rr.uniform(70, 125)))
        if xs[-1] - xs[-2] < 45:
            xs.pop(-2)
        for a, b in zip(xs[:-1], xs[1:]):
            s.box(a + 1.5, b - 1.5, ys[r] + 1.5, ys[r + 1] - 1.5, -9, rr.uniform(-0.8, 0.6), STONE, 3.2, seg=2, res=90, chips=0.4, lump=0.8)
    return s.finish()


@piece("floor_loft_400")
def _():
    s = new("floor_loft_400")
    rr = s.rnd
    for k in range(3):
        s.log((-200, -150 + k * 150, 274), (200, -150 + k * 150, 274), 14, mat=TIMB, seg=8, spacing=100)
    for i in range(20):
        y0 = -200 + i * 20 + 0.35
        s.box(-200, 200, y0, y0 + 19.3, 292 + rr.uniform(-0.2, 0.2), 300, TIMB, 0.9, res=150, chips=0.15)
    return s.finish()


# ======================= ROOF =======================
def _surface_z(y):
    return ROOF_BASE + 24 + SLOPE * (y + 200)


def _slope_base(s):
    # slab (profile along y) from eave overhang to ridge
    y_e, y_r = -245.0, 200.0
    pts = [(y_e, _surface_z(y_e) - 24), (y_e, _surface_z(y_e)), (y_r, _surface_z(y_r)), (y_r, _surface_z(y_r) - 24)]
    s.prism(pts, -200, 200, TIMB)
    # carved fascia board along the eave
    ze = _surface_z(y_e)
    s.box(-200, 200, y_e - 6, y_e, ze - 50, ze + 2, TIMB, 2.0, seg=2, plain=True)
    hm = SC.plait(398, 46, 3, seed=51)
    SC.relief(s, hm, (-199, y_e - 6, ze - 48), (1, 0, 0), (0, 0, 1), (0, -1, 0), 398, 46, TIMB)
    # rafters under the slab
    d = V((0, math.cos(TH), math.sin(TH)))
    for x in (-150, -50, 50, 150):
        p0 = V((x, -245, _surface_z(-245) - 24 - 7))
        p1 = V((x, 200, _surface_z(200) - 24 - 7))
        s.log(p0, p1, 7, mat=TIMB, seg=8, spacing=100)


@piece("roof_slope_thatch_400")
def _():
    s = new("roof_slope_thatch_400")
    _slope_base(s)
    nrm = V((0, -math.sin(TH), math.cos(TH)))
    d = V((0, math.cos(TH), math.sin(TH)))
    rr = s.rnd
    # thatch: many fine bundles, ragged at the eave, with a fringe of loose straw
    nb = 25
    for i in range(nb):
        x = -192 + i * 16
        e = rr.uniform(-16, 5)
        p0 = V((x, -245 + e, _surface_z(-245 + e))) + nrm * 3.5
        p1 = V((x, 200, _surface_z(200))) + nrm * 3.5
        s.log(p0, p1, rr.uniform(8.2, 9.8), mat=ROOF, seg=6, noise=0.14, spacing=35, rough=0.10)
    for k in range(5):
        y = -170 + k * 95
        p0 = V((-200, y, _surface_z(y))) + nrm * 9.5
        p1 = V((200, y, _surface_z(y))) + nrm * 9.5
        s.log(p0, p1, 3.2, mat=ROOF, seg=6, noise=0.25, spacing=30, rough=0.2)
    for i in range(70):
        x = rr.uniform(-196, 196)
        y = -245 + rr.uniform(-14, 4)
        a = V((x, y, _surface_z(y))) + nrm * 3
        b = a + V((rr.uniform(-4, 4), -rr.uniform(8, 20), -rr.uniform(8, 20)))
        s.log(a, b, 1.3, 0.3, mat=ROOF, seg=4, noise=0, spacing=100, caps=(False, False))
    for i in range(90):
        x = rr.uniform(-196, 196)
        y = rr.uniform(-200, 150)
        a = V((x, y, _surface_z(y))) + nrm * 8
        ln = rr.uniform(30, 80)
        b = a + d * ln + V((rr.uniform(-5, 5), 0, 0)) + nrm * rr.uniform(0, 3)
        s.log(a, b, 1.4, 0.4, mat=ROOF, seg=4, noise=0, spacing=100, caps=(False, False), chamfer=False)
    s.clamp_x(-200, 200)
    return s.finish()


@piece("roof_slope_shingle_400")
def _():
    s = new("roof_slope_shingle_400")
    _slope_base(s)
    ex = V((1, 0, 0))
    es = V((0, math.cos(TH), math.sin(TH)))
    nrm = V((0, -math.sin(TH), math.cos(TH)))
    origin = V((0, -245, _surface_z(-245)))
    length = 445 / math.cos(TH)
    scale_field(s, origin, ex, es, nrm, length, lambda sd: 400, course=16, w=19, seed=5, paint_every=0, style="plank")
    return s.finish()


@piece("roof_ridge_400")
def _():
    """Ridge: a heavy carved ridge board with a scalloped upper edge and iron ties."""
    s = new("roof_ridge_400")
    zr = _surface_z(200)
    s.box(-200, 200, -22, 22, zr - 2, zr + 26, TIMB, 3.4, seg=2, chips=0.4, res=100, plain=True)
    hm = SC.plait(398, 24, 2, seed=53)
    SC.relief(s, hm, (-199, -22, zr + 1), (1, 0, 0), (0, 0, 1), (0, -1, 0), 398, 24, TIMB)
    SC.relief(s, hm, (199, 22, zr + 1), (-1, 0, 0), (0, 0, 1), (0, 1, 0), 398, 24, TIMB)
    for sy in (-1, 1):
        for k in range(16):
            s.blob((-187.5 + k * 25, sy * 14, zr + 27), (10.5, 5.5, 5.0), TIMB, sub=1, noise=0.08)
    for x in (-120, 0, 120):
        s.box(x - 5, x + 5, -24, 24, zr - 4, zr + 30, IRON, 1.2)
    s.clamp_x(-200, 200)
    return s.finish()


def _dragon(s, foot, facing_deg, k=1.0, mat=TIMB):
    """Sculpted dragon head on its neck; facing_deg turns it about z (0 = looking along +x)."""
    m = Matrix.Translation(V(foot)) @ Matrix.Rotation(math.radians(facing_deg), 4, "Z")
    SC.meta_add(s, SC.dragon_head_elems(k), mat, m, res=1.6 * max(k, 0.7), carve=0.7 * k, seed=int(facing_deg) + 7)
    hc = V((84, 0, 116)) * k
    for sy in (-1, 1):
        eye = m @ (hc + V((17, sy * 12.5, 7)) * k)
        s.blob(eye, (3.2 * k, 3.2 * k, 3.2 * k), IRON, sub=2, noise=0)


@piece("roof_finial_horns")
def _():
    """Crossed carved gable boards rising into two sculpted dragon heads that look out over the gable."""
    s = new("roof_finial_horns")
    s.warp_amp = 0.0
    for sg in (-1, 1):
        a = math.radians(24)
        d = V((sg * math.sin(a), 0, math.cos(a)))
        ex = V((math.cos(a), 0, -sg * math.sin(a)))
        s.obox(d * 62, (34, 12, 130), (ex, V((0, 1, 0)), d), TIMB, 3.0, seg=2, chips=0.3, plain=True)
        hm = SC.plait(122, 28, 2, seed=21 + sg)
        for fy in (-1, 1):
            o = d * 3 - ex * 14 * fy * 0 + V((0, fy * 6, 0))
            SC.relief(s, hm, d * 2 + ex * (-14 if fy < 0 else 14) + V((0, fy * 6, 0)), d, ex * (1 if fy < 0 else -1), (0, fy, 0), 122, 28, TIMB)
        _dragon(s, d * 122, 0 if sg > 0 else 180, 0.72)
    s.log((0, -8, 70), (0, 8, 70), 16, mat=IRON, seg=14, noise=0, rough=0, bark=0, chamfer=False)
    s.log((0, 0, -10), (0, 0, 26), 16, mat=IRON, seg=10, noise=0)
    return s.finish()


@piece("roof_eave_beam_400")
def _():
    s = new("roof_eave_beam_400")
    s.log((-200, 0, 0), (200, 0, 0), 12, mat=TIMB, seg=8, spacing=80)
    return s.finish()


# ======================= DOORS =======================
def _leaf(name, w, h, mirror=False):
    s = new(name)
    n = int(w // 14)
    bw = w / n
    rr = s.rnd
    for i in range(n):
        s.box(i * bw + 0.4, (i + 1) * bw - 0.4, -4, 4, 0, h - rr.uniform(0, 3), TIMB, 0.9)
    for z in (h * 0.18, h * 0.5, h * 0.82):
        s.box(2, w - 2, 4, 8, z - 8, z + 8, TIMB, 1.0)
    for z in (h * 0.2, h * 0.8):
        s.box(0, w * 0.82, 8, 9.6, z - 5, z + 5, IRON, 0.5)
        s.blob((w * 0.82, 9, z), (6, 3, 6), IRON, sub=1, noise=0.0)
    s.log((w - 14, 14, h * 0.5), (w - 14, 24, h * 0.5), 3, mat=IRON, seg=6, noise=0)
    for z in (h * 0.18, h * 0.5, h * 0.82):
        for k in range(int(w / 18)):
            s.blob((9 + k * 18, 8.6, z), (2.4, 1.4, 2.4), IRON, sub=1, noise=0)
    pw = w - 24
    s.box(10, w - 10, 4, 6.5, h * 0.58, h * 0.92, TIMB, 1.5, plain=True)
    hm = SC.scroll_panel(pw, h * 0.32, seed=61)
    SC.relief(s, hm, (12, 6.5, h * 0.59), (1, 0, 0), (0, 0, 1), (0, 1, 0), pw, h * 0.32, TIMB)

    if mirror:
        s.mirror_x()
    return s.finish()


@piece("door_single_leaf_150")
def _():
    return _leaf("door_single_leaf_150", 150, 246)


@piece("door_hall_leaf_L_130")
def _():
    return _leaf("door_hall_leaf_L_130", 130, 276)


@piece("door_hall_leaf_R_130")
def _():
    return _leaf("door_hall_leaf_R_130", 130, 276, True)


@piece("shutter_leaf_65")
def _():
    s = new("shutter_leaf_65")
    for i in range(5):
        s.box(i * 13 + 0.4, i * 13 + 12.6, -3, 3, 0, 110, TIMB, 0.8)
    for z in (20, 90):
        s.box(1, 64, 3, 6.5, z - 6, z + 6, TIMB, 0.8)
    return s.finish()


# ======================= STAIRS / LADDER =======================
@piece("stair_timber_400")
def _():
    s = new("stair_timber_400")
    for sx in (-70, 70):
        s.log((sx, -200, 0), (sx, 200, 300), 14, mat=TIMB, seg=8, spacing=60)
    n = 12
    for i in range(n):
        y0 = -200 + i * 400 / n
        z = (i + 1) * 300 / n
        s.box(-72, 72, y0 + 1, y0 + 400 / n + 6, z - 8, z, TIMB, 1.2)
    for sx in (-78, 78):
        s.log((sx, -200, 90), (sx, 200, 390), 5, mat=TIMB, seg=6, spacing=100)
        for t in (0.05, 0.35, 0.65, 0.95):
            s.log((sx, -200 + 400 * t, 300 * t), (sx, -200 + 400 * t, 300 * t + 90), 5, mat=TIMB, seg=6, spacing=100)
    return s.finish()


@piece("ladder_300")
def _():
    s = new("ladder_300")
    for sx in (-28, 28):
        s.log((sx, 0, 0), (sx, 0, 320), 6, mat=TIMB, seg=8, spacing=80)
    for i in range(10):
        s.log((-28, 0, 22 + i * 30), (28, 0, 22 + i * 30), 4, mat=TIMB, seg=6, spacing=100)
    return s.finish()


# ======================= PALISADE / GATE =======================
@piece("palisade_400")
def _():
    """Palisade of tight split trunks cut to long points; every third one stands taller with a carved ball cap."""
    s = new("palisade_400")
    rr = s.rnd
    n = 9
    sp = 400 / n
    for i in range(n):
        x = -200 + sp * (i + 0.5)
        tall = i % 3 == 1
        h = rr.uniform(440, 470) if tall else rr.uniform(370, 420)
        o = V((rr.uniform(-1, 1) * 1.5, rr.uniform(-5, 5), 0))
        if tall:
            s.log((x + o.x, o.y, -40), (x + o.x, o.y, h), sp * 0.5 + 0.2, sp * 0.44, mat=TIMB, seg=10, noise=0.05, spacing=80, rough=0.03)
            s.blob((x + o.x, o.y, h + 6), (sp * 0.5, sp * 0.5, 15), TIMB, sub=2, noise=0.05)
            s.log((x + o.x, o.y, h + 16), (x + o.x, o.y, h + 52), 5, 1.2, mat=TIMB, seg=6, noise=0)
        else:
            s.log((x + o.x, o.y, -40), (x + o.x * 1.5, o.y + rr.uniform(-1, 1) * 2, h), sp * 0.5 + 0.2, sp * 0.45, mat=TIMB, seg=10, tip=0.25, noise=0.05, spacing=80, rough=0.03)
    for z in (110, 250):
        s.log((-200, 31, z), (200, 31, z), 9, mat=TIMB, seg=8, spacing=100)
    for x in (-160, 0, 160):
        s.log((x, 31, 80), (x + 24, 31, 280), 5, mat=IRON, seg=6, noise=0)
    for z in (110, 250):
        for i in range(n):
            x = -200 + sp * (i + 0.5)
            s.log((x, 22, z - 5), (x, 22, z + 5), 12.5, mat=WALL, seg=8, noise=0.05, caps=(False, False), chamfer=False)
    s.clamp_x(-200, 200)
    return s.finish()


@piece("palisade_corner")
def _():
    s = new("palisade_corner")
    s.log((0, 0, -50), (0, 0, 478), 32, 28, mat=TIMB, seg=12, spacing=80)
    for z in (70, 150, 250, 340):
        s.log((0, 0, z), (0, 0, z + 6), 33, mat=IRON, seg=12, noise=0)
    s.log((0, 0, 120), (0, 0, 126), 35, mat=IRON, seg=12, noise=0)
    s.log((0, 0, 478), (0, 0, 488), 31, mat=IRON, seg=12, noise=0)
    s.blob((0, 0, 510), (36, 36, 30), TIMB, sub=2, noise=0.04)
    s.log((0, 0, 530), (0, 0, 600), 9, 2, mat=TIMB, seg=8)
    return s.finish()


@piece("palisade_walk_400")
def _():
    s = new("palisade_walk_400")
    rr = s.rnd
    z = 250
    for x in (-180, 0, 180):
        s.log((x, 50, -30), (x, 50, z - 14), 12, mat=TIMB, seg=8, spacing=80)
        s.log((x, 44, z - 100), (x, 140, z - 14), 7, mat=TIMB, seg=6, spacing=60)
    s.log((-200, 50, z - 10), (200, 50, z - 10), 12, mat=TIMB, seg=8, spacing=90)
    s.log((-200, 150, z - 10), (200, 150, z - 10), 12, mat=TIMB, seg=8, spacing=90)
    for i in range(10):
        x0 = -200 + i * 40
        s.box(x0 + 0.4, x0 + 39.6, 36, 164, z - 6 + rr.uniform(-0.2, 0.2), z + 2, TIMB, 0.8)
    for x in (-190, -95, 0, 95, 190):
        s.log((x, 160, z), (x, 160, z + 100), 6, mat=TIMB, seg=6, spacing=100)
    s.log((-200, 160, z + 100), (200, 160, z + 100), 6, mat=TIMB, seg=6, spacing=100)
    s.log((-200, 160, z + 55), (200, 160, z + 55), 5, mat=TIMB, seg=6, spacing=100)
    return s.finish()


@piece("gate_arch_400")
def _():
    s = new("gate_arch_400")
    for sx in (-1, 1):
        s.box(sx * 166 - 34, sx * 166 + 34, -34, 34, -40, 560, TIMB, 4.0, seg=2, chips=0.5, res=90, plain=True)
        for z in (80, 220, 360):
            s.box(sx * 166 - 39, sx * 166 + 39, -39, 39, z, z + 14, IRON if z == 220 else TIMB, 3.0, seg=2)
        hmp = SC.plait(120, 56, 2, seed=33)
        hms = SC.scroll_panel(120, 56, seed=35)
        for sy in (-1, 1):
            for zz, hh in ((250, hmp), (100, hms)):
                if sy < 0:
                    SC.relief(s, hh, (sx * 166 + 28, -34, zz), (0, 0, 1), (-1, 0, 0), (0, -1, 0), 120, 56, TIMB)
                else:
                    SC.relief(s, hh, (sx * 166 - 28, 34, zz), (0, 0, 1), (1, 0, 0), (0, 1, 0), 120, 56, TIMB)
        base = V((sx * 166, 0, 560))
        _dragon(s, base + V((0, 0, 14)), 0 if sx > 0 else 180, 1.05)
        s.blob(base + V((0, 0, 8)), (36, 36, 14), TIMB, sub=2, noise=0.04)
    s.box(-200, 200, -26, 26, 440, 500, TIMB, 3.5, seg=2, chips=0.35, res=120, plain=True)
    s.box(-200, 200, -28, 28, 500, 520, TIMB, 3.0, seg=2, chips=0.3, res=120)
    hm = SC.plait(396, 54, 3, seed=31)
    SC.relief(s, hm, (-198, -26, 443), (1, 0, 0), (0, 0, 1), (0, -1, 0), 396, 54, TIMB)
    SC.relief(s, hm, (198, 26, 443), (-1, 0, 0), (0, 0, 1), (0, 1, 0), 396, 54, TIMB)
    for sy in (-1, 1):
        for k in range(24):
            s.blob((-190 + k * 16.5, sy * 28.5, 520.5), (4.2, 1.8, 4.2), TIMB, sub=1, noise=0.1)
    s.clamp_x(-200, 200)
    return s.finish()


def _gate_leaf(name, mirror):
    s = new(name)
    w, h = 132, 436
    n = 9
    bw = w / n
    rr = s.rnd
    for i in range(n):
        s.box(i * bw + 0.5, (i + 1) * bw - 0.5, -6, 6, 0, h - rr.uniform(0, 4), TIMB, 1.0)
    hm = SC.plait(w - 4, 22, 2, seed=71)
    for z in (60, 220, 380):
        s.box(1, w - 1, 6, 16, z - 12, z + 12, TIMB, 1.2, plain=True)
        SC.relief(s, hm, (2, 16, z - 11), (1, 0, 0), (0, 0, 1), (0, 1, 0), w - 4, 22, TIMB)

    s.box(0, w, 6, 14, 20, 40, TIMB, 1.0)
    s.blob((w - 24, 22, 220), (14, 6, 14), IRON, sub=1, noise=0)

    if mirror:
        s.mirror_x()
    return s.finish()


@piece("gate_leaf_L_132")
def _():
    return _gate_leaf("gate_leaf_L_132", False)


@piece("gate_leaf_R_132")
def _():
    return _gate_leaf("gate_leaf_R_132", True)


# ======================= TOWER (square, stack every 400) =======================
@piece("tower_frame_400")
def _():
    s = new("tower_frame_400")
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.log((sx * 176, sy * 176, -20), (sx * 176, sy * 176, 400), 24, mat=TIMB, seg=10, spacing=100, noise=0.04)
    for z in (0, 200, 400):
        for sg in (-178, 178):
            s.log((-178, sg, z), (178, sg, z), 14, mat=TIMB, seg=8, spacing=120)
            s.log((sg, -178, z), (sg, 178, z), 14, mat=TIMB, seg=8, spacing=120)
    for sg in (-178, 178):
        s.log((-178, sg, 0), (178, sg, 200), 9, mat=TIMB, seg=6, spacing=120)
        s.log((178, sg, 0), (-178, sg, 200), 9, mat=TIMB, seg=6, spacing=120)
        s.log((sg, -178, 200), (sg, 178, 400), 9, mat=TIMB, seg=6, spacing=120)
        s.log((sg, 178, 200), (sg, -178, 400), 9, mat=TIMB, seg=6, spacing=120)
    return s.finish()


@piece("tower_cabin_400")
def _():
    s = new("tower_cabin_400")
    R = 15.0
    s.box(-200, 200, -200, 200, 0, 8, TIMB, 0)
    for i in range(13):
        zc = R + i * 30
        for sg in (-1, 1):
            slit = 150 < zc < 240 and True
            if slit:
                s.log((-185, sg * 185, zc), (-8, sg * 185, zc), R, mat=WALL, seg=10, spacing=60)
                s.log((8, sg * 185, zc), (185, sg * 185, zc), R, mat=WALL, seg=10, spacing=60)
                s.log((sg * 185, -185, zc), (sg * 185, -8, zc), R, mat=WALL, seg=10, spacing=60)
                s.log((sg * 185, 8, zc), (sg * 185, 185, zc), R, mat=WALL, seg=10, spacing=60)
            else:
                s.log((-185, sg * 185, zc), (185, sg * 185, zc), R, mat=WALL, seg=10, spacing=60)
                s.log((sg * 185, -185, zc), (sg * 185, 185, zc), R, mat=WALL, seg=10, spacing=60)
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.log((sx * 190, sy * 190, -20), (sx * 190, sy * 190, 400), 26, mat=TIMB, seg=10, spacing=100)
    return s.finish()


@piece("tower_platform_400")
def _():
    s = new("tower_platform_400")
    rr = s.rnd
    for k in range(3):
        s.log((-200, -150 + k * 150, -24), (200, -150 + k * 150, -24), 13, mat=TIMB, seg=8, spacing=100)
    for i in range(20):
        y0 = -200 + i * 20 + 0.35
        s.box(-200, 200, y0, y0 + 19.3, -10 + rr.uniform(-0.2, 0.2), 0, TIMB, 0.9, res=150, chips=0.15)
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.log((sx * 186, sy * 186, -40), (sx * 186, sy * 186, 130), 18, mat=TIMB, seg=10, spacing=80)
    for i in range(1, 4):
        t = -186 + i * 124
        for sg in (-186, 186):
            s.log((t, sg, 0), (t, sg, 100), 6, mat=TIMB, seg=6, spacing=100)
            s.log((sg, t, 0), (sg, t, 100), 6, mat=TIMB, seg=6, spacing=100)
    for z in (55, 110):
        for sg in (-186, 186):
            s.log((-186, sg, z), (186, sg, z), 7, mat=TIMB, seg=6, spacing=100)
            s.log((sg, -186, z), (sg, 186, z), 7, mat=TIMB, seg=6, spacing=100)
    # round shields hung on the parapet, painted in the Uron colours
    for sg in (-186, 186):
        o = -1 if sg < 0 else 1
        for k in range(4):
            t = -140 + k * 93
            for ax in (0, 1):
                if ax == 0:
                    a_, b_ = (t, sg + o * 9, 84), (t, sg + o * 14, 84)
                else:
                    a_, b_ = (sg + o * 9, t, 84), (sg + o * 14, t, 84)
                s.log(a_, b_, 31, mat=WALL if k % 2 else PAINT, seg=16, noise=0, rough=0, bark=0, chamfer=False)
                s.log(b_, (b_[0] + (o * 3 if ax else 0), b_[1] + (o * 3 if not ax else 0), 84), 9, mat=IRON, seg=10, noise=0, rough=0, bark=0, chamfer=False)
    return s.finish()


@piece("tower_roof_400")
def _():
    """Bell roof: a flatter skirt that flares out, then a steep spire, scale shingles with painted rows,
    and curled claws at the four corners."""
    s = new("tower_roof_400")
    a0, z0 = 256.0, 0.0      # skirt outer edge
    a1, z1 = 190.0, 105.0    # kink
    h = 335.0                # spire top
    prof = [(a0, z0), (a1, z1), (0.0, h)]
    # solid underlay: two stacked frustums
    def ring(a, z):
        return [s.bm.verts.new(q) for q in [(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z)]]
    r0, r1, r2 = ring(a0, z0), ring(a1, z1), [s.bm.verts.new((0, 0, h))]
    for i in range(4):
        j = (i + 1) % 4
        s._face([r0[i], r0[j], r1[j], r1[i]], TIMB)
        s._face([r1[i], r1[j], r2[0]], TIMB)
    s._face(r0[::-1], TIMB)
    for k in range(4):
        rot = Matrix.Rotation(k * math.pi / 2, 3, "Z")
        for (ya, za), (yb, zb), seed in (((a0, z0), (a1, z1), 21), ((a1, z1), (0.0, h), 31)):
            dy, dz = ya - yb, zb - za
            Ls = math.hypot(dy, dz)
            angs = math.atan2(dz, dy)
            ex = rot @ V((1, 0, 0))
            es = rot @ V((0, math.cos(angs), math.sin(angs)))
            nm = rot @ V((0, -math.sin(angs), math.cos(angs)))
            origin = rot @ V((0, -ya, za))
            wa, wb = ya, yb
            scale_field(s, origin, ex, es, nm, Ls - 2, lambda sd, wa=wa, wb=wb, Ls=Ls: 2 * (wa + (wb - wa) * sd / Ls) - 4, course=16, w=19, seed=seed + k, paint_every=0, style="plank")
        # hip beam with a curled claw at its foot
        c = rot @ V((-a0, -a0, z0))
        s.log(c + V((0, 0, 4)), rot @ V((-a1, -a1, z1 + 3)), 9, 7, mat=TIMB, seg=8, spacing=80)
        s.log(rot @ V((-a1, -a1, z1 + 3)), V((0, 0, h + 2)), 7, 5, mat=TIMB, seg=8, spacing=80)
        outd = (rot @ V((-1, -1, 0))).normalized()
        pts = []
        for i in range(18):
            t = i / 17
            ang = -0.4 + t * 3.6
            rad = 28 * (1 - t * 0.7)
            pts.append(c + outd * (math.sin(ang) * rad + 6) + V((0, 0, 10 + (1 - math.cos(ang)) * rad)))
        s.tube(pts, [6.0 - 4.0 * i / 17 for i in range(18)], TIMB, seg=6, noise=0.0, bark=0.0, rough=0.0)
    s.log((0, 0, h), (0, 0, h + 80), 11, 2, mat=TIMB, seg=8)
    s.log((0, 0, h + 8), (0, 0, h + 20), 18, mat=PAINT, seg=10, noise=0, rough=0, bark=0, chamfer=False)
    s.blob((0, 0, h + 18), (22, 22, 9), IRON, sub=1, noise=0)
    return s.finish()


# ======================= DOCK / WATER =======================
@piece("dock_deck_400")
def _():
    s = new("dock_deck_400")
    rr = s.rnd
    for sy in (-80, 80):
        s.log((-200, sy, -34), (200, sy, -34), 17, mat=TIMB, seg=8, spacing=80)
    n = 18
    w = 400 / n
    for i in range(n):
        x0 = -200 + i * w + 0.5
        s.box(x0, x0 + w - 1.0, -125, 125, -10 + rr.uniform(-0.2, 0.2), 0, TIMB, 1.0, res=130, chips=0.2)
    return s.finish()


@piece("dock_pile_pair")
def _():
    s = new("dock_pile_pair")
    for sy in (-100, 100):
        s.log((0, sy, -260), (0, sy, 70), 20, 17, mat=TIMB, seg=10, spacing=80, noise=0.05)
        s.log((0, sy, 30), (0, sy, 36), 21, mat=IRON, seg=10, noise=0)
    s.log((0, -100, 10), (0, 100, 10), 14, mat=TIMB, seg=8, spacing=100)
    return s.finish()


@piece("dock_ramp_400")
def _():
    s = new("dock_ramp_400")
    rr = s.rnd
    for sy in (-80, 80):
        s.log((-200, sy, -34), (200, sy, -134), 16, mat=TIMB, seg=8, spacing=80)
    d = V((math.cos(math.atan2(100, 400)), 0, -math.sin(math.atan2(100, 400))))
    ang = math.atan2(100, 400)
    ex, ey, ez = V((math.cos(ang), 0, -math.sin(ang))), V((0, 1, 0)), V((math.sin(ang), 0, math.cos(ang)))
    for i in range(16):
        x = -194 + i * 25
        z = -10 - (x + 200) * 0.25
        s.obox((x, 0, z), (23.6, 250, 8), (ex, ey, ez), TIMB, 0.7)
    return s.finish()


@piece("dock_mooring_post")
def _():
    s = new("dock_mooring_post")
    s.log((0, 0, -60), (0, 0, 120), 20, 17, mat=TIMB, seg=10, spacing=60)
    s.log((0, 0, 120), (0, 0, 135), 17, 5, mat=TIMB, seg=10)
    s.log((0, 0, 95), (0, 0, 100), 22, mat=IRON, seg=10, noise=0)
    # rope coil
    pts = [V((math.cos(a) * 30, math.sin(a) * 30, 22)) for a in [i * math.pi / 8 for i in range(17)]]
    s.tube(pts, [4] * len(pts), WALL, seg=6, noise=0.05, caps=(False, False))
    return s.finish()


@piece("slipway_400")
def _():
    s = new("slipway_400")
    ang = math.atan2(120, 400)
    ex, ey, ez = V((math.cos(ang), 0, -math.sin(ang))), V((0, 1, 0)), V((math.sin(ang), 0, math.cos(ang)))
    for sy in (-150, 0, 150):
        s.log((-200, sy, -20), (200, sy, -140), 18, mat=TIMB, seg=8, spacing=80)
    for i in range(8):
        x = -175 + i * 50
        z = -2 - (x + 200) * 0.3
        s.log(V((x, -170, z + 12)), V((x, 170, z + 12)), 11, mat=TIMB, seg=8, spacing=100)
    return s.finish()


@piece("prop_longship_small")
def _():
    s = new("prop_longship_small")
    s.recalc = False
    N = 24
    K = 11
    outer, inner = [], []
    for i in range(N + 1):
        u = -1 + 2 * i / N
        au = abs(u)
        b = 100 * max(1 - au ** 2.4, 0.0) ** 0.62 + 2.5
        zk = 18 + 85 * au ** 3.2
        zt = 105 + 170 * au ** 4.2
        ro, ri = [], []
        for k in range(K):
            th = -math.pi / 2 + math.pi * k / (K - 1)
            y, f = b * math.sin(th), abs(math.sin(th)) ** 1.5
            ro.append(s.bm.verts.new((u * 400, y, zk + (zt - zk) * f)))
            ri.append(s.bm.verts.new((u * 400, y * 0.93, zk + 5 + (zt - zk - 5) * f)))
        outer.append(ro)
        inner.append(ri)
    for i in range(N):
        for k in range(K - 1):
            s._face([outer[i][k], outer[i + 1][k], outer[i + 1][k + 1], outer[i][k + 1]], TIMB, smooth=True)
            s._face([inner[i][k], inner[i][k + 1], inner[i + 1][k + 1], inner[i + 1][k]], TIMB, smooth=True)
    for i in range(N):
        for k in (0, K - 2):
            a, b = (k, k + 1)
            kk = K - 1 if k else 0
            s._face([outer[i][kk], inner[i][kk], inner[i + 1][kk], outer[i + 1][kk]], TIMB)
    # gunwale rail
    for sg in (-1, 1):
        pts = []
        for i in range(N + 1):
            u = -1 + 2 * i / N
            au = abs(u)
            b = 100 * max(1 - au ** 2.4, 0.0) ** 0.62 + 2.5
            pts.append(V((u * 400, sg * b * 0.97, 105 + 170 * au ** 4.2 + 3)))
        s.tube(pts, [5.5] * len(pts), TIMB, seg=6, noise=0.0, caps=(False, False))
    # overlapping planks (strakes), ribs inside, and the keel
    for sg in (-1, 1):
        for k in range(1, K - 1):
            pts = []
            for i in range(N + 1):
                o = outer[i][k].co if sg < 0 else outer[i][K - 1 - k].co
                nrm = V((0, o.y / max(abs(o.y), 1.0), -0.25)).normalized() if abs(o.y) > 1 else V((0, 0, -1))
                pts.append(V(o) + nrm * 2.4)
            s.tube(pts, [3.6] * len(pts), TIMB, seg=6, noise=0.0, caps=(False, False), bark=0.0)
    for i in range(2, N - 1, 3):
        pts = [V(inner[i][k].co) + V((0, 0, 2.5)) for k in range(K)]
        s.tube(pts, [4.2] * K, TIMB, seg=6, noise=0.0, caps=(False, False), bark=0.0)
    s.tube([V((i / N * 800 - 400, 0, 18 + 85 * abs(-1 + 2 * i / N) ** 3.2 - 3)) for i in range(N + 1)], [8] * (N + 1), TIMB, seg=8, noise=0.0, caps=(False, False), bark=0.0)
    # mast with a striped square sail (red and cream), like the ships in the reference
    s.log((0, 0, 20), (0, 0, 520), 10, 7, mat=TIMB, seg=10, spacing=80)
    s.log((-150, 0, 470), (150, 0, 470), 6, mat=TIMB, seg=8, spacing=80)
    sw_, sh_, sz = 260.0, 280.0, 478.0
    ns = 10
    for i in range(ns):
        xa, xb = -sw_ / 2 + sw_ * i / ns, -sw_ / 2 + sw_ * (i + 1) / ns
        qs = []
        for xx in (xa, xb):
            bulge = 26 * (1 - (xx / (sw_ / 2)) ** 2)
            qs.append([s.bm.verts.new((xx, -bulge * math.sin(math.pi * u), sz - sh_ * u)) for u in (0, 0.25, 0.5, 0.75, 1)])
        for u in range(4):
            s._face([qs[0][u], qs[1][u], qs[1][u + 1], qs[0][u + 1]], PAINT if i % 2 == 0 else CLOTH, smooth=True)
            s._face([qs[0][u], qs[0][u + 1], qs[1][u + 1], qs[1][u]], PAINT if i % 2 == 0 else CLOTH, smooth=True)
    # benches
    for x in (-210, -90, 30, 150):
        s.box(x, x + 26, -92, 92, 68, 76, TIMB, 1.0)
    # shields along the sides
    for sg in (-1, 1):
        for i in range(8):
            u = -0.62 + i * 0.176
            b = 100 * max(1 - abs(u) ** 2.4, 0.0) ** 0.62
            x = u * 400
            s.log((x, sg * (b + 3), 118), (x, sg * (b + 7), 118), 29, mat=WALL, seg=14, noise=0, rough=0, spacing=100)
            s.blob((x, sg * (b + 9), 118), (8, 3, 8), IRON, sub=1, noise=0)
    # prow and stern heads
    for sg in (-1, 1):
        s.log((sg * 400, 0, 270), (sg * 372, 0, 330), 8, 6, mat=TIMB, seg=8, spacing=40)
        s.log((sg * 372, 0, 330), (sg * 348, 0, 372), 6, 5, mat=TIMB, seg=8, spacing=40)
        s.blob((sg * 340, 0, 378), (22, 9, 12), TIMB, sub=2, noise=0.05)
        s.blob((sg * 322, 0, 368), (12, 6, 6), TIMB, sub=1, noise=0.05)
    # mast step and rope coil
    s.log((0, 0, 20), (0, 0, 120), 9, mat=TIMB, seg=8, spacing=60)
    s.transform(None, (0, 0, 0))
    me = s.bm
    import bmesh as _b
    _b.ops.recalc_face_normals(me, faces=me.faces[:])
    s.recalc = False
    return s.finish()


# ======================= INTERIOR AND CLUTTER =======================
@piece("prop_fire_pit")
def _():
    s = new("prop_fire_pit")
    rr = s.rnd
    for i in range(10):
        a = i / 10 * 2 * math.pi
        s.blob((math.cos(a) * 62, math.sin(a) * 62, 6), (24, 20, 20), STONE, sub=2, noise=0.2)
    s.box(-48, 48, -48, 48, 0, 3, IRON, 0)
    for i in range(4):
        a = i * math.pi / 2 + 0.4
        s.log((math.cos(a) * 36, math.sin(a) * 36, 12), (-math.cos(a) * 8, -math.sin(a) * 8, 26), 6, 5, mat=TIMB, seg=8, spacing=40)
    return s.finish()


@piece("prop_table_long")
def _():
    s = new("prop_table_long")
    s.box(-130, 130, -42, 42, 82, 92, TIMB, 1.5)
    for sx in (-100, 100):
        for sy in (-30, 30):
            s.log((sx, sy, 0), (sx, sy, 84), 7, mat=TIMB, seg=8, spacing=60)
        s.box(sx - 4, sx + 4, -40, 40, 28, 38, TIMB, 1)
    s.box(-100, 100, -4, 4, 44, 52, TIMB, 1)
    return s.finish()


@piece("prop_bench_long")
def _():
    s = new("prop_bench_long")
    s.box(-130, 130, -20, 20, 50, 58, TIMB, 1.5)
    for sx in (-100, 100):
        s.box(sx - 5, sx + 5, -16, 16, 0, 52, TIMB, 1.5)
    return s.finish()


@piece("prop_bed_furs")
def _():
    s = new("prop_bed_furs")
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.log((sx * 120, sy * 62, 0), (sx * 120, sy * 62, 55 if sx < 0 else 40), 7, mat=TIMB, seg=8, spacing=60)
    s.box(-125, 125, -62, 62, 28, 36, TIMB, 1.5)
    s.blob((0, 0, 44), (112, 56, 12), WALL, sub=2, noise=0.1, flat_bottom=36)
    s.blob((-95, 0, 54), (28, 36, 10), WALL, sub=2, noise=0.1, flat_bottom=44)
    s.box(-128, -118, -64, 64, 28, 90, TIMB, 1.5)
    return s.finish()


@piece("prop_chest")
def _():
    s = new("prop_chest")
    s.box(-45, 45, -30, 30, 0, 45, TIMB, 2.0)
    s.log((-45, 0, 45), (45, 0, 45), 30, mat=TIMB, seg=12, noise=0, rough=0)
    for x in (-30, 30):
        s.box(x - 3, x + 3, -32, 32, 0, 48, IRON, 0.8)
    s.blob((0, -31, 36), (6, 3, 8), IRON, sub=1, noise=0)
    return s.finish()


@piece("prop_barrel")
def _():
    s = new("prop_barrel")
    n = 14
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        pts = []
        for t in range(0, 7):
            z = t * 85 / 6
            bulge = 33 + 7 * math.sin(math.pi * t / 6)
            pts.append((z, bulge))
        for t in range(6):
            (z0, r0), (z1, r1) = pts[t], pts[t + 1]
            j = s.rnd.uniform(-0.5, 0.5)
            v = [s.bm.verts.new((math.cos(a) * (r + j), math.sin(a) * (r + j), z)) for a, r, z in ((a0, r0, z0), (a1, r0, z0), (a1, r1, z1), (a0, r1, z1))]
            s._face(v, TIMB)
    for zc, zr in ((0.0, 33.0), (85.0, 33.0)):
        cen = s.bm.verts.new((0, 0, zc + (2 if zc else 2) * (-1 if zc else 1)))
        rim = [s.bm.verts.new((math.cos(a) * zr, math.sin(a) * zr, zc)) for a in [2 * math.pi * i / n for i in range(n)]]
        for i in range(n):
            s._face([cen, rim[i], rim[(i + 1) % n]] if zc == 0.0 else [cen, rim[(i + 1) % n], rim[i]], TIMB)
    for z, r in ((10, 35), (30, 38), (58, 38), (76, 35)):
        s.log((0, 0, z), (0, 0, z + 4), r + 1.5, mat=IRON, seg=16, noise=0, rough=0, caps=(False, False))
    return s.finish()


@piece("prop_crate")
def _():
    s = new("prop_crate")
    s.box(-34, 34, -34, 34, 0, 68, TIMB, 1.5)
    for sx in (-34, 34):
        for sy in (-34, 34):
            s.box(sx - 4, sx + 4, sy - 4, sy + 4, 0, 68, TIMB, 1.5)
    for z in (0, 64):
        s.box(-36, 36, -36, 36, z, z + 4, TIMB, 1.0)
    return s.finish()


@piece("prop_firewood_stack")
def _():
    s = new("prop_firewood_stack")
    rr = s.rnd
    for row in range(5):
        n = 7 - (row % 2)
        for i in range(n):
            x = -90 + i * 30 + (15 if row % 2 else 0)
            s.log((x, -28, 12 + row * 25), (x + rr.uniform(-2, 2), 28, 12 + row * 25), 12, mat=TIMB, seg=8, noise=0.1, spacing=60)
    for sx in (-120, 120):
        s.log((sx, -30, -2), (sx + rr.uniform(-3, 3), -30, 90), 6, mat=TIMB, seg=6, spacing=60)
        s.log((sx, 30, -2), (sx, 30, 90), 6, mat=TIMB, seg=6, spacing=60)
    return s.finish()


@piece("prop_shield_rack")
def _():
    s = new("prop_shield_rack")
    for sx in (-110, 110):
        s.log((sx, 0, 0), (sx, 0, 160), 9, mat=TIMB, seg=8, spacing=60)
    s.log((-110, 0, 150), (110, 0, 150), 7, mat=TIMB, seg=8, spacing=80)
    s.log((-110, 0, 60), (110, 0, 60), 7, mat=TIMB, seg=8, spacing=80)
    for i in range(4):
        x = -80 + i * 54
        s.log((x, -10, 108), (x, -15, 108), 28, mat=WALL, seg=14, noise=0, rough=0, spacing=100)
        s.blob((x, -17, 108), (8, 3, 8), IRON, sub=1, noise=0)
    return s.finish()


@piece("prop_drying_rack")
def _():
    s = new("prop_drying_rack")
    for sx in (-100, 100):
        s.log((sx, -40, 0), (sx, 0, 190), 8, mat=TIMB, seg=8, spacing=70)
        s.log((sx, 40, 0), (sx, 0, 190), 8, mat=TIMB, seg=8, spacing=70)
    s.log((-115, 0, 188), (115, 0, 188), 7, mat=TIMB, seg=8, spacing=80)
    for i in range(6):
        x = -80 + i * 32
        s.log((x, 0, 184), (x, 2, 120), 7, 3, mat=WALL, seg=6, spacing=40, noise=0.1)
    return s.finish()


@piece("prop_rune_stone")
def _():
    s = new("prop_rune_stone")
    s.blob((0, 0, 110), (42, 22, 125), STONE, sub=3, noise=0.12, flat_bottom=-20)
    return s.finish()


@piece("prop_bear_totem")
def _():
    s = new("prop_bear_totem")
    s.log((0, 0, -40), (0, 0, 460), 27, 24, mat=TIMB, seg=12, spacing=70, noise=0.04)
    # bear head near the top
    s.blob((0, -18, 420), (36, 32, 30), TIMB, sub=3, noise=0.05)
    s.blob((0, -48, 405), (18, 20, 16), TIMB, sub=2, noise=0.05)
    s.blob((0, -62, 408), (6, 5, 5), IRON, sub=1, noise=0)
    for sx in (-1, 1):
        s.blob((sx * 28, -10, 450), (10, 8, 10), TIMB, sub=2, noise=0.05)
        s.blob((sx * 17, -44, 428), (5, 5, 5), IRON, sub=1, noise=0)
        s.log((sx * 20, 0, 300), (sx * 80, -6, 240), 12, 8, mat=TIMB, seg=8, spacing=40)
        s.log((sx * 80, -6, 240), (sx * 90, -6, 195), 8, 3, mat=TIMB, seg=8, spacing=40)
    for z in (60, 140, 220, 300):
        s.log((0, 0, z), (0, 0, z + 14), 30, mat=TIMB, seg=12, noise=0.06)
    s.log((0, 0, 200), (0, 0, 206), 31, mat=IRON, seg=12, noise=0, rough=0)
    return s.finish()


@piece("prop_well_stone")
def _():
    s = new("prop_well_stone")
    for i in range(12):
        a = i / 12 * 2 * math.pi
        for z in (14, 44):
            s.blob((math.cos(a + z * 0.01) * 62, math.sin(a + z * 0.01) * 62, z), (23, 21, 17), STONE, sub=2, noise=0.18)
    for sx in (-1, 1):
        s.log((sx * 70, 0, 0), (sx * 70, 0, 170), 8, mat=TIMB, seg=8, spacing=60)
    s.log((-80, 0, 168), (80, 0, 168), 7, mat=TIMB, seg=8, spacing=80)
    s.log((0, 0, 100), (0, 0, 164), 1.5, mat=WALL, seg=4, spacing=60, noise=0)
    s.log((-14, 0, 94), (14, 0, 94), 14, mat=TIMB, seg=10, noise=0.04, spacing=60)
    return s.finish()


@piece("fence_rail_400")
def _():
    s = new("fence_rail_400")
    rr = s.rnd
    for x in (-200, 0, 200):
        s.log((x, 0, -30), (x, 0, 125), 10, 9, mat=TIMB, seg=8, spacing=60, tip=0.0)
    for z in (50, 95):
        s.log((-200, 12, z), (200, 12, z + rr.uniform(-3, 3)), 7, mat=TIMB, seg=8, spacing=80)
    s.clamp_x(-200, 200)
    return s.finish()


@piece("prop_banner_pole")
def _():
    s = new("prop_banner_pole")
    s.log((0, 0, 0), (0, 0, 520), 11, 8, mat=TIMB, seg=8, spacing=80)
    s.log((0, 0, 470), (70, 0, 470), 5, mat=TIMB, seg=6, spacing=80)
    s.blob((0, 0, 530), (12, 12, 20), IRON, sub=2, noise=0)
    # cloth: one hanging panel (separate boxes touched face to face, which Unreal's importer dropped)
    s.obox((36, 0, 395), (60, 2.5, 140), None, CLOTH, 0.3)
    return s.finish()


@piece("prop_brazier")
def _():
    s = new("prop_brazier")
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.log((sx * 18, sy * 18, 0), (sx * 7, sy * 7, 82), 3.5, mat=IRON, seg=6, spacing=60, noise=0)
    s.log((0, 0, 82), (0, 0, 98), 34, 40, mat=IRON, seg=14, noise=0, rough=0)
    s.blob((0, 0, 97), (30, 30, 6), STONE, sub=2, noise=0.2)
    return s.finish()


@piece("prop_chimney_stone")
def _():
    """Tall stacked-stone chimney with a corbelled cap."""
    s = new("prop_chimney_stone")
    rr = s.rnd
    z = 0.0
    while z < 400:
        h = rr.uniform(15, 24)
        taper = 1 - z / 1400
        w = 74 * taper
        x = -w / 2
        row = []
        while x < w / 2 - 3:
            bw = rr.uniform(20, 34)
            if w / 2 - (x + bw) < 12:
                bw = w / 2 - x
            for sy in (-1, 1):
                s.box(x + 0.6, x + bw - 0.6, sy * (w / 2 - 8) - 8, sy * (w / 2 - 8) + 8, z + 0.6, z + h - 0.6, STONE, 2.4, seg=2, chips=0.5, res=90, lump=0.8)
            x += bw
        for sx_ in (-1, 1):
            s.box(sx_ * (w / 2 - 8) - 8, sx_ * (w / 2 - 8) + 8, -w / 2 + 14, w / 2 - 14, z + 0.6, z + h - 0.6, STONE, 2.4, seg=2, chips=0.5, res=90, lump=0.8)
        z += h
    s.box(-46, 46, -46, 46, 400, 420, STONE, 4.0, seg=2, chips=0.5, res=60, lump=1.0)
    s.box(-38, 38, -38, 38, 420, 440, STONE, 4.0, seg=2, chips=0.5, res=60)
    s.box(-22, 22, -22, 22, 440, 452, IRON, 2.0)
    return s.finish()


@piece("prop_awning_striped")
def _():
    """Market awning: striped cloth on a timber frame."""
    s = new("prop_awning_striped")
    for sx in (-1, 1):
        s.log((sx * 150, 60, -20), (sx * 150, 60, 200), 7, mat=TIMB, seg=8, spacing=80)
        s.log((sx * 150, -60, -20), (sx * 150, -60, 150), 7, mat=TIMB, seg=8, spacing=80)
    s.log((-160, 60, 198), (160, 60, 198), 6, mat=TIMB, seg=8, spacing=100)
    s.log((-160, -60, 148), (160, -60, 148), 6, mat=TIMB, seg=8, spacing=100)
    ns = 12
    sw_ = 320.0 / ns
    for i in range(ns):
        xa, xb = -160 + i * sw_, -160 + (i + 1) * sw_
        m = PAINT if i % 2 == 0 else CLOTH
        rows = []
        for xx in (xa, xb):
            rows.append([s.bm.verts.new((xx, 62 - 124 * u, 200 - 52 * u - 10 * math.sin(math.pi * u))) for u in (0, 0.33, 0.66, 1)])
        for u in range(3):
            s._face([rows[0][u], rows[1][u], rows[1][u + 1], rows[0][u + 1]], m, smooth=True)
            s._face([rows[0][u], rows[0][u + 1], rows[1][u + 1], rows[1][u]], m, smooth=True)
        s.blob(((xa + xb) / 2, -64, 148 - 6), (sw_ * 0.45, 2.5, 9), m, sub=1, noise=0.05)
    return s.finish()
