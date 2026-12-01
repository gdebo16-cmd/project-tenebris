// W3 (spec: docs/specs/wall-types-castle.md): the picture sets on the castle set, houses and wood.
//   surfaces/rock     : the stone blocks (castle, ruin, towers, gatehouse). A plain stone surface, no block lines:
//                       the blocks are already built in code, so a picture of blocks would put blocks on blocks.
//   wood/medieval     : doors (planks with iron studs)
//   wood/dark-planks  : palisade stakes, timber beams and posts
//   roof/slate        : house and tower roofs (Roof Slates 02); the roofs give it world-sized picture positions
// The picture is laid on top of the piece's own colour (the block shades, the Tune colours) and the moss still grows
// on it. Plain colours show while the pictures load, and when Tune -> Walls -> pictures is off.
import { Suspense, useMemo } from 'react'
import { useTexture } from '@react-three/drei'
import { Color, RepeatWrapping, SRGBColorSpace, type Material, type Texture } from 'three'
import { textureUrl } from './groundTextures.ts'

type Shader = Parameters<Material['onBeforeCompile']>[0];
export type PictureSet = 'surfaces/rock' | 'wood/medieval' | 'wood/dark-planks' | 'roof/slate';
export const SLATE_SIZE = 1.6;      // one copy of the slate picture covers this many world units (a few rows of slates)

// Give a roof piece picture positions from the world: along `dir` one way, down the slope (from `ridgeY`) the other,
// so the slates are the same size on every roof however big it is
export function slateAcrossWorld(g: import('three').BufferGeometry, dir: { x: number; z: number }, ridgeY: number, slope: number) {
    const pos = g.getAttribute('position'), uv = g.getAttribute('uv');
    if (!uv) return;
    const down = Math.max(0.2, Math.sin(slope));
    for (let i = 0; i < pos.count; i++) {
        const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
        uv.setXY(i, (x * dir.x + z * dir.z) / SLATE_SIZE, (ridgeY - y) / down / SLATE_SIZE);
    }
    uv.needsUpdate = true;
}


type Props = {
    set: PictureSet;
    color: string;                  // the piece's colour; with a picture it's brightened by `boost` (a picture darkens what it covers)
    boost: number;
    pictures: boolean;              // Tune -> Walls -> pictures
    vertexColors?: boolean;         // the stone blocks carry their own shade
    roughness?: number;
    onBeforeCompile?: (shader: Shader) => void;
    shaderKey?: string;             // a new key when the shader's settings change, so the material is built again
};

function Pictured({ set, color, boost, vertexColors, roughness = 1, onBeforeCompile, shaderKey }: Props) {
    const t = useTexture({ map: textureUrl(set, 'color'), normalMap: textureUrl(set, 'normal'), roughnessMap: textureUrl(set, 'rough') }) as Record<'map' | 'normalMap' | 'roughnessMap', Texture>;
    useMemo(() => {
        t.map.colorSpace = SRGBColorSpace;
        for (const x of Object.values(t)) { x.wrapS = x.wrapT = RepeatWrapping; x.needsUpdate = true; }
    }, [t]);
    const tint = useMemo(() => new Color(color).multiplyScalar(boost), [color, boost]);
    return <meshStandardMaterial key={`p:${shaderKey ?? ''}`} {...t} color={tint} vertexColors={vertexColors} roughness={roughness} onBeforeCompile={onBeforeCompile} />;
}

export function PictureMaterial(props: Props) {
    const plain = <meshStandardMaterial key={`c:${props.shaderKey ?? ''}`} color={props.color} vertexColors={props.vertexColors} roughness={props.roughness ?? 0.95} onBeforeCompile={props.onBeforeCompile} />;
    if (!props.pictures) return plain;
    return <Suspense fallback={plain}><Pictured {...props} /></Suspense>;
}
