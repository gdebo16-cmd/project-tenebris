// The table's scenery: the hexes and what's on them, the felt tabletop and the wooden rim.
// Each hex has a SURFACE (how it looks: grass, cobble, wood floor...) and maybe a TERRAIN on top (the rules):
//   block -> a stone wall along the line (T9)  deep  -> water instead of the surface
//   slick -> a shiny see-through ice layer over the surface
//   rough -> small rocks scattered on the surface        (steep only changes walking; heights show it)
// Every picture set lives in assets/textures/: color.jpg, normal.jpg (GL), rough.jpg. Until they load (or if one
// fails) the board draws the same shapes in plain colours, so it never goes blank.
import { Component, Suspense, useEffect, useMemo, type ReactNode } from 'react'
import { type ThreeEvent } from '@react-three/fiber'
import { Instances, Instance, useTexture } from '@react-three/drei'
import { type Hex, type Feature, type WallType, hexKey, hexFromKey, HEX_DIRECTIONS, neighbors, waterShoreEdges, SURFACES, DEFAULT_SURFACE, isCoreSurface, isSurface, type CoreSurface, type Surface, type BoardStyle } from '@tenebris/rules/board'
import { paintById } from '@tenebris/rules/board'
import { surfaceSet, textureUrl } from './groundTextures.ts'
import { CliffFaces } from './CliffFaces.tsx'
import { hexToWorld, worldToHex, HEIGHT_STEP, liftOf, rimInner, rimOuter, RIM_WOOD, type BoardFrame } from './hexMath.ts'
import { useGraphics } from '../../../../features/table/hooks/graphicsSettings.ts'
import { Shape, ExtrudeGeometry, BoxGeometry, RepeatWrapping, SRGBColorSpace, type BufferGeometry, type Texture } from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { paintTiles, paintStone, waterLookFor, iceLook, setGroundColours } from './boardLooks.ts'
import { useCssColor } from '../../../../hooks/useCssColor.ts'
import { NaturalGround, radiusOfHexes } from './TableNatural.tsx'
import { useTune } from '../Tune.tsx'
import { PictureMaterial } from './wallMaterials.tsx'
import { typedWallHex, gatehousePieces, emptyBuckets, seedOf, mossShader, type WallLook, type WallBuckets } from './wallKinds.ts'

const backgroundColor = useCssColor('--background-color', '#0e1815');


// Photo textures (assets/textures) on the hexes and the tabletop: off for now (owner's call, 2026-11-23: the painted
// photo look wasn't working); the board draws the same shapes in plain colours. The wooden rim keeps its wood picture.
// Set to true to bring the rest of the pictures back.
const USE_TEXTURES = false;


export { hexToWorld, worldToHex, HEIGHT_STEP, liftOf, rimInner, rimOuter } from './hexMath.ts'

// ---- how each surface looks ----

// flat = the plain colour before the pictures load. straight = the picture has a direction (planks, rows of bricks):
// those hexes all face the same way instead of getting a random turn.
export const SURFACE_LOOK: Record<CoreSurface, { label: string; flat: string; straight?: boolean }> = {
    grass:     { label: 'Grass',      flat: '#3f6b2a' },
    moss:      { label: 'Moss',       flat: '#5a6b33' },
    dirt:      { label: 'Dirt',       flat: '#6b5440' },
    cobble:    { label: 'Cobble',     flat: '#8a8a7a' },
    flagstone: { label: 'Flagstone',  flat: '#7a7468' },
    rock:      { label: 'Rock',       flat: '#5d5a55' },
    bricks:    { label: 'Bricks',     flat: '#9a7b5c', straight: true },
    snow:      { label: 'Snow',       flat: '#e8eef2' },
    bark:      { label: 'Bark',       flat: '#5a4632' },
    woodfloor: { label: 'Wood floor', flat: '#7a5a3a', straight: true },
    roof:      { label: 'Roof',       flat: '#3a3a3e', straight: true },
};

const CATEGORY_FLAT: Record<string, string> = {
    grass: '#3f6b2a', moss: '#5a6b33', 'forest floor': '#4a5a32', dirt: '#6b5440', mud: '#5a4030',
    sand: '#c2a36b', gravel: '#8a8680', 'cobble and paving': '#8a8a7a', 'brick floors': '#9a7b5c',
    rock: '#5d5a55', snow: '#e8eef2', 'wood planks': '#7a5a3a', bark: '#5a4632',
};

export function surfaceLook(surface: string): { label: string; flat: string; straight?: boolean } {
    if (isCoreSurface(surface)) return SURFACE_LOOK[surface];
    const paint = paintById(surface);
    if (!paint) return { label: surface, flat: '#6b665e' };
    const straight = paint.category === 'wood planks' || paint.category === 'brick floors';
    return { label: paint.name, flat: CATEGORY_FLAT[paint.category] ?? '#6b665e', straight };
}

const TILE_HEIGHT = 0.2;           // every hex's bottom sits at -0.1, so a tile's top is at 0.1

// How far each water hex is from land, in hexes (1 = on the shore), counted up to 3: shallow water by the shore, deep
// water further out. Off-board hexes count as land.
export function waterDepths(water: Hex[]): Map<string, number> {
    const isWater = new Set(water.map(hexKey));
    const depth = new Map<string, number>();
    let ring = water.filter((h) => neighbors(h).some((n) => !isWater.has(hexKey(n))));
    for (let d = 1; ring.length > 0; d++) {
        for (const h of ring) depth.set(hexKey(h), Math.min(d, 3));
        ring = [...new Map(ring.flatMap((h) => neighbors(h)).filter((n) => isWater.has(hexKey(n)) && !depth.has(hexKey(n))).map((n) => [hexKey(n), n])).values()];
    }
    return depth;
}
// One batch per depth and land-edge mask, so foam can differ from hex to hex.
function groupWater(water: Hex[], depths: Map<string, number>) {
    const isWater = new Set(water.map(hexKey));
    const groups: { key: string; d: number; look: ReturnType<typeof waterLookFor>; hexes: Hex[] }[] = [];
    const index = new Map<string, number>();
    for (const hex of water) {
        const d = depths.get(hexKey(hex)) ?? 1;
        const edges = waterShoreEdges(hex, isWater);
        const key = d + ':' + edges;
        let i = index.get(key);
        if (i === undefined) {
            i = groups.length;
            index.set(key, i);
            groups.push({ key, d, look: waterLookFor((d - 1) / 2, edges), hexes: [] });
        }
        groups[i].hexes.push(hex);
    }
    return groups;
}

