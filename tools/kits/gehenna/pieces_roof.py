"""Gehenna roofs: steep fish-scale tile (every scale is real geometry), ridges, spires, gable ends, dormers.
Every roof also has a _Tex twin: same frame, ridges and hips, but the slopes are a smooth deck with slope-aligned UVs
(1 UV = 1 m, U along the eave, V up the slope) so a fish-scale texture (with Nanite displacement) can be laid on it."""
from glib import *
from pieces_wall import W as BAY

PITCH = 52.0


def tile_plane(P, fr, half_w, Ltot, tw_n=17, L=0.34, ds=0.125, lift=0.05, th=0.018, v0=-0.06, vmax=None):
    """Lay fish-scale tiles on a plane. fr = Frame(origin at the middle of the eave, ex along the eave, ey up the slope, ez out of the roof).
    half_w: constant or function of v (half the width at slope height v). Rows start at the eave and every row is shifted half a scale."""
    hwf = half_w if callable(half_w) else (lambda v: half_w)
    hw0 = hwf(0)
    tw = 2 * hw0 / tw_n
    rr = tw / 2
    arc = [(rr * math.cos(a * math.pi / 5.0), -(L - rr) - rr * math.sin(a * math.pi / 5.0)) for a in range(6)]       # right side round the bottom to the left
    outline = [(-rr, 0), (rr, 0)] + arc[::-1] if False else [(-rr, 0), (rr, 0)] + arc + []
    # pointed dragon scale (same shape as the Gehenna city set): straight flanks down to 40% of the length, then curved flanks meeting in a sharp tip
    flank = [(rr * (1 - t ** 1.8), -(0.4 * L + 0.6 * L * t)) for t in np.linspace(0.0, 1.0, 7)]
    base = Polygon([(-rr, 0), (rr, 0)] + flank + [(-x, y) for x, y in flank[::-1][1:]]).buffer(0)
    vtop = v0 + L
    i = 0
    vmax = vmax if vmax is not None else Ltot
    while vtop - L < vmax - 0.02:
        hw = hwf(max(0.0, vtop - L * 0.5))
        hwb = hwf(max(0.0, vtop - L))
        lim = min(hw, hwb) if callable(half_w) else hw
        n = int(2 * lim / tw) + 2
        off = (0.5 * tw if i % 2 else 0.0)
        for k in range(-n, n + 1):
            u = k * tw + off
            if abs(u) - rr > lim + 1e-6:
                continue
            clip = sbox(-lim, -9, lim, 9)
            poly = Polygon([(x + u, y + vtop) for x, y in base.exterior.coords[:-1]]).intersection(clip) if abs(u) + rr > lim else \
                Polygon([(x + u, y + vtop) for x, y in base.exterior.coords[:-1]])
            if poly.is_empty or poly.geom_type != 'Polygon' or poly.area < 4e-3:
                continue
            ring = list(poly.exterior.coords)[:-1]
            vt, vb = vtop, vtop - L
            fr_pts, bk_pts = [], []
            for (x, y) in ring:
                lf = lift * max(0.0, min(1.0, (vt - y) / L)) ** 1.6
                fr_pts.append(fr(x, y, 0.012 + lf + th + P.r.uniform(0, 0.004)))
                bk_pts.append(fr(x, y, 0.012 + lf))
            P.part = P.r.random()
            P.shade = 0.8 + 0.2 * P.r.random()
            P.slab(fr_pts, bk_pts, 'tile')
        vtop += ds
        i += 1


