"""Preview shader that reads the baked vertex-colour channels (from the orc interior kit)."""
from lib import *

def mk_interior_material(name, dark, light, scale, rough, bump, metal):
    """Preview shader that reads the baked channels: soot darkens, occlusion shades, worn edges go light."""
    if name.startswith('MI_Orc_') and name.split('_')[-1] in ('Stone', 'Bone', 'Timber', 'Roof'):
        return mk_ext_rich(name, dark, light, scale, rough, bump, metal)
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




def mk_ext_rich(name, dark, light, scale, rough, bump, metal):
    """Richer stand-in for the exterior slots (Unreal swaps in Megascans-style masters by slot name; this is only the preview look).
    Stone: strata, cracks, moss in crevices, chipped pale edges. Bone: cream-to-amber with ridges and stained cracks.
    Timber: long weathered grain, silvered where worn. Roof: tile-to-tile colour change, lichen."""
    kind = name.split('_')[-1]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    bsdf = n["Principled BSDF"]
    geo = n.new("ShaderNodeNewGeometry")
    vc = n.new("ShaderNodeVertexColor"); vc.layer_name = "Col"
    sep = n.new("ShaderNodeSeparateColor"); link(vc.outputs["Color"], sep.inputs["Color"])
    objc = n.new("ShaderNodeTexCoord")

    def noise_(scale_, detail=8, rough_=0.6, stretch=(1, 1, 1)):
        mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch
        link(objc.outputs["Object"], mp.inputs["Vector"])
        t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale_; t.inputs["Detail"].default_value = detail; t.inputs["Roughness"].default_value = rough_
        link(mp.outputs["Vector"], t.inputs["Vector"])
        return t.outputs["Fac"]

    def ramp_(fac, stops):
        r = n.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = stops[0][0], (*stops[0][1], 1)
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
        for p, c in stops[1:-1]:
            e = r.color_ramp.elements.new(p); e.color = (*c, 1)
        link(fac, r.inputs["Fac"])
        return r.outputs["Color"]

    def math_(op, a, b=None, v=None):
        mm = n.new("ShaderNodeMath"); mm.operation = op
        if isinstance(a, float): mm.inputs[0].default_value = a
        else: link(a, mm.inputs[0])
        if b is not None:
            link(b, mm.inputs[1])
        elif v is not None:
            mm.inputs[1].default_value = v
        return mm.outputs[0]

    def mix_(fac, a, b, blend='MIX'):
        x = n.new("ShaderNodeMix"); x.data_type = 'RGBA'; x.blend_type = blend
        if isinstance(fac, float): x.inputs[0].default_value = fac
        else: link(fac, x.inputs[0])
        link(a, x.inputs[6]); link(b, x.inputs[7])
        return x.outputs[2]

    def col_(c):
        r = n.new("ShaderNodeRGB"); r.outputs[0].default_value = (*c, 1)
        return r.outputs[0]

    big = noise_(scale * 0.6, 5)
    mid = noise_(scale * 2.2, 8)
    fine = noise_(scale * 9, 4)
    occ = sep.outputs["Blue"]; wear = sep.outputs["Green"]; soot = sep.outputs["Red"]
    cav = math_('SUBTRACT', 1.0, occ)                                           # crevice amount
    if kind == 'Stone':
        strata = noise_(scale * 0.9, 3, 0.5, (1.0, 1.0, 7.0))
        base = ramp_(math_('ADD', math_('MULTIPLY', big, v=0.6) if False else big, math_('MULTIPLY', strata, v=0.5)),
                     [(0.25, dark), (0.5, tuple(0.5 * (a + b) for a, b in zip(dark, light))), (0.95, light)])
        base = mix_(math_('MULTIPLY', mid, v=0.35), base, col_((0.12, 0.11, 0.10)), 'MULTIPLY')       # speckle
        vo = n.new("ShaderNodeTexVoronoi"); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value = scale * 1.4
        link(objc.outputs["Object"], vo.inputs["Vector"])
        crack = math_('SUBTRACT', 1.0, math_('MULTIPLY', math_('MINIMUM', vo.outputs["Distance"], v=0.07) if False else vo.outputs["Distance"], v=9.0))
        crack = math_('MAXIMUM', crack, v=0.0); crack = math_('MULTIPLY', crack, v=0.45)
        base = mix_(crack, base, col_((0.02, 0.02, 0.02)))
        moss_f = math_('MULTIPLY', math_('MULTIPLY', cav, v=1.6), math_('MAXIMUM', math_('SUBTRACT', fine, v=0.35), v=0.0), None) if False else math_('MULTIPLY', math_('MULTIPLY', cav, v=1.3), math_('MULTIPLY', math_('SUBTRACT', big, v=0.3), v=2.5))
        base = mix_(math_('MINIMUM', moss_f, v=0.85), base, col_((0.05, 0.1, 0.025)))
        base = mix_(math_('MULTIPLY', wear, v=2.0), base, col_(tuple(min(1, c * 1.8) for c in light)))
        hb = math_('ADD', math_('MULTIPLY', mid, v=0.6), math_('MULTIPLY', fine, v=0.4))
        rough_f = math_('ADD', math_('MULTIPLY', mid, v=0.25), v=0.7)
    elif kind == 'Bone':
        ridge = noise_(scale * 1.2, 2, 0.5, (1.0, 1.0, 5.0))
        base = ramp_(math_('ADD', math_('MULTIPLY', big, v=0.7), math_('MULTIPLY', ridge, v=0.4)),
                     [(0.2, (0.46, 0.36, 0.22)), (0.5, (0.80, 0.72, 0.55)), (0.85, (0.93, 0.89, 0.76))])
        base = mix_(math_('MULTIPLY', cav, v=1.1), base, col_((0.2, 0.12, 0.05)))                      # stained crevices
        base = mix_(math_('MULTIPLY', wear, v=1.2), base, col_((0.95, 0.92, 0.84)))
        hb = math_('ADD', math_('MULTIPLY', ridge, v=0.7), math_('MULTIPLY', fine, v=0.3))
        rough_f = math_('ADD', math_('MULTIPLY', mid, v=0.2), v=0.42)
    elif kind == 'Timber':
        grain = noise_(scale * 3.0, 2, 0.5, (14.0, 14.0, 1.0))                                           # long streaks (along local z)
        wv = n.new("ShaderNodeTexWave"); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs["Scale"].default_value = scale * 2.2; wv.inputs["Distortion"].default_value = 6.0
        link(objc.outputs["Object"], wv.inputs["Vector"])
        base = ramp_(math_('ADD', math_('MULTIPLY', grain, v=0.6), math_('MULTIPLY', wv.outputs["Fac"], v=0.4)),
                     [(0.25, dark), (0.55, tuple(0.5 * (a + b) for a, b in zip(dark, light))), (0.9, light)])
        silver = math_('MULTIPLY', math_('ADD', math_('MULTIPLY', wear, v=1.6), math_('MULTIPLY', big, v=0.9)), v=1.1)
        base = mix_(math_('MINIMUM', silver, v=0.8), base, col_((0.24, 0.225, 0.2)))
        base = mix_(math_('MULTIPLY', grain, v=0.5), base, col_((0.35, 0.3, 0.25)), 'MULTIPLY')
        hb = math_('ADD', math_('MULTIPLY', grain, v=0.8), math_('MULTIPLY', fine, v=0.2))
        rough_f = math_('ADD', math_('MULTIPLY', mid, v=0.2), v=0.65)
    else:                                                                                              # Roof
        tile = noise_(scale * 4.0, 3)
        base = ramp_(math_('ADD', math_('MULTIPLY', big, v=0.5), math_('MULTIPLY', tile, v=0.5)),
                     [(0.2, dark), (0.5, tuple(0.5 * (a + b) for a, b in zip(dark, light))), (0.9, light)])
        lich = math_('MULTIPLY', math_('MAXIMUM', math_('SUBTRACT', mid, v=0.5), v=0.0), v=3.0)
        base = mix_(math_('MINIMUM', lich, v=0.5), base, col_((0.18, 0.2, 0.08)))
        hb = math_('ADD', math_('MULTIPLY', tile, v=0.5), math_('MULTIPLY', fine, v=0.5))
        rough_f = math_('ADD', math_('MULTIPLY', mid, v=0.2), v=0.72)
    shade = n.new("ShaderNodeCombineColor")
    ao = math_('ADD', math_('MULTIPLY', occ, v=0.7), v=0.3)
    for i in range(3): link(ao, shade.inputs[i])
    base = mix_(1.0, base, shade.outputs["Color"], 'MULTIPLY')
    sootc = n.new("ShaderNodeCombineColor")
    sf = math_('ADD', math_('MULTIPLY', soot, v=-0.6), v=1.0)
    for i in range(3): link(sf, sootc.inputs[i])
    base = mix_(1.0, base, sootc.outputs["Color"], 'MULTIPLY')
    link(base, bsdf.inputs["Base Color"])
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump * 1.2; bp.inputs["Distance"].default_value = 0.03
    link(hb, bp.inputs["Height"]); link(bp.outputs["Normal"], bsdf.inputs["Normal"])
    link(rough_f, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*light, 1)
    return m