// Small "random" numbers that are the same on every screen for the same hex (so rocks don't jump about on a repaint)
export function fixedRandom(hex: Hex, n: number) {
    let h = Math.imul(hex.q, 374761393) ^ Math.imul(hex.r, 668265263) ^ Math.imul(n + 1, 2246822519);
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;      // 0 up to (not including) 1
}

// A turn for each hex: a multiple of 60° (so hexes still line up), to hide the repeating picture. Straight ones don't turn.
const turnFor = (hex: Hex, surface: string) =>
    Math.PI / 6 + (surfaceLook(surface).straight ? 0 : Math.floor(fixedRandom(hex, 99) * 6) * (Math.PI / 3));

// ---- the pictures ----

// The three pictures for one look: colour, bumps (normal) and shininess (roughness)
const filesFor = (name: string, folder: string) => ({
    [`${name}Color`]: `/textures/${folder}/color.jpg`,
    [`${name}Normal`]: `/textures/${folder}/normal.jpg`,
    [`${name}Rough`]: `/textures/${folder}/rough.jpg`,
});
const BOARD_FILES = Object.assign({},
    ...SURFACES.map((s) => filesFor(s, `surfaces/${s}`)),
    filesFor('wall', 'wall'),
    filesFor('ice', 'ice'),
) as Record<string, string>;

// Only the colour picture is a colour (sRGB). Normal and roughness pictures are data: marking them sRGB bends the numbers.
function prepare(textures: Record<string, Texture>, repeat = 1) {
    for (const [key, t] of Object.entries(textures)) {
        if (key.endsWith('Color')) t.colorSpace = SRGBColorSpace;
        t.anisotropy = 16;                         // stays sharp when the camera is tilted
        t.wrapS = t.wrapT = RepeatWrapping;        // past the edge of the picture, start it again (tiling)
        if (repeat !== 1) t.repeat.set(repeat, repeat);
        t.needsUpdate = true;                      // the picture was already sent to the graphics card: send it again with these settings
    }
}

type Pictures = Record<string, Texture> | null;    // null = plain colours
const pictures = (tex: Pictures, name: string) =>
    tex ? { map: tex[`${name}Color`], normalMap: tex[`${name}Normal`], roughnessMap: tex[`${name}Rough`] } : {};

// If a picture is missing or broken, show the plain version instead of crashing the whole board.
// (React only catches errors with a class component: this is the one place we need one. World.tsx uses it too.)
export class Fallback extends Component<{ plain: ReactNode; children: ReactNode }, { failed: boolean }> {
    state = { failed: false };
    static getDerivedStateFromError() { return { failed: true }; }
    componentDidCatch(error: unknown) { console.warn('Table textures did not load, using plain colours:', error); }
    render() { return this.state.failed ? this.props.plain : this.props.children; }
}

// ---- the hexes ----

type TerrainProps = {
    hexes: Hex[];
    terrain: Record<string, string>;     // the rules: { "q,r": "wall" }
    surfaces: Record<string, string>;    // the looks: { "q,r": "cobble" }
    heights: Record<string, number>;     // raised ground: { "q,r": 2 }
    cliffs?: Record<string, 1>;          // T8: hexes marked Cliff (sheer rock down to lower neighbours)
    features?: Record<string, Feature>;  // what is placed on the hexes: the walls join up with any Gate (T9)
    roofs?: Record<string, 1>;           // T10: hexes under a roof
    wallTypes?: Record<string, WallType>; // what each Block wall looks like (W1); missing = stone
    onHexClick: (hex: Hex, e: ThreeEvent<MouseEvent>) => void;
    style?: BoardStyle;                  // T1: 'tiles' (hex tiles, the default) or 'natural' (one blended ground, T3)
    radius?: number;                     // the board's size (worked out from the hexes when missing)
    frame?: BoardFrame;                  // the board's outline in the world (B3); missing = a hexagon of that radius
};

// Sort the hexes into what gets drawn where. An unknown surface name from the server just shows the default.
function sortHexes(hexes: Hex[], terrain: Record<string, string>, surfaces: Record<string, string>) {
    const tiles: Record<string, Hex[]> = Object.fromEntries(SURFACES.map((s) => [s, [] as Hex[]]));
    const walls: Hex[] = [], water: Hex[] = [], ice: Hex[] = [], rough: Hex[] = [];
    for (const hex of hexes) {
        const key = hexKey(hex);
        const rule = terrain[key];
        if (rule === 'block') walls.push(hex);                   // the wall stands on the hex's own tile (T9)
        if (rule === 'deep') { water.push(hex); continue; }      // water replaces the tile
        const surface = isSurface(surfaces[key]) ? surfaces[key] : DEFAULT_SURFACE;
        tiles[surface].push(hex);
        if (rule === 'slick') ice.push(hex);                     // these sit on top of the tile
        if (rule === 'rough') rough.push(hex);
    }
    return { tiles, walls, water, ice, rough };
}

const ROCKS_PER_HEX = 7;

