"""Gehenna CITY kit for TenebrisUE: black-marble gothic townhouses, shopfronts, lanes, chapel, fish-scale roofs, streets, simple interiors, unique stairs.
Run:  python gehenna_city_kit.py <fbx dir> [name filter]        (pip install bpy shapely numpy pillow)
Grid: 1 BU = 1 m. House bay 4 m wide, storey 4 m. Walls run along X, pivot at the middle of the foot, weather side -y, room side +y (same as the castle kit).
Slots: M_Gehenna_{Marble,Trim,Floor,Tile,Metal,Wood,Glass,Glow,Fabric}. Vertex colour Col: R soot, G worn edges, B occlusion, A part random. UCX_ collision per piece."""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glib import *
from gmats import get_mats
import city_gate as CG, city_sky as CS2, city_homey as CH, city_walls as CW, city_roofs as CR, city_street as CS, city_int as CI, city_props as CP
import pieces_tower as T, pieces_props as Pr


def reuse(fn, name):
    def f():
        P = fn()
        P.name = name
        return P
    return f


def piece_list():
    return [
        ('walls', CW.wall_plain), ('walls', CW.wall_portal), ('walls', CW.wall_window_twin), ('walls', CW.wall_window_tall),
        ('walls', CW.wall_shopfront), ('walls', CW.wall_oriel), ('walls', CW.wall_balcony),
        ('walls', reuse(T.parapet, 'SM_GehC_Wall_Parapet_Pierced_4m')),
        ('homey', CH.timber_wall_plain), ('homey', CH.timber_wall_window), ('homey', CH.timber_wall_window_twin), ('homey', CH.cottage_door),
        ('homey', CH.cottage_window), ('homey', CH.awning), ('homey', CH.flower_box_piece), ('homey', CH.shutters), ('homey', CH.porch_canopy),
        ('homey', CH.fence_picket), ('homey', CH.roof_gable_front_timber), ('homey', CH.planter_pot),
        ('sky', CS2.viaduct_span), ('sky', CS2.terrace_arcade), ('sky', CS2.hedge_4m), ('sky', CS2.gothic_wall_tall),
        ('sky', reuse(__import__("pieces_roof").roof_needle, 'SM_GehC_Spire_Needle_4m')), ('sky', reuse(T.pinnacle_small, 'SM_GehC_Pinnacle_Small_3m')),
        ('sky', reuse(T.pinnacle_great, 'SM_GehC_Pinnacle_Great_5m')), ('sky', reuse(T.flying_buttress, 'SM_GehC_Flying_Buttress')),
        ('gate', CG.gate_tower), ('gate', CG.gate_tower_roof),
        ('corners', CW.corner_pier), ('corners', CW.bartizan),
        ('lanes', CW.lane_arch), ('lanes', CW.alley_arch),
        ('chapel', CW.chapel_facade), ('chapel', CW.chapel_bay), ('chapel', CW.chapel_buttress),
        ('roofs', CR.roof_run_4m), ('roofs', CR.roof_run_wide), ('roofs', CR.roof_front_gable), ('roofs', CR.roof_front_gable_stepped),
        ('roofs', CR.roof_hip_turret), ('roofs', CR.roof_hip_square), ('roofs', CR.roof_lean), ('roofs', CR.dormer), ('roofs', CR.chapel_roof),
        ('roofs', CR.chimney_stack), ('roofs', CR.chimney_twin),
        ('street', CS.street_paving), ('street', CS.street_gutter), ('street', CS.street_curb), ('street', CS.street_steps),
        ('street', CS.street_plaza_inlay), ('street', CS.drain_grate),
        ('props', CS.lamp_post), ('props', CS.lamp_wall), ('props', CS.fountain), ('props', CS.well), ('props', CS.bench), ('props', CS.barrel),
        ('props', CS.crates), ('props', CS.market_stall), ('props', CS.bollard),
        ('props', reuse(T.gargoyle_spout, 'SM_GehC_Gargoyle_Spout_Demon')), ('props', reuse(T.gargoyle_perched, 'SM_GehC_Gargoyle_Perched_Demon')),
        ('floors', CI.floor_plank), ('floors', CI.floor_stair_opening), ('floors', CI.ceiling_beams),
        ('walls_int', CI.wall_int_plain), ('walls_int', CI.wall_int_door), ('walls_int', CI.wall_int_arch),
        ('stairs', CI.stairs_dogleg), ('stairs', CI.stairs_spiral_stone), ('stairs', CI.stairs_steep_stone), ('stairs', CI.stairs_curved),
        ('stairs', CI.stairs_ladder), ('stairs', CI.stairs_stoop),
        ('furniture', CP.hearth_cottage), ('furniture', CP.shop_counter), ('furniture', CP.shelf_wall), ('furniture', CP.stool),
        ('furniture', reuse(Pr.table_long, 'SM_GehC_Table_Long_3m')), ('furniture', reuse(Pr.chair, 'SM_GehC_Chair_Tall')),
        ('furniture', reuse(Pr.bed, 'SM_GehC_Bed_Canopy')), ('furniture', reuse(Pr.bookcase, 'SM_GehC_Bookcase_2m')),
        ('furniture', reuse(Pr.altar, 'SM_GehC_Altar_Chapel')),
        ('fittings', reuse(Pr.brazier, 'SM_GehC_Brazier_Hellfire')), ('fittings', reuse(Pr.candelabra, 'SM_GehC_Candelabra_Standing')),
        ('fittings', reuse(Pr.chandelier, 'SM_GehC_Chandelier_Iron')), ('fittings', reuse(Pr.banner, 'SM_GehC_Banner_Wall')),
        ('fittings', reuse(Pr.sconce, 'SM_GehC_Sconce_Wall')),
    ]


def build_all(only=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = get_mats()
    out = {}
    for grp, fn in piece_list():
        try:
            P = fn()
            P.group = grp
            if only and only not in P.name:
                continue
            ob, cols = finish(P, mats)
            out[P.name] = (grp, ob, cols)
            print('%-44s %7d faces  %d collision' % (P.name, len(ob.data.polygons), len(cols)), flush=True)
        except Exception:
            print('FAILED', fn, flush=True)
            traceback.print_exc()
    return out


def export(objs, fbxdir):
    for name, (grp, ob, cols) in objs.items():
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        for c in cols:
            c.select_set(True)
        bpy.context.view_layer.objects.active = ob
        d = os.path.join(fbxdir, grp)
        os.makedirs(d, exist_ok=True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(d, name + '.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z',
                                 mesh_smooth_type='FACE', add_leaf_bones=False, bake_space_transform=False)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    os.makedirs(a[0], exist_ok=True)
    objs = build_all(a[1] if len(a) > 1 else None)
    export(objs, a[0])
    print(len(objs), 'pieces exported')
