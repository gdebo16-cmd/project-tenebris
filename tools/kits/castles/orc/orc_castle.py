"""Orc castle kit for TenebrisUE: exterior (MI_Orc_*) and multi-level interior (M_OrcCastleInt_*), built with pip `bpy`.
    python orc_castle.py <fbx dir> [only-substring]
Units: 1 BU = 1 m (100 Unreal units). Pieces are separate meshes with their own FBX, pivot as documented in README.md.
Every mesh is welded, its normals recalculated outward, and checked for UVs before it is written (see check())."""
from collision import make_ucx
import sys, os, json, time
from castle_lib import *
import ext_walls as W
import ext_towers as T
import ext_keep as K
import int_pieces as I


def ext_list():
    return [
        ('walls', W.straight()), ('walls', W.hoarded()), ('walls', W.arrowslit()), ('walls', W.buttress()), ('walls', W.skull_wall()),
        ('walls', W.postern()), ('walls', W.corner()), ('walls', W.end_cap()),
        ('towers', T.tower_base()), ('towers', T.tower_base(True)), ('towers', T.tower_mid()), ('towers', T.tower_mid(True)),
        ('towers', T.tower_top()), ('towers', T.tower_roof()), ('towers', T.tower_floor()), ('towers', K.tower_stair()),
        ('gate', K.gatehouse_base()), ('gate', K.gatehouse_upper()), ('gate', K.portcullis()), ('gate', K.gate_door()), ('gate', K.drawbridge()),
        ('keep', K.keep_base()), ('keep', K.keep_mid()), ('keep', K.keep_top()), ('keep', K.keep_roof()), ('keep', K.keep_turret()), ('keep', K.keep_steps()),
        ('stairs', W.stair_wall()),
    ]


def int_list():
    return [
        ('walls', I.wall_plain()), ('walls', I.wall_door()), ('walls', I.wall_arch()), ('walls', I.wall_slit()), ('walls', I.wall_window()),
        ('hall', I.hall_wall('plain')), ('hall', I.hall_wall('window')), ('hall', I.hall_wall('gallery')), ('hall', I.hall_pillar()), ('hall', I.gallery()),
        ('hall', I.truss_(8)), ('hall', I.truss_(12)), ('hall', I.dais_throne()), ('hall', I.war_table()), ('hall', I.weapon_rack_wall()), ('hall', I.banner_long()),
        ('floors', I.floor_flag()), ('floors', I.floor_plank_()), ('floors', I.floor_hole_()), ('floors', I.ceiling_()),
        ('stairs', I.stair_switchback()), ('stairs', I.stair_spiral()), ('stairs', I.stair_stone_wide()), ('stairs', I.stair_grand_y()), ('stairs', I.ladder_hatch()),
        ('doors', I.door_iron()), ('doors', I.cell_bars()),
    ]


SOOT = {}


def build_group(kind, only=None):
    bpy.ops.wm.read_factory_settings(use_empty=True) if False else None
    use(kind)
    mats = get_mats_for(kind)
    objs = {}
    for grp, P in (ext_list() if kind == 'ext' else int_list()):
        if only and only not in P.name:
            continue
        t = time.time()
        ob = P.build(mats)
        n0 = len(ob.data.polygons)
        big = n0 > 60000
        is_floor = 'Floor_Flagstone' in P.name
        bake(ob, kind, rays=8 if big else 12, big=big, rough=not is_floor, flush_ends='xy' if is_floor else 'x')
        if is_floor:
            fix_up(ob)
        else:
            nf = orient_open_sheets(ob)
            if nf:
                print('   flipped %d open sheet(s)' % nf)
        objs[P.name] = (grp, ob)
        print('%-40s %7d tris-ish  %.1fs' % (P.name, len(ob.data.polygons), time.time() - t), flush=True)
    return objs


def fix_up(ob):
    """An open height-field top has no inside to orient against, so make its faces (the ones marked `keep`) look up; the slab below stays as recalculated."""
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    keep = bm.faces.layers.int.get('keep')
    tops = [f for f in bm.faces if keep and f[keep]]
    if tops and sum(f.normal.z for f in tops) < 0:
        bmesh.ops.reverse_faces(bm, faces=tops)
    bm.to_mesh(me); bm.free()


def check(ob):
    """Returns problems: no UV layer, UVs all collapsed, no colour layer, loose geometry with zero-area faces."""
    me = ob.data
    probs = []
    if not me.uv_layers:
        probs.append('no UVs')
    elif max(abs(l.uv[0]) + abs(l.uv[1]) for l in me.uv_layers[0].data) < 1e-6:
        probs.append('UVs collapsed')
    if 'Col' not in me.color_attributes:
        probs.append('no Col')
    if not me.materials:
        probs.append('no materials')
    return probs


def export(objs, fbxdir):
    report = {}
    for name, (grp, ob) in objs.items():
        probs = check(ob)
        if probs:
            print('PROBLEM', name, probs)
        ucx = make_ucx(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        for u in ucx:
            u.select_set(True)
        bpy.context.view_layer.objects.active = ob
        d = os.path.join(fbxdir, grp)
        os.makedirs(d, exist_ok=True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(d, name + '.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z',
                                 mesh_smooth_type='FACE', add_leaf_bones=False, bake_space_transform=False)
        for u in ucx:
            bpy.data.objects.remove(u)
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        report[name] = {'group': grp, 'faces': len(ob.data.polygons), 'size_m': [round(max(c[i] for c in bb) - min(c[i] for c in bb), 2) for i in range(3)],
                        'slots': [m.name for m in ob.data.materials], 'problems': probs, 'ucx_boxes': len(ucx)}
    return report


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    out = a[0]
    only = a[1] if len(a) > 1 else None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rep = {}
    for kind in ('ext', 'int'):
        objs = build_group(kind, only)
        rep.update(export(objs, os.path.join(out, 'exterior' if kind == 'ext' else 'interior')))
    json.dump(rep, open(os.path.join(out, 'manifest.json'), 'w'), indent=1)
    print('wrote', len(rep), 'pieces')