// ---- walls (T9, spec: docs/specs/real-terrain-t9.md) ----
// A line of Block hexes is drawn as ONE wall that runs along the line: a stone post stands on each Block hex's middle,
// and a wall runs from it to every neighbouring Block hex. Straight runs, bends, corners and crossings all come from
// that one rule; a Block hex with no Block neighbours is a lone post (a pillar). Battlements run along the top.
// Looks only: the rules still block the whole hex. Built in code and joined into one shape, with the stone picture
// laid across the world, so the pattern runs on from piece to piece.
export const WALL_TALL = 2.6;             // the default; the real height is Tune -> Walls -> tall (H1: token scale, a token is ~1.6)
const WALL_THICK = 0.5;            // how thick the wall is, side to side (a hex is about 1.73 across)
const POST_RADIUS = 0.5;           // the post on each hex's middle: a small six-sided block, a little wider than the wall
const POST_EXTRA = 0.25;           // posts stand this much taller than the wall
const MERLON = { along: 0.3, gap: 0.25, tall: 0.3 };   // battlements: stone teeth this long, this far apart, this tall
const WALL_TEXTURE_SIZE = 2;       // one copy of the stone picture covers 2 x 2 world units (about one hex)
const WALL_BASE = -0.1;            // walls start where every hex's bottom is, so no gap shows under them

// A six-sided post, flat sides facing the hex's sides (so a Wall torch sits flat on it), base at y = 0, 1 tall
const POST_PIECE = (() => {
    const s = new Shape();
    for (let k = 0; k < 6; k++) {
        const a = (k * Math.PI) / 3;                   // corners at 0°, 60°, 120°... like the hexes (flat-top)
        if (k === 0) s.moveTo(POST_RADIUS * Math.cos(a), POST_RADIUS * Math.sin(a));
        else s.lineTo(POST_RADIUS * Math.cos(a), POST_RADIUS * Math.sin(a));
    }
    const g = new ExtrudeGeometry(s, { depth: 1, bevelEnabled: false });
    g.rotateX(-Math.PI / 2);                           // stand it up
    return g.toNonIndexed();
})();

// A box from y0 to y1, `long` along the line from a to b (centred between them), `thick` across it
function boxAlong(ax: number, az: number, bx: number, bz: number, long: number, thick: number, y0: number, y1: number, at = 0.5) {
    const g = new BoxGeometry(long, y1 - y0, thick).toNonIndexed();
    g.rotateY(-Math.atan2(bz - az, bx - ax));
    g.translate(ax + (bx - ax) * at, (y0 + y1) / 2, az + (bz - az) * at);
    return g;
}

// Give every corner of the joined walls picture coordinates from its place in the world:
// tops use x and z (seen from above), sides use "along the face" and height.
function layStoneAcrossWorld(g: BufferGeometry) {
    const pos = g.getAttribute('position'), normal = g.getAttribute('normal'), uv = g.getAttribute('uv');
    for (let i = 0; i < pos.count; i++) {
        const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
        const nx = normal.getX(i), ny = normal.getY(i), nz = normal.getZ(i);
        if (Math.abs(ny) > 0.6) {
            uv.setXY(i, x / WALL_TEXTURE_SIZE, z / WALL_TEXTURE_SIZE);                  // a top
        } else {
            const along = (x * -nz + z * nx) / (Math.hypot(nx, nz) || 1);             // distance along this face
            uv.setXY(i, along / WALL_TEXTURE_SIZE, y / WALL_TEXTURE_SIZE);
        }
    }
    uv.needsUpdate = true;
}

// One run of wall from (ax, az) for `long` towards (bx, bz), with its battlements. `skip` = how much of each end the
// posts or the gate cover, so no tooth sits inside them. `withWall: false` = only the battlements (over a gate).
// `plain`: no battlements (a house wall under a roof, T10).
function wallRun(pieces: BufferGeometry[], ax: number, az: number, bx: number, bz: number, long: number, top: number, skipStart: number, skipEnd: number, withWall = true, plain = false) {
    const full = Math.hypot(bx - ax, bz - az);
    const ex = ax + ((bx - ax) / full) * long, ez = az + ((bz - az) / full) * long;     // where this run ends
    if (withWall) pieces.push(boxAlong(ax, az, ex, ez, long, WALL_THICK, WALL_BASE, top));
    if (plain) return;
    const free = long - skipStart - skipEnd;
    if (free <= MERLON.along) return;
    const step = MERLON.along + MERLON.gap;
    const count = Math.max(1, Math.floor((free + MERLON.gap) / step));
    const first = skipStart + (free - (count * step - MERLON.gap)) / 2 + MERLON.along / 2;
    for (let i = 0; i < count; i++) pieces.push(boxAlong(ax, az, ex, ez, MERLON.along, WALL_THICK, top, top + MERLON.tall, (first + i * step) / long));
}

