"""Elf model-town showcase: the castle set (exterior) + the elf building kit (PR 21) laid out as a walled castle with a street and town.

Reads the exported FBX (kit files are NOT changed), places separate copies, writes the layout (piece name + transform) and renders.
  python3 showcase_town.py <castle_fbx_dir> <elf_kit_fbx_dir> <out_dir> [test|final]
Layout file: <out_dir>/elf_town_layout.json  (Blender cm, Z up, rotation = yaw degrees about Z, mirror_x = scale X -1).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "elf")))
import bpy  # noqa: E402
import bmesh  # noqa: E402
import elf_kit as E  # noqa: E402
import common as C  # noqa: E402

CASTLE_DIR, KIT_DIR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
MODE = sys.argv[4] if len(sys.argv) > 4 else "test"
K = lambda n: "SM_Elf_" + n
CS = lambda n: "SM_ElfCastle_" + n

L = []   # (piece, x, y, z, yaw[, mirror])


def add(name, x, y, z=0, yaw=0, mirror=False):
    L.append((name, x, y, z, yaw, mirror))


def tower(kind, x, y, top, levels=2, yaw=0):
    add(CS(f"Tower_{kind}_Door"), x, y, 0, yaw)
    for i in range(levels):
        add(CS(f"Tower_{kind}_Mid"), x, y, 400 * (i + 1), yaw)
    add(CS(f"Tower_{kind}_{top}"), x, y, 400 * (levels + 1), yaw)


# ---- castle: courtyard 4000 x 2400, gate on the south (-y) side
W, D = 2000, 2400
# south wall (outside faces -y): walls left of gate and right of gate, gate in the middle
for i, x in enumerate((-2000 + 400, -2000 + 800, -2000 + 1200 + 0)):
    pass
south_left = [-1600, -1200]            # walls from x -> x+400 between the corner tower and the gate tower
south_right = [1200, 1600]
for i, x in enumerate(south_left):
    add(CS("Wall_Window_400x800" if i else "Wall_Straight_400x800"), x - 0 + 0, 0, 0, 0)
for i, x in enumerate(south_right):
    add(CS("Wall_Straight_400x800" if i else "Wall_Window_400x800"), x, 0, 0, 0)
add(CS("Gate_Arch_800x800"), 0, 0, 0, 0)
add(CS("Gate_Walk_800x400"), 0, 0, 800, 0)
# north wall = palace wall (outside faces +y)
for i, x_end in enumerate((2000, 1200, 400, -400, -1200)):
    add(CS("Palace_Wall_GreatWindow_800x1200" if i in (1, 2, 3) else "Palace_Wall_Straight_800x1200"), x_end, D, 0, 180)
# east wall (outside +x) and west wall (outside -x)
for i in range(6):
    k = CS("Wall_Window_400x800" if i % 2 else "Wall_Straight_400x800")
    add(k, W, 400 * i, 0, 90)
    add(k, -W, 2400 - 400 * i, 0, -90)
# towers: hex gate towers with star roofs, star + round corner towers
tower("Hex", -800, -40, "Spire")
tower("Hex", 800, -40, "Spire")
tower("Star", -W, 0, "Spire")
tower("Star", W, 0, "Spire")
add(CS("Tower_Round_Door"), -W, D, 0, 0)
add(CS("Tower_Round_Mid"), -W, D, 400, 0)
add(CS("Tower_Round_Mid"), -W, D, 800, 0)
add(CS("Tower_Round_Belvedere"), -W, D, 1200, 0)
add(CS("Tower_Round_Door"), W, D, 0, 0)
add(CS("Tower_Round_Mid"), W, D, 400, 0)
add(CS("Tower_Round_Mid"), W, D, 800, 0)
add(CS("Tower_Round_Spire"), W, D, 1200, 0)
# inside the court: pillars in front of the palace wall, fountain, marble trees, banners
for x in (-1200, 0, 1200):
    add(CS("Palace_Pillar_Tall_1200"), x, D - 280, 0, 0)
add(CS("Fountain_Marble_Tree"), 0, 1100, 0, 0)
for x in (-1400, 1400):
    add(CS("Marble_Tree_Base"), x, 1300, 0, 0)
    add(CS("Marble_Tree_Mid"), x, 1300, 400, 0)
    add(CS("Marble_Tree_Mid"), x, 1300, 800, 0)
    add(CS("Marble_Tree_Crown"), x, 1300, 1200, 0)
for x in (-600, 600):
    add(CS("Banner_Tall"), x, 220, 0, 0)
    add(CS("Brazier_Marble"), x * 1.7, 520, 0, 0)

# ---- town: a street runs south from the gate
def tree_house(x, y, yaw, roof="Roof_Swept_800x800"):
    add(K("Hollow_Tree_Door"), x, y, 0, yaw)
    add(K("Hollow_Tree_Mid"), x, y, 400, yaw)
    add(K(roof), x, y, 400, yaw)


for i, y in enumerate((-1500, -2700, -3900)):
    tree_house(-1500, y, 0, "Roof_Swept_800x800" if i != 1 else "Roof_LeafGable_800x800")
    tree_house(1500, y - 300, 180, "Roof_LeafGable_800x800" if i != 1 else "Roof_Swept_800x800")
add(K("Pod_House"), -2700, -2000, 0, 0)
add(K("Pod_House"), 2700, -1800, 0, 180)
add(K("Pod_House"), -2700, -3400, 0, 0)
add(K("Spire_Tower"), 2900, -3300, 0, 0)
add(K("Spire_Tower"), -3000, -4300, 0, 0)
# plaza with pavilions and the hall
for _x in (-1100, 1100):
    add(K("Pavilion_Round"), _x, -5200, 0, 0)
    add(K("Roof_Swept_800x800"), _x, -5200, 400, 0)
add(K("Star_Hall_Base"), 0, -6500, 0, 0)
add(K("Star_Hall_Mid"), 0, -6500, 400, 0)
add(K("Roof_Star_1200"), 0, -6500, 400, 0)
add(CS("Fountain_Marble_Tree"), 0, -4800, 0, 0)
for i in range(8):
    y = -700 - 520 * i
    add(K("Lamp_Post"), -520, y, 0, 0)
    add(K("Lamp_Post"), 520, y, 0, 180)


def main():
    E.reset_scene()
    E.make_materials()
    mats = {m.name: m for m in bpy.data.materials}
    cache = {}
    E.PIECES.clear()

    def piece(name):
        if name in cache:
            return cache[name]
        path = os.path.join(CASTLE_DIR if name.startswith("SM_ElfCastle") else KIT_DIR, name + ".fbx")
        if not os.path.exists(path):
            print("NO FBX", name)
            cache[name] = None
            return None
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=path, axis_forward="-Y", axis_up="Z", global_scale=1.0, use_custom_normals=True)
        new = [o for o in bpy.data.objects if o not in before]
        keep = None
        for o in new:
            if o.name.startswith("UCX_") or o.type != "MESH":
                bpy.data.objects.remove(o)
            else:
                keep = o
        for sl in keep.material_slots:
            base = sl.material.name.split(".")[0] if sl.material else ""
            if base in mats:
                sl.material = mats[base]
        keep.name = name
        E.PIECES.append(("Showcase", name, keep, 400))
        cache[name] = keep
        return keep

    pl = []
    used = []
    for (n, x, y, z, yaw, mir) in L:
        if piece(n) is None:
            continue
        pl.append((n, x, y, z, yaw, mir))
        used.append({"piece": n, "location_cm": [x, y, z], "yaw_deg": yaw, "mirror_x": bool(mir)})
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "elf_town_layout.json"), "w") as f:
        json.dump({"units": "cm", "axes": "Blender: X east, Y north (gate faces -Y), Z up; yaw about Z, degrees counter-clockwise",
                   "note": "pieces are the exported FBX of the elf castle set and the elf kit; one actor per entry",
                   "pieces": used}, f, indent=1)
    # paving: street + courtyard
    pav = E.material("Paving", [(0.30, (0.30, 0.29, 0.27)), (0.60, (0.52, 0.50, 0.46)), (0.85, (0.70, 0.68, 0.62))], 3.0, 0.85, 0.7, detail=10, wear=0.2)

    def plane(name, x0, x1, y0, y1, z):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        vs = [bm.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
        bm.faces.new(vs)
        lay = bm.loops.layers.color.new("Shade")
        for fc in bm.faces:
            for lp in fc.loops:
                lp[lay] = (1.0, 0.0, 0.0, 1.0)
        bm.to_mesh(me)
        me.materials.append(pav)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        E.PIECES.append(("Showcase", name, ob, 1))
        pl.append((name, 0, 0, 0, 0, False))

    plane("PAVE_STREET", -420, 420, -7600, 0, 0.8)
    plane("PAVE_COURT", -W + 300, W - 300, 150, D - 250, 1.2)
    plane("PAVE_PLAZA", -1900, 1900, -5900, -4300, 1.6)
    if MODE == "layout":
        return
    big = MODE in ("final", "street")
    res, smp = ((2600, 1500), 48) if big else ((1500, 860), 16)
    sun = (4.0, (-50, 8, -35))
    if MODE != "street":
        C.render_scene(os.path.join(OUT, "elf_town_hero.png"), pl, (-6200, -10200, 4300), (0, -2300, 500), lens=32, res=res, samples=smp, lights=(), sun=sun, gsize=30000)
    # render_scene links copies, lights and a ground: clear them so the second picture is not doubled
    orig = {o for _c, _n, o, _h in E.PIECES}
    for ob in list(bpy.context.scene.collection.objects):
        if ob not in orig:
            bpy.data.objects.remove(ob)
    C.render_scene(os.path.join(OUT, "elf_town_street.png"), pl, (40, -4300, 250), (0, 900, 800), lens=22, res=res, samples=smp, lights=(), sun=sun, gsize=30000)


main()
