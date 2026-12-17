"""Gehenna fortress pieces, added for the Malbork-style castle model: a show gable with pinnacled pilasters and blind lancets,
a polygonal three-storey chancel apse with buttresses and wimpergs, and a two-storey courtyard cloister bay.
Same grid as the rest of the kit: bay 4 m, storey 5 m, gable roofs span 9 m at a 52 degree pitch (ridge 5.76 above the eave)."""
from glib import *
import pieces_wall as W
from pieces_wall import shell, lancet_window, window_fill, arch_ring, FRONT, CORE, ROOM, XF, _Fr
from pieces_roof import tile_plane, ridge_roll, PITCH

RIDGE = 4.5 * math.tan(PITCH * DEG)          # 5.76: ridge height of a 9 m gable roof above its eave


def mini_pinnacle(P, x, y, z, r=0.28, h=2.2, rot=0.0):
    """A small square pinnacle: shaft with a cap band, crocketed needle and an iron tip."""
    P._new_part()
    P.cyl((x, y), r, z, z + h * 0.45, 'trim', n=4, r1=r * 0.92)
    P.cyl((x, y), r * 1.2, z + h * 0.45, z + h * 0.52, 'trim', n=4)
    P.cyl((x, y), r * 0.95, z + h * 0.52, z + h, 'marble', n=4, r1=0.02)
    for i in range(1, 4):
        zz = z + h * (0.52 + 0.14 * i)
        rr = r * 0.95 * (1 - 0.3 * i)
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            c = Vector((x + math.cos(a) * rr, y + math.sin(a) * rr, zz))
            P.spike(c, c + Vector((math.cos(a) * 0.14, math.sin(a) * 0.14, 0.12)), 0.035, 'trim', 0.01, n=4)
    P.spike((x, y, z + h - 0.05), (x, y, z + h + 0.45), 0.04, 'metal', 0.0, n=5)