// Openings in a wall (T9.3 gate, T10.2 door): two posts across the wall's line and a stone lintel over the way
// through, with battlements. A door is smaller, and has a wooden door standing open on one post.
// Each faces along the wall it sits in: towards its Block neighbours, or its own facing when it stands alone.
type OpeningKind = 'gate' | 'door';
const OPENINGS: Record<OpeningKind, { half: number; post: number; low: number; postOut: number; postTop: number }> = {
    //    half: from the middle to each post's middle, along the wall; post: a post's width along the wall
    //    low: the way through is this tall; postOut: how much wider than the wall a post is; postTop: above the wall
    // H1 token scale: a token is ~1 wide and ~1.6 tall, so a gate's way through is 1.3 x 2.1 and a door's 1.1 x 1.95
    gate: { half: 0.78, post: 0.26, low: 2.1,  postOut: 0.12, postTop: POST_EXTRA },
    door: { half: 0.65, post: 0.2,  low: 1.95, postOut: 0.04, postTop: 0 },
};
export type Opening = { hex: Hex; kind: OpeningKind; turn: number };
const DOOR_THICK = 0.06;
function openingPieces(stone: BufferGeometry[], wood: BufferGeometry[], o: Opening, dir: { x: number; z: number }, lift: number, doorOpen: number, plain: boolean, tall: number) {
    const size = OPENINGS[o.kind];
    const [x, , z] = hexToWorld(o.hex, 1);
    const top = lift + tall;
    const reach = size.half + size.post / 2;                 // from the middle to each post's outer side
    const a = { x: x - dir.x * reach, z: z - dir.z * reach };
    const b = { x: x + dir.x * reach, z: z + dir.z * reach };
    for (const side of [-1, 1]) {
        const px = x + dir.x * side * size.half, pz = z + dir.z * side * size.half;
        stone.push(boxAlong(px - dir.x, pz - dir.z, px + dir.x, pz + dir.z, size.post, WALL_THICK + size.postOut, WALL_BASE, top + (plain ? 0 : size.postTop)));
    }
    stone.push(boxAlong(a.x, a.z, b.x, b.z, 2 * reach, WALL_THICK, lift + size.low, top));
    wallRun(stone, a.x, a.z, b.x, b.z, 2 * reach, top, size.post, size.post, false, plain);   // battlements only: the lintel is the wall here
    if (o.kind !== 'door') return;
    // the door: hinged on the inner side of one post, swung `doorOpen` degrees away from the wall's line
    const width = 2 * size.half - size.post;                // the gap between the two posts
    const hinge = { x: x - dir.x * width / 2, z: z - dir.z * width / 2 };
    const turn = (doorOpen * Math.PI) / 180;
    const swing = { x: dir.x * Math.cos(turn) - dir.z * Math.sin(turn), z: dir.x * Math.sin(turn) + dir.z * Math.cos(turn) };
    wood.push(boxAlong(hinge.x, hinge.z, hinge.x + swing.x * width, hinge.z + swing.z * width, width, DOOR_THICK, lift, lift + size.low - 0.02));
}

// Where a wall's top is on a hex (a Wall torch and the old torches use it)
export const wallTop = (_hex: Hex) => WALL_TALL;

type BuiltWalls = { stone: BufferGeometry | null; wood: BufferGeometry | null; typed: { [K in keyof WallBuckets]: BufferGeometry | null } };
function buildWalls(walls: Hex[], openings: Opening[], heights: Record<string, number>, doorOpen: number, roofs: Record<string, 1>,
    wallTypes: Record<string, WallType>, look: WallLook): BuiltWalls | null {
    if (walls.length === 0 && openings.length === 0) return null;
    const WALL_TALL = look.tall;                    // H1: the wall height from Tune (shadows the default above)
    const typeOf = (hex: Hex): WallType => wallTypes[hexKey(hex)] ?? 'stone';
    const typed = emptyBuckets();
    // T10: a wall hex next to a roof hex is a house wall: a plain top the roof sits on (no battlements, no taller post)
    const underRoof = (hex: Hex) => HEX_DIRECTIONS.some((d) => roofs[hexKey({ q: hex.q + d.q, r: hex.r + d.r })]);
    const isWall = new Set(walls.map(hexKey));
    const openingAt = new Map(openings.map((o) => [hexKey(o.hex), o]));
    const pieces: BufferGeometry[] = [], wood: BufferGeometry[] = [];
    const postFace = POST_RADIUS * 0.866;                     // from a post's middle to its flat side
    for (const hex of walls) {
        const [x, , z] = hexToWorld(hex, 1);
        const lift = liftOf(heights, hex);
        const type = typeOf(hex);
        if (type !== 'stone') {
            // W2: a typed wall draws its own middle, and its half of every stretch towards a neighbour
            // (up to the nearer post of a gate or door)
            const ends: { x: number; z: number }[] = [];
            for (const d of HEX_DIRECTIONS) {
                const next = { q: hex.q + d.q, r: hex.r + d.r };
                const [nx, , nz] = hexToWorld(next, 1);
                const opening = openingAt.get(hexKey(next));
                if (isWall.has(hexKey(next))) ends.push({ x: (x + nx) / 2, z: (z + nz) / 2 });
                else if (opening) {
                    const reach = Math.hypot(nx - x, nz - z) - OPENINGS[opening.kind].half;
                    const len = Math.hypot(nx - x, nz - z);
                    ends.push({ x: x + ((nx - x) / len) * reach, z: z + ((nz - z) / len) * reach });
                }
            }
            typedWallHex(typed, type, { x, z }, ends, lift + WALL_BASE, lift + WALL_TALL, look, seedOf(hex.q, hex.r), underRoof(hex));
            continue;
        }
        // the post
        const post = POST_PIECE.clone();
        post.scale(1, lift + WALL_TALL + (underRoof(hex) ? 0 : POST_EXTRA) - WALL_BASE, 1);
        post.translate(x, WALL_BASE, z);
        pieces.push(post);
        // a wall to each stone neighbour, counted once (only the first three directions);
        // to a neighbour of another type, only this hex's half (the other half is drawn in its own type)
        for (const [i, d] of HEX_DIRECTIONS.entries()) {
            const next = { q: hex.q + d.q, r: hex.r + d.r };
            if (!isWall.has(hexKey(next))) continue;
            const [nx, , nz] = hexToWorld(next, 1);
            const top = Math.max(lift, liftOf(heights, next)) + WALL_TALL;
            const plain = underRoof(hex) || underRoof(next);
            if (typeOf(next) !== 'stone') wallRun(pieces, x, z, nx, nz, Math.hypot(nx - x, nz - z) / 2, top, postFace, 0, true, plain);
            else if (i < 3) wallRun(pieces, x, z, nx, nz, Math.hypot(nx - x, nz - z), top, postFace, postFace, true, plain);
        }
        // a wall from this post up to the nearer post of each neighbouring gate or door (every direction: they aren't walls)
        for (const d of HEX_DIRECTIONS) {
            const next = { q: hex.q + d.q, r: hex.r + d.r };
            const opening = openingAt.get(hexKey(next));
            if (!opening) continue;
            const size = OPENINGS[opening.kind];
            const [nx, , nz] = hexToWorld(next, 1);
            const top = Math.max(lift, liftOf(heights, next)) + WALL_TALL;
            wallRun(pieces, x, z, nx, nz, Math.hypot(nx - x, nz - z) - size.half, top, postFace, size.post / 2, true, underRoof(hex) || underRoof(next));
        }
    }
    // the openings: each faces along the wall it joins, or its own facing when it stands alone
    for (const opening of openings) {
        const gate = opening.hex;
        const [x, , z] = hexToWorld(gate, 1);
        const ends = HEX_DIRECTIONS.filter((d) => isWall.has(hexKey({ q: gate.q + d.q, r: gate.r + d.r })));
        let dir: { x: number; z: number };
        if (ends.length > 0) {
            const [nx, , nz] = hexToWorld({ q: gate.q + ends[0].q, r: gate.r + ends[0].r }, 1);
            const len = Math.hypot(nx - x, nz - z);
            dir = { x: (nx - x) / len, z: (nz - z) / len };
        } else {
            const angle = Math.PI / 6 - opening.turn * (Math.PI / 3);
            dir = { x: Math.cos(angle), z: -Math.sin(angle) };
        }
        // W5: a Gate in a castle or ruin wall is a gatehouse (an arch, heavy doors, taller, merlons on top)
        const castleWall = ends.some((d) => ['castle', 'ruin'].includes(typeOf({ q: gate.q + d.q, r: gate.r + d.r })));
        if (opening.kind === 'gate' && castleWall) {
            const size = OPENINGS.gate;
            gatehousePieces(typed, wood, { x, z }, dir, liftOf(heights, gate) + WALL_BASE, look, seedOf(gate.q, gate.r, 3), doorOpen, size.half + size.post / 2, 2 * size.half - size.post);
            continue;
        }
        openingPieces(pieces, wood, opening, dir, liftOf(heights, gate), doorOpen, underRoof(gate), WALL_TALL);
    }
    const joined = pieces.length > 0 ? mergeGeometries(pieces) : null;
    pieces.forEach((p) => p.dispose());
    if (joined) { joined.computeVertexNormals(); layStoneAcrossWorld(joined); }
    const merge = (list: BufferGeometry[]) => {
        if (list.length === 0) return null;
        const g = mergeGeometries(list);
        list.forEach((p) => p.dispose());
        if (g) g.computeVertexNormals();
        return g;
    };
    const doors = merge(wood);
    return { stone: joined, wood: doors, typed: { blocks: merge(typed.blocks), stakes: merge(typed.stakes), plaster: merge(typed.plaster), timber: merge(typed.timber) } };
}

