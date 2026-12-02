// Buildings, drawn as medieval town houses (town houses H2–H4, spec: docs/specs/town-houses.md; art style: Gabriel's
// Prism diorama and his medieval-town references). A building is one object whose hexes each have a part (rules:
// buildings.ts: wall, door, floor). The rules only know those hexes; the look is a house standing on them:
//   - the body is a RECTANGLE, worked out from the building's floor hexes: its long way follows them (a Long hall runs
//     along its length), its front is the door's side, and its walls run through the ring of wall hexes
//   - a stone ground floor (the castle's ashlar blocks), with the doorway, a wooden door standing open, small lit windows
//   - a timber jetty: the upper floor juts out over the street on beams whose ends show
//   - a plaster upper floor with dark timber: corner and middle posts, rails, diagonal braces, lit windows
//   - a steep slate gable roof along the long way: two slopes, timber-framed gable ends, a stone chimney, a dormer
//   - cutaway (H4): while a token stands inside, the upper floor and the roof fade so it can be seen. In the Map Editor
//     they also fade while a paint tool is on, or for the one house the Select tool has picked, so the DM can work
//     inside; otherwise an empty house is solid (Gabriel, 2026-12-01: "transparent even when empty")
// Every colour and size: Tune.tsx -> 'Houses' (the door's wood and opening: 'Doors'; the stone: 'Walls').
// Later, a building can use one of Gabriel's Eclipse models instead; the rules don't change (they only know parts).
import { useEffect, useMemo, useRef } from 'react'
import { useFrame, type ThreeEvent } from '@react-three/fiber'
import { BoxGeometry, Color, ExtrudeGeometry, Shape, type BufferGeometry, type Group, type Mesh, type MeshStandardMaterial } from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { type Hex, type Feature, hexKey, hexFromKey, buildingParts } from '@tenebris/rules/board'
import { hexToWorld, worldToHex, liftOf } from '../ground/hexMath.ts'
import { ashlarRun, block, emptyBuckets, seedOf, seededRandom, mossShader, type WallLook } from '../ground/wallKinds.ts'
import { PictureMaterial, slateAcrossWorld } from '../ground/wallMaterials.tsx'
import { useTune } from '../Tune.tsx'

type P = { x: number; z: number };
export type HouseLook = {
    plaster: string; timber: string; windowGlow: string; glowStrength: number; slate: string; chimney: string;
    groundHigh: number; upperHigh: number; jetty: number; roofPitch: number; roofOverhang: number; pad: number;
    doorWide: number; doorHigh: number; windowWide: number; windowHigh: number; beam: number; chimneyHigh: number;
};
// what a house is made of: the ground floor stays, the rest fades in the cutaway
type Pieces = {
    lowStone: BufferGeometry[]; lowGlass: BufferGeometry[]; door: BufferGeometry[];
    plaster: BufferGeometry[]; timber: BufferGeometry[]; glass: BufferGeometry[]; slate: BufferGeometry[]; highStone: BufferGeometry[];
};

const FLOOR = -0.1;                     // like the walls: from where every hex's bottom is
const add = (p: P, q: P, s = 1): P => ({ x: p.x + q.x * s, z: p.z + q.z * s });
const flat = (g: BufferGeometry) => (g.index ? g.toNonIndexed() : g);

// A box sized [along, up, across], turned so "along" follows `dir`, then tipped: `roll` turns it in its own face
// (braces), `tilt` about its own "along" (roof slopes); centred at (at, y)
function boxAt(size: [number, number, number], at: P, y: number, dir: P, roll = 0, tilt = 0) {
    const g = flat(new BoxGeometry(...size));
    if (roll) g.rotateZ(roll);
    if (tilt) g.rotateX(tilt);
    g.rotateY(-Math.atan2(dir.z, dir.x));
    g.translate(at.x, y, at.z);
    return g;
}

