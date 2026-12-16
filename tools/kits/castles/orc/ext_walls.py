"""Exterior castle walls, 4 m bays. Run along x, centred on the origin, wall 1.6 m thick, deck at z = 6.0, merlons to 7.15.
Battlements (the OUTER side) are on -y: draw a wall in the +x direction and the parapet is on its right.
Pivot: middle of the foot. Corners: arms run from the middle of the cell to the cell edges (a 4 m grid cell)."""
from castle_lib import *
from hero_house import carved_post

WT = 1.6
WALK = 6.0
MH = 1.15


def parapet(P, x0=-2.0, x1=2.0, out=-1, merl=True):
    """Low stone band + two heavy merlons per 4 m, each with a sharpened timber stake, on the outer edge."""
    y = out * (WT / 2 - 0.25)
    P.blk(((x0 + x1) / 2, y, WALK + 0.3), (x1 - x0 - 0.02, 0.5, 0.6), 'stone', bevel=0.07, lump=0.02, res=0.4, wonky=0.012, chips=0.06, shade=(0.8, 0.8, 0.8))
    if not merl:
        return
    for cx in (-1.0, 1.0):
        if not (x0 - 0.01 <= cx - 0.6 and cx + 0.6 <= x1 + 0.01):
            continue
        k = P.r.uniform(0.8, 1.0)
        P.blk((cx, y, WALK + MH / 2 + 0.2), (1.2, 0.5, MH - 0.2 + 0.0), 'stone', bevel=0.08, lump=0.022, res=0.3, wonky=0.015, chips=0.08, shade=(k, k, k))
        spike(P, (cx, y, WALK + MH - 0.05), (cx + P.r.uniform(-0.05, 0.05), y, WALK + MH + 0.85), 0.2, 'timber')


def walk_deck(P, x0=-2.0, x1=2.0, out=-1):
    """Timber walking boards over the inner 1.2 m of the wall top with a lashed lattice rail on the inside edge."""
    ya, yb = -out * 0.0 - 0.4, 0.78                      # inner part of the top
    if out > 0:
        ya, yb = -0.78, 0.4
    n = 6
    w = (yb - ya) / n
    for i in range(n):
        k = P.r.uniform(0.7, 1.0)
        P.blk(((x0 + x1) / 2, ya + (i + 0.5) * w, WALK + 0.025), (x1 - x0 - 0.02, w - 0.015, 0.06), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.003, shade=(k, k, k))
    yr = yb + 0.0 if out < 0 else ya
    if (x1 - x0) > 3.0:
        P.blk(((x0 + x1) / 2, yr, WALK + 1.0), (x1 - x0, 0.1, 0.1), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.004)
        P.blk(((x0 + x1) / 2, yr, WALK + 0.2), (x1 - x0, 0.1, 0.1), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.004)
        for k in range(8):
            xa = x0 + 0.1 + k * (x1 - x0 - 0.2) / 8
            P.beam((xa, yr, WALK + 0.25), (xa + (x1 - x0 - 0.2) / 8, yr, WALK + 0.95), 0.045, 'timber')
            P.beam((xa + (x1 - x0 - 0.2) / 8, yr, WALK + 0.25), (xa, yr, WALK + 0.95), 0.045, 'timber')
        carved_post(P, (x0 + x1) / 2, yr, WALK, WALK + 1.25)


def dressing(P, x0=-2.0, x1=2.0, out=-1, trophies=True, stakes_=True):
    """Orc trademark: log ends through the stone, stakes leaning out under the parapet, hide strips, bone studs."""
    log_ends(P, x0, x1, WT / 2, 4.3, step=2.0)
    log_ends(P, x0, x1, WT / 2, 1.9, step=2.0)
    if stakes_:
        x = x0 + 0.4
        while x < x1 - 0.1:
            j = P.r.uniform(-0.05, 0.05)
            yb = out * (WT / 2 - 0.1)
            spike(P, (x + j, yb, WALK - 0.95), (x + j, out * (WT / 2 + 1.3), WALK - 0.15), 0.2, 'timber')
            x += 0.8
    if trophies:
        for xs in (-1.0, 1.0):
            P.blk((xs, out * (WT / 2 + 0.06), WALK - 2.2), (0.55, 0.05, 1.5), 'hide', bevel=0.02, lump=0.012, res=0.4, wonky=0.02)
            P.blk((xs, out * (WT / 2 + 0.04), WALK - 1.45), (0.62, 0.08, 0.1), 'timber', bevel=0.02, res=0.5)


def wall_body(P, holes=(), x0=-2.0, x1=2.0, z1=WALK, T=WT):
    P.stone_wall(x0, x1, 0, z1, T, holes=list(holes))


def straight():
    P = Piece('SM_OrcC_Wall_Straight_4m')
    wall_body(P)
    parapet(P); walk_deck(P); dressing(P)
    return P


def skull_wall():
    P = Piece('SM_OrcC_Wall_Skull_4m')
    wall_body(P)
    parapet(P); walk_deck(P); dressing(P, trophies=False)
    skull(P, (0, -WT / 2 - 0.25, 3.7), 0.55, (0, -1, 0))
    for s in (-1, 1):
        for k in range(4):
            skull(P, (s * (1.0 + 0.15 * k), -WT / 2 - 0.05 - 0.03 * k, 2.2 + 0.0), 0.0001) if False else None
    return P


