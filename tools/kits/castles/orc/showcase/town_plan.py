"""Orc town laid out from a REAL city plan: the centre of Rothenburg ob der Tauber (Marktplatz, 214 x 198 m) from OpenStreetMap
tiles (zoom 18, ref/rothenburg_osm_z18.png; map data (c) OpenStreetMap contributors, ODbL).
Street / building / green areas are read from the map colours; houses (tribal kit) are packed greedily onto the building area,
front rows first, each turned so its front faces the nearest street. Writes town_layout.json and ground.png.
    python town_plan.py town_layout.json ground.png"""
import sys, json, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

REF = __file__.rsplit('/', 1)[0] + '/ref/rothenburg_osm_z18.png'
LAT = 49.377
S = 156543.03392 * math.cos(math.radians(LAT)) / 2 ** 18              # metres per pixel
BOX = (330, 130, 880, 640)
CHURCH = (190, 200, 410, 300)                                           # St. Jakob: kept open (square) instead of houses
MARKT = (545, 445)                                                      # Marktplatz centre (px in the full image)

im = Image.open(REF).convert('RGB')
a = np.asarray(im).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
street = ((abs(r - g) <= 6) & (abs(g - b) <= 9) & (r >= 218)) | ((b >= r + 8) & (r >= 215) & (g >= 215))
green = (g > r + 12)
open_ = street | green
bld = ~open_
bld = ndi.binary_opening(bld, iterations=3)
bld = ndi.binary_closing(bld, iterations=2)
x0, y0, x1, y1 = BOX
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
bld[:, :x0] = False; bld[:, x1:] = False; bld[:y0] = False; bld[y1:] = False
bld[CHURCH[1]:CHURCH[3], CHURCH[0]:CHURCH[2]] = False
street_c = ndi.binary_opening(open_, iterations=1)
dist = ndi.distance_transform_edt(~open_ | False)                       # distance (px) from each pixel to the nearest open pixel... inverted below
dist = ndi.distance_transform_edt(bld | ~open_)                         # px to nearest open pixel (0 on open)
dist_s = ndi.gaussian_filter(dist, 2.5)
gy, gx = np.gradient(dist_s)

W = lambda px, py: ((px - cx) * S, -(py - cy) * S)

KINDS = {   # name: (core x half, core y0, core y1, weight) in the piece's own frame (front = -y)
    'SM_OrcT_House_Small': (4.6, -6.0, 6.4, 45),
    'SM_OrcT_House_Tall': (4.6, -6.0, 6.4, 30),
    'SM_OrcT_Longhouse': (4.6, -6.0, 10.2, 25),
}
rnd = random.Random(7)
occ = Image.new('L', im.size, 0)
placed = []


def rect_pts(cxp, cyp, th, hx, ya, yb, m=0.0):
    """corners (px) of the rect x in [-hx,hx], y in [ya,yb] (metres, piece frame) turned by th, centred at pixel (cxp, cyp)."""
    out = []
    for (u, v) in ((-hx - m, ya - m), (hx + m, ya - m), (hx + m, yb + m), (-hx - m, yb + m)):
        wx = u * math.cos(th) - v * math.sin(th); wy = u * math.sin(th) + v * math.cos(th)
        out.append((cxp + wx / S, cyp - wy / S))
    return out


def fits(cxp, cyp, th, kind, sc=1.0):
    hx, ya, yb, _ = (v * sc for v in KINDS[kind])
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).polygon(rect_pts(cxp, cyp, th, hx, ya, yb), fill=1)
    mm = np.asarray(m).astype(bool)
    n = mm.sum()
    if n == 0 or (bld & mm).sum() < 0.8 * n: return None
    m2 = Image.new('L', im.size, 0)
    ImageDraw.Draw(m2).polygon(rect_pts(cxp, cyp, th, hx, ya, yb, 0.4), fill=1)
    if (np.asarray(occ) > 0)[np.asarray(m2).astype(bool)].any(): return None
    return m2


cands = []
for py in range(y0, y1, 2):
    for px in range(x0, x1, 2):
        d = dist[py, px] * S
        if bld[py, px] and 3.0 < d < 60.0:
            cands.append((abs(d - 7.0) if d < 12 else d, px, py))
cands.sort()
for _, px, py in cands:
    gxx, gyy = gx[py, px], gy[py, px]
    n = math.hypot(gxx, gyy)
    if n < 1e-4: continue
    fx, fy = -gxx / n, -gyy / n                                          # direction to the street (pixel axes)
    th = math.atan2(fx, fy)                                              # piece front (0,-1) -> (sin th, -cos th) = (fx, -(-fy)) in world; fy flips
    th = round(math.degrees(th) / 5) * 5
    t = math.radians(th)
    order = rnd.sample(list(KINDS), 3) if rnd.random() < 0.5 else sorted(KINDS, key=lambda k: -KINDS[k][3] * rnd.random())
    done = False
    for sc in (0.9, 0.78, 0.66, 0.55):
        for kind in order:
            hx, ya, yb, _ = (v * sc for v in KINDS[kind])
            m2 = fits(px, py, t, kind, sc)
            if m2 is not None:
                ImageDraw.Draw(occ).polygon(rect_pts(px, py, t, hx, ya, yb, 0.4), fill=255)
                wx, wy = W(px, py)
                placed.append({'piece': kind, 'x': round(wx, 2), 'y': round(wy, 2), 'z': 0.0, 'rot': th, 'scale': sc, 'note': 'house'})
                done = True
                break
        if done: break

