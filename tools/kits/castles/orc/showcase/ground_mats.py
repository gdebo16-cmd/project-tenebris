"""Detailed procedural ground for the hill town: lanes of individually shaped cobbles, trodden earth with pebbles, grass, and ashlar
pads, blended by a smooth class mask (ground_mask.png: R lane, G grass, B stone pad) so no detail is limited by the map's resolution.
(Stand-in look; Unreal swaps in real scanned materials. World metres drive every pattern.)"""
import bpy


def _nodes(m):
    m.use_nodes = True
    return m.node_tree.nodes, m.node_tree.links.new


def mk_hill_ground(mask_png):
    m = bpy.data.materials.new('HillGround')
    n, L = _nodes(m)
    bs = n['Principled BSDF']
    co = n.new('ShaderNodeTexCoord')

    def M(op, a, b=None, v=None):
        x = n.new('ShaderNodeMath'); x.operation = op
        if isinstance(a, float): x.inputs[0].default_value = a
        else: L(a, x.inputs[0])
        if b is not None: L(b, x.inputs[1])
        elif v is not None: x.inputs[1].default_value = v
        return x.outputs[0]

    def mix(f, a, b, blend='MIX'):
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = blend
        if isinstance(f, float): x.inputs[0].default_value = f
        else: L(f, x.inputs[0])
        L(a, x.inputs[6]); L(b, x.inputs[7])
        return x.outputs[2]

    def noise(sc, det=6, rough=0.55):
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = sc; t.inputs['Detail'].default_value = det; t.inputs['Roughness'].default_value = rough
        L(co.outputs['Object'], t.inputs['Vector'])
        return t.outputs['Fac']

    def ramp(f, stops):
        r = n.new('ShaderNodeValToRGB')
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = stops[0][0], (*stops[0][1], 1)
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
        for p, c in stops[1:-1]:
            e = r.color_ramp.elements.new(p); e.color = (*c, 1)
        L(f, r.inputs['Fac'])
        return r.outputs['Color']

    def vor(sc, feature='F1', rnd=1.0):
        v = n.new('ShaderNodeTexVoronoi'); v.feature = feature; v.inputs['Scale'].default_value = sc; v.inputs['Randomness'].default_value = rnd
        L(co.outputs['Object'], v.inputs['Vector'])
        return v

    def rgb(c):
        r = n.new('ShaderNodeRGB'); r.outputs[0].default_value = (*c, 1)
        return r.outputs[0]

    # masks (smooth)
    img = n.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(mask_png); img.interpolation = 'Cubic'; img.extension = 'EXTEND'
    img.image.colorspace_settings.name = 'Non-Color'
    sep = n.new('ShaderNodeSeparateColor'); L(img.outputs['Color'], sep.inputs['Color'])
    road, grass, pad = sep.outputs['Red'], sep.outputs['Green'], sep.outputs['Blue']
    # cobbles: random colour per stone, deep joints, domed tops
    vc = vor(2.7, 'F1'); ve = vor(2.7, 'DISTANCE_TO_EDGE')
    cell = n.new('ShaderNodeSeparateColor'); L(vc.outputs['Color'], cell.inputs['Color'])
    stone_col = mix(M('MULTIPLY', cell.outputs['Red'], v=0.9), rgb((0.18, 0.16, 0.13)), rgb((0.46, 0.41, 0.35)))
    stone_col = mix(0.5, stone_col, ramp(noise(9, 5), [(0.3, (0.6, 0.58, 0.55)), (0.7, (1.0, 1.0, 1.0))]), 'MULTIPLY')
    joint = M('MINIMUM', M('MULTIPLY', ve.outputs['Distance'], v=11.0), v=1.0)                 # 0 in the joint, 1 on the stone
    cobble = mix(joint, rgb((0.04, 0.035, 0.03)), stone_col)
    dome = M('MINIMUM', M('MULTIPLY', ve.outputs['Distance'], v=5.0), v=1.0)
    dirt_in_lane = mix(M('MULTIPLY', M('MAXIMUM', M('SUBTRACT', noise(5, 5), v=0.45), v=0.0), v=2.2), cobble, rgb((0.16, 0.12, 0.08)))   # soil packed in the joints
    # earth: trodden brown with pebbles and wheel-rut tone
    pb = vor(11, 'F1')
    peb = M('SUBTRACT', 1.0, M('MULTIPLY', pb.outputs['Distance'], v=5.0))
    earth = ramp(M('ADD', M('MULTIPLY', noise(3.2, 7), v=0.6), M('MULTIPLY', noise(24, 3), v=0.4)), [(0.25, (0.07, 0.05, 0.035)), (0.55, (0.15, 0.115, 0.075)), (0.85, (0.24, 0.19, 0.13))])
    earth = mix(M('MULTIPLY', M('MAXIMUM', M('SUBTRACT', peb, v=0.45), v=0.0), v=0.9), earth, rgb((0.32, 0.29, 0.25)))
    # grass: patches of dry and lush, fine blade noise
    grass_c = ramp(M('ADD', M('MULTIPLY', noise(0.9, 4), v=0.5), M('MULTIPLY', noise(30, 3), v=0.5)), [(0.2, (0.05, 0.075, 0.025)), (0.5, (0.12, 0.17, 0.05)), (0.85, (0.24, 0.27, 0.10))])
    grass_c = mix(M('MULTIPLY', M('MAXIMUM', M('SUBTRACT', noise(2.2, 4), v=0.55), v=0.0), v=1.6), grass_c, rgb((0.2, 0.17, 0.08)))   # dry patches
    # stone pad: ashlar blocks
    bk = n.new('ShaderNodeTexBrick'); bk.inputs['Scale'].default_value = 1.0; bk.inputs['Brick Width'].default_value = 0.8; bk.inputs['Row Height'].default_value = 0.4
    bk.inputs['Mortar Size'].default_value = 0.018; bk.inputs['Mortar Smooth'].default_value = 0.1
    bk.inputs['Color1'].default_value = (0.27, 0.25, 0.22, 1); bk.inputs['Color2'].default_value = (0.42, 0.39, 0.34, 1); bk.inputs['Mortar'].default_value = (0.05, 0.045, 0.04, 1)
    L(co.outputs['Object'], bk.inputs['Vector'])
    ashlar = mix(0.45, bk.outputs['Color'], ramp(noise(7, 5), [(0.3, (0.55, 0.55, 0.5)), (0.7, (1.0, 1.0, 1.0))]), 'MULTIPLY')
    # blend: earth base, then grass, lane, pad on top
    base = earth
    base = mix(M('MINIMUM', M('MULTIPLY', grass, v=1.6), v=1.0), base, grass_c)
    base = mix(M('MINIMUM', M('MULTIPLY', road, v=1.6), v=1.0), base, dirt_in_lane)
    base = mix(M('MINIMUM', M('MULTIPLY', pad, v=1.6), v=1.0), base, ashlar)
    L(base, bs.inputs['Base Color'])
    # relief: domed cobbles in the lane, grassy micro bump, pebbly earth
    hgt = M('ADD', M('MULTIPLY', M('MULTIPLY', dome, road), v=1.0), M('MULTIPLY', noise(40, 3), v=0.25))
    hgt = M('ADD', hgt, M('MULTIPLY', M('MULTIPLY', peb, M('SUBTRACT', 1.0, road)), v=0.2))
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.08
    L(hgt, bp.inputs['Height']); L(bp.outputs['Normal'], bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value = 0.92
    return m


def mk_ashlar(name="Pad_Stone"):
    """Ashlar for the vertical faces of the stone pads: blocks in two staggered courses, rough chipped edges, moss low down."""
    m = bpy.data.materials.new(name)
    n, L = _nodes(m)
    bs = n['Principled BSDF']
    co = n.new('ShaderNodeTexCoord')
    sp = n.new('ShaderNodeSeparateXYZ'); L(co.outputs['Object'], sp.inputs['Vector'])
    add = n.new('ShaderNodeMath'); add.operation = 'ADD'; L(sp.outputs['X'], add.inputs[0]); L(sp.outputs['Y'], add.inputs[1])
    cmb = n.new('ShaderNodeCombineXYZ'); L(add.outputs[0], cmb.inputs['X']); L(sp.outputs['Z'], cmb.inputs['Y'])
    bk = n.new('ShaderNodeTexBrick'); bk.inputs['Brick Width'].default_value = 0.9; bk.inputs['Row Height'].default_value = 0.45
    bk.inputs['Mortar Size'].default_value = 0.02; bk.inputs['Mortar Smooth'].default_value = 0.15
    bk.inputs['Color1'].default_value = (0.25, 0.235, 0.21, 1); bk.inputs['Color2'].default_value = (0.43, 0.40, 0.35, 1); bk.inputs['Mortar'].default_value = (0.04, 0.038, 0.034, 1)
    L(cmb.outputs[0], bk.inputs['Vector'])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 8; L(co.outputs['Object'], nz.inputs['Vector'])
    mu = n.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 0.6
    L(bk.outputs['Color'], mu.inputs[6])
    r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (0.45, 0.45, 0.42, 1); r.color_ramp.elements[1].color = (1, 1, 1, 1); L(nz.outputs['Fac'], r.inputs['Fac'])
    L(r.outputs['Color'], mu.inputs[7]); L(mu.outputs[2], bs.inputs['Base Color'])
    bm = n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 1.2; bm.inputs['Distance'].default_value = 0.05
    mm = n.new('ShaderNodeMath'); mm.operation = 'ADD'; L(bk.outputs['Fac'], mm.inputs[0]); L(nz.outputs['Fac'], mm.inputs[1]); mm.inputs[1].default_value = 0.0
    L(bk.outputs['Fac'], bm.inputs['Height']); L(bm.outputs['Normal'], bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value = 0.9
    return m
