"""Carved relief for the castle kit: a height map (scrollwork, plait, linenfold) pushed out of a face as a dense grid. Method from the Uron/orc kits."""
from lib import *
from hmap import plait, scroll_panel, HMap


def relief(P, hm, origin, ex, ey, n, w, h, mat='timber', res=0.012, scale=0.012):
    """Lay a carved panel w x h metres: grid from `origin` along ex (width) and ey (height), pushed along n by the height map (cm * scale)."""
    origin, ex, ey, n = Vector(origin), Vector(ex).normalized(), Vector(ey).normalized(), Vector(n).normalized()
    nx, ny = max(1, int(w / res)), max(1, int(h / res))
    rows = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            d = hm.sample(w * 100 * i / nx, h * 100 * j / ny) * scale
            row.append(origin + ex * (w * i / nx) + ey * (h * j / ny) + n * (0.004 + d))
        rows.append(row)
    for j in range(ny):
        for i in range(nx):
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            dep = (rows[j][i] - origin).dot(n) / 0.03
            k = 0.6 + 0.4 * max(0.0, min(1.0, dep))
            P.shade = (k, k, k)
            nrm = (q[1] - q[0]).cross(q[3] - q[0])
            P.quad(q if nrm.dot(n) > 0 else q[::-1], mat)


def carve_face(P, kind, center, up, across, n, length, width, seed=1, strands=3, mat='timber'):
    """Carve one panel centred at `center` on a face with outward normal n; `up` runs along the panel's length, `across` along its width."""
    hm = plait(length * 100, width * 100, strands=strands, seed=seed) if kind == 'plait' else scroll_panel(length * 100, width * 100, seed=seed)
    up, across = Vector(up).normalized(), Vector(across).normalized()
    origin = Vector(center) - up * (length / 2) - across * (width / 2)
    # hm x runs along the panel's length, hm y across it
    relief(P, hm, origin, up, across, n, length, width, mat)


