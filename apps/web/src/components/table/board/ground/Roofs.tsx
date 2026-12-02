// T10 roofs (spec: docs/specs/real-terrain-t10.md): one roof over each joined patch of hexes marked with the Roof brush.
// The roof is sloped on every side (a hip roof): every point on it is higher the further it is from the patch's edge,
// so any shape rises to a ridge by itself, and a long house gets a long ridge. At the edge it sits on the walls
// (their top, WALL_TALL) and hangs out over them a little (the eaves).
// Built in code: each roof hex is 12 thin triangles around its middle; a point shared by two hexes gets the same
// height from both, so the patch is one unbroken surface. Its colour and shape: the 'Roofs' group in Tune.tsx.
// T10.4: each patch fades to see-through while a token stands under it (for everyone: fog of war still hides what a
// player can't see), and in the Map Editor while a paint tool is on, so the DM can paint inside. An empty roof is
// otherwise solid, in the editor too (Gabriel, 2026-12-01).
// Looks only: no rule reads roofs, and clicks go through it (the DM paints and picks inside).
import { useEffect, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { BufferAttribute, BufferGeometry, DoubleSide, type MeshStandardMaterial } from 'three'
import { type Hex, hexKey, hexFromKey } from '@tenebris/rules/board'
import { hexToWorld, worldToHex, liftOf } from './hexMath.ts'
import { useTune } from '../Tune.tsx'

type RoofShape = { slope: number; maxRise: number; overhang: number; eaveDrop: number; eaveLift: number };
type Point = { x: number; z: number };

const SQRT3 = Math.sqrt(3);
const keyOf = (p: Point) => `${p.x.toFixed(3)},${p.z.toFixed(3)}`;
// corner k of a flat-top hex (k = 0..5), and the middle of the side between corner k and corner k + 1
const cornerOf = (c: Point, k: number): Point => ({ x: c.x + Math.cos((k * Math.PI) / 3), z: c.z + Math.sin((k * Math.PI) / 3) });
const sideDir = (k: number): Point => ({ x: Math.cos(Math.PI / 6 + (k * Math.PI) / 3), z: Math.sin(Math.PI / 6 + (k * Math.PI) / 3) });

// How far point p is from the segment a-b
function distToSegment(p: Point, a: Point, b: Point) {
    const dx = b.x - a.x, dz = b.z - a.z;
    const t = Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.z - a.z) * dz) / (dx * dx + dz * dz)));
    return Math.hypot(p.x - (a.x + t * dx), p.z - (a.z + t * dz));
}

// The joined patches of roof hexes (neighbours touch)
function patchesOf(roofs: Record<string, 1>): Hex[][] {
    const seen = new Set<string>(), out: Hex[][] = [];
    for (const start of Object.keys(roofs)) {
        if (seen.has(start)) continue;
        const patch: Hex[] = [], queue = [start];
        seen.add(start);
        while (queue.length > 0) {
            const hex = hexFromKey(queue.pop()!);
            if (!hex) continue;
            patch.push(hex);
            const [cx, , cz] = hexToWorld(hex, 1);
            for (let k = 0; k < 6; k++) {
                const d = sideDir(k);
                const next = hexKey(worldToHex(cx + d.x * SQRT3, cz + d.z * SQRT3));
                if (roofs[next] && !seen.has(next)) { seen.add(next); queue.push(next); }
            }
        }
        out.push(patch);
    }
    return out;
}

// One roof per patch: its shape, and the hexes it covers (to know when a token is under it)
type RoofPatch = { keys: Set<string>; geometry: BufferGeometry };