// The stone picture for the walls: always on, like the wooden rim (the walls are the main thing a DM builds with)
function StoneWalls({ geometry, onClick }: { geometry: BufferGeometry; onClick: (e: ThreeEvent<MouseEvent>) => void }) {
    const stone = useTexture(filesFor('wall', 'wall')) as Record<string, Texture>;
    useMemo(() => prepare(stone), [stone]);
    return (
        <mesh geometry={geometry} castShadow receiveShadow onPointerDown={(e) => e.stopPropagation()} onClick={onClick}>
            <meshPhysicalMaterial {...pictures(stone, 'wall')} color="white" roughness={1} onBeforeCompile={paintStone} />
        </mesh>
    );
}

const NO_ROOFS: Record<string, 1> = {};
const NO_TYPES: Record<string, WallType> = {};
function Walls({ walls, features, roofs = NO_ROOFS, wallTypes = NO_TYPES, heights, onHexClick }: { walls: Hex[]; features?: Record<string, Feature>; roofs?: Record<string, 1>; wallTypes?: Record<string, WallType>; heights: Record<string, number>; onHexClick: TerrainProps['onHexClick'] }) {
    const tune = useTune();
    const doors = tune['Doors'];
    const look = tune['Walls'];
    // the gates and doors, and the way each one faces (its saved turn) for one with no wall beside it.
    // As one text, so painting elsewhere (a new features object, same openings) doesn't rebuild the walls.
    const openingKeys = useMemo(() => Object.entries(features ?? {}).filter(([, f]) => f.kind === 'gate' || f.kind === 'door')
        .map(([k, f]) => `${k}:${f.kind}:${f.turn ?? 0}`).join(' '), [features]);
    const built = useMemo(() => {
        const openings: Opening[] = [];
        for (const entry of openingKeys ? openingKeys.split(' ') : []) {
            const [key, kind, turn] = entry.split(':');
            const hex = hexFromKey(key);
            if (hex) openings.push({ hex, kind: kind as OpeningKind, turn: Number(turn) });
        }
        return buildWalls(walls, openings, heights, doors.open, roofs, wallTypes, look);
    }, [walls, openingKeys, heights, doors.open, roofs, wallTypes, look.stone, look.stoneTint, look.mortar, look.castleThick, look.courseHigh, look.plaster, look.gateHigh, look.iron, look.tall]);   // eslint-disable-line react-hooks/exhaustive-deps
    useEffect(() => () => { built?.stone?.dispose(); built?.wood?.dispose(); Object.values(built?.typed ?? {}).forEach((g) => g?.dispose()); }, [built]);   // free the old shapes
    const moss = useMemo(() => mossShader(look.moss, look.mossAmount), [look.moss, look.mossAmount]);
    const mossKey = `${look.moss}:${look.mossAmount}`;
    if (!built) return null;
    const geometry = built.stone;
    // which hex was clicked: step a hair back inside the wall from where the click landed
    const onClick = (e: ThreeEvent<MouseEvent>) => {
        const n = e.face?.normal;
        const hex = worldToHex(e.point.x - (n?.x ?? 0) * 0.05, e.point.z - (n?.z ?? 0) * 0.05);
        e.stopPropagation();
        onHexClick(hex, e);
    };
    const plain = geometry && (
        <mesh geometry={geometry} castShadow receiveShadow onPointerDown={(e) => e.stopPropagation()} onClick={onClick}>
            <meshPhysicalMaterial color={look.plainStone} roughness={1} onBeforeCompile={paintStone} />
        </mesh>
    );
    const typedMesh = (g: BufferGeometry | null, material: React.ReactNode) => g && (
        <mesh geometry={g} castShadow receiveShadow onPointerDown={(e) => e.stopPropagation()} onClick={onClick}>{material}</mesh>
    );
    return (
        <>
            {geometry && plain && (
                <Fallback plain={plain}>
                    <Suspense fallback={plain}><StoneWalls geometry={geometry} onClick={onClick} /></Suspense>
                </Fallback>
            )}
            {/* W2: the other wall types (wallKinds.ts): stone blocks with their own shades and moss, stakes, plaster, timber */}
            {/* W3: with Tune -> Walls -> pictures on, the stone blocks get the rock surface and the wood its planks */}
            {typedMesh(built.typed.blocks, <PictureMaterial set="surfaces/rock" color="#ffffff" vertexColors boost={look.pictureBoost} pictures={look.pictures} onBeforeCompile={moss} shaderKey={mossKey} />)}
            {typedMesh(built.typed.stakes, <PictureMaterial set="wood/dark-planks" color={look.wood} boost={look.pictureBoost} pictures={look.pictures} roughness={look.stakeRough} onBeforeCompile={moss} shaderKey={mossKey} />)}
            {typedMesh(built.typed.plaster, <meshStandardMaterial color={look.plaster} roughness={look.plasterRough} />)}
            {typedMesh(built.typed.timber, <PictureMaterial set="wood/dark-planks" color={look.timber} boost={look.pictureBoost} pictures={look.pictures} roughness={look.woodRough} />)}
            {/* the wooden doors (T10.2), standing open */}
            {built.wood && (
                <mesh geometry={built.wood} castShadow receiveShadow onPointerDown={(e) => e.stopPropagation()} onClick={onClick}>
                    <PictureMaterial set="wood/medieval" color={doors.wood} boost={look.pictureBoost} pictures={look.pictures} roughness={look.woodRough} />
                </mesh>
            )}
        </>
    );
}


