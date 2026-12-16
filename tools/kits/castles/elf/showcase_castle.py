"""Elf castle cutaway model after Neuschwanstein (Palas, tall stair tower, gatehouse, courtyard, rectangular tower, Knights House, Bower). Walls stand
as outside; the front and right sides are cut away so the great hall, gallery level, vault, stairs and throne show.
  python3 showcase_castle.py <castle_ext_fbx> <castle_int_fbx> <elf_kit_fbx> <out_dir> [test|final]"""
import os
import sys
from showcase_common import Scene, C, E

EXT, INT, KIT, OUT = sys.argv[1:5]
MODE = sys.argv[5] if len(sys.argv) > 5 else "test"
S = Scene(EXT, INT, KIT)
X = lambda n: "SM_ElfCastle_" + n
K = lambda n: "SM_Elf_" + n
I = lambda n: "SM_ElfCastleInt_" + n
a = S.add

# ---- great hall (ground floor, gallery at 400, vault from 800)
for x in (-600, -200, 200, 600):
    for y in (-200, 200):
        a(I("Floor_Marble_Inlay_400" if (x in (-200, 200) and y == 200) else "Floor_Marble_Slab_400"), x, y, 0)
for x, k in ((-600, "Wall_Hall_Straight_400x800"), (-200, "Wall_Hall_Window_400x800"), (200, "Wall_Hall_Window_400x800"), (600, "Wall_Hall_Straight_400x800")):
    a(I(k), x, -440, 0)
for y, k in ((-200, "Wall_Hall_Window_400x800"), (200, "Wall_Hall_Gallery_400x800")):
    a(I(k), -840, y, 0, -90)
for x in (-800, 0, 800):
    for y in (-400, 400):
        a(I("Pillar_Tree_800"), x, y, 0)
a(I("Vault_Bay_800"), -400, 0, 800)      # the right vault bay is left off: the cutaway
a(I("Chandelier_Grand"), -400, 0, 1130)
a(I("Chandelier_Grand"), 400, 0, 1130)
a(I("Floor_Dais_Steps_800"), 0, -200, 0, 180)
a(I("Throne_Backdrop_Arch_800"), 0, -398)
a(I("Throne_Living_Tree"), 0, -300, 180)
for x in (-380, 380):
    a(I("Brazier_Stand_Tall"), x, -120)
a(I("Carpet_Runner_400"), 0, 200, 1)
a(I("Carpet_Runner_400"), 0, 600, 1)
for x in (-430, 430):
    a(I("Table_Banquet_800"), x, 150, 0, 90)
for y in (-40, 150, 340):
    a(I("Chair_High"), -330, y, 0, 90)
    a(I("Chair_High"), 330, y, 0, -90)
for x in (-600, 600):
    a(I("Banner_Hall_Long"), x, -396, 800)
a(I("Gallery_Floor_Edge_400"), -600, -200, 400, -90)
a(I("Gallery_Floor_Edge_400"), -600, 200, 400, -90)
for y in (-200, 200):
    a(I("Gallery_Balustrade_400"), -400, y, 400, 90)
# a stair up to the gallery and a spiral tree stair in the front corner
a(I("Stairs_Grand_Straight_400"), -600, 1204, 0, 180)
a(I("Stairs_Spiral_Tree"), 640, 330, 0)

# ---- the castle round it, after Neuschwanstein: a long asymmetric ridge-top complex. West end: the Palas (this hall under tall
# gabled palace walls and a very tall stair tower); east end: gatehouse; between them a lower courtyard with the tall rectangular tower,
# the Knights' House on the north and the Bower on the south. Front and right of the Palas are cut away.
import math
import bmesh
import bpy
rock = E.material("RockC", [(0.2, (0.10, 0.09, 0.085)), (0.5, (0.20, 0.18, 0.16)), (0.9, (0.34, 0.31, 0.27))], 1.2, 0.95, 2.2, detail=12, wear=0.6)


