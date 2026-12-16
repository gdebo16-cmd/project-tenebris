"""Dwarf harbour TOWN model (no castle): one curved main street along the water, a market square at a bend, lanes climbing the hill
at uneven spacing, houses of different depth, height, stone/timber, set-back and turn, a quay with piers. Built only from the harbour kit.
The plan is Culross / Anstruther-style (a shore street with lanes rising behind it), drawn from memory of those towns, NOT traced from a map.
python town_model.py <fbx_root> <out_dir> [all|hero|street|lane] [samples]"""
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'common.py')).read())
NAME = 'dwarf_town_model'
RT = random.Random(11)
# ---------------- street spine (irregular, smoothed) ----------------
def chaikin(P, n=3):
    for _ in range(n):
        Q = [P[0]]
        for a_, b_ in zip(P, P[1:]): Q += [(.75 * a_[0] + .25 * b_[0], .75 * a_[1] + .25 * b_[1]), (.25 * a_[0] + .75 * b_[0], .25 * a_[1] + .75 * b_[1])]
        Q.append(P[-1]); P = Q
    return P
def resample(P, step):
    out = [P[0]]; need = step
    for a_, b_ in zip(P, P[1:]):
        d = math.hypot(b_[0] - a_[0], b_[1] - a_[1]); pos = 0.0
        while d - pos >= need:
            pos += need; t = pos / d; out.append((a_[0] + (b_[0] - a_[0]) * t, a_[1] + (b_[1] - a_[1]) * t)); need = step
        need -= d - pos
    return out
SP = resample(chaikin([(-66, 2), (-48, 9), (-30, 8), (-14, 2), (4, 6), (16, 17), (32, 23), (50, 19), (66, 11)]), 2.0)
N_ = len(SP)
TH = []
for i in range(N_):
    a_, b_ = SP[max(i - 1, 0)], SP[min(i + 1, N_ - 1)]; TH.append(math.degrees(math.atan2(b_[1] - a_[1], b_[0] - a_[0])))
def nrm(deg): return (-sin(radians(deg)), cos(radians(deg)))
# ---------------- obstacles: oriented boxes (cx, cy, half-width, half-depth, yaw deg) ----------------
OB = []
def overlap(a_, b_, m=0.0):
    ua = (cos(radians(a_[4])), sin(radians(a_[4]))); va = (-ua[1], ua[0]); ub = (cos(radians(b_[4])), sin(radians(b_[4]))); vb = (-ub[1], ub[0])
    d = (b_[0] - a_[0], b_[1] - a_[1])
    for ax in (ua, va, ub, vb):
        ra = a_[2] * abs(ax[0] * ua[0] + ax[1] * ua[1]) + a_[3] * abs(ax[0] * va[0] + ax[1] * va[1])
        rb = b_[2] * abs(ax[0] * ub[0] + ax[1] * ub[1]) + b_[3] * abs(ax[0] * vb[0] + ax[1] * vb[1])
        if abs(d[0] * ax[0] + d[1] * ax[1]) > ra + rb + m: return False
    return True
def hit(b_, m=.3): return any(overlap(b_, o, m) for o in OB)
def tile_at(name, cx, cy, yaw, z=0.0):
    x, y = at(cx, cy, yaw, -1, -1); put(name, x, y, z, yaw)
def tile_name(i, j): return 'HB_Street_Flags_2m' if (i * 7 + j * 3) % 5 == 0 else 'HB_Street_Cobble_2m'
# ---------------- main street, curbs, quay ----------------
for i, (p, th) in enumerate(zip(SP, TH)):
    n_ = nrm(th); OB.append((p[0], p[1], 1.2, 3.4, th))
    for j, off in enumerate((-2, 0, 2)): tile_at(tile_name(i, j), p[0] + n_[0] * off, p[1] + n_[1] * off, th)
for i in range(N_ - 1):
    p, th = SP[i], TH[i]; n_ = nrm(th); q = SP[i + 1]; n2 = nrm(TH[i + 1])
    x, y = p[0] - n_[0] * 3.3, p[1] - n_[1] * 3.3; put('HB_Street_Curb_2m', x, y, 0, th)
    x, y = q[0] + n2[0] * 3.3, q[1] + n2[1] * 3.3; put('HB_Street_Curb_2m', x, y, 0, TH[i + 1] + 180)
QD = 13.0
QL = [(p[0] - nrm(th)[0] * QD, p[1] - nrm(th)[1] * QD, th) for p, th in zip(SP, TH)]
for (x, y, th) in QL[:-1]: put('HB_Quay_Wall_2m', x, y, 0, th)
for k in (6, 17, 29, 41, 54): put('HB_Quay_Bollard', QL[k][0] + nrm(QL[k][2])[0] * .35, QL[k][1] + nrm(QL[k][2])[1] * .35, 0, QL[k][2])
for k in (11, 35, 47): put('HB_Quay_Ring', QL[k][0], QL[k][1], -.9, QL[k][2])
# ---------------- market square on the north side at the bend near x = 20 ----------------
SQ = min(range(N_), key=lambda i: abs(SP[i][0] - 22))
sq_th = TH[SQ]; sq_n = nrm(sq_th)
for dx in range(-7, 7):
    for r in range(3):
        i = min(max(SQ + dx, 0), N_ - 1); p = SP[i]; th = TH[i]; nn = nrm(th); off = 4 + r * 2
        tile_at(tile_name(i + r, 2 + r), p[0] + nn[0] * off, p[1] + nn[1] * off, th)
