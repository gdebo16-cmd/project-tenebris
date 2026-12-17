"""Dwarf CASTLE model: ONE massive joined building round an enclosed courtyard, after Linlithgow Palace (Scotland). Linlithgow's footprint was read
off OpenStreetMap z18 tiles: a ~53 x 55 m quadrangle with ~13 m deep ranges round a ~27 x 31 m court and the entrance on the east. Here, with 4 m kit bays:
52 x 56 m, ranges 12 m deep, court 28 x 32 m. Four ranges + four corner towers, 3-4 storeys, joined at every corner:
 north range  = chapel (tall) + dungeon underneath + kitchens/chambers     south range = GREAT HALL (tall) + chambers
 west range   = THRONE ROOM (tall) + stair tower                          east range  = gatehouse (entrance through the range) + guard rooms/chambers
Every range is open on the courtyard side so the cut-away shows all rooms and stairs; the outside is closed, windowed stone with a gatehouse.
python castle_palace.py <fbx_root> <out_dir> [all|hero|gate|cutaway|cutaway2|cutaway3|plan] [samples]"""
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'common.py')).read())
NAME = 'dwarf_castle_palace'
RT = random.Random(3)
CEN = (26.0, 28.0)                                  # courtyard centre; ranges: N y44..56, S y0..12, W x0..12, E x40..52
def at_(c, th, lx, ly): return at(c[0], c[1], th, lx, ly)
def block(C, theta, L, W, levels, gap=None, door=None, flip_in=True):
    """One range of the keep kit. Front (local y=0) opens onto the courtyard (cut-away); back wall (y=W) is the closed outside.
    gap=(bays, zmax): back-wall bays left out below zmax for a gate. Returns a placer P(name, lx, ly, z, rot) in the range's own frame."""
    f = (sin(radians(theta)), -cos(radians(theta)))
    if flip_in and f[0] * (CEN[0] - C[0]) + f[1] * (CEN[1] - C[1]) < 0: theta += 180
    nx = round((L - 4) / 4); ny = round((W - 4) / 4); ox, oy = at(C[0], C[1], theta, -L / 2, -W / 2)
    def P(nm, lx, ly, z=0.0, r=0.0, sc=1.0, pre=''):
        x, y = at(ox, oy, theta, lx, ly); o = put(nm, x, y, z, theta + r, sc)
        if pre: o.name = pre + nm
        return o
    top = max(levels) + 3
    for z in levels:
        lv = int(z // 3)
        for (px, py, r) in ((0, 0, 0), (L, 0, 90), (L, W, 180), (0, W, 270)): P('DC_Keep_Corner', px, py, z, r)
        for i in range(nx):
            if gap and i in gap[0] and z < gap[1]: continue
            nm = 'DC_Keep_Wall_Slit_4m' if lv <= 0 else ('DC_Keep_Wall_Window_4m' if (i + lv) % 2 == 0 else 'DC_Keep_Wall_4m')
            P(nm, L - 2 - 4 * i, W, z, 180)
        for j in range(ny):
            P('DC_Keep_Wall_Slit_4m' if lv <= 0 else ('DC_Keep_Wall_Window_4m' if (j + lv) % 2 == 0 else 'DC_Keep_Wall_4m'), L, 2 + 4 * j, z, 90)
            P('DC_Keep_Wall_Slit_4m' if lv <= 0 else ('DC_Keep_Wall_Window_4m' if (j + lv) % 2 == 1 else 'DC_Keep_Wall_4m'), 0, W - 2 - 4 * j, z, 270)
    sy = (W + 1.0) / 12.8
    for i in range(nx + 1): P('DC_Keep_Roof_4m', 4 * i, W / 2, top, 0, (1, sy, sy), 'CUT_')
    gs = (W + 1.0) / 12.0
    P('DC_Keep_Gable_Crowstep', L, W / 2, top, 90, (gs, 1, gs), 'CUT_'); P('DC_Keep_Gable_Crowstep', 0, W / 2, top, 270, (gs, 1, gs), 'CUT_')
    P.nx, P.L, P.W, P.top, P.theta, P.levels = nx, L, W, top, theta, levels
    # lights for the cut-away renders
    for i in range(1, nx, 3):
        for z in levels:
            x, y = at(ox, oy, theta, 4 + 4 * i, 6.0); L_ = bpy.data.lights.new('fill', 'POINT'); L_.energy = 520; L_.color = (1.0, .66, .38); L_.shadow_soft_size = .5
            lo = bpy.data.objects.new('fill', L_); sc.collection.objects.link(lo); lo.location = (x, y, z + 2.3)
    return P
def cell(i, row): return (4 + 4 * i, 4 if row == 0 else 8)
def floors(P, z, i0, i1, kind, holes=()):
    for i in range(i0, i1 + 1):
        for row in (0, 1):
            if (i, row) in holes: continue
            x, y = cell(i, row); P('DCI_Floor_Flagstone_4x4' if kind == 'f' else 'DCI_Floor_Plank_4x4', x, y, z)
def stairs(P, i0, zs):
    """Straight flights in a 2-cell stair block, switching back every storey. Returns {z_arrival: hole cell}."""
    holes = {}
    for k, z in enumerate(zs):
        if k % 2 == 0: P('DCI_Stair_Straight_3m', 2 + 4 * i0, 3.0, z, 0); holes[z + 3] = (i0, 0)
        else: P('DCI_Stair_Straight_3m', 2 + 4 * i0 + 8, 9.0, z, 180); holes[z + 3] = (i0 + 1, 1)
        P('DCI_Rail_4m', 4 + 4 * i0 + 2 + (0 if k % 2 == 0 else 4), 6.0, z + 3, 0)
    return holes
# ================= NORTH RANGE: dungeon under chapel under chambers (L 52, 12 cells) =================
N = block((26, 50), 0, 52, 12, (-3, 0, 3, 6, 9))
hN = stairs(N, 6, [-3, 0, 3, 6])
floors(N, -3, 0, 11, 'f')                                              # dungeon floor
floors(N, 0, 0, 11, 'f', {hN[0]})                                      # chapel / ground floor
floors(N, 3, 6, 11, 'p', {hN[3]}); floors(N, 6, 6, 11, 'p', {hN[6]}); floors(N, 9, 6, 11, 'p', {hN[9]})  # chambers over the kitchens, stair tower
for xb in (8, 16, 24):                                                 # dungeon cells with cell doors
    for y in (4, 8): N('DCI_Wall_Door' if y == 8 else 'DCI_Wall_Stone', xb, y, -3, 90)
for x in (4, 12, 20): N('DCI_Chest', x, 9.6, -3, 180)
for xc in (4, 12, 20): N('DC_Portcullis', xc, 0.35, -3, 0, (1.08, 1, 1)); N('DCI_Brazier_Iron', xc + 2.5, 3, -3)
for xc in (30, 38, 46): N('DCI_Brazier_Iron', xc, 1.5, -3)
N('DCI_Brazier_Iron', 28, 5, -3); N('DCI_Barrel', 40, 3, -3); N('DCI_Barrel', 41.5, 3.5, -3); N('DCI_Crates', 44, 4, -3); N('DCI_Weapon_Rack', 36, 10, -3, 180); N('DCI_Bench', 36, 6, -3, 0)
N('DCI_Table_Long', 44, 8, -3, 90); N('DCI_Stool', 42, 8, -3); N('DCI_Sconce_Iron', 10, 9.9, -1.2, 180)
# chapel (cells 0-5, 24 m, full height): chancel arch, altar, pews, pillars, rood loft
N('DCI_Wall_Arch_Wide', 24, 6, 0, 90)
N('DCI_Table_Long', 3.4, 6, 0, 90); N('DCI_Chest', 3.0, 9.4, 0, 180); N('DCI_Chandelier_Iron', 14, 6, 6.2)
for x in (8, 12, 16, 20):
    N('DCI_Bench', x, 4.2, 0, 90); N('DCI_Bench', x, 7.8, 0, 90)
for x in (6, 14, 22): N('DCI_Hall_Pillar_6m', x, 2.6, 0); N('DCI_Hall_Pillar_6m', x, 9.4, 0)
for x in (6, 14, 22): N('DCI_Banner_Hanging', x, 11.6, 2.9, 180)
N('DCI_Gallery_4m', 20, 11.0, 3, 180); N('DCI_Gallery_4m', 16, 11.0, 3, 180); N('DCI_Brazier_Iron', 5.5, 4, 0); N('DCI_Brazier_Iron', 5.5, 8.5, 0)
# kitchens and chambers (cells 8-11)
N('DCI_Hearth_Great', 44, 11.2, 0, 180); N('DCI_Forge', 36 + 11, 10.5, 0, 180) if False else None
N('DCI_Table_Long', 38, 6, 0, 0); N('DCI_Barrel', 49.4, 3, 0); N('DCI_Crates', 49, 6, 0); N('DCI_Shelf_Wall', 38, 11.5, 0, 180)
N('DCI_Bed_Box', 40, 9.6, 3, 180); N('DCI_Chest', 36, 9.8, 3, 180); N('DCI_Bed_Box', 44, 9.6, 6, 180); N('DCI_Rug_Woven', 44, 6, 3); N('DCI_Shelf_Wall', 48, 11.5, 6, 180)
# ================= SOUTH RANGE: GREAT HALL (cells 0-6, 28 m, 9 m high) + chambers =================
S = block((26, 6), 0, 52, 12, (0, 3, 6, 9))
hS = stairs(S, 7, [0, 3, 6])
floors(S, 0, 0, 11, 'f', {hS[3]}); floors(S, 3, 7, 11, 'p', {hS[3]}) if False else None
floors(S, 3, 7, 11, 'p', {hS[3]}); floors(S, 6, 7, 11, 'p', {hS[6]}); floors(S, 9, 7, 11, 'p', {hS[9]})
for x in (6, 10, 14, 18, 22, 26): S('DCI_Truss_Hammerbeam_8m', x, 6, 3.4, 90)
S('DCI_Hearth_Great', 14, 11.2, 0, 180); S('DCI_Throne', 3.2, 6, 0, 270) if False else S('DCI_Throne', 4, 11.2, 0, 180)
S('DCI_Table_Long', 8, 8.3, 0, 0); S('DCI_Table_Long', 8, 4.0, 0, 0); S('DCI_Table_Long', 20, 8.3, 0, 0); S('DCI_Table_Long', 20, 4.0, 0, 0)
for x in (8, 20): S('DCI_Bench', x, 6.2, 0, 0); S('DCI_Bench', x, 2.7, 0, 0); S('DCI_Bench', x, 9.9, 0, 0)
S('DCI_Rug_Woven', 14, 6, 0); S('DCI_Chandelier_Iron', 10, 6, 7.4); S('DCI_Chandelier_Iron', 20, 6, 7.4); S('DCI_Table_Long', 3.4, 6, 0.0, 90)
for x in (8, 12, 18, 22): S('DCI_Banner_Hanging', x, 11.6, 3.4, 180)
S('DCI_Gallery_4m', 24, 11.0, 4.2, 180); S('DCI_Brazier_Iron', 26.5, 3, 0); S('DCI_Brazier_Iron', 2.8, 2.8, 0)
S('DCI_Bed_Box', 40, 9.6, 3, 180); S('DCI_Chest', 44, 9.8, 3, 180); S('DCI_Shelf_Wall', 36, 11.5, 3, 180); S('DCI_Table_Long', 48, 6, 6, 90); S('DCI_Shelf_Wall', 40, 11.5, 6, 180)
S('DCI_Weapon_Rack', 40, 3, 0, 0); S('DCI_Armor_Stand', 44, 3, 0, 0)
# ================= WEST RANGE: THRONE ROOM (cells 0-4, 20 m, full 12 m height) + stair tower =================
Wr = block((6, 28), 90, 32, 12, (0, 3, 6, 9))
hW = stairs(Wr, 5, [0, 3, 6])
floors(Wr, 0, 0, 6, 'f', {hW[3]}); floors(Wr, 3, 5, 6, 'p', {hW[3]}); floors(Wr, 6, 5, 6, 'p', {hW[6]}); floors(Wr, 9, 5, 6, 'p', {hW[9]})
floors(Wr, 0.7, 0, 1, 'p')                                                       # dais
Wr('DCI_Throne', 3.4, 6, 0.7, 90) if False else Wr('DCI_Throne', 2.6, 6, 0.7, 90)
for x in (8, 12, 16): Wr('DCI_Hall_Pillar_6m', x, 2.4, 0); Wr('DCI_Hall_Pillar_6m', x, 9.6, 0)
Wr('DCI_Rug_Woven', 12, 6, 0); Wr('DCI_Rug_Woven', 16, 6, 0); Wr('DCI_Chandelier_Iron', 12, 6, 8.4); Wr('DCI_Chandelier_Iron', 18, 6, 8.4)
for x in (6, 12, 18): Wr('DCI_Banner_Hanging', x, 11.6, 3.6, 180); Wr('DCI_Brazier_Iron', x, 3.0, 0)
Wr('DCI_Weapon_Rack', 20, 10.6, 0, 180); Wr('DCI_Armor_Stand', 22, 10.4, 0, 180); Wr('DCI_Armor_Stand', 22, 2.2, 0, 0)
Wr('DCI_Bed_Box', 24, 9.8, 3, 180); Wr('DCI_Chest', 28, 9.8, 6, 180); Wr('DCI_Shelf_Wall', 26, 11.5, 9, 180); Wr('DCI_Bed_Box', 28, 9.8, 9, 180)
for x in (8, 14): Wr('DCI_Truss_Hammerbeam_8m', x, 6, 6.0, 90) if False else None
# ================= EAST RANGE: gatehouse (entrance through the range) + guard rooms =================
E = block((46, 28), 90, 32, 12, (0, 3, 6, 9), gap=({2, 3, 4}, 6.0))
hE0 = stairs(E, 0, [0, 3, 6]); hE1 = stairs(E, 5, [0, 3, 6])
floors(E, 0, 0, 6, 'f', {hE0[3], hE1[3]})
for z in (3, 6, 9):
    h = {hE0.get(z), hE1.get(z)}
    floors(E, z, 0, 1, 'p', {x for x in h if x and x[0] <= 1}); floors(E, z, 5, 6, 'p', {x for x in h if x and x[0] >= 5}); 
for x in (8, 20): E('DCI_Table_Long', x, 4, 0, 0); E('DCI_Bench', x, 6.2, 0, 0)
E('DCI_Weapon_Rack', 4, 3, 0, 0); E('DCI_Armor_Stand', 26, 3, 0, 0); E('DCI_Brazier_Iron', 14, 3, 0); E('DCI_Bed_Box', 6, 9.6, 3, 180); E('DCI_Bed_Box', 24, 9.6, 3, 180); E('DCI_Bed_Box', 6, 9.6, 6, 180); E('DCI_Shelf_Wall', 26, 11.5, 6, 180)
gx, gy = at(*[(E.L / 2 + 0), 0][:0] or (0, 0, 0, 0, 0))                       # placeholder (gate pieces are placed in the range's own frame below)
E('DC_Gate_Lower', E.L / 2, E.W - 2.0, 0, 180); E('DC_Gate_Upper', E.L / 2, E.W - 2.0, 6.0, 180)
for z_ in (0, 3):
    E('DC_Keep_Wall_4m', E.L / 2 + 6, E.W, z_, 180, (0.25, 1, 1)); E('DC_Keep_Wall_4m', E.L / 2 - 5, E.W, z_, 180, (0.25, 1, 1))
E('DC_Portcullis', E.L / 2, E.W - 3.4, 0, 180); E('DC_Door_Leaf_Gate', E.L / 2, E.W + .4, 0, 180)
# ================= corner towers, taller than the ranges =================
for (tx, ty, a_, kind) in ((1, 1, 45, 0), (51, 1, 135, 1), (51, 55, 225, 0), (1, 55, 315, 1)):
    put('DC_Tower_Door_6m', tx, ty, 0, 0); put('DC_Tower_Window_6m', tx, ty, 4, 0); put('DC_Tower_Mid_6m', tx, ty, 7, 0); put('DC_Tower_Plain_6m', tx, ty, 10, 0); put('DC_Tower_Window_6m', tx, ty, 13, 0)
    o = put('DC_Tower_Roof_6m' if kind == 0 else 'DC_Tower_Top_6m', tx, ty, 16, 0)
# mid-side turrets on the north and south outer walls for a bolder skyline
for (tx, ty) in ((26, 57.5), (26, -1.5)):
    put('DC_Tower_Door_6m', tx, ty, 0, 0); put('DC_Tower_Window_6m', tx, ty, 4, 0); put('DC_Tower_Mid_6m', tx, ty, 7, 0); put('DC_Tower_Plain_6m', tx, ty, 10, 0); put('DC_Tower_Roof_6m', tx, ty, 13, 0)
# ================= courtyard paving, well, stairs, props =================
for x in range(12, 40, 2):
    for y in range(12, 38, 2): put('HB_Street_Cobble_2m' if (x // 2 + y // 2) % 4 else 'HB_Street_Flags_2m', x, y, 0.02)
for (x, y, r) in ((14, 14, 10), (37, 14, 80), (14, 36, 0), (37, 36, 30)): put('HB_Barrel', x, y, 0, r)
for (x, y, r) in ((15.4, 14, 5), (36, 15, -20), (36.5, 35, 60)): put('HB_Crate', x, y, 0, r)
put('HB_Lantern', 26, 24, 0, 0)
for x in range(-1, 53, 2):                                             # sunken light-well in front of the dungeon: cobbled
    for y in range(38, 44, 2): put('HB_Street_Cobble_2m' if (x // 2 + y // 2) % 3 else 'HB_Street_Flags_2m', x, y, -3.28)
# ================= ground: a rocky knoll above a loch with cliffs on all sides; causeway ramp from the east gate =================
PLAT = [(-9, -9), (55, -9), (55, 65), (-9, 65)]
def inside(x, y):
    return -9 <= x <= 55 and -9 <= y <= 65
def rdist(x, y):
    dx = max(-9 - x, 0, x - 55); dy = max(-9 - y, 0, y - 65); return math.hypot(dx, dy) if (dx or dy) else 0.0
RL, SLOPE = 32.0, .25; PIT = math.degrees(math.atan(SLOPE)); gm = (52.0, 28.0); nrm_ = (1.0, 0.0)
ryaw = 180.0 - 90.0                                    # climb direction -x
for k in range(int(RL / 1.94)):
    u = 3.0 + k * 1.94
    for xi in range(-3, 3):
        ctr = (gm[0] + u, gm[1] + (xi * 2 + 1)); x, y = at(ctr[0], ctr[1], ryaw, -1, -1)
        put('HB_Street_Cobble_2m' if (k + xi) % 4 else 'HB_Street_Flags_2m', x, y, -SLOPE * u - .03 + .75, ryaw, 1.0, PIT)
GSIZE, GSUB, GLOC, WATER_Z = 330, 560, (10, 20, 0), -26.0
def smooth(e0, e1, x): t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
def land(x, y):
    n_ = noise.noise(Vector((x * .07, y * .07, 1)))
    d = rdist(x, y)
    if d <= 0: zr = -.05 + n_ * .04
    else:
        dd = d + noise.noise(Vector((x * .09, y * .09, 5))) * 6.0 + noise.noise(Vector((x * .3, y * .3, 9))) * 1.6
        ang = x * .9 + y * .9
        gul = noise.noise(Vector((ang * .35, 0, 7))) * 1.6 + noise.noise(Vector((ang * 1.1, 0, 3))) * .5   # vertical flutes along the face
        dd += gul
        raw = -max(dd, 0.0) * 2.4; t = raw / 3.2
        ledge = (math.floor(t) + smooth(.1, .75, t - math.floor(t))) * 3.2
        zr = max(ledge + noise.noise(Vector((x * .5, y * .5, 2))) * .35 + noise.noise(Vector((x * 1.7, y * 1.7, 4))) * .12, -40.0)
    if -1 <= x <= 53 and 37.6 <= y <= 51: zr = -3.3          # dungeon level: terrain removed under the north range
    u = x - gm[0]; v = y - gm[1]; ramp = -99.0
    if u >= 0 and u <= RL and abs(v) < 20: ramp = -SLOPE * u + .6 - .12 - max(0.0, abs(v) - 7.0) * 2.6
    main = -99.0
    if u > RL - 2: main = -SLOPE * RL + .6 - .12 + max(0.0, u - RL) * .05 + n_ * .8 - smooth(35, 80, abs(v)) * 40
    return max(zr, ramp, main, -40.0)
def POST(g):
    rock = mat('S_Rock', (.17, .155, .14), .95, bump=3.5, scale=.45); g.data.materials.append(rock)
    for p in g.data.polygons: p.material_index = 0 if p.normal.z > .86 else 1
SHOTS = [('hero', (-50, -74, 44), (26, 28, 6), 32, (2000, 1200)),
         ('gate', (118, 28, 12), (50, 28, 7), 30, (2000, 1200)),
         ('cutaway', (26, -30, 62), (26, 46, 2), 34, (2000, 1200)),
         ('cutaway2', (-30, 80, 48), (30, 8, 2), 32, (2000, 1200)),
         ('cutaway3', (88, 20, 46), (8, 32, 3), 32, (2000, 1200)),
         ('dungeon', (26, 27, 13), (26, 43, -2.5), 34, (2000, 1200)),
         ('plan', (26, 27.5, 300), (26, 28, 0), -90, (1500, 1500))]
exec(open(os.path.join(HERE, 'tail.py')).read())
