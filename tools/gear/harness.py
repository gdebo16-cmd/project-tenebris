"""Back harnesses, fitted to Umbria's body in its rest pose (metres, she faces -Y, her left is +X).
One leather strap runs over the right shoulder and round to the left side, with a stiff plate on the back. Three kinds of holder:
  GreatSword: two steel hooks for the bare blade      LongSword: two buckled loops for the scabbard
  Haft:       two steel clips for a round shaft (battle axe, hammer, spear)
  Bow:        the same clips, leaning like the swords
stow_poses() is the one place that says where each weapon sits on her back.
Run: python3 harness.py <GreatSword|LongSword|Haft|Bow> [outroot] [body.fbx]"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mathutils.bvhtree import BVHTree
import mats as M
from mats import G
from common import fitting_mat
import sword as S

KIND = sys.argv[1] if len(sys.argv) > 1 and __name__ == '__main__' else 'GreatSword'
OUT = sys.argv[2] if len(sys.argv) > 2 and __name__ == '__main__' else '/home/user/gear/out'
BODY = sys.argv[3] if len(sys.argv) > 3 and __name__ == '__main__' else '/mnt/project-files/Umbria_Body.fbx'
STRAP_CLOTH = 0.010                 # room left for the blouse under the strap
TILT = math.radians(40)             # the sword leans this far from upright
GUARD = Vector((-0.185, 0, 1.485))  # where the great sword's guard sits, seen from behind
PLATE_TILT = {'Haft': math.radians(20)}   # axe, hammer and spear stand steeper, to stay within her shoulders
PIVOT = 0.30                        # how far down the line plate and strap cross
ARMOR = os.environ.get('ARMOR')       # folder of chest plates: makes the version whose strap runs over them (ending _Armor)
PLATE_GAP = 0.019                   # the strap lies this far off the armor
BLOUSE = os.environ.get('BLOUSE', '/mnt/project-files/gear/clothes/SK_Wanderer_garb_Welded.fbx')
POSES = os.environ.get('POSES')        # folder with her poses out of Unreal (see pose_check.py)
BLOUSE_GAP = 0.005                  # and this far off the blouse: close enough for her hair to fall over it
STRAP_W, STRAP_T = 0.0125, 0.0013   # half width, half thickness
PW, PT = 0.0205, 0.0030             # the plate: half width, thickness
ENDS = {'GreatSword': (0.022, 0.505), 'LongSword': (0.105, 0.490), 'Haft': (0.075, 0.375), 'Bow': (0.075, 0.375)}   # where the plate starts and ends, along the weapon
LINE = 0.0657                       # the plate's outer face stands this far off her back, so her hair can hang behind it. The weapon hangs from it, so slimmer leather never moves a weapon


def torso():
    bpy.ops.import_scene.fbx(filepath=BODY)
    ob = D.objects['SKM_MHC_Elf_Female_A_BodyMesh_LOD1']
    skip = {g.index for g in ob.vertex_groups if any(k in g.name for k in ('arm', 'hand', 'elbow', 'wrist', 'index', 'middle', 'ring', 'pinky', 'thumb'))}
    bad = set()
    for v in ob.data.vertices:
        if sum(g.weight for g in v.groups if g.group in skip) > 0.55: bad.add(v.index)
    mw = ob.matrix_world
    vs = [mw @ v.co for v in ob.data.vertices]
    fs = [tuple(p.vertices) for p in ob.data.polygons if not any(i in bad for i in p.vertices)]
    tree = BVHTree.FromPolygons(vs, fs)
    for o in list(D.objects): D.objects.remove(o, do_unlink=True)
    return tree


def blouse():
    """Her Wanderer blouse without the sleeves, so the strap lies on the cloth and not in it."""
    before = set(D.objects); bpy.ops.import_scene.fbx(filepath=BLOUSE)
    new = [o for o in D.objects if o not in before]; m = max((o for o in new if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
    arm = {g.index for g in m.vertex_groups if any(k in g.name for k in ('arm', 'hand', 'elbow', 'wrist'))}
    bad = {v.index for v in m.data.vertices if sum(g.weight for g in v.groups if g.group in arm) > 0.55}
    tree = BVHTree.FromPolygons([m.matrix_world @ v.co for v in m.data.vertices], [tuple(p.vertices) for p in m.data.polygons if not any(i in bad for i in p.vertices)])
    for o in new: D.objects.remove(o, do_unlink=True)
    return tree


def moving_blouse(moments=('idle_0', 'idle_1', 'idle_3', 'idle_5', 'walk_0', 'walk_4', 'run_0', 'run_4')):
    """The blouse as it lies in her real poses out of Unreal, brought back to rest pose the way the strap will be moved.
    A strap that clears these also stays on top of the cloth when her arms hang and the shoulder folds up."""
    argv, sys.argv = sys.argv, ['', POSES, OUT]
    import pose_check as PC
    sys.argv = argv
    v, w, _ = PC.skinned(BODY, '_LOD0'); use = lambda n: n.startswith(('spine_', 'clavicle', 'neck', 'pelvis')); keep = [i for i, q in enumerate(w) if sum(x for n, x in q.items() if use(n)) > 0.5]
    ref = PC.posed('ref'); d, i = PC.cKDTree(v[keep]).query(ref, 6); K = np.zeros((len(ref), len(PC.BONES))); M_ = np.array([[w[k].get(b, 0) if use(b) else 0 for b in PC.BONES] for k in keep]); M_ /= M_.sum(1, keepdims=True)
    for j in range(6): K += M_[i[:, j]] / (d[:, j:j + 1] + 0.004) ** 2
    K /= K.sum(1, keepdims=True); arm = {k for k in range(len(ref)) if sum(x for n, x in PC.bw[PC.i[k]].items() if any(a in n for a in ('arm', 'hand', 'elbow', 'wrist'))) > .55}
    tri = [tuple(map(int, t)) for t in PC.TRI if not arm & set(t)]; out = []
    for m in moments:
        X, _ = PC.bones(m); B = np.einsum('ij,jkl->ikl', K, X); p = PC.posed(m)          # p = rest @ B[:3] + B[3]
        q = np.einsum('ij,ijk->ik', p - B[:, 3], np.linalg.inv(B[:, :3])); out.append(BVHTree.FromPolygons([Vector(x) for x in q], tri))
    return out


def plates():
    """All four tiers' chest and shoulder plates in one, so one strap fits every tier."""
    vs, fs = [], []
    for piece in [f'{p}_{t}' for p in ('Chest', 'Shoulders') for t in ('T1_Common', 'T2_Magical', 'T3_Arcane', 'T4_Mythical')]:
        before = set(D.objects); bpy.ops.import_scene.fbx(filepath=f'{ARMOR}/{piece}/SK_{piece}.fbx')
        new = [o for o in D.objects if o not in before]; m = max((o for o in new if o.type == 'MESH'), key=lambda o: len(o.data.vertices)); n = len(vs)
        vs += [m.matrix_world @ v.co for v in m.data.vertices]; fs += [tuple(i + n for i in p.vertices) for p in m.data.polygons]
        for o in new: D.objects.remove(o, do_unlink=True)
    return BVHTree.FromPolygons(vs, fs)


