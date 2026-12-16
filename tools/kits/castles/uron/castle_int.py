"""Uron castle: INTERIOR pieces (jarl's hall, lofts, stairs). Cell 400, storey 300, floor top at z=0.

Walls run along x with the centre line on y=0; the ROOM side is +y (rotate 180 for the far wall).
Floors are 400 x 400 centred in their cell with the top at z=0 (put an upper floor at z=300).
Stairs rise 300 (one storey). Hanging and wall pieces say where their back is.
Slots: Wall (plank walls), Floor (boards), Timber, Stone, Metal, Paint, Fabric, Glow. Vertex colour Col as in the village kit.
"""
import math
from castle_common import *

INT = {}
INT_MATS = ["M_UronCastleInt_Wall", "M_UronCastleInt_Floor", "M_UronCastleInt_Timber", "M_UronCastleInt_Stone",
            "M_UronCastleInt_Metal", "M_UronCastleInt_Paint", "M_UronCastleInt_Fabric", "M_UronCastleInt_Glow"]


def interior(name):
    def deco(fn):
        INT[name] = fn
        return fn
    return deco


def _wain(s, holes, side=1, y=34.0):
    """Timber wainscot 95 high with a carved band and a carved plate beam on the room face of a stone wall."""
    xs = [-200] + sorted(sum(([h[0] - 16, h[1] + 16] for h in holes if h[2] < 1), [])) + [200]
    for a, b in zip(xs[0::2], xs[1::2]):
        if b - a < 20:
            continue
        n = max(1, int((b - a) / 20))
        w = (b - a) / n
        for i in range(n):
            s.box(a + i * w + 0.4, a + (i + 1) * w - 0.4, y - 1, y + 7, 0, 92, WALL, 1.4, seg=2, chips=0.3, res=100)
        s.box(a, b, y - 1, y + 11, 92, 106, TIMB, 2.2, seg=2, chips=0.3, res=110, plain=True)
        rel(s, "plait", a + 1, b - 1, 93, 105, y + 11, 1, 31 + int(a), 1)
    carved_beam_x(s, -200, 200, y + 2, 288, 24, 20, seed=15, faces=(1,))


def _stone_room_wall(name, holes=(), seed=3):
    s = new(name)
    s.warp_amp = 0.4
    stone_wall(s, -200, 200, 0, 300, 22, holes, 13, seed, True, 10)
    return s, holes


@interior("Int_Wall_Stone_400")
def _():
    s, h = _stone_room_wall("Int_Wall_Stone_400")
    _wain(s, h)
    return s.finish()


@interior("Int_Wall_Stone_Door_400")
def _():
    hole = (-70, 70, 0, 235)
    s, h = _stone_room_wall("Int_Wall_Stone_Door_400", (hole,), 4)
    timber_frame(s, hole, 34, sides=(1,), jamb=16, depth=10, seed=33)
    timber_frame(s, hole, 35, sides=(-1,), jamb=16, depth=10, seed=34)
    _wain(s, h)
    return s.finish()


@interior("Int_Wall_Stone_Window_400")
def _():
    hole = (-42, 42, 118, 238)
    s, h = _stone_room_wall("Int_Wall_Stone_Window_400", (hole,), 5)
    timber_frame(s, hole, 34, sides=(1,), jamb=14, depth=9, seed=36, sill=True)
    timber_frame(s, hole, 35, sides=(-1,), jamb=14, depth=9, seed=37, sill=True)
    for k in range(-2, 3):
        s.box(k * 17 - 1.6, k * 17 + 1.6, -6, 6, 120, 236, IRON, 0.6)
    _wain(s, h)
    return s.finish()


def _stave_wall(s, holes=(), post=True):
    """Timber stave wall 20 thick, the staves both faces alike, carved posts each end, carved plate and sill."""
    xs = [-186] + sorted(sum(([h[0], h[1]] for h in holes), [])) + [186]
    for a, b in zip(xs[0::2], xs[1::2]):
        n = max(1, int((b - a) / 19))
        w = (b - a) / n
        for i in range(n):
            s.box(a + i * w + 0.4, a + (i + 1) * w - 0.4, -10, 10, 0, 282, WALL, 1.5, seg=2, chips=0.3, res=100)
    for h in holes:
        x0, x1, z0, z1 = h
        n = max(1, int((x1 - x0) / 19))
        w = (x1 - x0) / n
        for i in range(n):
            if z0 > 1:
                s.box(x0 + i * w + 0.4, x0 + (i + 1) * w - 0.4, -10, 10, 0, z0, WALL, 1.5, seg=2, chips=0.3, res=100)
            if z1 < 280:
                s.box(x0 + i * w + 0.4, x0 + (i + 1) * w - 0.4, -10, 10, z1, 282, WALL, 1.5, seg=2, chips=0.3, res=100)
        for fs in (-1, 1):
            timber_frame(s, h, 10, sides=(fs,), jamb=13, depth=9, seed=60 + fs)
    if post:
        for sx in (-1, 1):
            carved_post(s, sx * 200, 0, 0, 282, half=15, seed=100 + sx, cap=False)
    carved_beam_x(s, -186, 186, 0, 291, 18, 28, seed=17)
    s.box(-186, 186, -15, 15, 0, 14, TIMB, 2.0, seg=2, chips=0.3, res=110, plain=True)


@interior("Int_Wall_Timber_400")
def _():
    s = new("Int_Wall_Timber_400")
    s.warp_amp = 0.4
    _stave_wall(s)
    return s.finish()