// ---- the body: a rectangle from the floor hexes ----
type Body = { c: P; u: P; v: P; a: number; b: number; door: { side: 'u' | 'v'; sign: 1 | -1; at: number } };
function bodyOf(floor: P[], doorAt: P, pad: number): Body {
    const c = { x: floor.reduce((s, p) => s + p.x, 0) / floor.length, z: floor.reduce((s, p) => s + p.z, 0) / floor.length };
    let xx = 0, zz = 0, xz = 0;
    for (const p of floor) { const dx = p.x - c.x, dz = p.z - c.z; xx += dx * dx; zz += dz * dz; xz += dx * dz; }
    const toDoor = { x: doorAt.x - c.x, z: doorAt.z - c.z };
    let u: P;
    if (Math.abs(xx - zz) < 0.05 * floor.length && Math.abs(xz) < 0.05 * floor.length) {
        // round (a hut, a house): the front faces the door, the long way runs across it
        const len = Math.hypot(toDoor.x, toDoor.z) || 1;
        u = { x: -toDoor.z / len, z: toDoor.x / len };
    } else {
        const angle = 0.5 * Math.atan2(2 * xz, xx - zz);                     // the floor's long way
        u = { x: Math.cos(angle), z: Math.sin(angle) };
    }
    const v = { x: -u.z, z: u.x };
    let a = 0, b = 0;
    for (const p of floor) {
        a = Math.max(a, Math.abs((p.x - c.x) * u.x + (p.z - c.z) * u.z));
        b = Math.max(b, Math.abs((p.x - c.x) * v.x + (p.z - c.z) * v.z));
    }
    a += pad; b += pad;
    const du = toDoor.x * u.x + toDoor.z * u.z, dv = toDoor.x * v.x + toDoor.z * v.z;
    const door = Math.abs(dv) / b >= Math.abs(du) / a
        ? { side: 'v' as const, sign: (dv >= 0 ? 1 : -1) as 1 | -1, at: Math.max(-a + 0.8, Math.min(a - 0.8, du)) }
        : { side: 'u' as const, sign: (du >= 0 ? 1 : -1) as 1 | -1, at: Math.max(-b + 0.8, Math.min(b - 0.8, dv)) };
    return { c, u, v, a, b, door };
}

// The four sides of a rectangle (half sizes a along u, b along v), each from one corner to the next, with its way out
function sidesOf(c: P, u: P, v: P, a: number, b: number) {
    const corner = (su: number, sv: number) => add(add(c, u, su * a), v, sv * b);
    return [
        { key: 'v+', from: corner(-1, 1), to: corner(1, 1), out: v, len: 2 * a },
        { key: 'u+', from: corner(1, 1), to: corner(1, -1), out: u, len: 2 * b },
        { key: 'v-', from: corner(1, -1), to: corner(-1, -1), out: { x: -v.x, z: -v.z }, len: 2 * a },
        { key: 'u-', from: corner(-1, -1), to: corner(-1, 1), out: { x: -u.x, z: -u.z }, len: 2 * b },
    ];
}
const dirOf = (a: P, b: P): P => { const l = Math.hypot(b.x - a.x, b.z - a.z) || 1; return { x: (b.x - a.x) / l, z: (b.z - a.z) / l }; };

