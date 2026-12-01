// Tune.tsx: the board's look, in one place. A style sheet for the 3D board.
//
// BoardCanvas.tsx is the game (hexes, walls, tokens, fog of war, the camera, clicks). This file is how it all LOOKS:
// the canvas itself, the sky and lights, the mood colours, the table and the room, the weather, the dust, the grid
// lines, the turn spotlight, the light objects, and the lens effects. Change the look here, nowhere else.
//
//   1. TUNE (just below) holds every number and colour, in groups. Each group is one folder in the slider panel.
//   2. Add ?tune to the board's address (…/maps/11?tune) and the slider panel opens. Every change shows at once.
//      "Copy values" puts a fresh TUNE on the clipboard: paste it over the TUNE below to keep what you tuned.
//      Without ?tune nobody sees the panel, and the board uses TUNE as written.
//   3. The pieces further down are plain JSX. Swap a material, add an effect inside <EffectComposer>, add a mesh:
//      if it needs a slider, add a value to its group in TUNE and read it with useTune().
//
// Looks only: nothing here changes the rules, and nothing here is saved on the server.
import { createContext, Suspense, useContext, useMemo, useRef, type ReactNode } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { PerspectiveCamera, OrthographicCamera } from '@react-three/drei'
import { Environment } from '@react-three/drei'
import { EffectComposer, N8AO, Bloom, Vignette, ToneMapping } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'
import { Leva, useControls, button, levaStore } from 'leva'
import { Color, type Mesh } from 'three'
import { type SceneLook, type SceneMood } from '@tenebris/rules/board'
import { Tabletop, rimOuter } from './ground/TableScenery.tsx'
import { type BoardFrame } from './ground/hexMath.ts'
import { waterTime } from './ground/boardLooks.ts'
import { Rain, Snow, DriftingFog, Dust } from './lighting/BoardWorld.tsx'
import { World } from './lighting/World.tsx'
import { useGraphics } from '../../../features/table/hooks/graphicsSettings.ts'
import { startZoom } from '../../../features/table/hooks/tableUtils.ts'

