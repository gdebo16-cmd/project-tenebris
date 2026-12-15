"""Every Uron kit piece. Each @piece function builds one mesh. Grid = 400 cm. Pivot = ground centre.

Wall pieces: centre line on the cell EDGE (y=0), 400 long along x, 300 tall, 30 thick (log rows).
Roof pieces: one 400x400 cell; eave at y=-200 (meets the wall line), ridge at y=+200.
Tower, floor, palisade pieces: centred in their cell.
"""
import math
from mathutils import Vector as V, Matrix
from uron_lib import *

PIECES = {}
RISE = 340.0          # roof rise over a 400 run: steep, about 40 degrees (Uron roofs are tall)
SLOPE = RISE / 400.0
TH = math.atan(SLOPE)
ROOF_BASE = 300.0     # underside of roof at the wall line


def piece(name):
    def deco(fn):
        PIECES[name] = fn
        return fn
    return deco


def new(name):
    return Piece(name)


# ======================= WALLS (Uron stave walls) =======================
# From the ground up: a carved sill beam, upright staves, a mid rail, and a deep carved frieze with
# woven knotwork, painted roundels and a toothed top plate. Corner posts are bear pillars.
def _brace(s, x, z, sx, size=34):
    """Knee brace: a triangle of carved timber in the corner between a post and the lintel."""
    for sy in (-1, 1):
        pts = [(x, z), (x + sx * size, z), (x, z - size)]
        a = [s.bm.verts.new((px, sy * 16, pz)) for px, pz in pts]
        b = [s.bm.verts.new((px, sy * 16 + sy * 5, pz)) for px, pz in pts]
        for i in range(3):
            j = (i + 1) % 3
            s._face([a[i], a[j], b[j], b[i]], TIMB)
        s._face(a, TIMB)
        s._face(b[::-1], TIMB)


def _wall(name, opening=None, frame=True, bars=0):
    s = new(name)
    rr = s.rnd
    ZS, ZT = 30.0, 244.0                     # staves run from the sill to the frieze
    xo = opening
    # sill beam
    s.box(-200, 200, -17, 17, 0, 32, TIMB, 3.2, seg=2, chips=0.35, res=100)
    # staves
    n = 18
    sw = 400.0 / n
    for i in range(n):
        xa, xb = -200 + i * sw + 0.6, -200 + (i + 1) * sw - 0.6
        zt = ZT
        zb = ZS
        if xo:
            x0, x1, z0, z1 = xo
            if xb > x0 and xa < x1:
                if z0 > 0:
                    # under a window: stave stops at the sill; above it, a short one under the frieze
                    s.box(xa, xb, -9 + rr.uniform(-1, 1), 9, zb, z0 - 6, WALL, 1.6, seg=2, chips=0.3)
                zb = z1 + 24
                if zb >= zt - 10:
                    continue
        s.box(xa, xb, -9 + rr.uniform(-1.2, 1.2), 9 + rr.uniform(-1, 1), zb, zt - rr.uniform(0, 3), WALL, 2.0, seg=2, chips=0.5, res=90)
    # core behind the staves, so nothing can be seen through the gaps
    if xo:
        x0, x1, z0, z1 = xo
        s.box(-200, x0, -6, 6, 20, 250, WALL, 0)
        s.box(x1, 200, -6, 6, 20, 250, WALL, 0)
        s.box(x0, x1, -6, 6, z1, 250, WALL, 0)
        if z0 > 0:
            s.box(x0, x1, -6, 6, 20, z0, WALL, 0)
    else:
        s.box(-200, 200, -6, 6, 20, 250, WALL, 0)
    # mid rail (broken by the opening)
    segs = [(-200, 200)]
    if xo and xo[2] < 160 < xo[3]:
        segs = [(-200, xo[0] - 14), (xo[1] + 14, 200)]
    for a_, b_ in segs:
        s.box(a_, b_, -13, 13, 126, 142, TIMB, 2.0, seg=2, chips=0.3, res=110)
        for k in range(int((b_ - a_) / 40)):
            xx = a_ + 20 + k * 40
            s.blob((xx, -13.5, 134), (2.8, 1.4, 2.8), IRON, sub=1, noise=0)
    # frieze: deep carved band with interlace and painted roundels
    s.box(-200, 200, -15, 15, 244, 296, TIMB, 3.0, seg=2, chips=0.3, res=110)
    s.box(-200, 200, -17, 17, 296, 306, TIMB, 2.4, seg=2, chips=0.3, res=110)
    for sy in (-1, 1):
        knot_band(s, -192, 192, sy * 15, 270, "x", amp=8.5, lam=32, side=sy, mat=TIMB, phase=0.7)
        for xx in range(-160, 161, 80):
            if xo and xo[0] - 10 < xx < xo[1] + 10 and sy:
                continue
            s.log((xx, sy * 17.5, 270), (xx, sy * 19.5, 270), 12, mat=PAINT, seg=12, noise=0.0, rough=0.0, bark=0.0, chamfer=False)
            s.blob((xx, sy * 20.5, 270), (4.5, 1.5, 4.5), IRON, sub=1, noise=0)
        for k in range(30):
            s.blob((-195 + k * 13.5, sy * 17.5, 300.5), (3.6, 1.6, 3.5), TIMB, sub=1, noise=0.1)    # carved teeth
    # opening frame
    if xo:
        x0, x1, z0, z1 = xo
        if frame:
            for sx_, xe in ((-1, x0), (1, x1)):
                px = xe - 8 if sx_ < 0 else xe + 8
                s.box(px - 9, px + 9, -19, 19, z0, z1 + 22, TIMB, 2.8, seg=2, chips=0.35, res=100)
                for sy in (-1, 1):
                    for zz in range(int(z0) + 30, int(z1) + 10, 54):
                        s.blob((px, sy * 19.5, zz), (5.5, 1.5, 9), PAINT, sub=1, noise=0.05)
            s.box(x0 - 18, x1 + 18, -21, 21, z1, z1 + 24, TIMB, 3.0, seg=2, chips=0.35, res=110)
            for sy in (-1, 1):
                knot_band(s, x0 - 8, x1 + 8, sy * 21, z1 + 12, "x", amp=5.0, lam=22, r=1.9, side=sy, mat=TIMB, phase=1.3)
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
    return _wall("wall_log_window_400", (-65, 65, 120, 214), bars=2)


