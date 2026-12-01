// Buildings, drawn as houses (rework R2, spec: docs/specs/real-terrain-t10.md). A building is one object whose hexes
// each have a part (rules: buildings.ts): its wall hexes form a ring around its floor, with one door hex in the ring.
// The house is built in code over that ring:
//   - plaster walls running from the middle of each wall hex to the next, with dark timber: a post where they meet, a
//     beam along the top, one along the middle, and a sill at the foot
//   - a glowing window in every stretch of wall that has room for one
//   - the doorway: the wall stops either side of the door hex's middle, a lintel over the gap, a wooden door standing open
//   - a stone chimney on one wall hex, standing up through the roof
// The roof is the same sloped roof as the Roof brush's (Roofs.tsx), over the floor hexes: BoardCanvas hands those in
// with the painted ones, so it fades the same way while a token is inside.
// Every colour and size: the 'Houses' group in Tune.tsx (the door's wood and how far it's open: 'Doors').
// Later, a building can use one of Gabriel's Eclipse models instead; the rules don't change (they only know parts).
import { useEffect, useMemo } from 'react'
import { type ThreeEvent } from '@react-three/fiber'
import { BoxGeometry, Color, type BufferGeometry } from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { type Hex, type Feature, hexKey, hexFromKey, buildingParts, HEX_DIRECTIONS } from '@tenebris/rules/board'
import { hexToWorld, worldToHex, liftOf } from '../ground/hexMath.ts'
import { WALL_TALL } from '../ground/TableScenery.tsx'
import { useTune } from '../Tune.tsx'
import { PictureMaterial } from '../ground/wallMaterials.tsx'

type Point = { x: number; z: number };
type HouseLook = { wallThick: number; doorWide: number; doorHigh: number; windowWide: number; windowHigh: number; windowLow: number; chimneyHigh: number; beam: number };
type Pieces = { plaster: BufferGeometry[]; timber: BufferGeometry[]; glass: BufferGeometry[]; wood: BufferGeometry[]; stone: BufferGeometry[] };

const FLOOR = -0.1;                 // walls start where every hex's bottom is, so no gap shows under them

// A box from y0 to y1, `long` along the line from a to b, `thick` across it, centred at `at` (0..1) of the way
function boxAlong(a: Point, b: Point, long: number, thick: number, y0: number, y1: number, at = 0.5) {
    const g = new BoxGeometry(long, y1 - y0, thick).toNonIndexed();
    g.rotateY(-Math.atan2(b.z - a.z, b.x - a.x));
    g.translate(a.x + (b.x - a.x) * at, (y0 + y1) / 2, a.z + (b.z - a.z) * at);
    return g;
}
const along = (a: Point, b: Point, d: number): Point => {
    const len = Math.hypot(b.x - a.x, b.z - a.z) || 1;
    return { x: a.x + ((b.x - a.x) / len) * d, z: a.z + ((b.z - a.z) / len) * d };
};

// One stretch of plain wall from a to b: plaster, timber beams, and a window if there's room
function wallStretch(p: Pieces, a: Point, b: Point, base: number, top: number, look: HouseLook, window: boolean) {
    const long = Math.hypot(b.x - a.x, b.z - a.z);
    if (long < 0.01) return;
    const t = look.wallThick;
    const winLow = base + look.windowLow, winHigh = winLow + look.windowHigh;
    if (window && long > look.windowWide + 0.4) {
        // plaster around the window: below, above, and the two sides
        const side = (long - look.windowWide) / 2;
        p.plaster.push(boxAlong(a, b, long, t, base, winLow));
        p.plaster.push(boxAlong(a, b, long, t, winHigh, top));
        p.plaster.push(boxAlong(a, b, side, t, winLow, winHigh, side / 2 / long));
        p.plaster.push(boxAlong(a, b, side, t, winLow, winHigh, 1 - side / 2 / long));
        p.glass.push(boxAlong(a, b, look.windowWide, t * 0.6, winLow, winHigh));                      // the lit window
        p.timber.push(boxAlong(a, b, look.windowWide + 0.08, t + 0.03, winLow - 0.05, winLow));       // its sill
    } else {
        p.plaster.push(boxAlong(a, b, long, t, base, top));
    }
    // timber: a beam along the top, one along the middle (under the window), and a sill at the foot
    const beam = look.beam;
    p.timber.push(boxAlong(a, b, long, t + 0.03, top - beam, top));
    p.timber.push(boxAlong(a, b, long, t + 0.03, base + look.windowLow - 0.12 - beam, base + look.windowLow - 0.12));
    p.timber.push(boxAlong(a, b, long, t + 0.03, base, base + beam));
}