# ---------------------------------------------------------------- show gable
def gable_show():
    """Decorated end gable for a 9 m gable roof: it stands on the end wall's top (z = 0 here) in the wall plane (weather side -y)
    and rises above the roof. Seven pilaster strips climb the rake and end in pinnacles; between them the wall steps up and
    holds blind lancet panels; a cusped rose sits in the middle. Pivot: middle of its foot, like the walls."""
    P = Piece('SM_Geh_Gable_Show_8m', 501)
    hw = 4.6
    def roof_z(x):
        return RIDGE * max(0.0, 1 - abs(x) / 4.5)
    xs = [-4.2, -2.8, -1.4, 0.0, 1.4, 2.8, 4.2]
    pil_w = 0.42
    tops = [roof_z(x) + 1.3 + (0.6 if x == 0 else 0.0) for x in xs]
    # stepped wall between the strips: each step reaches the roof line at its inner edge plus a parapet
    steps = []
    for a, b in zip(xs, xs[1:]):
        inner = min(abs(a), abs(b)) if a * b >= 0 else 0.0
        top = roof_z(inner) + 0.75
        steps.append(sbox(a, 0, b, top))
    strips = [sbox(x - pil_w / 2, 0, x + pil_w / 2, t) for x, t in zip(xs, tops)]
    body = unary_union(steps + [sbox(-hw, 0, hw, 0.6)])
    # blind lancet panels (recessed) and the rose
    panels = []
    for (a, b), st in zip(zip(xs, xs[1:]), steps):
        top = st.bounds[3]
        x0, x1 = a + pil_w / 2 + 0.22, b - pil_w / 2 - 0.22
        if top - 1.2 > 1.4:
            panels.append(pointed(x0, x1, 0.9, top - 1.0 - arch_height(x1 - x0, (x1 - x0) * 1.3), r=(x1 - x0) * 1.3))
    rose = circle(0.0, roof_z(0) * 0.55, 0.85)
    blind = unary_union(panels + [rose]).difference(unary_union(strips).buffer(0.08))
    wall = body.difference(unary_union(strips))
    P.masonry(wall.difference(blind), FRONT, 0, 0.3, 'marble', courses=(0.3, 0.45), widths=(0.6, 1.1))
    for q in polys_of(body.union(unary_union(strips))):
        P._new_part(); P.prism(rings(q.simplify(0.003)), CORE, 0, 0.2, 'marble', shade=0.6)
    for q in polys_of(body):
        P._new_part(); P.prism(rings(q.simplify(0.003)), ROOM, 0, 0.25, 'trim', shade=0.7)
    for q in polys_of(blind, 1e-3):                     # recessed back of every panel, a frame round it
        P._new_part(); P.prism(rings(q.simplify(0.003)), FRONT, -0.02, 0.06, 'trim', shade=0.55)
        ring = q.buffer(0.12, join_style=1).difference(q).intersection(wall)
        for r in polys_of(ring, 1e-3):
            P._new_part(); P.prism(rings(r.simplify(0.003)), FRONT, 0.28, 0.36, 'trim', bevel=0.015)
    # rose tracery: a cusped quatrefoil inside the circle
    qf = cusped_quatrefoil(0.0, roof_z(0) * 0.55, 0.62, 4)
    for q in polys_of(circle(0.0, roof_z(0) * 0.55, 0.85).difference(qf), 1e-3):
        P._new_part(); P.prism(rings(q.simplify(0.003)), FRONT, 0.06, 0.26, 'trim', bevel=0.012)
    # pilaster strips stand proud, with weathered caps and a pinnacle on each
    for x, t in zip(xs, tops):
        P._new_part(); P.prism(rings(sbox(x - pil_w / 2, 0, x + pil_w / 2, t)), FRONT, 0.2, 0.52, 'trim', bevel=0.03)
        P._new_part(); P.prism(rings(sbox(x - pil_w / 2, 0, x + pil_w / 2, t)), ROOM, 0.2, 0.4, 'trim', bevel=0.03)
        P.box(x - pil_w / 2 - 0.06, -0.58, t, x + pil_w / 2 + 0.06, 0.46, t + 0.14, 'trim', bevel=0.02)
        mini_pinnacle(P, x, -0.06, t + 0.14, r=0.24, h=1.6 if x else 2.6)
    # coping on every step
    for st in steps:
        a, _, b, top = st.bounds
        P.box(a, -0.5, top, b, 0.4, top + 0.12, 'trim', bevel=0.02)
    # base string course
    P._new_part(); P.prism(rings(sbox(-hw, 0.6, hw, 0.78)), FRONT, 0.28, 0.46, 'trim', bevel=0.02)
    P.col_box(-hw, -0.45, 0, hw, 0.45, 1.5)
    P.col_box(-3.0, -0.45, 1.5, 3.0, 0.45, RIDGE * 0.6)
    P.col_box(-1.2, -0.45, RIDGE * 0.6, 1.2, 0.45, RIDGE + 1.2)
    return P


