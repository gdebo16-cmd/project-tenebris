// Buildings (spec: docs/specs/real-terrain-t10.md, "Rework: buildings as objects").
// A building is ONE object (kind 'building', `building` = which shape): one click selects it, Delete removes all of it,
// and the object editor moves, turns and copies it. It covers several hexes, and each hex has its own part:
//   wall  : blocks movement and sight
//   door  : the way in, walkable and see-through
//   floor : the inside, under the roof: walkable
// Each shape is written as its floor hexes (around 0,0) and where its door is; the walls are every hex next to the
// floor that isn't floor or door. The middle hex (0,0) comes first, so a building stands on its middle.
// This file only knows shapes; turning and placing go through the object code (models.ts), like any other object.
import { type Hex, hexKey, HEX_DIRECTIONS } from './hex.ts';

export type BuildingShape = { id: string; name: string; roof: Hex[]; door: Hex };
export type BuildingPart = 'floor' | 'wall' | 'door';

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

// A shape's hexes and their parts, before it is placed: the middle first, then the rest of the floor, the door, the walls
export function buildingCells(shape: BuildingShape): { hex: Hex; part: BuildingPart }[] {
    const floorKeys = new Set(shape.roof.map(hexKey));
    const doorKey = hexKey(shape.door);
    const middle = shape.roof.find((h) => h.q === 0 && h.r === 0) ?? shape.roof[0];
    const cells: { hex: Hex; part: BuildingPart }[] = [{ hex: middle, part: 'floor' }];
    for (const hex of shape.roof) if (hex !== middle) cells.push({ hex, part: 'floor' });
    cells.push({ hex: shape.door, part: 'door' });
    const walls = new Map<string, Hex>();
    for (const hex of shape.roof) {
        for (const d of HEX_DIRECTIONS) {
            const next = { q: hex.q + d.q, r: hex.r + d.r };
            const key = hexKey(next);
            if (!floorKeys.has(key) && key !== doorKey && !walls.has(key)) walls.set(key, next);
        }
    }
    for (const hex of walls.values()) cells.push({ hex, part: 'wall' });
    return cells;
}
