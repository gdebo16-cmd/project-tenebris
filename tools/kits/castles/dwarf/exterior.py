"""Dwarf CASTLE kit, exterior (Nordic harbour fortress: dressed dark stone, steep slate, crow-stepped parapets, carved rune bands).
python exterior.py <outdir> [name filters...]     Metres; FBX imports at true size (1 m = 100 uu). Pivots are given in README.md.
Curtain wall: 4 m long, 1.6 m thick, 6 m to the wall-walk. Towers: 6 m square, 3 m storeys. Keep: 2 m thick walls, 3 m storeys."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import lib

bpy.ops.wm.read_factory_settings(use_empty=True)
args = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])]
OUT = args[0] if args else '/tmp/dcastle'
ONLY = args[1:] or None

W, TH, WH = 4.0, 1.6, 6.0          # curtain wall: length, thickness, height to the wall-walk
FACE = .34                          # depth of laid stone on each face


# ---------- shared bits ----------
def plinth(u0, u1, y_out, holes=(), rows=((0, .6, .28), (.6, 1.2, .16), (1.2, 1.8, .07)), m='stone'):
    """Splayed footing: three courses stepping out from the outer face (at y = y_out, facing -y)."""
    for z0, z1, p in rows:
        masonry(u0, u1, z0, z1, y_out - p / 2 + FACE / 2 - .0, p + FACE, holes, ch=(.3, .6), ln=(.7, 1.2), m=m, res=.25, offs=.01)


def corbels(u0, u1, y_out, z_top, rows=((-.9, -.55, .12), (-.55, -.2, .24), (-.2, 0, .36)), m='stone'):
    """Stepped corbel courses projecting out under a parapet; z_top is the top of the last one."""
    for a, b, p in rows:
        masonry(u0, u1, z_top + a, z_top + b, y_out - p / 2 + FACE / 2, p + FACE, (), ch=(.17, .34), ln=(.6, 1.0), m=m, res=.25, offs=.008)


def crow_parapet(u0, u1, y_c, th, z0, h_m=1.7, h_c=1.05, period=2.0, mw=1.2, tint=None):
    """Parapet along x: merlons h_m high with stepped (crow-step) shoulders, crenels cut to h_c; faces are laid stone, cap flush."""
    holes = []; x = u0
    k = u0 + (period - mw) / 2
    while k < u1 - .1:
        a, b = k - .0, k + (period - mw)
        holes.append((a, b, (lambda u, a=a, b=b: h_c if a + .22 < u < b - .22 else h_c + .32), (lambda u: 9)))
        k += period
    holes = [(a, b, (lambda u, f=lo: z0 + f(u)), hi) for a, b, lo, hi in holes]
    wall_shell(u0, u1, z0, z0 + h_m, th, holes, face=th / 2 - .03, ch=(.24, .36), ln=(.5, .9), res=.25, y0=y_c, holes_in=holes)


def slate_slope(x0, x1, ey, ez, ry, rz, over=0.0, row=.27, tw=.34, m='slate', thick=.035, taper=None):
    """Slate courses on the plane from eave (ey, ez) up to ridge (ry, rz), running x0..x1 (x-extent may shrink with `taper(t)->(x0,x1)`)."""
    d = Vector((0, ry - ey, rz - ez)); L = d.length; d /= L
    n = Vector((0, -d.z, d.y))        # outward normal (up and away)
    nr = int(L / row) + 1
    for i in range(nr):
        t = (i * row) / L
        if t > 1: break
        a, b = taper(t) if taper else (x0, x1)
        c0 = Vector((0, ey, ez)) + d * (i * row)
        off = (tw / 2) * (i % 2) * .9
        x = a - off
        while x < b - .02:
            wd = min(tw, b - x - .0) if x + tw > b else tw
            xa = max(x, a); xb = min(x + tw, b)
            if xb - xa > .06:
                cx = (xa + xb) / 2
                M = frame((cx, c0.y, c0.z), (1, 0, 0), (0, d.y, d.z))
                M = M @ Matrix.Translation((0, row * .55 + .01 * R.uniform(-1, 1), thick / 2 + .012 * (i % 2)))
                box(m, None, (xb - xa - .012, row * 1.25 + R.uniform(-.015, .015), thick), M, bev=.008, tint=(R.uniform(.7, 1.1),) * 3)
            x += tw


def iron_straps(x, z0, z1, y, w=.09, m='iron'):
    box(m, (x, y, (z0 + z1) / 2), (w, .05, z1 - z0), bev=.008)


def rune_lintel(cx, z, y, w=1.9, h=.34, seed=5, n=(0, -1, 0)):
    hm = rune_band(w * 100, h * 100, seed)
    relief('stone', hm, (cx - w / 2, y, z), (1, 0, 0), (0, 0, 1), n, w, h)


def door_arch(cx, zs, rin, y_out, y_in, depth=FACE, m='stone'):
    arch(cx, zs, rin, rin + .38, y_out + depth / 2, depth, m=m)
    arch(cx, zs, rin, rin + .34, y_in - depth / 2, depth, m=m)


# ---------- curtain wall ----------
def wall_piece(kind):
    z1 = WH; yo = -TH / 2; holes = []; core = None; extra = None
    hin = None
    if kind == 'slit':
        for cx in (1.0, 3.0):
            holes.append(rect_hole(cx - .09, cx + .09, 3.0, 4.3))
        hin = [rect_hole(cx - .42, cx + .42, 2.85, 4.45) for cx in (1.0, 3.0)]
    if kind == 'postern':
        holes = [arch_hole(2.0, 1.55, .66 + .38, rin=.66)]
        hin = holes
    wall_shell(0, W, 0, z1, TH, holes, face=FACE, holes_in=hin)
    plinth(0, W, yo, holes)
    corbels(0, W, yo, z1)
    if kind == 'slit':
        for cx in (1.0, 3.0):
            ho = (cx - .09, cx + .09, 3.0, 4.3); hi_ = (cx - .42, cx + .42, 2.85, 4.45); y0, y1 = yo + FACE, -yo - FACE
            # splay: trapezoid faces from the narrow outer slit to the wide inner opening
            quad('stone', [(ho[0], yo + FACE, ho[2]), (hi_[0], -yo - FACE, hi_[2]), (hi_[1], -yo - FACE, hi_[2]), (ho[1], yo + FACE, ho[2])], (.5,) * 3)
            quad('stone', [(ho[0], yo + FACE, ho[3]), (ho[1], yo + FACE, ho[3]), (hi_[1], -yo - FACE, hi_[3]), (hi_[0], -yo - FACE, hi_[3])], (.5,) * 3)
            quad('stone', [(ho[0], yo + FACE, ho[2]), (ho[0], yo + FACE, ho[3]), (hi_[0], -yo - FACE, hi_[3]), (hi_[0], -yo - FACE, hi_[2])], (.45,) * 3)
            quad('stone', [(ho[1], yo + FACE, ho[2]), (hi_[1], -yo - FACE, hi_[2]), (hi_[1], -yo - FACE, hi_[3]), (ho[1], yo + FACE, ho[3])], (.45,) * 3)
            for zz in (3.0, 4.3):   # dressed sill and lintel stones
                box('stone', (cx, yo + FACE / 2, zz), (.5, FACE + .06, .16), bev=.02)
    if kind == 'postern':
        rin = .66
        door_arch(2.0, 1.55, rin, yo, -yo)
        soffit(2.0, 1.55, rin, yo + FACE, -yo - FACE, flat_to=0.0)
        quad('stone', [(2 - rin, yo + FACE, 0), (2 + rin, yo + FACE, 0), (2 + rin, -yo - FACE, 0), (2 - rin, -yo - FACE, 0)][::-1], (.65,) * 3)
        rune_lintel(2.0, 2.28 + .45, yo - .01 - .04, w=1.9, h=.34, seed=3)
    return None


# ---------- wall-walk ----------
def wallwalk(kind='plain'):
    """Sits on the wall top (pivot at the wall top, z = 0; centre of thickness). Flagged floor, crow-stepped outer parapet carried on
    the wall's corbels, low inner kerb. Walk surface z = .22; parapet top z = 1.9."""
    yo = -TH / 2 - .36
    for i in range(4):
        x0 = i * 1.0
        for (ya, yb) in ((yo, yo + (TH + .36) / 2 + .0), (yo + (TH + .36) / 2, TH / 2)):
            box('stone', ((x0 + .5), (ya + yb) / 2, .11), (1.0 - .012, yb - ya - .012, .22), bev=.025, tint=(R.uniform(.8, 1.05),) * 3)
    crow_parapet(0, W, yo + .26, .52, .22, h_m=1.7)
    # inner kerb
    masonry(0, W, .22, .55, TH / 2 - .13, .26, (), ch=(.16, .33), ln=(.6, 1.0), res=.25)
    # drain spouts
    for x in (1.0, 3.0): box('stone', (x, yo - .12, .3), (.2, .4, .14), bev=.02)


