// Castle towers (W4, spec: docs/specs/wall-types-castle.md): 'tower' (crenellated top) and 'roofTower' (a steep slate
// pyramid roof), objects the DM places, usually on a wall's corner: the walls run into them. Built from the same ashlar
// blocks and moss as the castle walls (wallKinds.ts); the rules treat a tower like a pillar (it blocks).
// Sizes and the slate colour: Tune.tsx -> 'Towers'; the stone itself: 'Walls'.
import { useEffect, useMemo } from 'react'
import { type ThreeEvent } from '@react-three/fiber'
import { type BufferGeometry } from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { type Hex, type Feature, hexFromKey } from '@tenebris/rules/board'
import { hexToWorld, worldToHex, liftOf } from '../ground/hexMath.ts'
import { towerPieces, emptyBuckets, seedOf, mossShader } from '../ground/wallKinds.ts'
import { useTune } from '../Tune.tsx'
import { PictureMaterial } from '../ground/wallMaterials.tsx'

const FLOOR = -0.1;          // like the walls: from where every hex's bottom is

export function Towers({ features, heights, onHexClick }: { features: Record<string, Feature>; heights: Record<string, number>; onHexClick: (hex: Hex, e: ThreeEvent<MouseEvent>) => void }) {
    const tune = useTune();
    const look = tune['Walls'], tower = tune['Towers'];
    // the towers as one text (where, which kind, which way), so painting elsewhere doesn't rebuild them
    const towerKeys = useMemo(() => Object.entries(features).filter(([, f]) => f.kind === 'tower' || f.kind === 'roofTower')
        .map(([k, f]) => `${k}:${f.kind}:${f.turn ?? 0}`).join(' '), [features]);
    const built = useMemo(() => {
        const p = emptyBuckets(), slate: BufferGeometry[] = [];
        for (const entry of towerKeys ? towerKeys.split(' ') : []) {
            const [key, kind, turn] = entry.split(':');
            const hex = hexFromKey(key);
            if (!hex) continue;
            const [x, , z] = hexToWorld(hex, 1);
            towerPieces(p, slate, { x, z }, liftOf(heights, hex) + FLOOR, look, tower, seedOf(hex.q, hex.r, 7), kind === 'roofTower', Number(turn));
        }
        const merge = (list: BufferGeometry[]) => {
            if (list.length === 0) return null;
            const g = mergeGeometries(list);
            list.forEach((x) => x.dispose());
            g?.computeVertexNormals();
            return g;
        };
        return { blocks: merge(p.blocks), slate: merge(slate) };
    }, [towerKeys, heights, look.stone, look.stoneTint, look.mortar, look.courseHigh, tower.tall, tower.side, tower.roofHigh, tower.roofOverhang]);   // eslint-disable-line react-hooks/exhaustive-deps
    useEffect(() => () => { built.blocks?.dispose(); built.slate?.dispose(); }, [built]);
    const moss = useMemo(() => mossShader(look.moss, look.mossAmount), [look.moss, look.mossAmount]);
    const onClick = (e: ThreeEvent<MouseEvent>) => { e.stopPropagation(); onHexClick(worldToHex(e.point.x, e.point.z), e); };
    return (
        <>
            {built.blocks && (
                <mesh geometry={built.blocks} castShadow receiveShadow onPointerDown={(e) => e.stopPropagation()} onClick={onClick}>
                    <PictureMaterial set="surfaces/rock" color="#ffffff" vertexColors boost={look.pictureBoost} pictures={look.pictures} onBeforeCompile={moss} shaderKey={`${look.moss}:${look.mossAmount}`} />
                </mesh>
            )}
            {built.slate && (
                <mesh geometry={built.slate} castShadow receiveShadow onPointerDown={(e) => e.stopPropagation()} onClick={onClick}>
                    <PictureMaterial set="roof/slate" color={tower.slate} boost={look.pictureBoost} pictures={look.pictures} roughness={tower.slateRough} />
                </mesh>
            )}
        </>
    );
}
