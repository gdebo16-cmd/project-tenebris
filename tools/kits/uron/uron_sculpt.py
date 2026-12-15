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


def plait(w_cm, h_cm, strands=3, lam=None, width=None, seed=1, depth=1.8):
    """Celtic/Norse plait band: strands weave over and under along the length."""
    hm = HMap(w_cm, h_cm, seed)
    m = 2.6
    amp = (h_cm / 2 - m) - (width or h_cm / (strands * 2.2))
    width = width or h_cm / (strands * 2.2)
    lam = lam or h_cm * 1.5
    n = int(w_cm / 1.0)
    for k in range(strands):
        ph = 2 * math.pi * k / strands
        pts, lev = [], []
        for i in range(n + 1):
            x = w_cm * i / n
            a = 2 * math.pi * x / lam + ph
            pts.append((x, h_cm / 2 + amp * math.sin(a)))
            lev.append(0.9 * math.cos(a * 1.0 + 0.0) * (1 if k % 2 == 0 else 1))
        hm.stroke(pts, width, depth, lev)
    return hm.chisel().border()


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
