// T8 cliffs (spec: docs/specs/real-terrain-t8.md): sheer rock faces, built in code from the painted heights.
// A hex marked Cliff drops straight down to every lower neighbour: along each such shared edge this draws one upright
// rock wall, from the lower hex's ground up to the cliff's top. The ground sheet (TableNatural.tsx) and the grid
// (HexGrid.tsx) stop sloping across those same edges, so the wall closes the gap. Looks only: no rule reads cliffs.
// Used by both board styles: in Tiles a raised hex is a column, and its cliff sides get the rock face.
import { Suspense, useEffect, useMemo } from 'react'
import { useTexture } from '@react-three/drei'
import { BufferGeometry, Float32BufferAttribute, DoubleSide, RepeatWrapping, SRGBColorSpace, type Texture } from 'three'
import { type Hex, HEX_DIRECTIONS, hexKey } from '@tenebris/rules/board'
import { hexToWorld, HEIGHT_STEP } from './hexMath.ts'
import { textureUrl } from './groundTextures.ts'
import { useGraphics } from '../../../../features/table/hooks/graphicsSettings.ts'
import { useTune } from '../Tune.tsx'

const SINK = 0.3;          // the wall reaches this far below the lower ground, so no gap shows where that ground dips
const OUTSET = 0.01;       // pushed a hair out from the cliff hex, so it doesn't flicker against a Tiles column's side
const ROCK = 'terrain/steep';   // the cliff-side picture set (T2)

type CliffProps = { hexes: Hex[]; heights: Record<string, number>; cliffs?: Record<string, 1> };

// Every cliff wall as one shape: two triangles per edge, with texture positions that keep the rock the same size
// on short and tall walls
function buildCliffs({ hexes, heights, cliffs }: CliffProps): BufferGeometry | null {
    if (!cliffs || Object.keys(cliffs).length === 0) return null;
    const onBoard = new Set(hexes.map(hexKey));
    const positions: number[] = [], uvs: number[] = [];
    for (const key of Object.keys(cliffs)) {
        if (!onBoard.has(key)) continue;
        const [q, r] = key.split(',').map(Number);
        const top = (heights[key] ?? 0) * HEIGHT_STEP;
        const [cx, , cz] = hexToWorld({ q, r }, 1);
        for (const d of HEX_DIRECTIONS) {
            const next = { q: q + d.q, r: r + d.r };
            const nextKey = hexKey(next);
            if (!onBoard.has(nextKey)) continue;                   // the board's edge: the wooden rim is there
            const low = (heights[nextKey] ?? 0) * HEIGHT_STEP;
            if (low >= top) continue;                              // only where the ground drops away
            const [nx, , nz] = hexToWorld(next, 1);
            // the shared edge: halfway between the two centres, one hex side (1) long, square to the line between them
            const dx = nx - cx, dz = nz - cz, len = Math.hypot(dx, dz);
            const ox = (dx / len) * OUTSET, oz = (dz / len) * OUTSET;
            const mx = (cx + nx) / 2 + ox, mz = (cz + nz) / 2 + oz;
            const px = (-dz / len) * 0.5, pz = (dx / len) * 0.5;
            const a = [mx - px, mz - pz], b = [mx + px, mz + pz];
            const bottom = low - SINK;
            positions.push(
                a[0], bottom, a[1], b[0], bottom, b[1], b[0], top, b[1],
                a[0], bottom, a[1], b[0], top, b[1], a[0], top, a[1],
            );
            const v0 = bottom * 0.6, v1 = top * 0.6;
            uvs.push(0, v0, 0.6, v0, 0.6, v1, 0, v0, 0.6, v1, 0, v1);
        }
    }
    if (positions.length === 0) return null;
    const g = new BufferGeometry();
    g.setAttribute('position', new Float32BufferAttribute(positions, 3));
    g.setAttribute('uv', new Float32BufferAttribute(uvs, 2));
    g.computeVertexNormals();
    return g;
}

function useCliffShape(props: CliffProps) {
    const geometry = useMemo(() => buildCliffs(props), [props.hexes, props.heights, props.cliffs]);
    useEffect(() => () => { geometry?.dispose(); }, [geometry]);
    return geometry;
}

function RockCliffs({ geometry }: { geometry: BufferGeometry }) {
    const graphics = useGraphics();
    const tex = useTexture({
        map: textureUrl(ROCK, 'color', graphics.textureQuality),
        normalMap: textureUrl(ROCK, 'normal', graphics.textureQuality),
        roughnessMap: textureUrl(ROCK, 'rough', graphics.textureQuality),
    }) as Record<'map' | 'normalMap' | 'roughnessMap', Texture>;
    useMemo(() => {
        tex.map.colorSpace = SRGBColorSpace;
        for (const t of Object.values(tex)) { t.wrapS = t.wrapT = RepeatWrapping; t.anisotropy = 8; t.needsUpdate = true; }
    }, [tex]);
    return (
        <mesh geometry={geometry} castShadow receiveShadow raycast={() => null}>
            <meshStandardMaterial {...tex} side={DoubleSide} />
        </mesh>
    );
}

// The cliffs on a board: plain rock colour while the pictures load, then the rock pictures
export function CliffFaces(props: CliffProps) {
    const look = useTune()['Cliffs'];
    const geometry = useCliffShape(props);
    if (!geometry) return null;
    const plain = (
        <mesh geometry={geometry} castShadow receiveShadow raycast={() => null}>
            <meshStandardMaterial color={look.plain} roughness={look.roughness} side={DoubleSide} />
        </mesh>
    );
    return <Suspense fallback={plain}><RockCliffs geometry={geometry} /></Suspense>;
}