# ---------- towers ----------
TS = 6.0; TT = 1.1                  # tower footprint, wall thickness


def tower_side(face_fn, rz, u=(-3, 3)):
    with xf(T(rz=rz)):
        face_fn(u)


def quoins(z0, z1, side=TS / 2):
    """Alternating long/short dressed stones up each outside corner."""
    z = z0; k = 0
    while z < z1 - .05:
        h = min(R.uniform(.36, .46), z1 - z)
        for cs in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            a, b = (.85, .5) if k % 2 == 0 else (.5, .85)
            tn = R.uniform(.8, 1.1)
            stone((cs[0] * (side - a / 2 + .0), cs[1] * (side - b / 2), z + h / 2), (a - .01, b - .01, h - .01), m='stone', lump=.009, res=.25, round_=.035, tint=(tn,) * 3)
        z += h; k += 1


def tower_shell(z0, z1, kind='plain', door=False, base=False):
    """Hollow 6 m square tower tube. Faces: front -y (rz 0) ... each side built by one wall_shell along x then turned."""
    holes_f = []; hin = None
    zc = (z0 + z1) / 2
    if kind == 'slit': holes_f = [rect_hole(-.1, .1, zc - .6, zc + .6)]; hin = [rect_hole(-.4, .4, zc - .72, zc + .72)]
    if kind == 'window': holes_f = [rect_hole(-.34, .34, zc - .7, zc + .7)]; hin = [rect_hole(-.7, .7, zc - .8, zc + .8)]
    for rz in (0, 90, 180, 270):
        hs = holes_f if (rz in (0, 180) or kind == 'slit') else []
        hh = hin if hs else None
        if door and rz == 0: hs = [arch_hole(0, 1.55, 1.04, rin=.66)]; hh = hs
        ux = (-TS / 2, TS / 2) if rz in (0, 180) else (-TS / 2 + TT, TS / 2 - TT)
        with xf(T(rz=rz)):
            wall_shell(ux[0], ux[1], z0, z1, TT, hs, face=.34, y0=-TS / 2 + TT / 2, holes_in=hh, ch=(.28, .42), ln=(.55, 1.0))
            if base:
                plinth(-TS / 2 - .3 if rz in (0, 180) else ux[0], TS / 2 + .3 if rz in (0, 180) else ux[1], -TS / 2, hs if door and rz == 0 else (), rows=((0, .6, .26), (.6, 1.2, .15), (1.2, 1.8, .06)))
            if holes_f and hs:
                for hx in hs:
                    reveal_rect(hx[0], hx[1], hx[2](0), hx[3](0), -TS / 2 + .34, -TS / 2 + TT - .34, tint=(.45,) * 3) if kind != 'slit' else None
    quoins(z0, z1)
    if door:
        with xf(T()):
            door_arch(0, 1.55, 1.04 - .38, -TS / 2, -TS / 2 + TT)
            soffit(0, 1.55, 1.04 - .38, -TS / 2 + .34, -TS / 2 + TT - .34, flat_to=0.0)
            rune_lintel(0, 3.0, -TS / 2 - .06, w=2.2, h=.36, seed=8)


