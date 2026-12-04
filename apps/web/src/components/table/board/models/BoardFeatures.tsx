// Features the DM places on hexes (Stage 2 polish): lights and terrain pieces, saved with the scene.
//   lights  : light (a glowing orb, any colour and reach), brazier (a fire bowl), torch (a wall torch on one side of its hex)
//   blockers: tree (thick), boulder, pillar — these block movement like walls (rules: BLOCKING_FEATURES in @tenebris/rules/hex)
//   others  : thin tree, bush, rubble (rough: +1 to walk in), crate, barrel (climbed over: +2): OBJECT_RULES in the rules
// Every piece is built from simple shapes in code, in the same painted style as the board. Clicking a piece clicks
// its hex, so the DM's brushes still work on top of it.
import { useMemo, useRef } from 'react'
import { useFramesWhile, FRAMES } from '../frameDriver.tsx'
import { useFrame, type ThreeEvent } from '@react-three/fiber'
import { Color, type Mesh, type PointLight } from 'three'
import { type BoardStyle, type Hex, type Feature, pictureOf } from '@tenebris/rules/board'
import { hexToWorld, fixedRandom, liftOf } from '../ground/TableScenery.tsx'
import { paintStone } from '../ground/boardLooks.ts'
import { BoardModels, facingOf, shownTurn } from './BoardModels.tsx'
import { useTune } from '../Tune.tsx'

type Click = (hex: Hex, e: ThreeEvent<MouseEvent>) => void;

// What each feature is called on the DM's buttons. (A new Light's colour: 'Object lights' -> newLightColor in Tune.tsx.)
export const FEATURE_LOOK: Record<Feature['kind'], { label: string }> = {
    light:   { label: 'Light' },
    brazier: { label: 'Brazier' },
    torch:   { label: 'Wall torch' },
    gate:    { label: 'Gate' },          // drawn with the walls it joins (TableScenery.tsx)
    door:    { label: 'Door' },          // the same, house-sized, with an open wooden door
    tower:    { label: 'Tower' },        // W4: drawn by Towers.tsx (crenellated top)
    roofTower: { label: 'Roofed tower' }, // W4: the same, with a slate pyramid roof
    building: { label: 'Building' },     // one object over several hexes (buildings.ts); drawn by Houses.tsx (R2)
    tree:    { label: 'Tree' },
    bush:    { label: 'Bush' },
    boulder: { label: 'Boulder' },
    pillar:  { label: 'Pillar' },
    crate:   { label: 'Crate' },
    barrel:  { label: 'Barrel' },
    rubble:  { label: 'Rubble' },
    thinTree: { label: 'Thin tree' },
    model: { label: 'Model' },
};

// A light that flickers gently (fire) or glows steadily (magic). How strong each kind is: 'Object lights' in Tune.tsx.
function useFlicker(light: React.RefObject<PointLight | null>, base: number, seed: number, fire: boolean) {
    const on = useTune()['Show'].objectLights;
    useFramesWhile(FRAMES.gentle);          // a flicker (and its flame) moves by itself: the board keeps drawing gently (frameDriver.tsx)
    useFrame(({ clock }) => {
        if (!light.current) return;
        if (!on) { light.current.intensity = 0; return; }
        const t = clock.elapsedTime + seed;
        light.current.intensity = fire
            ? base * (0.8 + 0.12 * Math.sin(t * 7.3) + 0.06 * Math.sin(t * 13.1) + 0.05 * Math.sin(t * 23.7))
            : base * (0.95 + 0.05 * Math.sin(t * 1.3));
    });
}

// A flame's colour, brighter than white (colour x glow) so the bloom makes it glow. From 'Object lights' in Tune.tsx.
function useFlameColor(color: string, glow: number) {
    return useMemo(() => new Color(color).multiplyScalar(glow).toArray() as [number, number, number], [color, glow]);
}

