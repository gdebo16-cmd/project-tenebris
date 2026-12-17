"""Preview of the round-2 room sets: python rooms_preview.py <png>"""
import sys
from render import *
import castle_interior as C
import pieces_rooms as RM, pieces_walls as W, pieces_structure as S
bpy.ops.wm.read_factory_settings(use_empty=True)
mats = get_mats()
src = {}
def mk(grp, f):
    P = f(); ob = P.build(mats); bake_shade(ob); ob.hide_render = True; src[P.name] = ob
    print('%-44s %7d faces' % (P.name, len(ob.data.polygons)), flush=True)
    bad, uv = C.check(ob)
    assert not bad and uv, P.name
for g, f in RM.ROOM_PIECES: mk(g, f)
mk('x', S.floor_flagstone)
objs = {k: (0, v) for k, v in src.items()}
def P_(n, x, y, z=0, r=0, pre='SM_CastleI_'):
    o = put(objs, pre + n, x, y, z, r); return o
# a row per set, each on flagstone
for x in (0, 4, 8, 12, 16):
    for y in (0, 4, 8):
        P_('Floor_Flagstone_4x4', x, y)
# dungeon (x=0..4 front row)
P_('Wall_Dungeon_CellDoor_4m', 0, 2.0, 0, 0) if False else None
P_('Wall_Dungeon_CellDoor_4m', 0, 9.9, 0, 180); P_('Wall_Dungeon_BarredSlit_4m', 4, 9.9, 0, 180)
P_('Dungeon_Cot_Stone_Straw', -0.3, 8.9, 0, 0); P_('Stocks_Oak', 3.5, 6.0); P_('Wall_Shackles_Chains', 1.5, 9.5, 0, 180); P_('Bucket_Wood_Hooped', 0.8, 8.0)
P_('Floor_DrainGrate_1m', 2, 6.5, 0.0)
P_('Portcullis_Iron_2m5', 6.0, 5.0, 0)
# chapel
P_('Chapel_Altar_Stone', 10, 9.0, 0, 180); P_('Chapel_Pew_Oak_2m', 9, 5, 0, 0); P_('Chapel_Pew_Oak_2m', 11.3, 5, 0, 0); P_('Chapel_Pew_Oak_2m', 9, 3.6, 0, 0); P_('Chapel_Pew_Oak_2m', 11.3, 3.6, 0, 0)
P_('Chapel_Font_Baptismal', 13, 2.5); P_('Chapel_Pulpit_Stone', 7.6, 7.0); P_('Chapel_Tomb_Effigy', 13.0, 7.0, 0, 90)
P_('Wall_Niche_Saint', 10, 9.9, 0, 180) if False else None
# kitchen / armoury / library
P_('Kitchen_Hearth_Spit_3m', 17, 9.0, 0, 180); P_('Cauldron_Hanging_Iron', 15.2, 8.0); P_('Kitchen_Table_Butcher', 17, 5.0); P_('Sacks_Grain_Pile', 19.2, 8.2)
P_('Kitchen_Hanging_Hams_Rack', 17, 3.0); P_('Kitchen_Shelf_Pots', 20.0, 6.0, 0, 90)
P_('Smithy_Forge_Stone', 15, 1.0, 0, 180); P_('Smithy_Anvil_Stump', 16.6, 1.2); P_('Armour_Stand_Plate', 18.0, 1.0); P_('Armoury_Shield_Rack', 19.8, 1.2)
P_('Library_Bookcase_Wall_4m', 7.5, 0.2, 0, 0); P_('Library_Desk_Scholar', 6.0, 2.5); P_('Library_Globe_Stand', 8.8, 2.0); P_('Library_Scroll_Rack', 9.8, 1.2)
scn = bpy.context.scene
setup(scn, 2200, 1100, 48)
scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.4
light('SUN', (0, 0, 30), 2.2, (1, 0.85, 0.65), rot=(55, 0, 30))
for x, y in ((1.5, 7.5), (10, 6), (16, 6), (8, 2), (17, 2)):
    light('POINT', (x, y, 2.2), 900, (1.0, 0.6, 0.3), size=0.3)
cam((9.5, -14.5, 9.0), (10.0, 5.0, 0.8), 36)
scn.render.filepath = sys.argv[1]
bpy.ops.render.render(write_still=True)
