"""Gehenna exterior wall pieces: black-marble ashlar, pointed portals, tracery windows, blind arcades, piers, parapets."""
from glib import *

W, H, T = 4.0, 5.0, 0.8
XF = [0.0, 0.0, 0.0]      # [rotation about Z in degrees, shift along local y before rotating, lift in z]: lets one wall builder make a tower face


def _f(o, ez):
    return Frame((o[0], o[1] + XF[1], o[2] + XF[2]), (1, 0, 0), (0, 0, 1), ez).moved(XF[0])


class _Fr:
    def __init__(s, o, ez):
        s._o, s._ez = o, ez
    def __getattr__(s, k):
        return getattr(_f(s._o, s._ez), k)
    def __call__(s, u, v, w=0.0):
        return _f(s._o, s._ez)(u, v, w)


FRONT = _Fr((0, -0.1, 0), (0, -1, 0))      # w from 0 to 0.3 -> y -0.1 .. -0.4 (weather face)
CORE = _Fr((0, -0.1, 0), (0, 1, 0))
ROOM = _Fr((0, 0.1, 0), (0, 1, 0))


def arch_ring(P, O, width=0.3, lift=0.07, mat='trim', outer=True):
    """Moulded archivolt round an opening: a stepped band that stands proud of the wall face."""
    clip = sbox(-W, 0, W, H - 0.7)
    ring = O.buffer(width, join_style=1, resolution=6).difference(O).intersection(clip)
    for q in polys_of(ring, 1e-3):
        P._new_part()
        P.prism(rings(q.simplify(0.003)), FRONT, 0.28, 0.3 + lift, mat, bevel=0.02)
    if outer:
        ring2 = O.buffer(width + 0.16, join_style=1, resolution=6).difference(O.buffer(width - 0.02, join_style=1, resolution=6)).intersection(clip)
        for q in polys_of(ring2, 1e-3):
            P._new_part()
            P.prism(rings(q.simplify(0.003)), FRONT, 0.28, 0.3 + lift * 0.5, 'marble', bevel=0.012)


def bands(P, O=None, plinth=True, string=True, cornice=True, Wd=W, Ht=H):
    """Plinth, string course and corbelled cornice: run the full width so neighbours butt flush."""
    hw = Wd / 2
    def cut(r):
        return r.difference(O) if O is not None else r
    if plinth:
        for q in polys_of(cut(sbox(-hw, 0, hw, 0.7))):
            P._new_part(); P.prism(rings(q), FRONT, 0.28, 0.44, 'trim', bevel=0.035)
        for q in polys_of(cut(sbox(-hw, 0.7, hw, 0.82))):
            P._new_part(); P.prism(rings(q), FRONT, 0.28, 0.38, 'trim', bevel=0.03)
    if string:
        for q in polys_of(cut(sbox(-hw, 2.46, hw, 2.58))):
            P._new_part(); P.prism(rings(q), FRONT, 0.28, 0.4, 'trim', bevel=0.02)
    if cornice:
        P._new_part(); P.prism(rings(sbox(-hw, Ht - 0.3, hw, Ht)), FRONT, 0.28, 0.62, 'trim', bevel=0.03)
        P._new_part(); P.prism(rings(sbox(-hw, Ht - 0.42, hw, Ht - 0.3)), FRONT, 0.28, 0.5, 'marble', bevel=0.02)
        n = int(round(Wd / 0.5))
        for i in range(n):                                  # corbel blocks with a little trefoil arch between them
            x = -hw + (i + 0.5) * Wd / n
            P._new_part()
            P.prism(rings(Polygon([(x - 0.11, Ht - 0.42), (x + 0.11, Ht - 0.42), (x + 0.09, Ht - 0.68), (x - 0.09, Ht - 0.68)])), FRONT, 0.28, 0.56, 'trim', bevel=0.015)
        # inner crown on the room side
        P._new_part(); P.prism(rings(sbox(-hw, Ht - 0.22, hw, Ht)), ROOM, 0.28, 0.4, 'trim', bevel=0.025)


def shell(P, openings=(), Wd=W, Ht=H, plinth=True, string=True, cornice=True, ring=True, cut_bands=None, interior=True, extra_region=None):
    hw = Wd / 2
    O = unary_union(list(openings)) if openings else None
    region = sbox(-hw, 0, hw, Ht)
    if O is not None:
        region = region.difference(O)
    P.masonry(region, FRONT, 0, 0.3, 'marble')
    for q in polys_of(region):
        P._new_part(); P.prism(rings(q), CORE, 0, 0.2, 'marble', shade=0.6)
    if interior:
        P.masonry(region, ROOM, 0, 0.3, 'trim', courses=(0.8, 1.25), widths=(0.9, 1.9), joint=0.02, bevel=0.02, tilt=0.004)
    if ring:
        for o in openings:
            arch_ring(P, o)
    bands(P, O if cut_bands is None else cut_bands, plinth, string, cornice, Wd, Ht)
    return O


def walls_collision(P, openings, Wd=W, Ht=H, solid_glass=False):
    hw = Wd / 2
    if not openings or solid_glass:
        P.col_box(-hw, -0.5, 0, hw, 0.4, Ht)
        return
    for o in openings:                      # one opening at a time (door-like: open to the ground)
        x0, z0, x1, z1 = o.bounds
        P.col_box(-hw, -0.5, 0, x0, 0.4, Ht)
        P.col_box(x1, -0.5, 0, hw, 0.4, Ht)
        P.col_box(x0, -0.5, 2.7, x1, 0.4, Ht)


