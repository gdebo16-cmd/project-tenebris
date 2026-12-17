"""Walls: 4 m bays (and 6 m hall bays) of dressed stone, 0.8 m thick. Walls run along X; the ROOM side is +y.
Pivot at the middle of the foot, floor top at z = 0."""
from lib import *
from stone import *

L = CELL
T = WT


def col_wall(P, x0, x1, z1, openings=(), T_=T):
    """Collision for a wall: solid boxes between its openings (a lintel box above each; pointed heads use the apex line)."""
    xs = [x0]
    for o in sorted(openings, key=lambda o: o.x0):
        P.col(xs[-1], -T_ / 2, 0, o.x0, T_ / 2, z1)
        P.col(o.x0, -T_ / 2, o.top, o.x1, T_ / 2, z1)
        if o.z0 > 0.05:
            P.col(o.x0, -T_ / 2, 0, o.x1, T_ / 2, o.z0)
        xs.append(o.x1)
    P.col(xs[-1], -T_ / 2, 0, x1, T_ / 2, z1)


def masonry_bay(name, openings, Hh=H, seed=1, label=True, w=L, pl=True, courses=True, extra=None, hr=(0.27, 0.5), res=0.02):
    P = Piece(name, seed)
    x0, x1 = -w / 2, w / 2
    ashlar_slab(P, x0, x1, 0, Hh, T, openings, seed=seed, res=res, hr=hr)
    for o in openings:
        arch_ring(P, o, T, label=label)
        quoins(P, o, T)
    if pl:
        plinth(P, x0 + 0.0, x1 - 0.0, T)
    if courses:
        string_course(P, x0, x1, T, Hh - 0.06)
    col_wall(P, x0, x1, Hh, openings)
    if extra:
        extra(P)
    return P


# ---- door leaf shapes (separate pieces use these too)
def door_open():
    return Opening(-0.75, 0.75, 0.0, 1.55, rise=1.0)


def wall_plain():
    return masonry_bay('SM_CastleI_Wall_Ashlar_Plain_4m', [], seed=3)


def wall_door():
    return masonry_bay('SM_CastleI_Wall_Ashlar_Door_4m', [door_open()], seed=4)


def wall_window():
    return masonry_bay('SM_CastleI_Wall_Ashlar_Window_4m', [Opening(-0.45, 0.45, 1.0, 1.9, rise=0.75)], seed=5, extra=window_bars)


def wall_arrow_slit():
    def extra(P):
        pass
    return masonry_bay('SM_CastleI_Wall_Ashlar_ArrowSlit_4m', [Opening(-0.11, 0.11, 0.9, 1.9, rise=0.28)], seed=6, label=False)


def wall_arch():
    return masonry_bay('SM_CastleI_Wall_Ashlar_Arch_4m', [Opening(-1.2, 1.2, 0.0, 1.3, rise=1.4)], seed=7)


def wall_arcade():
    """Two arches on a central pier: the open side of a gallery, or the wall between a hall and its aisle."""
    return masonry_bay('SM_CastleI_Wall_Ashlar_Arcade_4m', [Opening(-1.8, -0.2, 0.0, 1.5, rise=1.0), Opening(0.2, 1.8, 0.0, 1.5, rise=1.0)],
                       seed=8, label=False)


def window_bars(P):
    """Iron stanchions and a cross-bar across a lancet window (leaded glass is added in Unreal)."""
    for k in range(-2, 3):
        P.blk((k * 0.18, 0, 1.45), (0.025, 0.03, 0.95), 'iron', bevel=0.006, lump=0.0, res=0.5)
    for z in (1.3, 1.75):
        P.blk((0, 0, z), (0.9, 0.03, 0.03), 'iron', bevel=0.006, lump=0.0, res=0.5)
