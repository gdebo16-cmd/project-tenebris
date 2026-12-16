"""Orc HILL TOWN laid out from a REAL plan: the old town of Gjirokaster (Albania), a stone town stacked up a steep hillside under
its fortress, with winding lanes. Footprints come from OpenStreetMap tiles (zoom 18, ref/gjirokaster_osm_z18.png, crop BOX; map data
(c) OpenStreetMap contributors, ODbL) and the slope from AWS Terrarium elevation tiles (zoom 15, ref/dem15_*.png; ~3.7 m/px, resampled to a 2 m grid).
Every real building footprint gets one tribal-kit house (fitted rectangle, front turned toward the nearest lane), set on a terrace:
the terrain is levelled under it and a stone retaining pad is built down to the slope.
    python hill_plan.py hill_layout.json ground.png terrain.npy"""
import sys, json, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

HERE = __file__.rsplit('/', 1)[0]
REF = HERE + '/ref/gjirokaster_osm_z18.png'
LAT = 40.0758
S = 156543.03392 * math.cos(math.radians(LAT)) / 2 ** 18                 # metres per pixel
BOX = (480, 360, 1200, 1080)
TILE0 = (145733, 99168)                                                 # z18 tile index of the stitched image's corner
CELL = 2.0                                                               # terrain grid, metres

im = Image.open(REF).convert('RGB')
a = np.asarray(im).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
near = lambda c, t=7: (abs(r - c[0]) <= t) & (abs(g - c[1]) <= t) & (abs(b - c[2]) <= t)
bld_raw = near((217, 208, 201)) | near((194, 181, 170), 8)             # building fill + outline
road = (np.minimum(np.minimum(r, g), b) >= 238) | near((221, 221, 232), 5) | ((r > 235) & (g > 235) & (b < 215)) | near((247, 250, 191), 8)
green = (g > r + 12) & (g > b + 20)
x0, y0, x1, y1 = BOX
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
W = lambda px, py: ((px - cx) * S, -(py - cy) * S)
inbox = np.zeros(r.shape, bool); inbox[y0:y1, x0:x1] = True

bld = ndi.binary_closing(bld_raw, iterations=2)
bld = ndi.binary_fill_holes(bld) & ~road
bld = ndi.binary_opening(bld, iterations=1) & inbox
lab, n = ndi.label(bld)
open_ = road
dist = ndi.distance_transform_edt(~open_) * S                           # metres to the nearest lane
gy_, gx_ = np.gradient(ndi.gaussian_filter(dist, 2.0))

# ---- terrain ----
tiles = [np.asarray(Image.open(HERE + '/ref/dem15_%d_12396.png' % x).convert('RGB')).astype(float) for x in (18216, 18217)]
t = np.concatenate(tiles, 1)
dem = t[..., 0] * 256 + t[..., 1] + t[..., 2] / 256 - 32768
# pixel (z18 image px) -> dem px: z15 tile units = (tile0 + px/256)/8 - base
dx = lambda px: ((TILE0[0] + px / 256.0) / 8 - 18216) * 256
dy = lambda py: ((TILE0[1] + py / 256.0) / 8 - 12396) * 256
ext = ((x1 - x0) * S, (y1 - y0) * S)
nx, ny = int(ext[0] / CELL) + 1, int(ext[1] / CELL) + 1
gxm = (np.arange(nx) * CELL) - ext[0] / 2                               # world x of grid columns
gym = (np.arange(ny) * CELL) - ext[1] / 2
PX = cx + gxm / S; PY = cy - gym / S
mx, my = np.meshgrid(dx(PX), dy(PY))
H = ndi.map_coordinates(ndi.gaussian_filter(dem, 1.0), [my, mx], order=3, mode='nearest')
H = ndi.gaussian_filter(H, 1.5)
H -= H.min()                                                            # lowest point of the crop = 0

def hat(wx, wy):                                                        # terrain height at a world point (bilinear)
    return ndi.map_coordinates(Hc, [[(wy + ext[1] / 2) / CELL], [(wx + ext[0] / 2) / CELL]], order=1, mode='nearest')[0][0] if False else \
        float(ndi.map_coordinates(Hc, [np.array([(wy + ext[1] / 2) / CELL]), np.array([(wx + ext[0] / 2) / CELL])], order=1, mode='nearest')[0])

Hc = H.copy()

