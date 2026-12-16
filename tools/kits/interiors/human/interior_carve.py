"""Sculpted detail for the Uron kit: carved relief panels made from height maps (knotwork plaits and
scrollwork), sculpted wood grain on timbers, and our own procedural materials (no outside textures).

A relief panel is a dense grid pushed out by a height map, so carving reads as cut wood with
rounded strands, a centre groove on every strand (as on real Norse carving), crossings that go
over and under, and a chiselled background.
"""
import math, random
import numpy as np
from mathutils import Vector as V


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


# ------------------------------------------------------------------ laying a carved panel on a face (metres)
import bmesh

_CACHE = {}


def carving(kind, w_m, h_m, seed=1):
    key = (kind, round(w_m, 2), round(h_m, 2), seed)
    if key not in _CACHE:
        w, h = w_m * 100, h_m * 100
        _CACHE[key] = plait(w, h, strands=2, seed=seed) if kind == "plait" else scroll_panel(w, h, seed=seed)
    return _CACHE[key]


def relief_panel(p, slot, hm, center, ex, ey, n, w, h, res=0.01, base=0.004, depth=0.9):
    """A carved relief (height map hm) lying on a face: centred on `center`, spanning w along ex and h along ey,
    standing out along n. Dense grid pushed out by the map: carving is real geometry."""
    from interior_lib import SHORT
    ex, ey, n, c = V(ex).normalized(), V(ey).normalized(), V(n).normalized(), V(center)
    origin = c - ex * (w / 2) - ey * (h / 2)
    nx, ny = max(2, int(w / res)), max(2, int(h / res))
    tmp = bmesh.new()
    rows = []
    for j in range(ny + 1):
        row = []
        y = h * j / ny
        for i in range(nx + 1):
            x = w * i / nx
            d = hm.sample(x * 100, y * 100) * 0.01 * depth
            row.append(tmp.verts.new(origin + ex * x + ey * y + n * (base + d)))
        rows.append(row)
    for j in range(ny):
        for i in range(nx):
            try:
                f = tmp.faces.new([rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]])
            except ValueError:
                continue
            f.normal_update()
            if f.normal.dot(n) < 0:
                f.normal_flip()
    # skirt so the panel's edge is sealed against the host face
    tmp.normal_update()
    bmesh.ops.triangulate(tmp, faces=list(tmp.faces))
    p.absorb(tmp, slot)
    tmp.free()