function buildHouse(origin: Hex, feature: Feature, heights: Record<string, number>, look: HouseLook, doorOpen: number): Pieces {
    const p: Pieces = { plaster: [], timber: [], glass: [], wood: [], stone: [] };
    const parts = buildingParts(origin, feature);
    if (parts.length === 0) return p;
    const base = Math.max(...parts.map((c) => liftOf(heights, c.hex))) + FLOOR;
    const top = base - FLOOR + WALL_TALL;                           // the same height as the walls, so the roof sits on it
    const ring = new Map(parts.filter((c) => c.part !== 'floor').map((c) => [hexKey(c.hex), c]));
    const centre = (h: Hex): Point => { const [x, , z] = hexToWorld(h, 1); return { x, z }; };
    // each pair of neighbouring ring hexes (wall or door) is one stretch of wall, counted once
    const done = new Set<string>();
    for (const [key, cell] of ring) {
        const a = centre(cell.hex);
        // a timber post where the stretches meet (not in the doorway)
        if (cell.part === 'wall') p.timber.push(boxAlong(a, { x: a.x + 1, z: a.z }, look.wallThick + 0.06, look.wallThick + 0.06, base, top));
        for (const d of HEX_DIRECTIONS) {
            const nextHex = { q: cell.hex.q + d.q, r: cell.hex.r + d.r };
            const nextKey = hexKey(nextHex);
            const next = ring.get(nextKey);
            if (!next || done.has(`${nextKey}|${key}`)) continue;
            done.add(`${key}|${nextKey}`);
            const b = centre(next.hex);
            if (cell.part === 'door' || next.part === 'door') {
                // towards the doorway: wall up to the gap, then a lintel over the gap's half to the door's middle
                const [wallEnd, doorEnd] = cell.part === 'door' ? [b, a] : [a, b];
                const length = Math.hypot(doorEnd.x - wallEnd.x, doorEnd.z - wallEnd.z);
                const jamb = along(wallEnd, doorEnd, length - look.doorWide / 2);
                wallStretch(p, wallEnd, jamb, base, top, look, false);
                p.plaster.push(boxAlong(jamb, doorEnd, look.doorWide / 2, look.wallThick, base + look.doorHigh, top));
                p.timber.push(boxAlong(jamb, doorEnd, look.doorWide / 2 + 0.04, look.wallThick + 0.04, base + look.doorHigh - 0.08, base + look.doorHigh));
                p.timber.push(boxAlong(jamb, { x: jamb.x + 1, z: jamb.z }, 0.1, look.wallThick + 0.05, base, base + look.doorHigh));   // the door post
                continue;
            }
            wallStretch(p, a, b, base, top, look, true);
        }
    }
    // the door itself: hinged on one side of the gap, standing open
    const door = parts.find((c) => c.part === 'door');
    if (door) {
        const d = centre(door.hex);
        const sides = HEX_DIRECTIONS.map((dir) => ring.get(hexKey({ q: door.hex.q + dir.q, r: door.hex.r + dir.r }))).filter(Boolean);
        if (sides[0]) {
            const from = centre(sides[0]!.hex);
            const hinge = along(d, from, look.doorWide / 2);
            const len = Math.hypot(d.x - hinge.x, d.z - hinge.z) || 1;
            const dir = { x: (d.x - hinge.x) / len, z: (d.z - hinge.z) / len };
            const turn = (doorOpen * Math.PI) / 180;
            const swing = { x: dir.x * Math.cos(turn) - dir.z * Math.sin(turn), z: dir.x * Math.sin(turn) + dir.z * Math.cos(turn) };
            const end = { x: hinge.x + swing.x * look.doorWide, z: hinge.z + swing.z * look.doorWide };
            p.wood.push(boxAlong(hinge, end, look.doorWide, 0.06, base, base + look.doorHigh - 0.04));
        }
    }
    // the chimney: on the first wall hex, up through the roof
    const chimneyAt = parts.find((c) => c.part === 'wall');
    if (chimneyAt) {
        const c = centre(chimneyAt.hex);
        p.stone.push(boxAlong(c, { x: c.x + 1, z: c.z }, 0.36, 0.36, top - 0.2, top + look.chimneyHigh));
    }
    return p;
}