function LibrarySurfaceTiles({ surface, hexes, limit, raised, stretch }: {
    surface: string;
    hexes: Hex[];
    limit: number;
    raised: (hex: Hex) => [number, number, number];
    stretch: (hex: Hex) => [number, number, number];
}) {
    const look = surfaceLook(surface);
    const body = (pictures: Pictures) => (
        <Instances limit={limit} receiveShadow>
            <cylinderGeometry args={[1, 1, TILE_HEIGHT, 6]} />
            <meshPhysicalMaterial {...(pictures ? { map: pictures.color, normalMap: pictures.normal, roughnessMap: pictures.rough } : {})} color={pictures ? 'white' : look.flat} roughness={1} onBeforeCompile={paintTiles} />
            {hexes.map((hex) => (
                <Instance key={hexKey(hex)} position={raised(hex)} scale={stretch(hex)} rotation={[0, turnFor(hex, surface), 0]} />
            ))}
        </Instances>
    );
    if (!USE_TEXTURES) return body(null);
    return (
        <Suspense fallback={body(null)}>
            <LibrarySurfacePictures surface={surface}>{body}</LibrarySurfacePictures>
        </Suspense>
    );
}

function LibrarySurfacePictures({ surface, children }: { surface: string; children: (pictures: Pictures) => ReactNode }) {
    const graphics = useGraphics();
    const folder = surfaceSet(surface).folder;
    const urls = {
        color: textureUrl(folder, 'color', graphics.textureQuality),
        normal: textureUrl(folder, 'normal', graphics.textureQuality),
        rough: textureUrl(folder, 'rough', graphics.textureQuality),
    };
    const tex = useTexture(urls) as { color: Texture; normal: Texture; rough: Texture };
    useMemo(() => {
        tex.color.colorSpace = SRGBColorSpace;
        for (const picture of Object.values(tex)) {
            picture.anisotropy = 16;
            picture.wrapS = picture.wrapT = RepeatWrapping;
            picture.needsUpdate = true;
        }
    }, [tex]);
    return children(tex);
}

