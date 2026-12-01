import { type Hex, type BoardOutline, type BoardShape, isBoardSize, onBoard, squareCols, BOARD_SIZES, BOARD_SHAPES, DEFAULT_BOARD_RADIUS, MIN_BOARD_SIDE, MAX_BOARD_SIDE, MAX_BOARD_HEXES } from './hex.ts';

export const SCENE_MOODS = ['day', 'dawn', 'dusk', 'night', 'dungeon'] as const;
export type SceneMood = (typeof SCENE_MOODS)[number];
export const SCENE_WEATHERS = ['clear', 'fog', 'rain', 'snow'] as const;
export type SceneWeather = (typeof SCENE_WEATHERS)[number];
export const MAX_HEIGHT = 5;
export type SceneMap = { url: string; size: number };      // size: how many world units wide the picture is (10–80)
export type SceneLook = { mood?: SceneMood; weather?: SceneWeather; room?: boolean; fog?: boolean; map?: SceneMap | null; heights?: Record<string, number>; cliffs?: Record<string, 1>; roofs?: Record<string, 1>; wallTypes?: Record<string, WallType>; radius?: number; style?: BoardStyle; grid?: GridMode; shape?: BoardShape; cols?: number; rows?: number };   // radius: rings of hexes around the centre (one of BOARD_SIZES); missing = DEFAULT_BOARD_RADIUS. shape, cols, rows: the outline (B1, see boardOf); missing = a hexagon
export const BOARD_STYLES = ['tiles', 'natural'] as const;
export type BoardStyle = (typeof BOARD_STYLES)[number];
export const DEFAULT_BOARD_STYLE: BoardStyle = 'tiles';
export const GRID_MODES = ['on', 'faint', 'off'] as const;
export type GridMode = (typeof GRID_MODES)[number];
export const DEFAULT_GRID: GridMode = 'on';

// T8 cliffs: the hexes marked Cliff, as { "q,r": 1 }. A cliff hex drops sheer to any lower neighbour instead of
// sloping. Looks only: no rule reads it (movement and sight are the same with or without cliffs).
export function paintCliffs(cliffs: Record<string, 1> | null | undefined, keys: string[], on: boolean): Record<string, 1> {
    const out: Record<string, 1> = { ...(cliffs ?? {}) };
    for (const key of keys) { if (on) out[key] = 1; else delete out[key]; }
    return out;
}

// T10 roofs: the hexes under a roof, as { "q,r": 1 }, marked with the Roof brush the same way as cliffs. Each joined
// patch of roof hexes gets one roof, which fades while a token is under it. Looks only: no rule reads it.
export const paintRoofs = paintCliffs;

// Wall types (spec: docs/specs/wall-types-castle.md): what a painted Block wall looks like, per hex, as
// { "q,r": 'castle' }. A Block hex with no type is 'stone' (the T9 wall). Looks only: every type blocks the same way.
export const WALL_TYPES = ['stone', 'castle', 'palisade', 'plaster', 'ruin'] as const;
export type WallType = (typeof WALL_TYPES)[number];
export const DEFAULT_WALL_TYPE: WallType = 'stone';
export const isWallType = (value: unknown): value is WallType => WALL_TYPES.includes(value as WallType);
// Set (or with null, take off) the type on these hexes. 'stone' is the default, so it's saved as no mark at all.
export function paintWallTypes(types: Record<string, WallType> | null | undefined, keys: string[], type: WallType | null): Record<string, WallType> {
    const out: Record<string, WallType> = { ...(types ?? {}) };
    for (const key of keys) { if (type === null || type === DEFAULT_WALL_TYPE) delete out[key]; else out[key] = type; }
    return out;
}
export const wallTypeAt = (look: SceneLook | null | undefined, key: string): WallType => look?.wallTypes?.[key] ?? DEFAULT_WALL_TYPE;

// A board's radius: its own, or the old default for boards made before sizes existed
export const radiusOf = (look?: SceneLook | null): number => (isBoardSize(look?.radius) ? look.radius : DEFAULT_BOARD_RADIUS);

// Is this a size a rect board may have? Each side inside the limits, and no more hexes than the biggest hexagon.
export function isRectSize(cols: unknown, rows: unknown): boolean {
    const side = (n: unknown) => Number.isInteger(n) && (n as number) >= MIN_BOARD_SIDE && (n as number) <= MAX_BOARD_SIDE;
    return side(cols) && side(rows) && (cols as number) * (rows as number) <= MAX_BOARD_HEXES;
}

// A board's outline (B1): its own shape and size. A board saved before shapes existed, or with a shape or size that
// isn't allowed, is the hexagon of its radius, exactly as before.
export function boardOf(look?: SceneLook | null): BoardOutline {
    if (look?.shape === 'rect' && isRectSize(look.cols, look.rows)) return { shape: 'rect', cols: look.cols as number, rows: look.rows as number };
    // a square saves only its rows; its columns are worked out, so it can't be saved lopsided
    if (look?.shape === 'square' && isRectSize(squareCols(look.rows as number), look.rows)) return { shape: 'square', cols: squareCols(look.rows as number), rows: look.rows as number };
    return { shape: 'hex', radius: radiusOf(look) };
}

