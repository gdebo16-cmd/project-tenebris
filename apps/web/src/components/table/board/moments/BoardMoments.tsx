// Small moments on the board (Stage 2 polish), all looks only:
//   TurnSpotlight : a soft spotlight follows whoever's turn it is
//   HoverGlow     : the hex under the mouse glows faintly
//   PathPreview   : footprints show the way a selected token would walk
//   HitBurst      : a ring of light bursts out when a token is hurt (red) or healed (green)
import { useMemo, useRef } from 'react'
import { useFramesWhile, FRAMES } from '../frameDriver.tsx'
import { useFrame } from '@react-three/fiber'
import { Instance, Instances } from '@react-three/drei'
import { Color, type Mesh, type MeshBasicMaterial, type SpotLight } from 'three'
import { type Hex } from '@tenebris/rules/board'
import { hexToWorld, fixedRandom, liftOf } from '../ground/TableScenery.tsx'
import { useTune } from '../Tune.tsx'
import { spotOf } from '../followTarget.ts'

type Heights = Record<string, number>;

// ---- whose turn: a spotlight that glides to them ----

// Always there (so the scene's lights never change count, which would make the graphics card rebuild every
// material and flash); with nobody's turn it simply fades to dark.
// Its strength, width and colour: the 'Turn' group in Tune.tsx.
// who: the token it shines on: it follows that piece as it is drawn (walking), not where the token is going
export function TurnSpotlight({ at, who }: { at: [number, number, number] | null; who?: number | null }) {
    const tune = useTune();
    const { spotStrength: strength, spotAngle: angle, spotColor, spotSoftness, spotReach } = tune['Turn'];
    const on = tune['Show'].turnSpotlight;
    const light = useRef<SpotLight>(null);
    useFrame((_, delta) => {
        const l = light.current;
        if (!l) return;
        const ease = Math.min(1, delta * 7);       
        l.intensity += ((at && on ? strength : 0) - l.intensity) * ease;
        if (at) {
            const [x, y, z] = spotOf(who, at);
            l.target.position.x += (x - l.target.position.x) * ease;
            l.target.position.z += (z - l.target.position.z) * ease;
            l.target.position.y = y;
            l.position.set(l.target.position.x, y + 7, l.target.position.z + 0.5);
            l.target.updateMatrixWorld();
        }
    });
    return <spotLight ref={light} angle={angle} penumbra={spotSoftness} decay={2} distance={spotReach} intensity={0} color={spotColor} />;}

// The current turn's glowing ring on the board, under the token. aim: the red one instead, on the creature a player is
// aiming at from their phone remote (AimRing.tsx)
export function TurnRing({ at, who, aim = false }: { at: [number, number, number] | null; who?: number | null; aim?: boolean }) {
    const turn = useTune()['Turn'];
    const ringColor = aim ? turn.aimColor : turn.ringColor;
    const ringGlow = aim ? turn.aimGlow : turn.ringGlow;
    const ringOpacity = aim ? turn.aimOpacity : turn.ringOpacity;
    const ringRgb = useMemo(() => {
        const c = new Color(ringColor);
        return [c.r * ringGlow, c.g * ringGlow, c.b * ringGlow] as [number, number, number];   // brighter than white: the glow picks it up
    }, [ringColor, ringGlow]);
    const ring = useRef<Mesh>(null);
    useFramesWhile(FRAMES.gentle, !!at);     // it pulses by itself: the board keeps drawing gently (frameDriver.tsx)
    useFrame(({ clock }) => {
        const m = ring.current;
        if (!m || !at) return;
        const [x, y, z] = spotOf(who, at);          // under the piece as it is drawn (walking), not where it is going
        m.position.set(x, y + 0.006, z);
        const s = 1 + Math.sin(clock.elapsedTime * 2.5) * 0.05;
        m.scale.set(s, s, s);
    });
    if (!at) return null;
    return (
        <mesh ref={ring} rotation={[-Math.PI / 2, 0, 0]} raycast={() => null}>
            <ringGeometry args={[0.62, 0.82, 48]} />
            <meshBasicMaterial color={ringRgb} toneMapped={false} transparent opacity={ringOpacity} />
        </mesh>
    );
}

// ---- the hex under the mouse ----

export function HoverGlow({ hex, heights }: { hex: Hex | null; heights: Heights }) {
    const look = useTune()['Highlights'];
    if (!hex) return null;
    const [x, , z] = hexToWorld(hex, 1);
    const y = 0.108 + liftOf(heights, hex);
    // T4: a clear outline so the hex under the mouse is obvious even when the grid is off
    return (
        <group position={[x, y, z]} rotation={[-Math.PI / 2, 0, 0]}>
            <mesh raycast={() => null}>
                <circleGeometry args={[0.82, 6]} />
                <meshBasicMaterial color={look.hover} transparent opacity={look.hoverFill} depthWrite={false} />
            </mesh>
            <mesh raycast={() => null}>
                <ringGeometry args={[0.8, 0.97, 6]} />
                <meshBasicMaterial color={look.hover} transparent opacity={look.hoverEdge} depthWrite={false} />
            </mesh>
        </group>
    );
}

