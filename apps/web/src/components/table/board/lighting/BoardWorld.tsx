// The moving parts of the board's look: rain, snow, drifting fog, dust in the lamp light, and the DM's map picture.
// These only do the work (particles, shaders). Every colour, size and amount comes in as props from Tune.tsx, the
// board's style sheet, so tune them there (or live with ?tune in the address bar), not here.
// All looks only: none of it changes the rules.
import { useEffect, useMemo, useState } from 'react'
import { useFramesWhile, FRAMES } from '../frameDriver.tsx'
import { useFrame } from '@react-three/fiber'
import { AdditiveBlending, BufferAttribute, BufferGeometry, Color, DoubleSide, ShaderMaterial, SRGBColorSpace, TextureLoader, type Texture } from 'three'
import type { SceneMap } from '@tenebris/rules/board'
import { rimOuter } from '../ground/TableScenery.tsx'
import { waterTime } from '../ground/boardLooks.ts'
import { useTune } from '../Tune.tsx'

// the weather covers a square this wide, centred on the board (wider than the table)
const weatherArea = (radius: number) => rimOuter(radius) * 2 + 12;

// One shape of `count` points (or line ends), made again only when the count changes
function usePoints(count: number, perItem: number) {
    const geometry = useMemo(() => {
        const g = new BufferGeometry();
        g.setAttribute('position', new BufferAttribute(new Float32Array(Math.max(1, count) * perItem * 3), 3));
        return g;
    }, [count, perItem]);
    useEffect(() => () => geometry.dispose(), [geometry]);
    return geometry;
}

// ---- rain: short streaks falling fast, slightly slanted ----

export type RainLook = { count: number; speed: number; slant: number; length: number; color: string; opacity: number };

export function Rain({ radius, look }: { radius: number; look: RainLook }) {
    useFramesWhile(FRAMES.gentle);          // it moves by itself: the board keeps drawing gently (frameDriver.tsx)
    const area = weatherArea(radius);
    const count = Math.round(look.count);
    const drops = useMemo(() => Array.from({ length: count }, () => ({
        x: (Math.random() - 0.5) * area, y: Math.random() * 12, z: (Math.random() - 0.5) * area, speed: 1 + Math.random() * 0.45,
    })), [area, count]);
    const geometry = usePoints(count, 2);
    useFrame((_, delta) => {
        const pos = geometry.getAttribute('position') as BufferAttribute;
        drops.forEach((d, i) => {
            d.y -= look.speed * d.speed * delta; d.x += delta * look.slant;
            if (d.y < 0.1) { d.y = 10 + Math.random() * 2; d.x = (Math.random() - 0.5) * area; d.z = (Math.random() - 0.5) * area; }
            pos.setXYZ(i * 2, d.x, d.y, d.z);
            pos.setXYZ(i * 2 + 1, d.x - 0.04, d.y + look.length, d.z);       // the streak's tail
        });
        pos.needsUpdate = true;
    });
    return (
        <lineSegments geometry={geometry} frustumCulled={false} raycast={() => null}>
            <lineBasicMaterial color={look.color} transparent opacity={look.opacity} depthWrite={false} />
        </lineSegments>
    );
}

// ---- snow: soft flakes drifting down and swaying ----

export type SnowLook = { count: number; speed: number; sway: number; size: number; color: string; opacity: number };