// ======================================================================================================
// TUNE: the style sheet. Group name = the folder in the panel. Colours are '#rrggbb'.
// ======================================================================================================
export const TUNE = {
    // ---- what is drawn at all (handy for finding which piece causes a problem) ----
    'Show': { sky: true, lights: true, effects: true, weather: true, dust: true, grid: true, turnSpotlight: true, objectLights: true },

    // ---- one group per mood: the scene's mood (Settings) picks which one is used ----
    'Mood: day':     { background: '#14110d', skyLight: 0.3,  lamp: '#ffe6c4', lampPower: 0.41, sun: '#fff4e0', sunPower: 0.4,  sunPosition: [6, 20, 9],   sky: '#ffe9cc', ground: '#ffe49c', roomPower: 0.23, dust: '#ffdcae', vignette: 0.3 },
    'Mood: dawn':    { background: '#1a1014', skyLight: 0.2,  lamp: '#ffb070', lampPower: 0.54, sun: '#fd4979', sunPower: 0.37, sunPosition: [18, 5, 6],   sky: '#ffb070', ground: '#83273f', roomPower: 0.47, dust: '#ffd0b0', vignette: 0.55 },
    'Mood: dusk':    { background: '#140c12', skyLight: 0.12, lamp: '#d67777', lampPower: 0.07, sun: '#fc7259', sunPower: 0.04, sunPosition: [-16, 4.2, 7], sky: '#ff7535', ground: '#7e232e', roomPower: 0.17, dust: '#dc5155', vignette: 0.76 },
    'Mood: night':   { background: '#07080e', skyLight: 0.1,  lamp: '#9fb6ff', lampPower: 0.32, sun: '#7d93d8', sunPower: 0.24, sunPosition: [8, 16, 10],  sky: '#4a5a82', ground: '#1b2037', roomPower: 0.24, dust: '#b8c8ff', vignette: 0.72 },
    'Mood: dungeon': { background: '#020101', skyLight: 0.1,  lamp: '#ffb070', lampPower: 0,    sun: '#ffcf99', sunPower: 0,    sunPosition: [6, 20, 9],   sky: '#2a221c', ground: '#050403', roomPower: 0.1,  dust: '#ffcf99', vignette: 0.85 },

    // ---- the lights (each mood's powers are multiplied by these) ----
    'Lights': { sunScale: 0.01, lampScale: 500, lampHeight: 9, lampReach: 30, fillMin: 0.2, fillScale: 5.3, shadowBias: -0.0003, shadowNormalBias: 0.03 },

    // ---- the lens: the canvas's exposure and the effects drawn over the finished picture, in this order ----
    'Canvas':   { exposure: 1.5, toneMapping: 'ACES_FILMIC', multisampling: 4 },
    'AO':       { on: true, radius: 1.2, intensity: 2.2, distanceFalloff: 1, halfRes: true, color: '#000000' },
    'Bloom':    { on: true, threshold: 0.85, smoothing: 0.2, intensity: 0.7 },
    'Vignette': { on: true, offset: 0.3, darknessScale: 1 },

    // ---- the world around the board (camera track C3, lighting/World.tsx): instead of felt when the Room is off ----
    //   land…: the land's colour in each mood; patches: how blotchy it is; fadeFrom / fadeTo: where the land starts and finishes
    //   melting into the background (times the board's size); hills / hillHigh / hillFar: the ring of hills; hillFade: how
    //   much they fade (1 = gone); sky / skyTop: the dome seen when the camera tilts, and its top colour
    'World': { on: true, landDay: '#46552f', landDawn: '#4b4a34', landDusk: '#3b3530', landNight: '#1b2219', landDungeon: '#151316', patches: 0.35, fadeFrom: 1.1, fadeTo: 3.2, hills: 36, hillHigh: 3, hillFar: 2.6, hillFade: 0.7, sky: true, skyTop: '#0b1220' },

    // ---- the table: the felt and the wooden rim; with the scene's Room on, a real table in a dim room with candles ----
    'Table': { felt: '#2a1d14', wood: '#5b3a22' },
    'Room':  { tableOverhang: 4, tableThickness: 1.2, tableTop: -0.12, floorY: -14, floorColor: '#1b130d', floorRoughness: 1, candleSize: 2.2, candleOut: 1.4, wax: '#efe4cc', flame: '#33b8ff', flameGlow: 10 },

    // ---- the weather the scene picks (Settings), and dust in the lamp light ----
    'Rain': { count: 2400, speed: 18, slant: 1.5, length: 0.45, color: '#a8c0ff', opacity: 0.35 },
    'Snow': { count: 2600, speed: 0.6, sway: 0.25, size: 3, color: '#ffffff', opacity: 0.85 },
    'Fog':  { color: '#ffffff', thickness: 0.16, low: 0.3, high: 0.8, drift: 0.02 },
    'Dust': { count: 160, size: 3, brightness: 0.45, height: 5 },   // its colour comes from the mood

    // ---- the hex grid lines (the scene's Grid setting picks on / faint / off) ----
    'Grid': { color: '#6b5236', glow: '#382410', glowStrength: 0.45, roughness: 0.75, edgeInner: 0.91, edgeOuter: 1.035, opacityOn: 0.85, opacityFaint: 0.35 },

    // ---- whose turn it is ----
    'Turn': { spotStrength: 500, spotAngle: 0.14, spotColor: '#fff0c8', ringColor: '#ffd966', ringGlow: 2.4 },

    // ---- roofs (T10): sloped on every side over each patch of Roof hexes, sitting on the walls ----
    //   slope: how steep; maxRise: the highest a ridge gets; overhang: how far the eaves reach out past the roof hexes
    //   (about 0.87 reaches the middle of the walls around them); eaveDrop: how far the eaves dip; eaveLift: above the walls
    //   insideOpacity: how solid a roof is while a token stands under it; editorOpacity: in the Map Editor; fadeSpeed: how quickly
    'Roofs': { color: '#7a3f2c', roughness: 0.8, slope: 0.6, maxRise: 1.8, overhang: 1.1, eaveDrop: 0.12, eaveLift: 0.02, insideOpacity: 0.15, editorOpacity: 0.35, fadeSpeed: 6 },

    // ---- wall types (W2, wallKinds.ts), in the style of Gabriel's Prism diorama: cool blue-grey ashlar, dark mortar, moss ----
    //   stoneTint: how much each block's shade differs; castleThick: a castle wall's thickness; courseHigh: one row of blocks;
    //   moss / mossAmount: the moss on upward faces; wood: palisade stakes; plaster / timber: the plaster wall
    //   tall: how tall every wall is (H1: a token is ~1.6, so walls are ~2.6); the painted roofs and houses sit on it
    //   gateHigh: how tall a gatehouse is (a Gate in a castle wall, W5); iron: the bands on its doors
    //   pictures: the stone and wood picture sets on (W3); pictureBoost: how much brighter the colour under a picture is
    'Walls': { stone: '#7c8591', stoneTint: 0.16, mortar: '#2a2d33', moss: '#53683a', mossAmount: 0.75, castleThick: 0.62, courseHigh: 0.2, tall: 2.6, gateHigh: 3.3, iron: '#26272b', pictures: true, pictureBoost: 1.8, wood: '#4a3a2c', plaster: '#a99f8d', timber: '#2f241b' },

    // ---- castle towers (W4, Towers.tsx): the stone is the Walls group's ----
    //   tall: how tall (the walls are 1.2); side: how wide; roofHigh / roofOverhang: the slate roof on a Roofed tower
    'Towers': { tall: 4.6, side: 1.6, slate: '#363c46', roofHigh: 1.7, roofOverhang: 0.18 },

    // ---- buildings, drawn as medieval town houses (Houses.tsx, town houses H2–H4): stone below, timber and plaster above ----
    //   groundHigh: the stone floor; upperHigh: the timber floor; jetty: how far it juts out; roofPitch: degrees (steep);
    //   roofOverhang: the eaves; pad: how far the walls stand out from the floor hexes' middles; slate: the roof
    //   doorWide / doorHigh: the doorway (a token is ~1 x 1.6); windowWide / windowHigh: a window; beam: timber thickness
    //   The stone is the Walls group's; the door's wood and opening the Doors group's; the cutaway fade the Roofs group's.
    'Houses': { plaster: '#c9bda3', timber: '#2f241b', windowGlow: '#ffb35c', glowStrength: 1.6, slate: '#3a404a', chimney: '#6b6259', groundHigh: 2.4, upperHigh: 2.0, jetty: 0.22, roofPitch: 52, roofOverhang: 0.35, pad: 1.35, doorWide: 1.1, doorHigh: 1.95, windowWide: 0.42, windowHigh: 0.45, beam: 0.07, chimneyHigh: 1.0 },

    // ---- doors in walls (T10): the wooden door, and how far it stands open (degrees) ----
    'Doors': { wood: '#6b4a2b', open: 100 },

    // ---- lights the DM places as objects ----
    'Object lights': { lightPower: 10, brazierPower: 10, torchPower: 7, fireColor: '#ff9a45' },

    // ---- the camera (side track C1, spec docs/specs/board-camera.md) ----
    //   type: 'orthographic' (flat, a diorama: far things stay the same size) or 'perspective' (real depth, a horizon)
    //   glide / dragGlide: seconds a glide takes to settle, and how closely a drag follows the hand
    //   zoomMin / zoomMax: how far out / in the orthographic camera may zoom; nearest / farthest: the same for perspective
    'Camera': { type: 'orthographic', glide: 0.35, dragGlide: 0.08, zoomMin: 10, zoomMax: 250, nearest: 6, farthest: 180 },

    // ---- the camera angles (C2): the picker by the board chooses one ----
    //   lean: degrees from straight down (0 = top-down, 86 the lowest); turn: degrees around the table
    //   fit: room around the whole board (1 = just fits, more = further out); size: how much Close shows around the turn
    //   lens: how wide a perspective camera sees, in degrees (narrow = more like a tabletop model)
    'View: overview': { lean: 45, turn: 0, fit: 1, lens: 30 },
    'View: across':   { lean: 65, turn: 0, fit: 0.9, lens: 26 },
    'View: close':    { lean: 55, turn: 0, size: 5, lens: 30 },
    'View: top':      { turn: 0, fit: 1, lens: 30 },
};

