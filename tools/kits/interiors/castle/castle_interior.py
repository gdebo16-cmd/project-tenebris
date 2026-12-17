"""Castle interior kit for TenebrisUE (human castle: great hall, throne room, keep levels, tower rooms, stairs, galleries).
Run:  python castle_interior.py <fbx dir> [only]          (needs `pip install bpy`, no other kit)
Units: 1 BU = 1 m. Cell 4 m, storey 3 m (square castle towers stack every 3 m, 300 uu). Walls run along X, ROOM side +y, pivot at the
middle of the foot; floor tops at z = 0; ceilings and trusses have their origin on the springing line (place at the top of the wall).
Slots: M_CastleInt_{Wall,Floor,Timber,Stone,Metal,Fabric,Fur,Pottery,Glow,Foliage,Straw,Trim}. Vertex colour `Col`: R soot, G worn edges, B AO+cavity, A random.
Collision: UCX_<piece>_NN convex hulls ride along in each FBX.
"""
import sys, os
from bake import *
import pieces_walls as W
import pieces_structure as S
import pieces_stairs as A
import pieces_levels as G
import pieces_props as R
import pieces_rooms as RM


def piece_list():
    return [
        ('walls', W.wall_plain), ('walls', W.wall_door), ('walls', W.wall_window), ('walls', W.wall_arrow_slit), ('walls', W.wall_arch), ('walls', W.wall_arcade),
        ('walls', S.panelled_plain), ('walls', S.panelled_door), ('walls', S.panelled_window),
        ('hall', S.hall_plain), ('hall', S.hall_window), ('hall', S.hall_door), ('hall', S.hall_arcade_6m), ('hall', S.hearth_wall),
        ('columns', S.column_round), ('columns', S.column_clustered), ('columns', S.pilaster_shafts), ('columns', S.free_arch),
        ('floors', S.floor_flagstone), ('floors', S.floor_checker), ('floors', S.floor_joisted),
        ('floors', lambda: S.floor_joisted('SM_CastleI_Floor_Joisted_StairWell_Straight_4x4', hole=(-1.45, 1.45, -1.95, 1.95), seed=8)),
        ('ceilings', S.vault_groin), ('ceilings', S.vault_barrel), ('ceilings', S.vault_low), ('ceilings', S.ceiling_beamed),
        ('ceilings', S.truss_hammerbeam), ('ceilings', S.truss_collar),
        ('stairs', A.stair_straight), ('stairs', A.stair_straight_timber), ('stairs', A.stair_quarter_turn), ('stairs', A.stair_spiral),
        ('stairs', lambda: A.stair_spiral('SM_CastleI_Stair_Spiral_Newel_3m_Left', ccw=True)), ('stairs', A.stair_grand), ('stairs', A.stair_dais),
        ('galleries', G.balcony_stone), ('galleries', G.balcony_corner), ('galleries', G.gallery_timber), ('galleries', G.balustrade_4m), ('galleries', G.balustrade_timber),
        ('tower', G.tower_floor), ('tower', lambda: G.tower_floor('full', 'SM_CastleI_Tower_Floor_StairHole_4m6', 13)),
        ('tower', lambda: G.tower_floor('landing', 'SM_CastleI_Tower_Floor_StairLanding_4m6', 14)), ('tower', G.tower_vault), ('tower', G.tower_landing_door), ('tower', G.tower_wall_plain),
        ('furniture', R.throne), ('furniture', R.chair_lord), ('furniture', R.stool), ('furniture', R.table_high), ('furniture', R.bench_long), ('furniture', R.table_round),
        ('furniture', R.bed_fourposter), ('furniture', R.chest), ('furniture', R.bookshelf), ('furniture', R.lectern), ('furniture', R.barrel), ('furniture', R.table_setting),
        ('lights', R.chandelier), ('lights', R.candelabra), ('lights', R.sconce), ('lights', R.brazier),
        *RM.ROOM_PIECES,
        ('hangings', R.tapestry), ('hangings', R.banner), ('hangings', R.shield_wall), ('hangings', R.rug_long), ('hangings', R.weapon_rack),
    ]


SOOT = {'SM_CastleI_Wall_Hall_Fireplace_6m': (0, 0.8, 2.8), 'SM_CastleI_Brazier_Iron_Standing': (0, 0, 1.2)}


def hull_object(name, pts):
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def check(ob):
    """Report islands whose faces point inward (negative volume) and whether the mesh has UVs."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    seen, bad, vol_total = set(), 0, 0.0
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack, island = [f0], []
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            island.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        vol = 0.0
        for f in island:
            vs = [l.vert.co for l in f.loops]
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
        closed = not any(e.is_boundary for f in island for e in f.edges)
        if closed and vol < -1e-6:
            bad += 1
        vol_total += vol
    has_uv = len(me.uv_layers) > 0 and all(any(abs(l.uv[0]) + abs(l.uv[1]) > 0 for l in me.uv_layers[0].data[:50]) for _ in (0,))
    bm.free()
    return bad, has_uv


def build_all(only=None, report=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = get_mats()
    objs, hulls = {}, {}
    for grp, fn in piece_list():
        P = fn()
        if only and only not in P.name:
            continue
        ob = P.build(mats)
        bad, uvok = check(ob)
        if bad:                                                      # an inside-out island: flip it outside before it can leave this script
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(ob.data)
            bm.free()
            bad, _ = check(ob)
        bake_shade(ob, soot_at=SOOT.get(P.name))
        objs[P.name] = (grp, ob)
        hulls[P.name] = P.hulls
        if report:
            print('%-46s %7d faces  inside-out islands: %d  uv: %s  hulls: %d' % (P.name, len(ob.data.polygons), bad, uvok, len(P.hulls)), flush=True)
    return objs, hulls


def export(objs, hulls, fbxdir):
    for name, (grp, ob) in objs.items():
        bpy.ops.object.select_all(action='DESELECT')
        made = []
        for i, h in enumerate(hulls.get(name, [])):
            made.append(hull_object('UCX_%s_%02d' % (name, i), h))
        ob.select_set(True)
        for m in made:
            m.select_set(True)
        bpy.context.view_layer.objects.active = ob
        d = os.path.join(fbxdir, grp)
        os.makedirs(d, exist_ok=True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(d, name + '.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z',
                                 mesh_smooth_type='EDGE', add_leaf_bones=False, bake_space_transform=False, use_mesh_modifiers=True)
        for m in made:
            bpy.data.objects.remove(m)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    os.makedirs(a[0], exist_ok=True)
    objs, hulls = build_all(a[1] if len(a) > 1 else None)
    export(objs, hulls, a[0])