@interior("Int_Wall_Timber_Door_400")
def _():
    s = new("Int_Wall_Timber_Door_400")
    s.warp_amp = 0.4
    _stave_wall(s, [(-60, 60, 0, 226)])
    return s.finish()


@interior("Int_Wall_Timber_Window_400")
def _():
    s = new("Int_Wall_Timber_Window_400")
    s.warp_amp = 0.4
    h = (-50, 50, 112, 228)
    _stave_wall(s, [h])
    for k in range(-3, 4):
        s.box(k * 13 - 1.2, k * 13 + 1.2, -4, 4, 114, 226, TIMB, 0.6)
    return s.finish()


@interior("Int_Wall_Timber_Arch_400")
def _():
    """Wide opening with carved knee-braces (the Norse alternative to an arch)."""
    s = new("Int_Wall_Timber_Arch_400")
    s.warp_amp = 0.4
    hole = (-95, 95, 0, 236)
    _stave_wall(s, [hole])
    for sx in (-1, 1):
        cx = sx * 95
        R = 74
        for fs in (-1, 1):
            pts = [(cx, 236 - R), (cx, 236)] + [(cx - sx * R * (1 - math.sin(a * math.pi / 2 / 10)) * 0 - sx * (R - R * math.sin(a * math.pi / 2 / 10)) * 0 + 0, 0) for a in range(0)]
            pts = [(cx, 236), (cx - sx * R, 236)]
            for a in range(0, 11):
                t = a / 10 * math.pi / 2
                pts.append((cx - sx * R + sx * 0 + (-sx) * 0 + sx * (R * (1 - math.cos(t))) * 0 + 0, 0)) if False else None
            arc = []
            for a in range(0, 11):
                t = a / 10 * math.pi / 2
                arc.append((cx - sx * R * (1 - math.cos(t)) * 0 + (-sx) * R * math.cos(t) * 0, 0)) if False else None
            # bracket outline: jamb corner, along lintel, then the concave curve back down the jamb
            outline = [(cx, 236), (cx - sx * R, 236)]
            for a in range(1, 11):
                t = a / 10 * math.pi / 2
                outline.append((cx - sx * R * math.cos(t), 236 - R + R * math.sin(t) * 0 - R * (1 - 1) + (R - R * math.sin(t)) * 0 - R * (math.sin(t)) * 0 - (R - R * math.sin(t)) * 0) if False else (cx - sx * R * math.cos(t), 236 - R * math.sin(t)))
            xz_prism(s, outline[:2] + [(cx - sx * R * math.cos(t / 1), 236 - R * math.sin(t)) for t in [a / 10 * math.pi / 2 for a in range(1, 11)]], fs * 11, fs * 11 + fs * 8, TIMB) if False else None
            arcpts = [(cx - sx * R * math.cos(a / 10 * math.pi / 2), 236 - R + R * math.sin(a / 10 * math.pi / 2) - R * 0) for a in range(0, 11)]
            # quarter circle centre (cx - sx*R, 236 - R): from (cx, 236-R) to (cx - sx*R, 236)
            ccx, ccz = cx - sx * R, 236 - R
            arcpts = [(ccx + sx * R * math.cos(a / 10 * math.pi / 2), ccz + R * math.sin(a / 10 * math.pi / 2)) for a in range(0, 11)]
            poly = [(cx, 236)] + arcpts[::-1][:0] + arcpts
            poly = [(cx, 236)] + arcpts
            poly = poly if sx > 0 else poly[::-1]
            xz_prism(s, poly, fs * 11 if fs > 0 else fs * 19, fs * 19 if fs > 0 else fs * 11, TIMB)
    s.box(-100, 100, -14, 14, 236, 262, TIMB, 3.0, seg=2, chips=0.3, res=120, plain=True)
    for fs in (-1, 1):
        rel(s, "plait", -98, 98, 239, 259, fs * 14, fs, 111 + fs, 1)
    return s.finish()


@interior("Int_Partition_Lattice_400")
def _():
    """Waist-high carved partition with a lattice above."""
    s = new("Int_Partition_Lattice_400")
    s.warp_amp = 0.4
    for sx in (-1, 1):
        carved_post(s, sx * 200, 0, 0, 230, half=13, seed=120 + sx, cap=True)
    n = 20
    for i in range(n):
        s.box(-186 + i * 18.6 + 0.4, -186 + (i + 1) * 18.6 - 0.4, -8, 8, 0, 96, WALL, 1.3, seg=2, chips=0.3, res=100)
    carved_beam_x(s, -186, 186, 0, 106, 20, 22, seed=19)
    for k in range(-9, 10):
        for sg in (-1, 1):
            a = V((k * 20 - 40 * sg, 0, 120)) if False else None
    for k in range(-10, 10):
        s.log((k * 20, 0, 118), (k * 20 + 100, 0, 210), 2.6, mat=TIMB, seg=6, noise=0, caps=(True, True))
        s.log((k * 20 + 100, 0, 118), (k * 20, 0, 210), 2.6, mat=TIMB, seg=6, noise=0, caps=(True, True))
    s.clamp_x(-200, 200)
    carved_beam_x(s, -186, 186, 0, 220, 22, 24, seed=21)
    return s.finish()


@interior("Int_Post_Carved_300")
def _():
    s = new("Int_Post_Carved_300")
    s.warp_amp = 0.3
    carved_post(s, 0, 0, 0, 290, half=20, seed=130, cap=True)
    return s.finish()