export type TuneSheet = typeof TUNE;
export type MoodTune = TuneSheet['Mood: day'];

// Slider limits where the automatic ones (0 to 3x the value) don't fit. Widen one here if you need more room.
const LIMITS: Record<string, [number, number]> = {
    'Lights.shadowBias': [-0.005, 0.005], 'Lights.shadowNormalBias': [0, 0.2],
    'Canvas.multisampling': [0, 8],
    'Camera.glide': [0, 2], 'Camera.dragGlide': [0, 1], 'Camera.zoomMin': [1, 100], 'Camera.zoomMax': [50, 600],
    'Camera.nearest': [1, 60], 'Camera.farthest': [20, 600],
    'View: overview.lean': [0, 86], 'View: overview.turn': [-180, 180], 'View: overview.fit': [0.3, 2], 'View: overview.lens': [10, 90],
    'View: across.lean': [0, 86], 'View: across.turn': [-180, 180], 'View: across.fit': [0.3, 2], 'View: across.lens': [10, 90],
    'View: close.lean': [0, 86], 'View: close.turn': [-180, 180], 'View: close.size': [1.5, 20], 'View: close.lens': [10, 90],
    'View: top.turn': [-180, 180], 'View: top.fit': [0.3, 2], 'View: top.lens': [10, 90],
    'Grid.edgeInner': [0.5, 1], 'Grid.edgeOuter': [1, 1.3],
    'Room.tableTop': [-2, 1], 'Room.floorY': [-60, 0], 'Doors.open': [0, 180],
    'World.patches': [0, 1], 'World.fadeFrom': [0.8, 3], 'World.fadeTo': [1.2, 8], 'World.hills': [0, 120], 'World.hillHigh': [0, 12], 'World.hillFar': [1.2, 6], 'World.hillFade': [0, 1],
    'Towers.tall': [2, 9], 'Towers.side': [0.8, 2.6], 'Towers.roofHigh': [0.3, 4], 'Towers.roofOverhang': [0, 0.6],
    'Walls.stoneTint': [0, 0.5], 'Walls.mossAmount': [0, 1], 'Walls.castleThick': [0.3, 1.2], 'Walls.courseHigh': [0.1, 0.4], 'Walls.gateHigh': [2, 6], 'Walls.tall': [1, 5], 'Walls.pictureBoost': [0.5, 4],
    'Houses.groundHigh': [1.8, 4], 'Houses.upperHigh': [1, 4], 'Houses.jetty': [0, 0.6], 'Houses.roofPitch': [25, 70], 'Houses.roofOverhang': [0, 1],
    'Houses.pad': [0.8, 2], 'Houses.doorWide': [0.5, 1.5], 'Houses.doorHigh': [1, 2.4], 'Houses.windowWide': [0.1, 1], 'Houses.windowHigh': [0.1, 1],
    'Houses.beam': [0, 0.2], 'Houses.chimneyHigh': [0, 3], 'Houses.glowStrength': [0, 6],
    'Vignette.offset': [0, 1], 'Bloom.threshold': [0, 1], 'Bloom.smoothing': [0, 1],
};
// Settings that are a choice from a list
const CHOICES: Record<string, string[]> = {
    'Canvas.toneMapping': Object.keys(ToneMappingMode).filter((k) => typeof ToneMappingMode[k as keyof typeof ToneMappingMode] === 'number'),
    'Camera.type': ['orthographic', 'perspective'],
};