KINDS = {
    'SM_OrcT_House_Small': (9.2, 12.4, (-8.84, 6.44)),
    'SM_OrcT_House_Tall': (9.2, 12.2, (-8.59, 6.44)),
    'SM_OrcT_Longhouse': (9.2, 22.0, (-12.84, 10.44)),
}
rnd = random.Random(11)
lay, pads = [], []
comps = ndi.find_objects(lab)
rows = []
for i, sl in enumerate(comps, 1):
    ys, xs = np.nonzero(lab[sl] == i)
    area = len(xs) * S * S
    if area < 40: continue
    ys = ys + sl[0].start; xs = xs + sl[1].start
    px, py = xs.mean(), ys.mean()
    c = np.cov(np.stack([xs - px, -(ys - py)]))
    w, v = np.linalg.eigh(c)
    ax = v[:, 1]                                                         # long axis (x, y world-ish, y up)
    ang = math.atan2(ax[1], ax[0])
    # extents along the axes (m)
    u = (xs - px) * math.cos(ang) + (-(ys - py)) * math.sin(ang)
    vv = -(xs - px) * math.sin(ang) + (-(ys - py)) * math.cos(ang)
    L = (u.max() - u.min() + 1) * S; Wd = (vv.max() - vv.min() + 1) * S
    # centre of the extents
    cu, cv = (u.max() + u.min()) / 2, (vv.max() + vv.min()) / 2
    pxc = px + (cu * math.cos(ang) - cv * math.sin(ang)); pyc = py - (cu * math.sin(ang) + cv * math.cos(ang))
    rows.append((area, pxc, pyc, ang, L, Wd, i))

big_ids = {rw[6]: rw[3] for rw in rows if rw[0] > 300}
small = [rw for rw in rows if rw[0] <= 300]
occ = Image.new('L', im.size, 0)


def rect_pts(cxp, cyp, th, hx, ya, yb, m=0.0):
    out = []
    for (u, v) in ((-hx - m, ya - m), (hx + m, ya - m), (hx + m, yb + m), (-hx - m, yb + m)):
        wx = u * math.cos(th) - v * math.sin(th); wy = u * math.sin(th) + v * math.cos(th)
        out.append((cxp + wx / S, cyp - wy / S))
    return out


for area, pxc, pyc, ang, L, Wd, _i in small:
    # front direction: toward the nearest lane, snapped to the footprint's axes
    ix, iy = int(round(pxc)), int(round(pyc))
    gxx, gyy = gx_[iy, ix], gy_[iy, ix]
    fx, fy = -gxx, gyy                                                   # world (x east, y north) toward the lane
    if math.hypot(fx, fy) < 1e-6: fx, fy = math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)
    best = None
    for k in range(4):
        aa = ang + k * math.pi / 2
        d = math.cos(aa) * fx + math.sin(aa) * fy
        if best is None or d > best[0]: best = (d, aa)
    fa = best[1]
    along_front = (k := round(((fa - ang) / (math.pi / 2)) % 4)) % 2 == 0   # front normal is the long axis -> house depth is the long side
    depth, front = (L, Wd) if along_front else (Wd, L)                   # depth = along the front direction, front = across
    th = math.degrees(math.atan2(math.cos(fa), -math.sin(fa)))           # local -y turned by th = (sin th, -cos th) = (cos fa, sin fa)
    if area > 330 and max(front, depth) > 20: kind = 'SM_OrcT_Longhouse'
    else: kind = rnd.choice(['SM_OrcT_House_Small', 'SM_OrcT_House_Small', 'SM_OrcT_House_Tall'])
    kw, kd, _ = KINDS[kind]
    sc = max(0.5, min(1.3, min(front / kw, depth / kd) * 1.05))
    wx, wy = W(pxc, pyc)
    lay.append({'piece': kind, 'x': round(wx, 2), 'y': round(wy, 2), 'z': 0.0, 'rot': round(th / 2.5) * 2.5, 'scale': round(sc, 3),
                'note': 'house', 'area_m2': round(area), 'lot': [round(front, 1), round(depth, 1)]})
    ImageDraw.Draw(occ).polygon(rect_pts(pxc, pyc, math.radians(round(th / 2.5) * 2.5), 4.87 * sc, KINDS[kind][2][0] * sc, KINDS[kind][2][1] * sc, 0.4), fill=255)