@piece("wall_log_slit_400")
def _():
    return _wall("wall_log_slit_400", (-8, 8, 110, 230), frame=False)


@piece("post_corner")
def _():
    """A bear pillar: flared foot, painted bands, claw marks, a carved bear head on top."""
    s = new("post_corner")
    s.warp_amp = 0.5
    s.blob((0, 0, 0), (34, 34, 26), TIMB, sub=2, noise=0.1)
    s.log((0, 0, -30), (0, 0, 318), 23, 19, mat=TIMB, seg=14, noise=0.04, spacing=50)
    for z, r in ((70, 24.5), (240, 21)):
        s.log((0, 0, z), (0, 0, z + 14), r, mat=PAINT, seg=14, noise=0, rough=0, bark=0, chamfer=False)
        s.log((0, 0, z + 14), (0, 0, z + 19), r + 1.5, mat=IRON, seg=14, noise=0, rough=0, bark=0, chamfer=False)
    for k in range(3):
        x = -9 + k * 9
        s.log((x, -19.5, 120), (x + 2, -20.5, 195), 2.3, 1.0, mat=TIMB, seg=5, noise=0, caps=(True, False), bark=0, chamfer=False)
    s.log((0, 0, 316), (0, 0, 326), 24, mat=IRON, seg=14, noise=0, rough=0, bark=0, chamfer=False)
    bear_head(s, (0, 0, 352), 0.82, TIMB, face=(0, -1, 0))
    return s.finish()


@piece("post_gable_tall")
def _():
    s = new("post_gable_tall")
    s.log((0, 0, -30), (0, 0, 640), 20, 16, mat=TIMB, seg=12, spacing=60)
    for z in (120, 300, 480):
        s.log((0, 0, z), (0, 0, z + 12), 21, mat=PAINT, seg=12, noise=0, rough=0, bark=0, chamfer=False)
    bear_head(s, (0, 0, 676), 0.7, TIMB, face=(0, -1, 0))
    return s.finish()