// Everything on the grid. tex = the loaded pictures, or null for plain colours (same shapes either way).
function BoardHexes({ hexes, terrain, surfaces, heights, cliffs, features, roofs, wallTypes, onHexClick, tex }: TerrainProps & { tex: Pictures }) {
    const tune = useTune();
    const ice = tune['Ice'], pieces = tune['Pieces'];
    setGroundColours({ water: tune['Water'], ice, natural: tune['Natural'] });   // the water and ice shaders' colours (Tune.tsx)
    const sorted = useMemo(() => sortHexes(hexes, terrain, surfaces), [hexes, terrain, surfaces]);
    const depths = useMemo(() => waterDepths(sorted.water), [sorted.water]);
    const waterGroups = useMemo(() => groupWater(sorted.water, depths), [sorted.water, depths]);
    const at = (hex: Hex, y: number): [number, number, number] => { const [x, , z] = hexToWorld(hex, 1); return [x, y + liftOf(heights, hex), z]; };
    // a raised tile is the same hex column, stretched upwards (its bottom stays on the table)
    const raised = (hex: Hex): [number, number, number] => { const [x, , z] = hexToWorld(hex, 1); const l = liftOf(heights, hex); return [x, l / 2, z]; };
    const stretch = (hex: Hex): [number, number, number] => [1, (TILE_HEIGHT + liftOf(heights, hex)) / TILE_HEIGHT, 1];
    // (clicks on tiles, water and rocks are caught by the one invisible sheet over the board: HoverLayer in TablePage)

    // Every batch below is keyed by the board's size too. A batch (Instances) keeps the room it was first given (limit),
    // and on a page refresh the board first draws at the default size, before the scene has loaded: a bigger board
    // then didn't fit, and its tiles never showed. A new size now builds the batches fresh.
    const size = hexes.length;
    return (
        <>
            {/* the surfaces: one batch per kind of ground */}
            {SURFACES.map((s) => sorted.tiles[s].length > 0 && (
                <Instances key={`${s}:${size}`} limit={hexes.length} receiveShadow>
                    <cylinderGeometry args={[1, 1, TILE_HEIGHT, 6]} />
                    <meshPhysicalMaterial {...pictures(tex, s)} color={tex ? 'white' : SURFACE_LOOK[s].flat} roughness={1} onBeforeCompile={paintTiles} />
                    {sorted.tiles[s].map((hex) => (
                        <Instance key={hexKey(hex)} position={raised(hex)} scale={stretch(hex)} rotation={[0, turnFor(hex, s), 0]} />
                    ))}
                </Instances>
            ))}
            {Object.entries(sorted.tiles).filter(([s, list]) => list.length > 0 && !isCoreSurface(s)).map(([s, list]) => (
                <LibrarySurfaceTiles key={`${s}:${size}`} surface={s} hexes={list} limit={hexes.length} raised={raised} stretch={stretch} />
            ))}

            {/* walls: one joined stone mass standing up from the board */}
            <Walls walls={sorted.walls} features={features} roofs={roofs} wallTypes={wallTypes} heights={heights} onHexClick={onHexClick} />
            <CliffFaces hexes={hexes} heights={heights} cliffs={cliffs} />

            {/* water: custom water in place of the ground, a little lower, with moving ripples; clear by the shore with
                foam, darker further out (waterLookFor in boardLooks.ts). One batch per depth. */}
            {waterGroups.map(({ key, look, hexes: level }) => (
                <Instances key={`${key}:${size}`} limit={hexes.length} receiveShadow>
                    <cylinderGeometry args={[1, 1, TILE_HEIGHT, 6]} />
                    {/* custom water (T2): colour, depth and foam from waterLookFor in boardLooks.ts; its shine from 'Water' in Tune.tsx */}
                    <meshPhysicalMaterial roughness={tune['Water'].roughness} clearcoat={tune['Water'].coat} clearcoatRoughness={tune['Water'].coatRough} transparent onBeforeCompile={look} />
                    {level.map((hex) => (
                        <Instance key={hexKey(hex)} position={at(hex, -0.04)} rotation={[0, Math.PI / 6, 0]} />
                    ))}
                </Instances>
            ))}

            {/* ice: a thin, shiny, see-through layer over whatever ground is underneath */}
            {sorted.ice.length > 0 && (
                <Instances key={`ice:${size}`} limit={hexes.length} receiveShadow>
                    <cylinderGeometry args={[0.97, 0.97, 0.02, 6]} />
                    <meshPhysicalMaterial color={ice.color} roughness={ice.roughness}
                        transparent opacity={ice.opacity} depthWrite={false} clearcoat={ice.coat} clearcoatRoughness={ice.coatRough} onBeforeCompile={iceLook} />
                    {sorted.ice.map((hex) => (
                        <Instance key={hexKey(hex)} position={at(hex, 0.11)} rotation={[0, turnFor(hex, 'rock'), 0]} />
                    ))}
                </Instances>
            )}

            {/* rough ground: small rocks scattered on top of the ground (clicks go through them to the hex) */}
            {sorted.rough.length > 0 && (
                <Instances key={`rocks:${size}`} limit={hexes.length * ROCKS_PER_HEX} castShadow receiveShadow raycast={() => null}>
                    <dodecahedronGeometry args={[1, 0]} />
                    <meshPhysicalMaterial {...pictures(tex, 'rock')} color={tex ? 'white' : pieces.stone} roughness={1} onBeforeCompile={paintStone} />
                    {sorted.rough.flatMap((hex) => {
                        const [cx, , cz] = hexToWorld(hex, 1);
                        return Array.from({ length: ROCKS_PER_HEX }, (_, i) => {
                            const angle = fixedRandom(hex, i) * Math.PI * 2;
                            const out = Math.sqrt(fixedRandom(hex, i + 10)) * 0.7;      // spread evenly inside the hex
                            const size = 0.07 + fixedRandom(hex, i + 20) * 0.11;
                            return (
                                <Instance key={`${hexKey(hex)}-${i}`}
                                    position={[cx + Math.cos(angle) * out, 0.1 + liftOf(heights, hex) + size * 0.4, cz + Math.sin(angle) * out]}
                                    rotation={[fixedRandom(hex, i + 30) * 6, fixedRandom(hex, i + 40) * 6, 0]}
                                    scale={[size, size * 0.7, size]} />                       // a bit flattened, like real stones
                            );
                        });
                    })}
                </Instances>
            )}
        </>
    );
}

function TexturedHexes(props: TerrainProps) {
    const tex = useTexture(BOARD_FILES) as Record<string, Texture>;
    useMemo(() => prepare(tex), [tex]);
    return <BoardHexes {...props} tex={tex} />;
}

// The Natural style (T3): the blended ground (TableNatural.tsx), with the walls standing on it as in Tiles
function NaturalBoard(props: TerrainProps) {
    const { hexes, terrain, surfaces, heights, onHexClick } = props;
    const walls = useMemo(() => sortHexes(hexes, terrain, surfaces).walls, [hexes, terrain, surfaces]);
    const radius = props.radius ?? radiusOfHexes(hexes);
    return (
        <>
            <NaturalGround hexes={hexes} terrain={terrain} surfaces={surfaces} heights={heights} cliffs={props.cliffs} radius={radius} frame={props.frame} />
            <Walls walls={walls} features={props.features} roofs={props.roofs} wallTypes={props.wallTypes} heights={heights} onHexClick={onHexClick} />
            <CliffFaces hexes={hexes} heights={heights} cliffs={props.cliffs} />
        </>
    );
}

