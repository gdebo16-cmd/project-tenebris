"""Dwarf CASTLE model (standalone): walled courtyard, four square corner towers, front + back gate, wall-walks with rampart stairs,
a keep with its front face cut away (three floors, two stairs) and a cut-away great hall. Kit files are not changed.
python castle_model.py <fbx_root> <out_dir> [all|hero|cutaway] [samples]"""
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'common.py')).read())
NAME = 'dwarf_castle_model'
WALK = 6.0
# ---- curtain walls (outside face of the front wall at y = -0.8; towers centred 2.2 in from the wall line)
pat = ['DC_Wall_4m', 'DC_Wall_Slit_4m', 'DC_Wall_4m', 'DC_Wall_Slit_4m', 'DC_Wall_4m', 'DC_Wall_Slit_4m']
for k in range(3):
    put(pat[k], 5 + 4 * k, 0.0, 0, 0); put('DC_Wallwalk_4m', 5 + 4 * k, 0.0, WALK)
put('DC_Wall_Postern_4m', -9, 0.0); put('DC_Wallwalk_4m', -9, 0.0, WALK)
for k in (1, 2): put(pat[k + 2], -9 - 4 * k, 0.0); put('DC_Wallwalk_4m', -9 - 4 * k, 0.0, WALK)
put('DC_Gate_Lower', 0, 2.2); put('DC_Gate_Upper', 0, 2.2, WALK); put('DC_Portcullis', 0, .6); put('DC_Door_Leaf_Gate', 0, -.7)
SX = 22.2
for k in range(6):                                   # east wall (outside +x) running +y; west wall running -y
    n = 'DC_Wall_Slit_4m' if k % 2 else 'DC_Wall_4m'
    put(n, SX, 5.2 + 4 * k, 0, 90); put('DC_Wallwalk_4m', SX, 5.2 + 4 * k, WALK, 90)
    n = 'DC_Wall_4m' if k % 2 else 'DC_Wall_Slit_4m'
    put(n, -SX, 29.2 - 4 * k, 0, -90); put('DC_Wallwalk_4m', -SX, 29.2 - 4 * k, WALK, -90)
BY = 34.4
for k in range(3):                                   # back wall (outside +y) running -x, gate in the middle
    put('DC_Wall_Slit_4m' if k == 1 else 'DC_Wall_4m', 17 - 4 * k, BY, 0, 180); put('DC_Wallwalk_4m', 17 - 4 * k, BY, WALK, 180)
    put('DC_Wall_4m' if k == 1 else 'DC_Wall_Slit_4m', -5 - 4 * k, BY, 0, 180); put('DC_Wallwalk_4m', -5 - 4 * k, BY, WALK, 180)
put('DC_Gate_Lower', 0, 32.2, 0, 180); put('DC_Gate_Upper', 0, 32.2, WALK, 180); put('DC_Portcullis', 0, 33.8, 0, 180); put('DC_Door_Leaf_Gate', 0, 35.0, 0, 180)
# ---- four square towers, doors toward the courtyard
for (tx, ty, rot, kind) in ((20, 2.2, 180, 0), (-20, 2.2, 180, 1), (20, 32.2, 0, 1), (-20, 32.2, 0, 0)):
    put('DC_Tower_Door_6m', tx, ty, 0, rot); put('DC_Tower_Window_6m' if kind == 0 else 'DC_Tower_Mid_6m', tx, ty, 4, rot)
    put('DC_Tower_Plain_6m' if kind == 0 else 'DC_Tower_Mid_6m', tx, ty, 7, rot)
    if kind == 0: put('DC_Tower_Roof_6m', tx, ty, 10, rot)
    else: put('DC_Tower_Top_6m', tx, ty, 10, rot)