# big merged blocks (terraced rows): pack houses greedily along the lane side of the block, fronts turned to the lane
CORE = {'SM_OrcT_House_Small': (4.6, -6.0, 6.4), 'SM_OrcT_House_Tall': (4.6, -6.0, 6.4), 'SM_OrcT_Longhouse': (4.6, -6.0, 10.2)}
bigmask = np.isin(lab, list(big_ids))
occa = np.asarray(occ) > 0
cands = []
for py in range(y0, y1, 2):
    for px in range(x0, x1, 2):
        if bigmask[py, px]:
            d = dist[py, px]
            if d < 45: cands.append((abs(d - 7) if d < 12 else d, px, py))
cands.sort()
for _, px, py in cands:
    if np.asarray(occ)[py, px]: continue
    gxx, gyy = gx_[py, px], gy_[py, px]
    n_ = math.hypot(gxx, gyy)
    if n_ < 1e-4: continue
    fa0 = math.atan2(gyy, -gxx)
    base = big_ids[lab[py, px]]
    fa = min((base + k * math.pi / 2 for k in range(4)), key=lambda q: abs(math.atan2(math.sin(q - fa0), math.cos(q - fa0))))
    th = math.degrees(math.atan2(math.cos(fa), -math.sin(fa)))
    t_ = math.radians(th)
    kinds = rnd.sample(list(CORE), 3)
    done = False
    for sc in (1.0, 0.85, 0.72):
        for kind in kinds:
            hx, ya, yb = (v * sc for v in CORE[kind])
            R = 40                                                         # local window (px) around the candidate
            ox, oy = px - R, py - R
            sh = lambda pts, m=0: [(u - ox, v - oy) for u, v in pts]
            m = Image.new('L', (2 * R, 2 * R), 0); ImageDraw.Draw(m).polygon(sh(rect_pts(px, py, t_, hx, ya, yb)), fill=1)
            mm = np.asarray(m).astype(bool)
            win = (slice(oy, oy + 2 * R), slice(ox, ox + 2 * R))
            if mm.sum() == 0 or (bld[win] & mm).sum() < 0.8 * mm.sum(): continue
            m2 = Image.new('L', (2 * R, 2 * R), 0); ImageDraw.Draw(m2).polygon(sh(rect_pts(px, py, t_, hx, ya, yb, 0.4)), fill=1)
            if (np.asarray(occ)[win] > 0)[np.asarray(m2).astype(bool)].any(): continue
            ImageDraw.Draw(occ).polygon(rect_pts(px, py, t_, hx, ya, yb, 0.4), fill=255)
            wx, wy = W(px, py)
            lay.append({'piece': kind, 'x': round(wx, 2), 'y': round(wy, 2), 'z': 0.0, 'rot': round(th / 2.5) * 2.5, 'scale': sc, 'note': 'house', 'area_m2': 0, 'lot': [round(9.2 * sc, 1), round(12.4 * sc, 1)]})
            done = True; break
        if done: break


# ---- variety: house types and roof forms (castle-kit stone bodies + roofs.py roofs, tribal timber houses) ----
CR = 'SM_OrcC_Roof_'
ROOF = {'gable': (CR + 'Gable_10x13', 10.8, 13.0), 'shed': (CR + 'Shed_10x8', 10.0, 8.6), 'terrace': (CR + 'Terrace_10x10', 10.0, 10.0),
        'cone': (CR + 'Cone_8', 10.0, 10.0), 'stepped': (CR + 'Stepped_10x10', 10.8, 10.8), 'cross': (CR + 'Cross_12x12', 10.0, 12.4)}