// What TablePage uses: pictures when they're ready, plain colours until then (or if they fail).
// Natural boards show the plain tiles while their pictures load (or if they fail), then the blended ground.
export function Terrain(props: TerrainProps) {
    const plain = <BoardHexes {...props} tex={null} />;
    if (props.style === 'natural') {
        return (
            <Fallback plain={plain}>
                <Suspense fallback={plain}>
                    <NaturalBoard {...props} />
                </Suspense>
            </Fallback>
        );
    }
    if (!USE_TEXTURES) return plain;
    return (
        <Fallback plain={plain}>
            <Suspense fallback={plain}>
                <TexturedHexes {...props} />
            </Suspense>
        </Fallback>
    );
}

// ---- the tabletop and the wooden rim ----

// A flat hexagon outline, corners pointing the same way as the board's own outline
function hexOutline(radius: number) {
    const s = new Shape();
    for (let k = 0; k < 6; k++) {
        const a = Math.PI / 6 + (k * Math.PI) / 3;          // 30°, 90°, 150°...
        const x = radius * Math.cos(a), y = radius * Math.sin(a);
        if (k === 0) s.moveTo(x, y); else s.lineTo(x, y);
    }
    return s;
}

// A flat rectangle outline. The rim is drawn lying down (turned -90° about x), which flips the shape's y: a spot
// z into the world is -z in the shape, so the far and near sides swap here.
function boxOutline(minX: number, maxX: number, minZ: number, maxZ: number) {
    const s = new Shape();
    s.moveTo(minX, -maxZ); s.lineTo(maxX, -maxZ); s.lineTo(maxX, -minZ); s.lineTo(minX, -minZ); s.closePath();
    return s;
}

// The wooden frame around a board, 0.4 tall: the board's outline cut out of a bigger one.
// A hexagon board gets a six-sided frame; a rect or square board a four-sided one that runs straight along its
// stepped sides (Gabriel, 2026-11-30).
function rimGeometry(radius: number, box: BoardFrame['box']) {
    const wood = box ? boxOutline(box.minX - RIM_WOOD, box.maxX + RIM_WOOD, box.minZ - RIM_WOOD, box.maxZ + RIM_WOOD) : hexOutline(rimOuter(radius));
    wood.holes.push(box ? boxOutline(box.minX, box.maxX, box.minZ, box.maxZ) : hexOutline(rimInner(radius)));       // cut the middle out
    return new ExtrudeGeometry(wood, { depth: 0.4, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.05, bevelSegments: 2 });
}
function useRim(radius: number, frame?: BoardFrame) {
    const box = frame?.box ?? null;
    const geometry = useMemo(() => rimGeometry(radius, box), [radius, box]);
    useEffect(() => () => { geometry.dispose(); }, [geometry]);
    return geometry;
}

type TabletopProps = { wood: string; surface: string; felt?: boolean; radius: number; frame?: BoardFrame };   // felt: false when the room's table is showing   // plain colours (from CSS) for before the pictures load

// The felt tabletop with its picture (only when USE_TEXTURES is on)
function FeltTabletop() {
    const table = useTune()['Table'];
    const felt = useTexture(filesFor('felt', 'felt')) as Record<string, Texture>;
    useMemo(() => prepare(felt, 40), [felt]);     // felt: a fine weave, tiled many times
    return (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.12, 0]} receiveShadow>
            <planeGeometry args={[200, 200]} />
            <meshPhysicalMaterial color={backgroundColor} metalness={table.feltPictureShine} roughness={table.feltPictureRough} clearcoat={table.feltPictureCoat} clearcoatRoughness={table.feltPictureCoatRough} />
        </mesh>
    );
}

// The wooden rim always uses its wood picture (owner's call: the grain looks good); the tabletop only when USE_TEXTURES is on
function TexturedTabletop({ surface, felt = true, radius, frame }: { surface: string; felt?: boolean; radius: number; frame?: BoardFrame }) {
    const table = useTune()['Table'];
    const rim = useRim(radius, frame);
    const wood = useTexture(filesFor('wood', 'wood')) as Record<string, Texture>;
    useMemo(() => prepare(wood, 0.25), [wood]);   // the rim's shape is in world units, so shrink the tiling
    return (
        <>
            {!felt ? null : USE_TEXTURES ? <FeltTabletop /> : (
                <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.12, 0]} receiveShadow>
                    <planeGeometry args={[200, 200]} />
                    <meshStandardMaterial color={surface} roughness={table.feltRough} />
                </mesh>
            )}
            <mesh geometry={rim} rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.1, 0]} castShadow receiveShadow>
                {/* color darkens the pale pine picture to a warm stained wood (white = the picture as it is) */}
                <meshPhysicalMaterial {...pictures(wood, 'wood')} color={table.rimStain} roughness={table.rimRough} clearcoat={table.rimCoat} clearcoatRoughness={table.rimCoatRough} />
            </mesh>
        </>
    );
}

function PlainTabletop({ wood, surface, felt = true, radius, frame }: TabletopProps) {
    const table = useTune()['Table'];
    const rim = useRim(radius, frame);
    return (
        <>
            <mesh visible={felt} rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.12, 0]} receiveShadow>
                <planeGeometry args={[200, 200]} />
                <meshStandardMaterial color={surface} roughness={table.feltRough} />
            </mesh>
            <mesh geometry={rim} rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.1, 0]} castShadow receiveShadow>
                <meshPhysicalMaterial color={wood} roughness={table.plainRimRough} clearcoat={table.plainRimCoat} clearcoatRoughness={table.plainRimCoatRough} />
            </mesh>
        </>
    );
}

// What TablePage uses: the felt tabletop and the wooden rim, plain colours until the pictures are ready
export function Tabletop(props: TabletopProps) {
    const plain = <PlainTabletop {...props} />;
    return (
        <Fallback plain={plain}>
            <Suspense fallback={plain}>
                <TexturedTabletop surface={props.surface} felt={props.felt} radius={props.radius} frame={props.frame} />
            </Suspense>
        </Fallback>
    );
}