# ---- rampart stairs up to the front wall-walk (inside the wall), landing between flights
put('DC_Stair_Rampart_3m', 7.0, 1.55, 0); put('DC_Stair_Landing', 10.6, 1.85, 3 - .0); put('DC_Stair_Rampart_3m', 12.6, 1.55, 3)
put('DC_Stair_Rampart_3m', -7.0, 33.0, 0, 180); put('DC_Stair_Landing', -10.6, 32.7, 3, 180); put('DC_Stair_Rampart_3m', -12.6, 33.0, 3, 180)
# ---- keep: front face open (cut-away) to show three floors and two stairs
ox, oy, cx = 0.0, 12.0, 6.0
for (px, py, r) in ((ox, oy, 0), (ox + 12, oy, 90), (ox + 12, oy + 12, 180), (ox, oy + 12, 270)):
    for z in (0, 3, 6): put('DC_Keep_Corner', px, py, z, r)
for z in (0, 3, 6):
    lv = z // 3
    for (x, y, r, n) in ((ox + 12, oy + 2, 90, 'a'), (ox + 12, oy + 6, 90, 'b'), (ox + 8, oy + 12, 180, 'c'), (ox + 4, oy + 12, 180, 'd'), (ox, oy + 10, 270, 'e'), (ox, oy + 6, 270, 'f')):
        nm = 'DC_Keep_Wall_Slit_4m' if lv == 0 else ('DC_Keep_Wall_Window_4m' if n in 'bdf' else 'DC_Keep_Wall_4m')
        if lv == 0 and n == 'c': nm = 'DC_Keep_Wall_Door_4m'
        put(nm, x, y, z, r)
for x in (ox - .2, ox + 4, ox + 8.2): put('DC_Keep_Roof_4m', x, oy + 6, 9)
put('DC_Keep_Gable_Crowstep', ox + 12, oy + 6, 9, 90); put('DC_Keep_Gable_Crowstep', ox, oy + 6, 9, 270)
# floors: cells A(cx-2,oy+4) B(cx+2,oy+4) C(cx-2,oy+8) D(cx+2,oy+8); the stairwells are left open
A, B, C, D = (cx - 2, oy + 4), (cx + 2, oy + 4), (cx - 2, oy + 8), (cx + 2, oy + 8)
for c in (A, B, C, D): put('DCI_Floor_Flagstone_4x4', c[0], c[1], 0)
for c in (B, C, D): put('DCI_Floor_Plank_4x4', c[0], c[1], 3)
for c in (A, B, C): put('DCI_Floor_Plank_4x4', c[0], c[1], 6)
put('DCI_Stair_Straight_3m', cx - 4, oy + 3.0, 0, 0); put('DCI_Stair_Straight_3m', cx + 4, oy + 9.0, 3, 180)
put('DCI_Rail_4m', cx - 2, oy + 6.0, 3, 0); put('DCI_Rail_4m', cx + 2, oy + 6.0, 6, 0)
put('DCI_Table_Long', cx + 2, oy + 7.5, 0, 90); put('DCI_Bench', cx + 2.9, oy + 7.5, 0, 90); put('DCI_Hearth_Great', cx, oy + 11.2, 0, 180)
put('DCI_Brazier_Iron', cx - 3, oy + 9, 0); put('DCI_Bed_Box', cx + 2, oy + 9.2, 3, 180); put('DCI_Chest', cx - 3, oy + 9.2, 3, 180)
put('DCI_Shelf_Wall', cx - 2, oy + 11.5, 3, 180); put('DCI_Throne', cx + 1, oy + 11.2, 6, 180); put('DCI_Rug_Woven', cx - 2, oy + 8, 6)
put('DCI_Weapon_Rack', cx + 3.6, oy + 5.0, 3, -90); put('DCI_Chandelier_Iron', cx, oy + 6, 8.6)
# ---- cut-away great hall on the west side
HXo, HYo = -12.0, 22.0
def hall(x, y, z, n, r=0): put(n, HXo + x, HYo + y, z, r)
for x in (-4, 0, 4):
    for y in (-2, 2): hall(x, y, 0, 'DCI_Floor_Flagstone_4x4')
