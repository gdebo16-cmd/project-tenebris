"""Uron castle: EXTERIOR pieces. Cell 400, storey 300, pivot = ground centre of the piece.

Curtain wall: centre line y=0 (outside = -y, wall-walk on the inside +y), stone 0..591 and a plank deck at 600.
Towers: square, 400 x 400, stack every 300 (two pieces = 600 = the wall-walk height). Keep walls: one 300 storey each.
Stackables are built with local z=0 at their own base: put them at the height noted in the piece's doc.
"""
import math
from castle_common import *

EXT = {}


def ext(name):
    def deco(fn):
        EXT[name] = fn
        return fn
    return deco


WALL_H = 591.0
DECK = 600.0


# =============================================================== CURTAIN WALL
def _walk_deck(s, x0, x1):
    """Wall-walk at z=600 on the inside, carved breastwork with painted shields on the outside, rail on the inner edge."""
    planks_floor(s, x0, x1, -22, 128, DECK, 9, "x", 19, TIMB)
    L = x1 - x0
    for x in np.arange(x0 + 20, x1, 100.0):
        s.log((x, -22, DECK - 14), (x, 128, DECK - 14), 8, mat=TIMB, seg=8, spacing=60)
    for x in (x0 + 10, (x0 + x1) / 2, x1 - 10):
        s.log((x, 110, 20), (x, 110, DECK - 10), 12, mat=TIMB, seg=10, spacing=90, noise=0.04)
        s.log((x, 110, 420), (x, 36, DECK - 14), 7, mat=TIMB, seg=6, spacing=60)
    # carved merlons on the outer edge, shields hung in front
    n = int(L / 100)
    for i in range(n):
        xc = x0 + (i + 0.5) * L / n
        w = L / n - 34
        s.box(xc - w / 2, xc + w / 2, -34, -18, DECK, DECK + 96, TIMB, 3.0, seg=2, chips=0.4, res=100, plain=True)
        rel(s, "plait", xc - w / 2 + 3, xc + w / 2 - 3, DECK + 8, DECK + 84, -34, -1, 20 + i, 2)
        s.log((xc - w / 2 + 2, -26, DECK + 96), (xc, -26, DECK + 124), w * 0.38, 3, mat=TIMB, seg=6, noise=0.03)
        s.log((xc + w / 2 - 2, -26, DECK + 96), (xc, -26, DECK + 124), w * 0.38, 3, mat=TIMB, seg=6, noise=0.03)
        for j, zc in enumerate((DECK - 62,)):
            sh = PAINT if (i + j) % 2 else WALL
            s.log((xc, -34, zc), (xc, -38, zc), 25, mat=sh, seg=18, noise=0, rough=0, bark=0, chamfer=False)
            s.log((xc, -38, zc), (xc, -41, zc), 7, mat=IRON, seg=10, noise=0, rough=0, bark=0, chamfer=False)
    for x in (x0 + 12, x1 - 12):
        s.box(x - 7, x + 7, 124, 136, DECK, DECK + 95, TIMB, 2.4, seg=2, res=100, plain=True)
    for z in (DECK + 55, DECK + 90):
        s.log((x0, 130, z), (x1, 130, z), 5, mat=TIMB, seg=6, spacing=100)


STONE_H = 190.0


def _timber_upper(s, x0, x1, z0, z1, holes=(), y0=-30.0, y1=28.0):
    """Upright carved-timber staves between z0 and z1, leaving holes open."""
    segs = []
    xs = sorted({x0, x1} | {h[0] for h in holes} | {h[1] for h in holes})
    for a, b in zip(xs, xs[1:]):
        hs = [h for h in holes if h[0] <= a + 0.01 and h[1] >= b - 0.01]
        if not hs:
            segs.append((a, b, z0, z1))
        else:
            h = hs[0]
            if h[2] > z0 + 1:
                segs.append((a, b, z0, h[2]))
            if h[3] < z1 - 1:
                segs.append((a, b, h[3], z1))
    for a, b, za, zb in segs:
        n = max(1, round((b - a) / 19.0))
        w = (b - a) / n
        for i in range(n):
            s.box(a + i * w + 0.4, a + (i + 1) * w - 0.4, y0, y1, za, zb, WALL, 1.5, seg=2, chips=0.3, res=100)


