"""Orc interior kit for TenebrisUE (themed modular interiors, tribal timber + rough-stone).
Run:  python orc_interior.py <fbx dir> <render dir> [only]      (needs `pip install bpy`; the orc kit, PR 19, must sit at tools/kits/orc)
Units: 1 BU = 1 m. 4 m cell, 3 m storey (same bays as SM_OrcT_Wall_Lap_*). Floors' top is z = 0 (upper floors at z = 3).
Walls: weather side (lap siding) on -y, ROOM side on +y, so a wall dropped on a house edge faces the right way.
Material slots as the orc kit: MI_Orc_Stone, Roof, Timber, Hide, Iron, Bone (Unreal swaps by slot name).
Vertex colour `Col`: R soot, G worn edges, B occlusion, A part random (see lib.bake_shade).
"""
import sys, os
from lib import *
import pieces_shell as S
import pieces_props as R
import pieces_levels as V_
from carving import CARVE, flagstone_floor


def mk_interior_material(name, dark, light, scale, rough, bump, metal):
    """Preview shader that reads the baked channels: soot darkens, occlusion shades, worn edges go light."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    bsdf = n["Principled BSDF"]
    geo = n.new("ShaderNodeNewGeometry")
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 9
    tex.inputs["Roughness"].default_value = 0.65
    link(geo.outputs["Position"], tex.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (*light, 1)
    link(tex.outputs["Fac"], ramp.inputs["Fac"])
    vc = n.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    sep = n.new("ShaderNodeSeparateColor")
    link(vc.outputs["Color"], sep.inputs["Color"])
    # occlusion: base * (0.35 + 0.65 B)
    ao = n.new("ShaderNodeMath"); ao.operation = 'MULTIPLY_ADD'; ao.inputs[1].default_value = 0.7; ao.inputs[2].default_value = 0.3
    link(sep.outputs["Blue"], ao.inputs[0])
    m1 = n.new("ShaderNodeMix"); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs[0].default_value = 1.0
    link(ramp.outputs["Color"], m1.inputs[6])
    ao_c = n.new("ShaderNodeCombineColor")
    for i in range(3):
        link(ao.outputs[0], ao_c.inputs[i])
    link(ao_c.outputs["Color"], m1.inputs[7])
    # soot: multiply by (1 - 0.65 R)
    so = n.new("ShaderNodeMath"); so.operation = 'MULTIPLY_ADD'; so.inputs[1].default_value = -0.62; so.inputs[2].default_value = 1.0
    link(sep.outputs["Red"], so.inputs[0])
    so_c = n.new("ShaderNodeCombineColor")
    for i in range(3):
        link(so.outputs[0], so_c.inputs[i])
    m2 = n.new("ShaderNodeMix"); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1.0
    link(m1.outputs[2], m2.inputs[6]); link(so_c.outputs["Color"], m2.inputs[7])
    # worn edges: mix toward a lighter tint, masked by noise
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 28; nz.inputs["Detail"].default_value = 4
    link(geo.outputs["Position"], nz.inputs["Vector"])
    wm = n.new("ShaderNodeMath"); wm.operation = 'MULTIPLY'
    link(sep.outputs["Green"], wm.inputs[0]); link(nz.outputs["Fac"], wm.inputs[1])
    wm2 = n.new("ShaderNodeMath"); wm2.operation = 'MULTIPLY'; wm2.inputs[1].default_value = 2.2
    link(wm.outputs[0], wm2.inputs[0])
    m3 = n.new("ShaderNodeMix"); m3.data_type = 'RGBA'; m3.blend_type = 'MIX'
    link(wm2.outputs[0], m3.inputs[0]); link(m2.outputs[2], m3.inputs[6])
    m3.inputs[7].default_value = (min(1, light[0] * 1.7), min(1, light[1] * 1.7), min(1, light[2] * 1.7), 1)
    link(m3.outputs[2], bsdf.inputs["Base Color"])
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.02
    link(tex.outputs["Fac"], bp.inputs["Height"]); link(bp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*light, 1)
    return m


def get_mats():
    return [mk_interior_material(MATS[k][0], *MATS[k][1:]) for k in MAT_ORDER]


def piece_list():
    return [
        ('walls', S.wall_plain()), ('walls', S.wall_door()), ('walls', S.wall_window()), ('walls', S.wall_arch()),
        ('walls', S.wall_stone_plain()), ('walls', S.wall_stone_door()), ('walls', S.wall_stone_window()),
        ('walls', S.half_wall()), ('walls', S.lattice_screen()), ('walls', S.corner_post()), ('walls', S.pillar_carved()), ('walls', S.post_braced_heavy()),
        ('floors', S.floor_plank()), ('floors', flagstone_floor()), ('floors', S.floor_stair_cutout()), ('floors', S.loft_rail()),
        ('ceilings', S.ceiling_beamed()), ('ceilings', S.beam_carved()), ('ceilings', S.truss(8.0, 'SM_OrcI_Truss_Open_8m')),
        ('ceilings', S.truss(6.0, 'SM_OrcI_Truss_Open_6m')),
        ('stairs', S.stair_straight()), ('stairs', S.ladder()),
        ('hearth', R.war_hearth()), ('hearth', R.hall_fire_pit()), ('hearth', R.brazier()), ('hearth', R.torch_sconce()), ('hearth', R.chandelier()),
        ('furniture', R.table_long()), ('furniture', R.bench_long()), ('furniture', R.stool()), ('furniture', R.throne()),
        ('furniture', R.bed_platform()), ('furniture', R.bunk()), ('furniture', R.chest()), ('furniture', R.shelf_wall()),
        ('furniture', R.barrel_open()), ('furniture', R.rug()), ('furniture', R.sacks()), ('furniture', R.crate_stack()), ('furniture', R.table_barrel()), ('furniture', R.stool_high()), ('furniture', R.table_setting()),
        ('trophies', R.trophy_boar()), ('trophies', R.trophy_horns()), ('trophies', R.shield_wall()), ('trophies', R.axes_crossed()),
        ('trophies', R.banner_wall()), ('trophies', R.hide_hanging()), ('trophies', R.skull_pile()), ('trophies', R.herbs_hanging()), ('trophies', R.tusk_arch_wall()),
    ]


def piece_list_levels():
    return [
        ('stairs', V_.stair_spiral_totem()), ('stairs', V_.stair_switchback()), ('stairs', V_.stair_log_steep()), ('stairs', V_.stair_dais_hall()),
        ('floors', V_.floor_stairwell_open()), ('floors', V_.floor_spiral_cutout()), ('floors', V_.floor_mezzanine_half()), ('floors', V_.floor_hatch()),
        ('walls', V_.gallery_bracket()),
    ]


SOOT = {'SM_OrcI_War_Hearth_Wall_3m': (0, 0.8, 2.6), 'SM_OrcI_Hall_Fire_Pit': (0, 0, 2.2), 'SM_OrcI_Brazier_Standing': (0, 0, 1.2)}


def fix_normals(ob):
    """Recalculate normals outward on the whole mesh (some pieces had faces wound inside-out, which showed as holes in Unreal)."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    ob.data.update()
    assert ob.data.uv_layers, ob.name + ' has no UVs'


def build_all(only=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = get_mats()
    objs = {}
    for grp, P in (piece_list_levels() if only == 'levels' else piece_list()):
        if only and only != 'levels' and only not in P.name:
            continue
        if P.name in CARVE:
            CARVE[P.name](P)
        ob = P.build(mats)
        fix_normals(ob)
        bake_shade(ob, soot_at=SOOT.get(P.name))
        objs[P.name] = (grp, ob)
        print('%-36s %7d faces' % (P.name, len(ob.data.polygons)), flush=True)
    return objs


def export(objs, fbxdir):
    for name, (grp, ob) in objs.items():
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        d = os.path.join(fbxdir, grp)
        os.makedirs(d, exist_ok=True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(d, name + '.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z',
                                 mesh_smooth_type='FACE', add_leaf_bones=False, bake_space_transform=False)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    os.makedirs(a[0], exist_ok=True)
    objs = build_all(a[2] if len(a) > 2 else None)
    export(objs, a[0])