def hull(pts):
    pts = sorted(set(pts))
    def half(ps):
        h = []
        for p in ps:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h[:-1]
    return half(pts) + half(pts[::-1])


def loop(tree, c, u, v, n=160):
    """The strap's line: a tight cord round the torso in the plane c + u*a + v*b, as distances per angle."""
    pts = []
    for i in range(360):
        a = 2 * math.pi * i / 360; d = u * math.cos(a) + v * math.sin(a)
        # the outermost torso surface in this direction
        far, start = None, c + d * 0.6
        hit = tree.ray_cast(start, -d, 0.6)
        if hit[0]: far = (hit[0] - c).dot(d)
        if far: pts.append((round(far * math.cos(a), 5), round(far * math.sin(a), 5)))
    h = hull(pts)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n; dx, dy = math.cos(a), math.sin(a); best = 0
        for k in range(len(h)):
            (x0, y0), (x1, y1) = h[k], h[(k + 1) % len(h)]
            den = dx * (y1 - y0) - dy * (x1 - x0)
            if abs(den) < 1e-12: continue
            t = (x0 * (y1 - y0) - y0 * (x1 - x0)) / den
            s = ((x0 + t * 0) * dy - y0 * dx) / den if False else None
            px, py = dx * t, dy * t
            if t > 0 and min(x0, x1) - 1e-6 <= px <= max(x0, x1) + 1e-6 and min(y0, y1) - 1e-6 <= py <= max(y0, y1) + 1e-6: best = max(best, t)
        out.append(best)
    out = np.array(out)
    for _ in range(3): out = np.maximum(out, (np.roll(out, 1) + np.roll(out, -1)) / 2)
    return out