// ======================================================================================================
// The slider panel (leva). You shouldn't need to change anything in this part.
// ======================================================================================================
const TUNING = typeof window !== 'undefined' && new URLSearchParams(window.location.search).has('tune');

// One group of TUNE as panel controls: numbers become sliders, '#…' colour pickers, true/false ticks
function controlsFor(group: string, values: Record<string, unknown>) {
    const out: Record<string, unknown> = {};
    for (const [key, value] of Object.entries(values)) {
        const name = `${group}.${key}`;
        if (CHOICES[name]) out[key] = { value, options: CHOICES[name] };
        else if (typeof value === 'number') {
            const [min, max] = LIMITS[name] ?? (value < 0 ? [value * 3, -value * 3] : [0, Math.max(1, value * 3)]);
            out[key] = { value, min, max, ...(Number.isInteger(value) && Math.abs(value) >= 10 ? { step: 1 } : {}) };
        } else out[key] = value;
    }
    return out;
}

// Write the panel's values out as a TUNE you can paste over the one above
function sheetText(): string {
    const show = (v: unknown): string => (typeof v === 'string' ? `'${v}'` : Array.isArray(v) ? `[${v.map((n) => +Number(n).toFixed(4)).join(', ')}]`
        : typeof v === 'number' ? String(+v.toFixed(4)) : String(v));
    const lines = Object.entries(TUNE).map(([group, values]) => {
        const fields = Object.keys(values).map((key) => `${key}: ${show(levaStore.get(`${group}.${key}`))}`);
        return `    '${group}': { ${fields.join(', ')} },`;
    });
    return `export const TUNE = {\n${lines.join('\n')}\n};\n`;
}
function setAll(sheet: TuneSheet) {
    for (const [group, values] of Object.entries(sheet)) {
        for (const [key, value] of Object.entries(values)) levaStore.setValueAtPath(`${group}.${key}`, value, true);
    }
}

