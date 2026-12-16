"""Preview shaders for the Gehenna kit (stand-ins: Unreal swaps by slot name). They read vertex colour Col:
R soot, G worn edges, B occlusion, A part random."""
from glib import *


def _vc(n, link):
    vc = n.new("ShaderNodeVertexColor"); vc.layer_name = "Col"
    sep = n.new("ShaderNodeSeparateColor")
    link(vc.outputs["Color"], sep.inputs["Color"])
    return sep


def mk_material(key):
    name, dark, light, scale, rough, bump, metal = MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    bsdf = n["Principled BSDF"]
    geo = n.new("ShaderNodeNewGeometry")
    sep = _vc(n, link)
    sep_vc = [x for x in n if x.bl_idname == "ShaderNodeVertexColor"][0]
    tex = n.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = scale; tex.inputs["Detail"].default_value = 9
    link(geo.outputs["Position"], tex.inputs["Vector"])
    if key in ('marble', 'trim', 'floor'):
        # black marble: polished, with thin pale veins that wander
        warp = n.new("ShaderNodeTexNoise"); warp.inputs["Scale"].default_value = 0.9; warp.inputs["Detail"].default_value = 6
        link(geo.outputs["Position"], warp.inputs["Vector"])
        vein = n.new("ShaderNodeTexWave"); vein.wave_type = 'BANDS'; vein.inputs["Scale"].default_value = 0.55 if key != 'floor' else 0.4
        vein.inputs["Distortion"].default_value = 14.0; vein.inputs["Detail"].default_value = 3
        link(geo.outputs["Position"], vein.inputs["Vector"])
        mv = n.new("ShaderNodeMath"); mv.operation = 'POWER'; mv.inputs[1].default_value = 160.0 if key != 'trim' else 90.0
        link(vein.outputs["Fac"], mv.inputs[0])
        mm = n.new("ShaderNodeMath"); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 0.2 if key != 'floor' else 0.1
        link(mv.outputs[0], mm.inputs[0])
        cloud = n.new("ShaderNodeMapRange"); cloud.inputs[1].default_value = 0.35; cloud.inputs[2].default_value = 0.8
        link(tex.outputs["Fac"], cloud.inputs[0])
        base = n.new("ShaderNodeMix"); base.data_type = 'RGBA'
        base.inputs[6].default_value = (*dark, 1); base.inputs[7].default_value = (*light, 1)
        link(cloud.outputs[0], base.inputs[0])
        vm = n.new("ShaderNodeMix"); vm.data_type = 'RGBA'
        vm.inputs[7].default_value = (0.5, 0.5, 0.55, 1)
        link(mm.outputs[0], vm.inputs[0]); link(base.outputs[2], vm.inputs[6])
        colout = vm.outputs[2]
    else:
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.36; ramp.color_ramp.elements[0].color = (*dark, 1)
        ramp.color_ramp.elements[1].position = 0.68; ramp.color_ramp.elements[1].color = (*light, 1)
        link(tex.outputs["Fac"], ramp.inputs["Fac"])
        colout = ramp.outputs["Color"]
        if key == 'tile':                          # each fish-scale takes a colour between oxblood and verdigris
            rr = n.new("ShaderNodeMix"); rr.data_type = 'RGBA'
            rr.inputs[6].default_value = (*dark, 1); rr.inputs[7].default_value = (*light, 1)
            lo = n.new("ShaderNodeMath"); lo.operation = 'MULTIPLY'; lo.inputs[1].default_value = 1.0
            link(sep_vc.outputs["Alpha"], rr.inputs[0])
            mix2 = n.new("ShaderNodeMix"); mix2.data_type = 'RGBA'; mix2.inputs[0].default_value = 0.35
            link(rr.outputs[2], mix2.inputs[6]); link(ramp.outputs["Color"], mix2.inputs[7])
            colout = mix2.outputs[2]
    # occlusion + soot
    ao = n.new("ShaderNodeMath"); ao.operation = 'MULTIPLY_ADD'; ao.inputs[1].default_value = 0.75; ao.inputs[2].default_value = 0.25
    link(sep.outputs["Blue"], ao.inputs[0])
    so = n.new("ShaderNodeMath"); so.operation = 'MULTIPLY_ADD'; so.inputs[1].default_value = -0.6; so.inputs[2].default_value = 1.0
    link(sep.outputs["Red"], so.inputs[0])
    both = n.new("ShaderNodeMath"); both.operation = 'MULTIPLY'
    link(ao.outputs[0], both.inputs[0]); link(so.outputs[0], both.inputs[1])
    comb = n.new("ShaderNodeCombineColor")
    for i in range(3):
        link(both.outputs[0], comb.inputs[i])
    m1 = n.new("ShaderNodeMix"); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs[0].default_value = 1.0
    link(colout, m1.inputs[6]); link(comb.outputs["Color"], m1.inputs[7])
    # worn edges go pale
    wn = n.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 30; wn.inputs["Detail"].default_value = 4
    link(geo.outputs["Position"], wn.inputs["Vector"])
    wm = n.new("ShaderNodeMath"); wm.operation = 'MULTIPLY'; link(sep.outputs["Green"], wm.inputs[0]); link(wn.outputs["Fac"], wm.inputs[1])
    wm2 = n.new("ShaderNodeMath"); wm2.operation = 'MULTIPLY'; wm2.inputs[1].default_value = 1.8; link(wm.outputs[0], wm2.inputs[0])
    m3 = n.new("ShaderNodeMix"); m3.data_type = 'RGBA'
    link(wm2.outputs[0], m3.inputs[0]); link(m1.outputs[2], m3.inputs[6])
    m3.inputs[7].default_value = tuple(min(1, c * (2.3 if key in ('marble', 'trim', 'floor') else 1.6)) for c in light) + (1,)
    link(m3.outputs[2], bsdf.inputs["Base Color"])
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.01
    link(tex.outputs["Fac"], bp.inputs["Height"]); link(bp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if key == 'glow':
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.35, 0.05, 1)
        bsdf.inputs["Emission Strength"].default_value = 6.0
    if key == 'glass':
        bsdf.inputs["Transmission Weight"].default_value = 0.0
        bsdf.inputs["Emission Color"].default_value = (0.6, 0.12, 0.05, 1)
        bsdf.inputs["Emission Strength"].default_value = 0.06
    m.diffuse_color = (*light, 1)
    return m


def get_mats():
    return [mk_material(k) for k in MAT_ORDER]
