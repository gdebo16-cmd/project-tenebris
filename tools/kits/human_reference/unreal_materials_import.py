# Builds the kit materials (color, dirt, moss and wear sliders) and imports the house kit.
# Run in the editor:  py "C:/Users/gdebo/Projects/TenebrisUE/Tools/toolkit_kit_import.py"
import glob, os, traceback, unreal

ROOT = "C:/Users/gdebo/Projects/TenebrisUE/"
LOG = ROOT + "Saved/toolkit_kit_import.log"
MATS = "/Game/Tenebris/Toolkit/Materials/"
HOUSE = "/Game/Tenebris/Toolkit/HouseKit/"
TOWN = "/Game/Fab/Medieval_Town_Kit/Textures/"
MOSS = "/Game/Fab/Megascans/Surfaces/Mossy_Forest_Floor_vfylbge/High/vfylbge_tier_1/Textures/T_vfylbge_4K_"
mel = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
out = []

# slot: colour, normal, AO-rough-metal, metres per tile, tint
SURFACES = {
    "Plaster": ("T_wall_02/T_wall_02_D", "T_wall_02/T_wall_02_N", "T_wall_02/T_wall_02_AORM", 3.0, (1.0, 0.96, 0.88)),
    "Timber": ("T_wood_plank/T_wood_plank_01_D", "T_wood_plank/T_wood_plank_01_N", "T_wood_plank/T_wood_plank_01_AORM", 1.6, (0.45, 0.34, 0.26)),
    "Stone": ("T_wall_bricks/T_wall_medieval_D", "T_wall_bricks/T_wall_medieval_N", "T_wall_bricks/T_wall_medieval_AORM", 2.2, (0.8, 0.8, 0.8)),
    "Shingle": ("T_wood_plank/T_wood_plank_01_D", "T_wood_plank/T_wood_plank_01_N", "T_wood_plank/T_wood_plank_01_AORM", 1.2, (0.42, 0.2, 0.14)),
    "Iron": (None, "T_metal/T_metal_N", "T_metal/T_metal_AORM", 1.0, (0.04, 0.042, 0.048)),
}


def material(name):
    path = MATS + name
    if EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
        mel.delete_all_material_expressions(m)
        return m
    return tools.create_asset(name, MATS[:-1], unreal.Material, unreal.MaterialFactoryNew())