// Every group as live values (one panel folder each). Called once, inside the canvas.
function useTuneValues(): TuneSheet {
    useControls('Tune', {
        'Copy values': button(() => { void navigator.clipboard.writeText(sheetText()); }),
        'Back to file': button(() => setAll(TUNE)),
    }, { order: -1 });
    const out = {} as Record<string, unknown>;
    for (const [group, values] of Object.entries(TUNE)) {
        // eslint-disable-next-line react-hooks/rules-of-hooks -- always the same groups in the same order
        out[group] = useControls(group, controlsFor(group, values), { collapsed: group !== 'Show' });
    }
    return out as TuneSheet;
}

const TuneContext = createContext<TuneSheet>(TUNE);
// The live sheet, for any piece of the board: const grid = useTune()['Grid'];
export const useTune = () => useContext(TuneContext);

// ======================================================================================================
// The look. Plain JSX: edit freely.
// ======================================================================================================
const SKY_FILES: Record<SceneMood, string> = {        // T5: one Poly Haven sky photo per mood, used as light only
    day: '/hdri/day/sky.hdr', dawn: '/hdri/dawn/sky.hdr', dusk: '/hdri/dusk/sky.hdr', night: '/hdri/night/sky.hdr', dungeon: '/hdri/dungeon/sky.hdr',
};
const vec3 = (v: number[]) => [v[0], v[1], v[2]] as [number, number, number];

// The sky light, the soft fill, the sun (it casts the shadows) and the lamp over the table
function Lights({ mood, moodName, radius, shadowMapSize, castShadow }: { mood: MoodTune; moodName: SceneMood; radius: number; shadowMapSize: number; castShadow: boolean }) {
    const t = useTune();
    const L = t['Lights'];
    const reach = rimOuter(radius) + 3;     // how far the sun's shadows reach from the centre: the whole board and its rim
    const shadowSize = Math.max(512, shadowMapSize);
    return (
        <>
            {t['Show'].sky && (
                <Suspense fallback={null}>
                    <Environment files={SKY_FILES[moodName]} background={false} environmentIntensity={mood.skyLight} />
                </Suspense>
            )}
            {t['Show'].lights && (
                <>
                    <hemisphereLight />
                    <directionalLight position={vec3(mood.sunPosition)} intensity={mood.sunPower * L.sunScale} color={mood.sun} castShadow={castShadow}
                        shadow-mapSize={[shadowSize, shadowSize]} shadow-camera-near={1} shadow-camera-far={90}
                        shadow-camera-left={-reach} shadow-camera-right={reach} shadow-camera-top={reach} shadow-camera-bottom={-reach}
                        shadow-bias={L.shadowBias} shadow-normalBias={L.shadowNormalBias} />
                    <pointLight position={[0, L.lampHeight, 0]} color={mood.lamp} intensity={mood.lampPower * L.lampScale} distance={L.lampReach} decay={2} />
                </>
            )}
        </>
    );
}

