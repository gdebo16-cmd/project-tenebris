"""Orc castle model: ONE complete castle assembled from the castle kit, with a cutaway showing the interior levels and stairs.
Writes castle_layout.json: one entry per placed piece (piece, x, y, z, rot) in Blender metres, rot = degrees CCW about z.
Castle outer side faces -y at the gate (y = 0); courtyard y 0..48; keep at the back.
    python castle_layout.py castle_layout.json"""
import json, sys

L = []


def add(name, x, y, z=0.0, rot=0.0, note=''):
    L.append({'piece': name, 'x': round(x, 3), 'y': round(y, 3), 'z': round(z, 3), 'rot': rot, 'note': note})


C = lambda s: 'SM_OrcC_' + s
CI = lambda s: 'SM_OrcCI_' + s

W, YB = 24.0, 48.0                                  # side walls at x = +-W, back wall at y = YB
vs = ['Wall_Straight_4m', 'Wall_Skull_4m', 'Wall_Arrowslit_4m', 'Wall_Buttress_4m', 'Wall_Hoarded_4m', 'Wall_Straight_4m']
vi = [0]


def bay():
    v = vs[vi[0] % len(vs)]; vi[0] += 1
    return C(v)


def tower(x, y, rot, segs=3, roof=True):
    z = 0
    add(C('Tower_Base_Door' if False else 'Tower_Base'), x, y, 0, rot)
    for i in range(1, segs - 1):
        add(C('Tower_Mid_Balcony' if i == 1 else 'Tower_Mid'), x, y, 6 * i, rot)
    add(C('Tower_Top'), x, y, 6 * (segs - 1), rot)
    if roof:
        add(C('Tower_Roof_Hip'), x, y, 6 * (segs - 1) + 5.9, rot)


# corner towers (balconies face outward)
tower(-W, 0, 0); tower(W, 0, 0)
tower(-W, YB, 180); tower(W, YB, 180)

# front wall and gatehouse
for s in (-1, 1):
    for a in (8, 12, 16, 20):
        add(bay(), s * a, 0)
add(C('Gatehouse_Base_12x8'), 0, 0); add(C('Gatehouse_Upper_12x8'), 0, 0, 6)
add(C('Gate_Portcullis'), 0, -2.6, 3.4)
add(C('Gate_Door_Leaf'), -2.1, -4.25, 0, -75); add(C('Gate_Door_Leaf'), 2.1, -4.25, 0, 255)
add(C('Drawbridge_4x6'), 0, -4.0, 0)

# side walls (outer face away from the courtyard); wall-walk stairs inside
for s in (-1, 1):
    rot = 90 if s > 0 else -90
    for y in range(4, 45, 4):
        if y in (16, 20, 24): continue
        add(bay(), s * W, y, 0, rot)
    add(C('Stair_Wall_12m'), s * W, 26.0 if s < 0 else 13.8, 0, rot, 'wall-walk stair')
# back wall
for x in (-20, -16, -12, 12, 16, 20):
    add(bay(), x, YB, 0, 180)
for x in (-8, -4, 4, 8):
    add(bay(), x, YB, 0, 180)
add(C('Wall_Postern_4m'), 0, YB, 0, 180)

# the keep: base, two mids, top, hip roof, steps
KY = 35.0
add(C('Keep_Base_12x12'), 0, KY); add(C('Keep_Mid_12x12'), 0, KY, 6); add(C('Keep_Mid_12x12'), 0, KY, 12)
add(C('Keep_Top_12x12'), 0, KY, 18); add(C('Keep_Roof_Hip_14x14'), 0, KY, 23.85)
add(C('Keep_Steps_6m'), 0, KY - 9.0 + 0.2, 0)

# ---------------------------------------------------------------- cutaway 1: the war hall (6 m, gallery at 3 m) in the west courtyard
HX, HY = -15.0, 14.0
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

# ---------------------------------------------------------------- cutaway 2: three-storey stair block in the east courtyard
EX0, EY0 = 12.0, 10.0                                # south-west corner of the 8 x 8 block
cx = (EX0 + 2, EX0 + 6); cy = (EY0 + 2, EY0 + 6)
for lvl in range(3):
    z = 3.0 * lvl
    for x in cx:
        for y in cy:
            if lvl == 0:
                add(CI('Floor_Flagstone_4x4'), x, y, z)
            elif (lvl, x, y) not in ((1, cx[0], cy[0]), (2, cx[1], cy[0])):          # stairwell openings
                add(CI('Floor_Plank_4x4'), x, y, z)
    for x in cx:
        add(CI('Wall_Stone_Arrowslit') if lvl == 1 else CI('Wall_Stone_Plain'), x, EY0 + 8, z, 180)
    for y in cy:
        add(CI('Wall_Stone_Window_Barred') if lvl == 2 else CI('Wall_Stone_Plain'), EX0, y, z, -90)
        add(CI('Wall_Stone_Arrowslit') if lvl == 0 else CI('Wall_Stone_Plain'), EX0 + 8, y, z, 90)
add(CI('Stair_Switchback_4x4_3m'), cx[0], cy[0], 0.0, 0, 'level 0 to 1')
add(CI('Stair_Spiral_Newel_4x4_3m'), cx[1], cy[0], 3.0, 0, 'level 1 to 2')

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'castle_layout.json'
    for e in L:
        e['unreal'] = {'x_cm': round(e['x'] * 100, 1), 'y_cm': round(-e['y'] * 100, 1), 'z_cm': round(e['z'] * 100, 1), 'yaw': -e['rot']}
    json.dump({'units': 'metres, Blender axes (x east, y north, z up, rot CCW degrees)', 'pieces': L}, open(out, 'w'), indent=1)
    from collections import Counter
    print(len(L), 'placements,', len(Counter(e['piece'] for e in L)), 'distinct pieces')