# market square: well, stalls, tables, totems
mx, my = W(*MARKT)
lay = placed[:]
lay.append({'piece': 'SM_OrcT_Well', 'x': round(mx, 2), 'y': round(my, 2), 'z': 0.0, 'rot': 0, 'note': 'Marktplatz well'})
for i in range(8):
    ang = i * math.pi / 4 + 0.2
    px, py = mx + 11 * math.cos(ang), my + 11 * math.sin(ang)
    ix, iy = int(cx + px / S), int(cy - py / S)
    if 0 <= iy < a.shape[0] and open_[iy, ix] and not occ.getpixel((ix, iy)):
        lay.append({'piece': 'SM_OrcT_Market_Stall' if i % 2 == 0 else 'SM_OrcT_Market_Table', 'x': round(px, 2), 'y': round(py, 2), 'z': 0.0,
                    'rot': round(math.degrees(ang) + 90 + 180), 'note': 'market'})
for i, (dx, dy) in enumerate(((-5, 5), (5, 5), (-5, -5), (5, -5))):
    lay.append({'piece': 'SM_OrcT_Lantern_Post' if i < 2 else 'SM_OrcT_Totem_Post', 'x': round(mx + dx, 2), 'y': round(my + dy, 2), 'z': 0.0, 'rot': 0, 'note': 'market'})

if __name__ == '__main__':
    out, gpng = sys.argv[1], sys.argv[2]
    for e in lay:
        e['unreal'] = {'x_cm': round(e['x'] * 100, 1), 'y_cm': round(-e['y'] * 100, 1), 'z_cm': round(e['z'] * 100, 1), 'yaw': -e['rot']}
    json.dump({'units': 'metres, Blender axes (x east, y north, z up, rot CCW degrees); origin = crop centre',
               'reference': 'OpenStreetMap, Rothenburg ob der Tauber centre, zoom 18 tiles, metres per pixel %.4f' % S,
               'extent_m': [round((x1 - x0) * S, 1), round((y1 - y0) * S, 1)], 'pieces': lay}, open(out, 'w'), indent=1)
    # ground texture: streets cobble, built-up earth, green grass (2x)
    sub = (slice(y0, y1), slice(x0, x1))
    green_c = ndi.binary_opening(green, iterations=2)
    bd_all = ndi.binary_opening(~open_, iterations=3) & ~green_c
    bd_all[CHURCH[1]:CHURCH[3], CHURCH[0]:CHURCH[2]] = False
    st, gr, bd = (~bd_all & ~green_c)[sub], green_c[sub], bd_all[sub]
    H, Wd = st.shape
    rng = np.random.default_rng(3)
    base = np.zeros((H, Wd, 3), float)
    base[:] = (0.085, 0.06, 0.04)                                         # trodden earth between and under houses
    base[st] = (0.42, 0.395, 0.355)
    base[gr] = (0.14, 0.2, 0.07)
    big = np.kron(base, np.ones((2, 2, 1)))
    n = rng.normal(0, 1, big.shape[:2])
    n = ndi.gaussian_filter(n, 1.2) * 2.4 + ndi.gaussian_filter(rng.normal(0, 1, big.shape[:2]), 6) * 8
    big = np.clip(big * (1 + 0.28 * n[..., None]), 0, 1)
    Image.fromarray((big * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(0.6)).save(gpng)
    dbg = im.crop(BOX).convert('RGB'); dd = ImageDraw.Draw(dbg)           # plan check: footprints (red) and fronts (blue) on the map
    for e in placed:
        k = [v * e['scale'] for v in KINDS[e['piece']]]; px = cx + e['x'] / S; py = cy - e['y'] / S; t = math.radians(e['rot'])
        dd.polygon([(u - x0, v - y0) for u, v in rect_pts(px, py, t, k[0], k[1], k[2])], outline=(200, 0, 0))
        dd.line([(px - x0, py - y0), (px + math.sin(t) * 5 / S - x0, py + math.cos(t) * 5 / S - y0)], fill=(0, 0, 255))
    dbg.resize((dbg.width * 2, dbg.height * 2)).save('ref/town_plan_check.png')
    from collections import Counter
    print(len(lay), 'placements;', dict(Counter(e['piece'] for e in lay)), 'extent', (x1 - x0) * S, (y1 - y0) * S)
