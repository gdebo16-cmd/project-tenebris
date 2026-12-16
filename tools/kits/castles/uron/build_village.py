"""Build the Uron village pieces the model-town showcase needs (shaded like the castle pieces) into <out>/pieces_village.blend.
    python build_village.py <out_dir>
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import uron_lib, uron_shade
import uron_pieces as UP

OUT = sys.argv[1]
EXT_MATS = ["MI_Uron_Wall", "MI_Uron_Roof", "MI_Uron_Timber", "MI_Uron_Stone", "MI_Uron_Iron", "MI_Uron_Paint", "MI_Uron_Cloth"]
NEED = ["foundation_stone_400", "wall_log_solid_400", "wall_log_window_400", "wall_log_door_400", "wall_log_hall_door_400",
        "wall_stone_solid_400", "wall_stone_door_400", "prop_awning_striped", "prop_rune_stone", "prop_bear_totem", "prop_drying_rack",
        "prop_shield_rack", "prop_longship_small", "dock_deck_400", "dock_pile_pair", "dock_mooring_post", "floor_plank_400"]
bpy.ops.wm.read_factory_settings(use_empty=True)
uron_lib.MATS = EXT_MATS
for i, n in enumerate(NEED):
    me = UP.PIECES[n]()
    me.name = "SM_Uron_" + n
    uron_shade.shade(me, seed=(300 + i) * 0.37)
    me.use_fake_user = True
    print(n, len(me.polygons), flush=True)
bpy.data.libraries.write(os.path.join(OUT, "pieces_village.blend"), {m for m in bpy.data.meshes if m.use_fake_user}, fake_user=True)
