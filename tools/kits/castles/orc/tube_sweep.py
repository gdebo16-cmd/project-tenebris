"""Organic replacement for the orc kit's sweep(): a smooth round tube along a Catmull-Rom curve instead of a chain of boxes.
Tusks, horns, crests and stakes made with sweep()/tusk() get a rounded, tapering, slightly twisted body with growth ridges (bone) or
rough grain bumps (timber), a rounded base and a real point. Call install() once, before the pieces are built."""
import math, sys
from mathutils import Vector, noise


def _catmull(pts, per=5):
    P = [Vector(p) for p in pts]
    if len(P) == 2:
        return [P[0].lerp(P[1], i / (per * 2)) for i in range(per * 2 + 1)]
    ext = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(per):
            t = s / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    return out


def sweep(P, pts, w0, w1, mat='bone', up=(0, 0, 1)):
    path = _catmull(pts, per=max(3, 12 // max(1, len(pts) - 1)))
    n = len(path)
    sides = 10 if mat == 'bone' else 8
    seed = Vector((P.r.uniform(0, 50), P.r.uniform(0, 50), P.r.uniform(0, 50)))
    # parallel-transport frames
    tang = [(path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized() for i in range(n)]
    ay = tang[0].cross(Vector(up))
    if ay.length < 1e-4:
        ay = tang[0].cross(Vector((0, 1, 0)))
    ay.normalize()
    rings, length = [], 0.0
    for i in range(n):
        if i:
            length += (path[i] - path[i - 1]).length
        ax = tang[i]
        ay = (ay - ax * ay.dot(ax)).normalized()
        az = ax.cross(ay)
        t = i / (n - 1)
        r = 0.5 * (w0 + (w1 - w0) * t ** 0.85)
        if mat == 'bone':
            r *= 1 + 0.07 * math.sin(length * 11.0 + 1.0) * (1 - 0.6 * t)         # growth rings
            if i == 0:
                r *= 0.8
        if i == n - 1:
            r *= 0.12                                                            # real point
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides + t * 1.4                                # slow twist: spiral ridges
            rr = r * (1 + 0.1 * math.cos(3 * (a - t * 1.4))) if mat == 'bone' else r
            rough = noise.noise(path[i] * 7 + seed + Vector((k, 0, 0)) * 0.35) * (0.1 if mat == 'bone' else 0.14) * r
            ring.append(path[i] + (ay * math.cos(a) + az * math.sin(a)) * (rr + rough) * (1.0 if k % 2 == 0 or mat != 'bone' else 0.96))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            sh = P.r.uniform(0.82, 1.0)
            P.shade = (sh, sh, sh)
            P.quad([rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]], mat)
    P.shade = (0.8, 0.8, 0.8)
    P.quad(rings[0][::-1], mat)
    P.shade = (1, 1, 1)


def install():
    import orc_kit
    orc_kit.sweep = sweep
    for name in ('lib', 'castle_lib'):
        m = sys.modules.get(name)
        if m is not None:
            m.sweep = sweep