def box(name, x0, x1, y0, y1, z0, z1, rot=0.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 + (v.co.x + 0.5) * (x1 - x0)
        v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0)
        v.co.z = z0 + (v.co.z + 0.5) * (z1 - z0)
    lay = bm.loops.layers.color.new("Shade")
    for fc in bm.faces:
        for lp in fc.loops:
            lp[lay] = (1.0, 0.0, 0.0, 1.0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for v in bm.verts:
        dx, dy = v.co.x - cx, v.co.y - cy
        v.co.x, v.co.y = cx + dx * c - dy * sn, cy + dx * sn + dy * c
    bm.to_mesh(me)
    me.materials.append(rock)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    E.PIECES.append(("Showcase", name, ob, 1))
    S.placed.append((name, 0, 0, 0, 0, False))


# the cliff: stepped rock under the whole ridge
box("CLIFF_PALAS", -1500, 1500, -1100, 1500, -2600, -26, 4)
box("CLIFF_PALAS_UP", -1250, 1250, -900, 1300, -1500, -26, -3)
box("CLIFF_COURT", 1300, 5800, -1100, 2300, -2000, -26, -2)
box("CLIFF_COURT_UP", 1600, 5400, -900, 2000, -1100, -26, 5)
box("CLIFF_FOOT", -2600, 1500, -1900, 2600, -2600, -1800, 8)
import random as _r
_g = _r.Random(5)
for _i in range(16):
    _a = _g.uniform(0, 6.283)
    _cx, _cy = 1900 + 3400 * math.cos(_a) * 1.0, 400 + 1900 * math.sin(_a)
    _w = _g.uniform(500, 900)
    box(f"CRAG_{_i}", _cx - _w, _cx + _w, _cy - _w, _cy + _w, -2600, _g.uniform(-1500, -200), _g.uniform(0, 80))

# Palas outer skin: tall palace walls (1200) with great windows, along the back and the left side
for k, x in enumerate((-1200, -400, 400)):
    a(X("Palace_Wall_GreatWindow_800x1200" if k == 1 else "Palace_Wall_Straight_800x1200"), x, -550, 0, 0)
for k, y in enumerate((800, 0)):
    a(X("Palace_Wall_GreatWindow_800x1200" if k == 1 else "Palace_Wall_Straight_800x1200"), -910, y, 0, -90)
for k, x in enumerate((-1200, -400, 400)):
    a(X("Palace_Wall_GreatWindow_800x1200" if k != 1 else "Palace_Wall_Straight_800x1200"), x, -550, 1200, 0)
for k, y in enumerate((800, 0)):
    a(X("Palace_Wall_GreatWindow_800x1200" if k == 0 else "Palace_Wall_Straight_800x1200"), -910, y, 1200, -90)
# the roof is the elf interior kit's open branch-web vault: tree pillars flaring into rib webs with glass panels (no slate cones)
J = lambda n: "SM_Elf_Int_" + n
for x in (-800, 0, 800):
    for y in (-500, -50):
        a(J("Pillar_Branch"), x, y, 2400)
for x in (-800, -400, 0, 400, 800):
    for y in (-350, -50, 250):
        a(J("Ceiling_Vault_Web_400"), x, y, 2820)
for x in (-1100, 1100):
    a(J("Pillar_Branch"), x, -500, 2400)
for x in (-1100, 1000):
    a(X("Spire_Needle"), x, -520, 2400)
a(X("Palace_Pillar_Tall_1200"), 1100, -520, 0)
a(X("Palace_Buttress_Flying"), 600, -500, 0, 180)
# the very tall stair tower (65 m on the original) at the north-west corner, a second slim one at the south-west
a(X("Tower_Star_Door"), -1050, -620, 0)
for k in range(1, 11):
    a(X("Tower_Star_Mid"), -1050, -620, 400 * k)
a(X("Tower_Star_Top"), -1050, -620, 4400)
a(X("Tower_Star_Top"), -1050, -620, 4400)
S.add("SM_Elf_Grove_Spire_Web_400", -1050, -620, 4400 + 380)
a(X("Tower_Hex_Door"), -1000, 880, 0)
for k in range(1, 5):
    a(X("Tower_Hex_Mid"), -1000, 880, 400 * k)
a(X("Tower_Hex_Top"), -1000, 880, 2000)
S.add("SM_Elf_Grove_Spire_Web_400", -1000, 880, 2000 + 380)
# gatehouse at the east end: arch flanked by two hex stair towers and a crow-stepped gable
a(X("Gate_Arch_800x800"), 5650, 450, 0, 90)
a(X("Gate_Walk_800x400"), 5650, 450, 800, 90)
for (tx, ty) in ((5650, -150), (5650, 1050)):
    a(X("Tower_Hex_Door"), tx, ty, 0)
    for k in range(1, 4):
        a(X("Tower_Hex_Mid"), tx, ty, 400 * k)
    a(X("Tower_Hex_Top"), tx, ty, 1600)
S.add("SM_Elf_Grove_Spire_Web_400", tx, ty, 1600 + 380)
# lower courtyard: curtain wall on the north, the tall rectangular tower, Knights' House, gallery, Bower
for i in range(10):
    a(X("Wall_Window_400x800" if i % 4 == 2 else "Wall_Straight_400x800"), 1700 + 400 * i, -950, 0, 0)
    a(X("Wall_Walk_400"), 1700 + 400 * i, -950, 800, 0)
a(X("Tower_Hex_Door"), 2500, -700, 0)
for k in range(1, 8):
    a(X("Tower_Hex_Mid"), 2500, -700, 400 * k)
a(X("Tower_Hex_Top"), 2500, -700, 3200)
S.add("SM_Elf_Grove_Spire_Web_400", 2500, -700, 3200 + 380)
a(K("Star_Hall_Base"), 4100, -500, 0, 0)
a(K("Star_Hall_Mid"), 4100, -500, 400, 0)
S.web_roof(4100, -500, 830, 0, 1200, 800)
for x in (3100, 3500):
    a(K("Arcade_High_400"), x, -500, 0, 0)
a(K("Hollow_Tree_Hall_Door"), 3600, 1750, 0, 180)
a(K("Hollow_Tree_Hall_Mid"), 3600, 1750, 400, 180)
S.web_roof(3600, 1750, 830, 180, 1200, 800)
a(X("Stairs_Grand_Outer_800"), 1500, 400, 0, 90)
a(X("Fountain_Marble_Tree"), 3300, 500)
a(X("Banner_Tall"), 4500, 150)
a(X("Brazier_Marble"), 4500, 850)
a(X("Brazier_Marble"), 1650, -50)
for y in (0, 200, 400, 600, 800):
    pass


def main():
    pl = S.resolve()
    os.makedirs(OUT, exist_ok=True)
    S.write_layout(os.path.join(OUT, "elf_castle_cutaway_layout.json"), "Cutaway castle model. Exterior = castle exterior FBX, interior = castle interior FBX; pieces are separate actors.")
    pav = E.material("PavingC", [(0.30, (0.30, 0.29, 0.27)), (0.60, (0.52, 0.50, 0.46)), (0.85, (0.70, 0.68, 0.62))], 3.0, 0.85, 0.7, detail=10, wear=0.2)
    S.plane("PAVE_COURT", [(1300, -900), (5700, -900), (5700, 2000), (1300, 2000)], -24.0, pav)
    S.plane("PAVE_TERRACE", [(-900, -500), (1300, -500), (1300, 1500), (-900, 1500)], -22.0, pav)
    pl = S.resolve()
    if MODE == "layout":
        return
    big = MODE == "final"
    res, smp = ((2600, 1500), 48) if big else ((1500, 860), 16)
    lights = (((0, 0, 700), 900000), ((-400, 300, 500), 500000), ((400, 300, 500), 500000), ((0, -250, 400), 400000), ((-700, 0, 600), 300000),
              ((700, 300, 500), 400000), ((300, 900, 300), 300000))
    C.render_scene(os.path.join(OUT, "elf_castle_cutaway.png"), pl, (10500, 7600, 3600), (1500, 100, 1500), lens=26, res=res, samples=smp, lights=lights,
                   sun=(2.5, (-55, 12, -30)), sky=(0.42, 0.5, 0.7, 0.8), gsize=40000, gz=-2600)


main()
