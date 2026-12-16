"""Shell pieces: walls, posts, floors, ceilings, trusses, stairs. 4 m cell, 3 m storey. Room side of a wall is +y."""
from lib import *


def holes_wall(name, holes, stone=False, arch=False):
    """A 4 m x 3 m wall bay. holes = [(x0, x1, z0, z1)]. Plank walls: lap siding outside (-y), planks inside (+y)."""
    P = Piece(name)
    L = 4.0
    if stone:
        Q = Piece('s', seed=11 + len(holes))
        rubble_wall(Q, -L / 2, L / 2, 0, H, 0.5, holes=holes)
        P.absorb(Q)
        # timber wainscot on the room face, a heavy plate beam on top
        for s in (1,):
            planks_y = 0.25 + 0.03
        P.blk((0, 0.31, H - 0.12), (L, 0.12, 0.24), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.005)
        x = -L / 2 + 0.18
        while x < L / 2 - 0.1:
            if not any(h[0] - 0.1 < x < h[1] + 0.1 for h in holes):
                spike(P, (x, 0.33, H - 0.24), (x, 0.33, H - 0.6), 0.26, 'hide')
            x += 0.36
        for h in holes:
            P.blk(((h[0] + h[1]) / 2, 0.0, h[3] + 0.1), (h[1] - h[0] + 0.6, 0.6, 0.22), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
        return P
    xs = [-L / 2] + sorted(sum(([h[0], h[1]] for h in holes), [])) + [L / 2]
    # columns between holes, full height
    for a, b in zip(xs[0::2], xs[1::2]):
        panel(P, a, b, 0, H)
    for h in holes:
        x0, x1, z0, z1 = h
        if z0 > 0.05:
            panel(P, x0, x1, 0, z0)
        if z1 < H - 0.05:
            panel(P, x0, x1, z1, H)
        opening_frame(P, x0, x1, z0, z1, sill=z0 > 0.3)
    # end posts, room-side pilasters, trim
    for sx in (-1, 1):
        carved_post(P, sx * (L / 2 - 0.2), -0.2, 0, H)
        pilaster(P, sx * (L / 2 - 0.17), 0, H)
    inner_trim(P, -L / 2 + 0.3, L / 2 - 0.3, base=True)
    return P


def wall_plain():
    return holes_wall('SM_OrcI_Wall_Plank_Plain', [])


def wall_door():
    return holes_wall('SM_OrcI_Wall_Plank_Door', [(-0.65, 0.65, 0.0, 2.4)])


def wall_window():
    P = holes_wall('SM_OrcI_Wall_Plank_Window', [(-0.65, 0.65, 1.05, 2.25)])
    # lattice and two half-open hide shutters on the room face
    for k in range(-3, 4):
        P.beam((k * 0.17, 0.0, 1.1), (k * 0.17 + 0.25, 0.0, 2.2), 0.035, 'timber')
        P.beam((k * 0.17 + 0.25, 0.0, 1.1), (k * 0.17, 0.0, 2.2), 0.035, 'timber')
    for sx in (-1, 1):
        P.blk((sx * 0.98, 0.38, 1.65), (0.62, 0.05, 1.1), 'timber', basis=((1, 0, 0), (0, 1, 0), (0, 0, 1)), bevel=0.02, lump=0.004, res=0.4, wonky=0.006)
        P.blk((sx * 0.98, 0.42, 1.65), (0.5, 0.03, 0.95), 'hide', bevel=0.015, lump=0.01, res=0.4, wonky=0.01)
    return P


def wall_stone_plain():
    return holes_wall('SM_OrcI_Wall_Stone_Plain', [], stone=True)


def wall_stone_door():
    return holes_wall('SM_OrcI_Wall_Stone_Door', [(-0.7, 0.7, 0.0, 2.45)], stone=True)


def wall_stone_window():
    return holes_wall('SM_OrcI_Wall_Stone_Window', [(-0.5, 0.5, 1.2, 2.2)], stone=True)


def wall_arch():
    """A 4 m wall bay opened by a pointed timber arch (open arcade between rooms)."""
    P = Piece('SM_OrcI_Wall_Plank_Arch')
    L = 4.0
    W, Hs = 1.0, 2.0          # half opening width, springing height
    # side panels
    panel(P, -L / 2, -W, 0, H)
    panel(P, W, L / 2, 0, H)
    # spandrel above the arch: planks from the apex line up
    Pk = Piece('p')
    panel(Pk, -W, W, 2.95, H)
    P.absorb(Pk)
    for s in (-1, 1):
        # two timbers per side bend up to a point, nested, like the cliff-village arcades
        for off, w in ((0.0, 0.2), (0.16, 0.12)):
            pts = []
            for i in range(9):
                t = i / 8
                x = s * (W - off) * (1 - t * 0.97)
                z = Hs + 0.0 + (2.95 - Hs - off * 0.5) * (math.sin(t * math.pi / 2) ** 0.8) + (0.3 * t * t)
                pts.append((x, 0.0, z))
            sweep(P, pts, w, w * 0.8, 'timber')
        P.blk((s * W, 0.0, Hs / 2), (0.22, 0.34, Hs), 'timber', bevel=0.05, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
        P.blk((s * W, 0.0, Hs + 0.05), (0.34, 0.4, 0.14), 'timber', bevel=0.04, res=0.5)
        carved_post(P, s * (L / 2 - 0.2), -0.2, 0, H)
        pilaster(P, s * (L / 2 - 0.17), 0, H)
    # tooth frieze along the opening
    x = -0.8
    while x < 0.9:
        spike(P, (x, 0.03, 2.95 - abs(x) * 0.3), (x, 0.03, 2.55 - abs(x) * 0.3), 0.24, 'hide')
        x += 0.32
    inner_trim(P, -L / 2 + 0.3, L / 2 - 0.3, base=False, rail=False)
    return P


def corner_post():
    """A fat carved corner/T post, 3 m. Hides the join where two walls meet at 90 degrees."""
    P = Piece('SM_OrcI_Corner_Post_3m')
    P.blk((0, 0, H / 2), (0.5, 0.5, H), 'timber', bevel=0.08, lump=0.01, res=0.4, wonky=0.012, chips=0.03)
    for f in (0.12, 0.4, 0.66):
        P.blk((0, 0, H * f), (0.62, 0.62, 0.1), 'timber', bevel=0.03, res=0.5, wonky=0.006)
        P.blk((0, 0, H * f + 0.11), (0.54, 0.54, 0.07), 'hide', bevel=0.02, res=0.5)
    for i, (w, hh) in enumerate(((0.6, 0.14), (0.7, 0.14), (0.8, 0.16))):
        P.blk((0, 0, H - 0.3 + i * 0.15), (w, w, hh), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.006)
    for a in (0, 90, 180, 270):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        tusk(P, (0.27 * ca, 0.27 * sa, 2.2), (ca * 0.6, sa * 0.6, 0.5), (ca, sa, -0.15), 0.34, 0.07)
    return P


def pillar_carved():
    P = Piece('SM_OrcI_Pillar_Carved_3m')
    carved_post(P, 0, 0, 0, H)
    P.blk((0, 0, 0.15), (0.55, 0.55, 0.3), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.02, chips=0.06)
    # braces up to the beam above
    for sx in (-1, 1):
        P.beam((sx * 0.1, 0, H - 0.5), (sx * 0.85, 0, H), 0.13, 'timber')
    return P


def lattice_screen():
    """A free-standing lattice partition, 4 m long, 3 m tall (rooms inside a longhouse)."""
    P = Piece('SM_OrcI_Partition_Lattice_4m')
    L = 4.0
    P.box(-L / 2, -0.07, 0, L / 2, 0.07, 0.2, 'timber', j=0.004)
    P.box(-L / 2, -0.07, 2.65, L / 2, 0.07, 2.8, 'timber', j=0.004)
    for sx in (-1, 1):
        carved_post(P, sx * (L / 2 - 0.15), 0, 0, H)
    P.box(-L / 2 + 0.3, -0.045, 0.2, L / 2 - 0.3, 0.045, 2.65, 'timber', j=0.002)
    # open diamond lattice: two layers of slats
    n = 12
    for k in range(-2, n + 2):
        x0 = -L / 2 + 0.3 + k * 0.3
        for sgn, yy in ((1, -0.05), (-1, 0.05)):
            a = (x0, yy, 0.2)
            b = (x0 + sgn * 2.45 * 0.5, yy, 2.65)
            xa, xb = sorted((a[0], b[0]))
            if xb < -L / 2 + 0.3 or xa > L / 2 - 0.3:
                continue
            P.beam((max(min(a[0], L / 2 - 0.3), -L / 2 + 0.3), yy, 0.2), (max(min(b[0], L / 2 - 0.3), -L / 2 + 0.3), yy, 2.65), 0.05, 'timber')
    # hide curtain tied on one third
    hide_sheet(P, (1.0, 0.13, 1.55), 1.3, 1.9, basis=((1, 0, 0), (0, 1, 0), (0, 0, 1)), amp=0.05, edge=0.12)
    return P


def half_wall():
    """A waist-high plank partition with a carved rail, 4 m: stalls, bed alcoves."""
    P = Piece('SM_OrcI_Wall_Half_4m')
    L = 4.0
    panel(P, -L / 2, L / 2, 0, 1.15)
    P.blk((0, 0, 1.2), (L, 0.28, 0.1), 'timber', bevel=0.035, lump=0.005, res=0.5, wonky=0.005)
    for sx in (-1, 1):
        P.blk((sx * (L / 2 - 0.12), 0, 0.7), (0.24, 0.3, 1.4), 'timber', bevel=0.05, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
        tusk(P, (sx * (L / 2 - 0.12), 0, 1.4), (0, 0, 1), (sx * 0.4, 0, 0.2), 0.55, 0.1)
    x = -L / 2 + 0.4
    while x < L / 2 - 0.3:
        spike(P, (x, 0.17, 1.1), (x, 0.17, 0.78), 0.24, 'hide')
        x += 0.34
    return P


# ---------------------------------------------------------------- floors
def floor_plank():
    with alias(timber='floor'):
        return _floor_plank()


def _floor_plank():
    """4 x 4 plank floor, top at z = 0, planks along x, with joists below. Stack at z = 3 for an upper floor."""
    P = Piece('SM_OrcI_Floor_Plank_4x4')
    for j in range(5):
        y = -1.8 + j * 0.9
        P.blk((0, y, -0.2), (4.0, 0.22, 0.3), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.006, chips=0.02)
    n = 19
    bw = 4.0 / 1  # not used
    y = -2.0
    w = 4.0 / n
    for i in range(n):
        yy = -2.0 + (i + 0.5) * w
        k = P.r.uniform(0.7, 1.0)
        # boards in two staggered lengths
        cut = P.r.choice((-0.9, 0.0, 0.8, 1.3))
        for xa, xb in ((-2.0, cut), (cut, 2.0)) if abs(cut) > 0.01 else ((-2.0, 2.0),):
            if xb - xa < 0.2:
                continue
            P.blk(((xa + xb) / 2, yy, -0.04), ((xb - xa) - 0.012, w - 0.012, 0.08), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.003, chips=0.008,
                  shade=(k, k, k))
    return P


def floor_stone():
    with alias(stone='floor'):
        return _floor_stone()


def _floor_stone():
    """4 x 4 irregular flagstone floor, top at z = 0."""
    P = Piece('SM_OrcI_Floor_Stone_4x4')
    P.box(-2, -2, -0.3, 2, 2, -0.1, 'stone', j=0.0)
    ys = [-2.0]
    while ys[-1] < 2.0 - 1e-6:
        ys.append(min(2.0, ys[-1] + P.r.uniform(0.7, 1.3)))
    if 2.0 - ys[-2] < 0.5:
        ys.pop(-2)
    for ya, yb in zip(ys, ys[1:]):
        xs = [-2.0]
        while xs[-1] < 2.0 - 1e-6:
            xs.append(min(2.0, xs[-1] + P.r.uniform(0.7, 1.5)))
        if 2.0 - xs[-2] < 0.5 and len(xs) > 2:
            xs.pop(-2)
        for xa, xb in zip(xs, xs[1:]):
            k = P.r.uniform(0.65, 1.0)
            edge = xa < -1.99 or xb > 1.99 or ya < -1.99 or yb > 1.99
            P.blk(((xa + xb) / 2, (ya + yb) / 2, -0.07), (xb - xa - 0.035, yb - ya - 0.035, 0.2), 'stone', bevel=0.05, lump=0.012, res=0.5,
                  wonky=0.006 if edge else 0.03, chips=0.06, shade=(k, k, k))
    return P


def floor_stair_cutout():
    with alias(timber='floor'):
        return _floor_stair_cutout()


def _floor_stair_cutout():
    """4 x 4 plank floor with a 1.7 m wide stair hole along x (the stair arrives at the +x edge), rail across the far end."""
    P = Piece('SM_OrcI_Floor_Stair_Cutout_4x4')
    W = 0.85
    for sy in (-1, 1):
        ya, yb = (W, 2.0) if sy > 0 else (-2.0, -W)
        n = int(round((yb - ya) / 0.21))
        w = (yb - ya) / n
        for i in range(n):
            yy = ya + (i + 0.5) * w
            k = P.r.uniform(0.7, 1.0)
            P.blk((0, yy, -0.04), (3.99, w - 0.012, 0.08), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.003, chips=0.008, shade=(k, k, k))
        P.blk((0, sy * (W + 0.1), -0.22), (4.0, 0.22, 0.3), 'timber', bevel=0.03, res=0.5, wonky=0.006)
        P.blk((0, sy * 1.7, -0.22), (4.0, 0.22, 0.3), 'timber', bevel=0.03, res=0.5, wonky=0.006)
        P.blk((0, sy * (W + 0.02), 0.03), (4.0, 0.09, 0.14), 'timber', bevel=0.03, res=0.5, wonky=0.004)  # trim round the hole
    for sx in (-1, 1):
        P.blk((sx * 1.9, 0, -0.22), (0.22, 1.9, 0.3), 'timber', bevel=0.03, res=0.5, wonky=0.006)
    P.blk((-1.9, 0, -0.22), (0.22, 1.9, 0.3), 'timber', bevel=0.03, res=0.5)
    # rail across the far (-x) end of the hole
    for sy in (-1, 1):
        carved_post(P, -1.88, sy * 0.78, 0.0, 1.15)
    P.blk((-1.88, 0, 1.1), (0.12, 1.6, 0.1), 'timber', bevel=0.03, res=0.5, wonky=0.004)
    P.blk((-1.88, 0, 0.55), (0.07, 1.5, 0.07), 'timber', bevel=0.02, res=0.5)
    return P


def loft_rail():
    """4 m balustrade along an upper-floor edge: carved posts, crossed slats, tusk caps. Rail runs along x, drop side is -y."""
    P = Piece('SM_OrcI_Loft_Rail_4m')
    for sx in (-1, 1):
        carved_post(P, sx * 1.9, 0, 0, 1.25)
        tusk(P, (sx * 1.9, 0, 1.2), (0, -0.2, 1), (0, -1, 0.35), 0.45, 0.09)
    P.blk((0, 0, 1.12), (3.9, 0.12, 0.1), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.004)
    P.blk((0, 0, 0.18), (3.9, 0.1, 0.1), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.004)
    for k in range(7):
        x0 = -1.75 + k * 0.5
        P.beam((x0, 0, 0.2), (x0 + 0.5, 0, 1.1), 0.05, 'timber')
        P.beam((x0 + 0.5, 0, 0.2), (x0, 0, 1.1), 0.05, 'timber')
    return P


# ---------------------------------------------------------------- ceiling and roof timbers
def ceiling_beamed():
    """4 x 4 ceiling (underside of the floor above): two heavy carved cross beams, joists, planks. Place with its top at z = 3."""
    P = Piece('SM_OrcI_Ceiling_Beamed_4x4')
    z0 = H
    for j in range(5):
        y = -1.8 + j * 0.9
        P.blk((0, y, z0 - 0.28), (4.0, 0.2, 0.26), 'timber', bevel=0.03, lump=0.005, res=0.5, wonky=0.005, chips=0.02)
    n = 19
    w = 4.0 / n
    for i in range(n):
        k = P.r.uniform(0.7, 1.0)
        P.blk((0, -2.0 + (i + 0.5) * w, z0 - 0.07), (3.99, w - 0.012, 0.1), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.003, shade=(k, k, k))
    for x in (-1.0, 1.0):
        P.blk((x, 0, z0 - 0.5), (0.4, 3.96, 0.42), 'timber', bevel=0.06, lump=0.008, res=0.4, wonky=0.012, chips=0.03)
        for y in (-1.5, 0.0, 1.5):          # hide lashing
            P.blk((x, y, z0 - 0.5), (0.46, 0.1, 0.48), 'hide', bevel=0.02, lump=0.008, res=0.5)
        for sy in (-1, 1):
            tusk(P, (x, sy * 1.97, z0 - 0.5), (0, sy * 0.5, 0.1), (0, sy, -0.4), 0.4, 0.09)
    return P


def beam_carved():
    """A single 4 m tie beam with horn-cut ends and a tooth frieze, 0.4 deep (sits just under the ceiling at z = 3)."""
    P = Piece('SM_OrcI_Beam_Carved_4m')
    P.blk((0, 0, H - 0.25), (4.0, 0.36, 0.42), 'timber', bevel=0.06, lump=0.008, res=0.4, wonky=0.012, chips=0.03)
    for sx in (-1, 1):
        sweep(P, [(sx * 1.9, 0, H - 0.04), (sx * 2.0, 0, H + 0.15), (sx * 1.95, 0, H + 0.35)], 0.28, 0.12, 'timber')
    dentils(P, (-1.9, 0, H - 0.46), (1.9, 0, H - 0.46), w=0.3, gap=0.2, drop=0.09)
    x = -1.8
    while x < 1.9:
        spike(P, (x, -0.2, H - 0.45), (x, -0.2, H - 0.8), 0.26, 'hide')
        spike(P, (x, 0.2, H - 0.45), (x, 0.2, H - 0.8), 0.26, 'hide')
        x += 0.36
    for x in (-1.0, 1.0):
        P.blk((x, 0, H - 0.25), (0.14, 0.42, 0.5), 'hide', bevel=0.02, lump=0.008, res=0.5)
    return P


def truss(span, name):
    """Carved open A-frame roof truss (56 degrees like the roofs). Tie beam at z = 0 (sits on the top-storey wall plate); spans y, centre at the origin.
    Cambered rafters with dentil courses, curved knee braces, collar with a pierced diamond lattice above it, an octagonal king post with
    hide lashings, scrolled tie-beam ends, tooth frieze and a tusk crown."""
    P = Piece(name)
    hs = span / 2
    ridge = hs * math.tan(math.radians(56))
    P.blk((0, 0, 0.0), (0.34, span + 0.5, 0.36), 'timber', bevel=0.07, lump=0.008, res=0.4, wonky=0.012, chips=0.03)
    dentils(P, (0, -hs, -0.18), (0, hs, -0.18), w=0.18, gap=0.24, drop=0.1)
    for s in (-1, 1):
        # scrolled tie-beam end: a curl rising and turning in
        sweep(P, [(0, s * (hs + 0.22), 0.0), (0, s * (hs + 0.3), 0.2), (0, s * (hs + 0.22), 0.4), (0, s * (hs + 0.08), 0.42), (0, s * (hs + 0.05), 0.3)], 0.26, 0.1, 'timber', up=(1, 0, 0))
        # cambered rafter (a gentle bow) built from short segments
        pts = []
        for k in range(9):
            t = k / 8
            y = s * (hs + 0.25) * (1 - t)
            z = 0.1 + (ridge - 0.1) * t + 0.12 * math.sin(math.pi * t)
            pts.append((0, y, z))
        sweep(P, pts, 0.26, 0.2, 'timber', up=(1, 0, 0))
        dentils(P, (0.0, s * (hs + 0.2), 0.0), (0.0, s * 0.1, ridge - 0.15), w=0.16, gap=0.22, drop=0.08, up=(1, 0, 0))
        # curved knee brace tie -> rafter
        sweep(P, [(0, s * (hs - 0.15), 0.18), (0, s * (hs * 0.78), 0.34 + ridge * 0.05), (0, s * (hs * 0.6), 0.72 + ridge * 0.14), (0, s * (hs * 0.5), ridge * 0.32)], 0.2, 0.13, 'timber', up=(1, 0, 0))
        # rafter tooth frieze under the collar
        for k in range(1, 5):
            t = 0.12 + k * 0.1
            spike(P, (0.2, s * hs * (1 - t), ridge * t), (0.2, s * hs * (1 - t), ridge * t - 0.3), 0.2, 'hide')
        tusk(P, (0, s * 0.08, ridge + 0.05), (0, s * 0.3, 1), (0, s, 0.3), 0.85, 0.13)
    zc = ridge * 0.55
    wc = 2 * hs * (1 - zc / ridge) * 0.98
    P.blk((0, 0, zc), (0.26, wc, 0.26), 'timber', bevel=0.05, lump=0.006, res=0.4, wonky=0.01, chips=0.02)
    # pierced lattice between collar and ridge
    wl = wc * 0.9
    for k in range(-3, 4):
        P.beam((0.0, k * wl / 7, zc + 0.12), (0.0, (k + 1.5) * wl / 7, zc + 0.12 + (ridge - zc) * 0.5), 0.06, 'timber', up=(1, 0, 0))
        P.beam((0.0, k * wl / 7, zc + 0.12), (0.0, (k - 1.5) * wl / 7, zc + 0.12 + (ridge - zc) * 0.5), 0.06, 'timber', up=(1, 0, 0))
    # king post: octagonal shaft with chamfers, collar caps, lashings
    for q in (0, 45):
        P.blk((0, 0, ridge * 0.5), (0.3, 0.3, ridge), 'timber', basis=((math.cos(math.radians(q)), math.sin(math.radians(q)), 0),
                                                                          (-math.sin(math.radians(q)), math.cos(math.radians(q)), 0), (0, 0, 1)),
              bevel=0.05, lump=0.006, res=0.4, wonky=0.008, chips=0.02)
    for z in (0.35, ridge * 0.3, zc):
        P.blk((0, 0, z), (0.44, 0.44, 0.1), 'timber', bevel=0.035, res=0.5)
        P.blk((0, 0, z + 0.11), (0.37, 0.37, 0.08), 'hide', bevel=0.02, res=0.5)
    return P


def stair_straight():
    """Interior timber stair, 12 steps, 3 m rise over 4 m run, 1.6 m wide, along +x from x = -2 (bottom, z = 0) to x = +2 (top, z = 3)."""
    P = Piece('SM_OrcI_Stair_Straight_3m')
    n = 12
    rs, run = H / n, 4.0 / n
    for k in range(n):
        x0 = -2 + k * run
        sh = P.r.uniform(0.75, 0.95)
        P.blk((x0 + run / 2 + 0.03, 0, (k + 1) * rs - 0.05), (run + 0.1, 1.5, 0.1), 'timber', bevel=0.02, lump=0.004, res=0.5, wonky=0.005, chips=0.02,
              shade=(sh, sh, sh))
        P.blk((x0 + 0.02, 0, k * rs + rs / 2 - 0.05), (0.05, 1.46, rs - 0.02), 'timber', bevel=0.012, res=0.6, wonky=0.003)
    for sy in (-1, 1):
        P.beam((-2.1, sy * 0.78, -0.1), (2.1, sy * 0.78, H - 0.1), 0.3, 'timber', up=(0, 0, 1))
        for k in (0, 4, 8, 12):
            x = -2 + k * run
            carved_post(P, min(x, 1.88), sy * 0.78, k * rs, k * rs + 1.1) if k in (0, 12) else None
        P.beam((-1.88, sy * 0.78, 1.05), (1.88, sy * 0.78, H + 1.05), 0.09, 'timber')
        P.beam((-1.88, sy * 0.78, 0.5), (1.88, sy * 0.78, H + 0.5), 0.05, 'timber')
        for k in range(1, 12, 2):
            x = -2 + k * run
            P.blk((x, sy * 0.78, k * rs + 0.5), (0.08, 0.08, 1.0), 'timber', bevel=0.015, res=0.6, wonky=0.003)
    return P


def ladder():
    P = Piece('SM_OrcI_Ladder_3m')
    for sy in (-1, 1):
        P.blk((0, sy * 0.3, 1.6), (0.1, 0.1, 3.2), 'timber', bevel=0.025, lump=0.005, res=0.5, wonky=0.008, chips=0.01)
    for k in range(11):
        z = 0.3 + k * 0.28
        P.blk((0, 0, z), (0.08, 0.64, 0.07), 'timber', bevel=0.02, res=0.5, wonky=0.004)
    for sy in (-1, 1):
        tusk(P, (0, sy * 0.3, 3.15), (0, 0, 1), (0, sy, 0.2), 0.3, 0.06)
    return P


def post_braced_heavy():
    """Tavern-style heavy post: 0.6 m chamfered timber on a stone plinth, big carved capital, and two curved knee braces to a stub cross-beam.
    Place under a cross beam at z = 3; braces reach 1.1 m either side along x."""
    P = Piece('SM_OrcI_Post_Braced_Heavy_3m')
    P.blk((0, 0, 0.18), (0.95, 0.95, 0.36), 'stone', bevel=0.06, lump=0.015, res=0.4, wonky=0.025, chips=0.07)
    for q in (0, 45):
        c, s_ = math.cos(math.radians(q)), math.sin(math.radians(q))
        P.blk((0, 0, H / 2 + 0.18), (0.58, 0.58, H - 0.36), 'timber', basis=((c, s_, 0), (-s_, c, 0), (0, 0, 1)), bevel=0.06, lump=0.01, res=0.35, wonky=0.012, chips=0.03)
    for z in (0.7, 1.5):
        P.blk((0, 0, z), (0.7, 0.7, 0.1), 'timber', bevel=0.03, res=0.5)
        P.blk((0, 0, z + 0.11), (0.62, 0.62, 0.08), 'hide', bevel=0.02, res=0.5)
    P.blk((0, 0, H - 0.12), (0.9, 0.9, 0.24), 'timber', bevel=0.05, lump=0.006, res=0.4, wonky=0.01, chips=0.02)
    P.blk((0, 0, H - 0.42), (0.76, 0.76, 0.16), 'timber', bevel=0.04, res=0.5)
    P.blk((0, 0, H + 0.2), (3.0, 0.42, 0.4), 'timber', bevel=0.06, lump=0.008, res=0.4, wonky=0.012, chips=0.03)
    dentils(P, (-1.45, 0, H), (1.45, 0, H), w=0.34, gap=0.2, drop=0.1)
    for s in (-1, 1):
        sweep(P, [(s * 0.3, 0, H - 0.5), (s * 0.62, 0, H - 0.3), (s * 0.95, 0, H - 0.05), (s * 1.1, 0, H)], 0.3, 0.2, 'timber', up=(0, 1, 0))
        sweep(P, [(s * 0.3, 0, H - 0.55), (s * 0.8, 0, H - 0.52), (s * 1.1, 0, H - 0.1)], 0.16, 0.12, 'timber', up=(0, 1, 0))
        tusk(P, (s * 1.45, 0, H + 0.2), (s * 1.0, 0, 0.3), (s * 0.2, 0, 1), 0.45, 0.09)
    return P