TOWER_W = 6.86
vr = random.Random(23)
counts = {}
for e in lay:
    if e.get('note') != 'house': continue
    kw_, kd_, (ya_, yb_) = KINDS[e['piece']]
    sc_ = e['scale']; lot = e.get('lot', [9.2 * sc_, 12.4 * sc_])
    r_ = vr.random()
    if r_ < 0.45 or min(lot) < 6.5:
        kindv = 'timber'
    elif r_ < 0.57 and e['piece'] != 'SM_OrcT_Longhouse' and lot[0] >= 8:
        kindv = 'kula'
    else:
        kindv = vr.choice(['gable', 'shed', 'terrace', 'cone', 'stepped', 'cross', 'gable', 'terrace'])
    counts[kindv] = counts.get(kindv, 0) + 1
    e['kind'] = kindv
    parts = []
    if kindv == 'timber':                                                 # same house, stretched, mirrored, taller or squatter
        sx_, sy_, sz_ = sc_ * vr.uniform(0.88, 1.12), sc_ * vr.uniform(0.9, 1.1), sc_ * vr.uniform(0.85, 1.25)
        mir = -1 if vr.random() < 0.35 else 1
        e['fp'] = [4.87 * sx_, ya_ * sy_, yb_ * sy_]
        parts.append({'piece': e['piece'], 'lx': 0, 'ly': 0, 'lz': 0, 'scale': [round(mir * sx_, 3), round(sy_, 3), round(sz_, 3)]})
        hx_, yf_ = e['fp'][0], e['fp'][1]
    elif kindv == 'kula':                                                 # Gjirokaster tower house: stone ground storey, timber house jutting above
        bw, bd = min(lot[0], 10.0) * 0.86, min(lot[1], 13.0) * 0.72
        hs = max(0.6, min(1.0, (bw + 2.2) / 9.74, sc_ * 1.05))
        sz_ = vr.uniform(0.9, 1.15)
        parts.append({'piece': 'SM_OrcC_Tower_Base_Door', 'lx': 0, 'ly': 0, 'lz': 0, 'scale': [round(bw / TOWER_W, 3), round(bd / TOWER_W, 3), round(sz_, 3)]})
        parts.append({'piece': e['piece'], 'lx': 0, 'ly': round(1.2 * hs - 0.4, 2), 'lz': round(6.0 * sz_, 2), 'scale': [round(hs, 3)] * 3})
        e['fp'] = [bw / 2 + 0.3, -bd / 2, bd / 2]
        hx_, yf_ = bw / 2, -bd / 2
    else:
        rname, rW, rD = ROOF[kindv]
        bw, bd = min(lot[0], 10.5) * 0.9, min(lot[1], 13.0) * 0.88
        if kindv in ('cone', 'stepped', 'cross'): bw = bd = min(bw, bd, 8.6 if kindv != 'cross' else 9.2)
        floors = 2 if kindv in ('gable', 'cross', 'stepped') and vr.random() < 0.7 else 1
        sz_ = vr.uniform(0.82, 0.98)
        z = 0.0
        for fl in range(floors):
            parts.append({'piece': 'SM_OrcC_Tower_Base_Door' if fl == 0 else 'SM_OrcC_Tower_Mid', 'lx': 0, 'ly': 0, 'lz': round(z, 2),
                          'scale': [round(bw / TOWER_W, 3), round(bd / TOWER_W, 3), round(sz_, 3)]})
            z += 6.0 * sz_
        rs = min((bw + 1.0) / rW, (bd + 1.0) / rD) if kindv in ('cone', 'stepped', 'cross') else None
        rsx, rsy = ((rs, rs) if rs else ((bw + 1.0) / rW, (bd + 1.0) / rD))
        parts.append({'piece': rname, 'lx': 0, 'ly': 0, 'lz': round(z, 2), 'scale': [round(rsx, 3), round(rsy, 3), round(min(rsx, rsy) * vr.uniform(0.9, 1.1), 3)]})
        e['fp'] = [bw / 2 + 0.3, -bd / 2, bd / 2]
        hx_, yf_ = bw / 2, -bd / 2
    for sgn, pc in ((1, 'SM_OrcT_Lantern_Post'), (-1, vr.choice(['SM_OrcT_Banner_Pole', 'SM_OrcT_Totem_Post', 'SM_OrcT_Banner_Pole']))):
        if vr.random() < 0.55:
            parts.append({'piece': pc, 'lx': round(sgn * (hx_ + 0.9), 2), 'ly': round(yf_ - 0.5, 2), 'lz': 0, 'scale': 1.0, 'prop': True})
    e['parts'] = parts
print('house kinds', counts)