def p_tower_base(): tower_shell(0, 4.0, 'slit', base=True)
def p_tower_door(): tower_shell(0, 4.0, 'plain', door=True, base=True)
def p_tower_mid(): tower_shell(0, 3.0, 'slit')
def p_tower_window(): tower_shell(0, 3.0, 'window')
def p_tower_plain(): tower_shell(0, 3.0, 'plain')


def p_tower_top():
    """Top storey: 1.55 m of wall, corbel courses projecting 0.36 m on all sides, crow-stepped parapet, flagged roof floor with a stair hatch."""
    tower_shell(0, 1.4, 'plain')
    for rz in (0, 90, 180, 270):
        with xf(T(rz=rz)):
            corbels(-TS / 2 - .36, TS / 2 + .36, -TS / 2, 2.0, rows=((-.6, -.3, .14), (-.3, -.0, .26), (.0, .6, .36)))
            # parapet carried on the corbels (full run, mitred by overlap at the corners)
            crow_parapet(-TS / 2 - .36, TS / 2 + .36, -TS / 2 - .06, .5, 2.6 - .0, h_m=1.7)
    for zz in (0.0,):
        pass
    # walk floor: flags across the whole top, hatch left at one corner
    n = 6
    for i in range(n):
        for j in range(n):
            x0 = -TS / 2 - .3 + i * (TS + .6) / n; y0 = -TS / 2 - .3 + j * (TS + .6) / n
            if i == 0 and j == n - 1: continue
            box('stone', (x0 + (TS + .6) / n / 2, y0 + (TS + .6) / n / 2, 2.55), ((TS + .6) / n - .012, (TS + .6) / n - .012, .2), bev=.02, tint=(R.uniform(.8, 1.05),) * 3)
    # stone under the floor so there is no gap from inside
    box('stone', (0, 0, 2.38), (TS + .6, TS + .6, .1), bev=0, tint=(.6,) * 3)
    # core wall between wall tube top (1.4) and corbels: fill ring
    for rz in (0, 90, 180, 270):
        with xf(T(rz=rz)):
            box('stone', (0, -TS / 2 + TT / 2, 1.7), (TS, TT, .6), bev=0, tint=(.6,) * 3)


