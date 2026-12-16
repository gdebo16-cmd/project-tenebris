"""Rebuilds the tribal-kit pieces the orc town uses with the smooth tube tusks/horns (tube_sweep.py) and the castle kit's baked vertex
colour, for the showcase only. The tribal kit itself (branch claude/project-thread-3jqhja) is untouched; this imports its scripts.
    python tribal_sculpted.py <tribal kit dir containing tribal_kit.py and orc_kit.py> <out fbx dir> [piece-substring ...]"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
kit = sys.argv[1]
sys.path.insert(0, kit)
import bpy
import tube_sweep
import orc_kit
orc_kit.sweep = tube_sweep.sweep                      # before tribal_kit / hero_house copy the name
import hero_house
hero_house.sweep = tube_sweep.sweep
import tribal_kit
tribal_kit.sweep = tube_sweep.sweep
from castle_lib import use, get_mats_for, bake, tube_sweep as _t
import castle_lib
castle_lib.sweep = tube_sweep.sweep
out = sys.argv[2]
only = sys.argv[3:]
WANT = ('House_Small', 'House_Tall', 'Longhouse', 'Watch_Tower', 'Market_Stall', 'Market_Table', 'Lantern_Post', 'Banner_Pole', 'Totem_Post', 'Well')
bpy.ops.wm.read_factory_settings(use_empty=True)
use('ext')
mats = get_mats_for('ext')
for grp, P in tribal_kit.build_all(mats):
    if not any(w in P.name for w in WANT) or (only and not any(o in P.name for o in only)):
        continue
    ob = P.build(mats)
    bake(ob, 'ext', rays=10, big=len(ob.data.polygons) > 60000)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    d = os.path.join(out, grp); os.makedirs(d, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(d, P.name + '.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z',
                             mesh_smooth_type='FACE', add_leaf_bones=False, bake_space_transform=False)
    print(P.name, len(ob.data.polygons), flush=True)