def build_surface():
    m = material("M_Kit")

    def node(cls, x, y, **props):
        n = mel.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def wire(a, b, pin, a_out=""):
        assert mel.connect_material_expressions(a, a_out, b, pin), "wire %s -> %s %s" % (a.get_name(), b.get_name(), pin)

    def both(cls, a, b, y, a_out="", b_out=""):
        n = node(cls, -500, y)
        wire(a, n, "A", a_out)
        wire(b, n, "B", b_out)
        return n

    def number(name, value, y):
        return node(unreal.MaterialExpressionScalarParameter, -1200, y, parameter_name=name, default_value=value)

    def color(name, value, y):
        return node(unreal.MaterialExpressionVectorParameter, -1200, y, parameter_name=name,
                    default_value=unreal.LinearColor(*value, 1))

    def sample(name, path, kind, uv, y):
        s = node(unreal.MaterialExpressionTextureSampleParameter2D, -900, y, parameter_name=name,
                 texture=unreal.load_asset(path), sampler_type=kind)
        wire(uv, s, "UVs")
        return s

    def lerp(a, b, alpha, y, a_out="", b_out=""):
        n = node(unreal.MaterialExpressionLinearInterpolate, -150, y)
        wire(a, n, "A", a_out)
        wire(b, n, "B", b_out)
        wire(alpha, n, "Alpha")
        return n

    def saturate(a, y):
        n = node(unreal.MaterialExpressionSaturate, -300, y)
        wire(a, n, "")
        return n

    K = unreal.MaterialSamplerType
    coord = node(unreal.MaterialExpressionTextureCoordinate, -1700, 0)
    uv = both(unreal.MaterialExpressionDivide, coord, number("Metres per tile", 2.0, 80), 0)
    town = TOWN + "T_wall_bricks/T_wall_medieval_"
    base = sample("Color map", town + "D", K.SAMPLERTYPE_COLOR, uv, 0)
    normal = sample("Normal map", town + "N", K.SAMPLERTYPE_NORMAL, uv, 220)
    orm_tex = unreal.load_asset(town + "AORM")
    orm_kind = K.SAMPLERTYPE_MASKS if orm_tex.compression_settings == unreal.TextureCompressionSettings.TC_MASKS else (
        K.SAMPLERTYPE_COLOR if orm_tex.srgb else K.SAMPLERTYPE_LINEAR_COLOR)
    orm = sample("AO rough metal map", town + "AORM", orm_kind, uv, 440)
    tinted = both(unreal.MaterialExpressionMultiply, base, color("Color", (1, 1, 1), -200), -100, "RGB")

    # blotches: the moss surface's height map at two sizes, so no two stretches look alike
    big = both(unreal.MaterialExpressionMultiply, coord, node(unreal.MaterialExpressionConstant, -1400, 900, r=0.23), 900)
    small = both(unreal.MaterialExpressionMultiply, coord, node(unreal.MaterialExpressionConstant, -1400, 1100, r=0.71), 1100)
    height = unreal.load_asset(MOSS + "H")
    h_kind = K.SAMPLERTYPE_ALPHA if height.compression_settings == unreal.TextureCompressionSettings.TC_ALPHA else (
        K.SAMPLERTYPE_GRAYSCALE if height.srgb else K.SAMPLERTYPE_LINEAR_GRAYSCALE)
    n1 = sample("Blotch map", MOSS + "H", h_kind, big, 900)
    n2 = sample("Blotch map", MOSS + "H", h_kind, small, 1100)
    blotch = both(unreal.MaterialExpressionAdd, n1, n2, 1000, "R", "R")  # about 0..2

    def mask(amount, strength, y, extra=None):
        # saturate((blotch - 1 + amount*1.2 - 0.6) * strength) * (amount > 0)
        shifted = both(unreal.MaterialExpressionAdd, blotch, both(unreal.MaterialExpressionMultiply, amount, node(
            unreal.MaterialExpressionConstant, -800, y, r=1.4), y), y)
        shifted = both(unreal.MaterialExpressionSubtract, shifted, node(unreal.MaterialExpressionConstant, -700, y + 40, r=1.6), y)
        if extra:
            shifted = both(unreal.MaterialExpressionAdd, shifted, extra, y + 60)
        sharp = saturate(both(unreal.MaterialExpressionMultiply, shifted, node(
            unreal.MaterialExpressionConstant, -450, y + 80, r=strength), y), y)
        return saturate(both(unreal.MaterialExpressionMultiply, sharp, both(unreal.MaterialExpressionMultiply, amount, node(
            unreal.MaterialExpressionConstant, -800, y + 120, r=5.0), y + 120), y), y + 40)

    wear = number("Wear", 0.15, 1300)
    worn = both(unreal.MaterialExpressionMultiply, tinted, color("Wear color", (1.6, 1.55, 1.45), 1360), 1300)
    c = lerp(tinted, worn, mask(wear, 2.5, 1300), -100)

    dirt = number("Dirt", 0.2, 1600)
    grime = both(unreal.MaterialExpressionMultiply, c, color("Dirt color", (0.32, 0.22, 0.13), 1660), 1600)
    c = lerp(c, grime, mask(dirt, 2.0, 1600), 100)

    moss = number("Moss", 0.0, 1900)
    up = node(unreal.MaterialExpressionVertexNormalWS, -900, 2000)
    up_z = node(unreal.MaterialExpressionComponentMask, -800, 2000, r=False, g=False, b=True)
    wire(up, up_z, "")
    moss_mask = mask(moss, 3.0, 1900, extra=up_z)  # tops collect more moss
    green = sample("Moss map", MOSS + "B", K.SAMPLERTYPE_COLOR, uv, 1900)
    c = lerp(c, green, moss_mask, 300, "", "RGB")
    rough = lerp(orm, node(unreal.MaterialExpressionConstant, -300, 2200, r=0.95), moss_mask, 500, "G")
    metal = both(unreal.MaterialExpressionMultiply, orm, number("Metallic", 1.0, 2300), 2300, "B")

    P = unreal.MaterialProperty
    mel.connect_material_property(c, "", P.MP_BASE_COLOR)
    mel.connect_material_property(normal, "RGB", P.MP_NORMAL)
    mel.connect_material_property(rough, "", P.MP_ROUGHNESS)
    mel.connect_material_property(metal, "", P.MP_METALLIC)
    mel.connect_material_property(orm, "R", P.MP_AMBIENT_OCCLUSION)
    mel.recompile_material(m)
    EAL.save_asset(MATS + "M_Kit", False)
    return m