# ---------------------------------------------------------------- windows
def lancet_window(P, cx, z0, lights=2, light_w=0.85, mull=0.3, zs=None, r_k=1.35, oculus=True, quatrefoil=False, glass=True):
    """Tracery window: `lights` pointed lancets divided by mullions under a rose/oculus. Returns the whole opening polygon."""
    total = lights * light_w + (lights - 1) * mull + 0.4      # frame stone left and right of the lights is part of the opening
    x0, x1 = cx - total / 2, cx + total / 2
    zs = zs or z0 + 1.9 + (lights - 2) * 0.15
    O = pointed(x0, x1, z0, zs, r=total * 1.0)
    lancets = []
    lx = x0 + 0.2
    lz = zs - 0.6
    for i in range(lights):
        a, b = lx + i * (light_w + mull), lx + i * (light_w + mull) + light_w
        lancets.append(pointed(a, b, z0 + 0.0, lz, r=light_w * r_k))
    apex = zs + arch_height(total, total)
    rose = None
    if oculus:
        rr = min(total * 0.27, (apex - (lz + arch_height(light_w, light_w * r_k)) - 0.16) / 2 + 0.02)
        rcz = lz + arch_height(light_w, light_w * r_k) + 0.1 + rr
        rose = cusped_quatrefoil(cx, rcz, rr * 1.0, 4) if quatrefoil else circle(cx, rcz, rr)
    openings = unary_union(lancets + ([rose] if rose is not None else []))
    return O, openings


def window_fill(P, O, lights_poly, glass=True):
    """Tracery stone = opening minus the glazed lights; glass slab in the lights."""
    tracery = O.difference(lights_poly)
    for q in polys_of(tracery, 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.002)), FRONT, -0.1, 0.22, 'trim', bevel=0.018)
    if glass:
        for q in polys_of(lights_poly.buffer(0.01), 1e-4):
            P._new_part(); P.prism(rings(q.simplify(0.002)), _Fr((0, 0, 0), (0, 1, 0)), -0.015, 0.015, 'glass')


def wall_plain():
    P = Piece('SM_Geh_Wall_4m', 11)
    shell(P)
    walls_collision(P, [])
    return P


def wall_door():
    P = Piece('SM_Geh_Wall_Portal_4m', 12)
    O = pointed(-1.0, 1.0, 0, 2.0, r=2.2)
    shell(P, [O], plinth=True, string=False)
    # carved jamb shafts (colonettes) in the reveal-face: thin shafts either side
    for s in (-1, 1):
        P.cyl((s * 1.28, -0.5), 0.07, 0.3, 2.7, 'trim', n=10)
        P.cyl((s * 1.28, -0.5), 0.1, 0.0, 0.3, 'trim', n=10)
        P.cyl((s * 1.28, -0.5), 0.11, 2.7, 2.85, 'trim', n=10)
    walls_collision(P, [O])
    return P


def wall_window():
    P = Piece('SM_Geh_Wall_Window_4m', 13)
    O, lights = lancet_window(P, 0, 1.0, 2, 0.7, 0.26, zs=2.2)
    shell(P, [O])
    window_fill(P, O, lights)
    walls_collision(P, [O], solid_glass=True)
    return P


def wall_window_great():
    P = Piece('SM_Geh_Wall_Window_Great_4m', 14)
    O, lights = lancet_window(P, 0, 0.7, 3, 0.62, 0.24, zs=1.7, quatrefoil=True)
    shell(P, [O])
    window_fill(P, O, lights)
    walls_collision(P, [O], solid_glass=True)
    return P


def wall_blind_arcade():
    P = Piece('SM_Geh_Wall_Arcade_Blind_4m', 15)
    arcs = [pointed(x - 0.55, x + 0.55, 0.95, 2.7, r=1.4) for x in (-1.25, 0, 1.25)]
    O = unary_union(arcs)
    shell(P, arcs, ring=False)
    for a, x in zip(arcs, (-1.25, 0, 1.25)):          # recessed back wall with a trefoil and a carved ogee hood
        P._new_part(); P.prism(rings(a.buffer(0.0)), CORE, -0.25, 0.0, 'trim', shade=0.8)
        P._new_part(); P.prism(rings(a.buffer(-0.1, join_style=2)), FRONT, 0.0, 0.05, 'marble')
    for a in arcs:
        arch_ring(P, a, 0.16, 0.06, outer=False)
    walls_collision(P, [], solid_glass=True)
    return P


def wall_low_parapet_pierced():
    """A 1.4 m pierced parapet wall (roof/wall-walk edge) with quatrefoils, coping and corner-free flush ends."""
    P = Piece('SM_Geh_Parapet_Pierced_4m', 16)
    holes = [cusped_quatrefoil(x, 0.62, 0.34) for x in (-1.5, -0.5, 0.5, 1.5)]
    region = sbox(-2, 0, 2, 1.1).difference(unary_union(holes))
    P.masonry(region, FRONT, 0, 0.3, 'marble', courses=(0.26, 0.38), widths=(0.9, 1.4))
    for q in polys_of(region):
        P._new_part(); P.prism(rings(q), CORE, 0, 0.2, 'marble', shade=0.6)
    P.masonry(region, ROOM, 0, 0.3, 'marble', courses=(0.26, 0.38), widths=(0.9, 1.4))
    P._new_part(); P.prism(rings(sbox(-2, 1.1, 2, 1.32)), _Fr((0, 0.0, 0), (0, -1, 0)), -0.45, 0.5, 'trim', bevel=0.04)
    for x in (-2, 2):
        pass
    P.col_box(-2, -0.45, 0, 2, 0.45, 1.32)
    return P


