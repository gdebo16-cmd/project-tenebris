"""Dwarf CASTLE model rebuilt on the plan of Dunnottar Castle (Aberdeenshire): a flat-topped sea-cliff headland joined to the land by a
narrow neck, a gatehouse at the head of the approach, a tower house, a chapel, a palace range and service buildings round an irregular
yard, and a curtain wall that follows the cliff edge, with square bastions. Built only from the dwarf castle, interior and harbour kits.
The plan is drawn from what I know of Dunnottar, not traced from a survey. The tower house and the east range are cut open.
python castle_dunnottar.py <fbx_root> <out_dir> [all|hero|cutaway|cutaway2|gate] [samples]"""
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'common.py')).read())
NAME = 'dwarf_castle_dunnottar'
RT = random.Random(3)
# ---------------- plateau outline (wall centre line, counter-clockwise, gate on the south edge, sea cliffs all round) ----------------
V = [(-14, 0), (14, 2), (24, 22), (26, 50), (18, 78), (4, 96), (-14, 92), (-24, 66), (-22, 36), (-26, 16)]
NV = len(V)
def seg(i): return V[i], V[(i + 1) % NV]
def ang(p, q): return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
def dist(p, q): return math.hypot(q[0] - p[0], q[1] - p[1])
# obstacles (oriented boxes) so nothing overlaps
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
def inside(x, y, poly=V):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
def seg_dist(x, y, p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]; t = max(0.0, min(1.0, ((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy))); return math.hypot(x - p[0] - t * dx, y - p[1] - t * dy)
# ---------------- curtain wall ----------------
def wall_run(P, Q, sx_pieces=4.0, rot=None):
    L = dist(P, Q); n = max(1, round(L / sx_pieces)); s = L / (n * 4.0); a_ = ang(P, Q) if rot is None else rot
    for k in range(n):
        x = P[0] + (Q[0] - P[0]) * k / n; y = P[1] + (Q[1] - P[1]) * k / n
        put('DC_Wall_Slit_4m' if (k + int(P[0])) % 3 == 1 else 'DC_Wall_4m', x, y, 0, a_, s); put('DC_Wallwalk_4m', x, y, 6.0, a_, s)
    OB.append(((P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2, L / 2, 1.0, ang(P, Q)))
TOWERS = {1: 'tall', 2: 'bastion', 3: 'tall', 4: 'bastion', 5: 'tall', 6: 'bastion', 7: 'bastion', 8: 'bastion', 9: 'tall', 0: 'tall'}
for i in range(NV):
    P, Q = seg(i); a_ = ang(P, Q); d_ = (cos(radians(a_)), sin(radians(a_)))
    ia = 3.2; ib = 3.2
    A = (P[0] + d_[0] * ia, P[1] + d_[1] * ia); B = (Q[0] - d_[0] * ib, Q[1] - d_[1] * ib)
    if i == 0:                                       # the gate sits in the middle of the south edge
        m = ((P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2); g1 = (m[0] - d_[0] * 5.0, m[1] - d_[1] * 5.0); g2 = (m[0] + d_[0] * 5.0, m[1] + d_[1] * 5.0)
        wall_run(A, g1); wall_run(g2, B)
        inn = (-d_[1] * 2.2, d_[0] * 2.2)
        put('DC_Gate_Lower', m[0] + inn[0], m[1] + inn[1], 0, a_); put('DC_Gate_Upper', m[0] + inn[0], m[1] + inn[1], 6.0, a_)
        put('DC_Portcullis', m[0] - inn[0] * 0 + inn[0] * .27, m[1] + inn[1] * .27, 0, a_); put('DC_Door_Leaf_Gate', m[0] - inn[0] * .3, m[1] - inn[1] * .3, 0, a_)
        GATE = (m, a_)
    else: wall_run(A, B)
for i, v in enumerate(V):                            # a tall tower or a squat bastion on every angle
    a_ = ang(*seg(i)); kind = TOWERS[i]
    put('DC_Tower_Door_6m', v[0], v[1], 0, a_)
    if kind == 'tall':
        put('DC_Tower_Window_6m', v[0], v[1], 4, a_); put('DC_Tower_Mid_6m', v[0], v[1], 7, a_)
        if i % 2: put('DC_Tower_Roof_6m', v[0], v[1], 10, a_)
        else: put('DC_Tower_Top_6m', v[0], v[1], 10, a_)
    else: put('DC_Tower_Top_6m', v[0], v[1], 4, a_)
    OB.append((v[0], v[1], 3.6, 3.6, a_))
# ---------------- generic block built from the keep kit (corner posts, 4 m wall bays, optional open front) ----------------
def block(ox, oy, rot, nx, ny, levels, open_front=False, door_bay=0, tag='', win=(1, 3)):
    Lx, Ly = 4 * nx + 4, 4 * ny + 4
    def Pl(nm, lx, ly, z=0.0, r=0.0, pre=''):
        x, y = at(ox, oy, rot, lx, ly); o = put(nm, x, y, z, rot + r); o.name = pre + nm if pre else o.name; return o
    top = 3 * len(levels)
    for z in levels:
        lv = int(z // 3)
        for (px, py, r) in ((0, 0, 0), (Lx, 0, 90), (Lx, Ly, 180), (0, Ly, 270)): Pl('DC_Keep_Corner', px, py, z, r)
        for i in range(nx):
            if not (open_front):
                nm = 'DC_Keep_Wall_Door_4m' if (lv == 0 and i == door_bay) else ('DC_Keep_Wall_Window_4m' if (lv > 0 and (i + lv) % 2 == 0) else ('DC_Keep_Wall_Slit_4m' if lv == 0 else 'DC_Keep_Wall_4m'))
                Pl(nm, 2 + 4 * i, 0, z, 0)
            Pl('DC_Keep_Wall_Window_4m' if (lv > 0 and (i + lv) % 2 == 1) else ('DC_Keep_Wall_Slit_4m' if lv == 0 else 'DC_Keep_Wall_4m'), Lx - 2 - 4 * i, Ly, z, 180)
        for j in range(ny):
            for (px, py, r) in ((Lx, 2 + 4 * j, 90), (0, Ly - 2 - 4 * j, 270)):
                Pl('DC_Keep_Wall_Window_4m' if (lv > 0 and (j + lv + (r == 90)) % 2 == 0) else ('DC_Keep_Wall_Slit_4m' if lv == 0 else 'DC_Keep_Wall_4m'), px, py, z, r)
    for i in range(nx + 1): Pl('DC_Keep_Roof_4m', 4 * i - .0, Ly / 2, top, 0, 'CUT_' if tag == 'cut' else '')
    Pl('DC_Keep_Gable_Crowstep', Lx, Ly / 2, top, 90, 'CUT_' if tag == 'cut' else ''); Pl('DC_Keep_Gable_Crowstep', 0, Ly / 2, top, 270, 'CUT_' if tag == 'cut' else '')
    OB.append((*at(ox, oy, rot, Lx / 2, Ly / 2), Lx / 2 + .5, Ly / 2 + .5, rot))
    return Pl, Lx, Ly
# ---------------- tower house (west side, front cut open toward the yard) ----------------
Pk, Lxk, Lyk = block(-7, 42, 90, 2, 2, (0, 3, 6, 9), open_front=True, tag='cut')
cx_, oy_ = 6.0, 0.0
cells = {'A': (cx_ - 2, 4), 'B': (cx_ + 2, 4), 'C': (cx_ - 2, 8), 'D': (cx_ + 2, 8)}
def floor(kind, cell, z): Pk('DCI_Floor_Flagstone_4x4' if kind == 'f' else 'DCI_Floor_Plank_4x4', cells[cell][0], cells[cell][1], z)
for c in 'ABCD': floor('f', c, 0)
for z, cs in ((3, 'BCD'), (6, 'ABC'), (9, 'BCD')):
    for c in cs: floor('p', c, z)
Pk('DCI_Stair_Straight_3m', cx_ - 4, 3.0, 0, 0); Pk('DCI_Stair_Straight_3m', cx_ + 4, 9.0, 3, 180); Pk('DCI_Stair_Straight_3m', cx_ - 4, 3.0, 6, 0)
Pk('DCI_Hearth_Great', cx_, 11.2, 0, 180); Pk('DCI_Table_Long', cx_ + 2, 7.5, 0, 90); Pk('DCI_Bench', cx_ + 2.9, 7.5, 0, 90); Pk('DCI_Brazier_Iron', cx_ - 3, 9, 0)
Pk('DCI_Bed_Box', cx_ + 2, 9.2, 3, 180); Pk('DCI_Chest', cx_ - 3, 9.2, 3, 180); Pk('DCI_Shelf_Wall', cx_ - 2, 11.5, 6, 180); Pk('DCI_Throne', cx_ + 1, 11.2, 9, 180)
Pk('DCI_Rug_Woven', cx_ - 2, 8, 6); Pk('DCI_Weapon_Rack', cx_ + 3.6, 5, 3, -90); Pk('DCI_Chandelier_Iron', cx_, 6, 11.6); Pk('DCI_Armor_Stand', cx_ + 3.3, 10.8, 9, 180)
for z in (3, 6, 9): Pk('DCI_Rail_4m', cx_ - 2 if z != 6 else cx_ + 2, 6, z, 0)
# ---------------- east range (palace / great hall), long side open to the yard ----------------
Pr, Lxr, Lyr = block(12, 62, -90, 6, 2, (0, 3), open_front=True, tag='cut')
for ix in range(6):
    for iy in range(2): Pr('DCI_Floor_Flagstone_4x4', 4 + ix * 4, 4 + iy * 4, 0)
for ix in range(3, 6):
    for iy in range(2): Pr('DCI_Floor_Plank_4x4', 4 + ix * 4, 4 + iy * 4, 3)
for x in (6, 10, 14): Pr('DCI_Truss_Hammerbeam_8m', x, 8, 0, 90)
Pr('DCI_Hearth_Great', 16, 11.2, 0, 180); Pr('DCI_Throne', 6, 11.2, 0, 180); Pr('DCI_Table_Long', 11, 6, 0, 0); Pr('DCI_Table_Long', 11, 9.4, 0, 0)
Pr('DCI_Bench', 11, 4.8, 0, 0); Pr('DCI_Bench', 11, 7.6, 0, 0); Pr('DCI_Rug_Woven', 11, 8, 0); Pr('DCI_Chandelier_Iron', 11, 8, 5.6); Pr('DCI_Gallery_4m', 18, 11.0, 3, 180); Pr('DCI_Gallery_4m', 22, 11.0, 3, 180)
Pr('DCI_Bed_Box', 20, 9.6, 3, 180); Pr('DCI_Chest', 25, 9.8, 3, 180); Pr('DCI_Barrel', 25.4, 3, 0, 0); Pr('DCI_Crates', 24.5, 4.8, 0, 0)
Pr('DCI_Banner_Hanging', 6, 11.5, 2.9, 180); Pr('DCI_Banner_Hanging', 16, 11.5, 2.9, 180)
# ---------------- north range (closed), chapel, and stone outbuildings from the harbour kit ----------------
block(-10, 72, 0, 4, 2, (0, 3), door_bay=1)
block(-19, 12, 0, 3, 2, (0, 3), door_bay=1)
def hb(cx, cy, rot, n, st=1, ex=()):
    b_ = (cx, cy, 3.35, n + .5, rot)
    if hit(b_, .6): return False
    OB.append(b_); house(cx, cy, rot, True, list(ex), n, st); return True
for (x, y, r, n, st) in ((15, 12, 0, 3, 1), (7, 14, 10, 4, 1), (-7, 26, -8, 4, 1), (14, 34, 90 + 5, 3, 1), (-14, 64, 100, 3, 1), (9, 54, 80, 3, 1), (-3, 66, 180, 3, 2)):
    hb(x, y, r, n, st, ('canopy',) if RT.random() < .5 else ())
# ---------------- yard paving: cobble where nothing stands, walk-up stairs to the wall-walk ----------------
for x in range(-24, 26, 2):
    for y in range(2, 96, 2):
        cx, cy = x + 1, y + 1
        if not inside(cx, cy) or min(seg_dist(cx, cy, *seg(i)) for i in range(NV)) < 3.0: continue
        if hit((cx, cy, 1.0, 1.0, 0.0), .4): continue
        put('HB_Street_Cobble_2m' if (x // 2 + y // 2) % 4 else 'HB_Street_Flags_2m', x, y, 0.02)
def ramp_stair(P, Q, off):                           # wall-walk stairs on the inside of an edge
    a_ = ang(P, Q); d_ = (cos(radians(a_)), sin(radians(a_))); inn = (-d_[1], d_[0]); b = (P[0] + d_[0] * off + inn[0] * 1.55, P[1] + d_[1] * off + inn[1] * 1.55)
    put('DC_Stair_Rampart_3m', b[0], b[1], 0, a_)
    c = (b[0] + d_[0] * 3.6 + inn[0] * .3, b[1] + d_[1] * 3.6 + inn[1] * .3); put('DC_Stair_Landing', c[0], c[1], 3, a_)
    e = (c[0] + d_[0] * 2.0 - inn[0] * .3, c[1] + d_[1] * 2.0 - inn[1] * .3); put('DC_Stair_Rampart_3m', e[0], e[1], 3, a_)
ramp_stair(V[1], V[2], 4); ramp_stair(V[4], V[5], 3); ramp_stair(V[7], V[8], 5)
for (x, y, r) in ((4, 8, 10), (-4, 9, 0), (-9, 40, 20), (3, 40, 80), (8, 70, 0), (-16, 30, 0)): put('HB_Barrel', x, y, 0, r)
for (x, y, r) in ((5, 9, 5), (-10, 39, 30), (2, 41, -10)): put('HB_Crate', x, y, 0, r)
# ---------------- approach up the neck: paved ramp, rises 7 m over 28 m ----------------
SLOPE = .25; PIT = math.degrees(math.atan(SLOPE))
gm, ga = GATE
for k in range(14):
    for xi in range(-3, 3):
        y = -2.0 - k * 1.94 + 0.0
        put('HB_Street_Cobble_2m' if (k + xi) % 4 else 'HB_Street_Flags_2m', xi * 2 + (0.0), -(k * 1.94) , -SLOPE * (k * 1.94), 0, 1.0, -PIT) if False else None
for k in range(15):
    yb = -k * 1.94 - 1.94
    for xi in range(-3, 3):
        put('HB_Street_Cobble_2m' if (k + xi) % 4 else 'HB_Street_Flags_2m', xi * 2, yb + 0.55 - 0.0, SLOPE * (yb + 0.55) - 0.03, 0, 1.0, PIT)
for k in range(3): put('DC_Wall_4m', -8.5, -k * 4 - 1.0, SLOPE * (-k * 4 - 1.0) , -90, 1.0, 0) if False else None
# ---------------- ground: headland, neck, mainland, sea ----------------
GSIZE, GSUB, GLOC, WATER_Z = 360, 330, (0, 20, 0), -38.0
def land(x, y):
    n_ = noise.noise(Vector((x * .07, y * .07, 1)))
    if inside(x, y): top = 0.0
    else: top = None
    d = min(seg_dist(x, y, *seg(i)) for i in range(NV))
    k_ = min(1.0, max(0.0, (d - 2.2) / 5.0))
    plate = -.05 + n_ * .05 if (top is not None or d < 2.2) else -(d - 2.2) * 2.6 - abs(n_) * 5 - 1.2 + k_ * (noise.noise(Vector((x * .11, y * .11, 3))) * 5.0 + noise.noise(Vector((x * .35, y * .35, 7))) * 1.8)
    neck = -99.0
    if y < 2.2 and abs(x) < 24:
        yy = max(y, -28.0); z0 = max(-7.0, yy * SLOPE) - .12 if y > -28 else -7.0 - .12
        side = max(0.0, abs(x) - 8.0); neck = z0 - side * 2.4 - abs(n_) * 2
    main = -99.0
    if y < -34: main = -7.0 + max(0.0, (-34 - y)) * .08 + n_ * 1.0 + max(0.0, (-34 - y) / 90) ** 2 * 30
    return max(plate, neck, main, -60.0)
def POST(g):
    rock = mat('S_Rock', (.17, .155, .14), .95, bump=2.2, scale=.9); g.data.materials.append(rock)
    for p in g.data.polygons: p.material_index = 0 if p.normal.z > .72 else 1
for (ox_, oy_, rot_, lx, ly, lz, e) in ((-7, 42, 90, 6, 4, 1.8, 900), (-7, 42, 90, 6, 8, 4.8, 700), (-7, 42, 90, 6, 7, 7.8, 600), (-7, 42, 90, 6, 7, 10.8, 500),
                                         (12, 62, -90, 8, 8, 2.4, 1500), (12, 62, -90, 20, 8, 2.4, 1500), (12, 62, -90, 14, 7, 5.4, 800)):
    x_, y_ = at(ox_, oy_, rot_, lx, ly)
    L_ = bpy.data.lights.new('fill', 'POINT'); L_.energy = e; L_.color = (1.0, .66, .38); L_.shadow_soft_size = .5
    lo = bpy.data.objects.new('fill', L_); sc.collection.objects.link(lo); lo.location = (x_, y_, lz)
SHOTS = [('hero', (84, -78, 40), (0, 46, -2), 30, (2000, 1200)),
         ('cutaway', (34, 44, 27), (-12, 48, 5), 30, (2000, 1200)),
         ('cutaway2', (-6, 36, 26), (18, 47, 4), 30, (2000, 1200)),
         ('gate', (18, -52, 8), (0, 6, 5), 26, (2000, 1200))]
exec(open(os.path.join(HERE, 'tail.py')).read())
