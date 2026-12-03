// The Natural ground's hills as real geometry (board-ultra step 1). This is the same maths the ground's vertex shader
// used to run every frame (HEX_GLSL in TableNatural.tsx: hexOfPoint, hexReach, cliffSnap, groundYIn, groundNormalAt),
// run once when the map changes. Real hills mean the path tracer (photo mode) and anything else reading the mesh
// sees the land as it looks; the shader only paints it now.
// It reads the same one-pixel-per-hex bytes the shader reads (buildHexData: A = height x 40, G = water, B = cliff).
import { BufferGeometry, Float32BufferAttribute } from 'three'
import { HEIGHT_STEP } from './hexMath.ts'

export type HexPixels = { data: Uint8Array; offset: number; size: number };

const HSQRT3 = Math.sqrt(3);
// the hex itself, then its six neighbours (the same order as HEX_STEPS in the shader)
const STEPS: [number, number][] = [[0, 0], [1, 0], [1, -1], [0, -1], [-1, 0], [-1, 1], [0, 1]];

const hexCentreX = (q: number) => 1.5 * q;
const hexCentreZ = (q: number, r: number) => HSQRT3 * (r + q * 0.5);

// Which hex a world point is in (cube rounding, as in the shader)
function hexOfPoint(x: number, z: number): [number, number] {
    const q = (2 / 3) * x;
    const r = z / HSQRT3 - x / 3;
    const s = -q - r;
    let rq = Math.floor(q + 0.5), rr = Math.floor(r + 0.5);
    const rs = Math.floor(s + 0.5);
    const dq = Math.abs(rq - q), dr = Math.abs(rr - r), ds = Math.abs(rs - s);
    if (dq > dr && dq > ds) rq = -rr - rs; else if (dr > ds) rr = -rq - rs;
    return [rq, rr];
}

// A hex's four bytes (r = picture, g = water depth, b = ice/cliff, a = height x 40). Off the edge reads the nearest
// edge pixel, like the shader's texture lookup does.
function pixel(px: HexPixels, q: number, r: number): [number, number, number, number] {
    const clamp = (v: number) => Math.min(px.size - 1, Math.max(0, v));
    const i = (clamp(r + px.offset) * px.size + clamp(q + px.offset)) * 4;
    return [px.data[i], px.data[i + 1], px.data[i + 2], px.data[i + 3]];
}

// 1 in a hex's middle, 0 from the next hex's middle on
function hexReach(x: number, z: number, q: number, r: number): number {
    const w = Math.min(1, Math.max(0, 1 - Math.hypot(x - hexCentreX(q), z - hexCentreZ(q, r)) / HSQRT3));
    return w * w;
}

const isWater = (h: number[]) => (h[1] >= 1 ? 1 : 0);
const cliffOf = (h: number[]) => (h[2] % 128 >= 32 ? 1 : 0);
const cliffEdge = (mine: number[], theirs: number[]) =>
    (mine[3] > theirs[3] + 1 && cliffOf(mine) > 0) || (theirs[3] > mine[3] + 1 && cliffOf(theirs) > 0);

// T8: a point near a cliff edge is pulled onto the edge, so the ground ends sharply at the cliff
function cliffSnap(px: HexPixels, x: number, z: number): [number, number] {
    const [cq, cr] = hexOfPoint(x, z);
    const mine = pixel(px, cq, cr);
    const ccx = hexCentreX(cq), ccz = hexCentreZ(cq, cr);
    let bestX = x, bestZ = z, bestS = -0.5;
    for (let i = 1; i < 7; i++) {
        const q = cq + STEPS[i][0], r = cr + STEPS[i][1];
        if (!cliffEdge(mine, pixel(px, q, r))) continue;
        const ncx = hexCentreX(q), ncz = hexCentreZ(q, r);
        const len = Math.hypot(ncx - ccx, ncz - ccz);
        const nx = (ncx - ccx) / len, nz = (ncz - ccz) / len;
        const mx = (ccx + ncx) / 2, mz = (ccz + ncz) / 2;
        const s = (x - mx) * nx + (z - mz) * nz;
        if (s <= bestS) continue;
        bestS = s;
        const ax = -nz, az = nx;
        const along = Math.min(0.5, Math.max(-0.5, (x - mx) * ax + (z - mz) * az));
        bestX = mx + ax * along - nx * 0.002;
        bestZ = mz + az * along - nz * 0.002;
    }
    return [bestX, bestZ];
}

// The ground's height at a point, as seen from hex (cq, cr): a blend of the nearby hexes' heights, never down a cliff
function groundYIn(px: HexPixels, x: number, z: number, cq: number, cr: number, dip: number): number {
    const mine = pixel(px, cq, cr);
    let sum = 0, total = 0;
    for (let i = 0; i < 7; i++) {
        const q = cq + STEPS[i][0], r = cr + STEPS[i][1];
        const w = hexReach(x, z, q, r);
        if (w <= 0) continue;
        const h = pixel(px, q, r);
        if (i > 0 && cliffEdge(mine, h)) continue;
        sum += w * (h[3] / 40 * HEIGHT_STEP - dip * isWater(h));
        total += w;
    }
    return sum / Math.max(total, 1e-4);
}

const groundY = (px: HexPixels, x: number, z: number, dip: number) => {
    const [q, r] = hexOfPoint(x, z);
    return groundYIn(px, x, z, q, r, dip);
};

// The finished surface: the flat sheet's corners moved onto the land (dip: how far it sinks under water; lift: raised
// by this much). Normals come from the slope, measured the same way the shader did.
export function shapeSheet(flat: BufferGeometry, px: HexPixels, dip: number, lift: number): BufferGeometry {
    const from = flat.getAttribute('position');
    const positions = new Float32Array(from.count * 3);
    const normals = new Float32Array(from.count * 3);
    const e = 0.15;
    for (let v = 0; v < from.count; v++) {
        const x0 = from.getX(v), z0 = from.getZ(v);
        const [x, z] = cliffSnap(px, x0, z0);
        const [hq, hr] = hexOfPoint(x0, z0);              // a pulled point keeps the height of the side it came from
        positions[v * 3] = x;
        positions[v * 3 + 1] = groundYIn(px, x, z, hq, hr, dip) + lift;
        positions[v * 3 + 2] = z;
        const l = groundY(px, x - e, z, dip), rr = groundY(px, x + e, z, dip);
        const d = groundY(px, x, z - e, dip), u = groundY(px, x, z + e, dip);
        const nx = l - rr, ny = 2 * e, nz = d - u;
        const n = Math.hypot(nx, ny, nz);
        normals[v * 3] = nx / n; normals[v * 3 + 1] = ny / n; normals[v * 3 + 2] = nz / n;
    }
    const shaped = new BufferGeometry();
    shaped.setIndex(flat.getIndex());
    shaped.setAttribute('position', new Float32BufferAttribute(positions, 3));
    shaped.setAttribute('normal', new Float32BufferAttribute(normals, 3));
    shaped.setAttribute('uv', flat.getAttribute('uv'));
    shaped.computeBoundingBox();
    shaped.computeBoundingSphere();
    return shaped;
}
