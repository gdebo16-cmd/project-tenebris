"""Shading pass: bake what Unreal needs into the vertex colours of every piece.

Vertex colour "Col" after this pass (all 0..1):
    R = grime   (low on the piece, plus noise)          -> dirt, damp, moss
    G = edges   (how convex: worn, sun-bleached edges)   -> lighten / desaturate
    B = AO      (baked ambient occlusion, 1 = open)      -> dark grooves in carving, gaps between boards
    A = random  (one value per board / shingle / stone)  -> colour variation from piece to piece
The Unreal master material reads these four channels; the preview shaders here do the same.
"""
import bpy
import numpy as np

AO_SAMPLES = 24
AO_DISTANCE = 45.0   # cm


def _mesh_arrays(me):
    nv = len(me.vertices)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    no = np.empty(nv * 3, np.float32); me.vertices.foreach_get("normal", no); no = no.reshape(-1, 3)
    ed = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
    return co, no, ed


def _neighbour_mean(val, ed, nv):
    s = np.zeros(nv, np.float64); c = np.zeros(nv, np.float64)
    np.add.at(s, ed[:, 0], val[ed[:, 1]]); np.add.at(s, ed[:, 1], val[ed[:, 0]])
    np.add.at(c, ed[:, 0], 1); np.add.at(c, ed[:, 1], 1)
    return np.where(c > 0, s / np.maximum(c, 1), val)


def convexity(co, no, ed):
    """Per vertex: >0 where the surface bends away (edges, ridges), <0 in grooves."""
    nv = len(co)
    d = co[ed[:, 1]] - co[ed[:, 0]]
    L = np.linalg.norm(d, axis=1) + 1e-6
    a = np.einsum("ij,ij->i", no[ed[:, 0]], d) / L      # neighbour j seen from i
    b = -np.einsum("ij,ij->i", no[ed[:, 1]], d) / L     # neighbour i seen from j
    s = np.zeros(nv); c = np.zeros(nv)
    np.add.at(s, ed[:, 0], a); np.add.at(s, ed[:, 1], b)
    np.add.at(c, ed[:, 0], 1); np.add.at(c, ed[:, 1], 1)
    cur = -s / np.maximum(c, 1)
    out = cur.copy()
    sm = cur
    for _ in range(3):                                   # a little wider than one ring
        sm = _neighbour_mean(sm, ed, nv)
    return 0.6 * out + 0.4 * sm


def components(ed, nv):
    """Label connected parts (each board, shingle, stone) by min-label propagation."""
    lab = np.arange(nv)
    if len(ed) == 0:
        return lab
    for _ in range(4000):
        m = np.minimum(lab[ed[:, 0]], lab[ed[:, 1]])
        new = lab.copy()
        np.minimum.at(new, ed[:, 0], m); np.minimum.at(new, ed[:, 1], m)
        new = new[new]                                   # pointer jumping speeds it up
        if np.array_equal(new, lab):
            break
        lab = new
    return lab


def bake_ao(me):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = AO_SAMPLES
    if sc.world is None:
        sc.world = bpy.data.worlds.new("bake_world")
    sc.world.light_settings.distance = AO_DISTANCE
    ob = bpy.data.objects.new("_bake", me)
    sc.collection.objects.link(ob)
    attr = me.color_attributes.get("AO") or me.color_attributes.new("AO", "FLOAT_COLOR", "POINT")
    me.color_attributes.active_color = attr
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS", margin=0)
    ao = np.empty(len(me.vertices) * 4, np.float32); attr.data.foreach_get("color", ao)
    ao = ao.reshape(-1, 4)[:, 0].astype(np.float64)
    me.color_attributes.remove(attr)
    sc.collection.objects.unlink(ob); bpy.data.objects.remove(ob)
    return ao


def shade(me, seed=0.0):
    co, no, ed = _mesh_arrays(me)
    nv = len(co)
    ao = bake_ao(me)
    ao = _neighbour_mean(ao, ed, nv)                     # take the sampling noise out
    cv = convexity(co, no, ed)
    edge = np.clip((cv - 0.04) * 3.0, 0.0, 1.0)
    cavity = np.clip((-cv - 0.02) * 3.0, 0.0, 1.0)
    ao = ao * (1.0 - 0.65 * cavity)
    lab = components(ed, nv)
    rnd = (np.sin(lab.astype(np.float64) * 12.9898 + seed * 78.233) * 43758.5453) % 1.0
    # write into the corner colour layer "Col" (R grime already there)
    col = me.color_attributes.get("Col")
    nl = len(me.loops)
    lv = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lv)
    c = np.empty(nl * 4, np.float32); col.data.foreach_get("color", c); c = c.reshape(-1, 4)
    grime = c[:, 0].copy()
    # grooves collect grime too
    grime = np.clip(grime + 0.35 * (1.0 - ao[lv]), 0, 1)
    c[:, 0] = grime
    c[:, 1] = edge[lv]
    c[:, 2] = ao[lv]
    c[:, 3] = rnd[lv]
    col.data.foreach_set("color", c.ravel())
    return {"ao_min": float(ao.min()), "parts": int(len(np.unique(lab)))}