def p_tower_roof():
    """Steep square slate roof over the parapet: eaves 0.55 m outside the corbels, ridge to a point 5.2 m up, iron finial."""
    e = TS / 2 + .9; zr = 5.4
    box('timber', (0, 0, .1), (2 * e + .1, 2 * e + .1, .2), bev=.02, tint=(.65,) * 3)
    for rz in (0, 90, 180, 270):
        with xf(T(rz=rz)):
            slate_slope(-e, e, -e, 0.15, 0, zr, taper=lambda t: (-e * (1 - t), e * (1 - t)))
    lathe('iron', [(.06, zr - .1), (.05, zr + .6), (.0, zr + .95)], seg=8, cap=False)
    box('iron', (0, 0, zr + .2), (.12, .12, .3), bev=.02)


# ---------- gatehouse ----------
GW, GD, GH = 10.0, 6.0, 6.0        # gatehouse width (x), depth (y), lower height
PW, PH = 1.9, 3.2                  # passage half width, spring height


def p_gate_lower():
    """Pivot: centre of the passage floor, outside = -y. Barrel-vaulted passage 3.8 m wide, portcullis groove, murder-hole slots."""
    yo = -GD / 2
    hole = [arch_hole(0, PH, PW + .44, rin=PW)]
    for rz in (0, 180):
        with xf(T(rz=rz)):
            wall_shell(-GW / 2, GW / 2, 0, GH, 1.6, hole, face=FACE, y0=yo + .8, ch=(.3, .46), ln=(.6, 1.1))
            plinth(-GW / 2, GW / 2, yo, hole)
            corbels(-GW / 2, GW / 2, yo, GH)
            arch(0, PH, PW, PW + .44, yo + FACE / 2, FACE)
            arch(0, PH, PW, PW + .44, yo + 1.6 - FACE / 2, FACE)
            rune_lintel(0, PH + PW + .62, yo - .06, w=2.8, h=.4, seed=12)
    # side walls of the passage block: filled stone mass left and right of the passage, vaulted inside
    for sx in (-1, 1):
        box('stone', (sx * (PW + (GW / 2 - PW) / 2), 0, GH / 2), (GW / 2 - PW, GD - 2.2, GH), bev=0, tint=(.6,) * 3)
        masonry(PW if sx > 0 else -GW / 2, GW / 2 if sx > 0 else -PW, 0, GH, 0, GD - 2.2, (), m='stone') if False else None
    # passage: floor, jambs (laid stone), barrel vault
    jam = [(0, PH)]
    for sx in (-1, 1):
        with xf(T(rz=90 * sx)):  # laid stone on the passage side faces
            masonry(-(GD - 2.2) / 2 - 1.1, (GD - 2.2) / 2 + 1.1, 0, PH, -PW - .17 + 0.0, .34, (), ch=(.3, .42), ln=(.6, 1), res=.3) if False else None
    for yy in range(7):
        pass
    soffit(0, PH, PW, -GD / 2 + 1.6, GD / 2 - 1.6, flat_to=0.0, tint=(.65,) * 3)
    # laid voussoir ribs inside the vault, and flag floor
    for yv in (-1.2, 0.0, 1.2):
        arch(0, PH, PW - .1, PW + .12, yv, .28)
    for k in range(5):
        box('stone', (0, -2.0 + k * 1.0, -.05), (PW * 2 + .1, 1.0 - .012, .12), bev=.025, tint=(R.uniform(.8, 1.05),) * 3)
    # jamb faces
    for sx in (-1, 1):
        masonry(-GD / 2 + 1.6, GD / 2 - 1.6, 0, PH, sx * (PW + .17), .34, (), rot_ax='y', ch=(.3, .42), ln=(.6, 1), res=.3)
    # side walls: outer ends of the block (x = ±GW/2)
    for sx in (-1, 1):
        with xf(T(rz=90 * sx)):
            pass
    # the block's two side faces (x = ±GW/2) so a curtain wall butts on
    for sx in (-1, 1):
        masonry(-GD / 2 + 1.6, GD / 2 - 1.6, 0, GH, sx * (GW / 2 - .17), .34, (), rot_ax='y', ch=(.3, .46), ln=(.6, 1.1), res=.3)
    # roof deck: flags over the vault
    box('stone', (0, 0, GH + .12), (GW - .02, GD - .02, .24), bev=.02, tint=(.6,) * 3)


