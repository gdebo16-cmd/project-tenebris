"""Elf roof gables kit (Grove style, no sprouts): closed steep slate gables, a dormer and a chimney stack, in living-marble trim.

Run (pip install bpy, numpy, pillow):  python elf_castle_roofs.py <fbx dir>
Units: 1 cm. Pieces (names go beside the Grove set, SM_Elf_Grove_*):
  Gable_Slate_800  800 wide cross gable, 800 deep, ridge 900 high; closed marble gable ends with a tall lancet window.
                   Pivot: centre of the gable-end foot at z 0, FRONT (window) end at y = -400, ridge runs +y. Stand it on a wall top.
  Gable_Slate_400  half-size version (400 wide, 400 deep, ridge 450).
  Dormer_Slate     small dormer: closed side cheeks, lancet window front, slate gable roof. 240 wide, 260 deep, 190 walls + 190 roof.
  Chimney_Stack    marble stack 90 x 90 x 520 with corbelled bands and three clay flue pots. Pivot: bottom centre.
Material slots in the elf kit order: M_Elf_Wall, M_Elf_Roof, M_Elf_Timber, M_Elf_Metal, M_Elf_Foliage, M_Elf_Banner, M_Elf_Glass.
Shading is baked to vertex colour Shade (R crevice, G edge wear, B grime), UVs box-projected, UCX_ hulls included, no leaves or twigs.
"""
from common import *  # noqa: F401,F403
import common as C
import elf_kit as E
from elf_kit import pointed_arch, seg_block, lathe, poly_extrude

P = "SM_Elf_Grove_"


def lancet(pc, y, x_half, z0, z1, thick=3.0):
    """A tall lit lancet window: glass plane, a stone frame (two rolls) and a centre mullion, proud of the wall face at y."""
    spring = z0 + (z1 - z0) * 0.58
    arch = pointed_arch(0.0, spring, x_half, rise_k=(z1 - spring) / (2 * x_half * math.sin(math.radians(60))), n=12)
    outline = [(-x_half, z0), (x_half, z0)] + list(reversed(arch))
    poly_extrude(pc, outline, y - thick, y + 1.0, GLASS)
    pts = [Vector((x, y - 3, z)) for x, z in [(-x_half - 5, z0 - 6)] + [(-x_half - 5, spring)] + [(px * 1.0 + (-5 if px < 0 else 5), pz) for px, pz in arch[1:-1]][:0]]
    frame = [Vector((-x_half - 6, y - 4, z0 - 8)), Vector((-x_half - 6, y - 4, spring))] + [Vector((px * 1.07, y - 4, pz + (px != 0) * 0 + 6 * (1 - abs(px) / x_half) + 4)) for px, pz in arch[1:-1]] + \
            [Vector((x_half + 6, y - 4, spring)), Vector((x_half + 6, y - 4, z0 - 8))]
    tube(pc, frame, [7.0] * len(frame), seg=7, mat=WALL, wobble=0.05)
    inner = [Vector((px * 0.92, y - 2, pz - 4)) for px, pz in arch]
    tube(pc, inner, [3.0] * len(inner), seg=6, mat=WALL, wobble=0.0)
    tube(pc, [Vector((0, y - 2, z0)), Vector((0, y - 2, spring + 26))], [3.5, 3.5], seg=6, mat=WALL, wobble=0.0)   # mullion
    block(pc, WALL, (0, y - 6, z0 - 10), (2 * x_half + 30, 18, 14), bevel=2.5, lump=0.5, res=14, chips=0.5)      # sill


def slate_slopes(pc, half, rise, D, z0, over=38.0):
    """Two slate roof planes with staggered leaf-slate courses; eaves overhang by `over`, gable ends overhang by 14."""
    rng = pc.rng
    ang = math.atan2(rise, half)
    for side in (-1, 1):
        d = Vector((side * math.cos(ang), 0, -math.sin(ang)))      # down the slope
        ey = Vector((0, 1, 0))
        nrm = ey.cross(d) * (-side)
        if nrm.z < 0:
            nrm = -nrm
        ridge = Vector((0, 0, z0 + rise))
        Ls = (half + over) / math.cos(ang)
        a0, a1 = ridge + Vector((0, -D / 2 - 14, 0)), ridge + Vector((0, D / 2 + 14, 0))
        b0, b1 = a0 + d * Ls, a1 + d * Ls
        vs = [pc.v(p) for p in (a0, a1, b1, b0)] + [pc.v(p - nrm * 7) for p in (a0, a1, b1, b0)]
        for idx in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1), (3, 2, 6, 7)):
            try:
                pc.bm.faces.new([vs[i] for i in idx]).material_index = ROOF
            except ValueError:
                pass
        pc.fix_since_mark()
        rot = Matrix((d, ey, nrm)).transposed().to_4x4()
        row_h = 27.0
        for r in range(int(Ls / row_h)):
            u = (r + 0.5) * row_h + 6
            stag = 13 if r % 2 else 0
            y = -D / 2 - 14 + stag
            while y < D / 2 + 14 - 6:
                wdt = rng.uniform(22, 29)
                y1 = min(D / 2 + 14, y + wdt)
                c = ridge + d * u + Vector((0, (y + y1) / 2, 0)) + nrm * (2.4 + rng.uniform(-0.4, 0.6))
                block(pc, ROOF, c, (32, y1 - y - 1.4, 3.2), bevel=1.0, lump=0.25, res=40, rotm=rot @ Matrix.Rotation(rng.uniform(-0.04, 0.04), 4, "Z"), chips=0.6)
                y = y1
        pc.hull_pts([tuple(p) for p in (a0, a1, b0, b1, a0 - nrm * 8, a1 - nrm * 8, b0 - nrm * 8, b1 - nrm * 8)])
        # marble eave band and rake trim along the gable ends
        e = ridge + d * Ls
        block(pc, WALL, e + Vector((0, 0, 4)) - d * 8, (22, D + 40, 20), bevel=3.0, lump=0.5, res=16, chips=0.6)
        for ys in (-1, 1):
            seg_block(pc, WALL, ridge + Vector((0, ys * (D / 2 + 16), 10)), e + Vector((0, ys * (D / 2 + 16), 4)), 30, 20, bevel=3.0, lump=0.5, res=16, chips=0.5)


