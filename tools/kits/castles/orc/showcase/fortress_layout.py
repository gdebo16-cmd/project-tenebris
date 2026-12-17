"""Orc CASTLE: one massive joined building round an enclosed courtyard (not buildings inside a wall), from the castle kit.
Reference: the quadrangular castles of Edward I and the later Bodiam / Caerphilly type (all four ranges joined, corner towers, gatehouse
range, great hall on one side, chapel and lord's apartments on the others, a keep-tower where two ranges meet, cellars below), with Gjirokaster's
stone mass and Krak des Chevaliers' battered footings as the orc flavour.
Plan (metres, gate range on the south, y up the page):
    y=0    gatehouse range (guard rooms + 3-storey stair block, barracks)        x -31.5..31.5
    y=14..42 courtyard 35 x 28 (cobbled; keep steps; cellar/dungeon pit; chapel + throne-room doors)
    west range  x -31.5..-17.5  THRONE ROOM (dais, pillars, trusses)
    east range  x  17.5..31.5   CHAPEL / SHRINE (altar dais, pillars, windows) + upper chamber stair
    north range y  42..56       GREAT HALL (24 m, trusses, gallery, grand stair) joined to the KEEP in the north-east corner (4 storeys)
    cellar      x 5..15, y 28..40  DUNGEON pit below the courtyard (cells, bars, stair down)
Pieces tagged cut_roof / cut_wall are hidden in the cutaway shots (roofs and court facades over the interiors).
    python fortress_layout.py castle_layout.json"""
import json, sys

L = []


def add(name, x, y, z=0.0, rot=0.0, note='', sc=None):
    e = {'piece': name, 'x': round(x, 3), 'y': round(y, 3), 'z': round(z, 3), 'rot': rot, 'note': note}
    if sc: e['scale'] = sc
    L.append(e)


C = lambda s: 'SM_OrcC_' + s
CI = lambda s: 'SM_OrcCI_' + s
RF = lambda s: 'SM_OrcC_Roof_' + s
XW = 31.5                                            # shell centre-line half width (tower centres)
YN = 56.0
vs = ['Wall_Straight_4m', 'Wall_Skull_4m', 'Wall_Arrowslit_4m', 'Wall_Buttress_4m', 'Wall_Straight_4m', 'Wall_Hoarded_4m']
vi = [0]


def bay():
    v = vs[vi[0] % len(vs)]; vi[0] += 1
    return C(v)


def tower(x, y, rot, segs=3, roof=True, note=''):
    add(C('Tower_Base'), x, y, 0, rot, note)
    for i in range(1, segs - 1):
        add(C('Tower_Mid_Balcony' if i == 1 else 'Tower_Mid'), x, y, 6 * i, rot, note)
    add(C('Tower_Top'), x, y, 6 * (segs - 1), rot, note)
    if roof:
        add(C('Tower_Roof_Hip'), x, y, 6 * (segs - 1) + 5.9, rot, note + ' roof')


# ------------------------------------------------------------------ outer shell: corner towers, curtain-height walls (the ranges' outer faces)
tower(-XW, 0, 0); tower(XW, 0, 0); tower(-XW, YN, 180); tower(XW, YN, 180)
tower(-XW, 28, -90, 2); tower(XW, 28, 90, 2)                                     # mid towers on the long sides
tower(-16, YN, 180, 2); tower(4, YN, 180, 2)
for s in (-1, 1):                                                                # south range outer wall either side of the gatehouse
    for a in (8, 12, 16, 20, 24, 28):
        add(bay(), s * a, 0)
add(C('Gatehouse_Base_12x8'), 0, 0); add(C('Gatehouse_Upper_12x8'), 0, 0, 6)
add(C('Gate_Portcullis'), 0, -2.6, 3.4)
add(C('Gate_Door_Leaf'), -2.1, -4.25, 0, -75); add(C('Gate_Door_Leaf'), 2.1, -4.25, 0, 255)
add(C('Drawbridge_4x6'), 0, -4.0, 0)
for s in (-1, 1):                                                                # east / west outer walls
    rot = 90 if s > 0 else -90
    for y in range(4, 53, 4):
        if y == 28: continue
        add(bay(), s * XW, y, 0, rot)
for x in range(-28, 29, 4):                                                      # north outer wall
    if x in (-16, 4): continue
    add(C('Wall_Postern_4m') if x == -28 + 56 else bay(), x, YN, 0, 180)

# ------------------------------------------------------------------ courtyard facades (inner faces of the four ranges)
CX, CY0, CY1 = 17.5, 14.0, 42.0
for x in range(-16, 17, 4):                                                      # south range, facing north into the court
    add(bay(), x, CY0, 0, 180, 'facade south')