for dx in range(-7, 7, 3):
    p = SP[SQ + dx]; nn = nrm(TH[SQ + dx]); OB.append((p[0] + nn[0] * 7, p[1] + nn[1] * 7, 2.2, 4.0, TH[SQ + dx]))
pc = SP[SQ]; put('HB_Lantern', pc[0] + sq_n[0] * 6.5, pc[1] + sq_n[1] * 6.5, 0.0, 0)
for k, (dx, off, kind) in enumerate(((-4, 5.2, 'HB_Barrel'), (-3, 5.6, 'HB_Crate'), (3, 6.0, 'HB_Barrel'), (4, 5.0, 'HB_Crate'), (0, 8.0, 'HB_Barrel'))):
    p = SP[SQ + dx]; nn = nrm(TH[SQ + dx]); put(kind, p[0] + nn[0] * off, p[1] + nn[1] * off, 0, RT.uniform(0, 360))
# ---------------- lanes climbing the hill (uneven spacing and angle) ----------------
LANES = [(9, 8, 30), (22, -12, 26), (36, 5, 34), (49, -9, 24), (62, 14, 22)]
lane_defs = []
for (si, jit, ln) in LANES:
    p, th = SP[si], TH[si]; n_ = nrm(th); ph = th + 90 + jit; d = (cos(radians(ph)), sin(radians(ph)))
    P0 = (p[0] + n_[0] * 3.4, p[1] + n_[1] * 3.4); lane_defs.append((P0, ph, ln))
    for s in range(0, ln, 2):
        for j, off in enumerate((-1, 1)):
            c = (P0[0] + d[0] * (s + 1) + (-d[1]) * off, P0[1] + d[1] * (s + 1) + d[0] * off)
            tile_at(tile_name(s, j + si), c[0], c[1], ph)
        OB.append((P0[0] + d[0] * (s + 1), P0[1] + d[1] * (s + 1), 1.1, 1.3, ph))
# ---------------- houses ----------------
HOUSES = 0
def lot_house(cx, cy, rot, nn, stone, st, ex):
    global HOUSES
    b_ = (cx, cy, 3.35, nn + .5, rot)
    if hit(b_): return False
    OB.append(b_); house(cx, cy, rot, stone, ex, nn, st); HOUSES += 1; return True
def extras(rr, stone):
    e = []
    if rr.random() < .5: e.append('canopy')
    if rr.random() < .35: e.append('dormer')
    if stone and rr.random() < .5: e.append('stair')
    return e
def row_along(getp, side, s0, s1, front, depths, seed, step_gap=(0, 0, 1, 3, 5), yawj=3.0):
    """Walk along a path (getp(s) -> (x, y, yaw)), side +1 left / -1 right, lay lots of uneven width, depth, height, set-back."""
    rr = random.Random(seed); s = s0
    while s < s1:
        nn = rr.choice(depths); st = rr.choice((2, 2, 2, 1)); stone = rr.random() < .4
        setb = rr.choice((0, 0, .6, 1.4, 2.5)); w = 6.3 + rr.choice((0, 0, .4, 1.0))
        x, y, th = getp(s + w / 2); nn_ = nrm(th)
        dist = front + setb + nn
        cx, cy = x + side * nn_[0] * dist, y + side * nn_[1] * dist
        rot = th + (0 if side > 0 else 180) + rr.uniform(-yawj, yawj)
        ok = lot_house(cx, cy, rot, nn, stone, st, extras(rr, stone))
        s += w + (rr.choice(step_gap) if ok else 1.0)
def spine_at(s):
    i = int(min(max(s / 2.0, 0), N_ - 1)); return SP[i][0], SP[i][1], TH[i]
row_along(spine_at, +1, 0, 2.0 * (N_ - 1) - 6, 3.7, (3, 4, 5, 6), 21)      # north side of the street
row_along(spine_at, -1, 0, 2.0 * (N_ - 1) - 6, 3.7, (3,), 22, (0, 1, 3, 6, 9))  # shallow south side, the quay is behind
for k, (P0, ph, ln) in enumerate(lane_defs):
    def lane_at(s, P0=P0, ph=ph):
        return P0[0] + cos(radians(ph)) * s, P0[1] + sin(radians(ph)) * s, ph
    row_along(lane_at, +1, 6, ln - 2, 2.7, (3, 4, 5), 40 + k, (0, 1, 2, 4), 5.0)
    row_along(lane_at, -1, 6, ln - 2, 2.7, (3, 4, 5), 60 + k, (0, 1, 2, 4), 5.0)