def slope_deck(P, fr, half_w, Ltot, cell=0.5, th=0.06, lift=0.012):
    """Smooth tile deck on a slope frame (same frame as tile_plane), as a grid of quads with slope UVs. half_w: const or f(v)."""
    hwf = half_w if callable(half_w) else (lambda v: half_w)
    nv = max(2, int(math.ceil(Ltot / cell)))
    nu = max(2, int(math.ceil(2 * hwf(0) / cell)))
    bm = P.bm
    mi = MAT_ORDER.index('tile')
    def ring(z):
        rows = []
        for j in range(nv + 1):
            v = Ltot * j / nv
            hw = hwf(min(v, Ltot - 1e-4)) if j < nv else hwf(Ltot)
            rows.append([bm.verts.new(fr(-hw + 2 * hw * i / nu, v, z)) for i in range(nu + 1)])
        return rows
    top, bot = ring(lift + th), ring(lift)
    new = []
    def face(vs):
        try:
            f = bm.faces.new(vs)
        except ValueError:
            return
        f[P.lm] = mi; f[P.lk] = 0.9; f[P.la] = P.r.random()
        new.append(f)
    for j in range(nv):
        for i in range(nu):
            face([top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]])
            face([bot[j][i], bot[j + 1][i], bot[j + 1][i + 1], bot[j][i + 1]])
    for j in range(nv):                              # side edges
        face([top[j][0], top[j + 1][0], bot[j + 1][0], bot[j][0]])
        face([top[j][nu], bot[j][nu], bot[j + 1][nu], top[j + 1][nu]])
    for i in range(nu):                              # eave edge and top edge
        face([top[0][i], bot[0][i], bot[0][i + 1], top[0][i + 1]])
        face([top[nv][i], top[nv][i + 1], bot[nv][i + 1], bot[nv][i]])
    bmesh.ops.remove_doubles(bm, verts=[v for row in top + bot for v in row], dist=1e-5)
    P.uv_sets.append(([f for f in new if f.is_valid], Vector(fr(0, 0, 0)), Vector(fr.ex).normalized(), Vector(fr.ey).normalized()))


def ridge_roll(P, a, b, r=0.17, mat='trim', crest=True, step=1.0):
    a, b = Vector(a), Vector(b)
    prof = [(r * math.cos(2 * math.pi * k / 8), r * math.sin(2 * math.pi * k / 8)) for k in range(8)]
    P.sweep([a, b], prof, mat)
    if crest:
        n = max(1, int(round((b - a).length / step)))
        for i in range(n):
            p = a + (b - a) * ((i + 0.5) / n)
            P.spike(p + Vector((0, 0, 0.05)), p + Vector((0, 0, 0.5)), 0.09, 'metal', 0.0, n=4)