# ------------------------------------------------------------------ preview shaders that read the four channels
def _layers(nt, base, *, var=(0.012, 0.15, 0.22), edge_col=(0.78, 0.58, 0.34, 1), edge_amt=0.25,
            cav_col=(0.035, 0.018, 0.008, 1), cav_pow=2.2, grime_col=(0.50, 0.42, 0.32, 1), grime_amt=0.4,
            moss=0.0, moss_col=(0.10, 0.15, 0.04, 1)):
    """Take a base colour socket and add: per-part variation (A), worn edges (G), AO cavities (B),
    grime (R) and optional moss on upward faces. Returns the final colour socket."""
    N, L = nt.nodes.new, nt.links.new
    vc = N("ShaderNodeVertexColor"); vc.layer_name = "Col"
    sep = N("ShaderNodeSeparateColor"); L(vc.outputs["Color"], sep.inputs["Color"])
    R, G, B, A = sep.outputs["Red"], sep.outputs["Green"], sep.outputs["Blue"], vc.outputs["Alpha"]

    def mrange(src, lo, hi):
        m = N("ShaderNodeMapRange"); m.inputs["To Min"].default_value = lo; m.inputs["To Max"].default_value = hi
        L(src, m.inputs["Value"]); return m.outputs["Result"]

    def mix(a, b, fac, mode="MIX"):
        m = N("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = mode
        if isinstance(a, tuple): m.inputs["A"].default_value = a
        else: L(a, m.inputs["A"])
        if isinstance(b, tuple): m.inputs["B"].default_value = b
        else: L(b, m.inputs["B"])
        if isinstance(fac, float): m.inputs["Factor"].default_value = fac
        else: L(fac, m.inputs["Factor"])
        return m.outputs["Result"]

    def math(op, a, b=None):
        m = N("ShaderNodeMath"); m.operation = op
        if isinstance(a, float): m.inputs[0].default_value = a
        else: L(a, m.inputs[0])
        if b is not None:
            if isinstance(b, float): m.inputs[1].default_value = b
            else: L(b, m.inputs[1])
        return m.outputs[0]

    hs = N("ShaderNodeHueSaturation"); L(base, hs.inputs["Color"])
    L(mrange(A, 0.5 - var[0], 0.5 + var[0]), hs.inputs["Hue"])
    L(mrange(A, 1.0 - var[1], 1.0 + var[1]), hs.inputs["Saturation"])
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.02; nz.inputs["Detail"].default_value = 2
    tc = N("ShaderNodeTexCoord"); L(tc.outputs["Object"], nz.inputs["Vector"])
    val = math("ADD", mrange(A, 1.0 - var[2], 1.0 + var[2]), mrange(nz.outputs["Fac"], -0.12, 0.12))
    L(val, hs.inputs["Value"])
    c = hs.outputs["Color"]
    # worn edges: lighter, greyer
    c = mix(c, edge_col, math("MULTIPLY", G, edge_amt))
    # grime
    c = mix(c, mix(c, grime_col, 1.0, "MULTIPLY"), math("MULTIPLY", R, grime_amt))
    # moss on upward, dirty, open faces
    if moss > 0:
        geo = N("ShaderNodeNewGeometry")
        sepn = N("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sepn.inputs["Vector"])
        up = mrange(sepn.outputs["Z"], 0.0, 1.0)
        mn = N("ShaderNodeTexNoise"); mn.inputs["Scale"].default_value = 0.012; mn.inputs["Detail"].default_value = 6
        L(tc.outputs["Object"], mn.inputs["Vector"])
        patch = N("ShaderNodeMapRange"); patch.inputs["From Min"].default_value = 0.48; patch.inputs["From Max"].default_value = 0.62
        L(mn.outputs["Fac"], patch.inputs["Value"])
        f = math("MULTIPLY", math("MULTIPLY", up, patch.outputs["Result"]), math("ADD", R, 0.25))
        c = mix(c, moss_col, math("MINIMUM", math("MULTIPLY", f, moss), 0.85))
    # AO cavities: strong, painterly
    cav = math("POWER", B, cav_pow)
    c = mix(mix(c, cav_col, 1.0, "MULTIPLY"), c, cav)
    return c, G


def wood(name, dark, light, rough=0.72, moss=0.0, ring=8.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputMaterial"); bsdf = N("ShaderNodeBsdfPrincipled")
    tc = N("ShaderNodeTexCoord")
    mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.0, 70.0, 1.0)
    grain = N("ShaderNodeTexNoise"); grain.inputs["Scale"].default_value = 2.0; grain.inputs["Detail"].default_value = 10; grain.inputs["Distortion"].default_value = 0.4
    mp2 = N("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (0.25, 1.0, 1.0)
    wave = N("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = ring; wave.inputs["Distortion"].default_value = 6; wave.inputs["Detail"].default_value = 4
    mx = N("ShaderNodeMix"); mx.data_type = "FLOAT"; mx.inputs[0].default_value = 0.25
    ramp = N("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = dark; ramp.color_ramp.elements[1].color = light
    ramp.color_ramp.elements[0].position = 0.25; ramp.color_ramp.elements[1].position = 0.8
    L(tc.outputs["UV"], mp.inputs["Vector"]); L(mp.outputs["Vector"], grain.inputs["Vector"])
    L(tc.outputs["UV"], mp2.inputs["Vector"]); L(mp2.outputs["Vector"], wave.inputs["Vector"])
    L(grain.outputs["Fac"], mx.inputs[2]); L(wave.outputs["Fac"], mx.inputs[3]); L(mx.outputs[0], ramp.inputs["Fac"])
    c, G = _layers(nt, ramp.outputs["Color"], moss=moss)
    L(c, bsdf.inputs["Base Color"])
    bump = N("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.002
    L(mx.outputs[0], bump.inputs["Height"]); L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def stone(name, dark, light):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputMaterial"); bsdf = N("ShaderNodeBsdfPrincipled"); tc = N("ShaderNodeTexCoord")
    n1 = N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.08; n1.inputs["Detail"].default_value = 12; n1.inputs["Roughness"].default_value = 0.65
    n2 = N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 0.6; n2.inputs["Detail"].default_value = 8
    vor = N("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 0.35
    mx = N("ShaderNodeMix"); mx.data_type = "FLOAT"; mx.inputs[0].default_value = 0.35
    ramp = N("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = dark; ramp.color_ramp.elements[1].color = light
    for x in (n1, n2, vor): L(tc.outputs["Object"], x.inputs["Vector"])
    L(n1.outputs["Fac"], mx.inputs[2]); L(vor.outputs["Distance"], mx.inputs[3]); L(mx.outputs[0], ramp.inputs["Fac"])
    c, G = _layers(nt, ramp.outputs["Color"], var=(0.03, 0.3, 0.3), edge_col=(0.70, 0.68, 0.62, 1), edge_amt=0.35,
                   cav_col=(0.04, 0.04, 0.035, 1), cav_pow=1.3, moss=0.9, moss_col=(0.14, 0.17, 0.06, 1))
    L(c, bsdf.inputs["Base Color"])
    bump = N("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.01
    L(n2.outputs["Fac"], bump.inputs["Height"]); L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.88
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def flat(name, dark, light, rough=0.6, metal=0.0, scale=0.15, edge_col=(0.6, 0.55, 0.45, 1), edge_amt=0.45, var=(0.02, 0.15, 0.2)):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputMaterial"); bsdf = N("ShaderNodeBsdfPrincipled"); tc = N("ShaderNodeTexCoord")
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 8
    ramp = N("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = dark; ramp.color_ramp.elements[1].color = light
    L(tc.outputs["Object"], nz.inputs["Vector"]); L(nz.outputs["Fac"], ramp.inputs["Fac"])
    c, G = _layers(nt, ramp.outputs["Color"], var=var, edge_col=edge_col, edge_amt=edge_amt)
    L(c, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough; bsdf.inputs["Metallic"].default_value = metal
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def preview_materials():
    wood("M_Uron_Wall", (0.30, 0.15, 0.05, 1), (0.62, 0.38, 0.13, 1))
    wood("M_Uron_Timber", (0.10, 0.045, 0.018, 1), (0.34, 0.18, 0.07, 1))
    wood("M_Uron_Roof", (0.20, 0.05, 0.025, 1), (0.48, 0.15, 0.06, 1), rough=0.8, moss=1.0)
    stone("M_Uron_Stone", (0.16, 0.16, 0.17, 1), (0.40, 0.39, 0.36, 1))
    flat("M_Uron_Iron", (0.03, 0.03, 0.032, 1), (0.10, 0.09, 0.09, 1), rough=0.45, metal=0.85, scale=0.2,
         edge_col=(0.45, 0.45, 0.47, 1), edge_amt=0.7)
    flat("M_Uron_Paint", (0.33, 0.04, 0.03, 1), (0.55, 0.08, 0.05, 1), rough=0.65, edge_col=(0.40, 0.25, 0.12, 1), edge_amt=0.75)
    flat("M_Uron_Cloth", (0.55, 0.50, 0.40, 1), (0.82, 0.76, 0.64, 1), rough=0.95, scale=0.05, edge_amt=0.15)
