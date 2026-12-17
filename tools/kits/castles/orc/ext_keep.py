"""Exterior castle: gatehouse (12 x 8, passage along y), war keep (12 x 12 storeys), gate parts, stairs."""
from castle_lib import *
from hero_house import carved_post
from ext_walls import WT, WALK, parapet, walk_deck, dressing
from ext_towers import TT, shell, door_frame, hoarding, hip_roof, log_ends_tower
from carving import carve_post


def crown(P, w, d, z, merl=True, hoard=True, half_out=0.0):
    """Stone parapet with heavy merlons and stakes round a rectangular top (w x d), top of the wall at z."""
    for sy in (-1, 1):
        y = sy * (d / 2 - 0.3)
        P.blk((0, y, z + 0.3), (w - 0.1, 0.55, 0.6), 'stone', bevel=0.07, lump=0.02, res=0.4, wonky=0.012, chips=0.06, shade=(0.85,) * 3)
        n = int(w // 2)
        for i in range(n):
            cx = -w / 2 + (i + 0.5) * w / n
            P.blk((cx, y, z + 0.8), (1.2, 0.55, 1.0), 'stone', bevel=0.08, lump=0.022, res=0.3, wonky=0.015, chips=0.08)
            spike(P, (cx, y, z + 1.25), (cx, y, z + 2.1), 0.2, 'timber')
    for sx in (-1, 1):
        x = sx * (w / 2 - 0.3)
        P.blk((x, 0, z + 0.3), (0.55, d - 1.2, 0.6), 'stone', bevel=0.07, lump=0.02, res=0.4, wonky=0.012, chips=0.06, shade=(0.85,) * 3)
        n = int((d - 1.2) // 2)
        for i in range(n):
            cy = -(d - 1.2) / 2 + (i + 0.5) * (d - 1.2) / n
            P.blk((x, cy, z + 0.8), (0.55, 1.2, 1.0), 'stone', bevel=0.08, lump=0.022, res=0.3, wonky=0.015, chips=0.08)
            spike(P, (x, cy, z + 1.25), (x, cy, z + 2.1), 0.2, 'timber')


# ------------------------------------------------------------------------------------------------ gatehouse
GW, GD = 12.0, 8.0
PW = 4.0          # passage width


def gate_vault_hole(zs):
    n, h = corbel_courses(PW)
    return zs + h


def gatehouse_base():
    """z 0..6. Passage along y, 4 m wide, 5.2 m high (corbel vault at both ends, carved timber beam ceiling inside); a guard-room door off the
    passage into each side block. Portcullis slot grooved into the passage."""
    P = Piece('SM_OrcC_Gatehouse_Base_12x8')
    zs = 3.1
    top = gate_vault_hole(zs)
    # the two blocks: outer faces, back faces, end faces, and the passage faces
    face_ = lambda L, holes, cx, cy, rot, T=TT: __import__('ext_towers').face(P, L, 6.0, T, holes, cx, cy, rot)
    for s in (-1, 1):
        # front/back faces of each block: x from 2..6 (or -6..-2), thick
        for fy in (-1, 1):
            face_(6.0 - PW / 2, [], s * (PW / 2 + (6.0 - PW / 2) / 2), fy * (GD / 2 - TT / 2), 0 if fy < 0 else 180)
        face_(GD, [(-0.0 - 0.0, 0.0, 0.0, 0.0)][:0], s * (GW / 2 - TT / 2), 0, 90 if s > 0 else -90)
        face_(GD - 2 * TT, [(-0.8, 0.8, 0, 2.5)], s * (PW / 2 + TT / 2), 0, -90 if s > 0 else 90)
    # the arch walls above the passage on both faces
    for fy in (-1, 1):
        Q = Piece('a', seed=3 + fy)
        Q.stone_wall(-PW / 2, PW / 2, top, 6.0, TT)
        P.absorb(Q, 0, fy * (GD / 2 - TT / 2), 0 if fy < 0 else 180)
        Q = Piece('c', seed=7 + fy)
        corbel_arch(Q, -PW / 2, PW / 2, zs, TT)
        P.absorb(Q, 0, fy * (GD / 2 - TT / 2), 0)
        for sx in (-1, 1):
            carved_post(P, sx * (PW / 2 + 0.2), fy * (GD / 2 + 0.1), 0, zs + 0.3)
        lintel_beam(P, -PW / 2 - 0.6, PW / 2 + 0.6, fy * (GD / 2 + 0.1), zs + 0.5, depth=0.34, h=0.5)
    crest_beam(P, 0, -GD / 2 - 0.25, top + 0.55, 2.4)
    skull(P, (0, -GD / 2 - 0.22, top + 1.4), 0.5, (0, -1, 0))
    # passage ceiling: heavy beams across, with three murder-hole gaps between
    for i in range(9):
        y = -GD / 2 + 0.5 + i * (GD - 1.0) / 8
        P.blk((0, y, 5.3), (PW + 0.4, 0.38, 0.45), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    for sx in (-1, 1):
        P.blk((sx * (PW / 2 - 0.1), 0, 4.95), (0.3, GD - 1.0, 0.35), 'timber', bevel=0.04, res=0.5, wonky=0.006)      # wall plates
        P.stone_wall(-1.5, 1.5, 0, 0.01, 0.1) if False else None
    for y in (-1.4, 1.4):                                     # portcullis grooves
        for sx in (-1, 1):
            P.blk((sx * (PW / 2 - 0.05), y, 2.6), (0.2, 0.35, 5.2), 'iron', bevel=0.02, res=0.4)
    log_ends_tower(P, 4.5) if False else None
    return P


def gatehouse_upper():
    """z 6..12 (placed at 6). Timber floor spanning the passage, guard rooms in each block, slit windows, crown with merlons, tusk corners."""
    P = Piece('SM_OrcC_Gatehouse_Upper_12x8')
    from ext_towers import face
    holes = [(-0.25, 0.25, 2.4, 4.0)]
    for fy in (-1, 1):
        face(P, GW, 6.0, TT, holes * 1 + [(-4.0 - 0.25, -4.0 + 0.25, 2.4, 4.0), (4.0 - 0.25, 4.0 + 0.25, 2.4, 4.0)], 0, fy * (GD / 2 - TT / 2), 0 if fy < 0 else 180)
    for s in (-1, 1):
        face(P, GD - 2 * TT, 6.0, TT, [(-0.25, 0.25, 2.4, 4.0)], s * (GW / 2 - TT / 2), 0, 90 if s > 0 else -90)
    # floor: joists across the passage bridge, planks
    n = 20
    for i in range(n):
        y = -GD / 2 + 0.4 + (i + 0.5) * (GD - 0.8) / n
        k = P.r.uniform(0.7, 1.0)
        P.blk((0, y, 0.03), (GW - 2 * TT + 0.4, (GD - 0.8) / n - 0.015, 0.1), 'timber', bevel=0.012, res=0.5, wonky=0.003, shade=(k, k, k))
    for x in (-2.5, 0, 2.5):
        P.blk((x, 0, -0.25), (0.4, GD - 1.0, 0.4), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
    for y in (-2.0, 0.0, 2.0):                                # murder-hole slots shown as dark iron-lipped frames
        P.blk((0, y, 0.12), (0.9, 0.9, 0.06), 'iron', bevel=0.01, res=0.5) if False else None
    crown(P, GW, GD, 6.0)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        tusk(P, (sx * (GW / 2 - 0.1), sy * (GD / 2 - 0.1), 6.1), (sx * 0.3, sy * 0.3, 1), (sx, sy, 0.3), 1.6, 0.24)
    for s in (-1, 1):
        skull(P, (s * 3.6, -GD / 2 - 0.2, 4.4), 0.32, (0, -1, 0))
        P.blk((s * 3.6, -GD / 2 - 0.1, 3.4), (0.6, 0.06, 1.4), 'hide', bevel=0.02, lump=0.012, res=0.4, wonky=0.02)
    return P


def portcullis():
    """Iron-shod timber grid that slides in the passage grooves. 4 m wide x 5 m, centred on x, y = 0, bottom at z = 0 (raised: place at z > 0)."""
    P = Piece('SM_OrcC_Gate_Portcullis')
    for i in range(9):
        x = -1.8 + i * 0.45
        P.blk((x, 0, 2.5), (0.18, 0.2, 5.0), 'timber', bevel=0.03, lump=0.006, res=0.4, wonky=0.01, chips=0.03)
        spike(P, (x, 0, 0.1), (x, 0, -0.45), 0.2, 'iron')
    for k in range(6):
        P.blk((0, 0.02, 0.5 + k * 0.9), (3.9, 0.16, 0.14), 'iron', bevel=0.02, lump=0.003, res=0.4, wonky=0.004)
    stud_row(P, -1.8, 1.8, 0.12, 4.9, 0.45)
    return P


def gate_door():
    """One leaf of the orc gate doors (2 m x 4.2 m), hinge at x = 0, leaf swings to +x. Plank leaf, iron straps, studs, tusk spikes, skull."""
    P = Piece('SM_OrcC_Gate_Door_Leaf')
    for i in range(10):
        x = 0.1 + i * 0.19
        k = P.r.uniform(0.7, 1.0)
        P.blk((x, 0, 2.1), (0.185, 0.18, 4.2), 'timber', bevel=0.02, lump=0.006, res=0.4, wonky=0.006, chips=0.02, shade=(k, k, k))
    for z in (0.6, 1.9, 3.3):
        P.blk((1.0, 0.12, z), (2.0, 0.07, 0.18), 'iron', bevel=0.015, lump=0.003, res=0.4, wonky=0.004)
        stud_row(P, 0.15, 1.9, 0.17, z, 0.28)
        P.blk((0.1, 0.0, z), (0.2, 0.3, 0.25), 'iron', bevel=0.02, res=0.4)
    skull(P, (1.0, 0.28, 2.2), 0.3, (0, 1, 0))
    for z in (0.5, 3.8):
        for x in (0.4, 1.6):
            spike(P, (x, 0.12, z), (x, 0.55, z + 0.1), 0.16, 'iron')
    return P


def drawbridge():
    """Timber drawbridge, 4 m wide x 6 m long, lowered (hinge end at y = 0, tip at y = -6), with chain eyes and tusk posts."""
    P = Piece('SM_OrcC_Drawbridge_4x6')
    for i in range(24):
        y = -0.125 - i * 0.25
        k = P.r.uniform(0.7, 1.0)
        P.blk((0, y, 0.0), (3.9, 0.24, 0.14), 'timber', bevel=0.015, lump=0.004, res=0.5, wonky=0.004, shade=(k, k, k))
    for x in (-1.4, 0, 1.4):
        P.blk((x, -3, -0.2), (0.3, 6.0, 0.26), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
    for sx in (-1, 1):
        P.blk((sx * 1.95, -3, 0.18), (0.16, 6.0, 0.24), 'timber', bevel=0.03, res=0.5, wonky=0.006)
        for y in (-0.3, -5.7):
            carved_post(P, sx * 1.95, y, 0, 1.3)
        tusk(P, (sx * 1.95, -5.7, 1.25), (0, -0.2, 1), (0, -1, 0.3), 0.7, 0.14)
    for sx in (-1, 1):
        for k in range(8):                                    # chain
            P.blk((sx * 1.7, -5.85 + 0.0 * k, 0.5 + k * 0.45 + 0.0), (0.06, 0.2, 0.3), 'iron', bevel=0.015, res=0.4) if False else None
    return P


# ------------------------------------------------------------------------------------------------ keep
KW = 12.0
KT = 1.5


def keep_base():
    """z 0..6. 12 x 12, walls 1.5 m thick. Front (-y) has a 3.2 m door under a corbelled vault, a carved timber frame, steps are separate."""
    P = Piece('SM_OrcC_Keep_Base_12x12')
    zs = 3.0
    n, h = corbel_courses(3.2)
    holes = {'-y': [(-1.6, 1.6, 0, zs + h)], '+y': [(-1.0, 1.0, 0, 2.6)], '-x': [(-0.3, 0.3, 3.2, 4.8), (-3.5, -3.1, 3.2, 4.8), (3.1, 3.5, 3.2, 4.8)],
             '+x': [(-0.3, 0.3, 3.2, 4.8), (-3.5, -3.1, 3.2, 4.8), (3.1, 3.5, 3.2, 4.8)]}
    shell(P, KW, KW, 6.0, KT, holes=holes)
    Q = Piece('v', seed=9)
    corbel_arch(Q, -1.6, 1.6, zs, KT)
    P.absorb(Q, 0, -(KW / 2 - KT / 2), 0)
    for sx in (-1, 1):
        carve_post(P, sx * 1.95, -KW / 2 - 0.25, 0, zs + 0.2, 0.2, 'plait', 0.28, 5 + sx, 3) if False else carved_post(P, sx * 1.9, -KW / 2 - 0.15, 0, zs + 0.2)
    lintel_beam(P, -2.4, 2.4, -KW / 2 - 0.15, zs + 0.5, depth=0.4, h=0.55)
    crest_beam(P, 0, -KW / 2 - 0.35, zs + 1.2, 3.0)
    skull(P, (0, -KW / 2 - 0.3, zs + 2.2), 0.6, (0, -1, 0))
    log_ends(P, -5.0, 5.0, KW / 2, 4.6, step=2.0)
    for k in range(4):                                        # gate banner strips beside the door
        pass
    return P


def keep_mid():
    P = Piece('SM_OrcC_Keep_Mid_12x12')
    wins = [(-3.5, -3.1, 1.6, 4.2), (-0.3, 0.3, 1.6, 4.2), (3.1, 3.5, 1.6, 4.2)]
    holes = {'-y': wins, '+y': wins, '-x': wins, '+x': wins}
    holes['+y'] = holes['+y'] + [(-0.9, 0.9, 0.0, 2.4)] if False else holes['+y']
    shell(P, KW, KW, 6.0, KT, holes=holes)
    for fy in (-1, 1):
        for cx in (-3.3, 0.0, 3.3):
            lintel_beam(P, cx - 0.5, cx + 0.5, fy * (KW / 2 + 0.06), 4.4, depth=0.3, h=0.28)
    log_ends(P, -5.0, 5.0, KW / 2, 5.0, step=2.0)
    return P


def keep_top():
    """z 0..6 (placed at 12): a shorter shaft, then the war gallery: a timber hoarding all the way round with slits, roof-less (roof separate)."""
    P = Piece('SM_OrcC_Keep_Top_12x12')
    wins = [(-3.5, -3.1, 1.2, 2.2), (-0.3, 0.3, 1.2, 2.2), (3.1, 3.5, 1.2, 2.2)]
    shell(P, KW, KW, 2.6, KT, holes={'-y': wins, '+y': wins, '-x': wins, '+x': wins})
    for k in range(2):
        s = KW / 2 + 0.18 * (k + 1)
        for sgn in (-1, 1):
            P.blk((0, sgn * (s - 0.4), 2.7 + k * 0.28), (2 * s, 0.8, 0.28), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.05)
            P.blk((sgn * (s - 0.4), 0, 2.7 + k * 0.28), (0.8, 2 * s - 1.6, 0.28), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.05)
    hoarding(P, KW / 2, 3.1, 5.9, out=1.0)
    return P


def keep_roof():
    P = Piece('SM_OrcC_Keep_Roof_Hip_14x14')
    half, ht = 7.2, 4.0
    hip_roof(P, half, ht, 0.0, rowstep=0.5)
    for k in range(4):
        Q = Piece('e', seed=30 + k)
        Q.blk((0, -half, 0.0), (2 * half + 0.1, 0.4, 0.34), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
        for x in range(-6, 7, 2):
            tusk(Q, (x, -half - 0.1, 0.1), (0, -0.3, 0.1), (0, -1, 0.5), 0.7, 0.14)
        P.absorb(Q, 0, 0, 90 * k)
    spike(P, (0, 0, ht), (0, 0, ht + 3.0), 0.5, 'timber')
    for k in range(6):
        a = math.radians(60 * k)
        tusk(P, (0, 0, ht + 0.6), (math.cos(a) * 0.3, math.sin(a) * 0.3, 1), (math.cos(a), math.sin(a), 0.3), 1.6, 0.24)
    return P


def keep_turret():
    """Square corner turret, 3.2 x 3.2, rises beside the keep crown (z 0..4, placed at 12), merlons, tusked cap. Pivot at its centre."""
    P = Piece('SM_OrcC_Keep_Corner_Turret_3m')
    shell(P, 3.2, 3.2, 3.6, 0.9, holes={'-y': [(-0.2, 0.2, 1.2, 2.2)], '-x': [(-0.2, 0.2, 1.2, 2.2)], '+y': [], '+x': []})
    crown(P, 3.2, 3.2, 3.6)
    spike(P, (0, 0, 3.6), (0, 0, 5.8), 0.36, 'timber')
    return P


# ------------------------------------------------------------------------------------------------ stairs and steps
def keep_steps():
    """Broad stone entry steps for the keep door: 6 m wide, 4 steps rising 1.2 m over 3 m, runs +y towards the keep (pivot at the foot, centre)."""
    P = Piece('SM_OrcC_Keep_Steps_6m')
    for k in range(5):
        sh = P.r.uniform(0.8, 1.0)
        P.blk((0, k * 0.6 + 0.4, (k + 1) * 0.24 / 2 + 0.0), (6.0 - k * 0.2, 0.84, (k + 1) * 0.24 + 0.0), 'stone', bevel=0.04, lump=0.015, res=0.4, wonky=0.012, chips=0.06, shade=(sh, sh, sh))
    for sx in (-1, 1):
        P.blk((sx * 3.15, 1.5, 0.4), (0.5, 3.4, 0.8), 'stone', bevel=0.08, lump=0.02, res=0.4, wonky=0.02, chips=0.08)
        spike(P, (sx * 3.15, 0.3, 0.8), (sx * 3.15, 0.3, 2.2), 0.3, 'bone')
    return P


def square_spiral(name, size, rise, steps_per_side, width, post=True, mat='timber', outer_wall=True):
    """A square spiral stair round a carved newel post, like a real newel stair: each tread is a solid timber plank that runs from the newel
    to the outer wall (so it is carried at both ends), with a riser board under its front edge. It starts on the -y side heading +x and winds
    anticlockwise; the shaft needs a size x size hole in each floor. `width` is how far a tread winds along its side before the corner."""
    P = Piece(name)
    N = steps_per_side * 4
    rs = rise / N
    half = size / 2
    nw = 0.26                                              # newel half width
    span = 2 * (half - width)                              # length of a side's straight run of treads
    run = span / steps_per_side
    depth = half - nw                                      # newel face to wall
    th = max(0.16, rs * 0.9)
    for k in range(N):
        side = k // steps_per_side
        i = k % steps_per_side
        t = -(half - width) + (i + 0.5) * run
        rad = nw + depth / 2                                # centre of a tread, measured out from the axis
        c = [(t, -rad), (rad, t), (-t, rad), (-rad, -t)][side]
        horiz = side % 2 == 0
        ext = width if i == steps_per_side - 1 else 0.0     # the last tread of a side reaches into the corner
        tang = [(1, 0), (0, 1), (-1, 0), (0, -1)][side]
        cx, cy = c[0] + tang[0] * ext / 2, c[1] + tang[1] * ext / 2
        sx, sy = ((run + ext), depth) if horiz else (depth, (run + ext))
        z = (k + 1) * rs
        sh = P.r.uniform(0.75, 1.0)
        P.blk((cx, cy, z - th / 2), (sx - 0.01, sy, th), mat, bevel=0.025, lump=0.004, res=0.4, wonky=0.004, chips=0.015, shade=(sh, sh, sh))
        rx, ry = tang[0] * (run / 2), tang[1] * (run / 2)
        P.blk((c[0] - rx, c[1] - ry, z - rs / 2 - th / 2), ((0.05 if not horiz else run * 0.0 + 0.05) if False else (0.05 if not horiz else sx - 0.02), (sy - 0.02) if not horiz else 0.05, rs) if False else
              ((sx - 0.02) if horiz else 0.05, 0.05 if horiz else (sy - 0.02), rs), mat, bevel=0.01, res=0.6, wonky=0.003, shade=(sh * 0.8,) * 3)
    if post:
        P.blk((0, 0, rise / 2 + 0.1), (2 * nw, 2 * nw, rise + 0.5), 'timber', bevel=0.06, lump=0.01, res=0.4, wonky=0.01, chips=0.03)
        for z in range(0, int(rise) + 1):
            P.blk((0, 0, z + 0.2), (2 * nw + 0.12, 2 * nw + 0.12, 0.1), 'timber', bevel=0.03, res=0.5)
            P.blk((0, 0, z + 0.3), (2 * nw + 0.05, 2 * nw + 0.05, 0.08), 'hide', bevel=0.02, res=0.5)
        tusk(P, (0, 0, rise + 0.3), (0, 0, 1), (0.8, 0.6, 0.3), 0.8, 0.14)
    return P


def tower_stair():
    """Stair for the inside of a tower: 6 m rise (floor to floor) in the 3.2 x 3.2 hole, 32 treads, carved newel."""
    P = square_spiral('SM_OrcC_Tower_Stair_Spiral_6m', 3.2, 6.0, 8, 1.0)
    return P