def leather_mat(name, tint, rough=0.56):
    g = G(name); d = M.leather(g, tint=tint, rough=rough, wear=0.7)
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0006)


def build(tree, kind, over=None, gap=None):
    gap = PLATE_GAP if gap is None else gap
    ax = Vector((math.sin(TILT), 0, -math.cos(TILT)))        # the blade runs this way
    side = Vector((math.cos(TILT), 0, math.sin(TILT)))       # across the blade, along its edges
    back = Vector((0, 1, 0))
    dark, tan = leather_mat('strap', (0.075, 0.040, 0.022)), leather_mat('plate', (0.105, 0.056, 0.030))
    steel = fitting_mat(1, axis='z', name='hook')
    g = G('stitch'); d = M.leather(g, tint=(0.38, 0.29, 0.17), rough=0.7, wear=0.2); thread = g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0002)
    parts = []

    # ---- strap: two edges each find their own way round the body, so the leather lies flat on it
    base = Vector((GUARD.x, 0, GUARD.z)) + ax * 0.385
    c = Vector((base.x, -0.005, base.z))
    n = 160
    R = [loop(tree, c + side * s * STRAP_W, ax, back, n) for s in (-1, -0.33, 0.33, 1)]
    swell = np.array([max(0.0, math.sin(2 * math.pi * i / n)) ** 0.8 for i in range(n)])      # 1 straight behind her, 0 at her sides
    R = [r + STRAP_CLOTH + (LINE - PT - 2 * STRAP_T - 0.0012 - STRAP_CLOTH) * swell for r in R]
    for k_, cloth in enumerate(over if isinstance(over, list) else [over] if over else []):
        R = [np.maximum(r, loop(cloth, c + side * s * STRAP_W, ax, back, n) + (gap if k_ == 0 else 0.002)) for r, s in zip(R, (-1, -0.33, 0.33, 1))]
    m = (R[0] + R[1] + R[2] + R[3]) / 4
    R = [0.75 * r + 0.25 * m for r in R] if not over else [np.maximum(r, 0.6 * r + 0.4 * m) for r in R]; low = np.min(R, 0)
    def pt(s, i, lift):
        """s across the strap -1..1, i round it, lift off the body side"""
        q = (s + 1) * 1.5; k = min(2, int(q)); f = q - k
        r = (R[k][i % n] * (1 - f) + R[k + 1][i % n] * f) + lift
        a = 2 * math.pi * i / n
        return c + side * s * STRAP_W + (ax * math.cos(a) + back * math.sin(a)) * r
    sec = [(-1, 0.3), (-0.97, 0), (-0.5, 0), (0, 0), (0.5, 0), (0.97, 0), (1, 0.3), (1, 0.7), (0.97, 1), (0.86, 1.06), (0.5, 1.0), (0, 1.0), (-0.5, 1.0), (-0.86, 1.06), (-0.97, 1), (-1, 0.7)]
    P = [[tuple(pt(s, i, 2 * STRAP_T * q)) for s, q in sec] for i in range(n + 1)]
    parts.append(set_mat(grid_obj('strap', P, True, None, None), dark))
    # stitches along both edges
    seg = [pt(0, i, 0) for i in range(n + 1)]; length = sum((seg[i + 1] - seg[i]).length for i in range(n))
    step = 2
    for s in (-0.74, 0.74):
        for i in range(0, n, 1):
            for q in (0.0, 0.5):
                a = pt(s, i, 2 * STRAP_T * 1.02); b = pt(s, i + 1, 2 * STRAP_T * 1.02)
                p0, p1 = a.lerp(b, q + 0.05), a.lerp(b, q + 0.36)
                out = (p0 - c).normalized() * 0.0004
                parts.append(set_mat(sweep('st', [p0, p0.lerp(p1, .5) + out, p1], lambda t: 0.0005, lambda t: 0.0005, n=5), thread))

    # ---- plate on the back. It crosses the strap at PIVOT and may stand steeper than the strap does
    lean = PLATE_TILT.get(kind, TILT)
    pax, pside = Vector((math.sin(lean), 0, -math.cos(lean))), Vector((math.cos(lean), 0, math.sin(lean)))
    PG = Vector((GUARD.x, 0, GUARD.z)) + ax * PIVOT - pax * PIVOT + Vector((-0.025 if kind == 'Haft' else 0, 0, 0))      # where the plate's line starts
    along0, along1 = ENDS[kind]                              # from the guard, along the blade
    def back_y(p, w=0.05):
        ys = []
        for s in np.linspace(-w, w, 7):
            q = p + pside * s; h = tree.ray_cast(Vector((q.x, 0.6, q.z)), Vector((0, -1, 0)), 0.6)
            if h[0]: ys.append(h[0].y)
        return max(ys) if ys else None
    gc = Vector((PG.x, 0, PG.z))
    prof = [(t, back_y(gc + pax * t)) for t in np.linspace(0.030, 0.60, 24)]
    prof = [(t, y) for t, y in prof if y is not None]
    # a straight, stiff plate: the lowest line that clears the whole back
    best = None
    for k in np.linspace(-0.35, 0.35, 141):
        b0 = max(y - k * t for t, y in prof); cost = sum(k * t + b0 - y for t, y in prof)
        if best is None or cost < best[0]: best = (cost, k, b0)
    _, k, b0 = best
    lift = LINE - PT
    blade = (pax + back * k).normalized(); outw = pside.cross(blade).normalized()
    if outw.y < 0: outw = -outw
    org = Vector((PG.x, b0 + lift, PG.z))               # on the plate's inner face, level with the guard
    print('back slope %.3f' % k, 'plate inner face y at guard %.3f' % org.y)
    f = 1 / blade.dot(pax)
    at = lambda t, s, o: org + blade * (t * f) + pside * s + outw * o
    rows, cols = 60, 28
    def halfw(u): return PW * (1 - abs(2 * u - 1) ** 7) ** 0.5 * (0.80 + 0.20 * math.cos(2 * math.pi * u) ** 2) + 0.0006
    P = []
    for j in range(rows + 1):
        u = 0.5 - 0.5 * math.cos(math.pi * j / rows); t = along0 + (along1 - along0) * u; w = halfw(u)
        P.append([tuple(at(t, *(lambda a: (math.copysign(abs(math.cos(a)) ** 0.35, math.cos(a)) * w, PT / 2 + math.copysign(abs(math.sin(a)) ** 0.45, math.sin(a)) * PT / 2))(2 * math.pi * i / cols))) for i in range(cols)])
    parts.append(set_mat(grid_obj('plate', P, True, 'fan', 'fan'), tan))
    edge = [(0.03 + 0.94 * j / 84, 1) for j in range(85)] + [(0.97 - 0.94 * j / 84, -1) for j in range(85)]
    for u, s in edge:
        t = along0 + (along1 - along0) * u; w = halfw(u) - 0.0042
        p0, p1 = at(t, s * w, PT), at(t + 0.0036, s * w, PT)
        parts.append(set_mat(sweep('st', [p0, p0.lerp(p1, .5) + outw * 0.0007, p1], lambda q: 0.0005, lambda q: 0.0005, n=5), thread))

    # ---- hooks: a flat steel back, two arms that curl round the blade's edges and stay open behind
    LOOP = (0.0355, 0.0168)                                   # half width and half thickness inside the scabbard's loops
    BO = PT + {'GreatSword': 0.0115, 'Haft': 0.0275, 'Bow': 0.0275, 'LongSword': 0.0168}[kind]                                          # the blade's middle stands this far off the plate
    def hook(t, inner, hw):
        """inner: half width of the blade there. hw: half length of the hook along the blade."""
        base_ = [(-inner - 0.004, 0.0), (inner + 0.004, 0.0)]
        r = 0.0125; path = []
        gap = BO - PT - 0.0022
        for q in np.linspace(0, 1, 9): path.append((-(inner + 0.002) * (1 - q), 0.0022))
        right = path
        def arm(sg):
            a = [(sg * x, 0.0024) for x in np.linspace(0, inner + 0.001, 9)]
            cy = 0.0024 + gap; cx = inner + 0.001
            a += [(sg * (cx + gap * math.sin(q)), cy - gap * math.cos(q)) for q in np.linspace(0.15, math.pi * 0.86, 15)]
            ex, ey = a[-1]
            a += [(ex + sg * 0.0016 * q, ey + 0.0016 * q * q) for q in (1, 2, 2.8)]     # turned out at the end
            return a
        for sg in (-1, 1):
            pp = [at(t, x, PT + y) for x, y in arm(sg)]
            parts.append(set_mat(sweep('hook', pp, lambda q: hw * (1 - 0.35 * max(0, q - 0.35) / 0.65), lambda q: 0.0018, n=20, power=5.0, up=tuple(outw if False else pside), round_ends=0.0012), steel))
        # a leather lining keeps the steel off the blade
        parts.append(set_mat(sweep('pad', [at(t + z, 0, PT + 0.0052) for z in np.linspace(-hw * 0.86, hw * 0.86, 5)], lambda q: 0.0011, lambda q: inner * 0.86, n=24, power=6.0, up=tuple(outw), round_ends=0.001), dark))
        parts.append(set_mat(rivets('rv', [(at(t + z, x, PT + 0.0038), outw) for z in (-hw - 0.006, hw + 0.006) for x in (-0.007, 0.007)], 0.0030, 0.0017, 12), steel))
        parts.append(set_mat(sweep('foot', [at(t + z, 0, PT + 0.001) for z in np.linspace(-hw - 0.012, hw + 0.012, 9)], lambda q: 0.0019, lambda q: 0.0135 * (1 - abs(2 * q - 1) ** 6 * 0.45), n=20, power=5.0, up=tuple(outw), round_ends=0.001), steel))
    G2 = S.KIND['great']
    if kind == 'GreatSword':      # on the blade between the guard and the lugs, and further down
        hook(0.061, G2['w'] * 0.74 + 0.0015, 0.011)
        hook(0.46, G2['w'] * 1.02 + 0.0015, 0.010)
    elif kind in ('Haft', 'Bow'):
        for t_ in (0.12, 0.33): hook(t_, 0.0195, 0.011)
    else:                          # two leather loops round the scabbard, each with a small buckle on the outside
        for t_ in (0.165, 0.43):
            hw_, hh_ = LOOP
            r_ = [(math.copysign(abs(math.cos(q)) ** 0.7, math.cos(q)) * hw_, PT + hh_ + math.copysign(abs(math.sin(q)) ** 0.7, math.sin(q)) * hh_) for q in np.linspace(0, 2 * math.pi, 56, endpoint=False)]
            parts.append(set_mat(sweep('loop', [at(t_, x, o) for x, o in r_], lambda q: 0.0080, lambda q: 0.0012, n=16, power=5.0, up=tuple(blade), closed=True), dark))
            top = PT + 2 * hh_ + 0.0019
            fr = [at(t_ + 0.0108 * math.copysign(abs(math.cos(q)) ** 0.5, math.cos(q)), 0.003 + 0.0078 * math.copysign(abs(math.sin(q)) ** 0.5, math.sin(q)), top) for q in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
            parts.append(set_mat(sweep('buckle', fr, lambda q: 0.0014, lambda q: 0.0013, n=10, up=tuple(outw), closed=True), steel))
            parts.append(set_mat(sweep('tongue', [at(t_, 0.0108, top), at(t_, 0.002, top + 0.0010), at(t_, -0.0062, top + 0.0009)], lambda q: 0.0010, lambda q: 0.0010, n=8, round_ends=0.0008), steel))
            parts.append(set_mat(rivets('rv', [(at(t_, sg * (hw_ + 0.0005), PT + hh_), pside * sg) for sg in (-1, 1)], 0.0027, 0.0013, 12), steel))

    # ---- keepers where strap meets plate, buckle on the chest
    for i0, s0 in ((0, 1),):
        pass
    ib = int(n * 0.70)                                       # 0.75 is straight ahead
    def frame(i):
        o = pt(0, i, 2 * STRAP_T); t = (pt(0, i + 1, 0) - pt(0, i - 1, 0)).normalized(); a = side; nn = t.cross(a).normalized()
        if nn.dot(o - c) < 0: nn = -nn
        return o, t, a, nn
    o, t, a, nn = frame(ib)
    hx, hy = STRAP_W + 0.0040, 0.0115
    ringp = [o + a * (hx * math.copysign(abs(math.cos(q)) ** 0.55, math.cos(q))) + t * (hy * math.copysign(abs(math.sin(q)) ** 0.55, math.sin(q))) + nn * 0.0022 for q in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    parts.append(set_mat(sweep('buckle', ringp, lambda q: 0.0019, lambda q: 0.0017, n=12, up=tuple(nn), closed=True), steel))
    parts.append(set_mat(sweep('tongue', [o - t * hy + nn * 0.0032, o + nn * 0.0052, o + t * (hy + 0.003) + nn * 0.0052], lambda q: 0.0014 * (1 - 0.4 * q), lambda q: 0.0014 * (1 - 0.4 * q), n=10, round_ends=0.0012), steel))
    def band(i, w=0.0036):
        o_, t_, a_, n_ = frame(i)
        r = [o_ + a_ * ((STRAP_W + 0.0015) * math.copysign(abs(math.cos(q)) ** 0.3, math.cos(q))) + n_ * (0.0028 * math.copysign(abs(math.sin(q)) ** 0.5, math.sin(q)) - STRAP_T * 0.6) for q in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
        parts.append(set_mat(sweep('keeper', r, lambda q: w, lambda q: 0.0009, n=12, power=4.0, up=tuple(a_.cross(t_)), closed=True), dark))
    band(ib - 4); band(ib - 6)
    # the strap's free end beyond the buckle: a second layer with a metal tip
    lay = []
    for i in range(ib - 11, ib + 1):
        lay.append([tuple(pt(s * 0.90, i, 2 * STRAP_T * (1.05 + 0.85 * q))) for s, q in sec])
    parts.append(set_mat(grid_obj('tail', lay, True, 'fan', 'fan'), dark))
    tip = [[tuple(pt(s * 0.94, i, 2 * STRAP_T * (0.98 + 1.05 * q))) for s, q in sec] for i in (ib - 11, ib - 10)]
    parts.append(set_mat(grid_obj('tip', tip, True, 'fan', 'fan'), steel))
    # strap ends riveted to the plate
    for t_ in (along0 + 0.020, along1 - 0.020):
        parts.append(set_mat(rivets('rv', [(at(t_, x, PT), outw) for x in (-0.007, 0.007)], 0.0032, 0.0016, 12), steel))

    # ---- the line everything hangs on: +Z down the blade, +X along the plate's pside, zero level with the sword's guard
    z = blade; x = pside; y = z.cross(x); o = at(0, 0, BO)
    F = Matrix(((x.x, y.x, z.x, o.x), (x.y, y.y, z.y, o.y), (x.z, y.z, z.z, o.z), (0, 0, 0, 1)))
    return join(parts, 'harness'), F


def stow_poses(F):
    """Where each weapon's own zero (its grip) sits, in body space. F: each harness's line, as returned by build()."""
    T_ = lambda z, turn=0: Matrix.Translation((0, 0, z)) @ Matrix.Rotation(turn, 4, 'Z')
    up = Matrix.Rotation(math.pi, 4, 'X')
    return {
        'GreatSword': F['GreatSword'] @ T_(-(S.KIND['great']['grip'] / 2 + 0.007)),
        'LongSword': F['LongSword'] @ T_(-(S.KIND['long']['grip'] / 2 + 0.007)),
        # grip up by the shoulder like a sword's, head low on her left, its edge turned away from her elbow
        'BattleAxe': F['Haft'] @ T_(0.22, math.pi),
        'Hammer': F['Haft'] @ T_(0.15, math.pi),
        'Spear': F['Haft'] @ T_(0.39) @ up,                    # point up
        'MagicStaff': F['Haft'] @ T_(0.205) @ up,             # ball up; both clips hold the leather and the plain shaft
        'MonkStaff': F['Haft'] @ T_(0.42) @ up,
        'Bow': F['Bow'] @ T_(0.275),
    }


def skin(ob, F, path):
    """Hang the harness on her skeleton: the plate and hooks move as one stiff piece, the strap follows her body."""
    from mathutils.kdtree import KDTree
    before = set(D.objects)
    bpy.ops.import_scene.fbx(filepath=BODY)
    new = [o for o in D.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    for o in D.objects:
        if o is not arm and o.name == 'root': o.name = 'old'
    arm.name = 'root'                                          # Unreal reads this name as her root bone
    body = [o for o in new if o.name.endswith('_LOD0')][0]
    names = {g.index: g.name for g in body.vertex_groups}
    use = lambda n: n.startswith(('spine_', 'clavicle', 'neck', 'pelvis'))
    pts, wts = [], []
    for v in body.data.vertices:
        w = {names[g.group]: g.weight for g in v.groups if use(names[g.group])}
        if sum(w.values()) > 0.5: pts.append(body.matrix_world @ v.co); wts.append(w)
    kd = KDTree(len(pts))
    for i, p in enumerate(pts): kd.insert(p, i)
    kd.balance()
    inv = F.inverted()
    acc = {}
    for v in ob.data.vertices:
        q = inv @ v.co; t = q.z
        near = max(0.0, min(1.0, 1 - max(0.0, 0.02 - t, t - 0.57) / 0.09)) * max(0.0, min(1.0, 1 - max(0.0, abs(q.y) - 0.036) / 0.035))
        w = {}
        tot = 0.0
        for co, i, d in kd.find_n(v.co, 6):
            k = 1 / (d + 0.004) ** 2; s_ = sum(wts[i].values())
            for n, x in wts[i].items(): w[n] = w.get(n, 0) + k * x / s_
            tot += k
        w = {n: x / tot * (1 - near) for n, x in w.items()}
        w['spine_04'] = w.get('spine_04', 0) + near
        top = sorted(w.items(), key=lambda a: -a[1])[:6]; s_ = sum(x for _, x in top)
        for n, x in top:
            if x / s_ > 0.004: acc.setdefault(n, []).append((v.index, x / s_))
    for n, l in acc.items():
        vg = ob.vertex_groups.new(name=n)
        for i, x in l: vg.add([i], x, 'REPLACE')
    aw = arm.matrix_world.copy(); arm.parent = None; arm.matrix_world = aw      # keep the file's centimetre scale
    for o in new:
        if o is not arm: D.objects.remove(o, do_unlink=True)
    ob.parent = arm; ob.matrix_parent_inverse = arm.matrix_world.inverted()
    ob.modifiers.new('Armature', 'ARMATURE').object = arm
    for o in bpy.context.scene.objects: o.select_set(o in (ob, arm))
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH', 'ARMATURE'}, add_leaf_bones=False,
                             axis_forward='Y', axis_up='Z', armature_nodetype='ROOT', mesh_smooth_type='FACE', use_tspace=False, path_mode='STRIP', bake_anim=False)
    print('skinned to', sorted(acc))


if __name__ == '__main__':
    reset(); tree = torso()
    ob, F = build(tree, KIND, plates()) if ARMOR else build(tree, KIND, [blouse()] + (moving_blouse() if POSES else []), BLOUSE_GAP)
    name = 'BackHarness_' + KIND + ('_Armor' if ARMOR else '')
    os.makedirs(f'{OUT}/{name}', exist_ok=True)
    json.dump({'line_body_space_m': [list(r) for r in F]}, open(f'{OUT}/{name}/fit.json', 'w'), indent=1)
    if os.environ.get('SHAPE'):       # only the plain shape, for fitting
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f'{OUT}/{name}/shape.blend')); skin(ob, F, f'{OUT}/{name}/SK_{name}.fbx')
    else:
        finish_piece(ob, name, OUT, {}, res=2048, glow=0)
        skin(ob, F, f'{OUT}/{name}/SK_{name}.fbx')
