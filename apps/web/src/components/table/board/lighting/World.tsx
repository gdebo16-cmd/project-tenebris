// The world around the board (camera track C3, spec: docs/specs/board-camera.md): the board as an island in its own
// landscape, in the scene's mood. Drawn instead of the felt when the scene's Room is off.
//   ground : the land beyond the table: a ground photo (grass, moss, dirt…) tiled across it, tinted by the mood's
//            land colour, with soft patches. With picture off (or while the photo loads), a plain colour.
//   haze   : the land fades into the mood's horizon colour with distance, gently near the board and thicker far away
//            (exponential, like real air; measured from the board's middle, so it looks the same with both cameras)
//   hills  : a ring of low dark shapes far out, half faded, that show when the camera tilts
//   sky    : a dome from a deep top colour down to the horizon (the mood's horizon colour), seen when the camera tilts
// Every colour and distance: Tune.tsx -> 'World'. Looks only.
import { Suspense, useEffect, useMemo, useRef, type ReactNode, type RefCallback } from 'react'
import { useFrame } from '@react-three/fiber'
import { useTexture } from '@react-three/drei'
import { BackSide, Color, ConeGeometry, RepeatWrapping, ShaderMaterial, SRGBColorSpace, type BufferGeometry, type Material } from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { type SceneMood } from '@tenebris/rules/board'
import { rimOuter, Fallback } from '../ground/TableScenery.tsx'
import { seededRandom } from '../ground/wallKinds.ts'
import { liveMood } from './moodGlide.ts'
import { useTune } from '../Tune.tsx'

type Shader = Parameters<Material['onBeforeCompile']>[0];
export type WorldLook = {
    on: boolean; groundSize: number; groundDrop: number; picture: boolean; groundPicture: string; tileSize: number;
    landDay: string; landDawn: string; landDusk: string; landNight: string; landDungeon: string;
    patches: number; patchBig: number; patchSmall: number; hazeFrom: number; hazeThickness: number;
    hills: number; hillHigh: number; hillFar: number; hillFade: number; hillShade: number;
    sky: boolean; skyTop: string; skySize: number; skyBlendFrom: number; skyBlendTo: number;
};
const LAND: Record<SceneMood, keyof WorldLook> = { day: 'landDay', dawn: 'landDawn', dusk: 'landDusk', night: 'landNight', dungeon: 'landDungeon' };

