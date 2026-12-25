"""Height pictures the armor materials read: chain mail, tooled leaves, scales.   python3 gsrc/tiles.py
Everything here is computed by us. Each tile repeats without a seam.  *_h = height (16 bit), *_m = masks (R ring or line, G random per ring, B hollows)."""
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tiles')


def save(name, h, *m):
    h = (h - h.min()) / max(np.ptp(h), 1e-9); Image.fromarray((h * 65535).astype(np.uint16)).save(f'{OUT}/{name}_h.png')
    if m: Image.fromarray((np.clip(np.stack(m, -1), 0, 1) * 255).astype(np.uint8)).save(f'{OUT}/{name}_m.png')


def mail(n=1024, cols=4, rows=8, wire=0.215, lean=27, px=1.98, py=0.93):
    """European four in one: every ring passes through its four neighbours; rows lean in turn to one side and the other.
    Ring radius 1; the tile holds cols x rows rings."""
    W, H = cols * px, rows * py; nx, ny = n, int(round(n * H / W)); Z = np.full((ny, nx), -9.0); I = np.zeros((ny, nx)); rng = np.random.default_rng(4)
    a = np.linspace(0, 2 * np.pi, 2400, endpoint=False); b = np.linspace(-0.62 * np.pi, 0.62 * np.pi, 150); A, Bt = np.meshgrid(a, b)
    for r in range(rows):
        s = 1 if r % 2 else -1
        for c in range(cols):
            k = rng.random(); t = np.radians(lean + rng.normal(0, 1.6)) * s; rv = rng.uniform(0, 2 * np.pi); wr = wire * (1 + 0.38 * np.exp(-(((A - rv + np.pi) % (2 * np.pi) - np.pi) / 0.20) ** 2))     # the riveted lap
            flat = 0.86          # hammered slightly flat
            # circle leaning about the x axis, slightly bowed so that it clears its neighbours
            x = (1 + wr * np.sin(Bt)) * np.cos(A); y0 = (1 + wr * np.sin(Bt)) * np.sin(A); z0 = wr * np.cos(Bt) * flat
            y = y0 * np.cos(t) - z0 * np.sin(t); z = y0 * np.sin(t) + z0 * np.cos(t)
            X = (x + c * px + (r % 2) * px / 2 + rng.normal(0, 0.02)) / W * nx; Y = (y + r * py + rng.normal(0, 0.02)) / H * ny
            for ox in (-0.0, 0.5):
                i = np.floor(Y + ox).astype(int) % ny; j = np.floor(X + ox).astype(int) % nx
                o = np.argsort(z.ravel()); ii, jj, zz = i.ravel()[o], j.ravel()[o], z.ravel()[o]; T = np.full((ny, nx), -9.0); T[ii, jj] = zz; m = T > Z; Z[m] = T[m]; I[m] = k
    on = Z > -8; Z[~on] = -0.95; hole = gaussian_filter(np.where(on, Z, -0.95), 10, mode='wrap'); cav = np.clip((hole - Z) * 1.1 + 0.15, 0, 1)
    save('mail', Z, on.astype(float), I, cav); return Z, on, W, H


if __name__ == '__main__':
    Z, on, W, H = mail(); print(Z.shape, on.mean(), W, H)
    gy, gx = np.gradient(gaussian_filter(Z, 1, mode='wrap') * 60); n = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); l = np.clip((gx * -.4 + gy * -.6 + .7) * n, 0, 1) ** 1.5 * (0.15 + 0.85 * on); Image.fromarray((np.tile(l, (2, 2)) * 255).astype(np.uint8)).resize((1000, int(1000 * H / W))).save('/tmp/mail.png')