for x, n in ((-4, 'DCI_Wall_Window'), (0, 'DCI_Wall_Stone'), (4, 'DCI_Wall_Window')): hall(x, 4.45, 0, n, 180); hall(x, 4.45, 3, 'DCI_Wall_Window', 180)
for y, n in ((-2, 'DCI_Wall_Door'), (2, 'DCI_Wall_Window')): hall(-6.45, y, 0, n, -90); hall(-6.45, y, 3, 'DCI_Wall_Stone', -90)
for y in (-2, 2): hall(6.45, y, 0, 'DCI_Wall_Stone', 90); hall(6.45, y, 3, 'DCI_Wall_Stone', 90)
hall(-6.0, 0, 0, 'DCI_Hearth_Great', -90); hall(0, 4.0, 3, 'DCI_Gallery_4m', 180); hall(4, 4.0, 3, 'DCI_Gallery_4m', 180); hall(-4, 2, 3, 'DCI_Floor_Plank_4x4')
hall(4, -4.6, 0, 'DCI_Stair_Grand_3m', 90) if False else None
for x in (-4, 0, 4): hall(x, 0, 0, 'DCI_Truss_Hammerbeam_8m', 90)
hall(-2, -3.4, 0, 'DCI_Hall_Pillar_6m'); hall(2, -3.4, 0, 'DCI_Hall_Pillar_6m'); hall(0, 0, 5.8, 'DCI_Chandelier_Iron')
hall(0, .2, 0, 'DCI_Rug_Woven'); hall(0, -.2, 0, 'DCI_Table_Long'); hall(0, -1.1, 0, 'DCI_Bench'); hall(0, .7, 0, 'DCI_Bench'); hall(0, 3.55, 0, 'DCI_Throne', 180)
hall(-3.5, 3.95, 2.9, 'DCI_Banner_Hanging', 180); hall(3.5, 3.95, 2.9, 'DCI_Banner_Hanging', 180); hall(0, -.2, .81, 'DCI_Tableware')
# ---- courtyard paving (skips the keep and hall footprints) and props
def under(x, y):
    return (ox - 1 < x < ox + 13 and oy - 1 < y < oy + 13) or (HXo - 7.5 < x < HXo + 7.5 and HYo - 5 < y < HYo + 5.5)
for x in range(-20, 22, 2):
    for y in range(-1, 34, 2):
        if under(x + 1, y + 1) or (abs(x) > 18 and (y < 5 or y > 29)) or (y < 2 and abs(x) > 5): continue
        put('HB_Street_Cobble_2m' if (x // 2 + y // 2) % 3 else 'HB_Street_Flags_2m', x, y, 0.02)
for y in range(-14, 0, 2):
    for x in (-4, -2, 0, 2): put('HB_Street_Cobble_2m', x, y, 0.02)
for (x, y, r) in ((8, 3.5, 20), (-8, 3.0, 0), (-19, 8, 90), (18.5, 14, 0), (18.5, 15.2, 50), (-18, 30, 0)): put('HB_Barrel', x, y, 0, r)
for (x, y, r) in ((9.2, 3.4, 8), (-17.4, 4, -12), (18.3, 18, 15)): put('HB_Crate', x, y, 0, r)
for x in (-3.2, 3.2): put('HB_Lantern', x, -.6, 2.6) if False else None
put('DC_Rune_Plaque_2m', 8, -.85, 3.0)
GSIZE, GLOC, WATER_Z = 420, (0, 40, 0), None
def land(x, y):
    d = math.hypot(x / 70, (y - 17) / 70)
    base = -.06 + noise.noise(Vector((x * .05, y * .05, 0))) * .08
    return base + min(14.0, max(0.0, d - 1.1) ** 1.6 * 14) * (1 + noise.noise(Vector((x * .03, y * .03, 4))) * .3)
for (lx, ly, lz, e) in ((cx, oy + 4, 1.8, 900), (cx, oy + 8, 4.8, 700), (cx, oy + 7, 7.6, 500), (HXo, HYo, 3.5, 1200)):
    L_ = bpy.data.lights.new('fill', 'POINT'); L_.energy = e; L_.color = (1.0, .66, .38); L_.shadow_soft_size = .5
    lo = bpy.data.objects.new('fill', L_); sc.collection.objects.link(lo); lo.location = (lx, ly, lz)
SHOTS = [('hero', (48, -78, 52), (0, 16, 3), 32, (2000, 1200)), ('cutaway', (15, -10, 28), (6, 18, 4.5), 38, (2000, 1200))]
exec(open(os.path.join(HERE, 'tail.py')).read())