function buildHouse(origin: Hex, feature: Feature, heights: Record<string, number>, look: HouseLook, stone: WallLook, doorOpen: number): Pieces {
    const p: Pieces = { lowStone: [], lowGlass: [], door: [], plaster: [], timber: [], glass: [], slate: [], highStone: [] };
    const parts = buildingParts(origin, feature);
    const floorHexes = parts.filter((c) => c.part === 'floor');
    const doorHex = parts.find((c) => c.part === 'door');
    if (floorHexes.length === 0 || !doorHex) return p;
    const centre = (h: Hex): P => { const [x, , z] = hexToWorld(h, 1); return { x, z }; };
    const body = bodyOf(floorHexes.map((c) => centre(c.hex)), centre(doorHex.hex), look.pad);
    const { c, u, v, a, b } = body;
    const rnd = seededRandom(seedOf(origin.q, origin.r, 11));
    const base = Math.max(...parts.map((x) => liftOf(heights, x.hex))) + FLOOR;
    const ground = base + look.groundHigh;                                  // top of the stone floor
    const beam = Math.max(0.12, look.beam * 1.8);
    const upperBase = ground + beam, top = upperBase + look.upperHigh;      // the upper floor, and the eaves
    const glowSize = (w: number, h: number): [number, number, number] => [w, h, 0.06];
    const stoneLook: WallLook = { ...stone, castleThick: 0.46, courseHigh: Math.max(0.18, stone.courseHigh) };
    const tmp = emptyBuckets();

    // ---- the ground floor: stone, with the doorway and a small window on each other side ----
    for (const side of sidesOf(c, u, v, a, b)) {
        const t = dirOf(side.from, side.to);
        const isDoor = side.key === `${body.door.side}${body.door.sign > 0 ? '+' : '-'}`;
        if (isDoor) {
            // where the door is along this side: from the side's middle, `at` along u (or v)
            const mid = { x: (side.from.x + side.to.x) / 2, z: (side.from.z + side.to.z) / 2 };
            const axis = body.door.side === 'v' ? u : v;
            const along = (body.door.at) * (axis.x * t.x + axis.z * t.z);
            const doorMid = add(mid, t, along);
            const jambA = add(doorMid, t, -look.doorWide / 2), jambB = add(doorMid, t, look.doorWide / 2);
            ashlarRun(tmp, side.from, jambA, base, ground, stoneLook, rnd, false, true);
            ashlarRun(tmp, jambB, side.to, base, ground, stoneLook, rnd, false, true);
            ashlarRun(tmp, jambA, jambB, base + look.doorHigh, ground, stoneLook, rnd, false, true);   // over the door
            // the door, hinged at one side, standing open into the house
            const turn = (doorOpen * Math.PI) / 180;
            const swing = { x: t.x * Math.cos(turn) - side.out.x * Math.sin(turn), z: t.z * Math.cos(turn) - side.out.z * Math.sin(turn) };
            const end = add(jambA, swing, look.doorWide);
            p.door.push(boxAt([look.doorWide, look.doorHigh - 0.05, 0.08], { x: (jambA.x + end.x) / 2, z: (jambA.z + end.z) / 2 }, base + (look.doorHigh - 0.05) / 2, dirOf(jambA, end)));
        } else {
            ashlarRun(tmp, side.from, side.to, base, ground, stoneLook, rnd, false, true);
            // a small lit window in the middle, set into the stone
            const mid = add(side.from, t, side.len / 2);
            const y = base + look.groundHigh * 0.55;
            p.lowGlass.push(boxAt(glowSize(look.windowWide, look.windowHigh), add(mid, side.out, 0.24), y, t));
            p.lowStone.push(block(add(mid, side.out, 0.26), t, 0, look.windowWide + 0.14, 0.12, y - look.windowHigh / 2 - 0.08, y - look.windowHigh / 2, new Color(stone.stone)));
        }
    }
    p.lowStone.push(...tmp.blocks);

    // ---- the jetty: a timber band, and the beam ends it rests on ----
    const j = look.jetty;
    const ua = a + j, vb = b + j;                                            // the upper floor's half sizes
    for (const side of sidesOf(c, u, v, ua, vb)) {
        const t = dirOf(side.from, side.to);
        p.timber.push(boxAt([side.len + 0.1, beam, 0.26], add(side.from, t, side.len / 2), ground + beam / 2, t));
    }
    for (const side of sidesOf(c, u, v, a, b)) {
        const t = dirOf(side.from, side.to);
        for (let at = 0.35; at < side.len - 0.2; at += 0.55) {
            p.timber.push(boxAt([0.12, 0.12, j + 0.3], add(add(side.from, t, at), side.out, j / 2), ground - 0.06, t));
        }
    }

    // ---- the upper floor: plaster, timber framing, braces and windows ----
    const postW = Math.max(0.12, look.beam * 1.6), face = 0.14;            // timber sits a little proud of the plaster
    for (const side of sidesOf(c, u, v, ua, vb)) {
        const t = dirOf(side.from, side.to);
        const midY = (upperBase + top) / 2, high = top - upperBase;
        p.plaster.push(boxAt([side.len, high, 0.24], add(side.from, t, side.len / 2), midY, t));
        const outer = (at: number) => add(add(side.from, t, at), side.out, face);
        // rails along the top and bottom, posts at the corners and between panels
        p.timber.push(boxAt([side.len, 0.12, 0.06], outer(side.len / 2), top - 0.06, t));
        p.timber.push(boxAt([side.len, 0.12, 0.06], outer(side.len / 2), upperBase + 0.06, t));
        const panels = Math.max(2, Math.round(side.len / 1.15));
        const step = side.len / panels;
        for (let i = 0; i <= panels; i++) p.timber.push(boxAt([postW, high, 0.07], outer(i * step), midY, t));
        for (let i = 0; i < panels; i++) {
            const mid = i * step + step / 2;
            if (i % 2 === 1 || panels === 2 && i === 0) {
                // a lit window with a timber frame and a sill
                const y = midY + 0.05, w = Math.min(look.windowWide * 1.2, step - postW - 0.2), h = Math.min(look.windowHigh * 1.4, high - 0.5);
                p.glass.push(boxAt(glowSize(w, h), outer(mid), y, t));
                p.timber.push(boxAt([w + 0.12, 0.07, 0.09], outer(mid), y - h / 2 - 0.035, t));
                p.timber.push(boxAt([w + 0.12, 0.07, 0.09], outer(mid), y + h / 2 + 0.035, t));
            } else {
                // a diagonal brace across the panel
                const span = step - postW, rise = high - 0.24;
                const len = Math.hypot(span, rise);
                p.timber.push(boxAt([len, 0.1, 0.06], outer(mid), midY, t, (i % 4 === 0 ? 1 : -1) * Math.atan2(rise, span)));
            }
        }
    }

    // ---- the roof: steep slate gables along the long way ----
    const longU = ua >= vb;
    const L = longU ? u : v, X = longU ? v : { x: -u.x, z: -u.z };
    const halfL = longU ? ua : vb, halfX = longU ? vb : ua;
    const slope = (look.roofPitch * Math.PI) / 180, o = look.roofOverhang;
    const ridgeY = top + halfX * Math.tan(slope);                           // the wall top sits under the roof's edge
    const ax = halfX + o, roofLong = 2 * (halfL + o * 0.6);
    const slabW = ax / Math.cos(slope);
    for (const s of [1, -1]) {
        const at = add(c, X, (s * ax) / 2);
        p.slate.push(boxAt([roofLong, 0.14, slabW], at, ridgeY - (ax * Math.tan(slope)) / 2 + 0.07, L, 0, s * slope));   // down towards the eaves
    }
    // the ridge cap
    p.slate.push(boxAt([roofLong, 0.12, 0.24], c, ridgeY + 0.1, L, 0, Math.PI / 4));
    // the gable ends: plaster triangles with a timber king post and tie beam
    for (const s of [1, -1]) {
        const shape = new Shape();
        shape.moveTo(-halfX, 0); shape.lineTo(halfX, 0); shape.lineTo(0, ridgeY - top); shape.closePath();
        const g = flat(new ExtrudeGeometry(shape, { depth: 0.22, bevelEnabled: false }));
        g.translate(0, 0, -0.11);
        g.rotateY(Math.atan2(-L.x, -L.z));                                   // its flat side faces along L, its width along X
        const at = add(c, L, s * halfL);
        g.translate(at.x, top, at.z);
        p.plaster.push(g);
        const outside = add(c, L, s * (halfL + 0.13));
        p.timber.push(boxAt([postW, ridgeY - top, 0.07], outside, (top + ridgeY) / 2, X));
        p.timber.push(boxAt([2 * halfX, 0.14, 0.07], outside, top + 0.07, X));
    }
    // a chimney near one end, and a dormer on the front slope
    const chimneyAt = add(add(c, L, halfL * 0.55), X, -halfX * 0.4);
    const chimneyFoot = top - 0.3, chimneyTop = ridgeY + look.chimneyHigh;
    p.highStone.push(block(add(chimneyAt, L, -0.3), L, 0.3, 0.6, 0.6, chimneyFoot, chimneyTop, new Color(stone.stone)));
    p.highStone.push(block(add(chimneyAt, L, -0.38), L, 0.38, 0.76, 0.76, chimneyTop, chimneyTop + 0.12, new Color(stone.stone).multiplyScalar(0.85)));
    const dormerX = halfX * 0.5, dormerY = ridgeY - dormerX * Math.tan(slope);
    const dormer = add(add(c, X, dormerX), L, -halfL * 0.25);
    p.plaster.push(boxAt([0.9, 0.9, 0.9], dormer, dormerY + 0.35, L));
    p.glass.push(boxAt([0.45, 0.42, 0.06], add(dormer, X, 0.46), dormerY + 0.38, L));
    p.slate.push(boxAt([1.1, 0.1, 1.1], add(dormer, X, 0.05), dormerY + 0.85, L, 0, 0.35));
    for (const g of p.slate) slateAcrossWorld(g, L, ridgeY, slope);     // slates the same size on every roof
    return p;
}