function Light({ color, size, seed }: { color: string; size: number; seed: number }) {
    const light = useRef<PointLight>(null);
    const orb = useRef<Mesh>(null);
    const look = useTune()['Object lights'];
    useFlicker(light, look.lightPower, seed, false);
    useFrame(({ clock }) => { if (orb.current) orb.current.position.y = 1.2 + Math.sin(clock.elapsedTime * 1.1 + seed) * 0.06; });
    return (
        <>
            <mesh ref={orb} position={[0, 1.2, 0]}>
                <sphereGeometry args={[0.12, 16, 16]} />
                <meshBasicMaterial color={color} toneMapped={false} />
            </mesh>
            {/* size = how far the light reaches (in hexes, roughly) */}
            <pointLight ref={light} position={[0, 1.2, 0]} color={color} distance={look.lightReach * size + look.lightReachBase} decay={2} intensity={0} />
        </>
    );
}

// A wall torch (Gabriel, 2026-11-30: light sources are objects the DM places, not added to walls by the board).
// It hangs on one side of its hex: put it on a wall hex and turn it (Select, then Q / E) to face the open ground.
// One side of a flat-top hex is the edge at 30 degrees from the hex's own x direction; the group's turn picks which.
const TORCH_SIDE = { x: Math.cos(Math.PI / 6) * 0.92, z: Math.sin(Math.PI / 6) * 0.92 };   // just outside the hex's edge
function WallTorch({ seed }: { seed: number }) {
    const light = useRef<PointLight>(null);
    const flame = useRef<Mesh>(null);
    const look = useTune()['Object lights'];
    const pieces = useTune()['Pieces'];
    const flameRgb = useFlameColor(look.flameColor, look.flameGlow);
    useFlicker(light, look.torchPower, seed, true);
    useFrame(({ clock }) => {
        const t = clock.elapsedTime + seed;
        const f = 0.85 + 0.15 * Math.sin(t * 10.3) + 0.06 * Math.sin(t * 19.1);
        flame.current?.scale.set(0.09 * f, 0.16 * f, 0.09 * f);
    });
    return (
        <group position={[TORCH_SIDE.x, 0, TORCH_SIDE.z]} rotation={[0, -Math.PI / 6, 0]}>
            {/* the iron bracket against the wall, and the torch leaning out of it */}
            <mesh position={[0, 1.7, 0]} castShadow>
                <boxGeometry args={[0.05, 0.22, 0.12]} />
                <meshStandardMaterial color={pieces.iron} metalness={pieces.ironShine} roughness={pieces.ironRough} />
            </mesh>
            <mesh position={[0.07, 1.8, 0]} rotation={[0, 0, -0.35]} castShadow>
                <cylinderGeometry args={[0.03, 0.025, 0.36, 8]} />
                <meshStandardMaterial color={pieces.torchWood} roughness={pieces.woodRough} />
            </mesh>
            <mesh ref={flame} position={[0.13, 2.0, 0]}>
                <sphereGeometry args={[1, 10, 10]} />
                <meshBasicMaterial color={flameRgb} toneMapped={false} />
            </mesh>
            <pointLight ref={light} position={[0.25, 2.08, 0]} color={look.fireColor} distance={look.torchReach} decay={2} intensity={0} />
        </group>
    );
}

function Brazier({ seed }: { seed: number }) {
    const light = useRef<PointLight>(null);
    const flame = useRef<Mesh>(null);
    const look = useTune()['Object lights'];
    const pieces = useTune()['Pieces'];
    const flameRgb = useFlameColor(look.flameColor, look.flameGlow);
    useFlicker(light, look.brazierPower, seed, true);
    useFrame(({ clock }) => {
        const t = clock.elapsedTime + seed;
        const f = 0.85 + 0.15 * Math.sin(t * 9.1) + 0.05 * Math.sin(t * 17.3);
        flame.current?.scale.set(0.22 * f, 0.32 * f, 0.22 * f);
    });
    return (
        <>
            <mesh position={[0, 0.3, 0]} castShadow>
                <cylinderGeometry args={[0.06, 0.1, 0.45, 8]} />
                <meshStandardMaterial color={pieces.brazierStand} metalness={pieces.ironShine} roughness={pieces.ironRough} />
            </mesh>
            <mesh position={[0, 0.58, 0]} castShadow>
                <cylinderGeometry args={[0.32, 0.18, 0.18, 16, 1, true]} />
                <meshStandardMaterial color={pieces.brazierBowl} metalness={pieces.bowlShine} roughness={pieces.bowlRough} side={2} />
            </mesh>
            <mesh ref={flame} position={[0, 0.78, 0]}>
                <sphereGeometry args={[1, 12, 12]} />
                <meshBasicMaterial color={flameRgb} toneMapped={false} />
            </mesh>
            <pointLight ref={light} position={[0, 0.95, 0]} color={look.fireColor} distance={look.brazierReach} decay={2} intensity={0} />
        </>
    );
}

