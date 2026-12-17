"""Olympus castle model on a real example: Diocletian's Palace at Split (built c. 295-305 AD), the Roman emperor's
fortified seaside palace, re-made in the white marble kit.

The real plan, followed here (north = +y, the sea to the south):
* an irregular rectangle about 215 x 175-181 m; landward walls (north, east, west) with square towers at the corners,
  towers flanking each gate and more between them; the sea (south) front unfortified, with an arcaded upper gallery
  (the cryptoporticus, 42 windows) and three projecting loggias over a plain substructure storey;
* four gates: Golden (north, the main one), Silver (east), Iron (west), Bronze (the small sea gate);
* two colonnaded streets crossing: the cardo from the Golden Gate south to the peristyle, the decumanus between the east
  and west gates; the north half was military: barracks ranges round drill yards;
* the peristyle (a court with arcades on Corinthian columns), at its south end the protyron and the vestibule,
  then the imperial apartments along the sea front;
* the octagonal mausoleum ringed by columns in its walled precinct east of the peristyle, the Temple of Jupiter and two
  round temples west of it.
Kit deviations: no domes (Gabe: no Taj Mahal look), so the vestibule and the round temples carry Greek tiled roofs and the
dining hall is a gabled Greek hall; towers are all square (the real gate towers were octagonal; square is the house rule), and the walls are
the kit's 13 m curtain (real 17-20 m).

    python model_split.py <out dir> [complete sea peristyle cutaway]

'cutaway' hides the pieces tagged cut_* (the middle of the sea gallery, the apartments' front wall, roofs and ceilings)
so the imperial apartments' throne hall, upper floors and stairs show.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model_common import Layout, build_scene, shoot
import model_castle as MC
import model_town as MT

L = Layout("Olympus castle on the plan of Diocletian's Palace, Split (white marble kit + Olympus city set)")
put = L.put
MT.L, MT.put, MT.EDGE = L, L.put, ()

XW, YN, YS = 88.0, 108.0, -108.0      # wall lines: east/west, north, south (sea)
YD = 16.0                              # decumanus
W8, W4 = 'Citadel_Wall_8m', 'Citadel_Wall_4m'


def fill(a, b, at, axis, r):
    """Curtain wall from a to b (a < b) along one axis, 8 m pieces and a 4 m piece for an odd half bay."""
    n8 = int((b - a + 0.01) // 8)
    rest = (b - a) - 8 * n8
    p = a
    for _ in range(n8):
        c = p + 4
        put(W8, *((c, at) if axis == 'x' else (at, c)), 0, r)
        p += 8
    if rest > 3.9:
        c = p + 2
        put(W4, *((c, at) if axis == 'x' else (at, c)), 0, r)


def tower(x, y, r, top='Citadel_Tower_Roof_Gable', storeys=1, base='Citadel_Tower_Base_10m'):
    put(base, x, y, 0, r)
    for k in range(storeys):
        put('Citadel_Tower_Chamber_6m', x, y, 10 + 6 * k, r)
    put(top, x, y, 10 + 6 * storeys, r)


def walls():
    # ---- north front, Golden Gate in the middle
    put('Citadel_Gate_16m', 0, YN, 0, 180)
    put('Citadel_Gate_Doors_Bronze', 0, YN - 0.3, 0, 180)
    for s in (-1, 1):
        tower(s * 12, YN, 180, 'Citadel_Tower_Top_Battlement')
        tower(s * 52, YN, 180)
    for lo, hi in ((16, 48), (56, 84)):
        fill(lo, hi, YN, 'x', 180)
        fill(-hi, -lo, YN, 'x', 180)
    # ---- east (Silver Gate) and west (Iron Gate) fronts on the decumanus
    for s, r in ((1, 90), (-1, -90)):
        x = s * XW
        put('Citadel_Gate_16m', x, YD, 0, r)
        put('Citadel_Gate_Doors_Bronze', x - s * 0.3, YD, 0, r)
        tower(x, YD + 12, r, 'Citadel_Tower_Top_Battlement')
        tower(x, YD - 12, r, 'Citadel_Tower_Top_Battlement')
        tower(x, 68, r)
        tower(x, -52, r)
        for lo, hi in ((32, 64), (72, 104), (-48, 4), (-104, -56)):
            fill(lo, hi, x, 'y', r)
    # ---- corners: landward ones as the curtain, the sea ones a storey taller to stand over the gallery
    for s in (-1, 1):
        tower(s * XW, YN, 180)
        tower(s * XW, YS, 0, 'Citadel_Tower_Roof_Gable', storeys=2)
    # ---- sea front: gallery with three loggias; the Bronze (sea) gate under the middle loggia
    for x in range(-80, 81, 8):
        n = 'Citadel_Wall_Sea_Loggia_8m' if x in (-64, 0, 64) else 'Citadel_Wall_Sea_Gallery_8m'
        put(n, x, YS, 0, 0, tag='cut_sea' if -24 <= x <= 24 else '')
    # sea and quay
    L.block(-300, -400, -2.0, 300, YS - 6.0, -0.03, 'sea')
    L.block(-96, YS - 6.0, -0.4, 96, YS - 1.4, 0.02, 'quay')


def arcade_run(x0, y0, x1, y1, face):
    """Arcade along a street from (x0, y0) to (x1, y1) (one axis), front facing `face` (+x, -x, +y, -y)."""
    rz = {'-y': 0, '+y': 180, '+x': 90, '-x': -90}[face]
    if x0 == x1:
        ys = list(range(int(min(y0, y1)) + 4, int(max(y0, y1)), 8))
        for y in ys:
            put('Palace_Arcade_Corinthian_8m', x0, y, 0, rz)
        put('Palace_Arcade_Column_End', x0, min(y0, y1), 0, rz)
        put('Palace_Arcade_Column_End', x0, max(y0, y1), 0, rz)
    else:
        xs = list(range(int(min(x0, x1)) + 4, int(max(x0, x1)), 8))
        for x in xs:
            put('Palace_Arcade_Corinthian_8m', x, y0, 0, rz)
        put('Palace_Arcade_Column_End', min(x0, x1), y0, 0, rz)
        put('Palace_Arcade_Column_End', max(x0, x1), y0, 0, rz)


def streets():
    # cardo: Golden Gate to the peristyle, arcades both sides
    for y in range(int(YN) - 4, -1, -8):
        if not (YD - 4 <= y <= YD + 4):
            put('OC_Paving_Street_8x8', 0, y)
    arcade_run(-6, 24, -6, 104, '+x')
    arcade_run(6, 24, 6, 104, '-x')
    # decumanus: Silver Gate to Iron Gate
    for x in range(-80, 81, 8):
        put('OC_Paving_Sun_8x8' if x == 0 else 'OC_Paving_Street_8x8', x, YD)
    for s in (-1, 1):
        arcade_run(s * 10, YD + 6, s * 82, YD + 6, '-y')
        arcade_run(s * 10, YD - 6, s * 82, YD - 6, '+y')
    put('OC_Fountain_Basin_8m', 0, YD)
    for x in (-40, 40):
        put('OC_Well_Head_Round', x, YD)


def hall(cx, cy, r=0):
    """Greek hall 24 x 16 m from the palace set: two storeys, cornice, marble-tiled gable roof with pediments at the ends."""
    def P(n, x, y, z=0.0, rr=0.0):
        import math as m
        a = m.radians(r)
        put(n, cx + x * m.cos(a) - y * m.sin(a), cy + x * m.sin(a) + y * m.cos(a), z, rr + r)
    for x, n in ((-4, 'Palace_Wall_Loggia_8m'), (4, 'Palace_Wall_Door_8m')):
        P(n, x, -8)
        P('Palace_Cornice_8m', x, -8, 12)
        P('Palace_Wall_8m', x, 8, 0, 180)
        P('Palace_Cornice_8m', x, 8, 12, 180)
    for sx in (-1, 1):
        P('Palace_Wall_8m', sx * 12, 0, 0, sx * 90)
        P('Palace_Cornice_8m', sx * 12, 0, 12, sx * 90)
        P('Palace_Pediment_16m', sx * 12.3, 0, 13.8, sx * 90)
    for (x, y, rr) in ((-12, -8, 0), (12, -8, 90), (12, 8, 180), (-12, 8, -90)):
        P('Palace_Corner_Out', x, y, 0, rr)
        P('Palace_Cornice_Corner', x, y, 12, rr)
    for x in (-8, 0, 8):
        P('Palace_Roof_Tiled_8m', x, 0, 13.8)


def north_quarters():
    """The north half was military: barracks ranges facing a drill yard on each side of the cardo."""
    for s in (-1, 1):
        for x in (28, 60):
            hall(s * x, 36)
            hall(s * x, 92, 180)
        for x in (24, 32, 40, 48, 56, 64):
            for y in (56, 64, 72):
                put('OC_Paving_Agora_8x8', s * x, y)
        put('OC_Statue_Orator_Plinth', s * 44, 64)
        for x in (20, 68):
            put('OC_Brazier_Stone_Pedestal', s * x, 64)


def south_half():
    # ---- peristyle: arcades facing in, paved court, protyron and vestibule at the south end
    arcade_run(-8, -40, -8, -8, '+x')
    arcade_run(8, -40, 8, -8, '-x')
    for y in (-12, -20, -28, -36):
        for x in (-4, 4):
            put('OC_Paving_Agora_8x8', x, y)
    for y in (4, -4):
        put('OC_Paving_Street_8x8', 0, y)
    put('Palace_Protyron_16m', 0, -44, 0, 180)
    put('Palace_Vestibule_Rotunda_16m', 0, -54)
    put('OC_Statue_Athena_Plinth', -4, -37)
    put('OC_Statue_Orator_Plinth', 4, -37)
    for y in (-14, -26):
        put('OC_Brazier_Stone_Pedestal', -5.5, y)
        put('OC_Brazier_Stone_Pedestal', 5.5, y)
    # ---- precinct walls (temenos) east and west of the peristyle
    for s in (-1, 1):
        for x in range(16, 57, 8):
            put('OC_Wall_Plain_8m', s * x, -4, 0, 180)
            put('OC_Wall_Plain_8m', s * x, -44, 0, 0)
        for y in (-40, -32, -24, -16, -8):
            put('OC_Wall_Plain_8m', s * 60, y, 0, 90 * s)
        for y in (-4, -44):
            put('OC_Corner_Pier_5m', s * 60, y)
        for x in range(16, 57, 8):
            for y in (-8, -16, -24, -32, -40):
                if s > 0:
                    put('OC_Paving_Agora_8x8', s * x, y)
    # mausoleum (east), stair facing west to the peristyle
    put('Palace_Mausoleum_Octagon', 38, -24, 0, -90)
    for y in (-10, -38):
        put('OC_Cypress_Tall_6m', 52, y)
    put('OC_Altar_Horned', 22, -12)
    # Temple of Jupiter (west), front facing east, with two round temples
    put('Palace_Temple_Prostyle', -40, -24, 0, 90)
    put('Olympus_Tholos_Doric', -20, -12)
    put('Olympus_Tholos_Doric', -20, -36)
    put('OC_Altar_Horned', -25, -24)
    for x in range(-56, -15, 8):
        for y in (-8, -16, -24, -32, -40):
            put('OC_Paving_Agora_8x8', x, y, -0.004)
    # ---- courts between the precincts and the apartments
    for s in (-1, 1):
        for x in (16, 24, 32, 40, 48):
            put('OC_Paving_Agora_8x8', s * x, -56)
        put('OC_Fountain_Basin_8m', s * 36, -56)
        put('OC_Hedge_Box_4m', s * 20, -51)
        put('OC_Hedge_Box_4m', s * 52, -51)
    # ---- imperial apartments along the sea front
    MC.palace(L, 0, -98.0, 0.0, True)          # centre: throne hall and state rooms (tags cut_*)
    n0 = len(L.items)
    MC.palace(L, -56, -98.0, 0.0, False)       # west wing: private apartments
    L.items[n0:] = [it[:6] + ('',) for it in L.items[n0:]]
    hall(52, -82)                              # east: the dining hall (triclinium)
    baths(76, -82)
    for x in range(-80, 81, 8):                # cryptoporticus floor behind the sea gallery
        put('OlyInt_Floor_8x8', x, -102.5, 0.0, tag='cut_sea' if -24 <= x <= 24 else '')


def baths(cx, cy):
    """Bath suite: rooms round a court with a plunge pool, under hip and gable roofs."""
    # a narrower block (16 m wide) fitting between the domed hall and the east wall
    for k in (-1, 1):
        put('OC_Wall_Relief_8m', cx + 4 * k, cy - 12, 0, 0)
        put('OC_Wall_Window_8m', cx + 4 * k, cy + 12, 0, 180)
    for k in (-1, 0, 1):
        put('OC_Wall_Window_8m', cx + 8, cy + 8 * k, 0, 90)
    for sx in (-1, 1):
        for sy in (-1, 1):
            put('OC_Corner_Pier_5m', cx + sx * 8, cy + sy * 12)
    for dy in (-1, 1):
        for dx in (-1, 1):
            put('OC_Roof_Hip_8x8m', cx + 4 * dx, cy + 8 * dy, 5)
    put('OlyInt_Pool_8x8', cx, cy)
    for dx in (-1, 1):
        put('OC_Peristyle_Column_Ionic_5m', cx + 3.4 * dx, cy - 3.4)
        put('OC_Peristyle_Column_Ionic_5m', cx + 3.4 * dx, cy + 3.4)


walls()
streets()
north_quarters()
south_half()

if __name__ == '__main__':
    outdir = sys.argv[1]
    shots = sys.argv[2:] or ['complete', 'sea', 'peristyle', 'cutaway']
    os.makedirs(outdir, exist_ok=True)
    L.write(os.path.join(outdir, 'olympus_stronghold_layout.json'))
    objs = build_scene(L, int(os.environ.get('SAMPLES', 48)), sun=(-30, 0, 38))
    CUT = ('cut_sea', 'cut_palace', 'cut_roof', 'cut_ceiling')
    cams = {'complete': ((150, -255, 150), (0, -12, 4), 34, ()),
            'sea': ((60, -205, 14), (0, -104, 13), 30, ()),
            'peristyle': ((0, 4, 1.8), (0, -54, 7.5), 22, ()),
            'cutaway': ((-30, -165, 72), (0, -84, 2), 32, CUT)}
    for s in shots:
        loc, tgt, lens, hide = cams[s]
        shoot(os.path.join(outdir, 'olympus_stronghold_%s.jpg' % s), (loc, tgt, lens), hide, objs)