# a second row up the hill behind the north houses (reached by the lanes), fronting the lane ends
for (P0, ph, ln) in lane_defs[::2]:
    ex_, ey_ = P0[0] + cos(radians(ph)) * (ln + 5), P0[1] + sin(radians(ph)) * (ln + 5)
    for off in (-5.5, 5.5):
        cx, cy = ex_ - sin(radians(ph)) * off, ey_ + cos(radians(ph)) * off
        lot_house(cx, cy, ph + 90 + (180 if off > 0 else 0) + RT.uniform(-8, 8), RT.choice((3, 4, 5)), RT.random() < .5, RT.choice((1, 2)), ['canopy'])
# back lots: infill in the band behind the street rows, each facing the nearest street so no two houses line up
RI = random.Random(77)
for _ in range(900):
    i = RI.randrange(2, N_ - 2); p = SP[i]; th = TH[i]; n_ = nrm(th); off = RI.uniform(11, 46); al = RI.uniform(-5, 5)
    cx, cy = p[0] + n_[0] * off + cos(radians(th)) * al, p[1] + n_[1] * off + sin(radians(th)) * al
    lot_house(cx, cy, th + RI.uniform(-25, 25), RI.choice((3, 3, 4, 4, 5)), RI.random() < .5, RI.choice((1, 2, 2)), extras(RI, False))
# apron paving between the street and the quay where no house stands
for i in range(N_ - 1):
    p, th = SP[i], TH[i]; n_ = nrm(th)
    for r in range(5):
        off = -5.0 - r * 2
        cx, cy = p[0] + n_[0] * off, p[1] + n_[1] * off
        if not hit((cx, cy, 1.0, 1.0, th), 0.0): tile_at(tile_name(i, r + 1), cx, cy, th, 0.0)
# piers into the water and quay clutter
for k in (8, 25, 44):
    x, y, th = QL[k]; n_ = nrm(th)
    for j in range(6): put('HB_Dock_2m' if j < 5 else 'HB_Dock_End_2m', x - n_[0] * (2 * j + 1.0) - cos(radians(th)) * 1.0 + 0, y - n_[1] * (2 * j + 1.0) - sin(radians(th)) * 1.0, 0, th - 90)
    put('HB_Mooring_Post', x - n_[0] * 3 + cos(radians(th)) * 1.3, y - n_[1] * 3 + sin(radians(th)) * 1.3, 0, 0)
    put('HB_Crate', x - n_[0] * 2.5 - cos(radians(th)) * .8, y - n_[1] * 2.5 - sin(radians(th)) * .8, 0, th + 10)
x, y, th = QL[52]; put('HB_Quay_Stairs_4m', x, y, 0, th)
for k in (4, 14, 30, 38, 50):
    p = SP[k]; n_ = nrm(TH[k]); put('HB_Barrel' if k % 2 else 'HB_Crate', p[0] - n_[0] * 11.8 - n_[1] * .5, p[1] - n_[1] * 11.8 + n_[0] * .5, 0, RT.uniform(0, 360))
print('houses', HOUSES, flush=True)
# ---------------- ground (land rises behind the street, falls away at the quay) and shots ----------------
GSIZE, GLOC, WATER_Z = 520, (0, 60, 0), -2.2
PT = SP[::2]; QT = [(x, y) for (x, y, _) in QL[::2]]
def land(x, y):
    bd, sgn = 1e9, 1
    for p, th in zip(SP[::2], TH[::2]):
        d = math.hypot(x - p[0], y - p[1])
        if d < bd: bd = d; n_ = nrm(th); sgn = 1 if (x - p[0]) * n_[0] + (y - p[1]) * n_[1] >= 0 else -1
    base = -.1 + noise.noise(Vector((x * .06, y * .06, 0))) * .08
    if sgn < 0 and bd > 12.8: return -4.0
    hill = max(0.0, (bd * sgn - 38) / 45) ** 1.5 * 22 * (1 + noise.noise(Vector((x * .03, y * .03, 4))) * .3) if sgn > 0 else 0
    return base + min(hill, 24.0)
ia, ib = 6, 40
pa, pb = SP[ia], SP[ib]
SHOTS = [('hero', (10, -100, 60), (0, 24, 2), 27, (2000, 1200)),
         ('street', (SP[3][0], SP[3][1] + .3, 1.75), (SP[26][0], SP[26][1] + 1.5, 4.5), 22, (2000, 1200)),
         ('lane', (lane_defs[2][0][0] - 2.5, lane_defs[2][0][1] - 1.0, 1.75), (lane_defs[2][0][0] + cos(radians(lane_defs[2][1])) * 20, lane_defs[2][0][1] + sin(radians(lane_defs[2][1])) * 20, 4.5), 22, (2000, 1200))]
exec(open(os.path.join(HERE, 'tail.py')).read())
