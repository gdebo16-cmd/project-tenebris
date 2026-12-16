"""Gehenna castle model: the complete castle with a three-storey keep cut open on its south-west half, so the
great hall (ground), library (first floor) and bedchamber (second floor) and the spiral stairs between them show.
Uses only the Gehenna castle kit and city kit FBX; neither kit changes.

Run:  python castle_model.py <castle fbx dir> <city fbx dir> <out dir> [hero|cutaway|all|none]"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town as T
from town import put
import bpy


def keep(cx, y0):
    """Keep 16 x 8 m, storeys at z 0 / 5 / 10, roof at 15. Front (y0) faces the courtyard. West half cut away."""
    y1 = y0 + 8
    fronts = {0: {2: 'SM_Geh_Wall_Portal_4m', 6: 'SM_Geh_Wall_Window_4m'},
              5: {2: 'SM_Geh_Wall_Window_Great_4m', 6: 'SM_Geh_Wall_Arcade_Blind_4m'},
              10: {2: 'SM_Geh_Wall_Window_4m', 6: 'SM_Geh_Wall_Window_4m'}}
    for z in (0, 5, 10):
        for x in (2, 6):                                   # front: east half only (cutaway)
            put(fronts[z][x], cx + x, y0, z)
        for x in (-6, -2, 2, 6):
            put('SM_Geh_Wall_Window_Great_4m' if z == 5 else 'SM_Geh_Wall_Window_4m', cx + x, y1, z, 180)
        for y in (2, 6):                                   # west end cut away too: corner opened
            put('SM_Geh_Wall_4m', cx + 8, y0 + y, z, 90)
        for x, yy in ((-8, y1), (8, y0), (8, y1)):
            put('SM_Geh_Pier_Corner_5m', cx + x, yy, z)
    for x, yy in ((-8, y1), (8, y0), (8, y1)):
        put('SM_Geh_Pinnacle_Great_5m', cx + x, yy, 15)
    for x in (4,):
        put('SM_Geh_Buttress_Pier_5m', cx + x, y0, 0); put('SM_Geh_Pinnacle_Small_3m', cx + x, y0 - 1.25, 5.0)
        put('SM_Geh_Gargoyle_Spout_Demon', cx + x, y0, 7.3)
    # roof only over the east half (the west half is cut open)
    put('SM_Geh_Roof_Gable_4m', cx + 2, y0 + 4, 15); put('SM_Geh_Roof_Gable_End_4m', cx + 6, y0 + 4, 15)
    # floors: ground, first, second; stair well at the north-east tile
    stair = (cx + 6, y0 + 6)
    for z in (0, 5, 10):
        for x in (-6, -2, 2, 6):
            for y in (2, 6):
                hole = (cx + x, y0 + y) == stair and z > 0
                put('SM_GehI_Floor_Marble_Opening_4x4' if hole else 'SM_GehI_Floor_Marble_4x4', cx + x, y0 + y, z, 180 if hole else 0)
    for z in (0, 5):
        put('SM_GehI_Stairs_Spiral_Newel_5m', stair[0], stair[1], z)
    # ground floor: great hall with rib vaults on clustered piers
    for x in (-4, 0, 4):
        put('SM_GehI_Pier_Cluster_5m', cx + x, y0 + 4, 0)
    for x in (-6, -2, 2, 6):
        for y in (2, 6):
            if (cx + x, y0 + y) != stair:
                put('SM_GehI_Ceiling_RibVault_4x4', cx + x, y0 + y, 0)
    put('SM_GehI_Throne_Spired_Dais', cx - 6, y0 + 5.6, 0)
    put('SM_GehI_Banner_Wall_Long', cx - 7.6, y0 + 3.0, 0.9, 90); put('SM_GehI_Banner_Wall_Long', cx - 4.5, y1 - 0.45, 0.9, 180)
    put('SM_GehI_Candelabra_Standing_Iron', cx - 7.6, y0 + 1.2); put('SM_GehI_Candelabra_Standing_Iron', cx - 4.3, y0 + 6.8)
    put('SM_GehI_Table_Long_Carved_3m', cx - 1.0, y0 + 2.2, 0)
    for k in (-2.0, -1.0, 0.0):
        put('SM_GehI_Chair_Tall_Carved', cx + k, y0 + 1.4, 0, 0); put('SM_GehI_Chair_Tall_Carved', cx + k, y0 + 3.0, 0, 180)
    put('SM_GehI_Fireplace_Hellmouth_4m', cx - 1.0, y1 - 1.3, 0)
    put('SM_GehI_Chandelier_Iron_Wheel', cx - 2, y0 + 2, 4.6); put('SM_GehI_Chandelier_Iron_Wheel', cx - 6, y0 + 2, 4.6)
    put('SM_GehI_Brazier_Hellfire', cx + 2.4, y0 + 2.2)
    # first floor: library
    for x in (-6, -4, -2):
        put('SM_GehI_Bookcase_Gothic_2m', cx + x, y1 - 0.42, 5, 180)
    put('SM_GehI_Bookcase_Gothic_2m', cx - 7.58, y0 + 5.5, 5, -90)
    put('SM_GehI_Table_Long_Carved_3m', cx - 3.5, y0 + 3.2, 5)
    for k in (-4.5, -2.5):
        put('SM_GehI_Chair_Tall_Carved', cx + k, y0 + 2.4, 5, 0)
    put('SM_GehI_Candelabra_Standing_Iron', cx - 0.8, y0 + 4.5, 5); put('SM_GehI_Candelabra_Standing_Iron', cx - 6.5, y0 + 2.0, 5)
    put('SM_GehI_Sarcophagus_Carved', cx + 2.0, y0 + 2.5, 5)
    # second floor: bedchamber and private chapel
    put('SM_GehI_Bed_Canopy_Gothic', cx - 5.6, y0 + 5.6, 10, 180)
    put('SM_GehI_Brazier_Hellfire', cx - 2.6, y0 + 3.2, 10)
    put('SM_GehI_Altar_Block_Carved', cx + 1.5, y1 - 1.4, 10)
    put('SM_GehI_Candelabra_Standing_Iron', cx - 0.2, y1 - 1.0, 10); put('SM_GehI_Candelabra_Standing_Iron', cx + 3.2, y1 - 1.0, 10)
    put('SM_GehI_Banner_Wall_Long', cx - 7.6, y0 + 3.0, 10.6, 90)
    put('SM_GehI_Chair_Tall_Carved', cx - 3.8, y0 + 6.6, 10, 180)
    # stair turret on the keep's front-east corner, three storeys
    put('SM_Geh_StairTurret_Square_5m', cx + 10.4, y0 - 0.6, 0, 180)
    put('SM_Geh_StairTurret_Square_Upper_5m', cx + 10.4, y0 - 0.6, 5, 180)
    put('SM_Geh_StairTurret_Square_Upper_5m', cx + 10.4, y0 - 0.6, 10, 180)
    put('SM_Geh_StairTurret_Spire_4m', cx + 10.4, y0 - 0.6, 15)


def build(cx=0.0, cy=0.0):
    T.castle(cx, cy, hall=False)
    keep(cx, cy + 4)
    # courtyard: well, braziers by the gate, stores
    put('SM_GehC_Well_Roofed', cx + 8, cy - 6, 0)
    for x in (-3.5, 3.5):
        put('SM_GehI_Brazier_Hellfire', cx + x, cy - 13.4, 0)
    put('SM_GehC_Barrel_Iron_Bound', cx - 9.5, cy - 9.0); put('SM_GehC_Crates_Stack', cx - 10.5, cy - 6.0, 0, 80)
    # paved road out of the gate
    for y in range(-24, -15, 4):
        put('SM_GehC_Street_Paving_4x4', cx - 2, cy + y, 0); put('SM_GehC_Street_Paving_4x4', cx + 2, cy + y, 0)


def shoot(out, which):
    scn = bpy.context.scene
    q = os.environ.get('QUICK')
    T.setup(scn, 1200 if q else 2400, 750 if q else 1500, 12 if q else 40)
    T.world_dusk(scn)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.08
    T.ground(-0.02, (0.03, 0.028, 0.03), size=600)
    T.light('SUN', (0, 0, 60), 2.4, (1.0, 0.95, 0.9), rot=(58, 0, -40), size=0.03)
    for z in (0, 5, 10):                                     # warm room light on each floor of the keep
        T.light('AREA', (-3.0, 8.0, z + 3.9), 900, (1.0, 0.55, 0.25), size=6.0)
    T.light('SUN', (0, 0, 60), 0.5, (0.5, 0.58, 0.9), rot=(65, 0, 20), size=0.2)
    if which in ('hero', 'all'):
        T.cam((-8, -66, 40), (-3, 8, 6), 34)
        scn.render.filepath = os.path.join(out, 'gehenna_castle_model.png'); bpy.ops.render.render(write_still=True)
    if which in ('cutaway', 'all'):
        T.cam((-19, -5, 13), (-3, 7.5, 6.5), 24)
        scn.render.filepath = os.path.join(out, 'gehenna_castle_cutaway.png'); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    out = a[2]; os.makedirs(out, exist_ok=True)
    T.TOWN = T.load(a[0], a[1])
    build()
    json.dump({'name': 'Gehenna castle model', 'units': 'Blender metres; ue_* in Unreal cm/yaw', 'pieces': T.LAYOUT},
              open(os.path.join(out, 'gehenna_castle_layout.json'), 'w'), indent=1)
    print('placed', len(T.LAYOUT), 'pieces')
    if len(a) > 3 and a[3] != 'none':
        shoot(out, a[3])