for x in range(-16, 5, 4):                                                       # north range facade (hall), facing south
    add(bay(), x, CY1, 0, 0, 'cut_wall facade north')
for y in range(18, 41, 4):                                                       # west range facade (throne room), facing east
    add(bay(), -CX, y, 0, 90, 'cut_wall facade west')
for y in range(18, 38, 4):                                                       # east range facade (chapel), facing west
    add(bay(), CX, y, 0, -90, 'cut_wall facade east')

# ------------------------------------------------------------------ keep in the north-east corner (joined to the north and east ranges)
KX, KY = 23.5, 48.0
add(C('Keep_Base_12x12'), KX, KY); add(C('Keep_Mid_12x12'), KX, KY, 6); add(C('Keep_Mid_12x12'), KX, KY, 12)
add(C('Keep_Top_12x12'), KX, KY, 18); add(C('Keep_Roof_Hip_14x14'), KX, KY, 23.85)
add(C('Keep_Steps_6m'), KX - 4, KY - 9.0 + 0.2, 0, 0)
add(C('Keep_Corner_Turret_3m'), KX - 6.9, KY - 6.9, 21.0)
add(C('Keep_Corner_Turret_3m'), KX + 6.9, KY - 6.9, 21.0)

# ------------------------------------------------------------------ roofs (gable roof pieces tiled along each range; hidden in the cutaway)
def roofs_ns(x, y0, y1, w):                                                       # ridge along y
    n = max(1, round((y1 - y0) / 13.0)); ln = (y1 - y0) / n
    for i in range(n):
        add(RF('Gable_10x13'), x, y0 + ln * (i + 0.5), 8.0, 0, 'cut_roof', [round(w / 10.8, 3), round(ln / 13.0, 3), round(w / 10.8, 3)])


def roofs_ew(y, x0, x1, w):                                                       # ridge along x (piece turned 90)
    n = max(1, round((x1 - x0) / 13.0)); ln = (x1 - x0) / n
    for i in range(n):
        add(RF('Gable_10x13'), x0 + ln * (i + 0.5), y, 8.0, 90, 'cut_roof', [round(w / 10.8, 3), round(ln / 13.0, 3), round(w / 10.8, 3)])


roofs_ns(-24.6, 15.5, 41.5, 12.2)                                                 # west range
roofs_ns(24.6, 15.5, 40.5, 12.2)                                                  # east range
roofs_ew(48.2, -29.5, 17.0, 12.2)                                                 # north range (great hall)
for x0, x1 in ((-29.5, -7.0), (7.0, 29.5)):                                       # south range either side of the gatehouse
    roofs_ew(7.2, x0, x1, 12.2)

# ------------------------------------------------------------------ interiors
def floors(xs, ys, z=0.0, kind='Flagstone'):
    for x in xs:
        for y in ys:
            add(CI('Floor_%s_4x4' % kind), x, y, z)


def wall_run(kind, pts, rot, z=0.0):
    for (x, y) in pts:
        add(CI(kind), x, y, z, rot)

# --- GREAT HALL: north range, x -29.5..-5.5, y 43..55 (6 m walls, gallery at 3 m, trusses at 6 m)
hxs = [-27.5 + 4 * i for i in range(6)]
floors(hxs, (45, 49, 53))
wall_run('Hall_Wall_6m_Plain', [(-5.4, 45), (-5.4, 49), (-5.4, 53)], 90)                  # east end (joins the keep range)
for i, x in enumerate(hxs):
    add(CI('Hall_Wall_6m_Gallery' if i % 2 else 'Hall_Wall_6m_Window'), x, 54.4, 0, 180)  # back wall inside the shell
    add(CI('Gallery_4m'), x, 53.4, 3.0, 180)
for x in (-24, -16, -8):
    for y in (46.0, 52.0):
        add(CI('Hall_Pillar_Carved_6m'), x, y)
for x in (-27, -23, -19, -15, -11, -7):
    add(CI('Truss_Open_12m'), x, 49.0, 6.0)
add(CI('Dais_Throne_4x4'), -28.0, 49.0, 0, -90, 'lord table dais')
for x in (-20, -12):
    add(CI('Table_War_Map_3m'), x, 49.0, 0, 90)
add(CI('Stair_Grand_Y_8x6_3m'), -9.0, 46.5, 0, 0, 'grand stair to the gallery')
for x in (-25, -17):
    add(CI('Banner_Hall_Long'), x, 54.2, 1.8, 180)

# --- THRONE ROOM: west range, x -30..-19, y 16..40
txs = (-28, -24, -20)
tys = [18 + 4 * i for i in range(6)]
floors(txs, tys)
for i, y in enumerate(tys):
    add(CI('Hall_Wall_6m_Window' if i % 2 == 0 else 'Hall_Wall_6m_Plain'), -30.4, y, 0, -90)       # outer wall inside the shell
