"""Gehenna CASTLE: one massive joined building (not separate buildings inside walls), after the High Castle of Malbork scaled up:
four wings 16 m deep and four storeys high closed round a courtyard, a dungeon level under them, corner towers, a great keep
tower, a dry moat with a bridge to the gate. Inside: a stair hall with stairs on every level, a double-height great hall, a
double-height throne room above it, a chapel, a library and bedchambers, and the dungeon cells. The courtyard has a
two-storey cloister and stair turrets in its corners. The south-west corner is cut away so the rooms show.
Uses only the Gehenna castle kit (with its fortress pieces) and city kit FBX.

Run:  python castle_keep.py <castle fbx dir> <city fbx dir> <out dir> [hero|south|west|court|all|none]"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town as T
from town import put
import bpy, bmesh
from shapely.geometry import Point, box
from shapely.prepared import prep

X0, Y0, X1, Y1 = -32, -36, 32, 36          # outer wall centre lines (64 x 72 m)
IX0, IY0, IX1, IY1 = -16, -20, 16, 20      # courtyard wall centre lines (32 x 40 m)
ST = (0, 5, 10, 15)                        # storeys; roofs at 20; dungeon at -5
CUT_X = 8                                  # south wing cut open for x < 8
CUT_Y = 8                                  # west wing cut open for y < 8
MOAT_W = 8.0


def bays(a, b):
    return [a + 2 + 4 * i for i in range(int(round((b - a) / 4)))]


def cut_s(x):           # south wing outer face bay is cut away
    return x < CUT_X


def cut_w(y):
    return y < CUT_Y


def outer_pick(z, i):
    if z == 0:
        return 'SM_Geh_Wall_Window_4m' if i % 3 == 1 else 'SM_Geh_Wall_4m'
    if z == 5:
        return 'SM_Geh_Wall_Window_4m'
    if z == 10:
        return 'SM_Geh_Wall_Window_Great_4m'
    return 'SM_Geh_Wall_Window_4m' if i % 2 else 'SM_Geh_Wall_Arcade_Blind_4m'


# ------------------------------------------------------------------ shell
def shell():
    for z in (-5,) + ST:
        for i, x in enumerate(bays(X0, X1)):
            if not cut_s(x):
                put('SM_Geh_Wall_4m' if z < 0 else outer_pick(z, i), x, Y0, z, 0)
            if z == 0 and abs(x) < 2.5:
                put('SM_Geh_Wall_Portal_4m', x, Y1, z, 180)
            else:
                put('SM_Geh_Wall_4m' if z < 0 else outer_pick(z, i), x, Y1, z, 180)
        for i, y in enumerate(bays(Y0, Y1)):
            put('SM_Geh_Wall_4m' if z < 0 else outer_pick(z, i), X1, y, z, 90)
            if not cut_w(y):
                put('SM_Geh_Wall_4m' if z < 0 else outer_pick(z, i), X0, y, z, -90)
        if z < 0:
            continue
        cw = lambda c: 'SM_Geh_Wall_Portal_4m' if (z == 0 and abs(c) < 2.5) else ('SM_Geh_Wall_Window_4m' if z else 'SM_Geh_Wall_4m')
        for x in bays(IX0, IX1):
            put(cw(x), x, IY1, z, 0); put(cw(x), x, IY0, z, 180)
        for y in bays(IY0, IY1):
            put(cw(y), IX1, y, z, -90); put(cw(y), IX0, y, z, 90)
    # dungeon walls along the courtyard side of the cut (the rest of the dungeon is solid ground)
    for x in bays(IX0, CUT_X):
        put('SM_Geh_Wall_4m', x, IY0, -5, 180)
    for y in bays(IY0, CUT_Y):
        put('SM_Geh_Wall_4m', IX0, y, -5, 90)
    # partitions where the cut ends (x = 8 across the south wing, y = 8 across the west wing), all levels
    for z in (-5,) + ST:
        for y in bays(Y0, IY0):
            put('SM_Geh_Wall_Portal_4m' if (z >= 0 and y == -26) else 'SM_Geh_Wall_4m', CUT_X, y, z, 90)
        for x in bays(X0, IX0):
            put('SM_Geh_Wall_Portal_4m' if (z >= 0 and x == -22) else 'SM_Geh_Wall_4m', x, CUT_Y, z, 180)
    # buttresses with pinnacles on the outer faces, every 8 m
    for x in range(X0 + 8, X1, 8):
        for z in ST:
            if not cut_s(x - 0.1):
                put('SM_Geh_Buttress_Pier_5m', x, Y0, z, 0)
            put('SM_Geh_Buttress_Pier_5m', x, Y1, z, 180)
        if not cut_s(x - 0.1):
            put('SM_Geh_Pinnacle_Small_3m', x, Y0 - 1.25, 20.0)
        put('SM_Geh_Pinnacle_Small_3m', x, Y1 + 1.25, 20.0)
    for y in range(Y0 + 8, Y1, 8):
        for z in ST:
            put('SM_Geh_Buttress_Pier_5m', X1, y, z, 90)
            if not cut_w(y + 0.1):
                put('SM_Geh_Buttress_Pier_5m', X0, y, z, -90)
        put('SM_Geh_Pinnacle_Small_3m', X1 + 1.25, y, 20.0)
        if not cut_w(y + 0.1):
            put('SM_Geh_Pinnacle_Small_3m', X0 - 1.25, y, 20.0)
    # ground-floor slab under every wing (the dungeon ceiling), upper floors only where the cut shows them
    for x in bays(X0, X1):
        for y in bays(Y0, Y1):
            if IX0 < x < IX1 and IY0 < y < IY1:
                continue
            if (x, y) == (-30, -34):
                put('SM_GehI_Floor_Marble_Opening_4x4', x, y, 0, 180)
            else:
                put('SM_GehI_Floor_Marble_4x4', x, y, 0)


def roofs():
    """Double-pile roofs (two 9 m spans per 16 m wing). East/west wings run north-south and end in show gables; north/south
    wings run between them. Cut bays leave the roof off; the cut edges close with gable ends."""
    for xr in (X1 - 4, X1 - 12):
        for y in bays(Y0, Y1):
            put('SM_Geh_Roof_Gable_4m', xr, y, 20, 90)
        put('SM_Geh_Gable_Show_8m', xr, Y0, 20, 0); put('SM_Geh_Gable_Show_8m', xr, Y1, 20, 180)
    for xr in (X0 + 4, X0 + 12):
        for y in bays(Y0, Y1):
            if cut_w(y):
                continue
            put('SM_Geh_Roof_Gable_End_4m' if y == CUT_Y + 2 else 'SM_Geh_Roof_Gable_4m', xr, y, 20, -90 if y == CUT_Y + 2 else 90)
        put('SM_Geh_Gable_Show_8m', xr, Y1, 20, 180)
    for yr in (Y1 - 4, Y1 - 12):
        for x in bays(-20, 20):
            put('SM_Geh_Roof_Gable_4m', x, yr, 20)
    for yr in (Y0 + 4, Y0 + 12):
        for x in bays(-20, 20):
            if cut_s(x):
                continue
            put('SM_Geh_Roof_Gable_End_4m' if x == CUT_X + 2 else 'SM_Geh_Roof_Gable_4m', x, yr, 20, 180 if x == CUT_X + 2 else 0)


def towers():
    for (x, y, top) in ((X1, Y0, 30), (X0, Y1, 30), (X1, Y1, 50)):
        for k, z in enumerate(range(-5, top, 5)):
            put('SM_Geh_Tower_Shaft_Window_5m' if (z >= 20 and k % 2) else 'SM_Geh_Tower_Shaft_Plain_5m', x, y, z)
        if top > 30:
            put('SM_Geh_Tower_Belfry_5m', x, y, top); top += 5
        put('SM_Geh_Tower_Crown_Square_2m', x, y, top)
        put('SM_Geh_Roof_Spire_Square_6m', x, y, top + 1.6)


def courtyard():
    for x in (-10, -6, -2, 2, 6, 10):
        put('SM_Geh_Cloister_Bay_4m', x, IY1 - 3.6, 0, 0); put('SM_Geh_Cloister_Bay_4m', x, IY0 + 3.6, 0, 180)
    for y in bays(-16, 16):
        put('SM_Geh_Cloister_Bay_4m', IX1 - 3.6, y, 0, -90); put('SM_Geh_Cloister_Bay_4m', IX0 + 3.6, y, 0, 90)
    for (x, y, r) in ((14, 18, 180), (-14, 18, 180), (14, -18, 0), (-14, -18, 0)):
        for z in ST:
            put('SM_Geh_StairTurret_Square_5m' if z == 0 else 'SM_Geh_StairTurret_Square_Upper_5m', x, y, z, r)
        put('SM_Geh_StairTurret_Spire_4m', x, y, 20)
    for x in bays(-12, 12):
        for y in bays(-16, 16):
            put('SM_GehC_Street_Paving_4x4', x, y, 0.0)
    put('SM_GehC_Fountain_Plaza', 0, 0, 0, 0)
    for x, y in ((-6, -9), (6, 9), (-6, 9), (6, -9)):
        put('SM_GehI_Brazier_Hellfire', x, y)
    put('SM_GehC_Well_Roofed', 6, -4, 0, 20)


def approach():
    """Bridge over the dry moat to the north portal, and a barbican gate tower on the far bank."""
    put('SM_Geh_Bridge_Arch_8m', 0, Y1 + 0.4 + MOAT_W / 2, -5, 90)
    put('SM_GehC_Gate_Tower_6m', 0, Y1 + 0.4 + MOAT_W + 3.6, 0, 0)
    put('SM_GehC_Gate_Tower_Roof_6m', 0, Y1 + 0.4 + MOAT_W + 3.6, 13, 0)
    for x in (-3.2, 3.2):
        put('SM_GehI_Brazier_Hellfire', x, Y1 + 1.4)
    # moat revetment on the far side
    o = MOAT_W + 0.4
    for x in bays(X0 - 8, X1 + 8):
        if x > CUT_X:                                   # the cut side is dug out as a section (see terrain())
            put('SM_Geh_Wall_4m', x, Y0 - o, -5, 180)
        if abs(x) > 2.5:
            put('SM_Geh_Wall_4m', x, Y1 + o, -5, 0)
    for y in bays(Y0 - 8, Y1 + 8):
        if y > CUT_Y:
            put('SM_Geh_Wall_4m', X0 - o, y, -5, 90)
        put('SM_Geh_Wall_4m', X1 + o, y, -5, -90)


# ------------------------------------------------------------------ the rooms in the cut
def stair_hall():
    """Corner block x -32..-16, y -36..-20: a tall open hall with flights on every level and landings between them."""
    put('SM_GehI_Stairs_Spiral_Newel_5m', -30, -34, -5)                  # down to the dungeon
    put('SM_GehI_Stairs_Grand_Straight_5m', -21, -34, 0, 0)              # 0 -> 5
    put('SM_GehI_Stairs_Grand_Straight_5m', -29, -22, 5, 180)            # 5 -> 10
    put('SM_GehI_Stairs_Grand_Straight_5m', -21, -34, 10, 0)             # 10 -> 15
    for x in bays(X0, IX0):
        put('SM_GehI_Floor_Marble_4x4', x, -22, 5)
        put('SM_GehI_Floor_Marble_4x4', x, -34, 10)
        put('SM_GehI_Floor_Marble_4x4', x, -22, 15)
    for z in (5, 15):
        put('SM_GehI_Chandelier_Iron_Wheel', -25, -29, z + 3.8)
    put('SM_GehI_Banner_Wall_Long', -31.4, -28, 1.0, 90)
    put('SM_GehI_Candelabra_Standing_Iron', -26.0, -35.0, 0)
    # walls between the stair hall and the rooms (doors on the landings)
    for z in ST:
        for y in bays(Y0, IY0):
            door = (z == 0 and y == -26) or (z == 10 and y == -34)
            put('SM_Geh_Wall_Portal_4m' if door else 'SM_Geh_Wall_4m', IX0, y, z, 90)
        for x in bays(X0, IX0):
            door = (z == 0 and x == -22) or (z == 15 and x == -22)
            put('SM_Geh_Wall_Portal_4m' if door else 'SM_Geh_Wall_4m', x, IY0, z, 180)


def great_hall_and_throne_room():
    xs = bays(IX0, CUT_X)                  # -14 .. 6
    ys = bays(Y0, IY0)                     # -34 .. -22
    # great hall, z 0..10: piers down the middle, rib vaults at the top, two long tables, the hellmouth fireplace
    for x in (-12, -8, -4, 0, 4):
        put('SM_GehI_Pier_Cluster_5m', x, -28, 0); put('SM_GehI_Pier_Cluster_5m', x, -28, 5)
    for x in xs:
        for y in ys:
            put('SM_GehI_Ceiling_RibVault_4x4', x, y, 5)
            put('SM_GehI_Floor_Marble_4x4', x, y, 10)
    for y in (-32.0, -24.4):
        for x in (-10.0, -4.0, 2.0):
            put('SM_GehI_Table_Long_Carved_3m', x, y, 0)
            for k in (-1.0, 0.0, 1.0):
                put('SM_GehI_Chair_Tall_Carved', x + k, y - 0.8, 0, 0); put('SM_GehI_Chair_Tall_Carved', x + k, y + 0.8, 0, 180)
    put('SM_GehI_Fireplace_Hellmouth_4m', -6, IY0 - 1.3, 0, 0)
    put('SM_GehI_Fireplace_Hellmouth_4m', 2, IY0 - 1.3, 0, 0)
    for x in (-10.0, 6.0):
        put('SM_GehI_Banner_Wall_Long', x, IY0 - 0.45, 3.5, 180)
    for x in (-10, -2, 6):
        put('SM_GehI_Chandelier_Iron_Wheel', x, -31, 7.4); put('SM_GehI_Chandelier_Iron_Wheel', x, -25, 7.4)
    put('SM_GehI_Brazier_Hellfire', -14.0, -28.0, 0)
    # throne room, z 10..20: columns down both sides, the throne on its dais at the west end, banners, chandeliers
    for x in (-8, -4, 0, 4):
        for y in (-33.0, -23.0):
            put('SM_GehI_Column_Fluted_5m', x, y, 10); put('SM_GehI_Column_Fluted_5m', x, y, 15)
    for x in xs:
        for y in ys:
            put('SM_GehI_Ceiling_RibVault_4x4', x, y, 15)
    put('SM_GehI_Throne_Spired_Dais', -13.0, -28.0, 10, 90)
    for y in (-31.5, -24.5):
        put('SM_GehI_Banner_Wall_Long', IX0 + 0.45, y, 11.5, 90)
        put('SM_GehI_Candelabra_Standing_Iron', -11.0, y, 10)
    for x in (-6, 2):
        put('SM_GehI_Chandelier_Iron_Wheel', x, -28, 18.0)
    for x in (-2.0, 6.0):
        put('SM_GehI_Brazier_Hellfire', x, -28.0, 10)
    for x in (-6.0, -2.0, 2.0):
        put('SM_GehI_Banner_Wall_Long', x, IY0 - 0.45, 13.5, 180)


def chapel_and_chambers():
    xs = bays(X0, IX0)                     # -30 .. -18
    ys = bays(IY0, CUT_Y)                  # -18 .. 6
    # chapel, z 0..10: two rows of piers, vaults, pews, the altar at the north end
    for y in (-14, -10, -6, -2, 2):
        for x in (-28, -20):
            put('SM_GehI_Pier_Cluster_5m', x, y, 0); put('SM_GehI_Pier_Cluster_5m', x, y, 5)
    for x in xs:
        for y in ys:
            put('SM_GehI_Ceiling_RibVault_4x4', x, y, 5)
            put('SM_GehI_Floor_Marble_4x4', x, y, 10)
            put('SM_GehI_Floor_Marble_4x4', x, y, 15)
            put('SM_GehI_Ceiling_RibVault_4x4', x, y, 15)
    put('SM_GehI_Altar_Block_Carved', -24, CUT_Y - 1.4, 0, 0)
    for x in (-26.4, -21.6):
        put('SM_GehI_Candelabra_Standing_Iron', x, CUT_Y - 1.0, 0)
    put('SM_GehI_Banner_Wall_Long', -24, CUT_Y - 0.45, 3.0, 180)
    for y in (-14.0, -11.0, -8.0, -5.0, -2.0):
        for x in (-25.6, -24.6, -23.4, -22.4):
            put('SM_GehI_Chair_Tall_Carved', x, y, 0, 180)
    for y in (-12, -2):
        put('SM_GehI_Chandelier_Iron_Wheel', -24, y, 7.4)
    put('SM_GehI_Sarcophagus_Carved', -30.0, -6.0, 0, 90)
    # library, z 10..15
    for y in (-16.0, -12.0, -8.0, -4.0, 0.0, 4.0):
        put('SM_GehI_Bookcase_Gothic_2m', IX0 - 0.42, y, 10, 90)
    for x in (-27.0, -23.0):
        put('SM_GehI_Bookcase_Gothic_2m', x, CUT_Y - 0.42, 10, 180)
    for y in (-10.0, -2.0):
        put('SM_GehI_Table_Long_Carved_3m', -24.0, y, 10)
        put('SM_GehI_Chair_Tall_Carved', -25.0, y - 0.8, 10, 0); put('SM_GehI_Chair_Tall_Carved', -23.0, y + 0.8, 10, 180)
    put('SM_GehI_Candelabra_Standing_Iron', -29.0, -14.0, 10); put('SM_GehI_Candelabra_Standing_Iron', -29.0, 2.0, 10)
    put('SM_GehI_Chandelier_Iron_Wheel', -24, -6, 13.8)
    # bedchambers, z 15..20
    put('SM_GehI_Bed_Canopy_Gothic', -20.4, -15.0, 15, 90)
    put('SM_GehI_Bed_Canopy_Gothic', -20.4, -2.0, 15, 90)
    put('SM_GehI_Brazier_Hellfire', -26.0, -9.0, 15)
    put('SM_GehI_Chair_Tall_Carved', -27.0, -15.0, 15, -90); put('SM_GehI_Chair_Tall_Carved', -27.0, -2.0, 15, -90)
    put('SM_GehI_Candelabra_Standing_Iron', -18.6, -11.4, 15); put('SM_GehI_Candelabra_Standing_Iron', -18.6, 1.4, 15)
    for x in (-26.0,):
        put('SM_GehI_Banner_Wall_Long', x, CUT_Y - 0.45, 16.0, 180)
    for y in (-8.0,):
        for x in bays(X0, IX0):
            put('SM_Geh_Wall_Portal_4m' if x == -22 else 'SM_Geh_Wall_4m', x, y, 15, 0)    # wall between the two bedchambers


def dungeon():
    """z -5..0 under the cut: a corridor with cells along the outer side of the south wing, stores under the chapel."""
    for x in bays(X0, CUT_X):
        for y in bays(Y0, IY0):
            if (x, y) != (-30, -34):
                put('SM_GehI_Floor_Marble_4x4', x, y, -5)
    for x in bays(X0, IX0):
        for y in bays(IY0, CUT_Y):
            put('SM_GehI_Floor_Marble_4x4', x, y, -5)
    for x in (-12, -4, 4):                                   # cell walls
        for y in (-34, -30):
            put('SM_Geh_Wall_4m', x, y, -5, 90)
    for i, x in enumerate(bays(IX0, CUT_X)):                 # cell fronts with doors
        put('SM_Geh_Wall_Portal_4m' if i % 2 == 0 else 'SM_Geh_Wall_4m', x, -28, -5, 0)
    for x, y in ((-10, -33.5), (-2, -33.5), (6, -33.5)):
        put('SM_GehI_Brazier_Hellfire', x, y, -5)
    put('SM_GehI_Sarcophagus_Carved', -14.0, -33.0, -5, 0)
    put('SM_GehI_Chair_Tall_Carved', -6.0, -31.5, -5, 0)
    put('SM_GehI_Table_Long_Carved_3m', 2.0, -32.5, -5)
    for x in (-10.0, -2.0, 6.0):
        put('SM_GehI_Candelabra_Standing_Iron', x, -26.0, -5)
    for (x, y) in ((-30, -14), (-29, -10), (-30, 0), (-18.5, 4), (-19, -16)):
        put('SM_GehC_Barrel_Iron_Bound', x, y, -5)
    for (x, y, r) in ((-30, -4, 0), (-19, -6, 40), (-27, 5, 90)):
        put('SM_GehC_Crates_Stack', x, y, -5, r)
    put('SM_GehI_Brazier_Hellfire', -24.0, -8.0, -5)


def build():
    shell()
    roofs()
    towers()
    courtyard()
    approach()
    stair_hall()
    great_hall_and_throne_room()
    chapel_and_chambers()
    dungeon()


# ------------------------------------------------------------------ ground (render only, not kit pieces)
def terrain():
    o = MOAT_W + 0.4
    low = box(X0 - o, Y0 - o, X1 + o, Y1 + o).difference(box(IX0 + 0.4, IY0 + 0.4, IX1 - 0.4, IY1 - 0.4))
    low = low.union(box(-101, -101, CUT_X, Y0 - o + 0.5)).union(box(-101, -101, X0 - o + 0.5, CUT_Y))   # section dig on the cut side
    lp = prep(low.buffer(0.01))
    xs, ys = range(-100, 81, 1), range(-100, 85, 1)
    me = bpy.data.meshes.new('terrain'); bm = bmesh.new(); V = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            V[i, j] = bm.verts.new((x, y, -5.45 if lp.contains(Point(x, y)) else -0.03))
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            bm.faces.new((V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]))
    bm.to_mesh(me); bm.free()
    g = bpy.data.materials.new('earth'); g.use_nodes = True
    b = g.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.035, 0.032, 0.03, 1); b.inputs['Roughness'].default_value = 0.85
    me.materials.append(g)
    ob = bpy.data.objects.new('terrain', me); bpy.context.scene.collection.objects.link(ob)
    for (fx0, fy0, fx1, fy1) in ((80, -800, 800, 800), (-800, -800, -100, 800), (-100, 84, 80, 800), (-100, -800, 80, -100)):
        bpy.ops.mesh.primitive_plane_add(size=1, location=((fx0 + fx1) / 2, (fy0 + fy1) / 2, -0.03))
        p = bpy.context.object; p.scale = (fx1 - fx0, fy1 - fy0, 1); p.data.materials.append(g)


def shoot(out, which):
    scn = bpy.context.scene
    q = os.environ.get('QUICK')
    T.setup(scn, 1200 if q else 2400, 750 if q else 1500, 12 if q else 40)
    T.world_dusk(scn)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.1
    terrain()
    T.light('SUN', (0, 0, 60), 2.6, (1.0, 0.95, 0.9), rot=(56, 0, -48), size=0.03)
    T.light('SUN', (0, 0, 60), 0.5, (0.5, 0.58, 0.9), rot=(65, 0, 140), size=0.2)
    warm = (1.0, 0.55, 0.25)
    for (x, y, z, w, s) in ((-4, -28, 9.0, 2600, 12), (-4, -28, 19.0, 2200, 12), (-24, -6, 9.0, 2000, 10), (-24, -6, 14.2, 1000, 9),
                            (-24, -6, 19.0, 1000, 9), (-24, -28, 4.5, 700, 8), (-24, -28, 9.5, 600, 8), (-24, -28, 14.5, 600, 8),
                            (-24, -28, 19.5, 600, 8), (-4, -31, -1.2, 900, 10), (-4, -24, -1.2, 500, 8), (-24, -6, -1.2, 800, 10)):
        T.light('AREA', (x, y, z), w, warm, size=s)
    shots = {
        'hero': ((-122, -128, 76), (0, 4, 14), 32, 'gehenna_castle_keep.png'),
        'south': ((-6, -86, 0.5), (-8, -27, 7.5), 30, 'gehenna_castle_keep_south.png'),
        'west': ((-92, -8, 0.5), (-24, -8, 7.5), 30, 'gehenna_castle_keep_west.png'),
        'court': ((-3.0, -15.0, 1.7), (4.0, 14.0, 11.0), 20, 'gehenna_castle_keep_court.png'),
    }
    for k, (loc, tgt, lens, fn) in shots.items():
        if which in (k, 'all'):
            T.cam(loc, tgt, lens)
            scn.render.filepath = os.path.join(out, fn); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    out = a[2]; os.makedirs(out, exist_ok=True)
    T.TOWN = T.load(a[0], a[1])
    build()
    json.dump({'name': 'Gehenna castle (one building, after the High Castle of Malbork, scaled up)',
               'units': 'Blender metres; ue_* in Unreal cm/yaw',
               'ground_not_kit_pieces': {'dry_moat_and_dungeon_floor_z_m': -5.45, 'moat_width_m': MOAT_W},
               'pieces': T.LAYOUT}, open(os.path.join(out, 'gehenna_castle_keep_layout.json'), 'w'), indent=1)
    print('placed', len(T.LAYOUT), 'pieces')
    if len(a) > 3 and a[3] != 'none':
        shoot(out, a[3])