@interior("Int_Post_Dragon_300")
def _():
    """Hall pillar topped with a dragon head that looks into the room (+y)."""
    s = new("Int_Post_Dragon_300")
    s.warp_amp = 0.3
    carved_post(s, 0, 0, 0, 240, half=22, seed=135, kind="scroll", cap=False)
    s.box(-28, 28, -28, 28, 240, 262, TIMB, 3.0, seg=2, chips=0.3, plain=True)
    dragon(s, V((0, 0, 262)), 90, 0.85)
    return s.finish()


# ------------------------------------------------------------------ floors
def _joists(s, along_y=True, zt=-9.0):
    for x in (-170, -57, 57, 170):
        s.log((x, -200, zt - 18), (x, 200, zt - 18), 12, mat=TIMB, seg=8, spacing=90, noise=0.03)


@interior("Int_Floor_Plank_400")
def _():
    s = new("Int_Floor_Plank_400")
    s.warp_amp = 0.0
    planks_floor(s, -200, 200, -200, 200, 0, 9, "x", 20, ROOF)
    _joists(s)
    return s.finish()


@interior("Int_Floor_Flagstone_400")
def _():
    s = new("Int_Floor_Flagstone_400")
    flagstone(s, -200, 200, -200, 200, 0, 2.0, seed=4)
    return s.finish()


def _hole_floor(name, hx0, hx1, hy0, hy1, circle=None):
    s = new(name)
    s.warp_amp = 0.0
    w = 20.0
    n = 20
    for i in range(n):
        ya, yb = -200 + i * w, -200 + (i + 1) * w
        yc = (ya + yb) / 2
        segs = [(-200, 200)]
        if circle:
            R = circle
            if abs(yc) < R:
                cw = math.sqrt(R * R - yc * yc)
                segs = [(-200, -cw), (cw, 200)]
        elif hy0 < yc < hy1:
            segs = [(-200, hx0), (hx1, 200)]
        for a, b in segs:
            if b - a > 2:
                s.box(a, b, ya + 0.35, yb - 0.35, -9 + s.rnd.uniform(-0.3, 0.3), s.rnd.uniform(-0.25, 0.1), ROOF, 0.9, res=150, chips=0.15, lump=0.2)
    for x in (-170, -57, 57, 170):
        if circle and abs(x) < circle:
            continue
        if not circle and hx0 - 8 < x < hx1 + 8:
            if hy0 > -195:
                s.log((x, -200, -27), (x, hy0, -27), 12, mat=TIMB, seg=8, spacing=90)
            if hy1 < 195:
                s.log((x, hy1, -27), (x, 200, -27), 12, mat=TIMB, seg=8, spacing=90)
            continue
        s.log((x, -200, -27), (x, 200, -27), 12, mat=TIMB, seg=8, spacing=90)
    return s


@interior("Int_Floor_Stair_Opening_400")
def _():
    """Floor with an opening for the grand stair (x -112..112, y -40..200), carved curb round it."""
    s = _hole_floor("Int_Floor_Stair_Opening_400", -112, 112, -40, 200)
    s.box(-124, -112, -48, 200, -14, 14, TIMB, 2.4, seg=2, chips=0.3, res=110, plain=True)
    s.box(112, 124, -48, 200, -14, 14, TIMB, 2.4, seg=2, chips=0.3, res=110, plain=True)
    s.box(-124, 124, -48, -36, -14, 14, TIMB, 2.4, seg=2, chips=0.3, res=110, plain=True)
    return s.finish()


@interior("Int_Floor_Switchback_Opening_400")
def _():
    s = _hole_floor("Int_Floor_Switchback_Opening_400", 60, 200, -200, 46)
    s.box(52, 62, -200, 56, -14, 14, TIMB, 2.4, seg=2, chips=0.3, res=110, plain=True)
    s.box(52, 200, 46, 56, -14, 14, TIMB, 2.4, seg=2, chips=0.3, res=110, plain=True)
    return s.finish()


@interior("Int_Floor_Spiral_Opening_400")
def _():
    """Floor with a round opening (R 140) for the stone spiral stair in a tower."""
    s = _hole_floor("Int_Floor_Spiral_Opening_400", 0, 0, 0, 0, circle=140)
    return s.finish()


@interior("Int_Floor_Hatch_400")
def _():
    s = _hole_floor("Int_Floor_Hatch_400", -40, 40, -40, 40)
    return s.finish()


def _gallery(name, gap=False):
    s = new(name)
    s.warp_amp = 0.3
    planks_floor(s, -200, 200, 0, 200, 0, 9, "y", 20, ROOF)
    for x in np.arange(-190, 191, 95.0):
        s.log((x, -6, -30), (x, 200, -30), 12, mat=TIMB, seg=8, spacing=90)
    carved_beam_x(s, -200, 200, -4, -22, 40, 34, seed=23, faces=(-1, 1))
    for sx in (-1, 1):
        carved_post(s, sx * 186, 12, -300, -40, half=17, seed=140 + sx, cap=False)
        s.prism([(0, -40), (0, -110), (-70, -40)], sx * 186 - 8, sx * 186 + 8, TIMB)
        s.prism([(0, -70), (0, -40), (60, -40)], sx * 186 - 8, sx * 186 + 8, TIMB)
    for x in np.arange(-190, 191, 19.0):
        if gap and abs(x) < 118:
            continue
        s.log((x, 4, 1), (x, 4, 92), 3.2, 2.6, mat=TIMB, seg=6, noise=0, caps=(True, True))
    posts = (-194, 194, -122, 122) if gap else (-194, 0, 194)
    for px in posts:
        carved_post(s, px, 4, 0, 108, half=9, seed=150 + px, collars=False, cap=True)
    if gap:
        carved_beam_x(s, -200, -122, 4, 104, 16, 16, seed=25, faces=(-1, 1))
        carved_beam_x(s, 122, 200, 4, 104, 16, 16, seed=26, faces=(-1, 1))
    else:
        carved_beam_x(s, -200, 200, 4, 104, 16, 16, seed=25, faces=(-1, 1))
    s.clamp_x(-200, 200)
    return s.finish()