wall_run('Hall_Wall_6m_Plain', [(-26, 15.4), (-22, 15.4)], 0)                              # south end wall
add(CI('Wall_Stone_Door'), -24, 15.4, 0, 0)
for y in (22, 30, 38):
    for x in (-27.0, -21.0):
        add(CI('Hall_Pillar_Carved_6m'), x, y)
add(CI('Dais_Throne_4x4'), -26, 38.5, 0, 180, 'THRONE')
add(CI('Dais_Throne_4x4'), -22, 38.5, 0, 180, 'dais')
for y in (20, 28, 36):
    add(CI('Truss_Open_8m'), -24.5, y, 6.0, 90)
for y in (24, 32):
    add(CI('Banner_Hall_Long'), -30.0, y, 1.8, -90)
add(CI('Armory_Rack_Wall_3m'), -29.8, 36, 0, 90)

# --- CHAPEL: east range, x 19..30, y 16..38 (altar dais at the north end, windows, pillars)
cxs = (20, 24, 28)
cys = [18 + 4 * i for i in range(5)]
floors(cxs, cys)
for i, y in enumerate(cys):
    add(CI('Hall_Wall_6m_Window'), 30.4, y, 0, 90)
for y in (22, 30):
    for x in (21.0, 27.0):
        add(CI('Hall_Pillar_Carved_6m'), x, y)
add(CI('Dais_Throne_4x4'), 24, 36.5, 0, 180, 'altar dais')
for y in (20, 26, 32):
    add(CI('Truss_Open_8m'), 24.0, y, 6.0, 90)
add(CI('Wall_Stone_Door'), 20, 15.4, 0, 0)
add(CI('Stair_Stone_Wide_3m'), 28.0, 38.0, 0, 90, 'stair to the upper chamber')
floors((28,), (34, 38), z=3.0, kind='Plank')

# --- GATE RANGE: guard rooms and a 3-storey stair block (west of the gate), barracks (east)
EX0, EY0 = -29.0, 3.0
cx = (EX0 + 2, EX0 + 6); cy = (EY0 + 2, EY0 + 6)
for lvl in range(3):
    z = 3.0 * lvl
    for x in cx:
        for y in cy:
            if lvl == 0: add(CI('Floor_Flagstone_4x4'), x, y, z)
            elif (lvl, x, y) not in ((1, cx[0], cy[0]), (2, cx[1], cy[0])): add(CI('Floor_Plank_4x4'), x, y, z)
    for x in cx:
        add(CI('Wall_Stone_Plain'), x, EY0 + 8, z, 180)
    for y in cy:
        add(CI('Wall_Stone_Window_Barred' if lvl == 2 else 'Wall_Stone_Plain'), EX0 + 8, y, z, 90)
add(CI('Stair_Switchback_4x4_3m'), cx[0], cy[0], 0.0, 0, 'level 0 to 1')
add(CI('Stair_Spiral_Newel_4x4_3m'), cx[1], cy[0], 3.0, 0, 'level 1 to 2')
for x in (10, 14, 18):
    for y in (3, 7, 11):
        add(CI('Floor_Plank_4x4'), x + 6, y)
for x in (16, 20, 24):
    add(CI('Wall_Stone_Plain'), x + 2, 12.4, 0, 180)

# --- DUNGEON: cellar pit in the courtyard (floor at z -3.2), cells, bars, stair down
DZ = -3.2
for x in (7, 11, 15):
    for y in (30, 34, 38):
        add(CI('Floor_Flagstone_4x4'), x, y, DZ)
for x in (7, 11, 15):
    add(CI('Wall_Stone_Plain'), x, 41.0, DZ, 180)
    add(CI('Cell_Bars_4m'), x, 32.0, DZ, 0)
for y in (30, 34, 38):
    add(CI('Wall_Stone_Plain'), 5.0, y, DZ, -90)
add(CI('Wall_Stone_Arrowslit'), 17.0, 38, DZ, 90)
add(CI('Stair_Stone_Wide_3m'), 17.0, 31.0, DZ, 90, 'stair down to the dungeon')

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'castle_layout.json'
    for e in L:
        e['unreal'] = {'x_cm': round(e['x'] * 100, 1), 'y_cm': round(-e['y'] * 100, 1), 'z_cm': round(e['z'] * 100, 1), 'yaw': -e['rot']}
    json.dump({'units': 'metres, Blender axes (x east, y north, z up, rot CCW degrees); notes cut_roof / cut_wall = hidden in the cutaway shots', 'pieces': L}, open(out, 'w'), indent=1)
    from collections import Counter
    print(len(L), 'placements,', len(Counter(e['piece'] for e in L)), 'distinct pieces')
