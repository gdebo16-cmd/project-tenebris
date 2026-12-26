"""The small leather hanger that joins a dagger's sheath to her belt: a tab on the belt, an iron ring, two straps to the sheath's rings.
Made in the sheath's own space (mouth at zero), so it sits wherever the sheath sits. Left and right are mirror pieces.
Run waist_fit.py first.  Run: python3 hanger.py [pieces root] [Dagger or CurvedDagger]"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mathutils.bvhtree import BVHTree
import harness as H, waist_fit as W, mats as M, sword as S
from mats import G
from common import fitting_mat

WHAT = sys.argv[2] if len(sys.argv) > 2 else 'Dagger'


def build(side, root):
    F = Matrix(json.load(open(root + '/stow.json'))[f'Scabbard_{WHAT}_T2_Magical_{side}']); sg = 1 if side == 'L' else -1
    tr = []
    for path, pick in ((H.BODY, '_LOD0'), (H.BLOUSE, '')):
        m, new = W.mesh(path, pick); tr.append(BVHTree.FromPolygons([m.matrix_world @ v.co for v in m.data.vertices], [tuple(p.vertices) for p in m.data.polygons])); W.drop(new)
    def skin(y, z):
        """How far out her clothes reach at this height, on this side (her sleeves hang further out and are left alone)."""
        r = [h[0].x * sg for t in tr for h in [t.ray_cast(Vector((0.21 * sg, y, z)), Vector((-sg, 0, 0)), 0.2)] if h[0]]
        return max(r) if r else 0.15
    dark, steel = H.leather_mat('strap', (0.075, 0.040, 0.022)), fitting_mat(1, axis='z', name='hook')
    rings = [Vector((-0.0305, 0, z)) for z in (0.0705, 0.1005)]        # the two rings on the sheath's upper edge
    if WHAT == 'CurvedDagger':      # this sheath is bent, its rings with it
        z0 = S.KIND['curved']['grip'] / 2 + 0.012 + json.load(open(f'{root}/Scabbard_CurvedDagger_T2_Magical/fit.json'))['sheathed_z_cm'] / 100
        rings = [Vector(S.curve(z0, S.BEND[1])(r)) for r in rings]
    rings = [F @ r for r in rings]
    top = Vector((0, rings[0].y - 0.012, 1.030)); top.x = sg * (skin(top.y, top.z) + 0.0065); parts = []
    # tab: a folded piece of leather over the belt, riveted
    zs = np.linspace(1.036, 1.088, 12); P = []
    tab = [Vector((sg * (skin(top.y, z) + 0.0022), top.y, z)) for z in zs]
    parts.append(set_mat(sweep('tab', tab, lambda t: 0.0013, lambda t: 0.0125 - 0.0030 * max(0, 0.25 - t) * 4, n=20, power=5.0, up=(1, 0, 0), round_ends=0.002), dark))
    parts.append(set_mat(rivets('rv', [(tab[k] + Vector((sg * 0.0013, 0, 0)), Vector((sg, 0, 0))) for k in (3, 9)], 0.0032, 0.0016, 14), steel))
    ring_ = [top + Vector((0, 0.0100 * math.cos(q), 0.0100 * math.sin(q))) for q in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    parts.append(set_mat(sweep('ring', ring_, lambda t: 0.0016, lambda t: 0.0016, n=12, up=(1, 0, 0), closed=True), steel))
    for k, r in enumerate(rings):      # each strap leaves the ring, lies over the hip, and loops through the sheath's ring
        a = top + Vector((0, 0.0045 * (2 * k - 1), -0.0085)); p = []
        for t in np.linspace(0, 1, 18):
            q = a.lerp(r, t); q.x = sg * max(q.x * sg, skin(q.y, q.z) + 0.0030); p.append(q)
        for _ in range(4): p[1:-1] = [(p[i - 1] + p[i] * 2 + p[i + 1]) / 4 for i in range(1, len(p) - 1)]
        parts.append(set_mat(sweep('strap', p, lambda t: 0.0012, lambda t: 0.0058, n=18, power=5.0, up=(1, 0, 0), round_ends=0.0012), dark))
        for t_ in (0, -1):                # the turned-over ends
            d = (p[1] - p[0]).normalized() if t_ == 0 else (p[-2] - p[-1]).normalized(); e = p[t_]
            lp = [e + d * z + Vector((sg * 0.0026, 0, 0)) for z in (-0.001, 0.004, 0.009, 0.013)]
            parts.append(set_mat(sweep('turn', lp, lambda t: 0.0011, lambda t: 0.0058, n=18, power=5.0, up=(1, 0, 0), round_ends=0.0012), dark))
            parts.append(set_mat(rivets('rv', [(e + d * 0.0095 + Vector((sg * 0.0036, 0, 0)), Vector((sg, 0, 0)))], 0.0022, 0.0012, 12), steel))
    ob = join(parts, 'hanger'); inv = F.inverted()
    sc = [BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])]
    print(side, 'touches body/blouse', [len(sc[0].overlap(t)) for t in tr])
    ob.data.transform(inv @ ob.matrix_world); ob.matrix_world = Matrix(); return ob


if __name__ == '__main__':
    root = sys.argv[1] if len(sys.argv) > 1 else '/home/user/gear/out'
    for side in 'LR':
        reset(); ob = build(side, root); finish_piece(ob, f'{WHAT}Hanger_{side}', root, {}, res=1024, glow=0)
