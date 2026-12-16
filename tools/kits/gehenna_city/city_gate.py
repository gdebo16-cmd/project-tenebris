"""Gehenna CITY gate tower: 6 x 6 m, three storeys (12 m) of black marble with a 4 m pointed passage through it along Y so a street goes under.
Pivot at the middle of the foot, passage centred on x = 0, street direction = Y. A separate pyramid roof sits on top (eave at z = 12)."""
from glib import *
from pieces_wall import shell, arch_ring, lancet_window, window_fill
from pieces_tower import masonry_box
from pieces_roof import roof_pyramid
from city_roofs import xform
from city_walls import lit_fill, lantern


def absorb(dst, src):
    """Copy every face (with its material, shade and part random) and collision box of one finished-geometry Piece into another."""
    vm = {}
    for f in src.bm.faces:
        vs = []
        for v in f.verts:
            if v not in vm:
                vm[v] = dst.bm.verts.new(v.co)
            vs.append(vm[v])
        try:
            nf = dst.bm.faces.new(vs)
        except ValueError:
            continue
        nf[dst.lm] = f[src.lm]; nf[dst.lk] = f[src.lk]; nf[dst.la] = f[src.la]
    dst.boxes += src.boxes
    src.bm.free()


def face_wall(seed, with_passage):
    A = Piece('tmp', seed)
    opens = []
    lights_all = []
    if with_passage:
        pas = pointed(-2.0, 2.0, 0, 3.0, r=2.4)
        opens.append(pas)
        O1, L1 = lancet_window(A, 0, 6.2, 2, 0.45, 0.2, zs=7.0)
        O2, L2 = lancet_window(A, 0, 8.9, 1, 0.8, 0.0, zs=9.7, oculus=False)
    else:
        pas = None
        O0, L0 = lancet_window(A, 0, 1.3, 1, 0.8, 0.0, zs=2.3, oculus=False)
        opens.append(O0); lights_all.append((O0, L0))
        O1, L1 = lancet_window(A, 0, 6.2, 2, 0.45, 0.2, zs=7.0)
        O2, L2 = lancet_window(A, 0, 8.9, 1, 0.8, 0.0, zs=9.7, oculus=False)
    opens += [O1, O2]
    lights_all += [(O1, L1), (O2, L2)]
    shell(A, opens, Wd=6.0, Ht=12.0)
    for O, L in lights_all:
        lit_fill(A, O, L)
    if with_passage:
        A.box(-0.04, -0.2, 3.0, 0.04, 0.0, 3.6, 'metal', bevel=0.005) if False else None
        for i in range(-7, 8):                          # raised portcullis teeth in the arch head
            x = i * 0.25
            if abs(x) < 1.7:
                A.spike((x, -0.12, 4.0 + 1.2 * (1 - abs(x) / 1.8) * 0 + 0.0), (x, -0.12, 3.05 + 0.5 * (1 - abs(x) / 2.0)), 0.025, 'metal', 0.0, n=4)
        lantern(A, 2.45, -0.4, 2.2)
        lantern(A, -2.45, -0.4, 2.2)
    return A


def gate_tower():
    P = Piece('SM_GehC_Gate_Tower_6m', 901, 'gate')
    O = pointed(-2.0, 2.0, 0, 3.0, r=2.4)
    core = sbox(-2.4, 0, 2.4, 12).difference(O)
    for q in polys_of(core, 1e-3):
        P._new_part(); P.prism(rings(q), Frame((0, -2.4, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 4.8, 'marble', shade=0.45)
    for y in np.linspace(-2.0, 2.0, 5):                    # vault ribs along the passage
        for q in polys_of(O.buffer(0.14, join_style=1, resolution=6).difference(O), 1e-3):
            P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0, y - 0.07, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.14, 'trim', bevel=0.02)
    for q in polys_of(sbox(-2.0, 0, 2.0, 0.08).difference(O).buffer(0), 1e-3):
        pass
    P.box(-2.0, -2.6, 0.0, 2.0, 2.6, 0.03, 'floor') if False else None
    # four faces
    for rot, dx, dy, passage in ((0, 0, -2.6, True), (180, 0, 2.6, True), (90, 2.6, 0, False), (-90, -2.6, 0, False)):
        W = face_wall(910 + rot, passage)
        xform(W, rot, dx, dy)
        absorb(P, W)
    for sx in (-1, 1):                                      # corner piers
        for sy in (-1, 1):
            masonry_box(P, sx * 3.0 - 0.45, sy * 3.0 - 0.45, 0.0, sx * 3.0 + 0.45, sy * 3.0 + 0.45, 11.6, depth=0.25, skin=0.1)
            P.box(sx * 3.0 - 0.55, sy * 3.0 - 0.55, 0.0, sx * 3.0 + 0.55, sy * 3.0 + 0.55, 0.45, 'trim', bevel=0.04)
            P.box(sx * 3.0 - 0.55, sy * 3.0 - 0.55, 5.0, sx * 3.0 + 0.55, sy * 3.0 + 0.55, 5.12, 'trim', bevel=0.025)
            P.box(sx * 3.0 - 0.55, sy * 3.0 - 0.55, 8.0, sx * 3.0 + 0.55, sy * 3.0 + 0.55, 8.12, 'trim', bevel=0.025)
            P.spike((sx * 3.0, sy * 3.0, 12.0), (sx * 3.0, sy * 3.0, 13.0), 0.3, 'trim', 0.0, n=4)
    # corbelled crown ring
    for (x0, y0, x1, y1) in ((-3.4, -3.4, 3.4, -2.8), (-3.4, 2.8, 3.4, 3.4), (-3.4, -2.8, -2.8, 2.8), (2.8, -2.8, 3.4, 2.8)):
        P.box(x0, y0, 11.55, x1, y1, 12.0, 'trim', bevel=0.03)
    P.col_box(-3, -3, 0, -2.0, 3, 12); P.col_box(2.0, -3, 0, 3, 3, 12)
    P.col_box(-2.0, -3, 5.4, 2.0, 3, 12)
    return P


def gate_tower_roof():
    P = roof_pyramid('SM_GehC_Gate_Tower_Roof_6m', 7.0, 7.5, 21, 902, finial=1.8, hip_r=0.16)
    return P