@interior("Int_Gallery_400")
def _():
    """Loft gallery over the hall: boards from y=0 to 200, open edge at y=0 with a carved balustrade; seen from the hall below
    (-y side) it shows a carved bressumer and two posts. Top of boards at z=0: put it at z=300."""
    return _gallery("Int_Gallery_400")


@interior("Int_Gallery_Stair_Gap_400")
def _():
    """Gallery with a 236 wide gap in the balustrade, where the grand stair or the switchback arrives."""
    return _gallery("Int_Gallery_Stair_Gap_400", True)


@interior("Int_Ceiling_Beams_400")
def _():
    """Under the upper floor: carved main beam, cross joists and corner brackets. Its top is at z=268."""
    s = new("Int_Ceiling_Beams_400")
    s.warp_amp = 0.3
    carved_beam_x(s, -200, 200, 0, 248, 38, 34, seed=27, faces=(-1, 1))
    for x in (-170, -57, 57, 170):
        carved_beam_y(s, -200, 200, x, 258, 20, 20, seed=28 + int(x), bevel=2.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.prism([(0, 0), (0, -64), (sy * 64, 0)], sx * 8 - 8 if False else -0.1, 0.1, TIMB) if False else None
    s.clamp_x(-200, 200)
    return s.finish()


@interior("Int_Truss_800")
def _():
    """Open roof truss for an 800-wide hall under the village roof slopes (eave 300). Spans y -400..400, pivot floor centre.
    Tie beam at 300, king post, struts, collar and dragon-headed rafters."""
    s = new("Int_Truss_800")
    s.warp_amp = 0.0
    sl = 460.0 / 400.0
    carved_beam_x(s, -26, 26, 0, 0, 1, 1) if False else None
    s.box(-24, 24, -392, 392, 300, 336, TIMB, 3.6, seg=2, chips=0.4, res=130, plain=True)
    hm = SC.plait(780, 30, 2, seed=29)
    SC.relief(s, hm, (-24, -390, 303), (0, 1, 0), (0, 0, 1), (-1, 0, 0), 780, 30, TIMB)
    SC.relief(s, hm, (24, 390, 303), (0, -1, 0), (0, 0, 1), (1, 0, 0), 780, 30, TIMB)
    inset = 40.0
    for sg in (-1, 1):
        y0, z0 = sg * 392, 330
        # rafter under the roof slab
        y1, z1 = sg * 8, 300 + 24 + sl * 400 - 24 - 50
        d = V((0, y1 - y0, z1 - z0))
        L = d.length
        d.normalize()
        up = V((0, -d.z * sg * 0 + 0, 0))
        s.log((0, y0, z0), (0, y1, z1), 15, mat=TIMB, seg=10, spacing=70, noise=0.03)
        # carved braces: strut from king post base to the rafter
        s.log((0, sg * 8, 340), (0, sg * 205, 300 + sl * (400 - 205) + 8), 10, mat=TIMB, seg=8, spacing=70)
        # curled foot of the rafter, a scroll on the tie beam end
        scroll(s, 0, 345, sg * 396, 20, 1, 4.0, turns=1.1, mat=TIMB, plane="y")
    s.log((0, 0, 336), (0, 0, 300 + 460 - 70), 15, 12, mat=TIMB, seg=10, spacing=70)
    dragon(s, V((0, 0, 300 + 460 - 70)), 90, 0.55)
    zc = 300 + sl * 190 + 20
    s.log((0, -170, zc), (0, 170, zc), 11, mat=TIMB, seg=8, spacing=90)
    for y in (-205, 205):
        s.log((-200, y, 300 + sl * 195), (200, y, 300 + sl * 195), 9, mat=TIMB, seg=8, spacing=90)
    s.log((-200, 0, 300 + 460 - 60), (200, 0, 300 + 460 - 60), 11, mat=TIMB, seg=8, spacing=90)
    return s.finish()


# ------------------------------------------------------------------ stairs
@interior("Int_Stairs_Grand_300")
def _():
    """The jarl's stair: 200 wide, 15 steps, rises 300 along +y from y=-200 to 200. Closed carved cheeks, dragon newels at the foot.
    Floor opening: Int_Floor_Stair_Opening_400 in the cell above."""
    s = new("Int_Stairs_Grand_300")
    s.warp_amp = 0.0
    n = 15
    run = 400.0 / n
    stair_body(s, "y", -200, run, n, -98, 98, 20.0, seed=15, wood=True)
    for i in range(n):
        ya = -200 + i * run
        top = (i + 1) * 20.0
        s.box(-104, 104, ya - 3, ya + run + 0.5, top - 12, top, ROOF, 1.6, seg=2, chips=0.3, res=100, lump=0.3)
    ang = math.atan2(300, 400)
    d = V((0, math.cos(ang), math.sin(ang)))
    up = V((0, -math.sin(ang), math.cos(ang)))
    L = math.hypot(400, 300)
    for sx in (-1, 1):
        c = V((sx * 112, 0, 150 + 38))
        s.obox(c, (16, L + 30, 64), (V((1, 0, 0)), d, up), TIMB, 3.0, seg=2, chips=0.35, res=120, plain=True)
        hm = SC.plait(L + 20, 48, 2, seed=31 + sx)
        o = c - d * ((L + 20) / 2) - up * 24 + V((sx * 8, 0, 0))
        SC.relief(s, hm, o, d, up, V((sx, 0, 0)), L + 20, 48, TIMB)
        # handrail
        s.log(V((sx * 112, -196, 20 + 84)), V((sx * 112, 196, 300 + 84)), 6, mat=TIMB, seg=8, spacing=70, noise=0.0)
        for k in range(0, 15, 2):
            yk = -190 + k * run + 12
            zk = (k + 1) * 20 + 4
            s.log((sx * 112, yk, zk + 30), (sx * 112, yk, zk + 76), 3.0, mat=TIMB, seg=6, noise=0)
        carved_post(s, sx * 112, -204, 0, 120, half=15, seed=160 + sx, cap=False)
        dragon(s, V((sx * 112, -204, 124)), -90, 0.62)
    return s.finish()


@interior("Int_Stairs_Spiral_Stone_300")
def _():
    """Stone spiral stair in a tower: 15 steps turn once round a carved stone newel (radius 128). Rises 300 turning anticlockwise.
    Floor opening: Int_Floor_Spiral_Opening_400."""
    s = new("Int_Stairs_Spiral_Stone_300")
    s.warp_amp = 0.0
    n = 15
    for i in range(n):
        a = i * 2 * math.pi / n
        top = (i + 1) * 20.0
        ex = V((math.cos(a), math.sin(a), 0))
        ey = V((-math.sin(a), math.cos(a), 0))
        s.obox(ex * 78 + V((0, 0, top - 11)), (112, 58, 22), (ex, ey, V((0, 0, 1))), STONE, 3.0, seg=2, chips=0.5, res=100, lump=0.6)
        s.obox(ex * 78 + V((0, 0, top - 33)), (112, 54, 24), (ex, ey, V((0, 0, 1))), STONE, 2.6, seg=2, chips=0.4, res=100, lump=0.5)
        s.obox(ex * 52 + V((0, 0, top - 60)), (66, 48, 30), (ex, ey, V((0, 0, 1))), STONE, 2.6, seg=2, chips=0.4, res=100, lump=0.4)
    s.log((0, 0, -10), (0, 0, 316), 31, mat=STONE, seg=16, noise=0.04, rough=0.02, bark=0.02, spacing=40)
    # rope handrail on the newel side
    pts = []
    for k in range(0, 61):
        t = k / 60
        pts.append(V((math.cos(t * 2 * math.pi) * 40, math.sin(t * 2 * math.pi) * 40, 20 + 300 * t + 92)))
    s.tube(pts, [3.2] * len(pts), CLOTH, seg=6, noise=0.0, bark=0.0, rough=0.0)
    return s.finish()


@interior("Int_Stairs_Switchback_300")
def _():
    """Two flights of timber stairs with a landing (a U-turn): up the left side to the landing at 150, back along the right to 300.
    Floor opening: Int_Floor_Switchback_Opening_400."""
    s = new("Int_Stairs_Switchback_300")
    s.warp_amp = 0.0
    run = 23.0
    for i in range(10):
        ya = -190 + i * run
        top = (i + 1) * 15.0
        s.box(-190, -70, ya, ya + run + 1, 0, top - 6, TIMB, 1.4, seg=2, plain=True)
        s.box(-193, -68, ya - 2.5, ya + run + 0.5, top - 6, top, ROOF, 1.4, seg=2, chips=0.3, res=100, lump=0.3)
        yb = 40 - i * run
        topb = 150 + (i + 1) * 15.0
        s.box(70, 190, yb - run - 1, yb, 0, topb - 6, TIMB, 1.4, seg=2, plain=True)
        s.box(67, 193, yb - run - 0.5, yb + 2.5, topb - 6, topb, ROOF, 1.4, seg=2, chips=0.3, res=100, lump=0.3)
    # landing
    s.box(-190, 190, 40, 192, 0, 144, TIMB, 1.4, seg=2, plain=True)
    planks_floor(s, -190, 190, 40, 192, 150, 7, "x", 20, ROOF)
    for sx in (-190, -70, 70, 190):
        carved_post(s, sx, 40 if abs(sx) == 70 else 190, 0, 250 if abs(sx) == 70 else 150, half=11, seed=170 + sx, cap=True, collars=False)
    # open-side rails
    s.log((-70, -190, 90), (-70, 40, 240), 5, mat=TIMB, seg=6, spacing=70) if False else None
    s.log((-70, -190, 100), (-70, 40, 250), 5, mat=TIMB, seg=6, spacing=70)
    s.log((70, 40, 250), (70, -190, 400), 5, mat=TIMB, seg=6, spacing=70)
    s.log((-70, 40, 250), (70, 40, 250), 5, mat=TIMB, seg=6, spacing=70) if False else None
    for i in range(0, 10, 2):
        s.log((-70, -180 + i * run, 15 * i + 20), (-70, -180 + i * run, 15 * i + 100), 2.8, mat=TIMB, seg=6, noise=0)
        s.log((70, 30 - i * run, 150 + 15 * i + 20), (70, 30 - i * run, 150 + 15 * i + 100), 2.8, mat=TIMB, seg=6, noise=0)
    carved_beam_x(s, -190, 190, 190, 108, 40, 14, seed=33, faces=(-1,))
    # carved front of the landing
    rel(s, "scroll", -188, 188, 20, 134, 40, -1, 35, 2) if False else None
    return s.finish()


@interior("Int_Ladder_Loft_300")
def _():
    """Pegged ladder to a loft hatch. Foot at y=60, top leans on the hatch edge at (y=0, z=300)."""
    s = new("Int_Ladder_Loft_300")
    s.warp_amp = 0.0
    for sx in (-24, 24):
        s.log((sx, 62, 0), (sx, 2, 306), 6.5, mat=TIMB, seg=8, spacing=60, noise=0.03)
    for k in range(10):
        t = (k + 0.7) / 10.4
        s.log((-26, 62 - 60 * t, 306 * t), (26, 62 - 60 * t, 306 * t), 3.6, mat=TIMB, seg=6, spacing=50)
    return s.finish()


# ------------------------------------------------------------------ hearths and light
@interior("Int_Hearth_Long_400")
def _():
    """Long fire trench for a hall: stone kerb round an ember bed with burning logs. Floor level 0; the embers are the Glow slot."""
    s = new("Int_Hearth_Long_400")
    s.warp_amp = 0.0
    r = s.rnd
    for sy, ln in ((-1, 360), (1, 360)):
        x = -180
        while x < 180 - 1:
            w = min(r.uniform(44, 74), 180 - x)
            if 180 - (x + w) < 30:
                w = 180 - x
            s.box(x + 0.8, x + w - 0.8, sy * 46 - 14, sy * 46 + 14, -10, 16, STONE, 3.0, seg=2, chips=0.5, res=110, lump=0.8)
            x += w
    for sx in (-1, 1):
        s.box(sx * 192 - 14, sx * 192 + 14, -60, 60, -10, 16, STONE, 3.0, seg=2, chips=0.5, res=110, lump=0.8)
    s.box(-190, 190, -34, 34, -14, -4, STONE, 0.6, plain=True)
    for i in range(70):
        s.blob((r.uniform(-170, 170), r.uniform(-30, 30), -2), (r.uniform(6, 11), r.uniform(5, 9), 4), GLOW, sub=1, noise=0.3)
    for k in range(7):
        x = -150 + k * 50
        s.log((x - 18, -24 + r.uniform(-6, 6), 4), (x + 22, 24 + r.uniform(-6, 6), 12), 6.5, 5.5, mat=TIMB, seg=8, noise=0.1)
        s.log((x + 20, -20, 9), (x - 20, 22, 13), 5, mat=TIMB, seg=8, noise=0.1)
    for k in range(9):
        s.blob((-160 + k * 40, r.uniform(-12, 12), 20), (9, 8, 13), GLOW, sub=1, noise=0.5)
    return s.finish()


@interior("Int_Hearth_Wall_400")
def _():
    """Great stone fireplace against a wall (back at y=0, room +y): chimney breast 90 deep, carved mantel with dragon heads."""
    s = new("Int_Hearth_Wall_400")
    s.warp_amp = 0.0
    hole = (-78, 78, 0, 120)
    core(s, -135, 135, 0, 300, 0, 80, (hole,))
    rubble(s, -135, 135, 0, 300, 80, +1, (hole,), 12, 7)
    for sg in (-1, 1):
        def side(sg=sg):
            rubble(s, 0 if sg < 0 else -80, 80 if sg < 0 else 0, 0, 300, 135, +1, (), 12, 8 + sg)
        rot(s, 90 if sg < 0 else -90, side)
    s.box(-100, 100, 70, 110, 0, 10, STONE, 2.0, seg=2, chips=0.3, res=110)
    s.box(-120, 120, 82, 112, 120, 150, TIMB, 3.4, seg=2, chips=0.4, res=120, plain=True)
    rel(s, "scroll", -118, 118, 124, 146, 112, 1, 41, 1) if False else rel(s, "plait", -118, 118, 124, 146, 112, 1, 41, 1)
    for sx in (-1, 1):
        dragon(s, V((sx * 112, 100, 152)), 90 + sx * 30, 0.5)
        carved_post(s, sx * 90, 96, 0, 122, half=12, seed=180 + sx, cap=False, collars=True)
    r = s.rnd
    s.box(-76, 76, 4, 80, 0, 6, STONE, 1.0, plain=True)
    for i in range(30):
        s.blob((r.uniform(-60, 60), r.uniform(20, 70), 8), (r.uniform(6, 10), r.uniform(5, 8), 4), GLOW, sub=1, noise=0.3)
    for k in range(4):
        s.log((-50 + k * 33, 28, 14), (-40 + k * 30, 72, 22), 7, mat=TIMB, seg=8, noise=0.1)
    return s.finish()


@interior("Int_Sconce_Torch")
def _():
    """Iron wall sconce with a torch. Back at y=0, room +y, torch head at z=190."""
    s = new("Int_Sconce_Torch")
    s.warp_amp = 0.0
    s.box(-6, 6, 0, 3, 150, 200, IRON, 0.8)
    s.log((0, 3, 168), (0, 22, 168), 3, mat=IRON, seg=6, noise=0)
    s.log((0, 22, 154), (0, 22, 184), 6, 5, mat=IRON, seg=8, noise=0)
    s.log((0, 22, 184), (0, 24, 232), 4.2, 3.4, mat=TIMB, seg=8, noise=0.03)
    s.blob((0, 24, 244), (7, 7, 16), GLOW, sub=2, noise=0.25)
    return s.finish()


@interior("Int_Chandelier_Wheel")
def _():
    """Iron ring chandelier hung from the ceiling (hook at z=300), 12 candles."""
    s = new("Int_Chandelier_Wheel")
    s.warp_amp = 0.0
    R = 66
    pts = [V((math.cos(t) * R, math.sin(t) * R, 190)) for t in np.linspace(0, 2 * math.pi, 41)]
    s.tube(pts, [4.2] * len(pts), IRON, seg=8, noise=0.0, bark=0.0, rough=0.0, caps=(False, False))
    for k in range(3):
        a = k * 2 * math.pi / 3
        s.log((math.cos(a) * R, math.sin(a) * R, 190), (0, 0, 298), 1.8, mat=IRON, seg=5, noise=0, caps=(True, True))
    for k in range(12):
        a = k * math.pi / 6
        c = V((math.cos(a) * R, math.sin(a) * R, 194))
        s.log(c, c + V((0, 0, 20)), 3, mat=CLOTH, seg=8, noise=0)
        s.blob(c + V((0, 0, 26)), (2.4, 2.4, 5), GLOW, sub=1, noise=0)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        s.blob(V((math.cos(a) * R, math.sin(a) * R, 176)), (6, 6, 9), IRON, sub=1, noise=0.15)
    s.blob((0, 0, 296), (9, 9, 6), IRON, sub=1, noise=0)
    return s.finish()


# ------------------------------------------------------------------ furniture
@interior("Int_Jarl_Seat")
def _():
    """The jarl's high seat: tall carved back, dragon-topped posts, carved arms, a fur on the seat. Faces +y, back at y=-40."""
    s = new("Int_Jarl_Seat")
    s.warp_amp = 0.0
    s.box(-62, 62, -36, 36, 36, 52, WALL, 2.6, seg=2, chips=0.3, res=100)
    s.box(-62, 62, -36, 36, 0, 38, TIMB, 3.0, seg=2, chips=0.3, res=100, plain=True)
    for fs in (1,):
        rel(s, "scroll", -60, 60, 5, 34, 36, fs, 191, 1)
    for sx in (-1, 1):
        carved_post(s, sx * 66, -34, 0, 230, half=13, seed=190 + sx, cap=False)
        dragon(s, V((sx * 66, -34, 234)), 90, 0.5)
        s.box(sx * 66 - 11, sx * 66 + 11, -30, 40, 82, 96, TIMB, 2.6, seg=2, chips=0.3, plain=True)
        carved_post(s, sx * 66, 36, 0, 96, half=10, seed=195 + sx, cap=True, collars=False)
    s.box(-56, 56, -40, -28, 52, 210, WALL, 2.0, seg=2, chips=0.3, res=100)
    rel(s, "scroll", -54, 54, 90, 200, -28, 1, 197, 2)
    rel(s, "plait", -54, 54, 58, 86, -28, 1, 198, 2)
    s.box(-56, 56, -34, 34, 52, 58, CLOTH, 2.0, seg=2, res=100, lump=1.2)
    s.blob((0, 6, 62), (50, 28, 7), CLOTH, sub=2, noise=0.25)
    return s.finish()


@interior("Int_Table_Long")
def _():
    """Hall table 340 x 80, 78 high, on carved trestles."""
    s = new("Int_Table_Long")
    s.warp_amp = 0.0
    n = 4
    for i in range(n):
        ya = -40 + i * 20
        s.box(-170, 170, ya + 0.3, ya + 19.7, 72, 78, ROOF, 1.2, seg=2, chips=0.2, res=100, lump=0.3)
    s.box(-166, 166, -30, 30, 62, 72, TIMB, 1.8, seg=2, plain=True)
    for sx in (-120, 120):
        for sg in (-1, 1):
            s.box(sx - 8, sx + 8, sg * 24 - 6, sg * 24 + 6, 0, 66, TIMB, 2.4, seg=2, chips=0.3, res=100, plain=True)
        s.box(sx - 9, sx + 9, -30, 30, 14, 26, TIMB, 2.4, seg=2, chips=0.3, plain=True)
    carved_beam_x(s, -120, 120, 0, 36, 14, 12, seed=45, faces=(-1, 1))
    for k in range(3):
        c = V((-90 + k * 90, 0, 78))
        s.log(c + V((0, -14, 0)), c + V((0, -14, 12)), 5, 4, mat=ROOF, seg=10, noise=0.04)
        s.log(c + V((0, 18, 0)), c + V((0, 18, 8)), 8, 8, mat=IRON, seg=12, noise=0.04)
    return s.finish()


@interior("Int_Bench_Long")
def _():
    s = new("Int_Bench_Long")
    s.warp_amp = 0.0
    s.box(-170, 170, -17, 17, 42, 50, ROOF, 1.8, seg=2, chips=0.3, res=100, lump=0.3)
    for sx in (-130, 130):
        s.box(sx - 8, sx + 8, -14, 14, 0, 44, TIMB, 2.4, seg=2, chips=0.3, res=100, plain=True)
        rel(s, "scroll", sx - 7, sx + 7, 6, 40, -14, -1, 47, 1) if False else None
    s.box(-130, 130, -3, 3, 16, 28, TIMB, 1.8, seg=2, plain=True)
    return s.finish()


@interior("Int_Bed_Box")
def _():
    """Box bed with carved front and a straw-and-wool mattress. Head at -x, open side +y."""
    s = new("Int_Bed_Box")
    s.warp_amp = 0.0
    s.box(-100, 100, -56, 56, 0, 36, TIMB, 3.0, seg=2, chips=0.3, res=100, plain=True)
    for sx in (-1, 1):
        s.box(sx * 100 - 7 * 1, sx * 100 + 7, -56, 56, 0, 120 if sx < 0 else 70, TIMB, 3.0, seg=2, chips=0.3, res=110, plain=True)
    s.box(-100, 100, -58, -46, 0, 130, WALL, 2.6, seg=2, chips=0.3, res=110)
    rel(s, "scroll", -98, 98, 36, 124, -46, 1, 201, 2)
    s.box(-95, 95, -46, 50, 36, 52, CLOTH, 4.0, seg=2, res=100, lump=1.8)
    s.blob((-72, 0, 60), (22, 30, 9), CLOTH, sub=2, noise=0.2)
    s.blob((20, 0, 56), (70, 44, 6), CLOTH, sub=2, noise=0.3)
    for sx in (-1, 1):
        carved_post(s, sx * 100, 56, 0, 130 if sx < 0 else 80, half=8, seed=202 + sx, cap=True, collars=False)
    return s.finish()


@interior("Int_Chest_Carved")
def _():
    s = new("Int_Chest_Carved")
    s.warp_amp = 0.0
    s.box(-45, 45, -28, 28, 0, 46, WALL, 2.4, seg=2, chips=0.3, res=100)
    s.box(-47, 47, -30, 30, 46, 58, TIMB, 3.6, seg=2, chips=0.3, res=100, plain=True)
    rel(s, "scroll", -43, 43, 8, 40, 28, 1, 211, 1) if False else None
    rel(s, "plait", -43, 43, 48, 56, 30, 1, 212, 1) if False else None
    for x in (-34, 34):
        s.box(x - 4, x + 4, -32, 32, -1, 60, IRON, 0.8)
    s.blob((0, 31, 30), (5, 2, 6), IRON, sub=1, noise=0)
    return s.finish()


@interior("Int_Weapon_Rack")
def _():
    """Spear and axe rack standing against a wall (back at y=0). Four spears, two axes."""
    s = new("Int_Weapon_Rack")
    s.warp_amp = 0.0
    for sx in (-70, 70):
        carved_post(s, sx, 10, 0, 200, half=9, seed=220 + sx, cap=True, collars=False)
    s.box(-72, 72, 2, 18, 30, 40, TIMB, 1.8, plain=True)
    s.box(-72, 72, 2, 18, 160, 172, TIMB, 1.8, plain=True)
    for k in range(4):
        x = -45 + k * 30
        s.log((x, 8, 30), (x + 2, 7, 220), 2.4, mat=TIMB, seg=6, noise=0.02)
        s.blob((x + 2, 7, 228), (3.2, 1.3, 11), IRON, sub=1, noise=0.05)
    for sx in (-1, 1):
        s.log((sx * 62, 14, 100), (sx * 62, 14, 190), 2.4, mat=TIMB, seg=6, noise=0.02)
        s.blob((sx * 62 + sx * 8, 14, 182), (11, 1.8, 13), IRON, sub=1, noise=0.08)
    return s.finish()


@interior("Int_Shield_Row_400")
def _():
    """A plank band with nine painted round shields (against a wall, back at y=0, centre height 200)."""
    s = new("Int_Shield_Row_400")
    s.warp_amp = 0.0
    s.box(-200, 200, 0, 8, 160, 176, TIMB, 2.4, seg=2, chips=0.3, res=110, plain=True)
    for k in range(9):
        x = -176 + k * 44
        sh = PAINT if k % 2 else WALL
        s.log((x, 8, 214), (x, 14, 214), 21, mat=sh, seg=18, noise=0, rough=0, bark=0, chamfer=False)
        s.log((x, 14, 214), (x, 16, 214), 6, mat=IRON, seg=10, noise=0, rough=0, bark=0, chamfer=False)
        s.log((x, 8, 214 + 18), (x, 12, 214 + 18), 3, mat=IRON, seg=6, noise=0, rough=0, bark=0, chamfer=False)
    s.clamp_x(-200, 200)
    return s.finish()


@interior("Int_Banner_Hanging")
def _():
    """Long cloth banner on a carved rod (back at y=0, top at z=290)."""
    s = new("Int_Banner_Hanging")
    s.warp_amp = 0.0
    s.log((-44, 4, 288), (44, 4, 288), 3.2, mat=TIMB, seg=8, noise=0.0)
    for sx in (-1, 1):
        s.blob((sx * 47, 4, 288), (5, 5, 5), TIMB, sub=1, noise=0)
    pts = [(-36, 286), (36, 286), (36, 70), (0, 40), (-36, 70)]
    xz_prism(s, pts, 5.0, 7.5, CLOTH)
    xz_prism(s, [(-22, 250), (22, 250), (22, 170), (0, 150), (-22, 170)], 7.5, 8.5, PAINT)
    s.blob((0, 9, 215), (8, 1.2, 10), IRON, sub=1, noise=0.2)
    return s.finish()


@interior("Int_Dais_400")
def _():
    """Raised dais for the jarl's seat: 30 high, 400 wide, 200 deep (y 0..200, steps at the front y=-0). Board top, stone sides."""
    s = new("Int_Dais_400")
    s.warp_amp = 0.0
    s.box(-200, 200, 0, 200, 0, 22, TIMB, 1.0, plain=True)
    for k in range(20):
        s.box(-200 + k * 20 + 0.4, -200 + (k + 1) * 20 - 0.4, -13, 1, 0, 30, WALL, 1.4, seg=2, chips=0.3, res=100)
    for sx in (-1, 1):
        for k in range(10):
            xa = 200 if sx > 0 else -213
            s.box(xa, xa + 13, k * 20 + 0.4, (k + 1) * 20 - 0.4, 0, 30, WALL, 1.4, seg=2, chips=0.3, res=100)
    planks_floor(s, -200, 200, 0, 200, 30, 8, "x", 20, ROOF)
    s.box(-200, 200, -30, -12, 0, 15, WALL, 1.6, seg=2, chips=0.3, res=100)
    carved_beam_x(s, -200, 200, -21, 12, 14, 18, seed=29, faces=(-1,))
    s.clamp_x(-200, 200)
    return s.finish()