const joined = (list: BufferGeometry[]) => {
    if (list.length === 0) return null;
    const g = mergeGeometries(list.map(flat));
    list.forEach((x) => x.dispose());
    if (g) g.computeVertexNormals();
    return g;
};

// The upper floor and roof: glide each material to `target` (1 = solid) a little every frame (the cutaway, H4)
function Fading({ target, speed, children }: { target: number; speed: number; children: React.ReactNode }) {
    const group = useRef<Group>(null);
    const now = useRef(1);
    useFrame((_, delta) => {
        const g = group.current;
        if (!g) return;
        now.current += (target - now.current) * Math.min(1, delta * speed);
        const o = now.current;
        g.traverse((m) => {
            const mesh = m as Mesh;
            if (!mesh.isMesh) return;
            const mat = mesh.material as MeshStandardMaterial;
            // three.js bakes "opaque" into a material's shader: switching transparency needs the shader rebuilt
            const see = o < 0.99;
            if (mat.transparent !== see) { mat.transparent = see; mat.needsUpdate = true; }
            mat.opacity = o;
            mat.depthWrite = o > 0.98;
            mesh.castShadow = o > 0.98;
        });
    });
    return <group ref={group}>{children}</group>;
}

// One building as a house
// opened: the Map Editor wants to see inside this house (a paint tool is on, or it is selected)
function House({ origin, feature, heights, inside, opened, onHexClick }: { origin: Hex; feature: Feature; heights: Record<string, number>; inside: boolean; opened: boolean; onHexClick: (hex: Hex, e: ThreeEvent<MouseEvent>) => void }) {
    const tune = useTune();
    const look = tune['Houses'], doors = tune['Doors'], walls = tune['Walls'], roofs = tune['Roofs'];
    const shapes = useMemo(() => {
        const p = buildHouse(origin, feature, heights, look, walls, doors.open);
        return Object.fromEntries(Object.entries(p).map(([k, list]) => [k, joined(list)])) as Record<keyof Pieces, BufferGeometry | null>;
    }, [origin, feature, heights, look, walls.stone, walls.stoneTint, walls.mortar, walls.courseHigh, doors.open]);   // eslint-disable-line react-hooks/exhaustive-deps
    useEffect(() => () => Object.values(shapes).forEach((g) => g?.dispose()), [shapes]);
    const glow = useMemo(() => new Color(look.windowGlow).multiplyScalar(look.glowStrength), [look.windowGlow, look.glowStrength]);
    const moss = useMemo(() => mossShader(walls.moss, walls.mossAmount), [walls.moss, walls.mossAmount]);
    const mossKey = `${walls.moss}:${walls.mossAmount}`;
    // a click on any part of the house clicks the hex under that spot (so Select and Delete pick the building)
    const onClick = (e: ThreeEvent<MouseEvent>) => { e.stopPropagation(); onHexClick(worldToHex(e.point.x, e.point.z), e); };
    const mesh = (g: BufferGeometry | null, material: React.ReactNode) => g && (
        <mesh geometry={g} castShadow receiveShadow onPointerDown={(e) => e.stopPropagation()} onClick={onClick}>{material}</mesh>
    );
    const glass = <meshStandardMaterial color={look.windowGlow} emissive={glow} toneMapped={false} />;
    const stone = <PictureMaterial set="surfaces/rock" color="#ffffff" vertexColors boost={walls.pictureBoost} pictures={walls.pictures} onBeforeCompile={moss} shaderKey={mossKey} />;
    const target = inside ? roofs.insideOpacity : opened ? roofs.editorOpacity : 1;
    return (
        <>
            {/* the ground floor stays: you can always see the doorway and the walls */}
            {mesh(shapes.lowStone, stone)}
            {mesh(shapes.lowGlass, glass)}
            {mesh(shapes.door, <PictureMaterial set="wood/medieval" color={doors.wood} boost={walls.pictureBoost} pictures={walls.pictures} roughness={walls.woodRough} />)}
            {/* the upper floor and the roof fade while a token is inside (and in the Map Editor while painting or selected) */}
            <Fading target={target} speed={roofs.fadeSpeed}>
                {mesh(shapes.plaster, <meshStandardMaterial color={look.plaster} roughness={walls.plasterRough} />)}
                {mesh(shapes.timber, <PictureMaterial set="wood/dark-planks" color={look.timber} boost={walls.pictureBoost} pictures={walls.pictures} roughness={walls.woodRough} />)}
                {mesh(shapes.glass, glass)}
                {mesh(shapes.slate, <PictureMaterial set="roof/slate" color={look.slate} boost={walls.pictureBoost} pictures={walls.pictures} roughness={look.slateRough} />)}
                {mesh(shapes.highStone, stone)}
            </Fading>
        </>
    );
}