def p_gate_upper():
    """Gate chamber on top of the lower block (pivot at its top, z = 0): 3 m storey with a window over the arch and a corbelled,
    crow-stepped parapet all round."""
    yo = -GD / 2
    for rz in (0, 180):
        with xf(T(rz=rz)):
            h = [rect_hole(-.5, .5, 1.0, 2.3)]
            wall_shell(-GW / 2, GW / 2, 0, 2.2, 1.6, h if rz == 0 else [], face=FACE, y0=yo + .8, holes_in=h if rz == 0 else None)
            corbels(-GW / 2, GW / 2, yo, 2.9, rows=((-.7, -.35, .16), (-.35, 0, .3), (0, .7, .42)))
            crow_parapet(-GW / 2 - .1, GW / 2 + .1, yo - .1, .5, 3.6, h_m=1.7, period=2.0)
    for sx in (-1, 1):
        masonry(-GD / 2 + 1.6, GD / 2 - 1.6, 0, 2.2, sx * (GW / 2 - .17), .34, (), rot_ax='y')
        masonry(-GD / 2 - .2, GD / 2 + .2, 2.2, 2.9, sx * (GW / 2 + .12), .6, (), rot_ax='y', ch=(.2, .35), ln=(.6, 1.0))
        masonry(-GD / 2 - .2, GD / 2 + .2, 2.9, 3.6, sx * (GW / 2 + .12), .6, (), rot_ax='y', ch=(.2, .35), ln=(.6, 1.0))
        masonry(-GD / 2, GD / 2, 3.6, 5.3, sx * (GW / 2 - .0), .5, (), rot_ax='y', ch=(.24, .36), ln=(.5, .9), res=.25)
    box('stone', (0, 0, 2.15), (GW - .02, GD - .02, .2), bev=.02, tint=(.6,) * 3)


def p_portcullis():
    """Iron-shod timber grid, 3.8 x 3.9 m, pivot at the bottom centre; spikes along the foot."""
    wd = 3.7
    for i in range(10):
        x = -wd / 2 + .1 + i * (wd - .2) / 9
        box('timber', (x, 0, 2.0), (.13, .13, 3.9), bev=.02)
        box('iron', (x, 0, .12), (.07, .07, .3), bev=.01)
        box('iron', (x, 0, .0), (.05, .05, .12), bev=0, tint=(.9,) * 3)
    for j in range(8):
        box('timber', (0, 0, .35 + j * .5), (wd, .17, .12), bev=.015, tint=(.9,) * 3)
    for j in range(8):
        for i in range(10):
            box('iron', (-wd / 2 + .1 + i * (wd - .2) / 9, -.1, .35 + j * .5), (.07, .03, .07), bev=.006)


def door_leaf(w, h, y=0.0, thick=.1, hinge_left=True, planks=7, big=False):
    """Plank door, pivot at the hinge edge on the floor; iron straps and studs."""
    for i in range(planks):
        x = (i + .5) * w / planks
        box('door', (x, y, h / 2), (w / planks - .008, thick, h), bev=.012, warp=.005, tint=(R.uniform(.75, 1.05),) * 3)
    for zz in ((.5, h - .55) if h < 3 else (.6, 1.8, 3.0, h - .5)):
        box('iron', (w / 2, y - thick / 2 - .01, zz), (w, .025, .14), bev=.006)
        for i in range(int(w / .22)):
            box('iron', ((i + .5) * w / int(w / .22), y - thick / 2 - .03, zz), (.04, .03, .04), bev=.008)
    box('iron', (w - .18, y - thick / 2 - .03, h / 2), (.12, .04, .12), bev=.01)


def p_door_leaf(): door_leaf(1.3, 2.3)
def p_gate_leaf(): door_leaf(1.85, 3.6, thick=.16, planks=9)


# ---------- keep ----------
KT = 2.0


