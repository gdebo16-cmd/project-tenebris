// T10.5 ready-made buildings (spec: docs/specs/real-terrain-t10.md). A building is not an object of its own: placing
// one lays down ordinary paint and objects in one go (Block walls, a Door, Roof marks), which the DM can then change
// with the usual brushes. So the rules, the walls and the roofs work the same for a painted and a placed building.
// Each shape is written as its roof hexes (around 0,0) and where its door is; the walls are every hex next to the roof
// that isn't roof. Placing turns the shape (60 degree steps, like objects) and moves it onto the clicked hex.
import { type Hex, type BoardOutline, hexKey, onBoard, HEX_DIRECTIONS } from './hex.ts';
import { turnHex, TURNS } from './models.ts';

export type BuildingShape = { id: string; name: string; roof: Hex[]; door: Hex };

export const BUILDINGS: readonly BuildingShape[] = [
    { id: 'hut', name: 'Hut', roof: [{ q: 0, r: 0 }], door: { q: 1, r: 0 } },
    {   // a 7-hex room: the middle hex and the ring around it, the door in the middle of one side
        id: 'house', name: 'House',
        roof: [{ q: 0, r: 0 }, ...HEX_DIRECTIONS.map((d) => ({ q: d.q, r: d.r }))],
        door: { q: 2, r: -1 },
    },
    {   // two rows of four, the door in the middle of a long side
        id: 'hall', name: 'Long hall',
        roof: [-2, -1, 0, 1].flatMap((q) => [{ q, r: 0 }, { q: q - 1, r: 1 }]),
        door: { q: 0, r: -1 },
    },
];
export const buildingById = (id: unknown) => BUILDINGS.find((b) => b.id === id);

// Where a building's walls, door and roof land when its middle is on `origin`, turned `turn` steps
export type BuildingStamp = { walls: Hex[]; door: Hex; roof: Hex[] };
export function stampBuilding(shape: BuildingShape, origin: Hex, turn = 0): BuildingStamp {
    const steps = ((Math.round(turn) % TURNS) + TURNS) % TURNS;
    const place = (cell: Hex): Hex => {
        let hex = cell;
        for (let i = 0; i < steps; i++) hex = turnHex(hex);
        return { q: origin.q + hex.q, r: origin.r + hex.r };
    };
    const roof = shape.roof.map(place);
    const door = place(shape.door);
    const roofKeys = new Set(roof.map(hexKey));
    const walls = new Map<string, Hex>();
    for (const hex of roof) {
        for (const d of HEX_DIRECTIONS) {
            const next = { q: hex.q + d.q, r: hex.r + d.r };
            const key = hexKey(next);
            if (!roofKeys.has(key) && key !== hexKey(door)) walls.set(key, next);
        }
    }
    return { walls: [...walls.values()], door, roof };
}

// Can it go there? Every hex on the board, and no wall on a token (the door and the inside may have tokens).
export function checkBuilding(id: unknown, origin: Hex, turn: unknown, board: BoardOutline | number, tokenKeys: ReadonlySet<string>): { error: string } | BuildingStamp {
    const shape = buildingById(id);
    if (!shape) return { error: 'Unknown building' };
    if (turn !== undefined && (!Number.isInteger(turn) || (turn as number) < 0 || (turn as number) >= TURNS)) return { error: `turn must be a whole number from 0 to ${TURNS - 1}` };
    const stamp = stampBuilding(shape, origin, (turn as number | undefined) ?? 0);
    if (![...stamp.walls, stamp.door, ...stamp.roof].every((hex) => onBoard(hex, board))) return { error: "That would put part of it off the board" };
    if (stamp.walls.some((hex) => tokenKeys.has(hexKey(hex)))) return { error: 'A token is standing where a wall would go: move it first' };
    return stamp;
}
