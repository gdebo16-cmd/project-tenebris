"""Castle model: one castle assembled from the interior kit pieces, shown as a cutaway (front walls and the near tower
walls are left out of the render but listed in the layout file with "cutaway": true, so they can be put back).
  python castle_model.py <out dir> [quick]
Rooms: great hall with dais (6 m), stair hall with the imperial stair behind it, east wing with kitchen / great chamber /
library (3 storeys), chapel behind it, west tower with stacked spiral stairs (4 storeys), dungeon with armoury above."""
import sys, os, json
from render import *
from castle_interior import build_all
OUT = sys.argv[1]; QUICK = 'quick' in sys.argv
os.makedirs(OUT, exist_ok=True)
objs, _ = build_all(report=False)
for _, ob in objs.values():
    ob.hide_render = True
LAYOUT = []


def P(name, x, y, z=0.0, rot=0.0, cut=False):
    LAYOUT.append({'piece': 'SM_CastleI_' + name, 'location_m': [x, y, z], 'rotation_z_deg': rot, 'cutaway': cut,
                   'unreal_loc_cm': [round(x * 100, 1), round(-y * 100, 1), round(z * 100, 1)], 'unreal_yaw': -rot})
    if not cut:
        return put(objs, 'SM_CastleI_' + name, x, y, z, rot)


def wall_run(names, x, y, z, rot, step, axis, cut=False):
    for i, n in enumerate(names):
        P(n, x + (step * i if axis == 'x' else 0), y + (step * i if axis == 'y' else 0), z, rot, cut)


# ================= great hall: x -4..4, y 0..16, 6 m walls, open hammerbeam roof
for x in (-2, 2):
    for y in (2, 6, 10):
        P('Floor_Flagstone_4x4', x, y)
    P('Floor_Marble_Checker_4x4', x, 14)
for i, y in enumerate((2, 6, 10, 14)):
    P('Wall_Hall_Window_Tracery_6m', -4.4, y, 0, -90)
    P('Wall_Hall_GreatDoor_6m' if i == 0 else ('Wall_Hall_Arcade_Clerestory_6m' if i in (1, 2) else 'Wall_Hall_Plain_6m'), 4.4, y, 0, 90)
    P('WallShaft_Triple_6m', -4.0, y - 2, 0, -90); P('WallShaft_Triple_6m', 4.0, y - 2, 0, 90)
P('WallShaft_Triple_6m', -4.0, 16, 0, -90); P('WallShaft_Triple_6m', 4.0, 16, 0, 90)
P('Wall_Hall_Fireplace_6m', -2, 16.4, 0, 180); P('Wall_Hall_GreatDoor_6m', 2, 16.4, 0, 180)
P('Wall_Hall_GreatDoor_6m', -2, -0.4, 0, 0, cut=True); P('Wall_Hall_Window_Tracery_6m', 2, -0.4, 0, 0, cut=True)
for y in (2, 6, 10):
    P('Truss_Hammerbeam_8m', 0, y, 6.0, 90)
P('Ceiling_Vault_Groin_Pointed_4x4', -2, 14, 6.0); P('Ceiling_Vault_Groin_Pointed_4x4', 2, 14, 6.0)
P('Dais_Steps_6m', 0, 12.9, 0); P('Throne_Carved_Oak', 0, 14.9, 0.6, 180)
P('Table_High_Carved_3m6', 0, 13.6, 0.6); P('Table_Setting_Feast', 0, 13.6, 0.69)
P('Chair_Armed_Oak', -1.0, 14.25, 0.6, 180); P('Chair_Armed_Oak', 1.0, 14.25, 0.6, 180)
for x in (-2.0, 2.0):
    for yy in (4.6, 8.6):
        P('Table_High_Carved_3m6', x, yy, 0, 90); P('Table_Setting_Feast', x, yy, 0.83, 90)
        P('Bench_Long_Oak_3m6', x - 0.85, yy, 0, 90); P('Bench_Long_Oak_3m6', x + 0.85, yy, 0, 90)
