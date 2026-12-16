"""Orc model-town layout: a list of pieces (name, x, y, z, rot) in Blender metres. Writes layout.json.
Street runs along x = 0 from the tribal gate (y = -76) north to the castle gatehouse (y = 0); the castle courtyard
and keep are behind it (y 0..64). Piece fronts face -y (tribal houses, castle outer side); `rot` turns about z, degrees CCW.
    python town_layout.py layout.json"""
import json, sys, math

L = []


def add(name, x, y, z=0.0, rot=0.0, note=''):
    L.append({'piece': name, 'x': round(x, 3), 'y': round(y, 3), 'z': round(z, 3), 'rot': rot, 'note': note})


C = lambda s: 'SM_OrcC_' + s
T = lambda s: 'SM_OrcT_' + s
CI = lambda s: 'SM_OrcCI_' + s

# ---------------------------------------------------------------- castle: curtain walls (outer side -y local, battlements on the right of travel)
FRONT_BAYS = [8, 12, 22, 26]
variants = ['Wall_Straight_4m', 'Wall_Skull_4m', 'Wall_Arrowslit_4m', 'Wall_Buttress_4m', 'Wall_Hoarded_4m', 'Wall_Straight_4m']
vi = [0]


def wall_bay():
    v = variants[vi[0] % len(variants)]; vi[0] += 1
    return C(v)


YB = 64.0
for s in (-1, 1):                                              # front wall (gate side)
    for a in FRONT_BAYS:
        add(wall_bay(), s * a, 0)
    add(C('Wall_Corner_4x4'), s * 30, 0, 0, 0 if s < 0 else 90)
    # towers flanking the gate
    for kind, z in (('Tower_Base', 0), ('Tower_Mid_Balcony', 6), ('Tower_Top', 12), ('Tower_Roof_Hip', 17.9)):
        add(C(kind), s * 17, 0, z)
    # side walls (outer face looks away from the courtyard)
    rot = 90 if s > 0 else -90
    skip = {16, 20, 24, 32}                                    # stair wall (16..24) and the mid tower (32)
    for y in range(4, 61, 4):
        if y in skip: continue
        add(wall_bay(), s * 30, y, 0, rot)
    add(C('Stair_Wall_12m'), s * 30, 26.0 if s < 0 else 13.8, 0, rot, 'wall-walk stair')
    for kind, z in (('Tower_Base', 0), ('Tower_Mid_Balcony', 6), ('Tower_Top', 12), ('Tower_Roof_Hip', 17.9)):
        add(C(kind), s * 30, 32, z, rot)
    # back corners
    add(C('Wall_Corner_4x4'), s * 30, YB, 0, -90 if s < 0 else 180)
    # back wall with towers
    for a in (8, 12, 22, 26):
        add(wall_bay(), s * a, YB, 0, 180)
    for kind, z in (('Tower_Base', 0), ('Tower_Mid_Balcony', 6), ('Tower_Top', 12), ('Tower_Roof_Hip', 17.9)):
        add(C(kind), s * 17, YB, z, 180)
for x in (-4, 0, 4):
    add(C('Wall_Postern_4m') if x == 0 else wall_bay(), x, YB, 0, 180)

# gatehouse and bridge
add(C('Gatehouse_Base_12x8'), 0, 0); add(C('Gatehouse_Upper_12x8'), 0, 0, 6)
add(C('Gate_Portcullis'), 0, -2.6, 3.4)
add(C('Gate_Door_Leaf'), -2.1, -4.25, 0, -75); add(C('Gate_Door_Leaf'), 2.1, -4.25, 0, 255)
add(C('Drawbridge_4x6'), 0, -4.0, 0)

# keep
KY = 50.0
add(C('Keep_Base_12x12'), 0, KY); add(C('Keep_Mid_12x12'), 0, KY, 6); add(C('Keep_Top_12x12'), 0, KY, 12); add(C('Keep_Roof_Hip_14x14'), 0, KY, 17.85)
add(C('Keep_Steps_6m'), 0, KY - 9.0 + 0.2, 0)

# interior war hall, cut away (open front faces the gate), inside the west courtyard
HX, HY = -17.0, 34.0
for x in (-4, 0, 4):
    for y in (2, 6):
        add(CI('Floor_Flagstone_4x4'), HX + x, HY + y)
for x, k in ((-4, 'Window'), (0, 'Gallery'), (4, 'Window')):
    add(CI('Hall_Wall_6m_' + k), HX + x, HY + 8.45, 0, 180)