# ---- terraces: level the terrain under each house, then compute floors ----
XX, YY = np.meshgrid(gxm, gym)
order = sorted(range(len(lay)), key=lambda i: -hat(lay[i]['x'], lay[i]['y']))   # uphill first so a lower terrace never buries a higher one
for i in order:
    e = lay[i]
    if 'fp' not in e: continue
    t_ = math.radians(e['rot']); ct, st = math.cos(t_), math.sin(t_)
    dxs, dys = XX - e['x'], YY - e['y']
    lu = dxs * ct + dys * st                                              # local x
    lv = -dxs * st + dys * ct                                             # local y (front = -y)
    hx, y0m, y1m = e['fp']
    inside = (abs(lu) <= hx + 0.3) & (lv >= y0m - 0.3) & (lv <= y1m + 0.3)
    dd = np.maximum(np.maximum(abs(lu) - hx, np.maximum(y0m - lv, lv - y1m)), 0)
    if not inside.any(): continue
    floor = float(np.median(Hc[inside]))
    floor = round(floor / 0.25) * 0.25
    w = np.clip(1 - dd / 3.5, 0, 1); w = w * w * (3 - 2 * w)
    Hc = Hc * (1 - w) + floor * w
    e['z'] = floor
    # retaining pad: from the lowest ground around the footprint up to the floor
    ring = (dd < 2.0)
    low = float(np.percentile(H[ring | inside], 5))
    e['pad'] = {'z0': round(min(low, floor - 0.3) - 0.3, 2), 'z1': floor + 0.02, 'hx': round(e['fp'][0] + 0.45, 2), 'y0': round(e['fp'][1] - 0.45, 2), 'y1': round(e['fp'][2] + 0.45, 2)}
Hc = ndi.gaussian_filter(Hc, 0.4)
# houses stand on the final level; keep the floors that were levelled

# ---- extras: watch towers on the high ground, market in the widest open place ----
free = (dist > 0) & ~bld
open_big = ndi.distance_transform_edt(~bld & inbox) * S                  # distance to a building: widest open place
sub = open_big.copy(); sub[~inbox] = 0; sub[green] *= 0.3
mpy, mpx = np.unravel_index(np.argmax(ndi.gaussian_filter(sub, 4)), sub.shape)
mxw, myw = W(mpx, mpy); mz = hat(mxw, myw)
lay.append({'piece': 'SM_OrcT_Well', 'x': round(mxw, 2), 'y': round(myw, 2), 'z': round(mz, 2), 'rot': 0, 'note': 'open place well'})
for i in range(6):
    ang = i * math.pi / 3 + 0.4
    px_, py_ = mxw + 9 * math.cos(ang), myw + 9 * math.sin(ang)
    ix, iy = int(cx + px_ / S), int(cy - py_ / S)
    if 0 <= iy < a.shape[0] and not bld[iy, ix]:
        lay.append({'piece': 'SM_OrcT_Market_Stall' if i % 2 == 0 else 'SM_OrcT_Market_Table', 'x': round(px_, 2), 'y': round(py_, 2), 'z': round(hat(px_, py_), 2),
                    'rot': round(math.degrees(ang) + 270), 'note': 'market'})
for i, (dx_, dy_) in enumerate(((-5, 5), (5, 5), (-5, -5), (5, -5))):
    lay.append({'piece': 'SM_OrcT_Lantern_Post' if i < 2 else 'SM_OrcT_Totem_Post', 'x': round(mxw + dx_, 2), 'y': round(myw + dy_, 2),
                'z': round(hat(mxw + dx_, myw + dy_), 2), 'rot': 0, 'note': 'market'})
# watch towers: highest open points, at least 70 m apart
cand = []
for iy in range(0, ny, 3):
    for ix in range(0, nx, 3):
        wx_, wy_ = gxm[ix], gym[iy]
        px_, py_ = int(cx + wx_ / S), int(cy - wy_ / S)
        if 0 <= py_ < a.shape[0] and 0 <= px_ < a.shape[1] and not bld[py_, px_] and open_big[py_, px_] > 7:
            cand.append((Hc[iy, ix], wx_, wy_))
cand.sort(reverse=True)
towers = []
for h_, wx_, wy_ in cand:
    if all(math.hypot(wx_ - t_[0], wy_ - t_[1]) > 80 for t_ in towers):
        towers.append((wx_, wy_)); lay.append({'piece': 'SM_OrcT_Watch_Tower', 'x': round(wx_, 2), 'y': round(wy_, 2), 'z': round(h_, 2), 'rot': 0, 'note': 'high ground'})
    if len(towers) == 3: break