def arrowslit():
    P = Piece('SM_OrcC_Wall_Arrowslit_4m')
    wall_body(P, holes=[(-1.35, -1.05, 3.4, 5.0), (-0.15, 0.15, 3.4, 5.0), (1.05, 1.35, 3.4, 5.0)])
    for cx in (-1.2, 0.0, 1.2):
        lintel_beam(P, cx - 0.35, cx + 0.35, -WT / 2 - 0.1, 5.1, depth=0.3, h=0.22)
    parapet(P); walk_deck(P); dressing(P, trophies=False)
    return P


def buttress():
    P = Piece('SM_OrcC_Wall_Buttress_4m')
    wall_body(P)
    for bx in (-1.0, 1.0):                                   # stepped buttresses on the outside
        for k, (w, d, z0, z1) in enumerate(((1.4, 1.1, 0, 3.0), (1.1, 0.8, 3.0, 5.0), (0.8, 0.5, 5.0, WALK + 0.1))):
            P.stone_wall(bx - w / 2, bx + w / 2, z0, z1, 2 * d + 0.0) if False else None
            sh = P.r.uniform(0.8, 1.0)
            P.blk((bx, -WT / 2 - d / 2 + 0.05, (z0 + z1) / 2), (w, d, z1 - z0), 'stone', bevel=0.1, lump=0.03, res=0.4, wonky=0.04, chips=0.1, shade=(sh, sh, sh))
    parapet(P, merl=False)
    for cx in (-1.0, 1.0):
        pass
    walk_deck(P); dressing(P, trophies=False, stakes_=False)
    for bx in (-1.0, 1.0):
        spike(P, (bx, -WT / 2 - 0.2, WALK + 0.1), (bx, -WT / 2 - 0.2, WALK + 1.2), 0.3, 'bone')
    return P


def hoarded():
    """Timber war-gallery over the walk: carved posts, board wall with firing slits, hide-red barge, shingled shed roof sloping to the outside."""
    P = Piece('SM_OrcC_Wall_Hoarded_4m')
    wall_body(P)
    P.blk((0, -0.0, WALK + 0.03), (3.98, 1.6, 0.06), 'timber', bevel=0.01, res=0.5)
    for x in (-1.9, 0.0, 1.9):
        carved_post(P, x, 0.65, WALK, WALK + 2.7)
        carved_post(P, x, -0.72, WALK, WALK + 2.2)
        P.beam((x, -0.72, WALK + 2.2), (x, 0.65, WALK + 2.75), 0.2, 'timber')
    P.blk((0, -0.72, WALK + 2.2), (4.0, 0.22, 0.24), 'timber', bevel=0.04, res=0.5, wonky=0.005)
    P.blk((0, 0.65, WALK + 2.72), (4.0, 0.22, 0.24), 'timber', bevel=0.04, res=0.5, wonky=0.005)
    for k in range(7):                                       # outer board wall with firing slits
        zz = WALK + 0.1 + k * 0.3
        sl = k in (3, 4)
        for a, b in (((-1.9, -1.0), (-0.45, 0.45), (1.0, 1.9)) if sl else ((-1.9, 1.9),)):
            P.blk(((a + b) / 2, -0.78, zz + 0.15), (b - a, 0.07, 0.28), 'timber', bevel=0.01, lump=0.004, res=0.5, wonky=0.004)
    slope = Vector((0, 1.65, 0.55)).normalized()
    nrm = Vector((0, -0.55, 1.65)).normalized()
    for row in range(8):                                     # shingled shed roof, high at the inside (+y), sloping to the outside
        t = 0.15 + row * 0.2
        y = 0.8 - t * 1.0
        z = WALK + 2.85 - t * 0.9
        x = -2.0 + (0.12 if row % 2 else 0.0)
        while x < 2.0:
            x1 = min(x + P.r.uniform(0.28, 0.4), 2.0)
            P.shingle((Vector(((x + x1) / 2, y, z))), (1, 0, 0), nrm, slope, x1 - x + 0.02, 0.5, 'roof', moss=0.08)
            x = x1
    skull(P, (0, -0.92, WALK + 1.5), 0.2, (0, -1, 0))
    dressing(P, trophies=False)
    for x in (-1.0, 1.0):
        tusk(P, (x, -0.95, WALK + 2.25), (0, -0.2, 1), (0, -1, 0.35), 0.7, 0.12)
    return P


def end_cap():
    P = Piece('SM_OrcC_Wall_End_4m')
    wall_body(P, x0=-2.0, x1=1.4)
    parapet(P, -2.0, 1.4, merl=False)
    walk_deck(P, -2.0, 1.4)
    P.stone_wall(1.2, 2.0, 0, WALK + 0.1, WT + 0.8)
    spike(P, (1.6, 0, WALK + 0.1), (1.6, 0, WALK + 1.7), 0.3, 'bone')
    return P