def keep_wall(kind):
    """Pivot: left end on the OUTER face line (outside = -y), body on +y 2 m thick, 4 m long, 3 m tall."""
    z1 = 3.0; holes = []; hin = None
    if kind == 'slit': holes = [rect_hole(1.9, 2.1, .8, 2.3)]; hin = [rect_hole(1.4, 2.6, .65, 2.45)]
    if kind == 'window':
        holes = [rect_hole(1.3, 1.85, .6, 2.45), rect_hole(2.15, 2.7, .6, 2.45)]; hin = [rect_hole(1.0, 3.0, .45, 2.6)]
    if kind == 'door': holes = [arch_hole(2.0, 1.4, 1.4, rin=1.0)]; hin = holes
    wall_shell(0, W, 0, z1, KT, holes, face=.42, y0=KT / 2, holes_in=hin, ch=(.3, .44), ln=(.6, 1.1), res=.25)
    plinth(0, W, 0, holes if kind == 'door' else (), rows=((0, .6, .24), (.6, 1.2, .12)))
    if kind == 'slit':
        h0, h1 = [(g[0], g[1], g[2](0), g[3](0)) for g in (holes[0], hin[0])]
        quad('stone', [(h0[0], .42, h0[2]), (h1[0], KT - .42, h1[2]), (h1[1], KT - .42, h1[2]), (h0[1], .42, h0[2])], (.5,) * 3)
        quad('stone', [(h0[0], .42, h0[3]), (h0[1], .42, h0[3]), (h1[1], KT - .42, h1[3]), (h1[0], KT - .42, h1[3])], (.5,) * 3)
        quad('stone', [(h0[0], .42, h0[2]), (h0[0], .42, h0[3]), (h1[0], KT - .42, h1[3]), (h1[0], KT - .42, h1[2])], (.45,) * 3)
        quad('stone', [(h0[1], .42, h0[2]), (h1[1], KT - .42, h1[2]), (h1[1], KT - .42, h1[3]), (h0[1], .42, h0[3])], (.45,) * 3)
    if kind == 'window':
        reveal_rect(1.3, 1.85, .6, 2.45, .42, KT - .42, tint=(.45,) * 3)
        reveal_rect(2.15, 2.7, .6, 2.45, .42, KT - .42, tint=(.45,) * 3)
        box('stone', (2.0, .24, 1.55), (.3, .5, 1.95), bev=.03)                    # mullion
        for xx in (1.575, 2.425):
            arch(xx, 2.45, .0, .0, 0, 0) if False else None
        for xx in (1.575, 2.425):
            box('stone', (xx, .2, 2.5), (.62, .5, .14), bev=.03)       # lintels
            box('stone', (xx, .2, .55), (.66, .55, .12), bev=.03)       # sills
    if kind == 'door':
        arch(2.0, 1.4, 1.0, 1.4, .21, .42); arch(2.0, 1.4, 1.0, 1.4, KT - .21, .42)
        soffit(2.0, 1.4, 1.0, .42, KT - .42, flat_to=0.0)
        quad('stone', [(1.0, .42, 0), (3.0, .42, 0), (3.0, KT - .42, 0), (1.0, KT - .42, 0)][::-1], (.65,) * 3)


def keep_corner():
    """2 x 2 m quoined corner block at the OUTER corner point (outside is -y and -x); walls start 2 m along each side."""
    box('stone', (1.1, 1.1, 1.5), (1.8, 1.8, 3.0), bev=0, tint=(.62,) * 3)
    masonry(0, 2.0, 0, 3.0, .21, .42, (), ch=(.3, .44), ln=(.6, 1.0), res=.25, offs=.012)
    # -x face as laid stone too
    masonry(.5, 2.0, 0, 3.0, .21, .42, (), rot_ax='y', ch=(.3, .44), ln=(.6, 1.0), res=.25, offs=.012)
    z = 0; k = 0
    while z < 2.95:
        h = min(R.uniform(.34, .46), 3.0 - z)
        a, b = (.9, .55) if k % 2 == 0 else (.55, .9)
        tn = R.uniform(.85, 1.15)
        stone((a / 2, b / 2 + 0.0, z + h / 2), (a, b, h - .012), m='stone', lump=.01, res=.25, round_=.04, tint=(tn,) * 3)
        z += h; k += 1
    plinth(0, 2.0, 0, (), rows=((0, .6, .24), (.6, 1.2, .12)))
    plinth(0, 2.0, 0, (), rows=((0, .6, .24), (.6, 1.2, .12))) if False else None


def keep_parapet():
    """Parapet piece on a keep wall (pivot at the wall top, outer face line, body +y). Corbelled out 0.4 m, crow-stepped, with a walk behind."""
    yo = 0.0
    corbels(0, W, yo, 0.0, rows=((-.9, -.55, .1), (-.55, -.2, .22), (-.2, 0, .4)))
    # walk floor over the wall and corbels
    for i in range(4):
        box('stone', (i + .5, (-.4 + KT) / 2 + .0, .1), (.988, KT + .4, .2), bev=.025, tint=(R.uniform(.8, 1.05),) * 3)
    crow_parapet(0, W, -.4 + .26, .52, .2, h_m=1.7)
    masonry(0, W, .2, .55, KT - .13, .26, (), ch=(.16, .33), ln=(.6, 1.0), res=.25)


