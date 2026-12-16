"""Elf castle cutaway model: one complete castle assembled from the castle kit. Two curtain walls and four hex corner towers stand
as outside; the front and right sides are cut away so the great hall, gallery level, vault, stairs and throne show.
  python3 showcase_castle.py <castle_ext_fbx> <castle_int_fbx> <elf_kit_fbx> <out_dir> [test|final]"""
import os
import sys
from showcase_common import Scene, C, E

EXT, INT, KIT, OUT = sys.argv[1:5]
MODE = sys.argv[5] if len(sys.argv) > 5 else "test"
S = Scene(EXT, INT, KIT)
X = lambda n: "SM_ElfCastle_" + n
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

# ---- the castle round it: back and left curtain walls (outside faces out), cut away at the front and right
for i, x in enumerate((-1000, -600, -200, 200, 600, 1000)):
    a(X("Wall_Window_400x800" if i in (1, 4) else "Wall_Straight_400x800"), x, -550, 0, 0)
for i, y in enumerate((800, 400, 0, -400)):
    a(X("Wall_Window_400x800" if i in (1,) else "Wall_Straight_400x800"), -910, y, 0, -90)
for x in (-1000, 1400):
    a(X("Wall_Walk_400"), x, -550, 800)
for i, x in enumerate((-600, -200, 200, 600, 1000)):
    a(X("Wall_Walk_400"), x, -550, 800)
for y in (800, 400, 0, -400):
    a(X("Wall_Walk_400"), -910, y, 800, -90)
# four corner towers, hex plan with star roofs; the front-right one is cut down to its door level
for (tx, ty, lv) in ((-1000, -620, 3), (1300, -620, 3), (-1000, 880, 3)):
    a(X("Tower_Hex_Door"), tx, ty, 0)
    for k in range(1, lv):
        a(X("Tower_Hex_Mid"), tx, ty, 400 * k)
    if lv == 3:
        a(X("Tower_Hex_Spire"), tx, ty, 400 * lv)
a(X("Fountain_Marble_Tree"), 1500, 150)
a(X("Banner_Tall"), 1050, 700)
a(X("Brazier_Marble"), 1050, 400)


def main():
    pl = S.resolve()
    os.makedirs(OUT, exist_ok=True)
    S.write_layout(os.path.join(OUT, "elf_castle_cutaway_layout.json"), "Cutaway castle model. Exterior = castle exterior FBX, interior = castle interior FBX; pieces are separate actors.")
    pav = E.material("PavingC", [(0.30, (0.30, 0.29, 0.27)), (0.60, (0.52, 0.50, 0.46)), (0.85, (0.70, 0.68, 0.62))], 3.0, 0.85, 0.7, detail=10, wear=0.2)
    S.plane("PAVE_COURT", [(-1500, -700), (2200, -700), (2200, 1500), (-1500, 1500)], -24.0, pav)
    pl = S.resolve()
    if MODE == "layout":
        return
    big = MODE == "final"
    res, smp = ((2600, 1500), 48) if big else ((1500, 860), 16)
    lights = (((0, 0, 700), 900000), ((-400, 300, 500), 500000), ((400, 300, 500), 500000), ((0, -250, 400), 400000), ((-700, 0, 600), 300000),
              ((700, 300, 500), 400000), ((300, 900, 300), 300000))
    C.render_scene(os.path.join(OUT, "elf_castle_cutaway.png"), pl, (3300, 3100, 1900), (-250, -50, 450), lens=26, res=res, samples=smp, lights=lights,
                   sun=(2.5, (-55, 12, -30)), sky=(0.42, 0.5, 0.7, 0.8), gsize=12000, gz=-26)


main()
