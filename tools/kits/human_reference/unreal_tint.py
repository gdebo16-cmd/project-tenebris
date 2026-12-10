# Adds per-object colour controls to the kit materials without resetting any sliders.
# Select a piece or a whole house, then Details > search "Custom Primitive Data":
#   0-2 plaster colour, 3-5 roof colour, 6-8 timber colour (1 1 1 = unchanged).
import traceback, unreal

ROOT = "C:/Users/gdebo/Projects/TenebrisUE/"
MATS = "/Game/Tenebris/Toolkit/Materials/"
mel, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
out = []
try:
    m = unreal.load_asset(MATS + "M_Kit")
    names = [str(n) for n in mel.get_vector_parameter_names(m)]
    if "House plaster tint" not in names:
        P = unreal.MaterialProperty.MP_BASE_COLOR
        colour = mel.get_material_property_input_node(m, P)
        assert colour, "no base colour"
        for i, (part, index) in enumerate((("plaster", 0), ("roof", 3), ("timber", 6))):
            y = 2600 + i * 300

            def node(cls, x, dy, **props):
                n = mel.create_material_expression(m, cls, x, y + dy)
                for k, v in props.items():
                    n.set_editor_property(k, v)
                return n
            tint = node(unreal.MaterialExpressionVectorParameter, -900, 0, parameter_name="House %s tint" % part,
                        default_value=unreal.LinearColor(1, 1, 1, 1), use_custom_primitive_data=True, primitive_data_index=index)
            takes = node(unreal.MaterialExpressionScalarParameter, -900, 200, parameter_name="Takes %s tint" % part, default_value=0.0)
            one = node(unreal.MaterialExpressionConstant3Vector, -900, -100, constant=unreal.LinearColor(1, 1, 1, 1))
            mix = node(unreal.MaterialExpressionLinearInterpolate, -600, 0)
            assert mel.connect_material_expressions(one, "", mix, "A")
            assert mel.connect_material_expressions(tint, "", mix, "B")
            assert mel.connect_material_expressions(takes, "", mix, "Alpha")
            times = node(unreal.MaterialExpressionMultiply, -300, 0)
            assert mel.connect_material_expressions(colour, "", times, "A")
            assert mel.connect_material_expressions(mix, "", times, "B")
            colour = times
        assert mel.connect_material_property(colour, "", P)
        mel.recompile_material(m)
        EAL.save_asset(MATS + "M_Kit", False)
    for slot, part in (("Plaster", "plaster"), ("Shingle", "roof"), ("Timber", "timber")):
        mi = unreal.load_asset(MATS + "MI_Kit_" + slot)
        mel.set_material_instance_scalar_parameter_value(mi, "Takes %s tint" % part, 1.0)
        mel.update_material_instance(mi)
        EAL.save_asset(MATS + "MI_Kit_" + slot, False)
    banner = unreal.load_asset("/Game/Tenebris/Toolkit/Banners/M_Banner")
    if "Tint" not in [str(n) for n in mel.get_vector_parameter_names(banner)]:
        crest = mel.get_material_property_input_node(banner, unreal.MaterialProperty.MP_BASE_COLOR)
        tint = mel.create_material_expression(banner, unreal.MaterialExpressionVectorParameter, -500, 450)
        tint.set_editor_property("parameter_name", "Tint")
        tint.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
        times = mel.create_material_expression(banner, unreal.MaterialExpressionMultiply, -200, 0)
        mel.connect_material_expressions(crest, "RGB", times, "A")
        mel.connect_material_expressions(tint, "", times, "B")
        mel.connect_material_property(times, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.recompile_material(banner)
        EAL.save_asset("/Game/Tenebris/Toolkit/Banners/M_Banner", False)
    out.append("ok")
except Exception:
    out.append(traceback.format_exc())
open(ROOT + "Saved/toolkit_tint.log", "w").write("\n".join(out) + "\nDONE\n")
