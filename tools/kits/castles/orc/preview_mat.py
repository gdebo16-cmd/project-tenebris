"""Preview shader that reads the baked vertex-colour channels (from the orc interior kit)."""
from lib import *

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


