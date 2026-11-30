import { type Hex, type BoardOutline, hexKey, distance, boardHexes } from '@tenebris/rules/board';

// Axial (q, r) -> world position, flat-top hexes of radius `size`
export function hexToWorld(hex: Hex, size: number): [number, number, number] {
    const x = 1.5 * size * hex.q;
    const z = Math.sqrt(3) * size * (hex.r + hex.q / 2);
    return [x, 0, z];
}

// World position -> the hex it's in (the reverse of hexToWorld, rounded to the nearest whole hex)
export function worldToHex(x: number, z: number): Hex {
    const q = (2 / 3) * x;
    const r = z / Math.sqrt(3) - x / 3;
    const s = -q - r;
    let rq = Math.round(q), rr = Math.round(r);
    const rs = Math.round(s);
    const dq = Math.abs(rq - q), dr = Math.abs(rr - r), ds = Math.abs(rs - s);
    if (dq > dr && dq > ds) rq = -rr - rs;          // the coordinate that rounded furthest is worked out from the other two
    else if (dr > ds) rr = -rq - rs;
    return { q: rq, r: rr };
}

export const HEIGHT_STEP = 0.35;   // one level of raised ground (looks only: walking ignores height until step 18)
// How far a hex's ground is raised (heights come from the scene's look: { "q,r": 1..3 })
export const liftOf = (heights: Record<string, number> | undefined, hex: Hex) => (heights?.[hexKey(hex)] ?? 0) * HEIGHT_STEP;

export const rimInner = (radius: number) => radius * Math.sqrt(3) + 1.3;    // distance to the corner hexes, plus a little room
export const rimOuter = (radius: number) => rimInner(radius) + 1.3;           // how wide the wood is

// ---- board shapes (B3, spec: docs/specs/board-shapes.md) ----
// Where a board sits in the world, worked out once from its outline.
//   reach: how many rings of hexes hold the whole board. A hexagon board: its radius. Everything that only needs
//          "how big is this board" (lights, weather, dust, the room) uses it as the radius.
//   box:   a rect or square board's straight edges, just outside its outermost hexes: the wooden rim's inside edge.
//          null for a hexagon board, whose rim is six-sided (rimInner).
export type BoardBox = { minX: number; maxX: number; minZ: number; maxZ: number };
export type BoardFrame = { board: BoardOutline; reach: number; box: BoardBox | null };
const RIM_GAP = 0.3;        // a little room between the outermost hexes and the wood
export const RIM_WOOD = 1.3;       // how wide the wood is (the same as a hexagon board's: rimOuter - rimInner)
const HALF_HEX_DEPTH = Math.sqrt(3) / 2;

export function frameOf(board: BoardOutline): BoardFrame {
    if (board.shape === 'hex') return { board, reach: board.radius, box: null };
    let reach = 0;
    const box = { minX: Infinity, maxX: -Infinity, minZ: Infinity, maxZ: -Infinity };
    for (const hex of boardHexes(board)) {
        reach = Math.max(reach, distance({ q: 0, r: 0 }, hex));
        const [x, , z] = hexToWorld(hex, 1);
        box.minX = Math.min(box.minX, x - 1); box.maxX = Math.max(box.maxX, x + 1);                           // a hex is 2 wide...
        box.minZ = Math.min(box.minZ, z - HALF_HEX_DEPTH); box.maxZ = Math.max(box.maxZ, z + HALF_HEX_DEPTH);   // ...and √3 deep
    }
    return { board, reach, box: { minX: box.minX - RIM_GAP, maxX: box.maxX + RIM_GAP, minZ: box.minZ - RIM_GAP, maxZ: box.maxZ + RIM_GAP } };
}

// The flat sheet that holds a board's ground or grid: its middle and its size, with a little room all round.
// (A rect board is not centred on hex 0,0 exactly, so the sheet has to be moved to it.)
export function sheetOf(frame: BoardFrame): { x: number; z: number; width: number; depth: number } {
    const { box, reach } = frame;
    if (!box) return { x: 0, z: 0, width: 2 * (1.5 * reach + 2), depth: 2 * (Math.sqrt(3) * reach + 2) };
    return { x: (box.minX + box.maxX) / 2, z: (box.minZ + box.maxZ) / 2, width: box.maxX - box.minX + 4, depth: box.maxZ - box.minZ + 4 };
}