def build_glass():
    m = material("M_KitGlass")
    P = unreal.MaterialProperty

    def param(cls, name, value, y):
        n = mel.create_material_expression(m, cls, -600, y)
        n.set_editor_property("parameter_name", name)
        n.set_editor_property("default_value", value)
        return n
    tint = param(unreal.MaterialExpressionVectorParameter, "Color", unreal.LinearColor(0.03, 0.06, 0.09, 1), 0)
    rough = param(unreal.MaterialExpressionScalarParameter, "Roughness", 0.08, 200)
    glow_color = param(unreal.MaterialExpressionVectorParameter, "Glow color", unreal.LinearColor(1.0, 0.55, 0.18, 1), 300)
    glow = param(unreal.MaterialExpressionScalarParameter, "Glow", 0.0, 500)
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 400)
    mel.connect_material_expressions(glow_color, "", mul, "A")
    mel.connect_material_expressions(glow, "", mul, "B")
    mel.connect_material_property(tint, "", P.MP_BASE_COLOR)
    mel.connect_material_property(rough, "", P.MP_ROUGHNESS)
    mel.connect_material_property(mul, "", P.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    EAL.save_asset(MATS + "M_KitGlass", False)
    return m


def instance(name, parent):
    path = MATS + name
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    mi = tools.create_asset(name, MATS[:-1], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    return mi


def import_fbx(folder, dest):
    tasks = []
    for f in sorted(glob.glob(ROOT + folder + "/*.fbx")):
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_materials", False)
        ui.set_editor_property("import_textures", False)
        ui.set_editor_property("import_as_skeletal", False)
        data = ui.get_editor_property("static_mesh_import_data")
        data.set_editor_property("combine_meshes", True)
        data.set_editor_property("auto_generate_collision", True)  # also brings in the UCX_ shapes
        t = unreal.AssetImportTask()
        for k, v in dict(filename=f.replace("\\", "/"), destination_path=dest[:-1], automated=True, replace_existing=True,
                         save=False, options=ui).items():
            t.set_editor_property(k, v)
        tasks.append(t)
    tools.import_asset_tasks(tasks)
    return [dest + os.path.basename(t.get_editor_property("filename"))[:-4] for t in tasks]


def dress(path, instances):
    mesh = unreal.load_asset(path)
    assert mesh, "missing " + path
    for i, slot in enumerate(mesh.get_editor_property("static_materials")):
        key = str(slot.get_editor_property("material_slot_name")).split(".")[0].split("_")[0]
        if key in instances:
            mesh.set_material(i, instances[key])
        else:
            out.append("%s: unknown slot %s" % (path, key))
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.set_editor_property("enabled", True)
    mesh.set_editor_property("nanite_settings", nanite)
    EAL.save_asset(path, False)
    box = mesh.get_bounding_box()
    hulls = mesh.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("convex_elems")
    out.append("%s x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f hulls %d" % (
        path.split("/")[-1], box.min.x, box.max.x, box.min.y, box.max.y, box.min.z, box.max.z,
        len(hulls)))


try:
    surface, glass = build_surface(), build_glass()
    kit = {}
    for slot, (d, n, orm, tile, tint) in SURFACES.items():
        mi = instance("MI_Kit_" + slot, surface)
        mel.set_material_instance_texture_parameter_value(
            mi, "Color map", unreal.load_asset(TOWN + d if d else "/Engine/EngineResources/WhiteSquareTexture"))
        mel.set_material_instance_texture_parameter_value(mi, "Normal map", unreal.load_asset(TOWN + n))
        mel.set_material_instance_texture_parameter_value(mi, "AO rough metal map", unreal.load_asset(TOWN + orm))
        mel.set_material_instance_scalar_parameter_value(mi, "Metres per tile", tile)
        mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*tint, 1))
        EAL.save_asset(MATS + "MI_Kit_" + slot, False)
        kit[slot] = mi
    kit["Glass"] = instance("MI_Kit_Glass", glass)
    EAL.save_asset(MATS + "MI_Kit_Glass", False)
    for path in import_fbx("SourceArt/HouseKit", HOUSE):
        dress(path, kit)
    for name in ("Fence", "FencePost", "Wall", "WallPier", "Road"):  # line tool pieces share the sliders
        dress("/Game/Tenebris/Toolkit/Lines/SM_HK_Line_" + name, kit)
    out.append("ok")
except Exception:
    out.append(traceback.format_exc())
open(LOG, "w").write("\n".join(out) + "\nDONE\n")
