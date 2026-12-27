"""Brings the pieces in: textures, model, one shared material, one material version per piece, attach points.
Set GEAR_ONLY=LongSword_T2_Magical (commas for several) to try a few first. Safe to run again: it replaces its own files."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear_common import *

TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
ST = unreal.MaterialSamplerType
only = [n for n in os.environ.get("GEAR_ONLY", "").split(",") if n]
names = only or sorted(ALL)


# ------------------------------------------------------------------ textures
def import_textures(name):
    tasks = []
    for kind in ("BC", "N", "ORM", "Mask", "E"):
        src = os.path.join(SOURCE, name, "T_%s_%s.png" % (name, kind))
        if not os.path.exists(src):
            continue                                  # tier 1, the Magical bow and the Magical shield do not glow
        t = unreal.AssetImportTask()
        t.filename = src; t.destination_path = folder(name); t.destination_name = "T_%s_%s" % (name, kind)
        t.automated = True; t.replace_existing = True; t.save = False
        tasks.append(t)
    TOOLS.import_asset_tasks(tasks)
    for t in tasks:
        tex = unreal.load_asset("%s/%s" % (t.destination_path, t.destination_name))
        kind = t.destination_name.rsplit("_", 1)[1]
        tex.modify()
        if kind == "N":
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property("flip_green_channel", False)       # already the DirectX way round
        elif kind in ("ORM", "Mask"):
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", kind in ("BC", "E"))
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WEAPON_NORMAL_MAP if kind == "N"
                                else unreal.TextureGroup.TEXTUREGROUP_WEAPON)
        save(tex)


# ------------------------------------------------------------------ the shared material
def build_master(sample):
    """Reads the baked maps as they are. Every wear slider starts at the look of the Blender pictures (0 = no extra)."""
    if EAL.does_asset_exist(MASTER):
        return unreal.load_asset(MASTER)
    where, short = MASTER.rsplit("/", 1)
    m = TOOLS.create_asset(short, where, unreal.Material, unreal.MaterialFactoryNew())
    new = lambda cls, x, y: MEL.create_material_expression(m, cls, x, y)

    def link(a, out, b, pin):
        if not MEL.connect_material_expressions(a, out, b, pin):
            raise RuntimeError("could not connect %s.%s to %s.%s" % (a.get_name(), out, b.get_name(), pin))

    def tex(kind, y, sampler):
        e = new(unreal.MaterialExpressionTextureSampleParameter2D, -1500, y)
        e.set_editor_property("parameter_name", kind)
        e.set_editor_property("texture", unreal.load_asset(path("T", sample, "_" + kind)))
        e.set_editor_property("sampler_type", sampler)
        return e

    def num(pname, value, y, group):
        e = new(unreal.MaterialExpressionScalarParameter, -1500, y)
        e.set_editor_property("parameter_name", pname); e.set_editor_property("default_value", value)
        e.set_editor_property("group", group)
        return e

    def colour(pname, rgb, y, group):
        e = new(unreal.MaterialExpressionVectorParameter, -1500, y)
        e.set_editor_property("parameter_name", pname)
        e.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
        e.set_editor_property("group", group)
        return e

    def op(cls, x, y, a, b, a_out="", b_out=""):
        e = new(cls, x, y); link(a, a_out, e, "A"); link(b, b_out, e, "B")
        return e

    def lerp(x, y, a, b, alpha, a_out=""):
        e = new(unreal.MaterialExpressionLinearInterpolate, x, y)
        link(a, a_out, e, "A"); link(b, "", e, "B"); link(alpha, "", e, "Alpha")
        return e

    Mul, Add, Sub = (unreal.MaterialExpressionMultiply, unreal.MaterialExpressionAdd, unreal.MaterialExpressionSubtract)
    bc, nrm = tex("BC", -900, ST.SAMPLERTYPE_COLOR), tex("N", 900, ST.SAMPLERTYPE_NORMAL)
    orm, mask, glow = tex("ORM", 0, ST.SAMPLERTYPE_MASKS), tex("Mask", 300, ST.SAMPLERTYPE_MASKS), tex("E", 1300, ST.SAMPLERTYPE_COLOR)

    edge = op(Mul, -1100, 300, mask, num("Extra Edge Wear", 0, 550, "Wear"), "R")
    dirt = op(Mul, -1100, 450, mask, num("Extra Grime", 0, 650, "Wear"), "G")

    tinted = op(Mul, -1100, -900, bc, colour("Tint", (1, 1, 1), -650, "Colour"), "RGB")
    worn = lerp(-800, -800, tinted, colour("Edge Colour", (0.62, 0.6, 0.57), -450, "Wear"), edge)
    dirty = lerp(-500, -700, worn, colour("Grime Colour", (0.035, 0.028, 0.02), -250, "Wear"), dirt)
    MEL.connect_material_property(dirty, "", MP.MP_BASE_COLOR)

    # Worn edges are polished, grime is dull.
    polish = new(unreal.MaterialExpressionConstant, -1100, 600); polish.set_editor_property("r", 0.25)
    dull = new(unreal.MaterialExpressionConstant, -1100, 700); dull.set_editor_property("r", 0.85)
    base_r = op(Add, -1000, 0, orm, num("Roughness Offset", 0, 150, "Surface"), "G")
    less = op(Sub, -800, 0, base_r, op(Mul, -900, 550, edge, polish))
    rough = new(unreal.MaterialExpressionSaturate, -400, 0)
    link(lerp(-600, 0, less, dull, dirt), "", rough, "")
    MEL.connect_material_property(rough, "", MP.MP_ROUGHNESS)

    clean = new(unreal.MaterialExpressionOneMinus, -900, 200); link(dirt, "", clean, "")
    MEL.connect_material_property(op(Mul, -700, 150, orm, clean, "B"), "", MP.MP_METALLIC)
    MEL.connect_material_property(orm, "R", MP.MP_AMBIENT_OCCLUSION)

    one = new(unreal.MaterialExpressionConstant, -1300, 1150); one.set_editor_property("r", 1)
    s = num("Normal Strength", 1, 1100, "Surface")
    xy = new(unreal.MaterialExpressionAppendVector, -1200, 1050); link(s, "", xy, "A"); link(s, "", xy, "B")
    xyz = new(unreal.MaterialExpressionAppendVector, -1050, 1050); link(xy, "", xyz, "A"); link(one, "", xyz, "B")
    MEL.connect_material_property(op(Mul, -800, 900, nrm, xyz, "RGB"), "", MP.MP_NORMAL)

    lit = op(Mul, -1100, 1300, glow, colour("Glow Colour", (1, 1, 1), 1550, "Glow"), "RGB")
    MEL.connect_material_property(op(Mul, -800, 1300, lit, num("Glow Strength", 0, 1800, "Glow")), "", MP.MP_EMISSIVE_COLOR)

    m.set_editor_property("used_with_nanite", True)
    MEL.recompile_material(m)
    save(m)
    return m


def build_instance(name, master):
    p = path("MI", name)
    mi = unreal.load_asset(p) if EAL.does_asset_exist(p) else TOOLS.create_asset(
        "MI_" + name, folder(name), unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, master)
    for kind in ("BC", "N", "ORM", "Mask", "E"):
        t = path("T", name, "_" + kind)
        if EAL.does_asset_exist(t):
            MEL.set_material_instance_texture_parameter_value(mi, kind, unreal.load_asset(t))
    MEL.set_material_instance_scalar_parameter_value(mi, "Glow Strength", 1.0 if ALL[name]["glow"] else 0.0)
    MEL.update_material_instance(mi)
    save(mi)
    return mi


# ------------------------------------------------------------------ the model
def import_mesh(name):
    pipe = unreal.InterchangeGenericAssetsPipeline()
    pipe.set_editor_property("use_source_name_for_asset", False)
    pipe.set_editor_property("asset_name", "SM_" + name)
    pipe.material_pipeline.set_editor_property("import_materials", False)
    pipe.material_pipeline.texture_pipeline.set_editor_property("import_textures", False)
    pipe.mesh_pipeline.set_editor_property("import_skeletal_meshes", False)
    pipe.mesh_pipeline.set_editor_property("combine_static_meshes_behavior", unreal.InterchangeCombineStaticMeshesBehavior.ALL)
    pipe.mesh_pipeline.set_editor_property("build_nanite", True)
    pipe.mesh_pipeline.set_editor_property("generate_lightmap_u_vs", False)
    pipe.common_meshes_properties.set_editor_property("recompute_normals", False)
    pipe.common_meshes_properties.set_editor_property("recompute_tangents", True)      # the file has no tangents
    pipe.common_meshes_properties.set_editor_property("use_mikk_t_space", True)        # how the normal maps were baked
    par = unreal.ImportAssetParameters()
    par.is_automated = True
    par.replace_existing = True
    par.override_pipelines = [unreal.SoftObjectPath(pipe.get_path_name())]
    src = unreal.InterchangeManager.create_source_data(os.path.abspath(os.path.join(SOURCE, name, "SM_%s.fbx" % name)))
    unreal.InterchangeManager.get_interchange_manager_scripted().import_asset(folder(name), src, par)
    mesh = unreal.load_asset(path("SM", name))
    if not mesh:
        raise RuntimeError("no model came in for " + name)
    return mesh


def finish_mesh(name, mesh, mi):
    mesh.modify()
    mesh.set_material(0, mi)
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    ns = sub.get_nanite_settings(mesh)
    if not ns.enabled:
        ns.enabled = True
        sub.set_nanite_settings(mesh, ns, apply_changes=True)
    # Attach points from gear.json, so a unit mix-up in the file cannot move them.
    for s in list(mesh.get_sockets_by_tag("")):
        mesh.remove_socket(s)
    for sname, loc in ALL[name]["sockets"].items():
        s = mesh.find_socket(sname)
        if not s:
            s = unreal.StaticMeshSocket(outer=mesh)
            s.set_editor_property("socket_name", sname)
            mesh.add_socket(s)
        s.set_editor_property("relative_location", unreal.Vector(*loc))
        s.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
        s.set_editor_property("relative_scale", unreal.Vector(1, 1, 1))
    save(mesh)


def problems(name, mesh):
    want, box, bad = ALL[name], mesh.get_bounding_box(), []
    for i, ax in enumerate("xyz"):
        for side, got in (("min", getattr(box.min, ax)), ("max", getattr(box.max, ax))):
            if abs(got - want[side][i]) > 0.3:
                bad.append("%s %s is %.1f, should be %.1f" % (ax, side, got, want[side][i]))
    if len(mesh.static_materials) != (2 if name in ORBS else 1):      # the lit glass balls keep a slot of their own
        bad.append("%d material slots" % len(mesh.static_materials))
    bad += ["no attach point " + s for s in want["sockets"] if not mesh.find_socket(s)]
    return bad


ORBS = ("MagicStaff_T2_Magical", "MagicStaff_T3_Arcane", "MagicStaff_T4_Mythical")      # see 20_orb.py
faults = 0
if not EAL.does_asset_exist(MASTER):
    import_textures("LongSword_T2_Magical")           # the shared material needs one full set of maps to start from
master = build_master("LongSword_T2_Magical")
with unreal.ScopedSlowTask(len(names), "Weapons and shields") as bar:
    for n in names:
        bar.enter_progress_frame(1, n)
        try:
            import_textures(n)
            mesh = import_mesh(n)
            finish_mesh(n, mesh, build_instance(n, master))
            bad = problems(n, mesh)
        except Exception as e:                        # carry on with the rest, but say so
            bad = ["FAILED: %r" % e]
        faults += bool(bad)
        (unreal.log_error if bad else unreal.log)("GEAR %s: %s" % (n, "; ".join(bad) or "ok"))
unreal.log("GEAR DONE: %d pieces, %d with a fault" % (len(names), faults))