# ---------- roofs ----------
def p_keep_roof():
    """4 m section of a steep gable roof over a 12 m keep (6 m each side of the ridge). Pivot: ridge line centre at the eave level, runs along x."""
    half = 6.4; rz = 5.6
    for s in (-1, 1):
        with xf(T(rz=0 if s < 0 else 180)):
            slate_slope(0, W, -half, 0, 0, rz) if s < 0 else slate_slope(-W, 0, -half, 0, 0, rz)
    # timber under the ridge and rafters seen at the eaves
    for i in range(5):
        beam((i * 1.0, -half, -.1), (i * 1.0, 0, rz - .08), .18, .22, bev=.02, warp=0)
        beam((i * 1.0, half, -.1), (i * 1.0, 0, rz - .08), .18, .22, bev=.02, warp=0)
    box('iron', (W / 2, 0, rz + .04), (W, .26, .14), bev=.03)


def p_keep_gable():
    """Crow-stepped gable wall for the end of the keep roof (12 m span, pivot at the base centre, outside -y), 5.4 m high with a stone stack."""
    half = 6.4; hrise = 5.6
    # triangle of laid stone: rows of masonry clipped to a stepped gable
    z = 0
    row = 0
    while z < hrise - .1:
        h = .5
        w_here = half * (1 - (z + h * .5) / hrise) + .05
        steps = int(w_here * 2 / .0 + 1) if False else None
        wall_shell(-w_here, w_here, z, z + h, 1.0, face=.3, y0=0, ch=(.24, .26), ln=(.6, 1.0), res=.28)
        # crow-step cap: stepped stone slab at the end of each course
        for sx in (-1, 1):
            box('stone', (sx * (w_here + .05), 0, z + h - .0), (.4, 1.2, .16), bev=.03, tint=(R.uniform(.85, 1.1),) * 3)
        z += h
    box('stone', (0, 0, hrise + .15), (.5, 1.2, .5), bev=.04)
    # chimney stack
    box('stone', (1.4, .0, hrise - 1.2), (.9, .7, 2.4), bev=.03)


# ---------- stairs ----------
def stair(rise, steps, run, width, cheek=.0, m='stone'):
    """Solid stone stair rising along +x: every step is a block down to the ground; optional parapet (cheek) wall each side."""
    tr = run / steps; rh = rise / steps
    for i in range(steps):
        box(m, (tr * (i + .5), 0, rh * (i + 1) / 2), (tr + .01, width, rh * (i + 1)), bev=.02, tint=(R.uniform(.85, 1.1),) * 3)
        box(m, (tr * (i + .5), 0, rh * (i + 1) - .0), (tr + .014, width + .06, .06), bev=.02, tint=(.95,) * 3)    # worn nosing
    if cheek:
        for sy in (-1, 1):
            pts = []
            masonry(0, run, 0, rise + cheek, sy * (width / 2 + .22), .44, (), ch=(.3, .46), ln=(.6, 1.0), res=.28) if False else None
            for i in range(steps):
                box(m, (tr * (i + .5), sy * (width / 2 + .2), (rh * (i + 1) + cheek) / 2), (tr + .01, .4, rh * (i + 1) + cheek), bev=.03, tint=(R.uniform(.8, 1.05),) * 3)


def p_forestair(): stair(3.0, 16, 4.8, 1.5, cheek=.5)
def p_stair_rampart(): stair(3.0, 16, 3.6, 1.2, cheek=.0)


def p_stair_landing():
    """Platform 2 m x 2 m at z = 3 (top of a 3 m stair), with low parapet walls on the outer sides. Pivot: centre of the stair edge."""
    box('stone', (1.0, 0, 1.4), (2.0, 2.0, 2.8), bev=0, tint=(.6,) * 3)
    for i in range(2):
        for j in range(2):
            box('stone', (.5 + i, -.5 + j, 2.92), (.99, .99, .16), bev=.02, tint=(R.uniform(.85, 1.1),) * 3)
    masonry(0, 2.0, 2.95, 3.5, 1.0 - .13, .26, (), rot_ax='x', res=.28)
    masonry(0.0, 2.0, 2.95, 3.5, 1.87, .26, (), rot_ax='y', res=.28) if False else None
    for sy in (-1, 1):
        masonry(0, 2.0, 2.95, 3.5, sy * 1.0 - sy * .13, .26, (), ch=(.16, .3), ln=(.6, 1.0), res=.28)
    masonry(-1.0, 1.0, 2.95, 3.5, 1.87, .26, (), rot_ax='y', ch=(.16, .3), ln=(.6, 1.0), res=.28)