P('Rug_Long_Woven_1x3', 0, 6.5, 0.01, 90)
P('Brazier_Iron_Standing', -3.1, 12.0); P('Brazier_Iron_Standing', 3.1, 12.0)
for y in (4, 10):
    P('Chandelier_Iron_Ring', 0, y, 5.6)
for y in (3.9, 8.0, 12.0):
    P('Sconce_Torch_Wall', -3.98, y, 0.6, -90)
P('Banner_Heraldic_Long', -3.2, 15.98, 2.6, 180); P('Banner_Heraldic_Long', 0.1, 15.98, 2.8, 180)
P('Shield_Heater_Wall', 3.0, 15.98, 3.6, 180); P('Tapestry_Wall_2x3', 3.98, 14.0, 1.4, 90)

# ================= stair hall behind the hall: x -4..4, y 16.8..24.8, 2 storeys, imperial stair to a gallery
for x in (-2, 2):
    for y in (18.8, 22.8):
        P('Floor_Flagstone_4x4', x, y)
P('Stair_Grand_Imperial_8x7', 0, 19.8, 0)
for z in (0, 3):
    for y in (18.8, 22.8):
        P('Wall_Ashlar_Window_4m' if z == 0 else 'Wall_Ashlar_Arcade_4m', -4.4, y, z, -90)
        P('Wall_Ashlar_Window_4m' if z == 0 else 'Wall_Ashlar_Arcade_4m', 4.4, y, z, 90)
    for x in (-2, 2):
        P('Wall_Ashlar_Plain_4m' if z == 0 else 'Wall_Ashlar_Arch_4m', x, 25.2, z, 180)
P('Banner_Heraldic_Long', -2.0, 24.78, 0.2, 180); P('Banner_Heraldic_Long', 2.0, 24.78, 0.2, 180)
P('Chandelier_Iron_Ring', 0, 21.0, 5.8)
P('Candelabra_Standing_Iron', -3.4, 18.0); P('Candelabra_Standing_Iron', 3.4, 18.0)
for x in (-2, 2):
    P('Ceiling_Beamed_Oak_4x4', x, 18.8, 6.0); P('Ceiling_Beamed_Oak_4x4', x, 22.8, 6.0)

# ================= east wing: x 4.8..12.8, y 0..8; kitchen (z 0), great chamber (z 3), library (z 6)
EX = (6.8, 10.8)
for x in EX:
    for y in (2, 6):
        P('Floor_Flagstone_4x4', x, y)
        P('Floor_Joisted_Oak_4x4', x, y, 3.0); P('Floor_Joisted_Oak_4x4', x, y, 6.0)
        P('Ceiling_Beamed_Oak_4x4', x, y, 9.0)
for z, kind in ((0, 'Ashlar'), (3, 'Panelled'), (6, 'Panelled')):
    for y in (2, 6):
        P('Wall_%s_Window_4m' % kind if y == 2 else 'Wall_%s_Plain_4m' % kind, 13.2, y, z, 90)
    for x in EX:
        P('Wall_%s_Plain_4m' % kind, x, 8.4, z, 180)
        P('Wall_%s_Window_4m' % kind, x, -0.4, z, 0, cut=True)
    if z:
        for y in (2, 6):
            P('Wall_Panelled_Door_4m' if y == 6 else 'Wall_Panelled_Plain_4m', 5.2, y, z, -90)   # inner lining above the hall wall