def tooled(n=1536, seed=11):
    """Leaf and thorn scroll, cut and bevelled into leather: 120 mm wide, 180 mm high, repeats both ways (mirrored pair of stems)."""
    from PIL import ImageDraw
    W, H = n, n * 3 // 2; s = n / 120.0; stem = Image.new('L', (W, H), 0); leaf = Image.new('L', (W, H), 0); vein = Image.new('L', (W, H), 0)
    ds, dl, dv = ImageDraw.Draw(stem), ImageDraw.Draw(leaf), ImageDraw.Draw(vein); y = np.linspace(0, 180, 600)
    def pt(d, P, w):          # a tapering line, drawn on every repeat
        for ox in (-120, 0, 120):
            for oy in (-180, 0, 180):
                for (x, y_), r in zip(P, w): d.ellipse([(x + ox - r) * s, (y_ + oy - r) * s, (x + ox + r) * s, (y_ + oy + r) * s], fill=255)
    def blade(x, y_, ang, L, wd, bend=0.5):
        t = np.linspace(0, 1, 40); a = ang + bend * t; cx = x + np.cumsum(np.cos(a)) * L / 40; cy = y_ + np.cumsum(np.sin(a)) * L / 40; w = wd * np.sin(np.pi * t ** 0.75) ** 0.9 * (1 + 0.16 * np.sin(t * 22)); nx, ny = -np.sin(a), np.cos(a)
        for ox in (-120, 0, 120):
            for oy in (-180, 0, 180):
                q = np.r_[np.c_[cx + nx * w, cy + ny * w], np.c_[cx - nx * w, cy - ny * w][::-1]] + (ox, oy); dl.polygon([tuple(v * s) for v in q], fill=255)
        pt(dv, np.c_[cx, cy][3:-6], np.linspace(0.42, 0.16, 31))
        for k in (9, 15, 21, 27):
            for sg in (-1, 1):
                r = np.linspace(0, 1, 12)[:, None] * w[k] * 0.8; pt(dv, np.array([cx[k], cy[k]]) + r * (np.array([nx[k], ny[k]]) * sg + 0.8 * np.array([np.cos(a[k]), np.sin(a[k])])), np.linspace(0.28, 0.12, 12))
    for x0, m in ((30, 1), (90, -1)):
        x = x0 + m * 15 * np.sin(y / 180 * 4 * np.pi); pt(ds, np.c_[x, y], np.full(600, 1.35))
        for j in range(4):
            yy = 22.5 + 45 * j; sg = m * (1 if j % 2 == 0 else -1); xx = x0 + sg * 15
            t = np.linspace(0, 1, 160); r = 11.5 * (1 - t) ** 0.8 + 1.2; th = (np.pi if sg > 0 else 0) + sg * (t * 2.6 * np.pi) ; cx, cy = xx - sg * 13, yy + 4          # a curl inside every bend
            pt(ds, np.c_[cx - sg * np.cos(t * 2.6 * np.pi) * -r, cy + np.sin(t * 2.6 * np.pi) * r], np.linspace(1.2, 0.7, 160)); pt(ds, [(cx, cy)], [2.0])
            blade(xx + sg * 0.5, yy - 3, (0.0 if sg > 0 else np.pi) - sg * 0.9, 21, 5.0, sg * 0.9); blade(xx + sg * 0.5, yy + 6, (0.0 if sg > 0 else np.pi) + sg * 0.7, 15, 3.8, -sg * 0.7)
            for q in (yy - 15, yy + 15): blade(x0 + m * 15 * np.sin(q / 180 * 4 * np.pi), q, (0 if sg > 0 else np.pi) + 0.3 * sg, 7, 1.0, 0.2)          # thorns
    for cx, cy in ((60, 84), (60, 174), (0, 39), (0, 129)):          # a palmette fills every open field
        for q, L, w in ((0, 30, 6.2), (0.62, 25, 5.2), (-0.62, 25, 5.2), (1.28, 18, 4.0), (-1.28, 18, 4.0)): blade(cx + 2.5 * np.sin(q), cy - 2.5 * np.cos(q), -np.pi / 2 + q, L, w, 0.35 * np.sign(q))
        pt(ds, np.c_[np.full(30, cx), np.linspace(cy, cy + 13, 30)], np.linspace(1.5, 0.8, 30)); pt(ds, [(cx, cy)], [2.6])
    f = lambda im: np.asarray(im, float) / 255
    st, lf, ve = f(stem), f(leaf), f(vein); on = np.maximum(st, lf); g = lambda a, r: gaussian_filter(a, r * s, mode='wrap')
    body = np.clip(g(on, 0.9) * 1.25, 0, 1); dome = np.minimum(1, g(st, 1.0) * 1.3) * 0.25 + g(lf, 1.8) * 0.35; rng = np.random.default_rng(seed); dots = g((rng.random((H, W)) < 0.0030 / (n / 1536) ** 2).astype(float), 0.26); dots /= dots.max()
    h = body * 0.75 + dome - 0.30 * g(ve, 0.18) - np.clip(dots * 1.6, 0, 1) * 0.30 * (1 - body) - 0.16 * (1 - body) * g(on, 3)
    save('tooled', h, on, ve, np.clip((1 - body) * (0.45 + 0.55 * np.clip(g(on, 2.2) * 2, 0, 1)) + 0.6 * g(ve, 0.2), 0, 1)); return h


if __name__ == '__main__':
    h = tooled(); h = gaussian_filter(h, 1); gy, gx = np.gradient(h * 14); n = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); Image.fromarray((np.clip((gx * -.5 + gy * -.6 + .65) * n, 0, 1) * 255).astype(np.uint8)).resize((800, 1200)).save('/tmp/tool.png')