def p_rune_plaque():
    """2 m x 0.6 m carved plaque to set into a wall: runic band with a plaited border (pivot: left end, bottom, face to -y)."""
    box('stone', (1.0, .06, .3), (2.0, .12, .6), bev=.02, tint=(.9,) * 3)
    hm = rune_band(200, 60, seed=21)
    relief('stone', hm, (0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), 2.0, .6, scale=.014)


def p_wall_end():
    """Stout end pier to finish a curtain wall (6 m high, 2 m square, steep cap) when it does not run into a tower."""
    masonry(-1.0, 1.0, 0, WH, -1.0 + .17, .34, (), ch=(.3, .44), ln=(.55, 1.0))
    masonry(-1.0, 1.0, 0, WH, 1.0 - .17, .34, (), ch=(.3, .44), ln=(.55, 1.0))
    masonry(-1.0, 1.0, 0, WH, -1.0 + .17, .34, (), rot_ax='y', ch=(.3, .44), ln=(.55, 1.0)) if False else None
    box('stone', (0, 0, WH / 2), (2.0, 2.0, WH), bev=0, tint=(.6,) * 3)
    for sx in (-1, 1):
        masonry(-.66, .66, 0, WH, sx * (1.0 - .17), .34, (), rot_ax='y', ch=(.3, .44), ln=(.55, 1.0))
    box('stone', (0, 0, WH + .1), (2.3, 2.3, .22), bev=.04)
    # pyramid cap of slate
    for rz in (0, 90, 180, 270):
        with xf(T(rz=rz)):
            slate_slope(-1.2, 1.2, -1.2, WH + .2, 0, WH + 1.6, taper=lambda t: (-1.2 * (1 - t), 1.2 * (1 - t)))


PIECES = [
    ('DC_Wall_4m', lambda: wall_piece('plain')),
    ('DC_Wall_Slit_4m', lambda: wall_piece('slit')),
    ('DC_Wall_Postern_4m', lambda: wall_piece('postern')),
    ('DC_Wallwalk_4m', wallwalk),
    ('DC_Tower_Base_6m', p_tower_base),
    ('DC_Tower_Door_6m', p_tower_door),
    ('DC_Tower_Mid_6m', p_tower_mid),
    ('DC_Tower_Window_6m', p_tower_window),
    ('DC_Tower_Plain_6m', p_tower_plain),
    ('DC_Tower_Top_6m', p_tower_top),
    ('DC_Tower_Roof_6m', p_tower_roof),
    ('DC_Gate_Lower', p_gate_lower),
    ('DC_Gate_Upper', p_gate_upper),
    ('DC_Portcullis', p_portcullis),
    ('DC_Door_Leaf_Postern', p_door_leaf),
    ('DC_Door_Leaf_Gate', p_gate_leaf),
    ('DC_Keep_Wall_4m', lambda: keep_wall('plain')),
    ('DC_Keep_Wall_Slit_4m', lambda: keep_wall('slit')),
    ('DC_Keep_Wall_Window_4m', lambda: keep_wall('window')),
    ('DC_Keep_Wall_Door_4m', lambda: keep_wall('door')),
    ('DC_Keep_Corner', keep_corner),
    ('DC_Keep_Parapet_4m', keep_parapet),
    ('DC_Keep_Roof_4m', p_keep_roof),
    ('DC_Keep_Gable_Crowstep', p_keep_gable),
    ('DC_Forestair_3m', p_forestair),
    ('DC_Stair_Rampart_3m', p_stair_rampart),
    ('DC_Stair_Landing', p_stair_landing),
    ('DC_Rune_Plaque_2m', p_rune_plaque),
]

MATS = {
    'stone': mat('M_Stone_Megascans', (.20, .20, .19), .85, bump=.9, scale=3.0),
    'timber': mat('M_Wood_Dark', (.07, .052, .04), .7, grain=(1.2, 1.2, 1.2), bump=.3, scale=5),
    'door': mat('M_Wood_Door', (.12, .07, .04), .65, grain=(6, 6, .25), bump=.3, scale=4),
    'slate': mat('M_Shingle', (.075, .085, .105), .55, bump=.5, scale=9),
    'iron': mat('M_Iron', (.04, .04, .045), .5, metal=.8, bump=.2),
    'glow': mat('M_Glow', (.9, .55, .25), .4, emit=(1.0, .55, .22)),
}

if __name__ == '__main__':
    objs = run(PIECES, MATS, OUT, 'exterior', ONLY)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'exterior%s.blend' % ('_' + '_'.join(ONLY) if ONLY else '')))
