export type Hex = {
    q: number;
    r: number;
};

export type Round = {
    round: number;
    radius: number;
};



export const HEX_DIRECTIONS: Hex[] = [
    { q: 1, r: 0 },
    { q: 1, r: -1 },
    { q: 0, r: -1 },
    { q: -1, r: 0 },
    { q: -1, r: 1 },
    { q: 0, r: 1 },
];

// The board sizes a DM can pick (rings of hexes around the centre). This is only the list of OPTIONS: each board keeps its
// own radius in its look (look.radius, see radiusOf in scene.ts), and boards made before sizes existed use the old 12.
export const BOARD_SIZES: readonly number[] = [10, 12, 14, 18, 22, 30];
export const DEFAULT_BOARD_RADIUS = 12;
export const MAX_BOARD_RADIUS = BOARD_SIZES[BOARD_SIZES.length - 1];
export const isBoardSize = (n: unknown): n is number => BOARD_SIZES.includes(n as number);

export function neighbors (hex: Hex): Hex[] {
    const add = (a: Hex, b: Hex): Hex => ({ q: a.q + b.q, r: a.r + b.r });
    return HEX_DIRECTIONS.map(dir => add(hex, dir));
}

// ---- The phone remote's pad (step 20 P3): up on the pad is up on the TV ----
// The board's own directions, flat on the table: x to the right, z towards the viewer, as the 3D board lays hexes out
// (hexToWorld in the web's ground/hexMath.ts). Side i is HEX_DIRECTIONS[i].
const sideX = (d: Hex) => 1.5 * d.q;
const sideZ = (d: Hex) => Math.sqrt(3) * (d.r + d.q / 2);

// The hex side that points most nearly along a direction on the board (x, z). The TV passes the way its camera looks.
export function sideAlong(x: number, z: number): number {
    let best = 0, bestDot = -Infinity;
    HEX_DIRECTIONS.forEach((d, i) => {
        const dot = sideX(d) * x + sideZ(d) * z;
        if (dot > bestDot) { best = i; bestDot = dot; }
    });
    return best;
}

// The side that is up when the board is seen from its default spot (the camera south of the board, looking north)
export const UP_SIDE = 2;   // { q: 0, r: -1 }

// The six pad arrows, in the order up, up-right, down-right, down, down-left, up-left (clockwise on the screen), as
// one-hex steps on the board, when side `up` is the one pointing up on the TV. HEX_DIRECTIONS goes round the other way
// (anticlockwise as seen from above), so each arrow clockwise is one side back in that list.
export function padSteps(up: number): Hex[] {
    return [0, 1, 2, 3, 4, 5].map((i) => HEX_DIRECTIONS[(((up - i) % 6) + 6) % 6]);
}

// Which sides of a hex are missing from a set, as a bit mask (bit i matches HEX_DIRECTIONS[i]).
// For water, pass the water hexes: a set bit means that side faces land (or the edge of the board).
export function waterShoreEdges(hex: Hex, present: ReadonlySet<string>): number {
    let mask = 0;
    for (let i = 0; i < HEX_DIRECTIONS.length; i++) {
        const d = HEX_DIRECTIONS[i];
        if (!present.has(hexKey({ q: hex.q + d.q, r: hex.r + d.r }))) mask |= 1 << i;
    }
    return mask;
}

export function distance(a: Hex, b: Hex): number {
    const dq = b.q - a.q;
    const dr = b.r - a.r;
    const ds = dq + dr;
    const dist = Math.abs(dq) + Math.abs(dr) + Math.abs(ds);
    return dist / 2;
}   

export function hexKey(hex: Hex): string {
    return `${hex.q},${hex.r}`;
}

export function hexFromKey(key: string): Hex | null {
    const parts = key.split(',');
    if (parts.length !== 2) return null;
    const q = Number(parts[0]), r = Number(parts[1]);
    if (!Number.isInteger(q) || !Number.isInteger(r)) return null;
    return { q, r };
}


export function hexesWithin(center: Hex, radius: number): Hex[] {
    const out: Hex[] = [];
    for (let dq = -radius; dq <= radius; dq++) {
        for (let dr = -radius; dr <= radius; dr++) {
            const hex = { q: center.q + dq, r: center.r + dr };
            if (distance(center, hex) <= radius) out.push(hex);
        }
    }
    return out;
}

// ---- board shapes (B1, spec: docs/specs/board-shapes.md) ----
// A board's outline. The hexes are the same on every shape; the outline only says which of them are on the board.
//   hex    : every hex within `radius` steps of the centre (the only shape before B1)
//   rect   : `cols` columns of hexes wide, `rows` hexes tall
//   square : a rect that is as wide as it is tall in FEET (see squareCols), so it has more columns than rows
export const BOARD_SHAPES = ['hex', 'rect', 'square'] as const;
export type BoardShape = (typeof BOARD_SHAPES)[number];
export type BoardOutline = { shape: 'hex'; radius: number } | { shape: 'rect' | 'square'; cols: number; rows: number };

export const MIN_BOARD_SIDE = 6;        // a rect's cols and rows are each from 6...
export const MAX_BOARD_SIDE = 60;       // ...to 60
// No shape may hold more hexes than the biggest hexagon does (radius 30: 2,791), so no board is slower than today's biggest
export const MAX_BOARD_HEXES = 3 * MAX_BOARD_RADIUS * (MAX_BOARD_RADIUS + 1) + 1;

// How many columns make a square of this many rows. Hexes in a column are 5 ft apart but columns are only about
// 4.33 ft apart (5 × √3 / 2), so a square needs more columns than rows: 20 rows (100 ft) -> 23 columns.
export const squareCols = (rows: number): number => Math.round(rows * 2 / Math.sqrt(3));

// Is this hex on a rect board of `cols` columns and `rows` rows, centred on hex 0,0?
// A hex's column is its q. Its place in that column is r + floor(q / 2): every other column sits half a hex lower,
// and without the floor(q / 2) the rows would slide off diagonally.
// The centre: columns run from -floor(cols / 2) for `cols` columns (5 columns: -2..2; 4 columns: -2..1), and the same
// for the places in a column, with `rows`.
export function onRectBoard(hex: Hex, cols: number, rows: number): boolean {
    const col = hex.q + Math.floor(cols / 2);                                // 0 for the first column on the board
    const place = hex.r + Math.floor(hex.q / 2) + Math.floor(rows / 2);      // 0 for the first hex in its column
    return col >= 0 && col < cols && place >= 0 && place < rows;
}

// Is this hex on this board? Pass the board itself (boardOf(scene.look)); a plain number still means a hexagon of
// that radius, which is what every caller passed before shapes existed.
export function onBoard(hex: Hex, board: BoardOutline | number = DEFAULT_BOARD_RADIUS): boolean {
    if (typeof board === 'number') return distance({ q: 0, r: 0 }, hex) <= board;
    if (board.shape === 'hex') return distance({ q: 0, r: 0 }, hex) <= board.radius;
    return onRectBoard(hex, board.cols, board.rows);
}

// Every hex on this board (for drawing it, and for anything that walks the whole board)
export function boardHexes(board: BoardOutline): Hex[] {
    if (board.shape === 'hex') return hexesWithin({ q: 0, r: 0 }, board.radius);
    const reach = board.cols + board.rows;      // far enough out to hold any rect, whichever way its rows lean
    const out: Hex[] = [];
    for (let q = -reach; q <= reach; q++) {
        for (let r = -reach; r <= reach; r++) if (onRectBoard({ q, r }, board.cols, board.rows)) out.push({ q, r });
    }
    return out;
}