export function Snow({ radius, look }: { radius: number; look: SnowLook }) {
    useFramesWhile(FRAMES.gentle);          // it moves by itself: the board keeps drawing gently (frameDriver.tsx)
    const area = weatherArea(radius);
    const count = Math.round(look.count);
    const flakes = useMemo(() => Array.from({ length: count }, () => ({
        x: (Math.random() - 0.5) * area, y: Math.random() * 10, z: (Math.random() - 0.5) * area,
        speed: 1 + Math.random(), phase: Math.random() * 6.28,
    })), [area, count]);
    const geometry = usePoints(count, 1);
    useFrame(({ clock }, delta) => {
        const pos = geometry.getAttribute('position') as BufferAttribute;
        const t = clock.elapsedTime;
        flakes.forEach((f, i) => {
            f.y -= look.speed * f.speed * delta;
            if (f.y < 0.1) { f.y = 9 + Math.random(); f.x = (Math.random() - 0.5) * area; f.z = (Math.random() - 0.5) * area; }
            pos.setXYZ(i, f.x + Math.sin(t * 0.8 + f.phase) * look.sway, f.y, f.z + Math.cos(t * 0.6 + f.phase) * look.sway * 0.8);
        });
        pos.needsUpdate = true;
    });
    return (
        <points geometry={geometry} frustumCulled={false} raycast={() => null}>
            <pointsMaterial color={look.color} size={look.size} sizeAttenuation={false} transparent opacity={look.opacity} depthWrite={false} />
        </points>
    );
}

// ---- fog: a few big soft layers low over the board, slowly drifting ----

export type FogLook = { color: string; thickness: number; low: number; high: number; drift: number };

const FOG_VERTEX = /* glsl */ `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
`;
const FOG_FRAGMENT = /* glsl */ `
uniform float uTime; uniform float uSeed; uniform vec3 uColor; uniform float uThickness; uniform float uDrift;
varying vec2 vUv;
float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(h(i), h(i + vec2(1, 0)), u.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), u.x), u.y); }
float fbm(vec2 p) { float v = 0.0, a = 0.5; for (int k = 0; k < 4; k++) { v += a * n(p); p *= 2.0; a *= 0.5; } return v; }
void main() {
    vec2 p = vUv * 4.0 + vec2(uTime * uDrift + uSeed, uTime * uDrift * 0.65);
    float cloud = smoothstep(0.35, 0.85, fbm(p));
    float edge = smoothstep(0.5, 0.3, distance(vUv, vec2(0.5)));       // fade out towards the edges of the layer
    gl_FragColor = vec4(uColor, cloud * edge * uThickness);
}
`;

function FogLayer({ y, seed, area, look }: { y: number; seed: number; area: number; look: FogLook }) {
    const material = useMemo(() => new ShaderMaterial({
        uniforms: { uTime: waterTime, uSeed: { value: seed }, uColor: { value: new Color() }, uThickness: { value: 0 }, uDrift: { value: 0 } },
        vertexShader: FOG_VERTEX, fragmentShader: FOG_FRAGMENT, transparent: true, depthWrite: false, side: DoubleSide,
    }), [seed]);
    if (typeof look.color === 'string') material.uniforms.uColor.value.set(look.color);
    else material.uniforms.uColor.value = look.color;
    material.uniforms.uThickness.value = look.thickness;
    material.uniforms.uDrift.value = look.drift;
    useEffect(() => () => material.dispose(), [material]);
    return (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, y, 0]} material={material} raycast={() => null}>
            <planeGeometry args={[area * 1.2, area * 1.2]} />
        </mesh>
    );
}

export function DriftingFog({ radius, look }: { radius: number; look: FogLook }) {
    useFramesWhile(FRAMES.gentle);          // it moves by itself: the board keeps drawing gently (frameDriver.tsx)
    const area = weatherArea(radius);
    return (
        <>
            <FogLayer y={look.low} seed={0} area={area} look={look} />
            <FogLayer y={look.high} seed={7.3} area={area} look={look} />
        </>
    );
}

// ---- dust drifting slowly through the lamp light ----
// (Our own instead of drei's Sparkles: Sparkles divides by the distance to each speck's centre, and when a speck
// lands exactly on a pixel centre that's a divide by zero. The glow effect then smeared that one broken pixel into
// a big black box across the screen: the flash. Here the brightness can never go above 1.)

// color: a colour, or a shared Color object that changes by itself (the live, gliding mood colour: moodGlide.ts)
export type DustLook = { count: number; size: number; brightness: number; height: number; color: string | Color };