// The lens: drawn over the finished picture, in this order. Add an effect here (from @react-three/postprocessing).
// Only ONE EffectComposer may exist on the board: this one.
function Effects({ mood }: { mood: MoodTune }) {
    const t = useTune();
    const gl = useThree((state) => state.gl);
    gl.toneMappingExposure = t['Canvas'].exposure;
    const ao = t['AO'], bloom = t['Bloom'], vignette = t['Vignette'];
    const toneMode = ToneMappingMode[t['Canvas'].toneMapping as keyof typeof ToneMappingMode] ?? ToneMappingMode.ACES_FILMIC;
    const samples = Math.round(t['Canvas'].multisampling);
    return (
        <EffectComposer key={samples} multisampling={samples}>
            {/* soft darkness where things meet: under tokens, at the foot of walls, between rocks */}
            <N8AO enabled={ao.on} halfRes={ao.halfRes} aoRadius={ao.radius} distanceFalloff={ao.distanceFalloff} intensity={ao.intensity} color={ao.color} />
            {/* a glow on very bright things: flames, the turn ring */}
            <Bloom opacity={bloom.on ? 1 : 0} luminanceThreshold={bloom.threshold} luminanceSmoothing={bloom.smoothing} intensity={bloom.intensity} mipmapBlur />
            {/* darker corners */}
            <Vignette offset={vignette.offset} darkness={vignette.on ? mood.vignette * vignette.darknessScale : 0} />
            <ToneMapping mode={toneMode} />
        </EffectComposer>
    );
}

// A candle on a corner of the room's table: the flame is brighter than white, so the glow (bloom) picks it up
function Candle({ x, z, seed }: { x: number; z: number; seed: number }) {
    const room = useTune()['Room'];
    const flame = useRef<Mesh>(null);
    const flameRgb = useMemo(() => {
        const c = new Color(room.flame);
        return [c.r * room.flameGlow, c.g * room.flameGlow, c.b * room.flameGlow] as [number, number, number];
    }, [room.flame, room.flameGlow]);
    useFrame(({ clock }) => {
        const t = clock.elapsedTime + seed;
        const f = 0.85 + 0.1 * Math.sin(t * 8.1) + 0.05 * Math.sin(t * 19.7);
        flame.current?.scale.set(0.05 * f, 0.11 * f, 0.05 * f);
    });
    return (
        <group position={[x, room.tableTop, z]} scale={room.candleSize}>
            <mesh position={[0, 0.25, 0]} castShadow>
                <cylinderGeometry args={[0.09, 0.1, 0.5, 12]} />
                <meshStandardMaterial color={room.wax} roughness={0.6} />
            </mesh>
            <mesh ref={flame} position={[0, 0.6, 0]}>
                <sphereGeometry args={[1, 10, 10]} />
                <meshBasicMaterial color={flameRgb} toneMapped={false} />
            </mesh>
        </group>
    );
}

// The room: the table is a real piece of furniture in a dim room, with candles on its corners
function Room({ radius }: { radius: number }) {
    const t = useTune();
    const room = t['Room'];
    const outer = rimOuter(radius);
    const tableRadius = outer + room.tableOverhang;
    const corners = Array.from({ length: 6 }, (_, k) => {
        const a = Math.PI / 6 + (k * Math.PI) / 3;
        return [Math.cos(a) * (outer + room.candleOut), -Math.sin(a) * (outer + room.candleOut)] as const;   // just beyond the wooden rim
    });
    return (
        <>
            {/* the table: a thick hexagon slab */}
            <mesh position={[0, room.tableTop - room.tableThickness / 2, 0]} receiveShadow castShadow rotation={[0, Math.PI / 6, 0]}>
                <cylinderGeometry args={[tableRadius, tableRadius, room.tableThickness, 6]} />
                <meshStandardMaterial color={t['Table'].felt} roughness={0.95} />
            </mesh>
            {/* the floor far below, in deep shadow */}
            <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, room.floorY, 0]} receiveShadow>
                <planeGeometry args={[400, 400]} />
                <meshStandardMaterial color={room.floorColor} roughness={room.floorRoughness} />
            </mesh>
            {corners.map(([x, z], i) => <Candle key={i} x={x} z={z} seed={i * 3.1} />)}
        </>
    );
}