add(CI('Hall_Wall_6m_Window'), HX - 6.45, HY + 2, 0, -90); add(CI('Hall_Wall_6m_Plain'), HX - 6.45, HY + 6, 0, -90)
add(CI('Hall_Wall_6m_Window'), HX + 6.45, HY + 2, 0, 90); add(CI('Hall_Wall_6m_Plain'), HX + 6.45, HY + 6, 0, 90)
for x in (-4, 0, 4):
    add(CI('Gallery_4m'), HX + x, HY + 8.0, 3.0, 180)
for x in (-3, 3):
    add(CI('Hall_Pillar_Carved_6m'), HX + x, HY + 5.9)
for x in (-5.9, -2, 2, 5.9):
    add(CI('Truss_Open_8m'), HX + x, HY + 4.0, 6.0)
add(CI('Dais_Throne_4x4'), HX - 4.0, HY + 4.0, 0, 90)
add(CI('Table_War_Map_3m'), HX + 3.3, HY + 2.0)
add(CI('Armory_Rack_Wall_3m'), HX + 6.0, HY + 5.0, 0, 90)

# courtyard: barracks longhouse, well, banners
add(T('Longhouse'), 17.0, 31.0, 0, -90, 'barracks')
add(T('Well'), 0, 22.0)
for s in (-1, 1):
    add(T('Banner_Pole'), s * 6.5, 38.0)
    add(T('Lantern_Post'), s * 4.5, 14.0, 0, 0 if s < 0 else 180)
    add(T('Totem_Post'), s * 12.0, 24.0, 0, 0)

# ---------------------------------------------------------------- tribal town in front of the castle
ROAD_X = 5.0
lots_w = [(-22, 'House_Tall'), (-34, 'House_Small'), (-46, 'Longhouse'), (-58, 'House_Small')]
lots_e = [(-22, 'House_Small'), (-34, 'Longhouse'), (-46, 'House_Tall'), (-58, 'House_Small')]
FRONT = {'House_Small': 8.84, 'House_Tall': 8.59, 'Longhouse': 12.84}
for y, k in lots_w:
    add(T(k), -(ROAD_X + 1.0 + FRONT[k]), y, 0, 90)
for y, k in lots_e:
    add(T(k), ROAD_X + 1.0 + FRONT[k], y, 0, -90)

# rope bridge over the road, between two bridge towers
add(T('Bridge_Tower'), -7.0, -13.0, 0, 0); add(T('Bridge_Tower'), 7.0, -13.0, 0, 180)
add(T('Rope_Bridge_8m'), 0, -13.0, 4.5, 0)

# street furniture
for i, y in enumerate((-18, -29, -40, -51)):
    add(T('Lantern_Post'), -5.6, y, 0, 0); add(T('Lantern_Post'), 5.6, y, 0, 180)
add(T('Well'), 0, -66)
for s in (-1, 1):
    add(T('Market_Stall'), s * 11, -67, 0, 90 if s < 0 else -90)
    add(T('Market_Table'), s * 9, -62, 0, 90)
    add(T('Totem_Post'), s * 4.0, -72)
    add(T('Banner_Pole'), s * 9.0, -71)
    add(T('Watch_Tower'), s * 22.0, -68)
for x in (-16, -12, 12, 16):
    add(T('Fence_4'), x, -73.5)

# tribal palisade and gate
TY = -76.0
add(T('Gatehouse'), 0, TY)
for s in (-1, 1):
    add(T('Wall_Corner'), s * 30, TY, 0, 0 if s < 0 else 90)
    for a in (8, 12, 16, 20, 26):
        add(T('Wall_Straight'), s * a, TY)
    for y in range(-72, -3, 4):
        add(T('Wall_Straight'), s * 30, y, 0, 90 if s > 0 else -90)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'layout.json'
    for e in L:                                                 # Unreal: cm, Y mirrored, yaw mirrored (check one piece after import)
        e['unreal'] = {'x_cm': round(e['x'] * 100, 1), 'y_cm': round(-e['y'] * 100, 1), 'z_cm': round(e['z'] * 100, 1), 'yaw': -e['rot']}
    json.dump({'units': 'metres, Blender axes (x east, y north, z up, rot CCW degrees)', 'pieces': L}, open(out, 'w'), indent=1)
    from collections import Counter
    print(len(L), 'placements,', len(Counter(e['piece'] for e in L)), 'distinct pieces')