const joined = (list: BufferGeometry[]) => {
    if (list.length === 0) return null;
    const g = mergeGeometries(list);
    list.forEach((x) => x.dispose());
    if (g) g.computeVertexNormals();
    return g;
};

// One building as a house
function House({ origin, feature, heights, onHexClick }: { origin: Hex; feature: Feature; heights: Record<string, number>; onHexClick: (hex: Hex, e: ThreeEvent<MouseEvent>) => void }) {
    const tune = useTune();
    const look = tune['Houses'];
    const doors = tune['Doors'];
    const walls = tune['Walls'];
    const shapes = useMemo(() => {
        const p = buildHouse(origin, feature, heights, look, doors.open);
        return { plaster: joined(p.plaster), timber: joined(p.timber), glass: joined(p.glass), wood: joined(p.wood), stone: joined(p.stone) };
    }, [origin, feature, heights, look.wallThick, look.doorWide, look.doorHigh, look.windowWide, look.windowHigh, look.windowLow, look.chimneyHigh, look.beam, doors.open]);   // eslint-disable-line react-hooks/exhaustive-deps
    useEffect(() => () => Object.values(shapes).forEach((g) => g?.dispose()), [shapes]);
    const glow = useMemo(() => new Color(look.windowGlow).multiplyScalar(look.glowStrength), [look.windowGlow, look.glowStrength]);
    // a click on any part of the house clicks the hex under that spot (so Select and Delete pick the building)
    const onClick = (e: ThreeEvent<MouseEvent>) => {
        e.stopPropagation();
        onHexClick(worldToHex(e.point.x, e.point.z), e);
    };
    const mesh = (g: BufferGeometry | null, material: React.ReactNode, key: string) => g && (
        <mesh key={key} geometry={g} castShadow receiveShadow onPointerDown={(e) => e.stopPropagation()} onClick={onClick}>{material}</mesh>
    );
    return (
        <>
            {mesh(shapes.plaster, <meshStandardMaterial color={look.plaster} roughness={0.95} />, 'plaster')}
            {mesh(shapes.timber, <PictureMaterial set="wood/dark-planks" color={look.timber} boost={walls.pictureBoost} pictures={walls.pictures} roughness={0.85} />, 'timber')}
            {mesh(shapes.glass, <meshStandardMaterial color={look.windowGlow} emissive={glow} toneMapped={false} />, 'glass')}
            {mesh(shapes.wood, <PictureMaterial set="wood/medieval" color={doors.wood} boost={walls.pictureBoost} pictures={walls.pictures} roughness={0.85} />, 'wood')}
            {mesh(shapes.stone, <meshStandardMaterial color={look.chimney} roughness={1} />, 'stone')}
        </>
    );
}

// Every building on the board, as a house
export function Houses({ features, heights, onHexClick }: { features: Record<string, Feature>; heights: Record<string, number>; onHexClick: (hex: Hex, e: ThreeEvent<MouseEvent>) => void }) {
    const buildings = useMemo(() => Object.entries(features).filter(([, f]) => f.kind === 'building')
        .map(([key, f]) => ({ key, origin: hexFromKey(key), feature: f })).filter((b) => b.origin), [features]);
    return <>{buildings.map((b) => <House key={`${b.key}:${b.feature.building}:${b.feature.turn ?? 0}`} origin={b.origin!} feature={b.feature} heights={heights} onHexClick={onHexClick} />)}</>;
}

// The floor hexes of every building, as roof marks: BoardCanvas adds them to the painted roofs, so each house gets the
// sloped roof that fades while a token is inside
export function buildingRoofs(features: Record<string, Feature>): Record<string, 1> {
    const out: Record<string, 1> = {};
    for (const [key, feature] of Object.entries(features)) {
        if (feature.kind !== 'building') continue;
        const origin = hexFromKey(key);
        if (!origin) continue;
        for (const { hex, part } of buildingParts(origin, feature)) if (part === 'floor') out[hexKey(hex)] = 1;
    }
    return out;
}
