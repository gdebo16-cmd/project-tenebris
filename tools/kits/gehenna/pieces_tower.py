"""Gehenna towers (square by default), buttresses, flying buttresses, pinnacles, gargoyles, parapets."""
from glib import *
import pieces_wall as W
from pieces_wall import shell, arch_ring, lancet_window, window_fill, bands, FRONT, ROOM, CORE, XF, _Fr
from pieces_roof import ridge_roll


def face(rot, ty):
    XF[0], XF[1] = rot, ty


def masonry_box(P, x0, y0, z0, x1, y1, z1, faces='NSEW', top=None, mat='marble', depth=0.3, bevel=0.02, skin=0.12):
    """A solid block of tight masonry (hand-laid on each chosen face). N = -y face, S = +y, W = -x, E = +x."""
    core = Frame((x0 + skin, y0 + skin, z0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
    P._new_part()
    P.prism([[(0, 0), (x1 - x0 - 2 * skin, 0), (x1 - x0 - 2 * skin, z1 - z0 - 0.03), (0, z1 - z0 - 0.03)]], core, 0, y1 - y0 - 2 * skin, 'marble', shade=0.55)
    spec = {'N': (Frame((x0, y0, z0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), x1 - x0),
            'S': (Frame((x1, y1, z0), (-1, 0, 0), (0, 0, 1), (0, -1, 0)), x1 - x0),
            'W': (Frame((x0, y1, z0), (0, -1, 0), (0, 0, 1), (1, 0, 0)), y1 - y0),
            'E': (Frame((x1, y0, z0), (0, 1, 0), (0, 0, 1), (-1, 0, 0)), y1 - y0)}
    for f in faces:
        fr, w = spec[f]
        P.masonry(sbox(0, 0, w, z1 - z0), fr, 0, depth, mat, bevel=bevel, tilt=0.008, courses=(0.3, 0.46), widths=(0.5, 0.95))
    if top:
        P._new_part()
        P.prism([[(0, 0), (x1 - x0, 0), (x1 - x0, y1 - y0), (0, y1 - y0)]], Frame((x0, y0, z1), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, top, 'trim', bevel=0.03)


def weathering(P, x0, x1, y_out, y_in, z, rise=0.28, mat='trim'):
    """A sloping stone cap (set-off) running along x, higher at y_in (next step) and lower at y_out."""
    pg = Polygon([(y_out - 0.05, z - 0.04), (y_in, z - 0.04), (y_in, z + rise), (y_out - 0.05, z + 0.02)])
    P._new_part()
    P.prism(rings(pg), Frame((x0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, x1 - x0, mat, bevel=0.025)


# ---------------------------------------------------------------- buttresses
def buttress_pier():
    """Stepped buttress against a wall (wall centre line at y = 0, outer face at -0.4). Weathered set-offs; pinnacle goes on top."""
    P = Piece('SM_Geh_Buttress_Pier_5m', 51)
    steps = [(0.0, 2.0, 1.6, 1.3), (2.0, 3.8, 1.2, 1.1), (3.8, 5.0, 0.8, 0.95)]
    for (za, zb, proj, w) in steps:
        y_out = -0.4 - proj
        masonry_box(P, -w / 2, y_out, za, w / 2, -0.3, zb, faces='NWE')
        if zb < 5.0:
            nxt = [s for s in steps if s[0] == zb][0]
            weathering(P, -w / 2, w / 2, y_out, -0.4 - nxt[2], zb)
    P.box(-0.55, -1.45, 4.95, 0.55, -0.35, 5.05, 'trim', bevel=0.03)
    P.col_box(-0.65, -2.0, 0, 0.65, -0.3, 5.05)
    return P


def pier_corner():
    """Corner pier 1.2 x 1.2 m, sits on a wall corner node: it stands proud of both faces and hides the seam."""
    P = Piece('SM_Geh_Pier_Corner_5m', 52)
    masonry_box(P, -0.6, -0.6, 0, 0.6, 0.6, 1.0, depth=0.3)
    P.box(-0.68, -0.68, 0.0, 0.68, 0.68, 0.5, 'trim', bevel=0.04)
    masonry_box(P, -0.58, -0.58, 1.0, 0.58, 0.58, 4.6)
    P.box(-0.7, -0.7, 2.45, 0.7, 0.7, 2.57, 'trim', bevel=0.025)
    P.box(-0.72, -0.72, 4.6, 0.72, 0.72, 5.0, 'trim', bevel=0.04)
    P.box(-0.66, -0.66, 4.45, 0.66, 0.66, 4.6, 'marble', bevel=0.02)
    P.col_box(-0.72, -0.72, 0, 0.72, 0.72, 5.0)
    return P


def pinnacle(name, base, shaft, spire, seed, gablets=True):
    P = Piece(name, seed)
    hb = base / 2
    P.box(-hb, -hb, 0, hb, hb, 0.35, 'trim', bevel=0.03)
    masonry_box(P, -hb + 0.06, -hb + 0.06, 0.35, hb - 0.06, hb - 0.06, 0.35 + shaft, depth=0.12, skin=0.05)
    zt = 0.35 + shaft
    P.box(-hb - 0.04, -hb - 0.04, zt, hb + 0.04, hb + 0.04, zt + 0.16, 'trim', bevel=0.03)
    if gablets:                                   # a little gabled niche on every side with a pointed opening
        for k in range(4):
            a = k * math.pi / 2
            n = Vector((math.cos(a), math.sin(a), 0))
            t = Vector((-math.sin(a), math.cos(a), 0))
            base_c = n * (hb + 0.02) + Vector((0, 0, zt + 0.16))
            hw = hb * 0.7
            tri = [base_c + t * hw, base_c - t * hw, base_c + Vector((0, 0, hb * 1.5))]
            ap = tri[2]
            P.slab([tri[0], tri[1], ap], [p - n * 0.1 for p in (tri[0], tri[1], ap)], 'trim')
            P.spike(base_c + Vector((0, 0, hb * 1.35)) + n * 0.02, base_c + Vector((0, 0, hb * 1.35)) + n * 0.2 + Vector((0, 0, 0.12)), 0.05, 'trim', 0.015, n=4)
    z0 = zt + 0.16 + (hb * 0.5 if gablets else 0)
    tip = z0 + spire
    for k in range(4):                            # square spire with crockets
        a = k * math.pi / 2 + math.pi / 4
        c = Vector((math.cos(a) * hb * 1.41 * 0.78, math.sin(a) * hb * 1.41 * 0.78, z0))
        P.spike(c, Vector((0, 0, tip)), 0.07, 'trim', 0.02, n=4)
        for i in range(1, int(spire / 0.5)):
            t = i / int(spire / 0.5)
            p = c.lerp(Vector((0, 0, tip)), t)
            d = Vector((c.x, c.y, 0)).normalized()
            P.spike(p, p + d * 0.2 + Vector((0, 0, 0.18)), 0.05, 'trim', 0.01, n=4)
    pg = Polygon([(-hb * 0.78, 0), (hb * 0.78, 0), (0, spire)])
    for k in range(4):
        fr = Frame((0, 0, z0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
        fr = Frame((0, 0, z0), (1, 0, 0), (0, math.sin(math.atan2(spire, hb * 0.78)) * 0 + 0.0, 1), (0, 1, 0)).moved(90 * k)
        # sloped triangular face: build as a slab from base edge to tip
        a, b = Vector((-hb * 0.78, -hb * 0.78, z0)), Vector((hb * 0.78, -hb * 0.78, z0))
        R = Matrix.Rotation(k * math.pi / 2, 3, 'Z')
        a, b = R @ a, R @ b
        tp = Vector((0, 0, tip))
        nrm = (b - a).cross(tp - a).normalized()
        P.slab([a, b, tp], [a - nrm * 0.08, b - nrm * 0.08, tp - nrm * 0.08], 'marble')
    P.spike((0, 0, tip - 0.05), (0, 0, tip + 0.5), 0.05, 'metal', 0.0, n=5)
    P.col_box(-hb, -hb, 0, hb, hb, zt + 0.2)
    return P


def pinnacle_small():
    return pinnacle('SM_Geh_Pinnacle_Small_3m', 0.9, 0.9, 1.5, 53)


def pinnacle_great():
    return pinnacle('SM_Geh_Pinnacle_Great_5m', 1.3, 1.8, 2.4, 54)


def flying_buttress():
    """Flyer: a pierced, voussoir-jointed arch from a pier (at y = -4.4) up to the wall (y = -0.4). Pivot on the wall face at the flyer's foot."""
    P = Piece('SM_Geh_Buttress_Flying_4m', 55)
    S = 4.0
    n = 40
    def z_in(s):
        return 0.15 + 1.5 * (1 - s / S) + 0.55 * math.sin(math.pi * s / S)
    def z_out(s):
        return z_in(s) + 0.62
    pts_in = [(s, z_in(s)) for s in [S * i / n for i in range(n + 1)]]
    pts_out = [(s, z_out(s)) for s in [S * i / n for i in range(n + 1)]]
    poly = Polygon(pts_in + pts_out[::-1]).buffer(0)
    holes = unary_union([circle(S * f, z_in(S * f) + 0.31, 0.2) for f in (0.22, 0.5, 0.78)])
    fl = poly.difference(holes)
    fr = Frame((-0.33, -0.4, 0), (0, -1, 0), (0, 0, 1), (1, 0, 0))     # u = distance out from the wall, v = height, depth across x
    segs = 14
    for i in range(segs):                                            # voussoir-jointed
        piece = fl.intersection(sbox(S * i / segs + 0.01, -1, S * (i + 1) / segs - 0.01, 9))
        for q in polys_of(piece):
            P._new_part(); P.prism(rings(q.simplify(0.003)), fr, 0, 0.66, 'marble', bevel=0.02, tilt=0.006)
    # coping and a row of crockets along the top
    top = [(-0.0, 0), ]
    for i in range(0, 8):
        s = S * (i + 0.5) / 8
        p = Vector((0, -0.4 - s, z_out(s) + 0.03))
        P.spike(p, p + Vector((0, 0.14, 0.2)), 0.06, 'trim', 0.015, n=4)
    P.col_box(-0.33, -4.4, 0.1, 0.33, -0.4, 2.2)
    return P


def buttress_pier_tall():
    """Outer pier for flying buttresses: 1.4 square, 10 m tall in two stacks, stepped; pinnacle goes on top."""
    P = Piece('SM_Geh_Buttress_Pier_Outer_5m', 56)
    masonry_box(P, -0.7, -0.7, 0, 0.7, 0.7, 0.8)
    P.box(-0.8, -0.8, 0, 0.8, 0.8, 0.45, 'trim', bevel=0.04)
    masonry_box(P, -0.62, -0.62, 0.8, 0.62, 0.62, 4.5)
    P.box(-0.72, -0.72, 4.5, 0.72, 0.72, 5.0, 'trim', bevel=0.04)
    for k in range(4):                           # blind pointed panel on each face
        a = k * math.pi / 2
        n = Vector((math.cos(a), math.sin(a), 0))
        t = Vector((-n.y, n.x, 0))
        pg = pointed(-0.3, 0.3, 0.0, 1.4, r=0.7)
        ps = [(u, v) for u, v in pg.exterior.coords[:-1]]
        front = [Vector((0, 0, 1.2 + v)) + t * u + n * (0.63 + 0.03) for u, v in ps]
        back = [p - n * 0.05 for p in front]
        P.slab(front[::-1] if False else front, back, 'trim')
    P.col_box(-0.8, -0.8, 0, 0.8, 0.8, 5.0)
    return P


# ---------------------------------------------------------------- gargoyles
def lump(P, c, r, mat='marble', amp=0.1, basis=None, n=(14, 9), shade=None, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=n[0], v_segments=n[1], radius=1.0)
    sd = Vector((P.r.uniform(0, 50),) * 3)
    for v in bm.verts:
        p = v.co.copy()
        w = noise.noise(p * 2.0 + sd) * amp
        v.co = Vector((p.x * r[0] * (1 + w), p.y * r[1] * (1 + w), p.z * r[2] * (1 + w)))
    M = Matrix.Translation(Vector(c))
    if basis is not None:
        ax, ay, az = [Vector(a).normalized() for a in basis]
        M = M @ Matrix(((ax.x, ay.x, az.x, 0), (ax.y, ay.y, az.y, 0), (ax.z, ay.z, az.z, 0), (0, 0, 0, 1)))
    bm.transform(M)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    P._new_part()
    P.merge(bm, mat, shade)
    bm.free()


def gargoyle(name, seed, spout=True, perched=False):
    """A crouched stone demon. Spout version juts out of a wall (back at y = 0, head towards -y, mouth open as a water spout);
    perched version sits on a ledge facing -y with folded wings."""
    P = Piece(name, seed)
    # base block bonded into the wall
    P.box(-0.4, -0.35, 0.0, 0.4, 0.2, 0.5, 'trim', bevel=0.03)
    y = -0.35
    body_z = 0.62
    lump(P, (0, y - 0.45, body_z + 0.1), (0.36, 0.65, 0.32), amp=0.09, basis=((1, 0, 0), (0, 1, 0), (0, 0.18, 1)))          # torso
    lump(P, (0, y - 0.1, body_z + 0.05), (0.42, 0.34, 0.4), amp=0.1)                                                           # haunches
    for s in (-1, 1):
        lump(P, (s * 0.32, y - 0.15, body_z - 0.1), (0.14, 0.34, 0.2), amp=0.1)                                                  # hind legs folded
        lump(P, (s * 0.26, y - 0.1, 0.55), (0.13, 0.3, 0.12), amp=0.06)
        lump(P, (s * 0.26, y - 0.85, body_z - 0.12), (0.1, 0.1, 0.34), amp=0.08)                                                 # forearms
        lump(P, (s * 0.26, y - 0.98, 0.52), (0.14, 0.2, 0.08), amp=0.06)                                                         # claws on the ledge
        for t in (-1, 0, 1):
            P.spike((s * 0.26 + t * 0.05, y - 1.08, 0.52), (s * 0.26 + t * 0.07, y - 1.28, 0.48), 0.028, 'trim', 0.004, n=4)
    lump(P, (0, y - 0.95, body_z + 0.42), (0.28, 0.34, 0.27), amp=0.07)                                                        # skull
    lump(P, (0, y - 1.2, body_z + 0.34), (0.2, 0.22, 0.14), amp=0.06)                                                          # muzzle
    lump(P, (0, y - 1.18, body_z + 0.17), (0.17, 0.2, 0.06), amp=0.05)                                                         # lower jaw (open)
    for s in (-1, 1):
        lump(P, (s * 0.15, y - 1.1, body_z + 0.56), (0.08, 0.08, 0.06), amp=0.04)                                              # brow
        lump(P, (s * 0.14, y - 1.13, body_z + 0.45), (0.045, 0.04, 0.04), mat='glow', amp=0.0, n=(8, 6))                       # eyes (ember)
        # horns sweep back
        pts = [Vector((s * 0.18, y - 0.9, body_z + 0.62)), Vector((s * 0.3, y - 0.8, body_z + 0.95)), Vector((s * 0.28, y - 0.55, body_z + 1.25)),
               Vector((s * 0.2, y - 0.4, body_z + 1.35))]
        prof = [(0.06 * math.cos(2 * math.pi * k / 6), 0.06 * math.sin(2 * math.pi * k / 6)) for k in range(6)]
        P.sweep(pts, prof, 'trim', scales=[(1, 1), (0.8, 0.8), (0.5, 0.5), (0.1, 0.1)])
        # teeth
        for t in range(3):
            P.spike((s * (0.06 + 0.04 * t), y - 1.33 + t * 0.02, body_z + 0.28), (s * (0.06 + 0.04 * t), y - 1.34, body_z + 0.18), 0.02, 'trim', 0.003, n=4)
        # wing: folded bat wing, a bent plate with ribs
        w0 = Vector((s * 0.34, y - 0.5, body_z + 0.3))
        wt = Vector((s * 0.6, y - 0.1, body_z + 1.15))
        wb = Vector((s * 0.52, y + 0.05, body_z + 0.15))
        P.slab([w0, wt, wb], [w0 + Vector((s * 0.05, 0, 0)), wt + Vector((s * 0.05, 0, 0)), wb + Vector((s * 0.05, 0, 0))], 'marble')
        P.spike(w0, wt, 0.05, 'trim', 0.03, n=5)
        P.spike(w0, wb, 0.04, 'trim', 0.02, n=5)
    P.spike((0, y + 0.0, body_z - 0.1), (0, y + 0.1, 0.15), 0.07, 'trim', 0.02, n=5)       # tail curling down behind
    P.col_box(-0.55, -1.7, 0, 0.55, 0.2, 1.9)
    return P


def gargoyle_spout():
    return gargoyle('SM_Geh_Gargoyle_Spout_Demon', 61)


def gargoyle_perched():
    return gargoyle('SM_Geh_Gargoyle_Perched_Demon', 62, spout=False, perched=True)


# ---------------------------------------------------------------- towers (square)
TW = 6.0


def tower_face(P, rot, openings=(), glass=None, bands_on=True, interior=True, pf=True):
    face(rot, -(TW / 2 - 0.4))
    O = shell(P, openings, Wd=TW, Ht=5.0, plinth=bands_on, string=bands_on, cornice=False, interior=interior)
    face(0, 0)
    return O


def tower_shaft(name, seed, kinds):
    """Four faces of a 6 x 6 m square tower, 5 m tall. kinds = per-face: 'plain', 'window', 'door', 'belfry', 'arcade'."""
    P = Piece(name, seed)
    for k, kind in enumerate(kinds):
        rot = 90 * k
        face(rot, -(TW / 2 - 0.4))
        ops = []
        win = None
        if kind == 'window':
            O, lights = lancet_window(P, 0, 1.1, 2, 0.8, 0.3, zs=2.4)
            ops = [O]; win = (O, lights)
        elif kind == 'door':
            ops = [pointed(-1.1, 1.1, 0, 2.2, r=2.6)]
        elif kind == 'belfry':
            ops = [pointed(-0.8 - 1.0 + i * 2.0 - 0.05 + 0.0 if False else x - 0.8, x + 0.8, 0.9, 3.1, r=1.9) for x in (-1.45, 1.45)]
        elif kind == 'slit':
            ops = [pointed(x - 0.22, x + 0.22, 1.2, 2.8, r=0.5) for x in (-1.6, 0, 1.6)]
        shell(P, ops, Wd=TW, Ht=5.0, plinth=True, string=(kind != 'belfry'), cornice=False)
        if win:
            window_fill(P, *win)
        if kind == 'belfry':
            for o in ops:
                x0, z0, x1, z1 = o.bounds
                for xx in [x0 + (x1 - x0) * f for f in (0.25, 0.5, 0.75)]:
                    P.box(xx - 0.04, -0.3 + 0.0, z0, xx + 0.04, -0.2, z1 - 0.6, 'metal', bevel=0.01) if False else None
        face(0, 0)
    # corner piers sit proud of both faces
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * TW / 2, sy * TW / 2)
            masonry_box(P, c[0] - 0.62, c[1] - 0.62, 0, c[0] + 0.62, c[1] + 0.62, 4.72, depth=0.3)
            P.box(c[0] - 0.7, c[1] - 0.7, 0, c[0] + 0.7, c[1] + 0.7, 0.5, 'trim', bevel=0.04)
            P.box(c[0] - 0.7, c[1] - 0.7, 2.45, c[0] + 0.7, c[1] + 0.7, 2.57, 'trim', bevel=0.025)
            P.box(c[0] - 0.7, c[1] - 0.7, 4.7, c[0] + 0.7, c[1] + 0.7, 5.0, 'trim', bevel=0.04)
    h = TW / 2 + 0.7
    P.col_box(-h, -h, 0, -TW / 2 + 0.5, h, 5.0)
    P.col_box(TW / 2 - 0.5, -h, 0, h, h, 5.0)
    P.col_box(-TW / 2 + 0.5, -h, 0, TW / 2 - 0.5, -TW / 2 + 0.5, 5.0)
    P.col_box(-TW / 2 + 0.5, TW / 2 - 0.5, 0, TW / 2 - 0.5, h, 5.0)
    return P


def tower_plain():
    return tower_shaft('SM_Geh_Tower_Shaft_Plain_5m', 71, ['plain'] * 4)


def tower_window():
    return tower_shaft('SM_Geh_Tower_Shaft_Window_5m', 72, ['window'] * 4)


def tower_door():
    return tower_shaft('SM_Geh_Tower_Shaft_Door_5m', 73, ['door', 'window', 'slit', 'window'])


def tower_belfry():
    return tower_shaft('SM_Geh_Tower_Belfry_5m', 74, ['belfry'] * 4)


def tower_crown():
    """Corbelled crown for a 6 m square tower: machicolation course, pierced parapet, four corner pinnacle stumps."""
    P = Piece('SM_Geh_Tower_Crown_Square_2m', 75)
    out = TW / 2 + 0.55
    # corbel course: 5 stepped corbels per side under a projecting walk
    for k in range(4):
        R = Matrix.Rotation(k * math.pi / 2, 3, 'Z')
        for i in range(-6, 7):
            x = i * 0.46
            for j, (dy, dz, w) in enumerate(((0.0, 0.0, 0.34), (0.2, 0.2, 0.32), (0.4, 0.4, 0.3))):
                pass
            c = R @ Vector((x, -(TW / 2 + 0.28), 0.16))
            P.blk(c, (0.34, 0.46, 0.34), 'trim', basis=(R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), (0, 0, 1)), bevel=0.03)
        P.blk(R @ Vector((0, -(TW / 2 + 0.2), 0.5)), (TW + 1.5, 0.62, 0.34), 'trim', basis=(R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), (0, 0, 1)), bevel=0.035)
        # pierced parapet on top of the walk
        face(90 * k, -(TW / 2 + 0.55 - 0.4))
        holes = [cusped_quatrefoil(x, 0.62, 0.3) for x in np.linspace(-2.3, 2.3, 6)]
        region = sbox(-(TW / 2 + 0.55), 0, TW / 2 + 0.55, 1.05).difference(unary_union(holes))
        # lower z so the parapet sits on the walk (z = 0.67)
        base = Frame((0, 0, 0.67), (1, 0, 0), (0, 0, 1), (0, -1, 0))
        fb = _Fr((0, 0, 0.67), (0, -1, 0))
        P.masonry(region, fb, 0, 0.3, 'marble', courses=(0.26, 0.36), widths=(0.9, 1.4))
        P.masonry(region, _Fr((0, 0.0, 0.67), (0, 1, 0)), 0, 0.3, 'marble', courses=(0.26, 0.36), widths=(0.9, 1.4))
        P._new_part(); P.prism(rings(sbox(-(TW / 2 + 0.55), 1.05, TW / 2 + 0.55, 1.28)), _Fr((0, 0.0, 0.67), (0, -1, 0)), -0.3, 0.34, 'trim', bevel=0.04)
        face(0, 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.cyl((sx * out, sy * out), 0.33, 0.55, 2.2, 'trim', n=4, r1=0.24)
            P.spike((sx * out, sy * out, 2.15), (sx * out, sy * out, 3.0), 0.24, 'metal', 0.0, n=4)
    P.col_box(-out - 0.3, -out - 0.3, 0, out + 0.3, out + 0.3, 1.9)
    return P


# ---------------------------------------------------------------- parapet / arch / gate
def parapet():
    return W.wall_low_parapet_pierced()


def arch_gate():
    """Free-standing pointed gate arch (a gateway or covered passage): 6 m wide, 5 m deep wall, with portcullis groove and hood mould."""
    P = Piece('SM_Geh_Gate_Arch_6m', 81)
    Wd = 6.0
    O = pointed(-1.5, 1.5, 0, 2.9, r=3.4)
    shell(P, [O], Wd=Wd, Ht=5.0)
    # passage barrel vault: a pointed tunnel of stone 0.8 deep is already the wall reveal; add portcullis grille
    for i in range(-5, 6):
        P.box(i * 0.27 - 0.03, -0.12, 3.0, i * 0.27 + 0.03, -0.06, 4.35, 'metal', bevel=0.01) if abs(i * 0.27) < 1.4 else None
    P.col_box(-3, -0.5, 0, -1.5, 0.4, 5.0)
    P.col_box(1.5, -0.5, 0, 3, 0.4, 5.0)
    P.col_box(-1.5, -0.5, 3.0, 1.5, 0.4, 5.0)
    return P
