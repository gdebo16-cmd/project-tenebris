// Wall types W2 (spec: docs/specs/wall-types-castle.md, art style: Gabriel's Prism diorama).
// The shapes of each wall type except 'stone' (the T9 wall, drawn in TableScenery.tsx). Every wall hex draws its own
// half of each stretch towards a neighbour, so where two types meet the wall changes style halfway between them.
//   castle  : courses of separate ashlar blocks (each a little different in size, depth and shade, dark mortar between),
//             capped merlons on top
//   ruin    : castle blocks, broken: uneven tops, no merlons
//   palisade: pointed wooden stakes with two rails
//   plaster : a stone footing, plaster above, a timber beam along the top and a timber post on each hex
// Pieces go into a few buckets (one shape and one material each, merged by the caller). Stone blocks carry their own
// colour (vertex colours), and the moss shader greens whatever faces up. Sizes and colours: Tune.tsx -> 'Walls'.
import { BoxGeometry, CylinderGeometry, ConeGeometry, Color, BufferAttribute, type BufferGeometry, type Material } from 'three'
import { type WallType } from '@tenebris/rules/board'

type Shader = Parameters<Material['onBeforeCompile']>[0];      // as in boardLooks.ts

export type Point = { x: number; z: number };
export type WallLook = { stone: string; stoneTint: number; mortar: string; castleThick: number; courseHigh: number; plaster: string; gateHigh: number; iron: string; tall: number };
export type WallBuckets = { blocks: BufferGeometry[]; stakes: BufferGeometry[]; plaster: BufferGeometry[]; timber: BufferGeometry[] };
export const emptyBuckets = (): WallBuckets => ({ blocks: [], stakes: [], plaster: [], timber: [] });