def gable_shell(P, span=9.0, x0=-2.0, x1=2.0, pitch=PITCH, th=0.2):
    hh = span / 2
    h = hh * math.tan(pitch * DEG)
    outer = Polygon([(-hh, 0), (hh, 0), (0, h)])
    inner = outer.buffer(-th, join_style=2)
    ring = outer.difference(inner)
    fr = Frame((x0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    for q in polys_of(ring):
        P._new_part(); P.prism(rings(q), fr, 0, x1 - x0, 'trim', shade=0.6)
    return h, hh


def roof_gable(end=False, span=9.0, name=None, tex=False):
    """Gable roof bay: 4 m along x, span across y; eave line at z = 0, ridge at the middle. end=True adds a marble gable wall on +x."""
    nm = name or ('SM_Geh_Roof_Gable_End_4m' if end else 'SM_Geh_Roof_Gable_4m')
    P = Piece(nm + ('_Tex' if tex else ''), 31 + end)
    h, hh = gable_shell(P, span)
    th = PITCH * DEG
    slen = hh / math.cos(th)
    for sgn in (1, -1):
        fr = Frame((0, sgn * hh, 0), (1, 0, 0), (0, -sgn * math.cos(th), math.sin(th)), (0, sgn * math.sin(th), math.cos(th)))
        if tex:
            slope_deck(P, fr, 2.0, slen)
        else:
            tile_plane(P, fr, 2.0, slen, tw_n=11, L=0.56, ds=0.2, lift=0.1, th=0.026)
    ridge_roll(P, (-2, 0, h + 0.02), (2, 0, h + 0.02))
    # eaves fascia
    for sgn in (1, -1):
        P._new_part(); P.box(-2, sgn * hh - 0.1 + (0.0 if sgn > 0 else -0.0), -0.2, 2, sgn * hh + 0.1, 0.1, 'trim', bevel=0.03) if False else None
        P.box(-2, sgn * hh - 0.12, -0.22, 2, sgn * hh + 0.12, 0.08, 'trim', bevel=0.03)
    if end:
        # marble gable wall on +x with a rose window, rake coping
        tri = Polygon([(-hh + 0.15, 0.0), (hh - 0.15, 0.0), (0, h - 0.5)])
        rose = cusped_quatrefoil(0, h * 0.42, h * 0.2, 6)
        reg = tri.difference(rose)
        fr = Frame((2.0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
        frb = Frame((2.0, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0))
        P.masonry(reg, fr.moved(0), 0, 0.12 - 0.02, 'marble', courses=(0.34, 0.48), widths=(0.6, 1.1))
        for q in polys_of(rose.buffer(0.07).difference(rose)):
            P._new_part(); P.prism(rings(q), fr, 0, 0.16, 'trim', bevel=0.02)
        for sgn in (1, -1):
            a = Vector((2.0, sgn * hh, 0.0)); b = Vector((2.0, 0, h))
            ridge_roll(P, a + Vector((0, 0, 0.05)), b, r=0.16, crest=False)
        P.spike((2.0, 0, h), (2.0, 0, h + 1.0), 0.16, 'metal', 0.0, n=5)
    P.col_box(-2, -hh, -0.2, 2, hh, 1.2)
    P.col_box(-2, -hh * 0.7, 1.2, 2, hh * 0.7, h * 0.55)
    P.col_box(-2, -hh * 0.3, h * 0.55, 2, hh * 0.3, h)
    return P


def roof_pyramid(name, base, height, tw_n, seed, crockets=True, finial=2.0, lift=0.1, L=0.56, ds=0.2, hip_r=0.15, flare=True, tex=False):
    """Square pyramid roof / spire. Eave at z = 0, 4 faces tiled with fish-scales, hips rolled, spike finial."""
    P = Piece(name + ('_Tex' if tex else ''), seed)
    hb = base / 2
    slen = math.sqrt(height ** 2 + hb ** 2)
    # solid core (hollow shell 0.2)
    for sgn in range(4):
        rot = 90 * sgn
        pitch_ang = math.atan2(height, hb)
        fr0 = Frame((0, -hb, 0), (1, 0, 0), (0, math.cos(pitch_ang), math.sin(pitch_ang)), (0, -math.sin(pitch_ang), math.cos(pitch_ang)))
        fr = fr0.moved(rot)
        if tex:
            slope_deck(P, fr, lambda v: hb * max(0.0, 1 - v / slen), slen - 0.05)
        else:
            tile_plane(P, fr, lambda v: hb * max(0.0, 1 - v / slen), slen, tw_n=tw_n, L=L, ds=ds, lift=lift, th=0.024, vmax=slen - 0.3)
        # shell: a thin triangular slab under the tiles
        tri = [(-hb, 0), (hb, 0), (0, slen)]
        fr1 = Frame(fr.o, fr.ex, fr.ey, -fr.ez)
        P._new_part(); P.prism([tri], fr1, 0.0, 0.0 + 0.0001, 'trim') if False else None
        a = [fr(*p, 0.0) for p in tri]
        b = [fr(*p, -0.22) for p in tri]
        P.slab(b[::-1] if False else a, b, 'trim', shade=0.6)
    apex = Vector((0, 0, height))
    for k in range(4):
        c = Vector((hb * (1 if k in (0, 3) else -1), hb * (1 if k in (0, 1) else -1), 0))
        ridge_roll(P, c + Vector((0, 0, 0.0)), apex, r=hip_r, crest=False)
        if crockets:
            n = int(height / 0.9)
            for i in range(1, n):
                t = i / n
                p = c.lerp(apex, t)
                d = Vector((c.x, c.y, 0)).normalized()
                P.spike(p, p + d * 0.28 + Vector((0, 0, 0.22)), 0.07, 'trim', 0.015, n=5)
    P.spike(apex + Vector((0, 0, -0.2)), apex + Vector((0, 0, finial)), 0.14, 'metal', 0.0, n=6)
    P.cyl((0, 0), 0.26, height - 0.1, height + 0.12, 'metal', n=8)
    P.col_box(-hb, -hb, 0, hb, hb, height * 0.35)
    P.col_box(-hb * 0.5, -hb * 0.5, height * 0.35, hb * 0.5, hb * 0.5, height * 0.8)
    return P


def roof_spire_tower(tex=False):
    return roof_pyramid('SM_Geh_Roof_Spire_Square_6m', 6.6, 11.0, 15, 41, tex=tex)


def roof_pavilion(tex=False):
    return roof_pyramid('SM_Geh_Roof_Pyramid_8m', 9.0, 7.5, 20, 42, finial=1.6, tex=tex)


def roof_needle(tex=False):
    return roof_pyramid('SM_Geh_Spire_Needle_4m', 4.4, 11.5, 10, 43, finial=2.2, L=0.44, ds=0.165, hip_r=0.12, tex=tex)
