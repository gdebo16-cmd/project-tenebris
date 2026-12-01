// T10 roofs (spec: docs/specs/real-terrain-t10.md): the hexes marked with the Roof brush.
// For now (T10.1) each roof hex shows a flat, see-through slate plate at the top of the walls, so the DM can see what
// he marked. T10.3 replaces it with the real roof: one sloped roof over each joined patch of roof hexes.
// Looks only: no rule reads roofs.
import { useEffect, useMemo } from 'react'
import { Shape, ShapeGeometry, type BufferGeometry } from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { hexFromKey } from '@tenebris/rules/board'
import { hexToWorld, liftOf } from './hexMath.ts'

const PLATE = 0.97;                // a hair smaller than a hex, so the plates read as hexes
const ABOVE = 0.05;                // just over the wall tops

// One flat hexagon, corners at 0°, 60°... like the board's hexes (flat-top), lying flat (facing up)
const HEX_PLATE = (() => {
    const s = new Shape();
    for (let k = 0; k < 6; k++) {
        const a = (k * Math.PI) / 3;
        if (k === 0) s.moveTo(PLATE * Math.cos(a), PLATE * Math.sin(a));
        else s.lineTo(PLATE * Math.cos(a), PLATE * Math.sin(a));
    }
    const g = new ShapeGeometry(s);
    g.rotateX(-Math.PI / 2);
    return g;
})();

function buildPlates(roofs: Record<string, 1>, heights: Record<string, number>, top: number): BufferGeometry | null {
    const pieces: BufferGeometry[] = [];
    for (const key of Object.keys(roofs)) {
        const hex = hexFromKey(key);
        if (!hex) continue;
        const [x, , z] = hexToWorld(hex, 1);
        pieces.push(HEX_PLATE.clone().translate(x, liftOf(heights, hex) + top + ABOVE, z));
    }
    if (pieces.length === 0) return null;
    const joined = mergeGeometries(pieces);
    pieces.forEach((p) => p.dispose());
    return joined;
}

// top: how tall the walls are (the roof sits on them)
export function Roofs({ roofs, heights, top }: { roofs?: Record<string, 1>; heights: Record<string, number>; top: number }) {
    const geometry = useMemo(() => (roofs ? buildPlates(roofs, heights, top) : null), [roofs, heights, top]);
    useEffect(() => () => geometry?.dispose(), [geometry]);
    if (!geometry) return null;
    return (
        <mesh geometry={geometry} raycast={() => null}>
            <meshStandardMaterial color="#6e4b3c" roughness={0.9} transparent opacity={0.55} depthWrite={false} />
        </mesh>
    );
}