# ---------------------------------------------------------------- chancel apse
def chancel_apse():
    """Three-storey polygonal apse: half a hexagon of 4 m facets (open side 8 m on local y = 0, the apse bulges to -y), 15 m to
    the cornice. Tall two-light lancets, stepped buttresses with pinnacles at the corners, a wimperg with a pinnacle over every
    facet, and a fish-scale half-pyramid roof whose apex meets the ridge of a 9 m nave roof (z 15 + 5.76)."""
    P = Piece('SM_Geh_Chancel_Apse_8m', 502)
    Ht = 15.0
    ap = 4.0 * math.sqrt(3) / 2                 # apothem 3.46
    old_h = W.H
    W.H = Ht
    for rot in (-60.0, 0.0, 60.0):
        XF[0], XF[1], XF[2] = rot, -ap, 0.0
        O, lights = lancet_window(P, 0, 2.2, 2, 0.78, 0.26, zs=10.2, quatrefoil=True)
        low = pointed(-0.45, 0.45, 0.9, 1.6, r=0.9)          # small crypt window under the great one
        shell(P, [O, low], Wd=4.0, Ht=Ht, string=False)
        window_fill(P, O, lights)
        window_fill(P, low, low.buffer(-0.12, join_style=2))
        # wimperg over the facet
        tri = Polygon([(-1.7, Ht), (1.7, Ht), (0, Ht + 2.6)])
        hole = pointed(-0.75, 0.75, Ht + 0.25, Ht + 0.9, r=1.4)
        P._new_part(); P.prism(rings(tri.difference(hole)), FRONT, 0.3, 0.55, 'trim', bevel=0.03)
        P._new_part(); P.prism(rings(hole), FRONT, 0.1, 0.18, 'marble', shade=0.5)
        fr = _Fr((0, 0, 0), (0, -1, 0))
        apex = fr(0, Ht + 2.6, 0.42)
        mini_pinnacle(P, apex.x, apex.y, apex.z, r=0.18, h=1.4)
        for s in (-1, 1):                                    # crockets up the rakes
            for i in range(1, 5):
                t = i / 5
                p = fr(s * 1.7 * (1 - t), Ht + 2.6 * t, 0.5)
                P.spike(p, p + Vector((0, 0, 0.22)) + (fr(s, 0, 0.5) - fr(0, 0, 0.5)) * 0.12, 0.045, 'trim', 0.01, n=4)
    XF[0], XF[1], XF[2] = 0.0, 0.0, 0.0
    W.H = old_h
    # buttresses on the four corners, set along the corner bisector, stepping back twice
    for ang in (180.0, 240.0, 300.0, 360.0):
        a = ang * DEG
        d = Vector((math.cos(a), math.sin(a), 0))
        if ang in (180.0, 360.0):
            d = Vector((math.cos(a), math.sin(a), 0)).lerp(Vector((0, -1, 0)), 0.5).normalized()
        c0 = Vector((4.0 * math.cos(a), 4.0 * math.sin(a), 0))
        t = Vector((-d.y, d.x, 0))
        for j, (depth, z0, z1) in enumerate(((1.5, 0.0, 6.0), (1.1, 6.0, 11.0), (0.75, 11.0, 15.2))):
            c = c0 + d * (depth / 2 + 0.1) + Vector((0, 0, (z0 + z1) / 2))
            P._new_part(); P.blk(c, (depth, 0.85 - 0.08 * j, z1 - z0), 'marble', basis=(d, t, Vector((0, 0, 1))), bevel=0.04)
            # sloped weathering at the top of each stage
            top = c0 + d * (depth + 0.1)
            a1, b1 = top + t * 0.45 + Vector((0, 0, z1)), top - t * 0.45 + Vector((0, 0, z1))
            a2, b2 = c0 + d * 0.3 + t * 0.45 + Vector((0, 0, z1 + 0.5)), c0 + d * 0.3 - t * 0.45 + Vector((0, 0, z1 + 0.5))
            P.slab([a1, b1, b2, a2], [a1 - Vector((0, 0, 0.15)), b1 - Vector((0, 0, 0.15)), b2 - Vector((0, 0, 0.15)), a2 - Vector((0, 0, 0.15))], 'trim')
        tip = c0 + d * 0.5
        mini_pinnacle(P, tip.x, tip.y, 15.6, r=0.32, h=3.2)
    # roof: three fish-scale triangles from the eave (z 15) to the apex over the open side's middle
    eave_ap = ap + 0.55
    hb = eave_ap * math.tan(30 * DEG)
    pitch = math.atan2(RIDGE, eave_ap)
    slen = math.hypot(RIDGE, eave_ap)
    for rot in (-60.0, 0.0, 60.0):
        fr = Frame((0, -eave_ap, Ht), (1, 0, 0), (0, math.cos(pitch), math.sin(pitch)), (0, -math.sin(pitch), math.cos(pitch))).moved(rot)
        tile_plane(P, fr, lambda v: hb * max(0.0, 1 - v / slen), slen, tw_n=13, L=0.56, ds=0.2, lift=0.1, th=0.026, vmax=slen - 0.25)
        a, b, tp = fr(-hb, 0, 0), fr(hb, 0, 0), Vector((0, 0, Ht + RIDGE))
        nrm = (b - a).cross(tp - a).normalized()
        P.slab([a, b, tp], [a - nrm * 0.2, b - nrm * 0.2, tp - nrm * 0.2], 'trim', shade=0.6)
        P._new_part(); P.box(-hb, -eave_ap - 0.12, -0.2, hb, -eave_ap + 0.12, 0.08, 'trim') if False else None
    for ang in (180.0, 240.0, 300.0, 360.0):                 # hip rolls
        a = ang * DEG
        r = eave_ap / math.cos(30 * DEG)
        ridge_roll(P, (r * math.cos(a), r * math.sin(a), Ht + 0.05), (0, 0, Ht + RIDGE + 0.02), r=0.15, crest=False)
    P.spike((0, -0.2, Ht + RIDGE - 0.1), (0, -0.2, Ht + RIDGE + 1.6), 0.12, 'metal', 0.0, n=5)
    P.col_box(-4.4, -ap - 0.5, 0, 4.4, 0.2, Ht)
    P.col_box(-3.0, -ap, Ht, 3.0, 0.0, Ht + RIDGE * 0.6)
    return P


