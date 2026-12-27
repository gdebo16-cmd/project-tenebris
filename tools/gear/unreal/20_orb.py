"""The see-into glass ball of the magic staffs (tiers 2 to 4): one material with one Custom node (orb.hlsl), one instance per tier.
Run after 2_import.py. Safe to run again. Nothing but the staffs' own "orb" slot is changed."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear_common import *

TOOLS, MEL, MP = unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary, unreal.MaterialProperty
WHERE = ROOT + "/MagicStaff"
#        deep colour, light colour, signs round the ball, radius cm, rune
TIERS = {"MagicStaff_T2_Magical":  ((0.0015, 0.030, 0.065), (0.010, 0.27, 0.50), 3, 7.2, "frost"),
         "MagicStaff_T3_Arcane":   ((0.018, 0.004, 0.065), (0.23, 0.06, 0.62), 2, 7.4, "astral"),
         "MagicStaff_T4_Mythical": ((0.085, 0.018, 0.001), (0.80, 0.27, 0.015), 3, 7.6, "sun")}


def runes():
    tasks = []
    for name, (_, _, _, _, rune) in TIERS.items():
        t = unreal.AssetImportTask()
        t.filename = os.path.join(SOURCE, name, rune + "_thin.png"); t.destination_path = WHERE; t.destination_name = "T_OrbRune_" + rune
        t.automated = True; t.replace_existing = True; t.save = False; tasks.append(t)
    TOOLS.import_asset_tasks(tasks)
    for t in tasks:
        tex = unreal.load_asset("%s/%s" % (WHERE, t.destination_name))
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        save(tex)


def build():
    p = WHERE + "/M_StaffOrb"
    if EAL.does_asset_exist(p):
        m = unreal.load_asset(p); MEL.delete_all_material_expressions(m)
    else:
        m = TOOLS.create_asset("M_StaffOrb", WHERE, unreal.Material, unreal.MaterialFactoryNew())
    new = lambda cls, x, y: MEL.create_material_expression(m, cls, x, y)

    def link(a, out, b, pin):
        if not MEL.connect_material_expressions(a, out, b, pin):
            raise RuntimeError("could not connect %s.%s to %s.%s" % (a.get_name(), out, b.get_name(), pin))

    def num(name, value, y):
        e = new(unreal.MaterialExpressionScalarParameter, -1300, y); e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", value); return e

    def colour(name, v, y):
        e = new(unreal.MaterialExpressionVectorParameter, -1300, y); e.set_editor_property("parameter_name", name)
        e.set_editor_property("default_value", unreal.LinearColor(v[0], v[1], v[2], 1)); return e

    def mul(a, b, x, y):
        e = new(unreal.MaterialExpressionMultiply, x, y); link(a, "", e, "A"); link(b, "", e, "B"); return e

    deep, lit, signs, radius, rune = TIERS["MagicStaff_T2_Magical"]
    pos = new(unreal.MaterialExpressionLocalPosition, -1300, -600)
    cam = new(unreal.MaterialExpressionCameraVectorWS, -1500, -450)
    loc = new(unreal.MaterialExpressionTransform, -1300, -450)
    loc.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    loc.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL); link(cam, "", loc, "")
    minus = new(unreal.MaterialExpressionConstant, -1300, -350); minus.set_editor_property("r", -1.0)
    view = mul(loc, minus, -1050, -450)
    tex = new(unreal.MaterialExpressionTextureObjectParameter, -1300, 250); tex.set_editor_property("parameter_name", "Rune")
    tex.set_editor_property("texture", unreal.load_asset("%s/T_OrbRune_%s" % (WHERE, rune))); tex.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    clock = mul(new(unreal.MaterialExpressionTime, -1500, 400), num("Speed", 0.15, 480), -1050, 420)
    feeds = {"LocalPos": pos, "ViewDir": view, "Centre": colour("Centre", (0, 0, 56.7), -250), "Radius": num("Radius", radius, -50),
             "Deep": colour("Deep Colour", deep, 0), "Lit": colour("Light Colour", lit, 100), "Signs": num("Signs", signs, 200), "Rune": tex, "T": clock}
    c = new(unreal.MaterialExpressionCustom, -700, 0)
    with open(os.path.join(HERE, "orb.hlsl")) as f:
        c.set_editor_property("code", f.read())
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4); c.set_editor_property("description", "Looks into the glass ball")
    ins = []
    for name in feeds:
        i = unreal.CustomInput(); i.set_editor_property("input_name", name); ins.append(i)
    c.set_editor_property("inputs", ins)
    for name, e in feeds.items():
        link(e, "", c, name)

    def part(rgb, x, y):
        e = new(unreal.MaterialExpressionComponentMask, x, y)
        for ch in "rgba": e.set_editor_property(ch, (ch != "a") == rgb)
        link(c, "", e, ""); return e

    light, cut = part(True, -450, -50), part(False, -450, 150)
    MEL.connect_material_property(mul(light, num("Glow Strength", 1.0, 600), -200, -50), "", MP.MP_EMISSIVE_COLOR)

    def between(a, b, y, prop):
        e = new(unreal.MaterialExpressionLinearInterpolate, -200, y); e.set_editor_property("const_a", a); e.set_editor_property("const_b", b)
        link(cut, "", e, "Alpha"); MEL.connect_material_property(e, "", prop)

    between(0.003, 0.12, 150, MP.MP_BASE_COLOR); between(0.05, 0.43, 300, MP.MP_ROUGHNESS)
    m.set_editor_property("used_with_nanite", True)
    MEL.layout_material_expressions(m); MEL.recompile_material(m); save(m); return m


runes(); master = build(); bad = 0
for name, (deep, lit, signs, radius, rune) in TIERS.items():
    p = "%s/MI_Orb_%s" % (WHERE, name)
    mi = unreal.load_asset(p) if EAL.does_asset_exist(p) else TOOLS.create_asset("MI_Orb_" + name, WHERE, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, master); cast = PIECES[name]["sockets"]["Cast"]
    vec = lambda n, v: MEL.set_material_instance_vector_parameter_value(mi, n, unreal.LinearColor(v[0], v[1], v[2], 1))
    vec("Centre", cast); vec("Deep Colour", deep); vec("Light Colour", lit)
    MEL.set_material_instance_scalar_parameter_value(mi, "Signs", signs); MEL.set_material_instance_scalar_parameter_value(mi, "Radius", radius)
    MEL.set_material_instance_texture_parameter_value(mi, "Rune", unreal.load_asset("%s/T_OrbRune_%s" % (WHERE, rune)))
    MEL.update_material_instance(mi); save(mi)
    mesh = unreal.load_asset(path("SM", name)); slots = [str(s.material_slot_name) for s in mesh.static_materials]
    k = [i for i, s in enumerate(slots) if "orb" in s.lower()]
    if len(slots) != 2 or len(k) != 1:
        unreal.log_error("GEAR ORB %s: slots are %s, expected two with one called orb" % (name, slots)); bad += 1; continue
    mesh.set_material(k[0], mi); mesh.set_material(1 - k[0], unreal.load_asset(path("MI", name))); save(mesh)
    unreal.log("GEAR ORB %s: slot %d" % (name, k[0]))
unreal.log("GEAR ORB DONE, %d with a fault" % bad)
