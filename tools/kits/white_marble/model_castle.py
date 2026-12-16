"""Olympus citadel model (the first, simpler castle model; the castle model is now model_split.py, and castle() here is
reused for the acropolis of model_town.py): the complete citadel (curtain walls, square towers, gatehouse, stair tower, wall stair) with the palace
inside, and the palace fitted out with its interior: a two-storey throne hall (two-tier colonnades, coffered ceilings, throne
under its canopy), and side wings with an upper floor reached by an imperial stair and an open helix stair.

    python model_castle.py <out dir> [complete cutaway inside]

'cutaway' hides the pieces tagged "cut" (palace front wall and roofs, hall ceilings, the citadel's front curtain) so the
levels and stairs show. The layout file lists every piece, tags included, so Unreal can rebuild either version.
castle() is also used by model_town.py for the acropolis.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model_common import Layout, build_scene, shoot


def castle(L, ox=0.0, oy=0.0, oz=0.0, interior=True):
    """Citadel 80 x 64 m: front (gate) wall at y = oy facing -y, centred on x = ox, standing at z = oz."""
    P = lambda n, x, y, z=0.0, r=0.0, **k: L.put(n, ox + x, oy + y, oz + z, r, **k)
    W = 'Citadel_Wall_8m'
    old = L.tag
    # ---- front curtain with the gatehouse (cut away in the cutaway shot)
    L.tag = 'cut_front'
    for x in (-32, -24, -8, 8, 16, 24, 32):
        P(W, x, 0)
    P('Citadel_Wall_Postern_8m', -16, 0)
    P('Citadel_Tower_Gatehouse_10m', 0, 0)
    P('Citadel_Tower_Chamber_6m', 0, 0, 10)
    P('Citadel_Tower_Top_Pavilion', 0, 0, 16)
    for x in (-28, -12, 12, 28):
        P('Citadel_Banner_Gold', x, 0.6, 10)
    L.tag = old
    # ---- corner towers
    for (x, y, r, top) in ((-40, 0, 0, 'Citadel_Tower_Top_Pavilion'), (40, 0, 0, 'Citadel_Tower_Top_Pavilion'),
                           (-40, 64, 180, 'Citadel_Tower_Roof_Gable'), (40, 64, 180, 'Citadel_Tower_Roof_Gable')):
        P('Citadel_Tower_Base_10m', x, y, 0, r)
        P('Citadel_Tower_Chamber_6m', x, y, 10, r)
        P(top, x, y, 16, r)
    # ---- west curtain (outside -x): a stair up the inside face, then plain walls
    P('Citadel_Wall_Stair_16m', -40, 12, 0, -90)
    for y in (24, 32, 40, 48, 56):
        P(W, -40, y, 0, -90)
    # ---- east curtain (outside +x) with a stair tower in the middle
    for y in (8, 16, 24, 40, 48, 56):
        P(W, 40, y, 0, 90)
    P('Citadel_Tower_Stair_10m', 40, 32, 0, 90)
    P('Citadel_Tower_Chamber_6m', 40, 32, 10, 90)
    P('Citadel_Tower_Top_Battlement', 40, 32, 16, 90)
    # ---- back curtain, outside +y
    for x in range(-32, 33, 8):
        P(W, x, 64, 0, 180)
    palace(L, ox, oy + 14.0, oz, interior)
    # ---- forecourt and garden
    for x in (-8, 0, 8):
        P('OC_Paving_Sun_8x8' if x == 0 else 'OC_Paving_Agora_8x8', x, 8.6)
    for sx in (-1, 1):
        P('OC_Brazier_Stone_Pedestal', sx * 6, 6)
        P('OC_Statue_Athena_Plinth' if sx < 0 else 'OC_Statue_Orator_Plinth', sx * 16, 7)
        P('OC_Cypress_Tall_6m', sx * 30, 6)
        P('OC_Cypress_Tall_6m', sx * 30, 12)
    P('Olympus_Tholos', -24, 55)
    P('OC_Fountain_Basin_8m', 22, 55)
    for x in (12, 32):
        P('OC_Hedge_Box_4m', x, 51.5)
        P('OC_Hedge_Box_4m', x, 58.5)


def palace(L, ox, Y0, oz, interior):
    """Palace 48 x 32 m, two 6 m storeys, cornice z 12-13.8; front wall at y = Y0 facing -y."""
    P = lambda n, x, y, z=0.0, r=0.0, **k: L.put(n, ox + x, Y0 + y, oz + z, r, **k)
    old = L.tag
    D = 32.0
    L.tag = 'cut_palace'
    for x, n in ((-16, 'Palace_Wall_Balcony_8m'), (-8, 'Palace_Wall_Loggia_8m'), (0, 'Palace_Wall_Door_8m'),
                 (8, 'Palace_Wall_Loggia_8m'), (16, 'Palace_Wall_Balcony_8m')):
        P(n, x, 0)
        P('Palace_Cornice_8m', x, 0, 12)
    for (x, r) in ((-24, 0), (24, 90)):
        P('Palace_Corner_Out', x, 0, 0, r)
        P('Palace_Cornice_Corner', x, 0, 12, r)
    P('Palace_Propylon_16m', 0, -0.6)
    L.tag = 'cut_roof'
    for y in (8, 24):
        for x in (-20, -12, -4, 4, 12, 20):
            P('Palace_Roof_Tiled_8m', x, y, 13.8)
        for sx in (-1, 1):
            P('Palace_Pediment_16m', sx * 24.3, y, 13.8, sx * 90)
    L.tag = old
    for x in (-16, -8, 0, 8, 16):
        P('Palace_Wall_8m', x, D, 0, 180)
        P('Palace_Cornice_8m', x, D, 12, 180)
    for (x, r) in ((24, 180), (-24, -90)):
        P('Palace_Corner_Out', x, D, 0, r)
        P('Palace_Cornice_Corner', x, D, 12, r)
    for sx in (-1, 1):
        for y, n in ((8, 'Palace_Wall_Loggia_8m'), (16, 'Palace_Wall_8m'), (24, 'Palace_Wall_Loggia_8m')):
            P(n, sx * 24, y, 0, sx * 90)
            P('Palace_Cornice_8m', sx * 24, y, 12, sx * 90)
    if interior:
        palace_interior(L, ox, Y0, oz)


def palace_interior(L, ox, Y0, oz):
    P = lambda n, x, y, z=0.0, r=0.0, **k: L.put(n, ox + x, Y0 + y, oz + z, r, **k)
    rows = (4, 12, 20, 28)
    old = L.tag
    # ---- throne hall: nave 16 m, two-tier colonnades, aisles to the partition walls at x = +-12.8
    for y in rows:
        n = {4: 'OlyInt_Floor_8x8_KeyBorder', 12: 'OlyInt_Floor_8x8_Sunburst', 20: 'OlyInt_Floor_8x8_KeyBorder', 28: 'OlyInt_Floor_8x8'}[y]
        for x in (-4, 4):
            P(n, x, y)
        for sx in (-1, 1):
            P('OlyInt_Floor_8x8', sx * 10.8, y, -0.004)
            P('OlyInt_Colonnade_TwoTier_8m', sx * 8, y, 0, -sx * 90)
            lower = {4: 'OlyInt_Wall_8m', 12: 'OlyInt_Wall_Door_8m', 20: 'OlyInt_Archway_8m', 28: 'OlyInt_Wall_8m'}[y]
            upper = {4: 'OlyInt_Wall_Window_8m', 12: 'OlyInt_Wall_8m', 20: 'OlyInt_Wall_Window_8m', 28: 'OlyInt_Wall_8m'}[y]
            P(lower, sx * 12.8, y, 0, sx * 90)
            P(upper, sx * 12.8, y, 6, sx * 90)
    L.tag = 'cut_ceiling'
    for y in rows:
        for x in (-4, 4):
            P('OlyInt_Ceiling_Oculus_8x8' if (y == 12 and x == -4) else 'OlyInt_Ceiling_Coffered_8x8', x, y, 12)
        for sx in (-1, 1):
            P('OlyInt_Ceiling_Coffered_8x8', sx * 10.2, y, 12.4)
    L.tag = old
    P('OlyInt_Throne_Olympian', 0, 28.2)
    P('OlyInt_Throne_Canopy', 0, 28.2)
    P('OlyInt_Altar_Hearth_Round', 0, 12)
    for sx in (-1, 1):
        P('OlyInt_Lampstand_Gold', sx * 3.4, 24.5)
        P('OlyInt_Lampstand_Gold', sx * 5.5, 6.0)
        P('OlyInt_Balcony_Overlook', sx * 7.4, 16.0, 6.0, -sx * 90)
        P('OlyInt_Drape_Swag_8m', sx * 8, 24.0, -0.3, 90)
    # ---- wings (x 12.8 .. 23.4): ground floor + upper floor at z 6
    for sx in (-1, 1):
        for y in rows:
            east_stair = sx > 0 and y in (4, 12)
            west_helix = sx < 0 and y == 28
            if sx < 0 and y == 12:
                P('OlyInt_Pool_8x8', sx * 17.1, y)
            else:
                P('OlyInt_Floor_8x8', sx * 17.1, y)
            P('OlyInt_Floor_8x8', sx * 19.4, y, -0.004)
            if east_stair:
                continue
            if west_helix:
                P('OlyInt_Floor_Opening_Round_8x8', sx * 17.1, y, 6)
                continue
            P('OlyInt_Floor_8x8', sx * 17.1, y, 6)
            P('OlyInt_Floor_8x8', sx * 19.4, y, 5.996)
    P('OlyInt_Stairs_Imperial_6m', 18.1, 1.4)
    P('OlyInt_Stairs_Helix_Open_6m', -17.1, 28)
    # furnishings: a banquet room upstairs east, a bedchamber/lounge upstairs west, statues below
    P('OlyInt_Table_Banquet_6m', 18.1, 22.0, 6, 90)
    P('OlyInt_Lampstand_Gold', 15.0, 27.5, 6)
    P('OlyInt_Lampstand_Gold', 21.4, 16.5, 6)
    P('OlyInt_Kline_Gold', -18.4, 6.0, 6, 90)
    P('OlyInt_Kline_Gold', -18.4, 14.0, 6, 90)
    P('OlyInt_Lampstand_Gold', -15.0, 10.0, 6)
    P('OlyInt_Pedestal_Colossal_3m', 18.1, 22.0)
    P('OlyInt_Kline_Gold', -18.4, 21.0, 0, 90)
    P('OlyInt_Lampstand_Gold', 15.4, 27.0)


if __name__ == '__main__':
    outdir = sys.argv[1]
    shots = sys.argv[2:] or ['complete', 'cutaway', 'inside']
    os.makedirs(outdir, exist_ok=True)
    L = Layout('Olympus castle model (white marble citadel + palace with interior)')
    castle(L)
    L.write(os.path.join(outdir, 'olympus_citadel_layout.json'))
    objs = build_scene(L, int(os.environ.get('SAMPLES', 48)))
    CUT = ('cut_front', 'cut_palace', 'cut_roof', 'cut_ceiling')
    cams = {'complete': ((-78, -92, 58), (2, 30, 4), 40, ()),
            'cutaway': ((-30, -52, 58), (0, 30, 2), 34, CUT),
            'inside': ((-26, -6, 30), (4, 34, 4), 30, CUT)}
    for s in shots:
        loc, tgt, lens, hide = cams[s]
        shoot(os.path.join(outdir, 'olympus_citadel_%s.jpg' % s), (loc, tgt, lens), hide, objs)
