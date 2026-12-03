import { type TerrainKind, type Surface, type FeatureKind, type WallType } from '@tenebris/rules/board'
import { type AreaKind } from '@tenebris/rules/sight'
import { type ActChoice } from '@tenebris/rules/combat'

// What a click on a hex does
export type Tool =
    | { type: 'move' }                                   // the pointer: click a token to move it; the DM also selects objects
    | { type: 'paint'; terrain: TerrainKind | null; wallType?: WallType }     // the rules (wall, water...); a Block wall's type (looks only)
    | { type: 'erase' }                                  // the eraser: terrain, ground, what's placed and height all go
    | { type: 'surface'; surface: Surface | null }       // the look; null = back to the default ground
    | { type: 'feature'; kind: FeatureKind | null; size: number; color: string; model?: string }   // place a light, tree, or library model; null = remove
    | { type: 'place' }
    | { type: 'height'; height: number }                 // raise the ground (0 = flat)
    | { type: 'cliff'; cliff: boolean }                  // T8: mark hexes as cliffs (true) or take the mark off (false)
    | { type: 'roof'; roof: boolean }                    // T10: mark hexes as under a roof (true) or take the mark off (false)
    | { type: 'building'; id: string; turn: number }     // click a hex to place a building object there, its middle on the hex
    | { type: 'shape'; kind: AreaKind; sizeFt: number; turns: number; name: string }    // draw a shape (anyone)
    | { type: 'measure' }                                // drag from one hex to another: how far (anyone, play session)
    | { type: 'afflict'; condition: string; by: number | null };   // BA5, the skull: click a creature to give it an affliction (DM)

// Step 17: an action picked from the Act menu, waiting for its target (a token) or its area (a hex)
export type Acting = { choice: ActChoice; castLevel: number | null; mode: 'target' | 'area'; kind: AreaKind; sizeFt: number; keepTurns: number };

export const SIZES_FT = [5, 10, 15, 20, 30, 40, 60];

// What "size" means for each shape: a circle's radius (a 20 ft radius is 45 ft across), a square's width, a cone or line's length
export const SIZE_WORD: Record<AreaKind, string> = { circle: 'Radius', square: 'Width', cone: 'Length', line: 'Length' };

// The tools that paint (click or drag): terrain, the eraser, ground, placed things, raised ground
export const PAINT_TOOLS: Tool['type'][] = ['paint', 'erase', 'surface', 'feature', 'height', 'cliff', 'roof'];

// brush sizes: [label, rings around the mouse]
export const BRUSHES: [string, number][] = [['1 hex', 0], ['7 hexes', 1], ['19 hexes', 2], ['37 hexes', 3], ['61 hexes', 4], ['91 hexes', 5] ];

// What floats over a token after an action that didn't change its HP (a miss, a save). Hits show through the HP.
export type Notice = { id: string; text: string };