// A { "q,r": value } map without the hexes that fall outside this board (for when a board gets smaller or changes shape)
export function keepOnBoard<T>(map: Record<string, T> | null | undefined, board: BoardOutline | number): Record<string, T> {
    return Object.fromEntries(Object.entries(map ?? {}).filter(([key]) => {
        const [q, r] = key.split(',').map(Number);
        return onBoard({ q, r } as Hex, board);
    }));
}

// A board's style: its own, or the old default for boards made before styles existed
export const styleOf = (look?: SceneLook | null): BoardStyle => {
    if (!look || !BOARD_STYLES.includes(look.style as BoardStyle)) {
        return DEFAULT_BOARD_STYLE;
    }
    // TypeScript needs explicit type assertion here because it can't narrow the optional property
    return look.style as BoardStyle;
};

// A board's grid overlay (T4): its own, or on for boards made before the setting existed
export const gridOf = (look?: SceneLook | null): GridMode =>
    (look && GRID_MODES.includes(look.grid as GridMode) ? look.grid as GridMode : DEFAULT_GRID);

// A board's look after a checked change (checkLookChange): only the parts named in the change move. The style switch
// (T1) is one of them, so switching Tiles <-> Natural never touches the terrain, surfaces, features or heights.
export const applyLookChange = (look: SceneLook | null | undefined, change: Partial<SceneLook>): SceneLook => ({ ...(look ?? {}), ...change });

// Check a change to the look (anything except heights, which are painted hex by hex). Answers the cleaned change.
export function checkLookChange(body: unknown): { error: string } | { change: Partial<SceneLook> } {
    const b = (body ?? {}) as Record<string, unknown>;
    const change: Partial<SceneLook> = {};
    if ('mood' in b) {
        if (!SCENE_MOODS.includes(b.mood as SceneMood)) return { error: `mood must be one of ${SCENE_MOODS.join(', ')}` };
        change.mood = b.mood as SceneMood;
    }
    if ('weather' in b) {
        if (!SCENE_WEATHERS.includes(b.weather as SceneWeather)) return { error: `weather must be one of ${SCENE_WEATHERS.join(', ')}` };
        change.weather = b.weather as SceneWeather;
    }
    if ('room' in b) {
        if (typeof b.room !== 'boolean') return { error: 'room must be true or false' };
        change.room = b.room;
    }
    if ('fog' in b) {                                      // step 18: players see only what the party can see
        if (typeof b.fog !== 'boolean') return { error: 'fog must be true or false' };
        change.fog = b.fog;
    }
    if ('radius' in b) {                                   // the board's size: one of the listed options
        if (!isBoardSize(b.radius)) return { error: `radius must be one of ${BOARD_SIZES.join(', ')}` };
        change.radius = b.radius;
    }
    if ('shape' in b || 'cols' in b || 'rows' in b) {      // the board's outline (B1): the shape and its size change together
        const limits = `${MIN_BOARD_SIDE} to ${MAX_BOARD_SIDE} hexes each way, and at most ${MAX_BOARD_HEXES} hexes in all`;
        if (!BOARD_SHAPES.includes(b.shape as BoardShape)) return { error: `shape must be one of ${BOARD_SHAPES.join(', ')}` };
        change.shape = b.shape as BoardShape;
        if (b.shape === 'rect') {
            if (!isRectSize(b.cols, b.rows)) return { error: `A rectangle is ${limits}` };
            change.cols = b.cols as number;
            change.rows = b.rows as number;
        } else if (b.shape === 'square') {                 // a square says only how tall it is; its columns are worked out
            if (!Number.isInteger(b.rows) || !isRectSize(squareCols(b.rows as number), b.rows)) return { error: `A square is ${limits}` };
            change.rows = b.rows as number;
        }
    }
    if ('style' in b) {
        if (!BOARD_STYLES.includes(b.style as BoardStyle)) return { error: `style must be one of ${BOARD_STYLES.join(', ')}` };
        change.style = b.style as BoardStyle;
    }
    if ('grid' in b) {
        if (!GRID_MODES.includes(b.grid as GridMode)) return { error: `grid must be one of ${GRID_MODES.join(', ')}` };
        change.grid = b.grid as GridMode;
    }
    if ('map' in b) {
        if (b.map === null) change.map = null;
        else {
            const m = (b.map ?? {}) as Record<string, unknown>;
            const url = typeof m.url === 'string' ? m.url.trim() : '';
            if (!/^https?:\/\/\S+$/i.test(url) || url.length > 2000) return { error: 'map url must be a web link (http or https)' };
            const size = m.size === undefined ? 30 : Number(m.size);
            if (!(size >= 10 && size <= 80)) return { error: 'map size must be from 10 to 80' };
            change.map = { url, size };
        }
    }
    if (Object.keys(change).length === 0) return { error: 'Nothing to change' };
    return { change };
}

// How many hexes hold something (in any of these { "q,r": value } maps) that is NOT on this board: what a change of
// size or shape would remove. The browser asks the DM before such a change (board shapes B4).
export function hexesOutside(maps: (Record<string, unknown> | null | undefined)[], board: BoardOutline | number): number {
    const outside = new Set<string>();
    for (const map of maps) {
        for (const key of Object.keys(map ?? {})) {
            const [q, r] = key.split(',').map(Number);
            if (!onBoard({ q, r } as Hex, board)) outside.add(key);
        }
    }
    return outside.size;
}