# kitchen
P('Kitchen_Hearth_Spit_3m', 10.8, 7.95, 0, 180); P('Cauldron_Hanging_Iron', 10.8, 7.0, 0)
P('Kitchen_Table_Butcher', 8.6, 3.6, 0); P('Kitchen_Shelf_Pots', 6.8, 7.95, 0, 180)
P('Kitchen_Hanging_Hams_Rack', 8.6, 5.2, 0.6); P('Sacks_Grain_Pile', 12.2, 1.2, 0, 90); P('Barrel_Oak_Hooped', 12.2, 3.0)
P('Barrel_Oak_Hooped', 11.5, 3.4); P('Stool_Turned', 9.2, 2.7)
# great chamber
P('Bed_FourPoster', 10.6, 6.6, 3.0, 180); P('Chest_IronBound', 10.6, 4.9, 3.0, 180)
P('Rug_Long_Woven_1x3', 8.6, 4.0, 3.01, 90); P('Table_Round_1m4', 7.4, 2.4, 3.0)
P('Chair_Armed_Oak', 6.6, 2.4, 3.0, -90); P('Chair_Armed_Oak', 8.2, 2.4, 3.0, 90)
P('Tapestry_Wall_2x3', 8.0, 8.0, 3.2, 180); P('Candelabra_Standing_Iron', 12.3, 7.4, 3.0)
# library
P('Library_Bookcase_Wall_4m', 6.8, 7.98, 6.0, 180); P('Library_Bookcase_Wall_4m', 10.8, 7.98, 6.0, 180)
P('Library_Desk_Scholar', 9.0, 3.2, 6.0); P('Chair_Armed_Oak', 9.0, 3.9, 6.0, 180)
P('Library_Globe_Stand', 11.6, 2.0, 6.0); P('Library_Scroll_Rack', 12.6, 5.0, 6.0, 90)
P('Lectern_Book', 6.8, 3.0, 6.0); P('Candelabra_Standing_Iron', 7.6, 5.6, 6.0)

# ================= chapel: x 4.8..12.8, y 8.8..16.8, stone with a groin vault
for x in EX:
    for y in (10.8, 14.8):
        P('Floor_Marble_Checker_4x4', x, y)
        P('Ceiling_Vault_Groin_Pointed_4x4', x, y, 3.0)
for y in (10.8, 14.8):
    P('Wall_Ashlar_Window_4m', 13.2, y, 0, 90)
P('Wall_Niche_Saint', 6.8, 17.2, 0, 180); P('Wall_Ashlar_Window_4m', 10.8, 17.2, 0, 180)
P('Chapel_Altar_Stone', 10.8, 16.25, 0, 180); P('Chapel_Pulpit_Stone', 7.6, 14.6, 0)
for y in (10.6, 12.2):
    P('Chapel_Pew_Oak_2m', 8.2, y, 0, 180); P('Chapel_Pew_Oak_2m', 11.1, y, 0, 180)
P('Chapel_Font_Baptismal', 9.7, 9.6, 0); P('Chapel_Tomb_Effigy', 12.0, 14.6, 0, 90)
P('Candelabra_Standing_Iron', 9.4, 16.0); P('Candelabra_Standing_Iron', 12.2, 16.0)

# ================= west tower: centre (-7.9, 2.6), 4 storeys of 3 m, stacked spiral stairs, vault on top
TX, TY, TH = -7.9, 2.6, 2.6
P('Tower_Floor_Flagstone_4m6', TX, TY, 0)
for k, z in enumerate((0, 3, 6, 9)):
    P('Tower_Wall_Door_4m6' if z == 0 else 'Tower_Wall_Plain_4m6', TX, TY + TH, z, 180)
    P('Tower_Wall_Door_4m6' if z in (0, 3) else 'Tower_Wall_Plain_4m6', TX + TH, TY, z, 90)
    P('Tower_Wall_Plain_4m6', TX - TH, TY, z, -90, cut=True); P('Tower_Wall_Plain_4m6', TX, TY - TH, z, 0, cut=True)
    if z < 9:
        P('Stair_Spiral_Newel_3m' if k % 2 == 0 else 'Stair_Spiral_Newel_3m_Left', TX, TY, z)
    if z:
        P('Tower_Floor_StairHole_4m6' if z < 9 else 'Tower_Floor_StairLanding_4m6', TX, TY, z)
P('Tower_Ceiling_Vault_4m6', TX, TY, 12.0)
P('Brazier_Iron_Standing', TX + 1.5, TY - 1.5, 9.0); P('Chest_IronBound', TX + 1.4, TY + 1.7, 9.0, 180)
P('Banner_Heraldic_Long', TX + 0.9, TY + TH - 0.38, 9.2, 180)

