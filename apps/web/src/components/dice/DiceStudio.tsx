// The dice lab's room: the studio lights, the glossy table, and the lens (tone mapping).
// None of this changes while dice roll, so each part is wrapped in memo(): rolling, landing and the roll feed re-render
// DiceLab, and without memo React would rebuild these too. Rebuilding the lens (<EffectComposer>) shows one empty
// frame, which made the whole screen blink on every roll.
import { memo, Suspense } from 'react';
import { RepeatWrapping, SRGBColorSpace } from 'three';
import { Environment, Lightformer, MeshReflectorMaterial, useTexture } from '@react-three/drei';
import { EffectComposer, ToneMapping } from '@react-three/postprocessing';
import { ToneMappingMode } from 'postprocessing';

// The light the dice reflect and bend: soft panels around a warm-grey studio wall, plus the lamp that casts shadows
export const Studio = memo(function Studio() {
    return (
        <>
            {/* the wall behind the table: the same warm grey, so the glossy table never mirrors a black void */}
            <color attach="background" args={['#5a504a']} />
            <Environment resolution={512}>
                {/* a soft warm-grey studio wall all around: the gem dice see through to this, so they glow instead of looking black */}
                <color attach="background" args={['#5a504a']} />
                {/* a big soft box overhead: the main light, and the long highlight across the top of each die */}
                <Lightformer form="rect" intensity={4} position={[0, 8, 0]} scale={[14, 14, 1]} />
                {/* two side panels: light that shines *through* the glass from the sides */}
                <Lightformer form="rect" intensity={2} position={[-8, 3, 2]} scale={[6, 4, 1]} />
                <Lightformer form="rect" intensity={2} position={[8, 3, 2]} scale={[6, 4, 1]} />
                {/* a ring behind: a bright circle that sparkles in every face */}
                <Lightformer form="ring" intensity={3} position={[0, 4, -8]} scale={4} />
            </Environment>
            <ambientLight intensity={0.2} />
            {/* the dice shadows: a big shadow map for crisp edges, a small radius to soften them */}
            <directionalLight position={[5, 10, 5]} intensity={0.6} castShadow shadow-mapSize={[2048, 2048]}
                shadow-radius={4} shadow-bias={-0.0005}
                shadow-camera-left={-8} shadow-camera-right={8} shadow-camera-top={8} shadow-camera-bottom={-8} />
        </>
    );
});

// The wood (assets/textures/wood: ambientCG Wood098, CC0): colour, bumps and roughness. One tile is TABLE_TILE wide.
const WOOD = { map: '/textures/wood/color.jpg', normalMap: '/textures/wood/normal.jpg', roughnessMap: '/textures/wood/rough.jpg' };
const TABLE_SIZE = 30;
const TABLE_TILE = 8;

// The table you see (looks only): polished wood with a soft reflection of the dice. color tints the wood
// (--table-color in DiceLab.module.css: lighter shows more grain, darker is a deep stain).
export const Table = memo(function Table({ color }: { color: string }) {
    return (
        <Suspense fallback={null}>
            <WoodTable color={color} />
        </Suspense>
    );
});

function WoodTable({ color }: { color: string }) {
    const wood = useTexture(WOOD, (loaded) => {
        for (const t of Object.values(loaded)) {
            t.wrapS = t.wrapT = RepeatWrapping;
            t.repeat.set(TABLE_SIZE / TABLE_TILE, TABLE_SIZE / TABLE_TILE);
            t.anisotropy = 8;          // keeps the grain sharp at a low angle
        }
        loaded.map.colorSpace = SRGBColorSpace;   // the colour picture is sRGB; bumps and roughness are plain data
    });
    return (
        <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
            <planeGeometry args={[TABLE_SIZE, TABLE_SIZE]} />
            {/* varnish: the roughness map makes the shine patchy along the grain, and the reflection blurs with it */}
            <MeshReflectorMaterial {...wood} color={color} metalness={0} roughness={1} normalScale={[0.6, 0.6]}
                blur={[400, 150]} resolution={1024} mixBlur={1} mixStrength={0.5} mixContrast={1.1}
                depthScale={1.2} minDepthThreshold={0.4} maxDepthThreshold={1.4} mirror={0.25} />
        </mesh>
    );
}

// The lens while live: AgX tone mapping (photo mode draws its own picture).
// No Bloom here: a die's shader can make one NaN ("not a number") pixel while it tumbles, and Bloom's blur spreads it
// over the whole screen, which turned it black for a moment (seen with drei's MeshRefractionMaterial).
export const Lens = memo(function Lens() {
    return (
        <EffectComposer multisampling={4}>
            <ToneMapping mode={ToneMappingMode.AGX} />
        </EffectComposer>
    );
});
