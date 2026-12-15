"""Sculpted detail for the Uron kit: carved relief panels made from height maps (knotwork plaits and
scrollwork), sculpted wood grain on timbers, and our own procedural materials (no outside textures).

A relief panel is a dense grid pushed out by a height map, so carving reads as cut wood with
rounded strands, a centre groove on every strand (as on real Norse carving), crossings that go
over and under, and a chiselled background.
"""
import math, random
import numpy as np
from mathutils import Vector as V
import bpy

PX = 0.5   # cm per height-map pixel


# ------------------------------------------------------------------ height maps
class HMap:
    def __init__(s, w_cm, h_cm, seed=1):
        s.w, s.h = int(w_cm / PX), int(h_cm / PX)
        s.H = np.zeros((s.h, s.w), np.float32)
        s.rnd = np.random.default_rng(seed)

    def stroke(s, pts, width, height=1.6, level=None, groove=0.35):
        """Draw a rounded carved strand along pts [(x_cm, y_cm)], optional per-point level (cm) for over/under."""
        P = np.array(pts, np.float32) / PX
        L = np.zeros(len(P), np.float32) if level is None else np.array(level, np.float32)
        wpx = width / PX
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            x0 = int(max(min(a[0], b[0]) - wpx - 2, 0)); x1 = int(min(max(a[0], b[0]) + wpx + 2, s.w))
            y0 = int(max(min(a[1], b[1]) - wpx - 2, 0)); y1 = int(min(max(a[1], b[1]) + wpx + 2, s.h))
            if x1 <= x0 or y1 <= y0:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            ab = b - a
            l2 = float(ab @ ab) or 1e-6
            t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / l2, 0, 1)
            dx = xx - (a[0] + t * ab[0]); dy = yy - (a[1] + t * ab[1])
            d = np.sqrt(dx * dx + dy * dy) / wpx
            lev = L[i] + t * (L[i + 1] - L[i])
            prof = np.sqrt(np.clip(1 - d * d, 0, 1)) ** 0.7 * height
            if groove:
                prof -= groove * np.exp(-(d / 0.16) ** 2) * (prof > 0)
            val = np.where(d < 1, prof + lev, -1e3)
            # a carved strand cuts a little gap around itself where it passes over another
            edge = np.where((d >= 1) & (d < 1.35), lev + height * 0.55, -1e3)
            sub = s.H[y0:y1, x0:x1]
            over = val > sub
            sub[over] = val[over]
            cut = (edge > sub) & (sub > 0.2) & (val < -1)
            sub[cut] = np.maximum(sub[cut] - 0.6, 0.0)

    def chisel(s, amount=0.12):
        """Tool marks on the background: little flat scoops."""
        from PIL import Image
        n0 = s.rnd.normal(0, 1, (s.h // 5 + 2, s.w // 5 + 2)).astype(np.float32)
        n = np.asarray(Image.fromarray(n0, mode="F").resize((s.w, s.h), Image.BICUBIC), np.float32)
        bg = s.H < 0.05
        s.H[bg] += n[bg] * amount - amount
        return s

    def border(s, inset=1.2, height=1.4):
        """A raised frame round the panel."""
        k = int(inset / PX)
        s.H[:k, :] = np.maximum(s.H[:k, :], height); s.H[-k:, :] = np.maximum(s.H[-k:, :], height)
        s.H[:, :k] = np.maximum(s.H[:, :k], height); s.H[:, -k:] = np.maximum(s.H[:, -k:], height)
        return s

    def sample(s, x_cm, y_cm):
        i = min(max(int(y_cm / PX), 0), s.h - 1)
        j = min(max(int(x_cm / PX), 0), s.w - 1)
        return float(s.H[i, j])


def plait(w_cm, h_cm, strands=2, lam=None, width=None, seed=1, depth=1.9):
    """True knotwork band: strands bounce between the borders and cross on a regular lattice,
    going over at one crossing and under at the next (the level follows the strand's direction)."""
    hm = HMap(w_cm, h_cm, seed)
    m = 2.4
    N = max(2, strands)
    width = width or h_cm / (N * 3.3 + 1.0)
    Hb = h_cm - 2 * m - 2 * width * 0.9          # travel between the borders
    P = (lam or Hb * 2.2)                          # one up-and-down
    s_cross = P / (2 * N)
    n = int(w_cm / 0.8)
    for i in range(N):
        pts, lev = [], []
        for k in range(n + 1):
            x = w_cm * k / n
            t = (x + i * P / N) / P
            raw = math.asin(0.985 * math.sin(2 * math.pi * t)) / math.asin(0.985)
            y = h_cm / 2 + raw * Hb / 2
            dirv = math.cos(2 * math.pi * t)            # +1 rising, -1 falling, 0 at the turns
            dirv = max(-1.0, min(1.0, dirv * 3.0))
            lev.append(0.8 * dirv * math.cos(math.pi * (x - P / 4) / s_cross))
            pts.append((x, y))
        hm.stroke(pts, width, depth, lev, groove=0.4)
    return hm.chisel().border(1.4, 1.5)


def _spiral(cx, cy, r0, turns, sgn, start, n=60, shrink=0.85):
    pts = []
    for i in range(n + 1):
        t = i / n
        a = start + sgn * t * turns * 2 * math.pi
        r = r0 * (1 - shrink * t)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def scroll_panel(w_cm, h_cm, seed=3, depth=2.2):
    """Acanthus-like scrollwork: a wavy stem along the panel throwing off curling tendrils and leaves,
    mirrored so it reads as one carved composition."""
    hm = HMap(w_cm, h_cm, seed)
    rr = random.Random(seed)
    half = w_cm / 2
    stem_w = h_cm * 0.07
    n = 160
    for side in (-1, 1):
        stem = []
        lev = []
        for i in range(n + 1):
            t = i / n
            x = half + side * t * (half - 4)
            y = h_cm / 2 + math.sin(t * math.pi * 3.0) * h_cm * 0.22
            stem.append((x, y)); lev.append(0.4)
        hm.stroke(stem, stem_w, depth, lev)
        for k in range(6):
            t = (k + 0.5) / 6
            x = half + side * t * (half - 4)
            up = 1 if k % 2 == 0 else -1
            y = h_cm / 2 + math.sin(t * math.pi * 3.0) * h_cm * 0.22
            r0 = h_cm * rr.uniform(0.20, 0.27)
            cy = y + up * r0 * 0.95
            sp = _spiral(x + side * r0 * 0.2, cy, r0, 1.15, side * up, -up * math.pi / 2 - (0 if side > 0 else 0), n=70, shrink=0.8)
            widths = stem_w * 0.85
            hm.stroke([(x, y)] + sp, widths, depth * 0.95, [0.6] + [0.6 - 0.4 * j / len(sp) for j in range(len(sp))])
            # a leaf lobe opposite
            lx, ly = x - side * r0 * 0.5, y - up * r0 * 0.15
            leaf = [(x, y), (lx, ly - up * r0 * 0.35), (lx - side * r0 * 0.35, ly - up * r0 * 0.1)]
            hm.stroke(leaf, stem_w * 0.6, depth * 0.8, [0.6, 0.3, 0.0])
    return hm.chisel().border(1.0, 1.0)


# ------------------------------------------------------------------ relief geometry
def relief(piece, hm, origin, ex, ey, n, w_cm, h_cm, mat, res=0.8, scale=2.0):
    """Lay a carved panel: grid over (ex, ey) from origin, pushed along n by the height map."""
    nx, ny = int(w_cm / res), int(h_cm / res)
    bm = piece.bm
    rows = []
    for j in range(ny + 1):
        row = []
        y = h_cm * j / ny
        for i in range(nx + 1):
            x = w_cm * i / nx
            d = hm.sample(x, y) * scale
            row.append(bm.verts.new(V(origin) + V(ex) * x + V(ey) * y + V(n) * (1.1 + d)))
        rows.append(row)
    for j in range(ny):
        for i in range(nx):
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            u0, u1 = i * res / 100, (i + 1) * res / 100
            v0, v1 = j * res / 100, (j + 1) * res / 100
            f = piece._face(q, mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=True)
            if f is not None:
                f.normal_update()
                if f.normal.dot(V(n)) < 0:
                    f.normal_flip()
                piece.keep.append(f)


# ------------------------------------------------------------------ procedural materials (our own)
def wood_material(name, dark, light, ring=8.0, rough=0.72, red=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    out = N("ShaderNodeOutputMaterial")
    bsdf = N("ShaderNodeBsdfPrincipled")
    tc = N("ShaderNodeTexCoord")
    mp = N("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.0, 70.0, 1.0)      # streaks run along U (the length of every timber)
    grain = N("ShaderNodeTexNoise"); grain.inputs["Scale"].default_value = 2.0; grain.inputs["Detail"].default_value = 10; grain.inputs["Distortion"].default_value = 0.4
    wave = N("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = ring; wave.inputs["Distortion"].default_value = 6; wave.inputs["Detail"].default_value = 4
    mp2 = N("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (0.25, 1.0, 1.0)
    big = N("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 1.2; big.inputs["Detail"].default_value = 3
    mix = N("ShaderNodeMix"); mix.data_type = "FLOAT"; mix.inputs[0].default_value = 0.25
    ramp = N("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = dark
    ramp.color_ramp.elements[1].color = light
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[1].position = 0.8
    hue = N("ShaderNodeHueSaturation")
    bump = N("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.002
    # vertex colour grime (R) darkens low and crevice areas
    vc = N("ShaderNodeVertexColor"); vc.layer_name = "Col"
    sep = N("ShaderNodeSeparateColor")
    grime = N("ShaderNodeMix"); grime.data_type = "RGBA"; grime.blend_type = "MULTIPLY"
    grime.inputs["B"].default_value = (0.45, 0.4, 0.35, 1)
    L = nt.links.new
    L(tc.outputs["UV"], mp.inputs["Vector"]); L(mp.outputs["Vector"], grain.inputs["Vector"])
    L(tc.outputs["UV"], mp2.inputs["Vector"]); L(mp2.outputs["Vector"], wave.inputs["Vector"])
    L(tc.outputs["UV"], big.inputs["Vector"])
    L(grain.outputs["Fac"], mix.inputs[2]); L(wave.outputs["Fac"], mix.inputs[3])
    L(mix.outputs[0], ramp.inputs["Fac"])
    L(ramp.outputs["Color"], grime.inputs["A"])
    L(vc.outputs["Color"], sep.inputs["Color"]); L(sep.outputs["Red"], grime.inputs["Factor"])
    L(grime.outputs["Result"], bsdf.inputs["Base Color"])
    L(mix.outputs[0], bump.inputs["Height"]); L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def stone_material(name, dark, light):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    out = N("ShaderNodeOutputMaterial"); bsdf = N("ShaderNodeBsdfPrincipled")
    tc = N("ShaderNodeTexCoord")
    n1 = N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.08; n1.inputs["Detail"].default_value = 12; n1.inputs["Roughness"].default_value = 0.65
    vor = N("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 0.35
    mix = N("ShaderNodeMix"); mix.data_type = "FLOAT"; mix.inputs[0].default_value = 0.35
    ramp = N("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = dark; ramp.color_ramp.elements[1].color = light
    moss = N("ShaderNodeMix"); moss.data_type = "RGBA"; moss.inputs["B"].default_value = (0.12, 0.16, 0.06, 1)
    vc = N("ShaderNodeVertexColor"); vc.layer_name = "Col"
    sep = N("ShaderNodeSeparateColor")
    mm = N("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = 0.55
    bump = N("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.7; bump.inputs["Distance"].default_value = 0.01
    L = nt.links.new
    L(tc.outputs["Object"], n1.inputs["Vector"]); L(tc.outputs["Object"], vor.inputs["Vector"])
    L(n1.outputs["Fac"], mix.inputs[2]); L(vor.outputs["Distance"], mix.inputs[3])
    L(mix.outputs[0], ramp.inputs["Fac"]); L(ramp.outputs["Color"], moss.inputs["A"])
    L(vc.outputs["Color"], sep.inputs["Color"]); L(sep.outputs["Red"], mm.inputs[0]); L(mm.outputs[0], moss.inputs["Factor"])
    L(moss.outputs["Result"], bsdf.inputs["Base Color"])
    L(n1.outputs["Fac"], bump.inputs["Height"]); L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.88
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


# ------------------------------------------------------------------ sculpted forms (metaballs -> mesh)
def _chain(pts, radii, step=0.45):
    """Balls along a path, close enough to melt into one smooth limb."""
    out = []
    for i in range(len(pts) - 1):
        a, b = V(pts[i]), V(pts[i + 1])
        ra, rb = radii[i], radii[i + 1]
        L = (b - a).length
        n = max(1, int(L / (min(ra, rb) * step)))
        for k in range(n):
            t = k / n
            out.append(("BALL", a + (b - a) * t, ra + (rb - ra) * t, None, False))
    out.append(("BALL", V(pts[-1]), radii[-1], None, False))
    return out


def meta_add(piece, elems, mat, matrix=None, res=1.6, thresh=0.12, carve=0.0, seed=1):
    """Melt metaball elements into one smooth sculpted surface and add it to the piece.
    elems: (kind 'BALL'|'ELLIPSOID', centre, radius, (sx, sy, sz) or None, negative)."""
    import bmesh
    from mathutils import Matrix, noise as mnoise
    mb = bpy.data.metaballs.new("mb")
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = thresh
    for kind, co, r, sc, neg in elems:
        e = mb.elements.new(type=kind)
        e.co = V(co)
        e.use_negative = neg
        if sc is not None:
            r = max(sc)
            e.size_x, e.size_y, e.size_z = sc[0] / r, sc[1] / r, sc[2] / r
        e.radius = r
    ob = bpy.data.objects.new("mbo", mb)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.metaballs.remove(mb)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.05)
    bm.normal_update()
    if carve:
        sd = V((seed * 3.1, seed * 1.7, seed * 0.3))
        for v in bm.verts:
            p = v.co
            # carved feel: knife facets plus fine tool marks
            k = mnoise.noise(p * 0.18 + sd) * 0.6 + mnoise.noise(p * 0.7 + sd) * 0.25
            v.co = p + v.normal * k * carve
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    mp = {v: piece.bm.verts.new(v.co) for v in bm.verts}
    for f in bm.faces:
        uvs = [((lp.vert.co.x + lp.vert.co.z) / 100.0, (lp.vert.co.y + lp.vert.co.z * 0.3) / 100.0) for lp in f.loops]
        nf = piece._face([mp[v] for v in f.verts], mat, uvs, smooth=True)
    bm.free()


def dragon_head_elems(k=1.0, neck=True):
    """A carved Norse dragon head on an S-curved neck, facing +x. Origin = foot of the neck."""
    E = []
    if neck:
        pts = [(0, 0, 0), (4, 0, 30), (16, 0, 60), (34, 0, 84), (54, 0, 98), (70, 0, 108)]
        E += _chain([V(p) * k for p in pts], [14 * k, 13 * k, 12 * k, 11 * k, 10.5 * k, 11 * k])
    hc = V((84, 0, 116)) * k
    E.append(("ELLIPSOID", hc, 1.0, (28 * k, 18 * k, 19 * k), False))                       # skull
    E.append(("BALL", hc + V((4, 0, -16)) * k, 13 * k, None, False))                       # jaw hinge
    E.append(("ELLIPSOID", hc + V((30, 0, -3)) * k, 1.0, (30 * k, 13 * k, 11.5 * k), False))   # upper snout
    E += _chain([hc + V((50, 0, -2)) * k, hc + V((60, 0, 4)) * k, hc + V((58, 0, 12)) * k, hc + V((52, 0, 11)) * k],
                [7 * k, 6 * k, 4.5 * k, 3.5 * k])                                               # curled nose
    E.append(("ELLIPSOID", hc + V((26, 0, -19)) * k, 1.0, (27 * k, 10 * k, 7 * k), False))   # lower jaw
    E.append(("ELLIPSOID", hc + V((36, 0, -11)) * k, 1.0, (20 * k, 9 * k, 3.2 * k), True))    # open mouth (cut)
    E += _chain([hc + V((44, 0, -24)) * k, hc + V((52, 0, -28)) * k, hc + V((58, 0, -24)) * k], [4 * k, 3.5 * k, 2.5 * k])  # jaw curl
    for sy in (-1, 1):
        E.append(("BALL", hc + V((8, sy * 11, 12)) * k, 7.5 * k, None, False))                 # brow
        E.append(("BALL", hc + V((15, sy * 12.5, 7)) * k, 4.2 * k, None, True))                 # eye socket
        E += _chain([hc + V((-6, sy * 10, 14)) * k, hc + V((-22, sy * 13, 24)) * k, hc + V((-34, sy * 13, 20)) * k,
                     hc + V((-36, sy * 11, 10)) * k], [7 * k, 5.5 * k, 4 * k, 2.6 * k])        # swept-back horn
    # mane / crest curling down the neck
    E += _chain([hc + V((-14, 0, 14)) * k, hc + V((-30, 0, 10)) * k, hc + V((-44, 0, -6)) * k, hc + V((-40, 0, -20)) * k,
                 hc + V((-30, 0, -18)) * k], [7 * k, 6 * k, 5 * k, 4 * k, 3 * k])
    # tongue
    E += _chain([hc + V((30, 0, -14)) * k, hc + V((50, 0, -14)) * k, hc + V((62, 0, -8)) * k, hc + V((60, 0, 0)) * k],
                [2.6 * k, 2.4 * k, 2.0 * k, 1.4 * k])
    return E
