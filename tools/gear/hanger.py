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
    def lay(p, n, w, gap):
        """Moves a point along n until a strip of half width w lies on her clothes there, with this gap."""
        e = n.cross(Vector((0, 0, 1))).normalized(); best = -1
        for k in (-1, -0.5, 0, 0.5, 1):
            for t in tr:
                o = p + e * (w * k) + n * 0.12; h = t.ray_cast(o, -n, 0.24)[0]
                if h: best = max(best, (h - p).dot(n))
        return p + n * (best + gap) if best > -0.1 else p
    dark, steel = H.leather_mat('strap', (0.075, 0.040, 0.022)), fitting_mat(1, axis='z', name='hook')
    rings = [Vector((-0.0305, 0, z)) for z in (0.0705, 0.1005)]        # the two rings on the sheath's upper edge
    if WHAT == 'CurvedDagger':      # this sheath is bent, its rings with it
        z0 = S.KIND['curved']['grip'] / 2 + 0.012 + json.load(open(f'{root}/Scabbard_CurvedDagger_T2_Magical/fit.json'))['sheathed_z_cm'] / 100
        rings = [Vector(S.curve(z0, S.BEND[1])(r)) for r in rings]
    rings = [F @ r for r in rings]
    parts = []; UP = 0.026       # the whole set hangs this much higher in the game (RAISE), so it is fitted there
    lift = Vector((0, 0, UP)); rings = [r + lift for r in rings]
    n = Vector((sg * 0.80, 0.60, 0)).normalized(); e = n.cross(Vector((0, 0, 1))).normalized()      # outward, at the back of the hip
    at = lambda y, z, w, gap: lay(Vector((sg * 0.12, y, z)), n, w, gap)
    # tab: a folded piece of leather over the belt, riveted. The belt runs from about z 1.11 to 1.17 there
    zs = np.linspace(1.094, 1.158, 14); tab = [at(0.030, z, 0.0125, 0.0050) for z in zs]
    for _ in range(3): tab[1:-1] = [max(((tab[i - 1] + tab[i + 1]) / 2, tab[i]), key=lambda v: v.dot(n)) for i in range(1, len(tab) - 1)]
    parts.append(set_mat(sweep('tab', tab, lambda t: 0.0013, lambda t: 0.0125 - 0.0030 * max(0, 0.25 - t) * 4, n=20, power=5.0, up=tuple(n), round_ends=0.002), dark))
    parts.append(set_mat(rivets('rv', [(tab[k] + n * 0.0013, n) for k in (4, 11)], 0.0032, 0.0016, 14), steel))
    top = at(0.030, 1.082, 0.012, 0.0062); down = (at(0.030, 1.070, 0.012, 0.0062) - at(0.030, 1.094, 0.012, 0.0062)).normalized()      # her hip slopes here
    ring_ = [top + e * (0.0100 * math.cos(q)) - down * (0.0100 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    parts.append(set_mat(sweep('ring', ring_, lambda t: 0.0016, lambda t: 0.0016, n=12, up=tuple(e.cross(down)), closed=True), steel))
    back = e if e.y > 0 else -e
    for k, r in enumerate(rings):      # each strap leaves the ring, lies over the hip, and loops through the sheath's ring
        a = top + back * (0.0045 * (2 * k - 1)) + down * 0.0085; p = []
        for t in np.linspace(0, 1, 22):
            q = a.lerp(r, t); s = lay(q, n, 0.0058, 0.0030); p.append(s if (s - q).dot(n) > 0 else q)
        for _ in range(4): p[1:-1] = [(p[i - 1] + p[i] * 2 + p[i + 1]) / 4 for i in range(1, len(p) - 1)]
        parts.append(set_mat(sweep('strap', p, lambda t: 0.0012, lambda t: 0.0058, n=18, power=5.0, up=tuple(n), round_ends=0.0012), dark))
        for t_ in (0, -1):                # the turned-over ends
            d = (p[1] - p[0]).normalized() if t_ == 0 else (p[-2] - p[-1]).normalized(); f = p[t_]
            lp = [f + d * z + n * 0.0026 for z in (-0.001, 0.004, 0.009, 0.013)]
            parts.append(set_mat(sweep('turn', lp, lambda t: 0.0011, lambda t: 0.0058, n=18, power=5.0, up=tuple(n), round_ends=0.0012), dark))
            parts.append(set_mat(rivets('rv', [(f + d * 0.0095 + n * 0.0036, n)], 0.0022, 0.0012, 12), steel))
    ob = join(parts, 'hanger'); inv = (Matrix.Translation(lift) @ F).inverted()
    sc = [BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])]
    print(side, 'touches body/blouse', [len(sc[0].overlap(t)) for t in tr])
    ob.data.transform(inv @ ob.matrix_world); ob.matrix_world = Matrix(); return ob


if __name__ == '__main__':
    root = sys.argv[1] if len(sys.argv) > 1 else 'out'
    for side in 'LR':
        reset(); ob = build(side, root); finish_piece(ob, f'{WHAT}Hanger_{side}', root, {}, res=1024, glow=0)