def _gable(name, flip):
    """Stave gable: upright staves under the roof line, a carved barge board with interlace and teeth."""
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
        s.box(xa, xb, -9, 9, 306, top, WALL, 1.8, seg=2, chips=0.4, res=100)
    s.box(-200, 200, -6, 6, 300, 305, WALL, 0)
    pts = [(-200, 300), (200, 300), (200, 300 + RISE - 14)]
    a = [s.bm.verts.new((x, -6, z)) for x, z in pts]
    b = [s.bm.verts.new((x, 6, z)) for x, z in pts]
    for i in range(3):
        j = (i + 1) % 3
        s._face([a[i], a[j], b[j], b[i]], WALL)
    s._face(a, WALL)
    s._face(b[::-1], WALL)
    ex = V((math.cos(ang), 0, math.sin(ang)))
    ez = V((-math.sin(ang), 0, math.cos(ang)))
    L = math.hypot(400, RISE)
    mid = V((0, 0, 300 + RISE / 2))
    s.obox(mid - ez * 12, (L - 4, 36, 30), (ex, V((0, 1, 0)), ez), TIMB, 3.0, seg=2, chips=0.35, res=120)
    for sy in (-1, 1):
        pts = []
        N = int(L / 3)
        for i in range(N + 1):
            t = i / N
            u = -L / 2 + 6 + (L - 12) * t
            ang2 = 2 * math.pi * (u + L / 2) / 34.0
            for k in (0, 1):
                pass
            pts.append((u, ang2))
        for k in range(2):
            line = []
            for u, ang2 in pts:
                ph = ang2 + k * math.pi
                pos = mid - ez * 12 + ex * u + ez * (7.5 * math.sin(ph)) + V((0, sy * (18.5 + 2.0 * math.cos(ph)), 0))
                line.append(pos)
            s.tube(line, [2.2] * len(line), TIMB, seg=6, noise=0.0, bark=0.0, rough=0.0)
        for kk in range(11):
            t = (kk + 0.5) / 11
            u = -L / 2 + L * t
            pos = mid - ez * 31 + ex * u + V((0, sy * 6, 0))
            s.blob(pos, (7, 3, 12), TIMB, sub=1, noise=0.1)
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
    scale_field(s, origin, ex, es, nrm, length, lambda sd: 400, course=14, w=26, seed=5)
    return s.finish()


@piece("roof_ridge_400")
def _():
    """Ridge beam with a crest of carved teeth (bear-tooth comb) and painted collars."""
    s = new("roof_ridge_400")
    zr = _surface_z(200)
    s.log((-200, 0, zr + 12), (200, 0, zr + 12), 21, mat=TIMB, seg=10, noise=0.04, spacing=50)
    for k in range(16):
        x = -187 + k * 25
        h = 38 + (10 if k % 2 else 0)
        s.log((x, 0, zr + 24), (x, 0, zr + 24 + h), 8.5, 1.5, mat=PAINT if k % 4 == 1 else TIMB, seg=6, noise=0.06, caps=(False, False), chamfer=False)
        s.blob((x, 0, zr + 22), (11, 11, 6), TIMB, sub=1, noise=0.1)
    for x in (-100, 100):
        s.log((x, 0, zr + 12), (x + 12, 0, zr + 12), 23, mat=PAINT, seg=10, noise=0, rough=0, bark=0, chamfer=False)
    for dx in (-195, 195):
        s.obox((dx, 0, zr - 6), (10, 60, 30), None, TIMB, 2.0, seg=2)
    s.clamp_x(-200, 200)
    return s.finish()