function Tree({ seed }: { seed: number }) {
    const pieces = useTune()['Pieces'];
    const lean = (seed % 1) * 0.15 - 0.075;
    return (
        <group rotation={[lean, 0, -lean]}>
            <mesh position={[0, 0.5, 0]} castShadow>
                <cylinderGeometry args={[0.1, 0.16, 1, 8]} />
                <meshStandardMaterial color={pieces.bark} roughness={1} onBeforeCompile={paintStone} />
            </mesh>
            {/* three leafy clumps, a bit different on every tree */}
            {[[0, 1.25, 0, 0.62], [0.28, 1.05, 0.12, 0.42], [-0.22, 1.1, -0.18, 0.45]].map(([x, y, z, r], i) => (
                <mesh key={i} position={[x, y, z]} castShadow>
                    <icosahedronGeometry args={[r, 1]} />
                    <meshStandardMaterial color={i === 0 ? pieces.leaves : pieces.leavesLight} roughness={1} flatShading onBeforeCompile={paintStone} />
                </mesh>
            ))}
        </group>
    );
}

function Bush() {
    const pieces = useTune()['Pieces'];
    return (
        <>
            {[[0, 0.28, 0, 0.32], [0.25, 0.22, 0.1, 0.24], [-0.2, 0.2, -0.12, 0.26]].map(([x, y, z, r], i) => (
                <mesh key={i} position={[x, y, z]} castShadow>
                    <icosahedronGeometry args={[r, 1]} />
                    <meshStandardMaterial color={pieces.bush} roughness={1} flatShading onBeforeCompile={paintStone} />
                </mesh>
            ))}
        </>
    );
}

function Boulder() {
    const pieces = useTune()['Pieces'];
    return (
        <mesh position={[0, 0.35, 0]} scale={[0.75, 0.5, 0.65]} castShadow>
            <dodecahedronGeometry args={[1, 0]} />
            <meshStandardMaterial color={pieces.stone} roughness={1} flatShading onBeforeCompile={paintStone} />
        </mesh>
    );
}

function Pillar() {
    const pieces = useTune()['Pieces'];
    return (
        <>
            <mesh position={[0, 0.08, 0]} castShadow receiveShadow>
                <cylinderGeometry args={[0.5, 0.55, 0.16, 8]} />
                <meshStandardMaterial color={pieces.pillarEnds} roughness={1} onBeforeCompile={paintStone} />
            </mesh>
            <mesh position={[0, 0.9, 0]} castShadow receiveShadow>
                <cylinderGeometry args={[0.32, 0.36, 1.5, 16]} />
                <meshStandardMaterial color={pieces.pillar} roughness={1} onBeforeCompile={paintStone} />
            </mesh>
            <mesh position={[0, 1.72, 0]} castShadow>
                <cylinderGeometry args={[0.48, 0.38, 0.16, 8]} />
                <meshStandardMaterial color={pieces.pillarEnds} roughness={1} onBeforeCompile={paintStone} />
            </mesh>
        </>
    );
}

function Crate() {
    const pieces = useTune()['Pieces'];
    return (
        <mesh position={[0, 0.3, 0]} castShadow receiveShadow>
            <boxGeometry args={[0.6, 0.6, 0.6]} />
            <meshStandardMaterial color={pieces.crate} roughness={pieces.woodRough} onBeforeCompile={paintStone} />
        </mesh>
    );
}