if __name__ == '__main__':
    out, gpng, tnpy = sys.argv[1:4]
    np.save(tnpy, Hc.astype('float32'))
    lay_h = [e for e in lay if 'fp' in e]
    flat = []
    for e in lay:
        if 'parts' not in e: flat.append(e); continue
        ct, st = math.cos(math.radians(e['rot'])), math.sin(math.radians(e['rot']))
        for k, p in enumerate(e['parts']):
            q = {'piece': p['piece'], 'x': round(e['x'] + p['lx'] * ct - p['ly'] * st, 2), 'y': round(e['y'] + p['lx'] * st + p['ly'] * ct, 2),
                 'z': round(e['z'] + p['lz'], 2), 'rot': e['rot'], 'scale': p['scale'], 'note': 'house' if not p.get('prop') else 'house prop', 'kind': e['kind']}
            if k == 0 and 'pad' in e: q['pad'] = e['pad']
            flat.append(q)
    lay = flat
    for e in lay:
        e['unreal'] = {'x_cm': round(e['x'] * 100, 1), 'y_cm': round(-e['y'] * 100, 1), 'z_cm': round(e['z'] * 100, 1), 'yaw': -e['rot']}
    json.dump({'units': 'metres, Blender axes (x east, y north, z up, rot CCW degrees); origin = crop centre; z = floor height on the terrain grid',
               'reference': 'OpenStreetMap Gjirokaster old town, zoom 18 tiles (%.4f m/px); elevation AWS Terrarium zoom 15, relief %.0f m' % (S, Hc.max()),
               'extent_m': [round(ext[0], 1), round(ext[1], 1)], 'terrain': {'file': tnpy.rsplit('/', 1)[-1], 'cell_m': CELL, 'shape': [ny, nx],
               'origin_m': [round(-ext[0] / 2, 1), round(-ext[1] / 2, 1)], 'note': 'float32 rows = y (south to north), cols = x (west to east), metres'},
               'pieces': lay}, open(out, 'w'), indent=1)
    # ground texture: lanes cobble, steep ground rock, flat earth, park grass (2x)
    sub = (slice(y0, y1), slice(x0, x1))
    gr = ndi.binary_opening(green, iterations=2)[sub]
    st = ndi.binary_dilation(road[sub], iterations=1) & ~bld[sub]
    bd = ndi.binary_dilation(bld[sub], iterations=2)
    Hh, Ww = st.shape
    rng = np.random.default_rng(5)
    base = np.zeros((Hh, Ww, 3), float)
    base[:] = (0.13, 0.095, 0.06)                                          # trodden earth / terraces between houses
    base[bd] = (0.2, 0.19, 0.17)                                           # stone pads under houses
    base[st] = (0.40, 0.375, 0.34)
    base[gr] = (0.13, 0.19, 0.065)
    big = np.kron(base, np.ones((2, 2, 1)))
    nz = ndi.gaussian_filter(rng.normal(0, 1, big.shape[:2]), 1.2) * 2.4 + ndi.gaussian_filter(rng.normal(0, 1, big.shape[:2]), 6) * 8
    big = np.clip(big * (1 + 0.28 * nz[..., None]), 0, 1)
    Image.fromarray((big * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(0.6)).save(gpng)
    dbg = im.crop(BOX).convert('RGB'); dd = ImageDraw.Draw(dbg)
    for e in lay_h:
        if 'fp' not in e: continue
        t_ = math.radians(e['rot'])
        px_ = cx + e['x'] / S; py_ = cy - e['y'] / S
        pts = []
        fx_, fa_, fb_ = e['fp']
        for (u, v) in ((-fx_, fa_), (fx_, fa_), (fx_, fb_), (-fx_, fb_)):
            wx_ = u * math.cos(t_) - v * math.sin(t_); wy_ = u * math.sin(t_) + v * math.cos(t_)
            pts.append((px_ + wx_ / S - x0, py_ - wy_ / S - y0))
        dd.polygon(pts, outline=(200, 0, 0))
        dd.line([(px_ - x0, py_ - y0), (px_ + math.sin(t_) * 6 / S - x0, py_ + math.cos(t_) * 6 / S - y0)], fill=(0, 0, 255))
    dbg.resize((dbg.width * 2, dbg.height * 2)).save(HERE + '/ref/hill_plan_check.png')
    from collections import Counter
    print(len(lay), 'placements', dict(Counter(e['piece'] for e in lay)), 'relief', round(Hc.max(), 1), 'extent', ext)