def postern():
    """Wall bay with a postern door (2 m wide), corbelled stone vault, carved posts and a tusked lintel."""
    P = Piece('SM_OrcC_Wall_Postern_4m')
    zs = 2.6
    wall_body(P, holes=[(-1.0, 1.0, 0, zs)])
    for k in range(3):                                          # three heavy timber lintel beams through the wall thickness
        P.blk((0, -0.5 + k * 0.5, zs + 0.15), (2.5, 0.36, 0.34), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    for s in (-1, 1):
        for sx in (-1, 1):
            carved_post(P, sx * 1.12, s * (WT / 2 + 0.12), 0, zs + 0.2)
        lintel_beam(P, -1.35, 1.35, s * (WT / 2 + 0.12), zs + 0.45, depth=0.28, h=0.4)
    parapet(P); walk_deck(P); dressing(P, trophies=False)
    return P


def corner():
    """A 4 m cell with a square corner pier; arms run +x (battlement -y) and +y (battlement -x) to the cell edges."""
    P = Piece('SM_OrcC_Wall_Corner_4x4')
    h = WT / 2 + 0.2
    A = Piece('a', seed=5)
    A.stone_wall(h, 2.0, 0, WALK, WT)
    parapet(A, h, 2.0, merl=False); walk_deck(A, h, 2.0); A.blk((1.4, -WT / 2 + 0.25, WALK + 0.6), (0.9, 0.5, MH - 0.2), 'stone', bevel=0.08, lump=0.02, res=0.3, wonky=0.015)
    log_ends(A, h, 2.0, WT / 2, 4.3, step=2.0)
    P.absorb(A)
    B = Piece('b', seed=6)                                    # same arm built with the battlement on +y, then turned 90 -> battlement on -x
    B.stone_wall(h, 2.0, 0, WALK, WT)
    parapet(B, h, 2.0, out=1, merl=False); walk_deck(B, h, 2.0, out=1)
    B.blk((1.4, WT / 2 - 0.25, WALK + 0.6), (0.9, 0.5, MH - 0.2), 'stone', bevel=0.08, lump=0.02, res=0.3, wonky=0.015)
    log_ends(B, h, 2.0, WT / 2, 4.3, step=2.0)
    P.absorb(B, rot=90)
    P.stone_wall(-h, h, 0, WALK + 1.4, 2 * h)               # pier, taller than the walls
    for dz, w in ((WALK + 1.4, 0.5), (WALK + 1.7, 0.4)):
        P.blk((0, 0, dz + 0.1), (2 * h + w, 2 * h + w, 0.3), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
    spike(P, (0, 0, WALK + 1.9), (0, 0, WALK + 3.6), 0.34, 'timber')
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        tusk(P, (sx * h * 0.9, sy * h * 0.9, WALK + 1.4), (sx * 0.3, sy * 0.3, 1), (sx, sy, 0.25), 1.2, 0.2)
    return P


def stair_wall():
    """Stone stair up to the wall walk on the INSIDE of the wall: 6 m rise over 12 m run, 3 cells long. Pivot at the foot of the lowest step;
    runs +x, climbs to z = 6.0 at x = 12. Sits on the +y (inner) side, 1.6 m wide, outer edge flush with the wall's inner face."""
    P = Piece('SM_OrcC_Stair_Wall_12m')
    n = 24
    rs, run = 6.0 / n, 12.0 / n
    for k in range(n):
        x0 = k * run
        k_ = P.r.uniform(0.8, 1.0)
        P.blk((x0 + run / 2, 0.0, (k + 1) * rs / 2), (run, 1.8, (k + 1) * rs), 'stone', bevel=0.03, lump=0.01, res=0.4, wonky=0.01, chips=0.05, shade=(k_, k_, k_))
    # carved timber handrail on the open side, tusk newels
    for i in range(0, n + 1, 4):
        x = i * run
        carved_post(P, min(x, 11.9), -0.82, i * rs, i * rs + 1.2)
    P.beam((0, -0.82, 1.15), (12, -0.82, 7.15), 0.11, 'timber')
    P.beam((0, -0.82, 0.55), (12, -0.82, 6.55), 0.07, 'timber')
    return P


def stair_straight_3m():
    """Broad stone stair, 3 m rise over 6 m run, 3 m wide, runs +x from the foot at x = 0."""
    P = Piece('SM_OrcC_Stair_Stone_3m')
    n = 12
    rs, run = 3.0 / n, 6.0 / n
    for k in range(n):
        k_ = P.r.uniform(0.8, 1.0)
        P.blk((k * run + run / 2, 0, (k + 1) * rs / 2), (run, 3.0, (k + 1) * rs), 'stone', bevel=0.04, lump=0.012, res=0.4, wonky=0.012, chips=0.06, shade=(k_, k_, k_))
    for s in (-1, 1):
        P.blk((3.0, s * 1.65, 1.5), (6.1, 0.3, 3.2 + 0.0), 'stone', bevel=0.06, lump=0.02, res=0.4, wonky=0.03, chips=0.08) if False else None
        P.stone_wall(0, 6.0, 0, 0.001, 0.3) if False else None
    return P
