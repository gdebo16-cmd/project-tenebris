"""Vertex-colour bake (soot, edge wear, occlusion) and the preview shader that reads it."""
from lib import *


def bake_shade(ob, soot_at=None, rays=12, reach=1.1, seed=3):
    """Replace the `Col` layer with R soot, G edge wear, B occlusion+cavity, A per-part random (kept from the build)."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    for _ in range(3 if len(bm.verts) < 12000 else 0):   # more vertices on big flat faces (dense height-field pieces already have plenty)
        longs = [e for e in bm.edges if e.calc_length() > 0.32 and all(len(f.verts) == 4 for f in e.link_faces)]
        if not longs:
            break
        bmesh.ops.subdivide_edges(bm, edges=longs, cuts=1, use_grid_fill=True)
    bm.verts.index_update()
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    rnd = random.Random(seed)
    zs = [v.co.z for v in bm.verts]
    zmax = max(zs) if zs else 1.0
    ao, cav, soot = {}, {}, {}
    for v in bm.verts:
        n = v.normal
        if n.length < 1e-6:
            n = Vector((0, 0, 1))
        t1 = n.cross(Vector((0.3, 0.7, 0.2)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
        t2 = n.cross(t1)
        o = v.co + n * 0.05
        hit = 0
        for i in range(rays):
            a = 2 * math.pi * i / rays + 0.37
            e = 0.25 + 0.7 * ((i % 4) / 3.0)
            d = (t1 * math.cos(a) + t2 * math.sin(a)) * math.sqrt(1 - e * e) + n * e
            loc, _, _, dist = tree.ray_cast(o, d.normalized(), reach)
            if loc is not None:
                hit += 1 - dist / reach
        ao[v.index] = 1.0 - hit / rays
        nb = [e.other_vert(v).co for e in v.link_edges]
        if nb:
            mean = sum(nb, Vector()) / len(nb)
            cav[v.index] = (mean - v.co).dot(n)            # > 0 : convex edge / peak  (neighbours lie below)
        else:
            cav[v.index] = 0.0
        # soot: rises towards the ceiling, collects round the hearth
        s = 0.12 + 0.5 * max(0.0, (v.co.z - 1.6) / max(zmax - 1.6, 1.0)) if zmax > 2.0 else 0.1 + 0.2 * (1 - ao[v.index])
        if soot_at is not None:
            d = (Vector((v.co.x, v.co.y, 0)) - Vector((soot_at[0], soot_at[1], 0))).length
            s += 0.5 * max(0.0, 1 - d / soot_at[2]) * (0.5 + 0.5 * min(1, v.co.z / 1.5))
        soot[v.index] = min(1.0, s )
    for _ in range(2):                                   # smooth the vertex values over neighbours
        for d in (ao, cav, soot):
            new = {}
            for v in bm.verts:
                nb = [d[e.other_vert(v).index] for e in v.link_edges]
                new[v.index] = 0.5 * d[v.index] + 0.5 * (sum(nb) / len(nb)) if nb else d[v.index]
            d.update(new)
    col = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
    for f in bm.faces:
        for l in f.loops:
            i = l.vert.index
            a = l[col][0]                                   # per-part random from the build
            g = max(0.0, min(1.0, -cav[i] * 16.0))                 # convex edges and arrises: worn
            deep = max(0.0, min(0.7, cav[i] * 45.0))               # concave joints and creases: darker
            l[col] = (soot[i], g, (0.25 + 0.75 * ao[i]) * (1 - deep), a)
    bm.to_mesh(me)
    bm.free()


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


def _retexture(m, kind, dark, light):
    """Replace the plain noise base of a preview material with a richer stone or wood pattern (our own procedural texture)."""
    n, L = m.node_tree.nodes, m.node_tree.links
    bsdf = n["Principled BSDF"]
    mix1 = [x for x in n if x.type == 'MIX' and x.blend_type == 'MULTIPLY'][0]
    bump = [x for x in n if x.type == 'BUMP'][0]
    geo = n.new("ShaderNodeNewGeometry")
    N = lambda t: n.new(t)
    def noise(scale, detail=6, rough=0.55, vec=None, w=None):
        t = N("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = detail; t.inputs["Roughness"].default_value = rough
        L.new(vec or geo.outputs["Position"], t.inputs["Vector"]); return t
    def ramp(fac, pts):
        r = N("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = pts[0][0], (*pts[0][1], 1)
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = pts[-1][0], (*pts[-1][1], 1)
        for p, c in pts[1:-1]:
            e = r.color_ramp.elements.new(p); e.color = (*c, 1)
        L.new(fac, r.inputs["Fac"]); return r
    def mixc(a, b, f, kind='MIX'):
        x = N("ShaderNodeMix"); x.data_type = 'RGBA'; x.blend_type = kind
        if isinstance(f, float): x.inputs[0].default_value = f
        else: L.new(f, x.inputs[0])
        L.new(a, x.inputs[6]); L.new(b, x.inputs[7]); return x.outputs[2]
    def mth(op, a, b=None, clamp=False):
        x = N("ShaderNodeMath"); x.operation = op; x.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: L.new(v, x.inputs[i])
        return x.outputs[0]
    d, l = dark, light
    if kind == 'stone':
        big = noise(1.3, 3); mid = noise(7, 7, 0.6); fine = noise(55, 4, 0.7)
        # stone-to-stone cool/warm drift and mottling
        warm = (min(1, l[0] * 1.12), l[1], l[2] * 0.82); cool = (l[0] * 0.86, l[1] * 0.95, min(1, l[2] * 1.12))
        tint = ramp(big.outputs["Fac"], [(0.35, cool), (0.65, warm)])
        body = ramp(mid.outputs["Fac"], [(0.25, d), (0.45, [x * 0.55 + y * 0.45 for x, y in zip(d, l)]), (0.7, l)])
        c = mixc(body.outputs["Color"], tint.outputs["Color"], 0.35, 'MULTIPLY')
        spk = ramp(fine.outputs["Fac"], [(0.4, (0.8, 0.8, 0.8)), (0.7, (1.12, 1.1, 1.05))])
        c = mixc(c, spk.outputs["Color"], 0.6, 'MULTIPLY')
        # strata: faint horizontal bedding bands bent by noise
        wv = N("ShaderNodeTexWave"); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs["Scale"].default_value = 9; wv.inputs["Distortion"].default_value = 5; wv.inputs["Detail"].default_value = 3
        L.new(geo.outputs["Position"], wv.inputs["Vector"])
        st = ramp(wv.outputs["Fac"], [(0.3, (0.82, 0.8, 0.78)), (0.7, (1.06, 1.05, 1.03))])
        c = mixc(c, st.outputs["Color"], 0.5, 'MULTIPLY')
        # crazing + pits
        vr = N("ShaderNodeTexVoronoi"); vr.feature = 'DISTANCE_TO_EDGE'; vr.inputs["Scale"].default_value = 11
        L.new(geo.outputs["Position"], vr.inputs["Vector"])
        crack = ramp(vr.outputs["Distance"], [(0.0, (0.55, 0.55, 0.55)), (0.04, (1, 1, 1))])
        c = mixc(c, crack.outputs["Color"], 0.5, 'MULTIPLY')
        L.new(c, mix1.inputs[6])
        h = mth('ADD', mth('MULTIPLY', mid.outputs["Fac"], 0.55), mth('MULTIPLY', fine.outputs["Fac"], 0.45))
        h = mth('MULTIPLY', mth('ADD', h, mth('MULTIPLY', vr.outputs["Distance"], 0.8)), 1.0)
        L.new(h, bump.inputs["Height"])
        rr = ramp(fine.outputs["Fac"], [(0.3, (0.78, 0.78, 0.78)), (0.7, (1, 1, 1))])
        L.new(rr.outputs["Color"], bsdf.inputs["Roughness"])
    else:   # wood: grain runs along the piece's long axis (per-object attrs gx, gy, gz set at render time)
        pos = N("ShaderNodeVectorMath"); pos.operation = 'MULTIPLY'
        L.new(geo.outputs["Position"], pos.inputs[0])
        stretch = N("ShaderNodeCombineXYZ")
        for i, ax in enumerate("xyz"):
            at = N("ShaderNodeAttribute"); at.attribute_type = 'OBJECT'; at.attribute_name = 'g' + ax
            L.new(mth('ADD', 1.0, mth('MULTIPLY', at.outputs["Fac"], -0.93)), stretch.inputs[i])   # 1 across, 0.07 along: long streaks
        L.new(stretch.outputs["Vector"], pos.inputs[1])
        warp = noise(3.0, 3, 0.5, pos.outputs["Vector"])
        wv = N("ShaderNodeTexWave"); wv.wave_type = 'RINGS'; wv.rings_direction = 'SPHERICAL'; wv.inputs["Scale"].default_value = 14; wv.inputs["Distortion"].default_value = 9; wv.inputs["Detail"].default_value = 2
        L.new(pos.outputs["Vector"], wv.inputs["Vector"])
        fib = noise(60, 4, 0.7, pos.outputs["Vector"]); pore = noise(240, 2, 0.5, pos.outputs["Vector"])
        ring = mth('ADD', mth('MULTIPLY', wv.outputs["Fac"], 0.55), mth('MULTIPLY', fib.outputs["Fac"], 0.45))
        mn = [(0.2, d), (0.5, [x * 0.6 + y * 0.4 for x, y in zip(d, l)]), (0.8, l)]
        c = ramp(ring, mn).outputs["Color"]
        pr = ramp(pore.outputs["Fac"], [(0.35, (0.72, 0.7, 0.68)), (0.6, (1, 1, 1))])
        c = mixc(c, pr.outputs["Color"], 0.8, 'MULTIPLY')
        plank = ramp(warp.outputs["Fac"], [(0.3, (0.85, 0.82, 0.8)), (0.7, (1.1, 1.06, 1.0))])
        c = mixc(c, plank.outputs["Color"], 0.6, 'MULTIPLY')
        L.new(c, mix1.inputs[6])
        L.new(mth('ADD', mth('MULTIPLY', ring, 0.6), mth('MULTIPLY', pore.outputs["Fac"], 0.3)), bump.inputs["Height"])
        rr = ramp(fib.outputs["Fac"], [(0.3, (0.55, 0.55, 0.55)), (0.7, (0.8, 0.8, 0.8))])
        L.new(rr.outputs["Color"], bsdf.inputs["Roughness"])
    bump.inputs["Strength"].default_value = 0.6 if kind == 'stone' else 0.45
    bump.inputs["Distance"].default_value = 0.03


def get_mats():
    out = []
    for k in MAT_ORDER:
        m = mk_interior_material(MATS[k][0], *MATS[k][1:])
        if k in ('stone', 'wall', 'floor'):
            _retexture(m, 'stone', MATS[k][1], MATS[k][2])
        elif k == 'timber':
            _retexture(m, 'wood', MATS[k][1], MATS[k][2])
        out.append(m)
    return out
