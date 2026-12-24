"""Back harness for the great swords, fitted to Umbria's body in its rest pose (metres, she faces -Y, her left is +X).
One leather strap runs over the right shoulder and round to the left side; two steel hooks on a back plate hold the bare blade.
Run: python3 harness.py [outroot] [body.fbx]"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mathutils.bvhtree import BVHTree
import mats as M
from mats import G
from common import fitting_mat
import sword as S

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
BODY = sys.argv[2] if len(sys.argv) > 2 else 'Umbria_Body.fbx'
CLOTH = 0.020                       # room left for the blouse under the strap
TILT = math.radians(40)             # the sword leans this far from upright
GUARD = Vector((-0.150, 0, 1.445))  # where the great sword's guard sits, seen from behind
STRAP_W, STRAP_T = 0.022, 0.0021    # half width, half thickness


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


def build(tree):
    ax = Vector((math.sin(TILT), 0, -math.cos(TILT)))        # the blade runs this way
    side = Vector((math.cos(TILT), 0, math.sin(TILT)))       # across the blade, along its edges
    back = Vector((0, 1, 0))
    dark, tan = leather_mat('strap', (0.075, 0.040, 0.022)), leather_mat('plate', (0.105, 0.056, 0.030))
    steel = fitting_mat(1, axis='z', name='hook')
    g = G('stitch'); d = M.leather(g, tint=(0.38, 0.29, 0.17), rough=0.7, wear=0.2); thread = g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0002)
    parts = []

    # ---- strap: two edges each find their own way round the body, so the leather lies flat on it
    base = Vector((GUARD.x, 0, GUARD.z)) + ax * 0.33
    c = Vector((base.x, -0.005, base.z))
    n = 160
    R = [loop(tree, c + side * s * STRAP_W, ax, back, n) for s in (-1, -0.33, 0.33, 1)]
    R = [r + CLOTH for r in R]
    m = (R[0] + R[1] + R[2] + R[3]) / 4
    R = [0.75 * r + 0.25 * m for r in R]; low = np.min(R, 0)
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
    for s in (-0.80, 0.80):
        for i in range(0, n, 1):
            for q in (0.0, 0.5):
                a = pt(s, i, 2 * STRAP_T * 1.02); b = pt(s, i + 1, 2 * STRAP_T * 1.02)
                p0, p1 = a.lerp(b, q + 0.05), a.lerp(b, q + 0.36)
                out = (p0 - c).normalized() * 0.0004
                parts.append(set_mat(sweep('st', [p0, p0.lerp(p1, .5) + out, p1], lambda t: 0.0006, lambda t: 0.0006, n=5), thread))

    # ---- plate on the back
    along0, along1 = 0.022, 0.56                              # from the guard, along the blade
    def back_y(p, w=0.05):
        ys = []
        for s in np.linspace(-w, w, 7):
            q = p + side * s; h = tree.ray_cast(Vector((q.x, 0.6, q.z)), Vector((0, -1, 0)), 0.6)
            if h[0]: ys.append(h[0].y)
        return max(ys) if ys else None
    gc = Vector((GUARD.x, 0, GUARD.z))
    prof = [(t, back_y(gc + ax * t)) for t in np.linspace(along0, along1, 24)]
    prof = [(t, y) for t, y in prof if y is not None]
    # a straight, stiff plate: the lowest line that clears the whole back
    best = None
    for k in np.linspace(-0.35, 0.35, 141):
        b0 = max(y - k * t for t, y in prof); cost = sum(k * t + b0 - y for t, y in prof)
        if best is None or cost < best[0]: best = (cost, k, b0)
    _, k, b0 = best
    lift = CLOTH + 2 * STRAP_T + 0.0015
    blade = (ax + back * k).normalized(); outw = side.cross(blade).normalized()
    if outw.y < 0: outw = -outw
    org = Vector((GUARD.x, b0 + lift, GUARD.z))               # on the plate's inner face, level with the guard
    print('back slope %.3f' % k, 'plate inner face y at guard %.3f' % org.y)
    f = 1 / blade.dot(ax)
    at = lambda t, s, o: org + blade * (t * f) + side * s + outw * o
    PW, PT = 0.046, 0.0050
    rows, cols = 60, 28
    def halfw(u): return PW * (1 - abs(2 * u - 1) ** 7) ** 0.5 * (0.80 + 0.20 * math.cos(2 * math.pi * u) ** 2) + 0.0008
    P = []
    for j in range(rows + 1):
        u = 0.5 - 0.5 * math.cos(math.pi * j / rows); t = along0 + (along1 - along0) * u; w = halfw(u)
        P.append([tuple(at(t, *(lambda a: (math.copysign(abs(math.cos(a)) ** 0.35, math.cos(a)) * w, PT / 2 + math.copysign(abs(math.sin(a)) ** 0.45, math.sin(a)) * PT / 2))(2 * math.pi * i / cols))) for i in range(cols)])
    parts.append(set_mat(grid_obj('plate', P, True, 'fan', 'fan'), tan))
    edge = [(0.03 + 0.94 * j / 84, 1) for j in range(85)] + [(0.97 - 0.94 * j / 84, -1) for j in range(85)]
    for u, s in edge:
        t = along0 + (along1 - along0) * u; w = halfw(u) - 0.0065
        p0, p1 = at(t, s * w, PT), at(t + 0.0036, s * w, PT)
        parts.append(set_mat(sweep('st', [p0, p0.lerp(p1, .5) + outw * 0.0007, p1], lambda q: 0.0006, lambda q: 0.0006, n=5), thread))

    # ---- hooks: a flat steel back, two arms that curl round the blade's edges and stay open behind
    BO = PT + 0.0115                                          # the blade's middle stands this far off the plate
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
            parts.append(set_mat(sweep('hook', pp, lambda q: hw * (1 - 0.35 * max(0, q - 0.35) / 0.65), lambda q: 0.0021, n=20, power=5.0, up=tuple(outw if False else side), round_ends=0.0012), steel))
        # a leather lining keeps the steel off the blade
        parts.append(set_mat(sweep('pad', [at(t + z, 0, PT + 0.0052) for z in np.linspace(-hw * 0.86, hw * 0.86, 5)], lambda q: 0.0011, lambda q: inner * 0.86, n=24, power=6.0, up=tuple(outw), round_ends=0.001), dark))
        parts.append(set_mat(rivets('rv', [(at(t + z, x, PT + 0.0038), outw) for z in (-hw - 0.006, hw + 0.006) for x in (-0.012, 0.012)], 0.0042, 0.0022, 14), steel))
        parts.append(set_mat(sweep('foot', [at(t + z, 0, PT + 0.001) for z in np.linspace(-hw - 0.012, hw + 0.012, 9)], lambda q: 0.0024, lambda q: 0.021 * (1 - abs(2 * q - 1) ** 6 * 0.45), n=20, power=5.0, up=tuple(outw), round_ends=0.001), steel))
    K = S.KIND['great']
    # upper hook on the ricasso, between the guard and the lugs; lower hook further down the blade
    hook(0.061, K['w'] * 0.74 + 0.0015, 0.017)
    hook(0.46, K['w'] * 1.02 + 0.0015, 0.015)

    # ---- keepers where strap meets plate, buckle on the chest
    for i0, s0 in ((0, 1),):
        pass
    ib = int(n * 0.70)                                       # 0.75 is straight ahead
    def frame(i):
        o = pt(0, i, 2 * STRAP_T); t = (pt(0, i + 1, 0) - pt(0, i - 1, 0)).normalized(); a = side; nn = t.cross(a).normalized()
        if nn.dot(o - c) < 0: nn = -nn
        return o, t, a, nn
    o, t, a, nn = frame(ib)
    hx, hy = STRAP_W + 0.0065, 0.017
    ringp = [o + a * (hx * math.copysign(abs(math.cos(q)) ** 0.55, math.cos(q))) + t * (hy * math.copysign(abs(math.sin(q)) ** 0.55, math.sin(q))) + nn * 0.0022 for q in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    parts.append(set_mat(sweep('buckle', ringp, lambda q: 0.0030, lambda q: 0.0026, n=12, up=tuple(nn), closed=True), steel))
    parts.append(set_mat(sweep('tongue', [o - t * hy + nn * 0.0032, o + nn * 0.0052, o + t * (hy + 0.003) + nn * 0.0052], lambda q: 0.0021 * (1 - 0.4 * q), lambda q: 0.0021 * (1 - 0.4 * q), n=10, round_ends=0.0012), steel))
    def band(i, w=0.0055):
        o_, t_, a_, n_ = frame(i)
        r = [o_ + a_ * ((STRAP_W + 0.0022) * math.copysign(abs(math.cos(q)) ** 0.3, math.cos(q))) + n_ * (0.0042 * math.copysign(abs(math.sin(q)) ** 0.5, math.sin(q)) - STRAP_T * 0.6) for q in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
        parts.append(set_mat(sweep('keeper', r, lambda q: w, lambda q: 0.0013, n=12, power=4.0, up=tuple(a_.cross(t_)), closed=True), dark))
    band(ib - 5); band(ib - 8)
    # the strap's free end beyond the buckle: a second layer with a metal tip
    lay = []
    for i in range(ib - 14, ib + 1):
        lay.append([tuple(pt(s * 0.90, i, 2 * STRAP_T * (1.05 + 0.85 * q))) for s, q in sec])
    parts.append(set_mat(grid_obj('tail', lay, True, 'fan', 'fan'), dark))
    tip = [[tuple(pt(s * 0.94, i, 2 * STRAP_T * (0.98 + 1.05 * q))) for s, q in sec] for i in (ib - 14, ib - 13, ib - 12)]
    parts.append(set_mat(grid_obj('tip', tip, True, 'fan', 'fan'), steel))
    # strap ends riveted to the plate
    for t_ in (along0 + 0.105, along1 - 0.028):
        parts.append(set_mat(rivets('rv', [(at(t_, x, PT), outw) for x in (-0.014, 0.014)], 0.005, 0.0024, 14), steel))

    # ---- where the sword sits: +Z along the blade, +X along the plate's side
    K = S.KIND['great']; zg = K['grip'] / 2 + 0.007
    z = blade; x = side; y = z.cross(x)
    mid = at(0, 0, BO)                                        # the guard's middle
    grip = mid - z * zg
    Mx = Matrix(((x.x, y.x, z.x, grip.x), (x.y, y.y, z.y, grip.y), (x.z, y.z, z.z, grip.z), (0, 0, 0, 1)))
    return join(parts, 'harness'), Mx


def skin(ob, Mx, path):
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
    inv = Mx.inverted(); zg = S.KIND['great']['grip'] / 2 + 0.007
    acc = {}
    for v in ob.data.vertices:
        q = inv @ v.co; t = q.z - zg
        near = max(0.0, min(1.0, 1 - max(0.0, 0.02 - t, t - 0.57) / 0.09)) * max(0.0, min(1.0, 1 - max(0.0, abs(q.y) - 0.0245) / 0.035))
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
                             mesh_smooth_type='FACE', use_tspace=True, bake_anim=False)
    print('skinned to', sorted(acc))


if __name__ == '__main__':
    reset()
    if os.environ.get('SKIN'):        # only hang the finished piece on the skeleton again
        f = f'{OUT}/BackHarness_GreatSword'
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(f + '/BackHarness_GreatSword.blend'))
        skin(D.objects['SM_BackHarness_GreatSword'], Matrix(json.load(open(f + '/fit.json'))['sword_matrix_body_space_m']), f + '/SK_BackHarness_GreatSword.fbx')
        sys.exit()
    tree = torso()
    ob, Mx = build(tree)
    name = 'BackHarness_GreatSword'
    os.makedirs(f'{OUT}/{name}', exist_ok=True)
    json.dump({'sword_matrix_body_space_m': [list(r) for r in Mx]}, open(f'{OUT}/{name}/fit.json', 'w'), indent=1)
    if os.environ.get('WORN'):        # a quick look on the body with a great sword in place
        bpy.ops.import_scene.fbx(filepath=BODY)
        for o in list(D.objects):
            if o.type == 'MESH' and 'BodyMesh' in o.name:
                if 'LOD0' not in o.name: D.objects.remove(o, do_unlink=True)
                else:
                    m = D.materials.new('skin'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.10, .11, .12, 1); set_mat(o, m)
        sw, _ = S.build('great', 2); sw.matrix_world = Mx
        sc = bpy.context.scene; studio(sc, back_y=9, span=1.6)
        for tag, dr, tg, dist in [v for v in (('back', (0.25, 1, 0.12), (0, 0, 1.15), 4.4), ('front', (-0.2, -1, 0.1), (0, 0, 1.15), 3.6), ('close', (0.45, 1, 0.35), (0.02, 0.15, 1.2), 1.9), ('side', (1, 0.15, 0.1), (0, 0, 1.15), 3.6)) if v[0] in os.environ['WORN'].split(',')]:
            for o in list(D.objects):
                if o.type == 'LIGHT' or o.name.startswith('Wall'): D.objects.remove(o, do_unlink=True)
            studio(sc, back_y=(-1 if dr[1] > 0 else 1.2), span=1.6, flip=dr[1] > 0)
            camera(sc, tg, dist, 85, dr); render(sc, f'{OUT}/h_{tag}.jpg', 640, 800, 20)
    else:
        finish_piece(ob, name, OUT, {}, res=2048, glow=0)
        skin(ob, Mx, f'{OUT}/{name}/SK_{name}.fbx')