# ---------------------------------------------------------------- cloister
def cloister_bay():
    """Two-storey cloister bay for a courtyard: open pointed arcade below, unglazed three-light tracery above, a vaulted walk
    3.2 m deep behind (towards +y, where it meets the wing wall's face) and a fish-scale lean-to roof. Arcade face on y = 0
    (courtyard side -y); pivot at the middle of its foot. Storeys 5 m, so its floor lines up with the wings'."""
    P = Piece('SM_Geh_Cloister_Bay_4m', 503)
    D = 3.2
    O = pointed(-1.35, 1.35, 0.55, 2.7, r=2.9)
    shell(P, [O], interior=True)
    P.box(-1.35, -0.4, 0.0, 1.35, 0.4, 0.55, 'trim', bevel=0.03)         # low sill wall under the arch
    XF[0], XF[1], XF[2] = 0.0, 0.0, 5.0
    O2, lights = lancet_window(P, 0, 0.9, 3, 0.6, 0.22, zs=2.4, quatrefoil=True)
    shell(P, [O2], plinth=False)
    window_fill(P, O2, lights, glass=False)
    XF[0], XF[1], XF[2] = 0.0, 0.0, 0.0
    # walk floors and the upper floor slab
    P.box(-2, 0.4, -0.05, 2, D, 0.05, 'floor')
    P.box(-2, 0.4, 4.78, 2, D, 5.05, 'floor')
    # ground-floor ribbed vault: a transverse pointed rib on the left edge and a diagonal pair across the bay
    frx = Frame((-2.0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    outer = pointed(0.0, D, 0.0, 3.3, r=D * 0.95)
    inner = pointed(0.22, D - 0.22, 0.0, 3.3, r=D * 0.95 - 0.22)
    band = outer.difference(inner).intersection(sbox(-1, 3.3, D + 1, 6))
    for q in polys_of(band, 1e-3):
        P._new_part(); P.prism(rings(q.simplify(0.003)), frx, -0.14, 0.14, 'trim', bevel=0.02)
    for s in (-1, 1):                                         # diagonal ribs as swept arcs
        pts = []
        for i in range(13):
            t = i / 12
            x = -2 + 4 * t if s > 0 else 2 - 4 * t
            y = 0.4 + (D - 0.4) * t
            z = 3.3 + 1.35 * math.sin(math.pi * t)
            pts.append(Vector((x, y, z)))
        P.sweep(pts, [(-0.09, -0.12), (0.09, -0.12), (0.09, 0.05), (-0.09, 0.05)], 'trim')
    P.box(-2, 0.4, 4.62, 2, D, 4.78, 'marble', shade=0.7)
    # wall shafts on the back (wing) side, carrying the ribs
    for x in (-1.9,):
        P.cyl((x, D - 0.12), 0.11, 0.0, 3.3, 'trim', n=8)
        P.cyl((x, D - 0.12), 0.16, 3.2, 3.42, 'trim', n=8)
    # lean-to roof from the arcade top (z 10) up to the wing wall
    rise = 1.6
    run = D + 0.7
    a = math.atan2(rise, run)
    slen = math.hypot(rise, run)
    fr = Frame((0, -0.55, 10.02), (1, 0, 0), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a)))
    tile_plane(P, fr, 2.0, slen, tw_n=7, L=0.56, ds=0.2, lift=0.1, th=0.026)
    q0, q1 = fr(-2, 0, 0), fr(2, 0, 0)
    r0, r1 = fr(2, slen, 0), fr(-2, slen, 0)
    P.slab([q0, q1, r0, r1], [p - fr.ez * 0.2 for p in (q0, q1, r0, r1)], 'trim', shade=0.6)
    P.col_box(-2, -0.45, 0, -1.35, 0.45, 5)
    P.col_box(1.35, -0.45, 0, 2, 0.45, 5)
    P.col_box(-2, -0.45, 0, 2, 0.45, 0.55)
    P.col_box(-2, -0.45, 2.7 + 1.4, 2, 0.45, 10)
    P.col_box(-2, 0.4, -0.05, 2, D, 0.05)
    P.col_box(-2, 0.4, 4.78, 2, D, 5.05)
    P.col_box(-2, -0.6, 10.0, 2, D, 11.6)
    return P
