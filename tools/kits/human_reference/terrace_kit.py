# One raised paved block (6 x 6 m, 3 m high) for courtyards and streets at different heights.
#   blender -b -P terrace_kit.py -- <export folder> <unused>
import os

_here = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_here, "castle_kit.py")).read().split("BUILDERS = {")[0])


def terrace():
    p, hulls = square(3.0, 3.0)
    y = -3.0
    while y < 2.99:  # flagstones on top
        d = min(rnd.uniform(0.55, 0.85), 3.0 - y)
        if 3.0 - y - d < 0.3:
            d = 3.0 - y
        x = -3.0
        while x < 2.99:
            w = min(rnd.uniform(0.6, 1.1), 3.0 - x)
            if 3.0 - x - w < 0.3:
                w = 3.0 - x
            block(p, "Stone", (x + w / 2, y + d / 2, 2.95), (w - 0.014, d - 0.014, 0.12), bevel=0.03, lump=0.006, res=0.14, chips=0.03)
            x += w
        y += d
    block(p, "Stone", (0, 0, 2.86), (5.6, 5.6, 0.08), res=1, lump=0)
    return p, hulls


build("Castle_Terrace", terrace)
