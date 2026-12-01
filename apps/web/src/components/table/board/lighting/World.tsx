// The world around the board (camera track C3, spec: docs/specs/board-camera.md): the board as an island in its own
// landscape, in the scene's mood. Drawn instead of the felt when the scene's Room is off.
//   ground : the land beyond the table, in the mood's colour with soft patches
//   fade   : the land melts into the background colour further out (measured from the board's middle, not the camera,
//            so it looks the same with the flat and the perspective camera)
//   hills  : a ring of low dark shapes far out, half faded, that show when the camera tilts
//   sky    : a dome from a deep top colour down to the horizon (the mood's background), seen when the camera tilts
// Every colour and distance: Tune.tsx -> 'World'. Looks only.
import { useEffect, useMemo } from 'react'
import { BackSide, Color, ConeGeometry, ShaderMaterial, type BufferGeometry, type Material } from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { type SceneMood } from '@tenebris/rules/board'
import { rimOuter } from '../ground/TableScenery.tsx'
import { seededRandom } from '../ground/wallKinds.ts'

type Shader = Parameters<Material['onBeforeCompile']>[0];
export type WorldLook = {
    on: boolean; landDay: string; landDawn: string; landDusk: string; landNight: string; landDungeon: string;
    patches: number; fadeFrom: number; fadeTo: number; hills: number; hillHigh: number; hillFar: number; hillFade: number; sky: boolean; skyTop: string;
};
const LAND: Record<SceneMood, keyof WorldLook> = { day: 'landDay', dawn: 'landDawn', dusk: 'landDusk', night: 'landNight', dungeon: 'landDungeon' };

// Fade a standard material into `fadeColor` between two distances from the board's middle; `patches` darkens and
// lightens the land in big soft blotches (0 = an even colour)
function fadeShader(fadeColor: string, from: number, to: number, most: number, patches: number) {
    const color = new Color(fadeColor);
    return (shader: Shader) => {
        Object.assign(shader.uniforms, { uFadeColor: { value: color }, uFadeFrom: { value: from }, uFadeTo: { value: to }, uFadeMost: { value: most }, uPatches: { value: patches } });
        shader.vertexShader = shader.vertexShader
            .replace('#include <common>', '#include <common>\nvarying vec3 vWorldPos;')
            .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
        shader.fragmentShader = shader.fragmentShader
            .replace('#include <common>', `#include <common>
uniform vec3 uFadeColor; uniform float uFadeFrom; uniform float uFadeTo; uniform float uFadeMost; uniform float uPatches;
varying vec3 vWorldPos;
float worldHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float worldNoise(vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(worldHash(i), worldHash(i + vec2(1, 0)), u.x), mix(worldHash(i + vec2(0, 1)), worldHash(i + vec2(1, 1)), u.x), u.y); }`)
            .replace('#include <color_fragment>', `#include <color_fragment>
float blotch = worldNoise(vWorldPos.xz * 0.08) * 0.6 + worldNoise(vWorldPos.xz * 0.35) * 0.4;
diffuseColor.rgb *= 1.0 + (blotch - 0.5) * uPatches;`)
            .replace('#include <dithering_fragment>', `float far = smoothstep(uFadeFrom, uFadeTo, length(vWorldPos.xz));
gl_FragColor.rgb = mix(gl_FragColor.rgb, uFadeColor, far * uFadeMost);
#include <dithering_fragment>`);
    };
}

// The ring of hills: low, wide cones of a few sides, the same every time for the same board size
function buildHills(outer: number, look: WorldLook): BufferGeometry | null {
    const rnd = seededRandom(1337 + Math.round(outer));
    const count = Math.round(look.hills);
    if (count <= 0) return null;
    const pieces: BufferGeometry[] = [];
    for (let i = 0; i < count; i++) {
        const angle = (i / count) * Math.PI * 2 + (rnd() - 0.5) * 0.25;
        const far = outer * look.hillFar * (0.85 + rnd() * 0.45);
        const wide = outer * (0.18 + rnd() * 0.22), high = look.hillHigh * (0.5 + rnd() * 0.9);
        const g = new ConeGeometry(wide, high, 7, 1).toNonIndexed();
        g.rotateY(rnd() * Math.PI);
        g.translate(Math.cos(angle) * far, high / 2 - 0.3, Math.sin(angle) * far);
        pieces.push(g);
    }
    const joined = mergeGeometries(pieces);
    pieces.forEach((p) => p.dispose());
    joined?.computeVertexNormals();
    return joined;
}

const SKY_VERTEX = /* glsl */ `
varying vec3 vDir;
void main() { vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
`;
const SKY_FRAGMENT = /* glsl */ `
uniform vec3 uTop; uniform vec3 uHorizon;
varying vec3 vDir;
void main() { gl_FragColor = vec4(mix(uHorizon, uTop, smoothstep(-0.02, 0.45, vDir.y)), 1.0); }
`;

export function World({ look, moodName, background, radius }: { look: WorldLook; moodName: SceneMood; background: string; radius: number }) {
    const outer = rimOuter(radius);
    const land = look[LAND[moodName]] as string;
    const groundFade = useMemo(() => fadeShader(background, outer * look.fadeFrom, outer * look.fadeTo, 1, look.patches), [background, outer, look.fadeFrom, look.fadeTo, look.patches]);
    const hillFade = useMemo(() => fadeShader(background, outer * look.fadeFrom, outer * look.fadeTo, look.hillFade, 0), [background, outer, look.fadeFrom, look.fadeTo, look.hillFade]);
    const hills = useMemo(() => buildHills(outer, look), [outer, look.hills, look.hillHigh, look.hillFar]);   // eslint-disable-line react-hooks/exhaustive-deps
    useEffect(() => () => hills?.dispose(), [hills]);
    const sky = useMemo(() => new ShaderMaterial({
        uniforms: { uTop: { value: new Color() }, uHorizon: { value: new Color() } },
        vertexShader: SKY_VERTEX, fragmentShader: SKY_FRAGMENT, side: BackSide, depthWrite: false,
    }), []);
    sky.uniforms.uTop.value.set(look.skyTop);
    sky.uniforms.uHorizon.value.set(background);
    useEffect(() => () => sky.dispose(), [sky]);
    const hillColor = useMemo(() => new Color(land).multiplyScalar(0.55), [land]);
    const fadeKey = `${background}:${look.fadeFrom}:${look.fadeTo}:${look.patches}:${look.hillFade}`;
    return (
        <>
            {/* the land beyond the table, just under its rim */}
            <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.16, 0]} receiveShadow raycast={() => null}>
                <circleGeometry args={[outer * look.fadeTo * 1.4, 96]} />
                <meshStandardMaterial key={`g:${fadeKey}`} color={land} roughness={1} onBeforeCompile={groundFade} />
            </mesh>
            {hills && (
                <mesh geometry={hills} raycast={() => null}>
                    <meshStandardMaterial key={`h:${fadeKey}`} color={hillColor} roughness={1} flatShading onBeforeCompile={hillFade} />
                </mesh>
            )}
            {look.sky && (
                <mesh material={sky} raycast={() => null} renderOrder={-1}>
                    <sphereGeometry args={[900, 32, 16]} />
                </mesh>
            )}
        </>
    );
}