def gable_piece(name, half, rise, D, wall_h=0.0, window=(0.22, 0.30, 0.78), cheeks=False):
    pc = Piece(name)
    T = 26.0
    if wall_h:
        prof = [(-half, 0), (half, 0), (half, wall_h), (0, wall_h + rise), (-half, wall_h)]
    else:
        prof = [(-half, 0), (half, 0), (0, rise)]
    poly_extrude(pc, prof, -D / 2, -D / 2 + T, WALL)       # front gable end
    poly_extrude(pc, prof, D / 2 - T, D / 2, WALL)          # rear gable end: the roof is closed
    if cheeks:                                              # dormer side walls
        for sx in (-1, 1):
            block(pc, WALL, (sx * (half - 6), 0, wall_h / 2), (12, D, wall_h), bevel=2.0, lump=0.4, res=20, chips=0.4)
    slate_slopes(pc, half, rise, D, wall_h)
    zt = wall_h + rise
    f0, f1, f2 = window
    lancet(pc, -D / 2, half * f0 if half * f0 > 22 else 22, wall_h + rise * f1 * 0.9 if not wall_h else 24, wall_h + rise * f2 if not wall_h else wall_h + rise * 0.55)
    # ridge cap of dressed marble blocks and a plain finial at each end (no leaves)
    y = -D / 2 - 18
    while y < D / 2 + 18:
        yy = min(D / 2 + 18, y + 64)
        block(pc, WALL, (0, (y + yy) / 2, zt + 5), (26, yy - y - 2, 16), bevel=3.0, lump=0.5, res=20, chips=0.5)
        y = yy
    for ys in (-1, 1):
        lathe(pc, [(9, 0), (11, 10), (6, 24), (7, 34), (4, 70), (0.6, 120), (0.1, 120)], 10, METAL, cx=0.0, cy=ys * (D / 2 + 16), z0=zt + 12)
    pc.hull_pts([(x, y, z) for x in (-half, half) for y in (-D / 2, D / 2) for z in (0, wall_h)] + [(0, y, wall_h + rise) for y in (-D / 2, D / 2)])
    return pc.finish("Roofs")


def chimney(name=P + "Chimney_Stack"):
    pc = Piece(name)
    W = 90.0
    block(pc, WALL, (0, 0, 190), (W, W, 380), bevel=4.0, lump=0.6, res=14, chips=0.8)
    for z, w, h in ((120, 100, 18), (300, 104, 22), (352, 118, 24), (392, 130, 26)):      # corbelled bands and cap
        block(pc, WALL, (0, 0, z), (w, w, h), bevel=3.0, lump=0.5, res=16, chips=0.6)
    for sy in (-1, 1):                                                                       # tall blind lancets on two faces
        pts = [Vector((x, sy * (W / 2 + 1), z)) for x, z in [(-16, 150), (-16, 250)] + pointed_arch(0, 250, 16, 1.1, 8)[1:-1] + [(16, 250), (16, 150)]]
        tube(pc, pts, [3.5] * len(pts), seg=6, mat=WALL, wobble=0.0)
    for x in (-30, 0, 30):                                                                   # clay flue pots
        lathe(pc, [(17, 0), (19, 14), (16, 40), (15, 70), (20, 82), (20, 92), (12, 92), (12, 84), (0.1, 84)], 14, ROOF, cx=x, cy=0.0, z0=405)
    pc.hull_box(-W / 2 - 6, W / 2 + 6, -W / 2 - 6, W / 2 + 6, 0, 500)
    return pc.finish("Roofs")


def build():
    gable_piece(P + "Gable_Slate_800", 400.0, 900.0, 800.0)
    gable_piece(P + "Gable_Slate_400", 200.0, 450.0, 400.0)
    gable_piece(P + "Dormer_Slate", 120.0, 190.0, 260.0, wall_h=190.0, cheeks=True)
    chimney()


if __name__ == "__main__":
    argv = sys.argv
    out = argv[argv.index("--") + 1] if "--" in argv else argv[1]
    E.reset_scene()
    E.make_materials()
    build()
    C.finalize_meshes()
    E.export_all(out)
