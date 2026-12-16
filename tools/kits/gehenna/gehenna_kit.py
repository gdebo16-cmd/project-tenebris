"""Gehenna gothic kit for TenebrisUE: black marble, fish-scale tile, pointed arches, buttresses, spires and matching interiors.
Run:  python gehenna_kit.py <fbx dir> [name filter]        (pip install bpy shapely numpy pillow)
Units 1 BU = 1 m. Bay 4 m, storey 5 m, square towers 6 m. Walls run along X, pivot at the middle of the foot, weather side -y, room side +y.
Material slots: M_Gehenna_{Marble,Trim,Floor,Tile,Metal,Wood,Glass,Glow,Fabric}. Vertex colour Col: R soot, G worn edges, B occlusion, A part random.
UCX_<name>_NN collision shapes are exported inside each FBX."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glib import *
from gmats import get_mats
import pieces_wall as W, pieces_roof as R, pieces_tower as T, pieces_int as I, pieces_props as Pr, pieces_castle as C, pieces_fortress as F


def piece_list():
    return [
        ('walls', W.wall_plain), ('walls', W.wall_door), ('walls', W.wall_window), ('walls', W.wall_window_great), ('walls', W.wall_blind_arcade),
        ('walls', T.parapet), ('walls', T.arch_gate),
        ('buttress', T.buttress_pier), ('buttress', T.pier_corner), ('buttress', T.buttress_pier_tall), ('buttress', T.flying_buttress),
        ('buttress', T.pinnacle_small), ('buttress', T.pinnacle_great),
        ('towers', T.tower_plain), ('towers', T.tower_window), ('towers', T.tower_door), ('towers', T.tower_belfry), ('towers', T.tower_crown),
        ('roofs', lambda: R.roof_gable(False)), ('roofs', lambda: R.roof_gable(True)), ('roofs', R.roof_spire_tower), ('roofs', R.roof_pavilion), ('roofs', R.roof_needle),
        ('roofs_tex', lambda: R.roof_gable(False, tex=True)), ('roofs_tex', lambda: R.roof_gable(True, tex=True)),
        ('roofs_tex', lambda: R.roof_spire_tower(True)), ('roofs_tex', lambda: R.roof_pavilion(True)), ('roofs_tex', lambda: R.roof_needle(True)),
        ('castle', C.wall_walk), ('castle', C.wall_stair), ('castle', C.stair_turret), ('castle', C.stair_turret_upper), ('castle', C.stair_turret_cap),
        ('fortress', F.gable_show), ('fortress', F.chancel_apse), ('fortress', F.cloister_bay),
        ('castle', C.entrance_steps), ('castle', C.terrace), ('castle', C.ramp), ('castle', C.bridge),
        ('details', T.gargoyle_spout), ('details', T.gargoyle_perched),
        ('floors', I.floor_marble), ('floors', I.floor_opening), ('ceilings', I.vault_ceiling),
        ('structure', I.pier_cluster), ('structure', I.column_round), ('structure', I.arcade_bay),
        ('stairs', I.stairs_straight), ('stairs', I.stairs_grand), ('stairs', I.stairs_switchback),
        ('stairs', lambda: I.stairs_spiral(False)), ('stairs', lambda: I.stairs_spiral(True)),
        ('structure', I.balustrade), ('structure', I.balcony),
        ('hearth', Pr.fireplace), ('hearth', Pr.brazier), ('hearth', Pr.sconce),
        ('fittings', Pr.door_leaf), ('fittings', Pr.chandelier), ('fittings', Pr.candelabra), ('fittings', Pr.banner),
        ('furniture', Pr.throne), ('furniture', Pr.table_long), ('furniture', Pr.chair), ('furniture', Pr.bed), ('furniture', Pr.bookcase),
        ('furniture', Pr.altar), ('furniture', Pr.sarcophagus),
    ]


def build_all(only=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = get_mats()
    out = {}
    for grp, fn in piece_list():
        P = fn()
        P.group = grp
        if only and only not in P.name:
            continue
        ob, cols = finish(P, mats)
        out[P.name] = (grp, ob, cols)
        print('%-40s %7d faces  %d collision' % (P.name, len(ob.data.polygons), len(cols)), flush=True)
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