// Haze: a standard material disappears into the `horizon` colour with distance from the board's middle, the way far
// land does outdoors (aerial perspective). It starts at `from` and grows exponentially: every `thickness` of distance
// hides about two thirds of what's left, so it's faint near the board and thick far away, with no band. By `edge`
// (the ground's own edge) it is fully horizon-coloured, so the ground never shows where it ends.
// `most`: how far it can go (1 = all the way). `patches` darkens and lightens the land in big soft blotches
// (0 = an even colour), mixing one big and one small size of blotch.
// The horizon colour is the live one (moodGlide.ts): one shared Color, so the haze glides with the time of day.
type Haze = { from: number; thickness: number; edge: number; most: number; patches: number; patchBig: number; patchSmall: number };
function fadeShader({ from, thickness, edge, most, patches, patchBig, patchSmall }: Haze) {
    const color = liveMood.horizon;
    return (shader: Shader) => {
        Object.assign(shader.uniforms, { uFadeColor: { value: color }, uHazeFrom: { value: from }, uHazeThickness: { value: Math.max(0.001, thickness) },
            uHazeEdge: { value: edge }, uFadeMost: { value: most }, uPatches: { value: patches }, uPatchBig: { value: patchBig }, uPatchSmall: { value: patchSmall } });
        shader.vertexShader = shader.vertexShader
            .replace('#include <common>', '#include <common>\nvarying vec3 vWorldPos;')
            .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
        shader.fragmentShader = shader.fragmentShader
            .replace('#include <common>', `#include <common>
uniform vec3 uFadeColor; uniform float uHazeFrom; uniform float uHazeThickness; uniform float uHazeEdge; uniform float uFadeMost; uniform float uPatches;
uniform float uPatchBig; uniform float uPatchSmall;
varying vec3 vWorldPos;
float worldHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float worldNoise(vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(worldHash(i), worldHash(i + vec2(1, 0)), u.x), mix(worldHash(i + vec2(0, 1)), worldHash(i + vec2(1, 1)), u.x), u.y); }`)
            .replace('#include <color_fragment>', `#include <color_fragment>
float blotch = worldNoise(vWorldPos.xz * uPatchBig) * 0.6 + worldNoise(vWorldPos.xz * uPatchSmall) * 0.4;
diffuseColor.rgb *= 1.0 + (blotch - 0.5) * uPatches;`)
            .replace('#include <dithering_fragment>', `float hazeAt = length(vWorldPos.xz);
float far = 1.0 - exp(-max(0.0, hazeAt - uHazeFrom) / uHazeThickness);
far = max(far, smoothstep(uHazeEdge * 0.8, uHazeEdge, hazeAt));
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
uniform vec3 uTop; uniform vec3 uHorizon; uniform float uBlendFrom; uniform float uBlendTo;
varying vec3 vDir;
void main() { gl_FragColor = vec4(mix(uHorizon, uTop, smoothstep(uBlendFrom, uBlendTo, vDir.y)), 1.0); }
`;

// The ground photo set (Tune -> World -> groundPicture: a folder in assets/textures/surfaces): its colours, its bumps
// (normal: which way each tiny spot faces, so the sun picks out the clumps) and how matte each spot is (rough),
// repeated like tiles across the whole land. tileSize: how wide one copy of the photo is.
function useGroundPictures(folder: string, groundSize: number, tileSize: number) {
    const loaded = useTexture({
        map: `/textures/surfaces/${folder}/color.jpg`,
        normalMap: `/textures/surfaces/${folder}/normal.jpg`,
        roughnessMap: `/textures/surfaces/${folder}/rough.jpg`,
    });
    // Copies: the board's own tiles use these same photos, and the land repeats them very differently
    const pictures = useMemo(() => ({ map: loaded.map.clone(), normalMap: loaded.normalMap.clone(), roughnessMap: loaded.roughnessMap.clone() }), [loaded]);
    useEffect(() => () => Object.values(pictures).forEach((p) => p.dispose()), [pictures]);
    useMemo(() => {
        const repeat = (groundSize * 2) / tileSize;     // how many copies fit across the whole ground
        for (const picture of Object.values(pictures)) {
            picture.wrapS = picture.wrapT = RepeatWrapping;
            picture.repeat.set(repeat, repeat);
            picture.anisotropy = 16;                    // stays sharp when the camera looks along the ground
            picture.needsUpdate = true;
        }
        pictures.map.colorSpace = SRGBColorSpace;
    }, [pictures, groundSize, tileSize]);
    return pictures;
}

// The land: a big flat circle just under the table's rim. Its material goes inside.
function GroundMesh({ look, children }: { look: WorldLook; children: ReactNode }) {
    return (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -look.groundDrop, 0]} receiveShadow raycast={() => null}>
            <circleGeometry args={[look.groundSize, 96]} />
            {children}
        </mesh>
    );
}

// The land with the ground photo on it: tinted by the mood's land colour (white = the photo as it is), still fading
// out into the distance and blotched with patches (both break up the repeating photo)
function PictureGround({ look, land, fade, fadeKey, tint }: { look: WorldLook; land: string; fade: (shader: Shader) => void; fadeKey: string; tint: RefCallback<TintedMaterial> }) {
    const pictures = useGroundPictures(look.groundPicture, look.groundSize, look.tileSize);
    return (
        <GroundMesh look={look}>
            <meshStandardMaterial ref={tint} key={`gp:${look.groundPicture}:${fadeKey}`} {...pictures} color={land} onBeforeCompile={fade} />
        </GroundMesh>
    );
}

// A material whose colour glides with the time of day (the ground and the hills)
type TintedMaterial = Material & { color: Color };

export function World({ look, moodName, radius }: { look: WorldLook; moodName: SceneMood; radius: number }) {
    const outer = rimOuter(radius);
    const land = look[LAND[moodName]] as string;
    // the land's colour glides to the new mood's at the sun's pace (moodGlide.ts), like everything else
    const speed = useTune()['Lights'].sunGlide;
    const landNow = useRef<Color | null>(null);
    landNow.current ??= new Color(land);
    const grounds = useRef(new Set<TintedMaterial>()), hillMaterials = useRef(new Set<TintedMaterial>());
    const tintGround: RefCallback<TintedMaterial> = (m) => { if (!m) return; grounds.current.add(m); return () => { grounds.current.delete(m); }; };
    const tintHills: RefCallback<TintedMaterial> = (m) => { if (!m) return; hillMaterials.current.add(m); return () => { hillMaterials.current.delete(m); }; };
    const goalLand = useMemo(() => new Color(), []);
    useFrame((_, delta) => {
        const now = landNow.current!;
        now.lerp(goalLand.set(land), 1 - Math.exp(-speed * Math.min(delta, 0.1)));
        for (const m of grounds.current) m.color.copy(now);
        for (const m of hillMaterials.current) m.color.copy(now).multiplyScalar(look.hillShade);
    });
    // the haze starts and thickens in board sizes (Tune -> World: hazeFrom, hazeThickness), measured from the board's middle
    const haze = { from: outer * look.hazeFrom, thickness: outer * look.hazeThickness, edge: look.groundSize, patchBig: look.patchBig, patchSmall: look.patchSmall };
    const hazeKey = `${look.hazeFrom}:${look.hazeThickness}:${look.groundSize}:${look.patchBig}:${look.patchSmall}`;
    const groundFade = useMemo(() => fadeShader({ ...haze, most: 1, patches: look.patches }), [hazeKey, outer, look.patches]);         // eslint-disable-line react-hooks/exhaustive-deps
    const hillFade = useMemo(() => fadeShader({ ...haze, most: look.hillFade, patches: 0 }), [hazeKey, outer, look.hillFade]);           // eslint-disable-line react-hooks/exhaustive-deps
    const hills = useMemo(() => buildHills(outer, look), [outer, look.hills, look.hillHigh, look.hillFar]);   // eslint-disable-line react-hooks/exhaustive-deps
    useEffect(() => () => hills?.dispose(), [hills]);
    const sky = useMemo(() => new ShaderMaterial({
        uniforms: { uTop: { value: new Color() }, uHorizon: { value: new Color() }, uBlendFrom: { value: 0 }, uBlendTo: { value: 1 } },
        vertexShader: SKY_VERTEX, fragmentShader: SKY_FRAGMENT, side: BackSide, depthWrite: false,
    }), []);
    sky.uniforms.uTop.value.set(look.skyTop);
    sky.uniforms.uHorizon.value = liveMood.horizon;     // shared and gliding (moodGlide.ts)
    sky.uniforms.uBlendFrom.value = look.skyBlendFrom;
    sky.uniforms.uBlendTo.value = look.skyBlendTo;
    useEffect(() => () => sky.dispose(), [sky]);
    const hillColor = useMemo(() => new Color(land).multiplyScalar(look.hillShade), [land, look.hillShade]);
    // the materials are rebuilt when any of these change (their shader reads them only once, when it's built)
    const fadeKey = `${hazeKey}:${outer}:${look.patches}:${look.hillFade}`;
    const plainGround = (
        <GroundMesh look={look}>
            <meshStandardMaterial ref={tintGround} key={`g:${fadeKey}`} color={land} roughness={1} onBeforeCompile={groundFade} />
        </GroundMesh>
    );
    return (
        <>
            {/* the land beyond the table: the ground photo, or the plain colour (picture off, while the photo loads, or if
                it can't load: a wrong groundPicture name shows the plain land, never a black board). Keyed by the
                picture's name, so choosing another one tries again. */}
            {look.picture
                ? <Fallback key={look.groundPicture} plain={plainGround}>
                    <Suspense fallback={plainGround}><PictureGround look={look} land={land} fade={groundFade} fadeKey={fadeKey} tint={tintGround} /></Suspense>
                </Fallback>
                : plainGround}
            {hills && (
                <mesh geometry={hills} raycast={() => null}>
                    <meshStandardMaterial ref={tintHills} key={`h:${fadeKey}`} color={hillColor} roughness={1} flatShading onBeforeCompile={hillFade} />
                </mesh>
            )}
            {look.sky && (
                <mesh material={sky} raycast={() => null} renderOrder={-1}>
                    <sphereGeometry args={[look.skySize, 32, 16]} />
                </mesh>
            )}
        </>
    );
}