@piece("roof_finial_horns")
def _():
    """Crossed carved boards ending in curled claws, a painted roundel where they cross."""
    s = new("roof_finial_horns")
    s.warp_amp = 0.4
    for sg in (-1, 1):
        a = math.radians(32)
        d = V((sg * math.sin(a), 0, math.cos(a)))
        ex = V((math.cos(a), 0, -sg * math.sin(a)))
        s.obox(d * 78, (26, 9, 170), (ex, V((0, 1, 0)), d), TIMB, 2.6, seg=2, chips=0.35)
        # curled claw at the tip
        tip = d * 163
        pts = []
        for i in range(26):
            t = i / 25
            ang = math.pi * 1.0 + t * 4.2
            rad = 22 * (1 - t * 0.78)
            pts.append(tip + V((sg * (math.cos(ang) * rad + 22 - 0), 0, math.sin(ang) * rad + 6)))
        s.tube(pts, [5.5 - 3.8 * i / 25 for i in range(26)], TIMB, seg=6, noise=0.0, bark=0.0, rough=0.0)
        for kk in range(4):
            s.blob(d * (40 + kk * 32) + ex * 0, (5.5, 5.5, 3), PAINT, sub=1, noise=0.05)
    s.log((0, -5, 70), (0, 6, 70), 24, mat=PAINT, seg=16, noise=0, rough=0, bark=0, chamfer=False)
    s.log((0, 6, 70), (0, 10, 70), 10, mat=IRON, seg=10, noise=0, rough=0, bark=0, chamfer=False)
    s.log((0, 0, -10), (0, 0, 30), 15, mat=IRON, seg=10, noise=0)
    s.log((0, 0, 28), (0, 0, 56), 11, 3, mat=TIMB, seg=8)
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
    s.box(0, 7, 4, 7.4, 6, h - 6, PAINT, 1.0)
    s.log((w * 0.5, 4, h * 0.66), (w * 0.5, 7.6, h * 0.66), min(w * 0.3, 34), mat=PAINT, seg=16, noise=0, rough=0, bark=0, chamfer=False)
    s.blob((w * 0.5, 8, h * 0.66), (8, 3, 8), IRON, sub=1, noise=0)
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
    """Palisade of split trunks: every third one carries a carved bear face, the rest are cut to claw points."""
    s = new("palisade_400")
    rr = s.rnd
    n = 9
    sp = 400 / n
    for i in range(n):
        x = -200 + sp * (i + 0.5)
        h = rr.uniform(370, 440)
        o = V((rr.uniform(-1, 1) * 1.5, rr.uniform(-5, 5), 0))
        top = i % 3 == 1
        if top:
            s.log((x + o.x, o.y, -40), (x + o.x, o.y, h), sp * 0.5 + 0.2, sp * 0.46, mat=TIMB, seg=10, noise=0.05, spacing=80, rough=0.03)
            bear_head(s, (x + o.x, o.y - 2, h + 22), 0.34, TIMB, face=(0, -1, 0))
        else:
            s.log((x + o.x, o.y, -40), (x + o.x * 1.5, o.y + rr.uniform(-1, 1) * 2, h), sp * 0.5 + 0.2, sp * 0.45, mat=TIMB, seg=10, tip=0.2, noise=0.05, spacing=80, rough=0.03)
        # painted collar below the top on every log, alternating red and ochre rows of the same band
        zc = h - 52 if not top else h - 30
        s.log((x, o.y, zc), (x, o.y, zc + 12), sp * 0.5 + 1.2, mat=PAINT, seg=10, noise=0, rough=0, bark=0, chamfer=False)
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
    bear_head(s, (0, 0, 528), 0.95, TIMB, face=(0, -1, 0))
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
        s.log((sx * 166, 0, -40), (sx * 166, 0, 560), 34, 30, mat=TIMB, seg=12, spacing=70, noise=0.04)
        for z in (80, 220, 360):
            s.log((sx * 166, 0, z), (sx * 166, 0, z + 14), 36, mat=PAINT if z != 220 else IRON, seg=12, noise=0, rough=0, bark=0, chamfer=False)
        s.log((sx * 166, 0, 556), (sx * 166, 0, 568), 34, mat=IRON, seg=12, noise=0, rough=0, bark=0, chamfer=False)
        bear_head(s, (sx * 166, 0, 618), 1.05, TIMB, face=(0, -1, 0))
        for k in range(3):
            s.log((sx * 166 - 10 + k * 10, -33, 300), (sx * 166 - 8 + k * 10, -34, 400), 2.4, 1.0, mat=TIMB, seg=5, noise=0, caps=(True, False), bark=0, chamfer=False)
    s.box(-200, 200, -22, 22, 440, 500, TIMB, 3.5, seg=2, chips=0.35, res=120)
    s.box(-200, 200, -24, 24, 500, 520, TIMB, 3.0, seg=2, chips=0.3, res=120)
    for sy in (-1, 1):
        knot_band(s, -150, 150, sy * 22, 470, "x", amp=11, lam=44, r=3.0, side=sy, mat=TIMB, phase=0.5)
        for k in range(24):
            s.blob((-190 + k * 16.5, sy * 24.5, 520.5), (4.2, 1.8, 4.2), TIMB, sub=1, noise=0.1)
    # trophy: a painted bear skull-shield over the gap
    s.log((0, -24, 478), (0, -28, 478), 26, mat=PAINT, seg=16, noise=0, rough=0, bark=0, chamfer=False)
    bear_head(s, (0, -40, 480), 0.42, TIMB, face=(0, -1, 0))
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
    for z in (60, 220, 380):
        s.box(1, w - 1, 6, 16, z - 12, z + 12, TIMB, 1.2)
    for z in (62, 222, 382):
        s.box(0, w * 0.9, 16, 18, z - 8, z + 8, IRON, 0.6)
    s.box(0, w, 6, 14, 20, 40, TIMB, 1.0)
    s.blob((w - 24, 22, 220), (14, 6, 14), IRON, sub=1, noise=0)
    for z in (60, 220, 380):
        for k in range(7):
            s.blob((10 + k * 19, 16.5, z), (3.2, 1.8, 3.2), IRON, sub=1, noise=0)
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
            scale_field(s, origin, ex, es, nm, Ls - 2, lambda sd, wa=wa, wb=wb, Ls=Ls: 2 * (wa + (wb - wa) * sd / Ls) - 4, course=14, w=26, seed=seed + k)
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
    s.log((0, 0, -30), (0, 0, 520), 11, 8, mat=TIMB, seg=8, spacing=80)
    s.log((0, 0, 470), (70, 0, 470), 5, mat=TIMB, seg=6, spacing=80)
    s.blob((0, 0, 530), (12, 12, 20), IRON, sub=2, noise=0)
    # cloth
    for i in range(6):
        s.obox((i * 10 + 6, 0, 395 - i * 0.0), (10, 2.5, 140), None, ROOF, 0.3)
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