function Barrel() {
    const pieces = useTune()['Pieces'];
    return (
        <>
            <mesh position={[0, 0.35, 0]} castShadow receiveShadow>
                <cylinderGeometry args={[0.28, 0.28, 0.7, 16]} />
                <meshStandardMaterial color={pieces.barrel} roughness={pieces.woodRough} onBeforeCompile={paintStone} />
            </mesh>
            {/* the iron hoops */}
            {[0.12, 0.58].map((y) => (
                <mesh key={y} position={[0, y, 0]}>
                    <torusGeometry args={[0.285, 0.018, 6, 24]} />
                    <meshStandardMaterial color={pieces.hoops} metalness={pieces.hoopShine} roughness={pieces.hoopRough} />
                </mesh>
            ))}
        </>
    );
}

function Rubble({ hex }: { hex: Hex }) {
    const pieces = useTune()['Pieces'];
    return (
        <>
            {Array.from({ length: 9 }, (_, i) => {
                const a = fixedRandom(hex, i + 60) * Math.PI * 2, out = Math.sqrt(fixedRandom(hex, i + 70)) * 0.65;
                const s = 0.06 + fixedRandom(hex, i + 80) * 0.12;
                return (
                    <mesh key={i} position={[Math.cos(a) * out, s * 0.4, Math.sin(a) * out]} scale={[s, s * 0.7, s]}
                        rotation={[fixedRandom(hex, i + 90) * 6, fixedRandom(hex, i + 95) * 6, 0]} castShadow>
                        <dodecahedronGeometry args={[1, 0]} />
                        <meshStandardMaterial color={pieces.stone} roughness={1} flatShading onBeforeCompile={paintStone} />
                    </mesh>
                );
            })}
        </>
    );
}

function Piece({ hex, feature }: { hex: Hex; feature: Feature }) {
    const newLightColor = useTune()['Object lights'].newLightColor;
    const seed = fixedRandom(hex, 33) * 100;
    switch (feature.kind) {
        case 'light':   return <Light color={feature.color ?? newLightColor} size={feature.size ?? 1} seed={seed} />;
        case 'brazier': return <Brazier seed={seed} />;
        case 'torch':   return <WallTorch seed={seed} />;
        case 'tree':    return <Tree seed={seed} />;
        case 'bush':    return <Bush />;
        case 'boulder': return <Boulder />;
        case 'pillar':  return <Pillar />;
        case 'crate':   return <Crate />;
        case 'barrel':  return <Barrel />;
        case 'rubble':  return <Rubble hex={hex} />;
        case 'thinTree': return <group scale={[0.55, 1.1, 0.55]}><Tree seed={seed} /></group>;
        default:        return null;
    }
}

// All the scene's features. Each stands on its hex, turned and sized; lights keep their own size as reach.
// The board's style picks each piece's picture (pictureOf in the rules): simple hex shapes on a Tiles board,
// real models on a Natural board. The rules for a piece are the same on both.
export function BoardFeatures({ features, heights, onHexClick, style }: { features: Record<string, Feature>; heights: Record<string, number>; onHexClick: Click; style: BoardStyle }) {
    return (
        <>
            <BoardModels features={features} heights={heights} onHexClick={onHexClick} style={style} />
            {Object.entries(features).map(([key, feature]) => {
                const picture = pictureOf(feature, style);
                if (picture.model) return null;       // drawn by BoardModels
                // a placed model on a Tiles board draws as its hex partner (a pine as the simple tree)
                const shown: Feature = picture.shape === feature.kind ? feature : { ...feature, kind: picture.shape as Feature['kind'] };
                const [q, r] = key.split(',').map(Number);
                const hex = { q, r };
                const [x, , z] = hexToWorld(hex, 1);
                // the saved facing, or the old random one (BoardModels.tsx). A wall torch always faces a whole side.
                const turn = feature.kind === 'torch' ? -shownTurn(hex, feature) * (Math.PI / 3) : facingOf(hex, feature);
                const scale = feature.kind === 'light' ? 1 : (feature.size ?? 1);
                return (
                    <group key={key} position={[x, 0.1 + liftOf(heights, hex), z]} rotation={[0, turn, 0]} scale={scale}
                        onClick={(e) => { e.stopPropagation(); onHexClick(hex, e); }}>
                        <Piece hex={hex} feature={shown} />
                    </group>
                );
            })}
        </>
    );
}