// ---- where a token would walk ----

// Footprints along the path: alternating left and right, turned the way they're walking. The last hex gets a ring.
// reach (turn economy E3): the steps up to path[reach] fit in the movement left; the ones after it are red, brighter
// and bigger, so they stand out on green grass (the first red was a dark dot that hardly showed).
// Their colours: 'Highlights' in Tune.tsx (pathOk, pathTooFar).
export function PathPreview({ path, heights, reach = Infinity }: { path: Hex[] | null; heights: Heights; reach?: number }) {
    const look = useTune()['Highlights'];
    const prints = useMemo(() => {
        if (!path || path.length < 2) return [];
        const out: { x: number; y: number; z: number; turn: number; far: boolean }[] = [];
        for (let i = 1; i < path.length; i++) {
            const [ax, , az] = hexToWorld(path[i - 1], 1);
            const [bx, , bz] = hexToWorld(path[i], 1);
            const turn = Math.atan2(bx - ax, bz - az);
            const y = 0.114 + liftOf(heights, path[i]);   // clear of the tile tops (0.1): at 0.105 the far prints lost to the grass (z-fighting)
            for (const [t, side] of [[0.35, -1], [0.75, 1]] as const) {      // two steps per hex
                const sx = Math.cos(turn) * 0.13 * side, sz = -Math.sin(turn) * 0.13 * side;
                out.push({ x: ax + (bx - ax) * t + sx, y, z: az + (bz - az) * t + sz, turn, far: i > reach });
            }
        }
        return out;
    }, [path, heights, reach]);
    if (!path || path.length < 2) return null;
    const end = path[path.length - 1];
    const [ex, , ez] = hexToWorld(end, 1);
    return (
        <group raycast={() => null}>
            {([false, true] as const).map((far) => {
                const some = prints.filter((p) => p.far === far);
                return some.length > 0 && (
                    // keyed by the count too: Instances keeps the room it was first given (limit), so a longer path
                    // would leave its extra footprints undrawn
                    <Instances key={`${far}:${some.length}`} limit={some.length} raycast={() => null}>
                        <circleGeometry args={[1, 12]} />
                        <meshBasicMaterial color={far ? look.pathTooFar : look.pathOk} transparent opacity={far ? look.pathFarOpacity : look.pathOkOpacity} depthWrite={false} />
                        {some.map((p, i) => (
                            <Instance key={i} position={[p.x, p.y, p.z]} rotation={[-Math.PI / 2, 0, p.turn]} scale={far ? [0.1, 0.16, 1] : [0.07, 0.12, 1]} />
                        ))}
                    </Instances>
                );
            })}
            <mesh position={[ex, 0.115 + liftOf(heights, end), ez]} rotation={[-Math.PI / 2, 0, 0]}>
                <ringGeometry args={[0.55, 0.68, 40]} />
                <meshBasicMaterial color={path.length - 1 > reach ? look.pathTooFar : look.pathOk} transparent opacity={look.pathEndOpacity} depthWrite={false} />
            </mesh>
        </group>
    );
}

// ---- hurt and healed ----

// A ring that bursts outward and fades. Changing `key` from outside starts a new one.
export function HitBurst({ heal }: { heal: boolean }) {
    const look = useTune()['Hits'];
    const ring = useRef<Mesh>(null);
    const age = useRef(0);
    // brighter than white (colour x glow), so the bloom makes it shine
    const burstRgb = useMemo(() => (heal ? new Color(look.healColor).multiplyScalar(look.healGlow) : new Color(look.hurtColor).multiplyScalar(look.hurtGlow))
        .toArray() as [number, number, number], [heal, look.healColor, look.healGlow, look.hurtColor, look.hurtGlow]);
    useFrame((_, delta) => {
        const m = ring.current;
        if (!m) return;
        age.current += delta;
        const t = Math.min(1, age.current / 0.6);
        const s = 0.4 + t * 1.4;
        m.scale.set(s, s, s);
        (m.material as MeshBasicMaterial).opacity = (1 - t) * look.opacity;
        m.visible = t < 1;
    });
    return (
        <mesh ref={ring} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.2, 0]} raycast={() => null}>
            <ringGeometry args={[0.7, 0.85, 40]} />
            <meshBasicMaterial color={burstRgb} toneMapped={false} transparent depthWrite={false} />
        </mesh>
    );
}