// Every building on the board, as a house. tokensAt: the hexes tokens stand on ("q,r q,r ...").
// peek: the Map Editor with a paint tool on (every house opens); selectedKey: the object the Select tool has picked.
export function Houses({ features, heights, tokensAt, peek, selectedKey, onHexClick }: { features: Record<string, Feature>; heights: Record<string, number>; tokensAt: string; peek: boolean; selectedKey: string | null; onHexClick: (hex: Hex, e: ThreeEvent<MouseEvent>) => void }) {
    const buildings = useMemo(() => Object.entries(features).filter(([, f]) => f.kind === 'building')
        .map(([key, f]) => {
            const origin = hexFromKey(key);
            const inside = new Set(origin ? buildingParts(origin, f).filter((p) => p.part !== 'wall').map((p) => hexKey(p.hex)) : []);
            return { key, origin, feature: f, inside };
        }).filter((b) => b.origin), [features]);
    const spots = useMemo(() => (tokensAt ? tokensAt.split(' ') : []), [tokensAt]);
    return (
        <>
            {buildings.map((b) => (
                <House key={`${b.key}:${b.feature.building}:${b.feature.turn ?? 0}`} origin={b.origin!} feature={b.feature} heights={heights}
                    inside={spots.some((s) => b.inside.has(s))} opened={peek || selectedKey === b.key} onHexClick={onHexClick} />
            ))}
        </>
    );
}