# ================= west wing: x -12.8..-4.8, y 5.9..13.9; dungeon (z 0) and armoury (z 3)
WX, WY = (-10.8, -6.8), (7.9, 11.9)
for x in WX:
    for y in WY:
        P('Floor_Flagstone_4x4', x, y); P('Floor_Joisted_Oak_4x4', x, y, 3.0)
        P('Ceiling_Beamed_Oak_4x4', x, y, 6.0)
for y in WY:
    P('Wall_Dungeon_BarredSlit_4m' if y == WY[0] else 'Wall_Dungeon_Rough_4m', -13.2, y, 0, -90)
    P('Wall_Ashlar_ArrowSlit_4m', -13.2, y, 3, -90)
for x in WX:
    P('Wall_Dungeon_CellDoor_4m', x, 14.3, 0, 180); P('Wall_Ashlar_Plain_4m', x, 14.3, 3, 180)
    P('Wall_Dungeon_Rough_4m', x, 5.5, 0, 0, cut=True); P('Wall_Ashlar_Window_4m', x, 5.5, 3, 0, cut=True)
P('Dungeon_Cot_Stone_Straw', -11.8, 13.4, 0, 180); P('Wall_Shackles_Chains', -12.75, 10.0, 0, -90)
P('Stocks_Oak', -8.0, 9.5); P('Bucket_Wood_Hooped', -10.0, 12.9); P('Floor_DrainGrate_1m', -9.0, 11.0)
P('Brazier_Iron_Standing', -6.2, 12.6)
P('Smithy_Forge_Stone', -11.9, 13.2, 3, 180); P('Smithy_Anvil_Stump', -10.2, 11.6, 3)
P('Armour_Stand_Plate', -7.0, 13.2, 3, 180); P('Armour_Stand_Plate', -8.3, 13.2, 3, 180)
P('Armoury_Shield_Rack', -12.75, 8.4, 3, -90); P('WeaponRack_Wall_Swords_Spears', -5.8, 13.85, 3.0, 180)
P('Barrel_Oak_Hooped', -6.0, 7.0, 3)

# ================= render
scn = bpy.context.scene
gm = bpy.data.materials.new('ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.09, 0.1, 0.06, 1)
bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 10, -0.42)); bpy.context.object.data.materials.append(gm)
setup(scn, 900 if QUICK else 2000, 560 if QUICK else 1250, 16 if QUICK else 40)
scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.45
light('SUN', (0, 0, 40), 2.6, (1, 0.85, 0.62), rot=(50, 0, -30))
for p_, e in (((0, 4, 4.6), 2300), ((0, 10, 4.6), 2300), ((0, 21, 4.6), 1800), ((8.8, 4, 2.4), 900), ((8.8, 4, 5.4), 900),
              ((8.8, 4, 8.4), 900), ((8.8, 12.8, 2.4), 900), ((-8.8, 10, 2.2), 700), ((-8.8, 10, 5.2), 800), ((TX, TY, 11.2), 600)):
    light('POINT', p_, e, (1.0, 0.6, 0.3), size=0.4)
shots = [('castle_model_hero', (-22, -24, 21), (0.5, 9, 3.5), 30), ('castle_model_front', (2, -34, 8), (0.5, 9, 5.0), 34)]
for name, eye, tgt, lens in shots:
    for o in [o for o in bpy.data.objects if o.type == 'CAMERA']:
        bpy.data.objects.remove(o)
    cam(eye, tgt, lens)
    scn.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
json.dump({'note': 'Castle model from the castle interior kit. location_m in Blender metres (Z up); unreal_loc_cm uses X=x*100, Y=-y*100, Z=z*100 and yaw = -rotation. cutaway pieces were hidden in the render; place them to close the castle.',
           'pieces': LAYOUT}, open(os.path.join(OUT, 'castle_model_layout.json'), 'w'), indent=1)
print('LAYOUT', len(LAYOUT), 'cut', sum(p['cutaway'] for p in LAYOUT))
