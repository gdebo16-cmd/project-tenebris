"""Dwarf PERIMETER pass (2026-12-16): coastal fieldstone border wall, lintel gate, cantilevered stair.
python perimeter.py <outdir> [name filters...]   Same piece names, sizes and pivots as exterior.py, so a reimport replaces in place.

Why: the first dwarf wall was the same grey ashlar-with-crenels as the human and orc castles. Dwarf now reads as an Icelandic /
Scottish coastal fort: big rounded fieldstone laid in uneven courses, a battered (leaning-back) face, NO crenels (a low parapet
capped with leaning slate slabs, cock-and-hen style), a flat-lintelled gate on upright jamb stones, and steps whose slabs jut out
of the wall one by one. Towers, keep and interior stay as exterior.py has them."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exterior as E
from exterior import *
import lib

BATTER = .95            # how far the outer face leans out at the foot, metres
FS = dict(ch=(.3, .78), ln=(.45, 1.35), lump=.05, round_=.16, offs=.07, res=.35)     # fieldstone settings


def batter_at(z): return BATTER * max(0.0, 1 - z / WH) ** 1.5


def field_masonry(u0, u1, z0, z1, yc, depth, holes=(), **kw):
    a = dict(FS); a.update(kw)
    masonry(u0, u1, z0, z1, yc, depth, holes, **a)


def _clip(holes, z0, z1):
    """Holes (a, b, lo(u), hi(u)) that reach into the band z0..z1."""
    out = []
    for h in holes:
        us = [h[0] + .01, (h[0] + h[1]) / 2, h[1] - .01]
        if min(h[2](u) for u in us) < z1 - .01 and max(min(h[3](u), 99) for u in us) > z0 + .01:
            out.append(h)
    return out


def batter_shell(u0, u1, z1, holes=(), holes_in=None, bands=6):
    """Wall slab along x, centre of thickness y = 0, outer face (-y) leaning out toward the ground. Built in 1 m bands."""
    hin = holes if holes_in is None else holes_in
    edges = [z1 * i / bands for i in range(bands + 1)]
    for z0, zb in zip(edges, edges[1:]):
        p = batter_at((z0 + zb) / 2)
        yo = -TH / 2 - p                      # outer face line in this band
        for hl, face_y, hs in ((1, yo + FACE / 2, _clip(holes, z0, zb)), (2, TH / 2 - FACE / 2, _clip(hin, z0, zb))):
            field_masonry(u0, u1, z0, zb, face_y, FACE, hs, tint=None) if False else field_masonry(u0, u1, z0, zb, face_y, FACE, hs)
        # dark core between the two faces, stepped around openings
        cy0, cy1 = yo + FACE * .5, TH / 2 - FACE * .5
        cores = sorted((h[0], h[1], max(zb * 0 + z0, min(h[2](u) for u in (h[0] + .01, (h[0] + h[1]) / 2, h[1] - .01))),
                        min(zb, max(min(h[3](u), 99) for u in (h[0] + .01, (h[0] + h[1]) / 2, h[1] - .01)))) for h in _clip(holes, z0, zb))
        cur = u0
        for a, b, lo, hi in cores + [(u1, u1, 0, 0)]:
            if a > cur: box('stone', ((cur + a) / 2, (cy0 + cy1) / 2, (z0 + zb) / 2), (a - cur, cy1 - cy0, zb - z0), bev=0, tint=(.6,) * 3)
            if lo > z0 + .02: box('stone', ((a + b) / 2, (cy0 + cy1) / 2, (z0 + lo) / 2), (b - a, cy1 - cy0, lo - z0), bev=0, tint=(.6,) * 3)
            if hi < zb - .02 and b > a: box('stone', ((a + b) / 2, (cy0 + cy1) / 2, (hi + zb) / 2), (b - a, cy1 - cy0, zb - hi), bev=0, tint=(.6,) * 3)
            cur = max(cur, b)
    # every few metres a long through-stone (header) sticks out of the face, as real dry-stone walls have
    for x in (.7, 2.6):
        z = 1.6 + R.uniform(0, 2.2)
        if not _clip(holes, z - .2, z + .2) or True:
            box('stone', (x, -TH / 2 - batter_at(z) - .04, z), (.55, .12, .32), bev=.05, tint=(R.uniform(.85, 1.1),) * 3)


def wall_piece_new(kind):
    holes = []; hin = None
    if kind == 'slit':
        holes = [rect_hole(cx - .1, cx + .1, 3.0, 4.4) for cx in (1.0, 3.0)]
        hin = [rect_hole(cx - .42, cx + .42, 2.85, 4.5) for cx in (1.0, 3.0)]
    if kind == 'postern':
        # flat lintel door: two jamb stones and one great lintel
        holes = [rect_hole(2 - .75, 2 + .75, 0, 2.35)]; hin = holes
    batter_shell(0, W, WH, holes, hin)
    if kind == 'slit':
        for cx in (1.0, 3.0):
            ho = (cx - .1, cx + .1, 3.0, 4.4); hi_ = (cx - .42, cx + .42, 2.85, 4.5); yo = -TH / 2 - batter_at(3.7) + FACE; yi = TH / 2 - FACE
            quad('stone', [(ho[0], yo, ho[2]), (hi_[0], yi, hi_[2]), (hi_[1], yi, hi_[2]), (ho[1], yo, ho[2])], (.5,) * 3)
            quad('stone', [(ho[0], yo, ho[3]), (ho[1], yo, ho[3]), (hi_[1], yi, hi_[3]), (hi_[0], yi, hi_[3])], (.5,) * 3)
            quad('stone', [(ho[0], yo, ho[2]), (ho[0], yo, ho[3]), (hi_[0], yi, hi_[3]), (hi_[0], yi, hi_[2])], (.45,) * 3)
            quad('stone', [(ho[1], yo, ho[2]), (hi_[1], yi, hi_[2]), (hi_[1], yi, hi_[3]), (ho[1], yo, ho[3])], (.45,) * 3)
            box('stone', (cx, yo - .02, 4.55), (.8, .5, .22), bev=.04)        # lintel slab
            box('stone', (cx, yo - .02, 2.9), (.7, .5, .2), bev=.04)          # sill
    if kind == 'postern':
        y = -TH / 2 - batter_at(2.3)
        box('stone', (2.0, y + .1, 2.62), (2.5, TH * .9, .55), bev=.05, tint=(1.0,) * 3)       # great lintel
        for sx in (-1, 1):
            box('stone', (2 + sx * .98, y + .15, 1.25), (.42, TH * .8, 2.4), bev=.05, tint=(.95,) * 3)   # upright jambs
            for zz in (.7, 1.5, 2.2):
                box('stone', (2 + sx * 1.0, y - .05, zz), (.5, .1, .3), bev=.04)
        floor_y = (-TH / 2, TH / 2)
        box('stone', (2.0, 0, -.04), (1.5, TH, .1), bev=.02, tint=(.7,) * 3)
        rune_lintel(2.0, 2.95, y - .09, w=1.9, h=.34, seed=3)


def wallwalk_new():
    """Pivot at the wall top, z = 0, centre of thickness. Flagged walk at .22. Outer parapet: a rubble wall 1.15 m high wearing a
    ridge of slates standing on edge and leaning (no crenels). Walk surface z = .22."""
    yo = -TH / 2 - .2
    for i in range(4):
        for (ya, yb) in ((yo, yo + (TH + .2) / 2), (yo + (TH + .2) / 2, TH / 2)):
            box('stone', (i + .5, (ya + yb) / 2, .11), (1 - .012, yb - ya - .012, .22), bev=.03, tint=(R.uniform(.8, 1.05),) * 3)
    field_masonry(0, W, .22, 1.2, yo + .3, .6, ch=(.2, .42), ln=(.5, 1.2))
    # cope: slate slabs on edge, each leaning on the next
    x = .05
    while x < W - .1:
        t = R.uniform(.1, .16); h = R.uniform(.34, .46)
        lean = R.uniform(10, 18) * (1 if int(x / .22) % 2 else -1)
        M = Matrix.Translation((x + .1, yo + .3, 1.2 + h / 2 - .03)) @ Euler((math.radians(lean), 0, 0)).to_matrix().to_4x4()
        box('slate', None, (.2, .64 + R.uniform(-.05, .05), h), M, bev=.012, tint=(R.uniform(.7, 1.05),) * 3)
        x += .2
    field_masonry(0, W, .22, .55, TH / 2 - .13, .26, ch=(.16, .32), ln=(.5, 1.0))
    for x in (1.0, 3.0): box('stone', (x, yo - .22, .32), (.26, .5, .14), bev=.03)      # drain spouts


def gate_lower_new():
    """Pivot: centre of the passage floor, outside = -y. Flat-lintelled passage 3.8 m wide on upright jamb stones, timber-beam ceiling."""
    yo = -GD / 2; LH = 3.9
    hole = [rect_hole(-PW, PW, 0, LH)]
    for rz in (0, 180):
        with xf(T(rz=rz)):
            batter_gate_face(yo, hole)
            box('stone', (0, yo - .06, LH + .38), (PW * 2 + 1.5, 1.2, .76), bev=.06, tint=(1.0,) * 3)    # the great lintel
            for sx in (-1, 1):
                box('stone', (sx * (PW + .1), yo + .02, LH / 2), (.55, 1.1, LH), bev=.05, tint=(.95,) * 3)    # upright jambs
                for zz in (.5, 1.4, 2.4, 3.3):
                    box('stone', (sx * (PW + .1), yo - .55, zz), (.6, .1, .34), bev=.05)
            rune_lintel(0, LH + .9, yo - .62, w=2.8, h=.4, seed=12)
    for sx in (-1, 1):
        box('stone', (sx * (PW + (GW / 2 - PW) / 2), 0, GH / 2), (GW / 2 - PW, GD - 2.2, GH), bev=0, tint=(.6,) * 3)
    # passage: flag floor, laid jambs, beam ceiling
    for k in range(5):
        box('stone', (0, -2.0 + k * 1.0, -.05), (PW * 2 + .1, 1.0 - .012, .12), bev=.03, tint=(R.uniform(.8, 1.05),) * 3)
    for sx in (-1, 1):
        field_masonry(-GD / 2 + 1.6, GD / 2 - 1.6, 0, LH, sx * (PW + .17), .34, rot_ax='y')
    for k in range(7):
        box('timber', (0, -2.2 + k * .73, LH + .12), (PW * 2 + .3, .34, .3), bev=.03)
    box('stone', (0, 0, LH + .34), (PW * 2 + .3, GD - 3.0, .1), bev=.02, tint=(.55,) * 3)
    for sx in (-1, 1):
        field_masonry(-GD / 2 + 1.6, GD / 2 - 1.6, 0, GH, sx * (GW / 2 - .17), .34, rot_ax='y')
    box('stone', (0, 0, GH + .12), (GW - .02, GD - .02, .24), bev=.02, tint=(.6,) * 3)


def batter_gate_face(yo, hole):
    """One face of the gatehouse block (outer side at y = yo): fieldstone with the same lean as the curtain wall."""
    z1 = GH; edges = [0, 1, 2, 3, 4, 5, 6]
    for z0, zb in zip(edges, edges[1:]):
        p = batter_at((z0 + zb) / 2) * .8
        y = yo - p
        field_masonry(-GW / 2, GW / 2, z0, zb, y + FACE / 2, FACE, _clip(hole, z0, zb))
        box('stone', (0, y + FACE + .2, (z0 + zb) / 2), (GW, .6, zb - z0), bev=0, tint=(.6,) * 3) if False else None
    # inner mass behind the face is the filler boxes added by the caller


def stair_cantilever():
    """Rampart stair: 16 slabs jut out of the wall, each resting on the one below. No solid fill under them. Rises +x, 1.2 m wide."""
    steps, rise, run, width = 16, 3.0, 3.6, 1.2
    tr = run / steps; rh = rise / steps
    for i in range(steps):
        L = width + R.uniform(0, .25)
        box('stone', (tr * (i + .5), -width / 2 + L / 2 - .1, rh * (i + 1) - .1), (tr * 1.6, L, .2), bev=.03, tint=(R.uniform(.85, 1.1),) * 3)
        if i % 2 == 0:
            box('stone', (tr * (i + .5), width / 2 + .3, rh * (i + 1) / 2 - .2), (tr * 1.6, .6, rh * (i + 1) - .2), bev=.03, tint=(.7,) * 3) if False else None
    # the wall the slabs are built into, on the +y side, with a rubble footing under the low end
    field_masonry(0, run, 0, rise + .2, width / 2 + .3, .6, ch=(.25, .5), ln=(.5, 1.1))
    for i in range(0, steps, 4):
        box('stone', (tr * (i + 2), -width / 2 + .2, (rh * (i + 1)) / 2 - .1), (tr * 1.5, .5, rh * (i + 1) - .2), bev=.05, tint=(.75,) * 3)   # piers


def cope_parapet(u0, u1, y_c, th, z0, h_m=1.7, **kw):
    """Replaces the crow-step crenel parapet everywhere (tower tops, gate upper): rubble parapet 1.25 m high, slates leaning on edge as a cope."""
    field_masonry(u0, u1, z0, z0 + 1.25, y_c, th, ch=(.22, .45), ln=(.5, 1.2))
    x = u0 + .05
    while x < u1 - .1:
        t = R.uniform(.1, .16); h = R.uniform(.34, .46)
        lean = R.uniform(10, 18) * (1 if int(x / .22) % 2 else -1)
        M = Matrix.Translation((x + .1, y_c, z0 + 1.25 + h / 2 - .03)) @ Euler((math.radians(lean), 0, 0)).to_matrix().to_4x4()
        box('slate', None, (.2, th + .12, h), M, bev=.012, tint=(R.uniform(.7, 1.05),) * 3)
        x += .2


E.crow_parapet = cope_parapet
E.wall_piece = wall_piece_new
E.wallwalk = wallwalk_new
E.p_gate_lower = gate_lower_new
E.p_stair_rampart = stair_cantilever


NAMES = {'DC_Wall_4m', 'DC_Wall_Slit_4m', 'DC_Wall_Postern_4m', 'DC_Wallwalk_4m', 'DC_Gate_Lower', 'DC_Stair_Rampart_3m', 'DC_Gate_Upper', 'DC_Tower_Top_6m', 'DC_Keep_Parapet_4m'}
FUNCS = {'DC_Wall_4m': lambda: wall_piece_new('plain'), 'DC_Wall_Slit_4m': lambda: wall_piece_new('slit'),
         'DC_Wall_Postern_4m': lambda: wall_piece_new('postern'), 'DC_Wallwalk_4m': wallwalk_new,
         'DC_Gate_Lower': gate_lower_new, 'DC_Stair_Rampart_3m': stair_cantilever,
         'DC_Gate_Upper': lambda: E.p_gate_upper(), 'DC_Tower_Top_6m': lambda: E.p_tower_top(), 'DC_Keep_Parapet_4m': lambda: E.keep_parapet()}
PIECES_NEW = [(n, FUNCS[n]) for n, _ in E.PIECES if n in NAMES]

if __name__ == '__main__':
    objs = run(PIECES_NEW, E.MATS, OUT, 'exterior', ONLY)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'perimeter%s.blend' % ('_' + '_'.join(ONLY) if ONLY else '')))