// The camera itself. BoardCamera.tsx moves it (framing, glides, turning, the turn's focus); this picks what kind it is.
// Switching type swaps the camera; the controls pick up the new one and frame the board again.
function TuneCamera() {
    const cam = useTune()['Camera'];
    return cam.type === 'perspective'
        ? <PerspectiveCamera key="perspective" makeDefault position={[0, 60, 40]} near={0.5} far={3000} />   // its lens: the angle's (BoardCamera)
        : <OrthographicCamera key="orthographic" makeDefault position={[0, 100, 0]} zoom={startZoom()} near={0.1} far={3000} />;
}

// Keeps the clock that water, fog and dust read
function Clock() {
    useFrame((_, delta) => { waterTime.value += delta; });
    return null;
}

// Everything about the look that sits around the game: placed inside the canvas
function TuneStage({ look, radius, frame, noEffects, children }: { look: SceneLook; radius: number; frame: BoardFrame; noEffects: boolean; children: ReactNode }) {
    const graphics = useGraphics();
    const values = useTuneValues();
    const moodName: SceneMood = look.mood && `Mood: ${look.mood}` in values ? look.mood : 'day';
    const mood = values[`Mood: ${moodName}`];
    const show = values['Show'];
    const room = look.room;                     // the scene's own Room setting (Settings → Room and candles)
    return (
        <TuneContext.Provider value={values}>
            <Clock />
            <TuneCamera />
            <color attach="background" args={[mood.background]} />
            <Lights mood={mood} moodName={moodName} radius={radius} shadowMapSize={graphics.shadowMapSize} castShadow={graphics.shadows !== 'off'} />
            {/* the felt goes on forever unless the Room or the World is on */}
            <Tabletop wood={values['Table'].wood} surface={values['Table'].felt} felt={!room && !values['World'].on} radius={radius} frame={frame} />
            {room && <Room radius={radius} />}
            {!room && values['World'].on && <World look={values['World']} moodName={moodName} background={mood.background} radius={radius} />}

            {/* the game: hexes, tokens, overlays, the camera (BoardCanvas.tsx) */}
            {children}

            {show.weather && look.weather === 'rain' && <Rain radius={radius} look={values['Rain']} />}
            {show.weather && look.weather === 'snow' && <Snow radius={radius} look={values['Snow']} />}
            {show.weather && look.weather === 'fog' && <DriftingFog radius={radius} look={values['Fog']} />}
            {show.dust && <Dust radius={radius} look={{ ...values['Dust'], color: mood.dust }} />}
            {/* ?nofx in the address turns the lens off too: a quick test without opening the panel */}
            {show.effects && !noEffects && <Effects mood={mood} />}
        </TuneContext.Provider>
    );
}

// The board's canvas: the renderer's own settings (from the player's Graphics settings), the stage, and the panel
export function TunedCanvas({ look, radius, frame, noEffects, children }: { look: SceneLook; radius: number; frame: BoardFrame; noEffects: boolean; children: ReactNode }) {
    const graphics = useGraphics();
    return (
        <>
            {/* the panel sits on the left, under the Boards button, so it never covers the toolbar */}
            <div style={{ position: 'fixed', left: 16, top: 72, width: 320, maxHeight: 'calc(100vh - 140px)', overflowY: 'auto', zIndex: 20, display: TUNING ? 'block' : 'none' }}>
                <Leva fill hidden={!TUNING} collapsed={false} titleBar={{ title: 'Tune (copy values to keep them)', filter: true }} />
            </div>
            {/* the camera is set inside, by TuneCamera (Tune -> Camera -> type) */}
            <Canvas key={graphics.level} shadows={graphics.shadows !== 'off'} dpr={graphics.dpr} gl={{ antialias: graphics.antialias }}>
                <TuneStage look={look} radius={radius} frame={frame} noEffects={noEffects}>{children}</TuneStage>
            </Canvas>
        </>
    );
}