def _curtain(s, x0, x1, holes=(), seed=3):
    """Low stone footing (190) with a heavy timber wall above: staves, carved posts and carved rails."""
    stone_wall(s, x0, x1, 0, STONE_H, 24, holes, 13, seed, True, 9)
    r = s.rnd
    x = x0
    while x < x1 - 1:
        w = min(r.uniform(60, 110), x1 - x)
        if x1 - (x + w) < 40:
            w = x1 - x
        if not any(h[0] < x + w and h[1] > x and h[2] < 1 for h in holes):
            s.box(x + 1, x + w - 1, -46, -30, 0, r.uniform(34, 46), STONE, 3.4, seg=2, chips=0.5, res=110, lump=1.0)
        x += w
    _timber_upper(s, x0, x1, STONE_H - 4, WALL_H, holes)
    carved_beam_x(s, x0, x1, -34, STONE_H + 6, 24, 26, seed=seed + 3, faces=(-1,))
    carved_beam_x(s, x0, x1, 30, STONE_H + 6, 24, 18, seed=seed + 4, faces=(1,))
    carved_beam_x(s, x0, x1, -33, 395, 26, 22, seed=seed + 5, faces=(-1,))
    carved_beam_x(s, x0, x1, -33, 575, 22, 22, seed=seed + 6, faces=(-1,))
    for x in np.arange(x0, x1 + 1, 200.0):
        if not any(h[0] - 20 < x < h[1] + 20 for h in holes):
            carved_post(s, x, -24, STONE_H, WALL_H, half=16, seed=seed + 20 + int(x // 200), cap=False)


@ext("Curtain_Wall_400")
def _():
    """Stone curtain wall 6 m high with a timber wall-walk at 600 (place towers' second piece at the same level)."""
    s = new("Curtain_Wall_400")
    _curtain(s, -200, 200)
    _walk_deck(s, -200, 200)
    s.clamp_x(-200, 200)
    return s.finish()


@ext("Curtain_Wall_Stair_800")
def _():
    """800 long wall bay with a stone stair up the inside to the wall-walk. Climb towards +x. Needs 2 cells."""
    s = new("Curtain_Wall_Stair_800")
    s.name = "Curtain_Wall_Stair_800"
    _curtain(s, -400, 400)
    n = 30
    run = 24.0
    x_start = -350.0
    stair_body(s, "x", x_start, run, n, 36, 160, 20.0, seed=11, side_lo=False, side_hi=True, wood=True)
    for i in range(n):
        xa = x_start + i * run
        top = (i + 1) * 20.0
        s.box(xa - 1.5, xa + run + 0.5, 34, 164, top - 22, top, ROOF, 1.6, seg=2, chips=0.3, res=100, lump=0.3)
    # landing and deck
    xl = x_start + n * run
    planks_floor(s, xl - 2, 400, 34, 128, DECK, 9, "x", 19, TIMB)
    planks_floor(s, xl - 2, 400, -22, 34, DECK, 9, "x", 19, TIMB)
    s.box(xl - 2, 400, 34, 164, DECK - 40, DECK - 9, TIMB, 2.0, plain=True)
    planks_floor(s, -400, xl, -22, 34, DECK, 9, "x", 19, TIMB)
    _walk_deck_partial(s, -400, 400)
    # rail up the open side
    for i in range(0, n, 3):
        xa = x_start + i * run + run / 2
        s.log((xa, 164, (i + 1) * 20), (xa, 164, (i + 1) * 20 + 85), 5, mat=TIMB, seg=6)
    s.log((x_start, 164, 105), (xl, 164, DECK + 85), 5.5, mat=TIMB, seg=6, spacing=60)
    s.clamp_x(-400, 400)
    return s.finish()


def _walk_deck_partial(s, x0, x1):
    """Breastwork only (the deck was laid by the caller)."""
    L = x1 - x0
    n = max(1, int(L / 100))
    for i in range(n):
        xc = x0 + (i + 0.5) * L / n
        w = L / n - 34
        s.box(xc - w / 2, xc + w / 2, -34, -18, DECK, DECK + 96, TIMB, 3.0, seg=2, chips=0.4, res=100, plain=True)
        rel(s, "plait", xc - w / 2 + 3, xc + w / 2 - 3, DECK + 8, DECK + 84, -34, -1, 40 + i, 2)
        s.log((xc - w / 2 + 2, -26, DECK + 96), (xc, -26, DECK + 124), w * 0.38, 3, mat=TIMB, seg=6, noise=0.03)
        s.log((xc + w / 2 - 2, -26, DECK + 96), (xc, -26, DECK + 124), w * 0.38, 3, mat=TIMB, seg=6, noise=0.03)


@ext("Curtain_Gate_400")
def _():
    """Gate bay in the curtain wall: carved timber portal with dragon-topped posts. Passage 264 wide, 380 high.
    Put Curtain_Gate_Leaf_L/R_132 inside it and Gatehouse_Chamber_400 on top (at z=600)."""
    s = new("Curtain_Gate_400")
    hole = (-132, 132, 0, 380)
    _curtain(s, -200, 200, (hole,), 9)
    _walk_deck(s, -200, 200)
    for fs in (-1, 1):
        yf = fs * 37
        for sx in (-1, 1):
            carved_post(s, sx * 150, fs * 52, 0, 470, half=20, seed=70 + sx * fs, collars=True, cap=False)
            dragon(s, V((sx * 150, fs * 52, 478)), 0 if sx > 0 else 180, 0.82)
        s.box(-170, 170, fs * 52 - 20 if fs < 0 else fs * 52 - 20, fs * 52 + 20, 380, 440, TIMB, 3.4, seg=2, chips=0.4, res=120, plain=True)
        rel(s, "plait", -168, 168, 386, 434, fs * 52 + fs * 20, fs, 91 + fs, 2)
        for sx in (-1, 1):
            # knee braces: carved timbers from post to lintel
            pts = [(sx * 130, 380), (sx * 130 - sx * 56, 380), (sx * 130, 324)]
            xz_prism(s, pts, fs * 52 - 8, fs * 52 + 8, TIMB)
    s.box(-134, 134, -26, 26, 376, 392, TIMB, 3.0, seg=2, chips=0.3, res=100, plain=True)
    s.clamp_x(-200, 200)
    return s.finish()


def _leaf(name, mirror):
    s = new(name)
    w, h = 132, 372
    n = 8
    bw = w / n
    rr = s.rnd
    for i in range(n):
        s.box(i * bw + 0.5, (i + 1) * bw - 0.5, -7, 7, 0, h - rr.uniform(0, 3), TIMB, 1.2, seg=2, chips=0.3, res=100)
    for z in (60, 186, 312):
        s.box(0, w, -9.5, 9.5, z - 9, z + 9, IRON, 1.4, seg=2)
        for k in range(8):
            s.blob((8 + k * 16.5, -10.5, z), (3, 2.2, 3), IRON, sub=1, noise=0)
            s.blob((8 + k * 16.5, 10.5, z), (3, 2.2, 3), IRON, sub=1, noise=0)
    hm = SC.plait(w - 14, 34, 2, seed=75)
    for fs in (-1, 1):
        rel(s, "plait", 7, w - 7, 124, 158, fs * 9.6, fs, 75, 2) if fs > 0 else rel(s, "plait", 7, w - 7, 124, 158, fs * 9.6, fs, 76, 2)
    s.log((w - 18, -12, 186), (w - 18, -15, 186), 11, mat=IRON, seg=12, noise=0, rough=0, bark=0, chamfer=False)
    if mirror:
        s.mirror_x()
    s.warp_amp = 0.3
    return s.finish()


@ext("Curtain_Gate_Leaf_L_132")
def _():
    return _leaf("Curtain_Gate_Leaf_L_132", False)


@ext("Curtain_Gate_Leaf_R_132")
def _():
    return _leaf("Curtain_Gate_Leaf_R_132", True)


@ext("Gatehouse_Chamber_400")
def _():
    """Timber gate chamber 4 x 4 m over the gate, overhanging both ways. Place at z=600. Put tower_roof_400 on it at z=300."""
    s = new("Gatehouse_Chamber_400")
    s.warp_amp = 0.5
    planks_floor(s, -200, 200, -200, 200, 0, 9, "x", 20, TIMB)
    for y in (-150, -75, 0, 75, 150):
        s.log((-200, y, -22), (200, y, -22), 11, mat=TIMB, seg=8, spacing=80)
    # corbels that carry the overhang
    for x in (-120, 0, 120):
        for sg in (-1, 1):
            s.log((x, sg * 46, -90), (x, sg * 188, -12), 10, mat=TIMB, seg=8, spacing=60)
    for sx in (-1, 1):
        for sy in (-1, 1):
            carved_post(s, sx * 186, sy * 186, 0, 300, half=17, seed=80 + sx + 2 * sy, cap=False)
    # stave walls with slits (front/back) and doorways (ends)
    n = 16
    sw = 340 / n
    for sy in (-1, 1):
        for i in range(n):
            xa = -170 + i * sw
            if i in (7, 8):
                s.box(xa + 0.4, xa + sw - 0.4, sy * 186 - 7, sy * 186 + 7, 0, 120, WALL, 1.4, seg=2, chips=0.3, res=100)
                s.box(xa + 0.4, xa + sw - 0.4, sy * 186 - 7, sy * 186 + 7, 160, 276, WALL, 1.4, seg=2, chips=0.3, res=100)
            else:
                s.box(xa + 0.4, xa + sw - 0.4, sy * 186 - 7, sy * 186 + 7, 0, 276, WALL, 1.4, seg=2, chips=0.3, res=100)
    for sx in (-1, 1):
        for i in range(8):
            ya = -170 + i * 42.5
            if i in (3, 4):
                continue
            s.box(sx * 186 - 7, sx * 186 + 7, ya + 0.4, ya + 42.1, 0, 276, WALL, 1.4, seg=2, chips=0.3, res=100)
    for sx in (-1, 1):
        s.box(sx * 186 - 9, sx * 186 + 9, -42, 42, 188, 218, TIMB, 2.4, seg=2, plain=True)
    # plate beams carved
    for sy in (-1, 1):
        carved_beam_x(s, -200, 200, sy * 186, 288, 24, 30, seed=90 + sy)
    for sx in (-1, 1):
        carved_beam_y(s, -200, 200, sx * 186, 288, 24, 30, seed=94 + sx)
    s.clamp_x(-200, 200)
    return s.finish()


# =============================================================== TOWERS
def _tower_face(s, z1, holes=(), seed=3, frame=None):
    """One -y face of a square tower 400 wide, 300-ish tall: core 50 thick, rubble outside and in."""
    core(s, -200, 200, 0, z1, -187, -137, holes)
    rubble(s, -200, 200, 0, z1, -187, -1, holes, 13, seed)
    rubble(s, -200, 200, 0, z1, -137, +1, holes, 8, seed + 5, coarse=True)
    if frame:
        timber_frame(s, frame, 0, sides=(-1,), seed=seed) if False else None


def _tower(name, holes_by_face, base=False, seed=3, door_frames=()):
    s = new(name)
    s.warp_amp = 0.5
    for k in range(4):
        hs = holes_by_face.get(k, ())
        rot(s, k * 90, lambda hs=hs, k=k: _tower_face(s, 300, hs, seed + k))
    for k, hole in door_frames:
        def fr(hole=hole):
            # frame sits on the outer face y=-200
            x0, x1, z0, z1 = hole
            jamb = 15
            s.box(x0 - jamb, x0, -213, -196, z0, z1 + 22, TIMB, 2.4, seg=2, chips=0.3, res=100, plain=True)
            s.box(x1, x1 + jamb, -213, -196, z0, z1 + 22, TIMB, 2.4, seg=2, chips=0.3, res=100, plain=True)
            s.box(x0 - jamb, x1 + jamb, -213, -196, z1, z1 + 22, TIMB, 2.6, seg=2, chips=0.3, res=110, plain=True)
            rel(s, "plait", x0 - jamb + 1, x1 + jamb - 1, z1 + 2, z1 + 20, -213, -1, 123, 1)
            for xx in (x0 - jamb, x1):
                rel(s, "plait", xx + 2, xx + jamb - 2, z0 + 3, z1 - 3, -213, -1, 125, 1)
        rot(s, k * 90, fr)
    # square corner quoins in dressed stone
    for kx in (-1, 1):
        for ky in (-1, 1):
            z = 0.0
            r = s.rnd
            while z < 299:
                hh = min(r.uniform(28, 40), 300 - z)
                if 300 - (z + hh) < 14:
                    hh = 300 - z
                a, b = (r.uniform(46, 62), r.uniform(26, 36)) if int(z / 34) % 2 else (r.uniform(26, 36), r.uniform(46, 62))
                s.box(kx * 200 - (a if kx > 0 else 0) + (0 if kx > 0 else 0), kx * 200 + (0 if kx > 0 else a) * 1, ky * 200 - (b if ky > 0 else 0), ky * 200 + (0 if ky > 0 else b), z + 0.6, z + hh - 0.6, STONE, 3.2, seg=2, chips=0.4, res=110, lump=0.6) if False else None
                x0 = kx * 200 - (a if kx > 0 else 0)
                x1 = kx * 200 + (a if kx < 0 else 0)
                y0 = ky * 200 - (b if ky > 0 else 0)
                y1 = ky * 200 + (b if ky < 0 else 0)
                s.box(x0 - (4 if kx < 0 else 0), x1 + (4 if kx > 0 else 0), y0 - (4 if ky < 0 else 0), y1 + (4 if ky > 0 else 0), z + 0.6, z + hh - 0.6, STONE, 3.2, seg=2, chips=0.4, res=110, lump=0.6)
                z += hh
    return s.finish()


@ext("Tower_Base_300")
def _():
    """Square stone tower, ground storey, solid. Stack Tower_Mid_300 on it every 300."""
    return _tower("Tower_Base_300", {}, seed=4)


@ext("Tower_Base_Door_300")
def _():
    hole = (-60, 60, 0, 230)
    return _tower("Tower_Base_Door_300", {0: (hole,)}, seed=5, door_frames=[(0, hole)])


def _tower_timber(name, holes_by_face, door_frames=(), seed=3):
    """A timber tower storey: carved corner posts, upright staves, carved rails (stone stays at the foot only)."""
    s = new(name)
    s.warp_amp = 0.5
    for k in range(4):
        hs = holes_by_face.get(k, ())

        def face(hs=hs, k=k):
            _timber_upper(s, -186, 186, 0, 300, hs, -200, -172)
            carved_beam_x(s, -186, 186, -204, 150, 24, 22, seed=seed + k, faces=(-1,))
            carved_beam_x(s, -186, 186, -204, 284, 24, 22, seed=seed + 7 + k, faces=(-1,))
            carved_beam_x(s, -186, 186, -204, 10, 20, 22, seed=seed + 11 + k, faces=(-1,))
        rot(s, k * 90, face)
    for sx in (-1, 1):
        for sy in (-1, 1):
            carved_post(s, sx * 188, sy * 188, 0, 300, half=22, seed=seed + 30 + sx + 2 * sy, cap=False)
    for k, hole in door_frames:
        def fr(hole=hole):
            x0, x1, z0, z1 = hole
            jamb = 15
            s.box(x0 - jamb, x0, -216, -198, z0, z1 + 22, TIMB, 2.4, seg=2, chips=0.3, res=100, plain=True)
            s.box(x1, x1 + jamb, -216, -198, z0, z1 + 22, TIMB, 2.4, seg=2, chips=0.3, res=100, plain=True)
            s.box(x0 - jamb, x1 + jamb, -216, -198, z1, z1 + 22, TIMB, 2.6, seg=2, chips=0.3, res=110, plain=True)
            rel(s, "plait", x0 - jamb + 1, x1 + jamb - 1, z1 + 2, z1 + 20, -216, -1, 123, 1)
        rot(s, k * 90, fr)
    return s.finish()


@ext("Tower_Mid_300")
def _():
    """Timber tower storey with an arrow slit on every side."""
    sl = (-9, 9, 110, 236)
    return _tower_timber("Tower_Mid_300", {k: (sl,) for k in range(4)}, seed=6)


@ext("Tower_Mid_Walkdoor_300")
def _():
    """Timber tower storey with doorways on the two sides that meet the wall-walk (use as the 2nd piece, deck at 600)."""
    hole = (-60, 60, 9, 229)
    return _tower_timber("Tower_Mid_Walkdoor_300", {1: (hole,), 3: (hole,), 0: ((-9, 9, 110, 236),), 2: ((-9, 9, 110, 236),)}, seed=7,
                         door_frames=[(1, hole), (3, hole)])


@ext("Tower_Hoarding_300")
def _():
    """Overhanging timber fighting platform with carved breastwork and shields; four tall posts carry a roof.
    Place on the tower top. Put tower_roof_400 (village kit) on it at z=+222."""
    s = new("Tower_Hoarding_300")
    s.warp_amp = 0.5
    R = 258
    planks_floor(s, -R, R, -R, R, 0, 9, "x", 20, TIMB)
    for y in np.arange(-210, 211, 70.0):
        s.log((-R, y, -22), (R, y, -22), 11, mat=TIMB, seg=8, spacing=80)
    for k in range(4):
        def face():
            for x in (-150, -50, 50, 150):
                s.log((x, -R + 20, -2), (x * 0.8, -170, -100), 9, mat=TIMB, seg=8, spacing=60)
            s.log((-R, -R + 10, -4), (R, -R + 10, -4), 12, mat=TIMB, seg=8, spacing=100)
            n = 5
            for i in range(n):
                xc = -R + 36 + (i + 0.5) * (2 * R - 72) / n
                w = (2 * R - 72) / n - 26
                s.box(xc - w / 2, xc + w / 2, -R + 6, -R + 22, 0, 108, TIMB, 3.0, seg=2, chips=0.4, res=100, plain=True)
                rel(s, "plait", xc - w / 2 + 3, xc + w / 2 - 3, 8, 98, -R + 6, -1, 150 + i, 2)
                sh = PAINT if i % 2 else WALL
                s.log((xc, -R + 1, 52), (xc, -R - 3, 52), 26, mat=sh, seg=18, noise=0, rough=0, bark=0, chamfer=False)
                s.log((xc, -R - 3, 52), (xc, -R - 6, 52), 7, mat=IRON, seg=10, noise=0, rough=0, bark=0, chamfer=False)
        rot(s, k * 90, face)
    for sx in (-1, 1):
        for sy in (-1, 1):
            carved_post(s, sx * (R - 14), sy * (R - 14), 0, 222, half=16, seed=160 + sx + 2 * sy, cap=False)
            dragon(s, V((sx * (R - 14), sy * (R - 14), 226)), math.degrees(math.atan2(sy, sx)), 0.7)
    s.clamp_x(-R - 2, R + 2)
    return s.finish()


# =============================================================== KEEP / JARL'S HALL
def _keep(name, holes=(), seed=3, frame=None):
    s = new(name)
    _t = 26
    stone_wall(s, -200, 200, 0, 300, _t, holes, 14, seed, True, 9)
    r = s.rnd
    x = -200
    while x < 199:
        w = min(r.uniform(70, 120), 200 - x)
        if 200 - (x + w) < 50:
            w = 200 - x
        if not any(h[0] < x + w and h[1] > x and h[2] < 1 for h in holes):
            s.box(x + 1, x + w - 1, -50, -34, 0, r.uniform(30, 42), STONE, 3.4, seg=2, chips=0.5, res=110, lump=1.0)
        x += w
    # carved timber string-course between storeys
    s.box(-200, 200, -44, -36, 288, 300, TIMB, 2.4, seg=2, chips=0.3, res=110, plain=True)
    rel(s, "plait", -199, 199, 289, 299, -44, -1, 30 + seed, 1)
    return s


@ext("Keep_Wall_300")
def _():
    """Jarl's hall wall, one 300 storey of stone. Stack two for a two-storey hall."""
    s = _keep("Keep_Wall_300", (), 3)
    s.clamp_x(-200, 200)
    return s.finish()


@ext("Keep_Wall_Window_300")
def _():
    hole = (-34, 34, 120, 240)
    s = _keep("Keep_Wall_Window_300", (hole,), 4)
    timber_frame(s, hole, 40, sides=(-1,), jamb=14, depth=9, seed=40, sill=True)
    timber_frame(s, hole, 33, sides=(1,), jamb=12, depth=8, seed=41, sill=True)
    for k in range(-1, 2):
        s.box(k * 20 - 1.6, k * 20 + 1.6, -22, -16, 122, 238, IRON, 0.6)
    s.clamp_x(-200, 200)
    return s.finish()


@ext("Keep_Wall_Door_300")
def _():
    """Great door of the hall: carved portal, dragon heads on the lintel. Passage 200 wide, 250 high."""
    hole = (-100, 100, 0, 250)
    s = _keep("Keep_Wall_Door_300", (hole,), 5)
    for fs in (-1, 1):
        yf = fs * (40 if fs < 0 else 33)
        for sx in (-1, 1):
            carved_post(s, sx * 118, fs * 52 if fs < 0 else fs * 45, 0, 262, half=19, seed=50 + sx, cap=False)
        s.box(-142, 142, (-72 if fs < 0 else 26), (-30 if fs < 0 else 64), 262, 300, TIMB, 3.2, seg=2, chips=0.4, res=120, plain=True)
        rel(s, "plait", -140, 140, 266, 296, (-72 if fs < 0 else 64), fs, 55 + fs, 2)
    for sx in (-1, 1):
        dragon(s, V((sx * 118, -52, 270)), -90 + sx * 25, 0.7)
    s.box(-102, 102, -26, 26, 250, 268, TIMB, 3.0, seg=2, chips=0.3, res=100, plain=True)
    s.clamp_x(-200, 200)
    return s.finish()


@ext("Keep_Corner_Pier_300")
def _():
    """Stone corner pier of the hall with a carved timber post on its outside corner. Stack per storey."""
    s = new("Keep_Corner_Pier_300")
    s.warp_amp = 0.4
    core(s, -45, 45, 0, 300, -45, 45)
    z = 0.0
    r = s.rnd
    while z < 299:
        hh = min(r.uniform(28, 40), 300 - z)
        if 300 - (z + hh) < 14:
            hh = 300 - z
        a, b = (r.uniform(52, 70), r.uniform(30, 40)) if int(z / 34) % 2 else (r.uniform(30, 40), r.uniform(52, 70))
        s.box(-50, -50 + a, -50, -50 + b, z + 0.6, z + hh - 0.6, STONE, 3.2, seg=2, chips=0.4, res=110, lump=0.6)
        s.box(50 - b, 50, -50, -50 + a, z + 0.6, z + hh - 0.6, STONE, 3.2, seg=2, chips=0.4, res=110, lump=0.6) if False else None
        z += hh
    for kx in (-1, 1):
        for ky in (-1, 1):
            z = 0.0
            while z < 299:
                hh = min(r.uniform(28, 40), 300 - z)
                if 300 - (z + hh) < 14:
                    hh = 300 - z
                a, b = (r.uniform(52, 70), r.uniform(30, 40)) if int(z / 34) % 2 else (r.uniform(30, 40), r.uniform(52, 70))
                x0 = kx * 50 - (a if kx > 0 else 0)
                x1 = kx * 50 + (a if kx < 0 else 0)
                y0 = ky * 50 - (b if ky > 0 else 0)
                y1 = ky * 50 + (b if ky < 0 else 0)
                s.box(x0, x1, y0, y1, z + 0.6, z + hh - 0.6, STONE, 3.2, seg=2, chips=0.4, res=110, lump=0.6)
                z += hh
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.box(sx * 50 - 3, sx * 50 + 3, sy * 50 - 3, sy * 50 + 3, 0, 300, STONE, 0.6, plain=True) if False else None
    s.box(-44, 44, -44, 44, 0, 300, STONE, 0.6, plain=True)
    return s.finish()


@ext("Keep_Upper_Jetty_300")
def _():
    """Timber upper storey that leans out 20 cm over the stone: bressumer on carved brackets, vertical staves, plate beam.
    Put at the top of the stone storeys; village roof pieces sit on it at +300."""
    return _jetty("Keep_Upper_Jetty_300", False)


@ext("Keep_Upper_Jetty_Window_300")
def _():
    return _jetty("Keep_Upper_Jetty_Window_300", True)


def _jetty(name, window):
    s = new(name)
    s.warp_amp = 0.5
    s.box(-200, 200, -62, -22, 0, 36, TIMB, 3.4, seg=2, chips=0.4, res=120, plain=True)
    rel(s, "plait", -199, 199, 5, 31, -62, -1, 61, 2)
    for x in (-150, -50, 50, 150):
        s.prism([(-37, -48), (-37, 0), (-62, 0)], x - 9, x + 9, TIMB)
        scroll(s, x, -20, -64, 14, 1 if x > 0 else -1, 3.2, turns=1.1, mat=TIMB)
    n = 18
    sw = 400.0 / n
    rr = s.rnd
    for i in range(n):
        xa, xb = -200 + i * sw + 0.5, -200 + (i + 1) * sw - 0.5
        xm = (xa + xb) / 2
        if window and abs(xm) < 64:
            s.box(xa, xb, -56, -42, 36, 90, WALL, 1.6, seg=2, chips=0.3, res=100)
            s.box(xa, xb, -56, -42, 215, 270, WALL, 1.6, seg=2, chips=0.3, res=100)
        else:
            s.box(xa, xb, -56, -42, 36, 270, WALL, 1.6, seg=2, chips=0.3, res=100)
        s.box(xa, xb, 20, 30, 36, 270, WALL, 1.4, seg=2, res=100)
    if window:
        hole = (-60, 60, 90, 215)
        timber_frame(s, hole, 49, sides=(-1,), jamb=15, depth=10, seed=70, sill=True)
        s.box(-60, 60, -40, 26, 86, 92, TIMB, 1.4, plain=True)
        for k in range(-2, 3):
            s.box(k * 22 - 1.5, k * 22 + 1.5, -50, -46, 92, 213, TIMB, 0.8)
    s.box(-200, 200, -62, -22, 264, 300, TIMB, 3.2, seg=2, chips=0.4, res=120, plain=True)
    rel(s, "plait", -199, 199, 268, 296, -62, -1, 65, 2)
    s.box(-200, 200, 12, 36, 264, 300, TIMB, 2.4, seg=2, plain=True)
    # dragon-head bressumer ends are on the corner posts; add a carved scroll band under the plate
    s.clamp_x(-200, 200)
    return s.finish()


def _outer_stair(s):
    n = 15
    run = 400.0 / n
    stair_body(s, "x", -200, run, n, -190, -60, 20.0, seed=13, side_lo=True, side_hi=False, wood=True)
    for i in range(n):
        xa = -200 + i * run
        top = (i + 1) * 20.0
        s.box(xa - 1.0, xa + run + 0.5, -192, -58, top - 22, top, ROOF, 1.6, seg=2, chips=0.3, res=100, lump=0.3)


@ext("Keep_Stair_Outer_400")
def _():
    """Stone stair along the outside of a keep wall (wall face at y=-50), climbing 300 towards +x to a doorway landing.
    The landing's floor is at z=300. Balustrade of carved timber on the open side."""
    s = new("Keep_Stair_Outer_400")
    s.warp_amp = 0.4
    _outer_stair(s)
    for i in range(0, 15, 2):
        xa = -200 + i * (400 / 15) + 13
        s.log((xa, -190, (i + 1) * 20), (xa, -190, (i + 1) * 20 + 90), 5, mat=TIMB, seg=6)
    s.log((-200, -190, 108), (200, -190, 390), 5.5, mat=TIMB, seg=6, spacing=60)
    return s.finish()


@ext("Keep_Door_Leaf_L_100")
def _():
    return _hall_leaf("Keep_Door_Leaf_L_100", False)


@ext("Keep_Door_Leaf_R_100")
def _():
    return _hall_leaf("Keep_Door_Leaf_R_100", True)


def _hall_leaf(name, mirror):
    s = new(name)
    w, h = 100, 246
    n = 6
    bw = w / n
    for i in range(n):
        s.box(i * bw + 0.5, (i + 1) * bw - 0.5, -6, 6, 0, h - s.rnd.uniform(0, 2), TIMB, 1.2, seg=2, chips=0.3, res=100)
    for z in (40, 123, 206):
        s.box(0, w, -8, 8, z - 7, z + 7, IRON, 1.2, seg=2)
        for k in range(6):
            s.blob((8 + k * 16.5, -8.8, z), (2.6, 1.8, 2.6), IRON, sub=1, noise=0)
    for fs in (-1, 1):
        rel(s, "plait", 6, w - 6, 90, 116, fs * 8.2, fs, 77 + fs, 2)
    s.log((w - 14, -9, 123), (w - 14, -12, 123), 9, mat=IRON, seg=12, noise=0, rough=0, bark=0, chamfer=False)
    if mirror:
        s.mirror_x()
    s.warp_amp = 0.3
    return s.finish()


@ext("Brazier_Stand")
def _():
    """Iron fire bowl on three carved legs, for walls, gates and halls."""
    s = new("Brazier_Stand")
    s.warp_amp = 0.0
    for k in range(3):
        a = k * 2 * math.pi / 3
        s.log((math.cos(a) * 38, math.sin(a) * 38, 0), (math.cos(a) * 12, math.sin(a) * 12, 92), 5, 3.5, mat=IRON, seg=8, noise=0)
    s.log((0, 0, 86), (0, 0, 96), 36, mat=IRON, seg=16, noise=0, rough=0, bark=0, chamfer=False)
    s.log((0, 0, 96), (0, 0, 118), 38, 30, mat=IRON, seg=16, noise=0, rough=0, bark=0, chamfer=False)
    s.log((0, 0, 117), (0, 0, 119), 33, mat=IRON, seg=16, noise=0, rough=0, bark=0, chamfer=False)
    for k in range(9):
        a = k * 0.7
        s.blob((math.cos(a) * 14, math.sin(a) * 14, 119), (8, 7, 5), CLOTH if False else IRON, sub=1, noise=0.3)
    return s.finish()