// The same "random" numbers every time for the same wall, so it doesn't change when something else is painted
export function seededRandom(seed: number) {
    let a = seed >>> 0;
    return () => {
        a = (a + 0x6d2b79f5) >>> 0;
        let t = a;
        t = Math.imul(t ^ (t >>> 15), t | 1);
        t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
}
export const seedOf = (q: number, r: number, salt = 0) => (q * 73856093) ^ (r * 19349663) ^ (salt * 83492791);

// A box `long` along a->b, `thick` across, from y0 to y1, its middle `at` metres from a; painted one colour
export function block(a: Point, dir: Point, at: number, long: number, thick: number, y0: number, y1: number, color: Color, side = 0) {
    const g = new BoxGeometry(long, y1 - y0, thick).toNonIndexed();
    g.rotateY(-Math.atan2(dir.z, dir.x));
    // side: pushed across the line (a block a hair proud of or sunk into the wall face)
    g.translate(a.x + dir.x * at - dir.z * side, (y0 + y1) / 2, a.z + dir.z * at + dir.x * side);
    paint(g, color);
    return g;
}
function paint(g: BufferGeometry, color: Color) {
    const n = g.getAttribute('position').count;
    const c = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { c[i * 3] = color.r; c[i * 3 + 1] = color.g; c[i * 3 + 2] = color.b; }
    g.setAttribute('color', new BufferAttribute(c, 3));
}
const dirOf = (a: Point, b: Point): [Point, number] => {
    const len = Math.hypot(b.x - a.x, b.z - a.z) || 1;
    return [{ x: (b.x - a.x) / len, z: (b.z - a.z) / len }, len];
};
const shade = (base: Color, rnd: () => number, tint: number) => base.clone().multiplyScalar(1 + (rnd() - 0.5) * 2 * tint);

// ---- castle and ruin: ashlar blocks in courses ----
export function ashlarRun(p: WallBuckets, a: Point, b: Point, base: number, top: number, look: WallLook, rnd: () => number, ruin: boolean, plain: boolean) {
    const [dir, len] = dirOf(a, b);
    if (len < 0.02) return;
    const stone = new Color(look.stone), mortar = new Color(look.mortar);
    const thick = look.castleThick;
    const courses = Math.max(2, Math.round((top - base) / look.courseHigh));
    const course = (top - base) / courses;
    const gap = 0.025;                                                          // the mortar line between blocks
    // the mortar: one dark core the blocks sit in (it shows in the gaps)
    p.blocks.push(block(a, dir, len / 2, len, thick - 0.05, base, top - (ruin ? course * 2 : 0), mortar));
    // a ruin's column heights: how many courses still stand along the run
    let standing = courses;
    for (let c = 0; c < courses; c++) {
        let at = c % 2 === 0 ? 0 : -0.15 * rnd();                               // stagger every other course
        while (at < len) {
            const start = Math.max(at, 0);
            const end = Math.min(at + 0.26 + rnd() * 0.2, len);                // each block a little longer or shorter
            const long = end - start;
            if (ruin && rnd() < 0.18) standing = Math.max(courses - 3, Math.min(courses, standing + (rnd() < 0.5 ? -1 : 1)));
            if (!(ruin && c >= standing) && long > 0.04) {
                const y0 = base + c * course + gap / 2, y1 = base + (c + 1) * course - gap / 2;
                const deep = thick + (rnd() - 0.5) * 0.05;                       // some blocks stand a little proud
                p.blocks.push(block(a, dir, start + long / 2, long - gap, deep, y0, y1, shade(stone, rnd, look.stoneTint)));
            }
            at = end;
        }
    }
    if (ruin || plain) return;
    // capped merlons along the top: a stone tooth with a wider, flat cap stone on it
    const tooth = 0.4, opening = 0.26, toothHigh = 0.4, cap = 0.09;     // H1: battlements at token scale
    for (let at = 0.12; at + tooth <= len; at += tooth + opening) {
        p.blocks.push(block(a, dir, at + tooth / 2, tooth - gap, thick * 0.92, top, top + toothHigh, shade(stone, rnd, look.stoneTint)));
        p.blocks.push(block(a, dir, at + tooth / 2, tooth + 0.06, thick + 0.08, top + toothHigh, top + toothHigh + cap, shade(stone, rnd, look.stoneTint * 0.6)));
    }
}
// the middle of a castle hex: a column of blocks where its stretches meet
function ashlarCentre(p: WallBuckets, c: Point, base: number, top: number, look: WallLook, rnd: () => number, ruin: boolean) {
    const stone = new Color(look.stone);
    const courses = Math.max(2, Math.round((top - base) / look.courseHigh));
    const course = (top - base) / courses;
    const keep = ruin ? courses - 1 - Math.floor(rnd() * 2) : courses;
    const side = look.castleThick + 0.04;
    for (let i = 0; i < keep; i++) {
        const turn = i % 2 === 0 ? { x: 1, z: 0 } : { x: 0, z: 1 };            // every other course turned, like real corners
        p.blocks.push(block({ x: c.x - turn.x * side / 2, z: c.z - turn.z * side / 2 }, turn, side / 2, side, side, base + i * course + 0.012, base + (i + 1) * course - 0.012, shade(stone, rnd, look.stoneTint)));
    }
}

// ---- palisade: pointed stakes, two rails ----
const STAKE = (() => { const g = new CylinderGeometry(0.075, 0.08, 1, 6).toNonIndexed(); g.translate(0, 0.5, 0); return g; })();
const TIP = (() => { const g = new ConeGeometry(0.075, 0.18, 6).toNonIndexed(); g.translate(0, 0.09, 0); return g; })();
function stakesRun(p: WallBuckets, a: Point, b: Point, base: number, top: number, rnd: () => number) {
    const [dir, len] = dirOf(a, b);
    for (let at = 0.08; at < len; at += 0.16) {
        const high = top - base - 0.1 + (rnd() - 0.5) * 0.2;
        const lean = (rnd() - 0.5) * 0.05;
        const s = STAKE.clone(); s.scale(1, high, 1); s.rotateZ(lean); s.translate(a.x + dir.x * at, base, a.z + dir.z * at);
        const t = TIP.clone(); t.translate(a.x + dir.x * at, base + high, a.z + dir.z * at);
        p.stakes.push(s, t);
    }
    // two rails on the inside face
    for (const y of [(top - base) * 0.18, (top - base) * 0.68]) {       // low and high, whatever the wall's height
        const g = new BoxGeometry(len, 0.07, 0.06).toNonIndexed();
        g.rotateY(-Math.atan2(dir.z, dir.x));
        g.translate(a.x + dir.x * len / 2 - dir.z * 0.1, base + y, a.z + dir.z * len / 2 + dir.x * 0.1);
        p.timber.push(g);
    }
}

// ---- plaster: a stone footing, plaster above, a timber beam ----
function plasterRun(p: WallBuckets, a: Point, b: Point, base: number, top: number, look: WallLook, rnd: () => number) {
    const [dir, len] = dirOf(a, b);
    if (len < 0.02) return;
    const footing = base + 0.1 + 2 * 0.17;
    ashlarRun(p, a, b, base, footing, { ...look, castleThick: 0.36, courseHigh: 0.17 }, rnd, false, true);
    const g = new BoxGeometry(len, top - footing - 0.08, 0.28).toNonIndexed();
    g.rotateY(-Math.atan2(dir.z, dir.x));
    g.translate(a.x + dir.x * len / 2, (footing + top - 0.08) / 2, a.z + dir.z * len / 2);
    p.plaster.push(g);
    const beam = new BoxGeometry(len, 0.09, 0.32).toNonIndexed();
    beam.rotateY(-Math.atan2(dir.z, dir.x));
    beam.translate(a.x + dir.x * len / 2, top - 0.045, a.z + dir.z * len / 2);
    p.timber.push(beam);
}

// ---- one hex of a typed wall: its middle, and a stretch to each end point given ----
export function typedWallHex(p: WallBuckets, type: Exclude<WallType, 'stone'>, centre: Point, ends: Point[], base: number, top: number, look: WallLook, seed: number, plain: boolean) {
    const rnd = seededRandom(seed);
    if (type === 'castle' || type === 'ruin') {
        ashlarCentre(p, centre, base, top, look, rnd, type === 'ruin');
        for (const end of ends) ashlarRun(p, centre, end, base, top, look, rnd, type === 'ruin', plain);
    } else if (type === 'palisade') {
        const s = STAKE.clone(); s.scale(1.3, top - base, 1.3); s.translate(centre.x, base, centre.z); p.stakes.push(s);
        const t = TIP.clone(); t.scale(1.3, 1, 1.3); t.translate(centre.x, top, centre.z); p.stakes.push(t);
        for (const end of ends) stakesRun(p, centre, end, base, top, rnd);
    } else {
        const post = new BoxGeometry(0.34, top - base, 0.34).toNonIndexed();
        post.translate(centre.x, (base + top) / 2, centre.z);
        p.timber.push(post);
        for (const end of ends) plasterRun(p, centre, end, base, top, look, rnd);
    }
}

// ---- towers (W4): a square shell of ashlar, a stone band under the top, arrow slits; merlons or a slate roof ----
export type TowerLook = { tall: number; side: number; roofHigh: number; roofOverhang: number };
export function towerPieces(p: WallBuckets, slate: BufferGeometry[], centre: Point, base: number, look: WallLook, tower: TowerLook, seed: number, roofed: boolean, turn: number) {
    const rnd = seededRandom(seed);
    const top = base + tower.tall;
    const half = tower.side / 2;
    const angle = (turn * Math.PI) / 3;
    const at = (x: number, z: number): Point => ({ x: centre.x + x * Math.cos(angle) - z * Math.sin(angle), z: centre.z + x * Math.sin(angle) + z * Math.cos(angle) });
    const corners = [at(-half, -half), at(half, -half), at(half, half), at(-half, half)];
    const shell = { ...look, castleThick: 0.34 };
    const stone = new Color(look.stone), mortar = new Color(look.mortar);
    for (let i = 0; i < 4; i++) {
        const a = corners[i], b = corners[(i + 1) % 4];
        const [dir, len] = dirOf(a, b);
        ashlarRun(p, a, b, base, top, shell, rnd, false, roofed);                 // the face; merlons unless it has a roof
        // the stone band under the top, standing a little proud of the face
        p.blocks.push(block(a, dir, len / 2, len + 0.14, shell.castleThick + 0.14, top - 0.42, top - 0.28, shade(stone, rnd, look.stoneTint * 0.6)));
        // an arrow slit in the middle of the face
        p.blocks.push(block(a, dir, len / 2, 0.08, shell.castleThick + 0.03, base + tower.tall * 0.45, base + tower.tall * 0.45 + 0.38, mortar));
    }
    // a floor across the top, so it isn't hollow seen from above
    const [d0] = dirOf(corners[0], corners[1]);
    const mid0 = { x: (corners[0].x + corners[3].x) / 2, z: (corners[0].z + corners[3].z) / 2 };
    p.blocks.push(block(mid0, d0, half, tower.side, tower.side, top - 0.12, top - 0.02, shade(stone, rnd, look.stoneTint)));
    if (!roofed) return;
    // a steep four-sided slate roof, its corners over the tower's corners
    const reach = (half + tower.roofOverhang) * Math.SQRT2;
    const roof = new ConeGeometry(reach, tower.roofHigh, 4, 1).toNonIndexed();
    roof.rotateY(Math.PI / 4 - angle);
    roof.translate(centre.x, top + tower.roofHigh / 2 - 0.05, centre.z);
    // picture positions from the world: around the roof one way, down it the other (the slate picture, W3)
    const pos = roof.getAttribute('position'), uv = roof.getAttribute('uv');
    for (let i = 0; i < pos.count; i++) {
        const dx = pos.getX(i) - centre.x, dz = pos.getZ(i) - centre.z;
        uv.setXY(i, (Math.abs(dx) + Math.abs(dz)) / 1.6, (top + tower.roofHigh - pos.getY(i)) / 1.6);
    }
    uv.needsUpdate = true;
    slate.push(roof);
}

// ---- the gatehouse (W5): a Gate in a castle or ruin wall ----
// A thicker, taller block of ashlar across the wall's line, a round stone arch over the way through (wedge stones
// around a half circle), capped merlons on top, and two heavy wooden doors with iron bands standing open.
// centre: the gate hex's middle; dir: along the wall; reach: from the middle to each end; opening: the way's width.
export function gatehousePieces(p: WallBuckets, doors: BufferGeometry[], centre: Point, dir: Point, base: number, look: WallLook, seed: number, doorOpen: number, reach: number, opening: number) {
    const rnd = seededRandom(seed);
    const stone = new Color(look.stone), mortar = new Color(look.mortar), iron = new Color(look.iron);
    const thick = look.castleThick + 0.2;
    const top = base + look.gateHigh;
    const a = { x: centre.x - dir.x * reach, z: centre.z - dir.z * reach };   // one end; everything is measured along from here
    const span = 2 * reach, mid = reach, r = opening / 2;
    const spring = base + Math.min(look.gateHigh * 0.45, look.gateHigh - r - 0.35);   // where the arch starts to curve
    const gap = 0.025;
    // the mortar core, with the way through left open
    p.blocks.push(block(a, dir, (mid - r) / 2, mid - r, thick - 0.05, base, top, mortar));
    p.blocks.push(block(a, dir, span - (mid - r) / 2, mid - r, thick - 0.05, base, top, mortar));
    p.blocks.push(block(a, dir, mid, opening, thick - 0.05, spring + r + 0.16, top, mortar));
    // blocks in courses, leaving the arch's shape open
    const fill = (from: number, to: number, y0: number, y1: number) => {
        let at = from;
        while (at < to - 0.03) {
            const end = Math.min(at + 0.24 + rnd() * 0.18, to);
            p.blocks.push(block(a, dir, (at + end) / 2, end - at - gap, thick + (rnd() - 0.5) * 0.05, y0 + gap / 2, y1 - gap / 2, shade(stone, rnd, look.stoneTint)));
            at = end;
        }
    };
    const courses = Math.max(3, Math.round(look.gateHigh / look.courseHigh));
    const course = look.gateHigh / courses;
    for (let c = 0; c < courses; c++) {
        const y0 = base + c * course, y1 = y0 + course;
        const ring = r + 0.18;                                                   // the arch stones' outer edge
        const open = y0 < spring ? r : y0 < spring + ring ? Math.sqrt(Math.max(0, ring * ring - (y0 - spring) ** 2)) : 0;
        if (open <= 0) fill(0, span, y0, y1);
        else { fill(0, mid - open, y0, y1); fill(mid + open, span, y0, y1); }
    }
    // the arch: wedge stones around a half circle, each turned to follow the curve
    const stones = 9;
    for (let i = 0; i < stones; i++) {
        const angle = (Math.PI * (i + 0.5)) / stones;
        const along = mid - Math.cos(angle) * (r + 0.09), y = spring + Math.sin(angle) * (r + 0.09);
        const g = new BoxGeometry((Math.PI * (r + 0.09)) / stones - gap, 0.17, thick + 0.05).toNonIndexed();
        g.rotateZ(Math.PI / 2 - angle);
        g.rotateY(-Math.atan2(dir.z, dir.x));
        g.translate(a.x + dir.x * along, y, a.z + dir.z * along);
        paint(g, shade(stone, rnd, look.stoneTint * 0.7));
        p.blocks.push(g);
    }
    // capped merlons along the top
    ashlarRun(p, a, { x: a.x + dir.x * span, z: a.z + dir.z * span }, top - look.courseHigh, top, { ...look, castleThick: thick }, rnd, false, false);
    // two heavy doors, hinged at the sides of the way, both standing open to the same side, with iron bands
    const turn = (doorOpen * Math.PI) / 180, high = spring - base + r * 0.6;
    for (const side of [-1, 1]) {
        const hinge = { x: centre.x + dir.x * side * r, z: centre.z + dir.z * side * r };
        const v = { x: -dir.x * side, z: -dir.z * side };                      // from the hinge towards the middle
        const angle = side * turn;
        const swing = { x: v.x * Math.cos(angle) - v.z * Math.sin(angle), z: v.x * Math.sin(angle) + v.z * Math.cos(angle) };
        const end = { x: hinge.x + swing.x * r, z: hinge.z + swing.z * r };
        const [d, len] = dirOf(hinge, end);
        const leaf = new BoxGeometry(len, high, 0.09).toNonIndexed();
        leaf.rotateY(-Math.atan2(d.z, d.x));
        leaf.translate((hinge.x + end.x) / 2, base + high / 2, (hinge.z + end.z) / 2);
        doors.push(leaf);
        for (const h of [0.25, 0.7]) p.blocks.push(block(hinge, d, len / 2, len, 0.11, base + high * h, base + high * h + 0.05, iron));
    }
}

// Moss on whatever faces up (and a little way down the sides), broken up with noise. Added to a standard material.
export function mossShader(moss: string, amount: number) {
    const color = new Color(moss);
    return (shader: Shader) => {
        shader.uniforms.uMossColor = { value: color };
        shader.uniforms.uMoss = { value: amount };
        shader.vertexShader = shader.vertexShader
            .replace('#include <common>', '#include <common>\nvarying vec3 vMossPos;\nvarying vec3 vMossN;')
            .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMossPos = (modelMatrix * vec4(transformed, 1.0)).xyz;\nvMossN = normalize(mat3(modelMatrix) * objectNormal);');
        shader.fragmentShader = shader.fragmentShader
            .replace('#include <common>', `#include <common>
uniform vec3 uMossColor; uniform float uMoss;
varying vec3 vMossPos; varying vec3 vMossN;
float mossHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float mossNoise(vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(mossHash(i), mossHash(i + vec2(1, 0)), u.x), mix(mossHash(i + vec2(0, 1)), mossHash(i + vec2(1, 1)), u.x), u.y); }`)
            .replace('#include <color_fragment>', `#include <color_fragment>
float mossUp = smoothstep(0.2, 0.85, vMossN.y);
float mossPatch = smoothstep(0.42, 0.78, mossNoise(vMossPos.xz * 3.5 + vMossPos.y) * 0.65 + mossNoise(vMossPos.xz * 11.0) * 0.35);
diffuseColor.rgb = mix(diffuseColor.rgb, uMossColor, clamp(mossUp * mossPatch * uMoss, 0.0, 1.0));`);
    };
}