const DUST_VERTEX = /* glsl */ `
uniform float uTime; uniform float uSize;
attribute float aSeed;
varying float vFade;
void main() {
    vec3 p = position;
    p.x += sin(uTime * 0.12 + aSeed * 6.28) * 0.6;        // drift slowly in small loops
    p.y += sin(uTime * 0.09 + aSeed * 12.0) * 0.4;
    p.z += cos(uTime * 0.10 + aSeed * 9.0) * 0.6;
    vFade = 0.5 + 0.5 * sin(uTime * 0.8 + aSeed * 20.0);   // each speck brightens and fades in its own rhythm
    gl_PointSize = uSize;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
}
`;
const DUST_FRAGMENT = /* glsl */ `
uniform vec3 uColor; uniform float uBrightness;
varying float vFade;
void main() {
    float d = distance(gl_PointCoord, vec2(0.5));
    float soft = clamp(1.0 - d * 2.0, 0.0, 1.0);           // 1 in the middle, 0 at the edge: always a safe number
    gl_FragColor = vec4(uColor, soft * soft * vFade * uBrightness);
}
`;

export function Dust({ radius, look }: { radius: number; look: DustLook }) {
    useFramesWhile(FRAMES.drift);           // slow motes: a few pictures a second are enough (frameDriver.tsx)          // it moves by itself: the board keeps drawing gently (frameDriver.tsx)
    const count = Math.round(look.count);
    const geometry = useMemo(() => {
        const g = new BufferGeometry();
        const pos = new Float32Array(count * 3), seed = new Float32Array(count);
        const outer = rimOuter(radius);
        for (let i = 0; i < count; i++) {
            pos.set([(Math.random() - 0.5) * outer * 1.8, 0.5 + Math.random() * look.height, (Math.random() - 0.5) * outer * 1.8], i * 3);
            seed[i] = Math.random();
        }
        g.setAttribute('position', new BufferAttribute(pos, 3));
        g.setAttribute('aSeed', new BufferAttribute(seed, 1));
        return g;
    }, [radius, count, look.height]);
    const material = useMemo(() => new ShaderMaterial({
        uniforms: { uTime: waterTime, uColor: { value: new Color() }, uSize: { value: 3 }, uBrightness: { value: 0.45 } },
        vertexShader: DUST_VERTEX, fragmentShader: DUST_FRAGMENT,
        transparent: true, depthWrite: false, blending: AdditiveBlending,
    }), []);
    material.uniforms.uColor.value.set(look.color);
    material.uniforms.uSize.value = look.size;
    material.uniforms.uBrightness.value = look.brightness;
    useEffect(() => () => geometry.dispose(), [geometry]);
    useEffect(() => () => material.dispose(), [material]);
    return <points geometry={geometry} material={material} frustumCulled={false} raycast={() => null} />;
}

// ---- a map picture over the hexes ----

// Load the DM's picture. A broken link, or a site that doesn't allow its pictures to be used elsewhere, gives null.
function usePicture(url?: string) {
    const [texture, setTexture] = useState<Texture | null>(null);
    useEffect(() => {
        setTexture(null);
        if (!url) return;
        let current = true;
        const loader = new TextureLoader();
        loader.setCrossOrigin('anonymous');
        loader.load(url, (t) => { if (current) { t.colorSpace = SRGBColorSpace; t.anisotropy = 16; setTexture(t); } },
            undefined, () => { if (current) { console.warn('Map picture did not load:', url); setTexture(null); } });
        return () => { current = false; };
    }, [url]);
    return texture;
}

// The map picture is drawn from BoardCanvas.tsx (not Tune.tsx), so it reads its look with useTune: 'Map' in Tune.tsx
export function MapPicture({ map }: { map?: SceneMap | null }) {
    const look = useTune()['Map'];
    const picture = usePicture(map?.url);
    if (!map || !picture) return null;
    const img = picture.image as { width: number; height: number };
    const height = map.size * (img.height / img.width);
    return (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.1015, 0]} receiveShadow raycast={() => null}>
            <planeGeometry args={[map.size, height]} />
            <meshStandardMaterial map={picture} roughness={look.roughness} />
        </mesh>
    );
}