function buildRoofs(roofs: Record<string, 1>, heights: Record<string, number>, top: number, shape: RoofShape): RoofPatch[] {
    const out: RoofPatch[] = [];
    for (const patch of patchesOf(roofs)) {
        const positions: number[] = [];
        const base = Math.max(...patch.map((h) => liftOf(heights, h))) + top + shape.eaveLift;   // the walls' top, on the highest hex
        // the patch's edge: every side whose neighbour is not a roof hex, with the way out of the patch
        const edges: { a: Point; b: Point; out: Point }[] = [];
        for (const hex of patch) {
            const [cx, , cz] = hexToWorld(hex, 1);
            for (let k = 0; k < 6; k++) {
                const d = sideDir(k);
                if (roofs[hexKey(worldToHex(cx + d.x * SQRT3, cz + d.z * SQRT3))]) continue;
                edges.push({ a: cornerOf({ x: cx, z: cz }, k), b: cornerOf({ x: cx, z: cz }, k + 1), out: d });
            }
        }
        // points on the edge are pushed outwards (the eaves): which way, from the edges they touch
        const outward = new Map<string, Point[]>();
        const addOut = (p: Point, n: Point) => { const list = outward.get(keyOf(p)) ?? []; list.push(n); outward.set(keyOf(p), list); };
        for (const e of edges) {
            addOut(e.a, e.out); addOut(e.b, e.out);
            addOut({ x: (e.a.x + e.b.x) / 2, z: (e.a.z + e.b.z) / 2 }, e.out);
        }
        // where a point of the roof ends up: x, y, z
        const place = (p: Point): [number, number, number] => {
            const normals = outward.get(keyOf(p));
            if (normals) {
                let sx = 0, sz = 0;
                for (const n of normals) { sx += n.x; sz += n.z; }
                const len = Math.hypot(sx, sz) || 1;
                const dir = { x: sx / len, z: sz / len };
                const reach = shape.overhang / Math.max(0.5, dir.x * normals[0].x + dir.z * normals[0].z);   // eaves stay parallel at corners
                return [p.x + dir.x * reach, base - shape.eaveDrop, p.z + dir.z * reach];
            }
            let dist = Infinity;
            for (const e of edges) dist = Math.min(dist, distToSegment(p, e.a, e.b));
            return [p.x, base + Math.min(shape.maxRise, dist * shape.slope), p.z];
        };
        // 12 triangles per hex: its middle to each corner and side middle, in turn
        for (const hex of patch) {
            const [cx, , cz] = hexToWorld(hex, 1);
            const centre = place({ x: cx, z: cz });
            const ring: [number, number, number][] = [];
            for (let k = 0; k < 6; k++) {
                const a = cornerOf({ x: cx, z: cz }, k), b = cornerOf({ x: cx, z: cz }, k + 1);
                ring.push(place(a), place({ x: (a.x + b.x) / 2, z: (a.z + b.z) / 2 }));
            }
            for (let i = 0; i < 12; i++) positions.push(...centre, ...ring[(i + 1) % 12], ...ring[i]);   // facing up
        }
        const g = new BufferGeometry();
        g.setAttribute('position', new BufferAttribute(new Float32Array(positions), 3));
        g.computeVertexNormals();          // each triangle its own flat face: reads as roof slopes
        out.push({ keys: new Set(patch.map(hexKey)), geometry: g });
    }
    return out;
}

// One roof, gliding to its see-through amount (`target`, 1 = solid) a little every frame
function FadingRoof({ geometry, target }: { geometry: BufferGeometry; target: number }) {
    const look = useTune()['Roofs'];
    const material = useRef<MeshStandardMaterial>(null);
    useFrame((_, delta) => {
        const m = material.current;
        if (!m) return;
        m.opacity += (target - m.opacity) * Math.min(1, delta * look.fadeSpeed);
        m.depthWrite = m.opacity > 0.98;       // a see-through roof mustn't hide what's under it from the other see-through things
    });
    return (
        <mesh geometry={geometry} castShadow={target > 0.98} receiveShadow raycast={() => null}>
            <meshStandardMaterial ref={material} color={look.color} roughness={look.roughness} side={DoubleSide} transparent opacity={1} />
        </mesh>
    );
}

// top: how tall the walls are (the roof sits on them). tokensAt: the hexes tokens stand on, as "q,r q,r ..."
// (one text, so the roofs only look again when a token really moves). peek: the Map Editor with a paint tool on.
export function Roofs({ roofs, heights, tokensAt, peek }: { roofs?: Record<string, 1>; heights: Record<string, number>; tokensAt: string; peek: boolean }) {
    const look = useTune()['Roofs'];
    const top = useTune()['Walls'].tall;          // H1: the roof sits on the walls, whatever their height
    const patches = useMemo(() => (roofs ? buildRoofs(roofs, heights, top, look) : []),
        [roofs, heights, top, look.slope, look.maxRise, look.overhang, look.eaveDrop, look.eaveLift]);   // eslint-disable-line react-hooks/exhaustive-deps
    useEffect(() => () => patches.forEach((p) => p.geometry.dispose()), [patches]);
    const spots = useMemo(() => (tokensAt ? tokensAt.split(' ') : []), [tokensAt]);
    return (
        <>
            {patches.map((patch, i) => {
                const someoneInside = spots.some((key) => patch.keys.has(key));
                const target = someoneInside ? look.insideOpacity : peek ? look.editorOpacity : 1;
                return <FadingRoof key={i} geometry={patch.geometry} target={target} />;
            })}
        </>
    );
}
