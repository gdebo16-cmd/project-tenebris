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
import { FrameDriver, useFramesWhile, FRAMES, DRAW_ALWAYS } from './frameDriver.tsx'
import { createContext, Suspense, useContext, useEffect, useMemo, useRef, useState, type ComponentRef, type ReactNode } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { PerspectiveCamera, OrthographicCamera, Stars, Sky, useProgress } from '@react-three/drei'
import { EffectComposer, N8AO, Bloom, Vignette, ToneMapping } from '@react-three/postprocessing'
import { ToneMappingMode, type VignetteEffect } from 'postprocessing'
import { Leva, useControls, button, levaStore } from 'leva'
import * as THREE from 'three'
import { Color, MathUtils, Vector3, type DirectionalLight, type Mesh, type ShaderMaterial, MeshBasicMaterial } from 'three'
import { type SceneLook, type SceneMood } from '@tenebris/rules/board'
import { Tabletop, rimOuter } from './ground/TableScenery.tsx'
import { type BoardFrame } from './ground/hexMath.ts'
import { waterTime } from './ground/boardLooks.ts'
import { Rain, Snow, DriftingFog, Dust } from './lighting/BoardWorld.tsx'
import { World } from './lighting/World.tsx'
import { useGraphics } from '../../../features/table/hooks/graphicsSettings.ts'
import { usePhotoOn, setPhotoSamples } from '../../../features/table/hooks/photoMode.ts'
import { PathTracer } from '../../three/PathTracer.tsx'
import '../../three/shaderShim.ts'
import { photoSky } from './lighting/photoSky.ts'
import { liveMood, glideMood, liveSun, glideSun } from './lighting/moodGlide.ts'
import { startZoom } from '../../../features/table/hooks/tableUtils.ts'
import { MeshReflectorMaterial, Environment, Lightformer, Clouds, Cloud } from '@react-three/drei'

// ======================================================================================================
// TUNE: the style sheet. Group name = the folder in the panel. Colours are '#rrggbb'.
// ======================================================================================================
export const TUNE = {

    'Show': { sky: true, lights: true, effects: true, weather: true, dust: true, grid: true, turnSpotlight: true, objectLights: true },
    // each mood: background = the colour behind everything; horizon = the haze the far land fades into (match it to the sky
    // just above the horizon, so land and sky meet without a line)
    'Mood: day':     { background: '#14110d', horizon: '#b9c9d8', lamp: '#ffe6c4', lampPower: 0.41, sun: '#fff4e0', sunPower: 0.4,  sunHeight: 90, sunTurn: 160, skyHeight: 55, sky: '#ffe9cc', ground: '#ffe49c', roomPower: 0.23, dust: '#ffdcae', vignette: 0.3 },
    'Mood: dawn':    { background: '#1a1014', horizon: '#d9a688', lamp: '#ffb070', lampPower: 0.54, sun: '#fd4979', sunPower: 0.17, sunHeight: 6, sunTurn: 90, skyHeight: 6, sky: '#ffb070', ground: '#83273f', roomPower: 0.47, dust: '#ffd0b0', vignette: 0.55 },
    'Mood: dusk':    { background: '#140c12', horizon: '#c97a5c', lamp: '#d67777', lampPower: 0.07, sun: '#fc7259', sunPower: 0.04, sunHeight: 5, sunTurn: 270, skyHeight: 5,sky: '#ff7535', ground: '#7e232e', roomPower: 0.17, dust: '#dc5155', vignette: 0.76 },
    'Mood: night':   { background: '#07080e', horizon: '#121826', lamp: '#9fb6ff', lampPower: 0.32, sun: '#7d93d8', sunPower: 0.24, sunHeight: 35, sunTurn: 220, skyHeight: -12, sky: '#4a5a82', ground: '#1b2037', roomPower: 0.24, dust: '#b8c8ff', vignette: 0.72 },
    'Mood: dungeon': { background: '#020101', horizon: '#020101', lamp: '#ffb070', lampPower: 0,    sun: '#ffcf99', sunPower: 0,    sunHeight: 35, sunTurn: 160, skyHeight: -20, sky: '#2a221c', ground: '#050403', roomPower: 0.1, dust: '#252524', vignette: 0.9 },

    // sunDistance: how far away the sun sits; shadowFar: how far from the sun its shadows are still drawn
    'Lights': { sunScale: 5, sunGlide: 1.5, sunDistance: 40, shadowFar: 90, lampScale: 500, lampHeight: 9, lampReach: 30, fillMin: 0.2, fillScale: 5.3, shadowBias: -0.0003, shadowNormalBias: 0.03 },
    // the soft fill light (a glowing panel the board is lit by, colour = the mood's lamp). resolution: how sharp its picture is (64-256 is plenty)
    'Fill': { resolution: 1048, power: 2, height: 5, size: 10 },
    // the stars: how far away, how deep the layer is, how many, how big, how colourful (0 = white), fading at the edges, twinkle speed
    'Stars': { radius: 100, depth: 50, count: 5000, size: 4, saturation: 0, fade: true, speed: 1 },

    'Canvas':   { exposure: 0.5, toneMapping: 'ACES_FILMIC', multisampling: 4 },
    'AO':       { on: true, radius: 1.2, intensity: 2.2, distanceFalloff: 1, halfRes: true, color: '#000000' },
    'Bloom':    { on: true, threshold: 0.95, smoothing: 0.2, intensity: 0.4 },
    'Vignette': { on: true, offset: 0.3, darknessScale: 1 },

    // the land around the board. hazeFrom: where the haze starts, hazeThickness: how quickly it thickens (both in board
    // sizes from the middle; smaller thickness = thicker haze sooner). The far land fades into each mood's horizon colour.
    'World': { on: true, groundSize: 600, groundDrop: 0.16, picture: true, groundPicture: 'grass', tileSize: 4, landDay: '#46552f', landDawn: '#4b4a34', landDusk: '#3b3530', landNight: '#1b2219', landDungeon: '#151316', patches: 0.35, patchBig: 0.08, patchSmall: 0.35, hazeFrom: 8, hazeThickness: 4, hills: 0, hillHigh: 0, hillFar: 0, hillFade: 0.7, hillShade: 0.55, sky: false, skyTop: '#0b1220', skySize: 900, skyBlendFrom: -0.02, skyBlendTo: 0.45 },

    // the felt and the wooden rim round the board. rimStain: tints the rim's wood picture (white = the picture as it is);
    // plainRim*: the rim while its picture loads; feltPicture*: the felt when its picture is on. Coat = the clear varnish.
    'Table': { felt: '#2a1d14', wood: '#5b3a22', feltRough: 0.9, rimStain: '#b07a52', rimRough: 1, rimCoat: 0.5, rimCoatRough: 0.25,
        plainRimRough: 0.55, plainRimCoat: 0.4, plainRimCoatRough: 0.3, feltPictureShine: 0.2, feltPictureRough: 1, feltPictureCoat: 1, feltPictureCoatRough: 0.15 },
    // the DM's uploaded map picture under the board
    'Map': { roughness: 0.9 },
    // the cliffs' colour while their rock picture loads
    'Cliffs': { plain: '#6f655a', roughness: 0.95 },
    // floor*: the shiny floor (floorY = its height); mirror*: its reflection (mirror 1 = a full mirror, mirrorSharpness = the reflection's picture size)
    'Room':  { tableOverhang: 4, tableThickness: 1.2, tableTop: -0.12, floorY: 0, floorSize: 40, floorColor: '#18183b', floorRoughness: 0.7, floorMetalness: 0.8,
        mirror: 1, mirrorBlur: 10, mirrorMixBlur: 1, mirrorStrength: 10, mirrorSharpness: 2048, mirrorDepth: 1, mirrorDepthFrom: 0.9, mirrorDepthTo: 1, candleSize: 2.2, candleOut: 1.4, wax: '#efe4cc', flame: '#33b8ff', flameGlow: 10 },

    'Rain': { count: 2400, speed: 18, slant: 1.5, length: 0.45, color: '#a8c0ff', opacity: 0.35 },
    'Snow': { count: 2600, speed: 0.6, sway: 0.25, size: 3, color: '#ffffff', opacity: 0.85 },
    'Fog':  { color: '#ffffff', thickness: 0.16, low: 0.3, high: 0.8, drift: 0.02 },
    'Dust': { count: 160, size: 3, brightness: 0.45, height: 5 },  

    'Grid': { color: '#6b5236', glow: '#382410', glowStrength: 0.45, roughness: 0.75, edgeInner: 0.91, edgeOuter: 1.035, opacityOn: 0.85, opacityFaint: 0.35 },

    // spotSoftness: how soft the spotlight's edge is (0 = hard); spotReach: how far down it shines.
    // aim*: the ring on the creature a player is aiming at from their phone remote (step 20 P4)
    'Turn': { spotStrength: 500, spotAngle: 0.14, spotSoftness: 0.8, spotReach: 20, spotColor: '#fff0c8', ringColor: '#ffd966', ringGlow: 2.4, ringOpacity: 0.9,
        aimColor: '#ff5a4a', aimGlow: 3, aimOpacity: 0.95 },

    // a token's base and card (Shine = metalness, Rough = roughness, Coat = the clear varnish on top), the gold ring
    // under the selected token, and the health ring's colours
    'Tokens': { baseShine: 0.6, baseRough: 0.35, baseCoat: 1, baseCoatRough: 0.2, frameShine: 0.5, frameRough: 0.35, pictureRough: 0.55,
        selectRing: '#f5d061', selectGlow: 1.6, selectPulse: 0.6, healthHigh: '#4caf50', healthMid: '#e0a63b', healthLow: '#d0503c', healthGlow: 0.4 },

    // the ring that bursts out when a token is healed or hurt (Glow: how far past white, so the bloom catches it)
    'Hits': { healColor: '#7cff9c', healGlow: 3, hurtColor: '#ff6a53', hurtGlow: 3.5, opacity: 0.9 },

    // the see-through colours drawn on the board: the hex under the mouse, the walking path, spell areas (yours / others'),
    // the area preview and its flash, the paint brush and stroke, and the selected object
    'Highlights': { hover: '#fff4d0', hoverFill: 0.08, hoverEdge: 0.85, pathOk: '#f5e6c0', pathOkOpacity: 0.55, pathTooFar: '#ff3b2f', pathFarOpacity: 0.95, pathEndOpacity: 0.6,
        areaMine: '#4d8fe0', areaOthers: '#e0a63b', areaOpacity: 0.28, areaPreview: '#ff8a4a', areaPreviewOpacity: 0.32, areaFlash: '#ff3b2a', areaFlashOpacity: 0.7,
        brush: '#ffe08a', brushOpacity: 0.22, stroke: '#ffd060', strokeOpacity: 0.42, selectedTint: '#8fd3ff', selectedTintOpacity: 0.35, selectedRing: '#ffe08a', selectedRingOpacity: 0.95 },

    'Roofs': { color: '#7a3f2c', roughness: 0.8, slope: 0.6, maxRise: 1.8, overhang: 1.1, eaveDrop: 0.12, eaveLift: 0.02, insideOpacity: 0.15, editorOpacity: 0.35, fadeSpeed: 6 },

    // plainStone: the walls' colour while their stone picture is loading; *Rough: how matte each material is (1 = fully matte)
    'Walls': { plainStone: '#6b665e', stakeRough: 0.9, woodRough: 0.85, plasterRough: 0.95, stone: '#7c8591', stoneTint: 0.16, mortar: '#2a2d33', moss: '#53683a', mossAmount: 0.75, castleThick: 0.62, courseHigh: 0.2, tall: 2.6, gateHigh: 3.3, iron: '#26272b', pictures: true, pictureBoost: 1.8, wood: '#4a3a2c', plaster: '#a99f8d', timber: '#2f241b' },

    'Towers': { tall: 4.6, side: 1.6, slate: '#363c46', slateRough: 0.8, roofHigh: 1.7, roofOverhang: 0.18 },

    'Houses': { plaster: '#c9bda3', timber: '#2f241b', windowGlow: '#ffb35c', glowStrength: 1.6, slate: '#3a404a', slateRough: 0.8, chimney: '#6b6259', groundHigh: 2.4, upperHigh: 2.0, jetty: 0.22, roofPitch: 52, roofOverhang: 0.35, pad: 1.35, doorWide: 1.1, doorHigh: 1.95, windowWide: 0.42, windowHigh: 0.45, beam: 0.07, chimneyHigh: 1.0 },

    'Doors': { wood: '#6b4a2b', open: 100 },

    // *Reach: how far each light shines (a Light reaches lightReach x its size + lightReachBase); flame*: the flame's own colour and brightness;
    // newLightColor: the colour a newly placed Light starts with (the Objects panel's picker starts there too)
    'Object lights': { newLightColor: '#ffd08a', lightPower: 10, brazierPower: 10, torchPower: 8, fireColor: '#ff9a45', lightReach: 4, lightReachBase: 2, torchReach: 7, brazierReach: 8, flameColor: '#ffb363', flameGlow: 4 },

    // the DM's placed pieces (BoardFeatures.tsx): colours, and how metal (Shine) and matte (Rough) they are.
    // stone is also the small rocks on rough ground.
    'Pieces': { iron: '#26211c', ironShine: 0.6, ironRough: 0.5, torchWood: '#5a3b22', brazierStand: '#2b2520', brazierBowl: '#3a2f25', bowlShine: 0.7, bowlRough: 0.4,
        bark: '#5a4030', leaves: '#3d6b2a', leavesLight: '#4a7a31', bush: '#456f2c', stone: '#7a756c', pillar: '#9a9488', pillarEnds: '#8c867a',
        crate: '#8a6238', barrel: '#7a5232', hoops: '#2e2a26', hoopShine: 0.7, hoopRough: 0.5, woodRough: 0.9 },

    // ice on the board: a thin shiny layer (coat = its clear varnish). tint: the ice's own colour, cracks: its cracks and
    // frost, cover: how strongly it covers the ground under it (both board styles)
    'Ice': { color: '#9fd6ee', roughness: 0.08, opacity: 0.6, coat: 0.8, coatRough: 0.04, tint: '#ceeaf6', cracks: '#f9fdff', cover: 0.85 },
    
    'Sky': { on: true, haze: 2, blue: .01, glow: 0.001, glowTight: 0.5, distance: 800 },

    // the clouds: a ring far out around the horizon (never over the board). distance: how far from the board's middle;
    // height: how high (some sit a little higher or lower); count: how many; size: how wide each one is
    'Clouds': { on: true, distance: 330, height: 55, count: 8, size: 80 },

    // Photo mode (Ultra graphics, the Photo button): skyPower = how bright the photo's sky light is (made from the mood's
    // sky, horizon and ground colours: lighting/photoSky.ts); bounces = how often light bounces (more = richer, slower)
    'Photo': { skyPower: 1, bounces: 4 },

    // the water (both board styles): shallow and deep colour, how see-through each is (1 = solid), the foam by the shore;
    // roughness: how blurry its reflections are (0 = a mirror, more = a calmer, softer sun glint), coat/coatRough: its clear shiny top layer
    'Water': { shallow: '#86c4c8', deep: '#306586', shallowOpacity: 0.42, deepOpacity: 0.96, foam: '#f3f9fa', roughness: 0.08, coat: 1, coatRough: 0.05 },

    // the Natural board's ground: snow is tinted (snowTint, how much) then cooled ([r, g, b] multipliers) and lifted
    // (added); grass is pulled toward grassTint (how much) then graded ([r, g, b] multipliers)
    'Natural': { snowTint: '#f7faff', snowTintAmount: 0.42, snowCool: [0.98, 1.0, 1.06], snowLift: [0.04, 0.045, 0.06],
        grassTint: '#81ad6f', grassTintAmount: 0.3, grassGrade: [0.88, 1.06, 0.78] },

    'Camera': { type: 'perspective', glide: 0.35, dragGlide: 0.08, zoomMin: 10, zoomMax: 250, nearest: 6, farthest: 180, introGlide: 1.4, keyPan: 0.45 },   // introGlide: the first look's swoop (seconds, roughly); keyPan: W A S D speed (screens a second)

    'View: overview': { lean: 52, turn: -30, fit: 1.2, lens: 30 },   // the 3D camera's framing (and the first look): turn -30 puts a corner towards you
    'View: top':      { turn: 0, fit: 1.08, lens: 30 },
    'View: iso':      { lean: 55, turn: 45, fit: 0.9 },   // Isometric: a flat camera (no perspective) at a fixed lean; right-drag turns it
    'View: shoulder': { distance: 9, lean: 68, lens: 42, lift: 1.2 },   // behind and above a token: how far, how low, the lens, how high it looks
    'View: fly':      { speed: 14, lens: 55 },            // Free fly: W A S D / Q E speed (units a second; Shift x3), the lens
    'Follow':         { size: 9 },                        // Follow the turn: how much of the board around whoever's turn it is (units each way)
    'Showcase':       { after: 20, speed: 3 },            // Showcase: seconds of nobody touching anything, then a slow circle (degrees a second)
    'Director':       { turnSize: 7, hitSize: 3.5, hitHold: 2.5, lean: 58, pause: 15 },   // the TV director: a turn's framing, a hit's close-up and how long it holds, the lean, seconds it waits after someone moves the camera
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
    'View: top.turn': [-180, 180], 'View: top.fit': [0.3, 2], 'View: top.lens': [10, 90],
    'Grid.edgeInner': [0.5, 1], 'Grid.edgeOuter': [1, 1.3],
    'Room.tableTop': [-2, 1], 'Doors.open': [0, 180],
    'World.patches': [0, 1], 'World.hazeFrom': [0, 5], 'World.hazeThickness': [0.1, 10], 'World.hills': [0, 120], 'World.hillHigh': [0, 12], 'World.hillFar': [1.2, 6], 'World.hillFade': [0, 1],
    'World.groundSize': [50, 2000], 'World.groundDrop': [0, 2], 'World.patchBig': [0.01, 0.5], 'World.patchSmall': [0.05, 2], 'World.hillShade': [0, 1],
    'World.skySize': [100, 3000], 'World.skyBlendFrom': [-0.5, 0.5], 'World.skyBlendTo': [0, 1],
    'Towers.tall': [2, 9], 'Towers.side': [0.8, 2.6], 'Towers.roofHigh': [0.3, 4], 'Towers.roofOverhang': [0, 0.6],
    'Walls.stoneTint': [0, 0.5], 'Walls.mossAmount': [0, 1], 'Walls.castleThick': [0.3, 1.2], 'Walls.courseHigh': [0.1, 0.4], 'Walls.gateHigh': [2, 6], 'Walls.tall': [1, 5], 'Walls.pictureBoost': [0.5, 4],
    'Houses.groundHigh': [1.8, 4], 'Houses.upperHigh': [1, 4], 'Houses.jetty': [0, 0.6], 'Houses.roofPitch': [25, 70], 'Houses.roofOverhang': [0, 1],
    'Houses.pad': [0.8, 2], 'Houses.doorWide': [0.5, 1.5], 'Houses.doorHigh': [1, 2.4], 'Houses.windowWide': [0.1, 1], 'Houses.windowHigh': [0.1, 1],
    'Houses.beam': [0, 0.2], 'Houses.chimneyHigh': [0, 3], 'Houses.glowStrength': [0, 6],
    'Vignette.offset': [0, 1], 'Bloom.threshold': [0, 1], 'Bloom.smoothing': [0, 1],
    'Lights.sunDistance': [5, 200], 'Lights.shadowFar': [10, 400],
    'Fill.resolution': [32, 2048], 'Fill.height': [-20, 40], 'Stars.count': [0, 20000],
    'Room.floorY': [-60, 10], 'Room.floorSize': [5, 400], 'Room.floorRoughness': [0, 1], 'Room.floorMetalness': [0, 1], 'Room.mirror': [0, 1],
    'Room.mirrorSharpness': [256, 4096], 'Room.mirrorDepthFrom': [0, 1], 'Room.mirrorDepthTo': [0, 1],
    'Turn.spotSoftness': [0, 1], 'Turn.ringOpacity': [0, 1], 'Hits.opacity': [0, 1], 'Ice.opacity': [0, 1], 'Ice.roughness': [0, 1],
    'Tokens.baseShine': [0, 1], 'Tokens.baseRough': [0, 1], 'Tokens.baseCoat': [0, 1], 'Tokens.frameShine': [0, 1], 'Tokens.frameRough': [0, 1], 'Tokens.pictureRough': [0, 1],
    'Pieces.ironShine': [0, 1], 'Pieces.ironRough': [0, 1], 'Pieces.bowlShine': [0, 1], 'Pieces.bowlRough': [0, 1], 'Pieces.hoopShine': [0, 1], 'Pieces.hoopRough': [0, 1], 'Pieces.woodRough': [0, 1],
    'Walls.stakeRough': [0, 1], 'Walls.woodRough': [0, 1], 'Walls.plasterRough': [0, 1], 'Houses.slateRough': [0, 1], 'Towers.slateRough': [0, 1],
    'Table.feltRough': [0, 1], 'Table.rimRough': [0, 1], 'Table.rimCoat': [0, 1], 'Table.rimCoatRough': [0, 1], 'Table.plainRimRough': [0, 1], 'Table.plainRimCoat': [0, 1],
    'Table.plainRimCoatRough': [0, 1], 'Table.feltPictureShine': [0, 1], 'Table.feltPictureRough': [0, 1], 'Table.feltPictureCoat': [0, 1], 'Table.feltPictureCoatRough': [0, 1],
    'Map.roughness': [0, 1], 'Cliffs.roughness': [0, 1],
    'Highlights.hoverFill': [0, 1], 'Highlights.hoverEdge': [0, 1], 'Highlights.pathOkOpacity': [0, 1], 'Highlights.pathFarOpacity': [0, 1], 'Highlights.pathEndOpacity': [0, 1],
    'Highlights.areaOpacity': [0, 1], 'Highlights.areaPreviewOpacity': [0, 1], 'Highlights.areaFlashOpacity': [0, 1], 'Highlights.brushOpacity': [0, 1], 'Highlights.strokeOpacity': [0, 1],
    'Highlights.selectedTintOpacity': [0, 1], 'Highlights.selectedRingOpacity': [0, 1],
    'Mood: day.sunHeight': [-10, 90], 'Mood: dawn.sunHeight': [-10, 90], 'Mood: dusk.sunHeight': [-10, 90], 'Mood: night.sunHeight': [-10, 90], 'Mood: dungeon.sunHeight': [-10, 90],
    'Mood: day.sunTurn': [0, 360], 'Mood: dawn.sunTurn': [0, 360], 'Mood: dusk.sunTurn': [0, 360], 'Mood: night.sunTurn': [0, 360], 'Mood: dungeon.sunTurn': [0, 360],
    'World.tileSize': [0.5, 20],
    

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
// The values the board draws with. Without ?tune: TUNE exactly as written in this file, so saving the file changes the
// board straight away. With ?tune: the slider panel's live values (the panel remembers its own values, so a change
// saved to the file shows there only after "Back to file" or a page refresh).
function useTuneValues(): TuneSheet {
    return TUNING ? usePanelValues() : TUNE;    // TUNING never changes while the page is open, so the hooks stay in order
}

// Every group as live slider-panel values (one panel folder each). Called once, inside the canvas.
function usePanelValues(): TuneSheet {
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


const vec3 = (v: number[]) => [v[0], v[1], v[2]] as [number, number, number];


// Where the sun sits, from its height above the horizon and its compass direction (both in degrees)
function sunFromAngles(height: number, turn: number, distance: number): [number, number, number] {
    const up = MathUtils.degToRad(height);
    const around = MathUtils.degToRad(turn);
    return [
        Math.cos(up) * Math.sin(around) * distance,   // east–west
        Math.sin(up) * distance,                      // up
        Math.cos(up) * Math.cos(around) * distance,   // north–south
    ];
}
const skySun = new Vector3(0, 1, 0);
// The sun (or the moon at night). When the mood changes it glides across the sky instead of jumping.
function Sun({ mood, reach, shadowSize, castShadow }: { mood: MoodTune; reach: number; shadowSize: number; castShadow: boolean }) {
    const L = useTune()['Lights'];
    const light = useRef<DirectionalLight>(null);
    // where this mood's sun should be: the light's direction and the sky's sun disc (moodGlide.ts moves it there along
    // an arc across the sky, and remembers where it is even if the board's scene is rebuilt)
    const goal = useMemo(() => ({
        light: new Vector3(...sunFromAngles(mood.sunHeight, mood.sunTurn, 1)),
        sky: new Vector3(...sunFromAngles(mood.skyHeight, mood.sunTurn, 1)),
        power: mood.sunPower,
        colour: mood.sun,
    }), [mood.sunHeight, mood.sunTurn, mood.skyHeight, mood.sunPower, mood.sun]);
    glideSun(goal, L.sunGlide, 0);                  // the very first time: start right there

    useFrame((_, delta) => {
        if (!light.current) return;
        // each frame, a little closer to where this mood's sun should be (delta keeps the speed the same at any frame rate)
        glideSun(goal, L.sunGlide, Math.min(delta, 0.1));
        skySun.copy(liveSun.sky);
        light.current.position.copy(liveSun.light).multiplyScalar(L.sunDistance);
        light.current.intensity = liveSun.power * L.sunScale;
        light.current.color.copy(liveSun.colour);
    });

    return (
        <directionalLight ref={light} castShadow={castShadow} color={liveSun.colour}
            shadow-mapSize={[shadowSize, shadowSize]} shadow-camera-near={1} shadow-camera-far={L.shadowFar}
            shadow-camera-left={-reach} shadow-camera-right={reach} shadow-camera-top={reach} shadow-camera-bottom={-reach}
            shadow-bias={L.shadowBias} shadow-normalBias={L.shadowNormalBias} />
    );
}

// A ring of clouds far out around the horizon ('Clouds' in TUNE), each at its own angle, distance and height so the
// ring doesn't look regular. They drift slowly. Never over the board, so they don't hide the map from above.
function DistantClouds() {
    const c = useTune()['Clouds'];
    const count = Math.max(1, Math.round(c.count));
    const ring = useMemo(() => Array.from({ length: count }, (_, i) => {
        const wobble = Math.sin(i * 12.9898) * 0.5 + 0.5;            // a steady "random" 0..1 per cloud
        const angle = (i / count) * Math.PI * 2 + wobble * 0.5;
        const far = c.distance * (0.85 + wobble * 0.3);
        return { position: [Math.cos(angle) * far, c.height * (0.8 + wobble * 0.4), Math.sin(angle) * far] as [number, number, number], seed: i + 1 };
    }), [count, c.distance, c.height]);
    return (
        <Clouds material={THREE.MeshLambertMaterial} limit={400}>
            {ring.map((cloud) => (
                <Cloud key={cloud.seed} position={cloud.position} bounds={[c.size, c.size * 0.2, c.size * 0.35]}
                    segments={Math.max(8, Math.floor(400 / count))} volume={c.size * 0.6} color="white" speed={0.1} seed={cloud.seed} />
            ))}
        </Clouds>
    );
}

// drei's sky, following the sun: each frame it's told where the sun is (skySun), so it glides with the light
function SkyDome() {
    const look = useTune()['Sky'];
        const sky = useRef<ComponentRef<typeof Sky>>(null);
    useFrame(() => {
                sky.current?.material.uniforms.sunPosition.value.copy(skySun);
    });
    return <Sky ref={sky} distance={look.distance} turbidity={look.haze} rayleigh={look.blue}
        mieCoefficient={look.glow} mieDirectionalG={look.glowTight} />;
}

// The sky light, the soft fill, the sun (it casts the shadows) and the lamp over the table
function Lights({ mood, moodName, radius, shadowMapSize, castShadow, photo, gliding }: { mood: MoodTune; moodName: SceneMood; radius: number; shadowMapSize: number; castShadow: boolean; photo: boolean; gliding: boolean }) {
    const t = useTune();
    useFramesWhile(FRAMES.busy, gliding);      // the time of day changing: the sun and its shadows move for a while
    const fill = t['Fill'], stars = t['Stars'];
    // the fill light's colour follows the time of day as it glides (moodGlide.ts); its picture of the light is redrawn
    // every frame only while the time of day is changing (frames: Infinity), then once and kept
    const lamp = useRef<Mesh>(null);
    useFrame(() => {
        const material = lamp.current?.material as MeshBasicMaterial | undefined;
        material?.color.copy(liveMood.lamp).multiplyScalar(fill.power);
    });
    const reach = rimOuter(radius) + 3;     // how far the sun's shadows reach from the centre: the whole board and its rim
    const shadowSize = Math.max(512, shadowMapSize);
    return (
        <>
            <Environment resolution={fill.resolution} frames={gliding ? Infinity : 1}>
                <Lightformer ref={lamp} intensity={fill.power} color={mood.lamp} position={[0, fill.height, 0]} scale={fill.size}/>

            </Environment>
            {/* photo mode: no clouds (they're flat cards that turn to face the camera; the path tracer would see white sheets) */}
            {!photo && t['Clouds'].on && <DistantClouds />}
            <Sun mood={mood} reach={reach} shadowSize={shadowSize} castShadow={castShadow} />
            {t['Sky'].on && <SkyDome />}
            {moodName === 'night' && <Stars radius={stars.radius} depth={stars.depth} count={stars.count} factor={stars.size} saturation={stars.saturation} fade={stars.fade} speed={stars.speed} />}.
            {/* <Stars  /> */}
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
    // the vignette darkens and lightens with the time of day as it glides (moodGlide.ts)
    const vignetteRef = useRef<VignetteEffect>(null);
    useFrame(() => { if (vignetteRef.current) vignetteRef.current.darkness = vignette.on ? liveMood.vignette * vignette.darknessScale : 0; });
    return (
        <EffectComposer key={samples} multisampling={samples}>
            <N8AO enabled={ao.on} halfRes={ao.halfRes} aoRadius={ao.radius} distanceFalloff={ao.distanceFalloff} intensity={ao.intensity} color={ao.color} />
            <Bloom opacity={bloom.on ? 1 : 0} luminanceThreshold={bloom.threshold} luminanceSmoothing={bloom.smoothing} intensity={bloom.intensity} mipmapBlur />
            <Vignette ref={vignetteRef} offset={vignette.offset} darkness={vignette.on ? mood.vignette * vignette.darknessScale : 0} />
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
        <group>
            <mesh >
            <planeGeometry />
            </mesh>
        </group>
            {corners.map(([x, z], i) => <Candle key={i} x={x} z={z} seed={i * 3.1} />)}
        </>
    );
}

// The camera itself. BoardCamera.tsx moves it (framing, glides, turning, the turn's focus); this picks what kind it is:
// Tune -> Camera -> type, unless the camera style needs one kind (kind: Isometric is flat, Fly and Shoulder aren't).
// Switching kind swaps the camera; the controls pick up the new one and frame the board again.
export type CameraKind = 'perspective' | 'orthographic';
function TuneCamera({ kind }: { kind?: CameraKind }) {
    const cam = useTune()['Camera'];
    return (kind ?? cam.type) === 'perspective'
        ? <PerspectiveCamera key="perspective" makeDefault position={[0, 60, 40]} near={0.5} far={3000} />   // its lens: the angle's (BoardCamera)
        : <OrthographicCamera key="orthographic" makeDefault position={[0, 100, 0]} zoom={startZoom()} near={0.1} far={3000} />;
}

// Photo mode on the board (Ultra, the Photo button). Turning it on swaps trees and figures to their light models (fewer
// triangles: BoardModels.tsx, TokenOnBoard.tsx); once they've loaded and nothing has changed for a moment, the path tracer
// gets the scene, lit by the photo's sky light (lighting/photoSky.ts) and the sun. Its values: 'Photo' in TUNE.
function BoardPhoto({ photo, drawWhenOff, mood }: { photo: boolean; drawWhenOff: boolean; mood: MoodTune }) {
    const look = useTune()['Photo'];
    useFramesWhile(FRAMES.busy, photo);      // the path tracer builds its picture over many frames
    // ready: photo mode has been on, with nothing loading, for 0.7 s. The loading state is checked a few times a second
    // (subscribing to it re-renders this while other parts of the board are still rendering, which React warns about).
    const [ready, setReady] = useState(false);
    useEffect(() => {
        setReady(false);
        if (!photo) return;
        let quietSince = 0;
        const check = setInterval(() => {
            if (useProgress.getState().active) { quietSince = 0; return; }
            if (!quietSince) quietSince = performance.now();
            if (performance.now() - quietSince >= 700) { setReady(true); clearInterval(check); }
        }, 100);
        return () => clearInterval(check);
    }, [photo]);
    const sky = useMemo(() => photoSky({ sky: mood.sky, horizon: mood.horizon, ground: mood.ground }, look.skyPower),
        [mood.sky, mood.horizon, mood.ground, look.skyPower]);
    useEffect(() => () => sky.dispose(), [sky]);
    return <PathTracer enabled={photo && ready} drawWhenOff={drawWhenOff} onSamples={setPhotoSamples}
        environment={sky} bounces={look.bounces} screenResolution />;
}

// Moves the live colours towards this mood every frame, at the sun's pace (Lights.sunGlide), and says when a change
// starts and ends (only then: a re-render per frame would be wasteful)
function MoodGlide({ mood, onGliding }: { mood: MoodTune; onGliding: (on: boolean) => void }) {
    const speed = useTune()['Lights'].sunGlide;
    const was = useRef(false);
    glideMood(mood, speed, 0);                      // the very first time: start at this mood
    useFrame((_, delta) => {
        const moving = glideMood(mood, speed, Math.min(delta, 0.1));
        if (moving !== was.current) { was.current = moving; onGliding(moving); }
    });
    return null;
}

// Keeps the clock that water, fog and dust read
function Clock() {
    useFrame((_, delta) => { waterTime.value += delta; });
    return null;
}

// Everything about the look that sits around the game: placed inside the canvas
function TuneStage({ look, radius, frame, noEffects, cameraKind, children }: { look: SceneLook; radius: number; frame: BoardFrame; noEffects: boolean; cameraKind?: CameraKind; children: ReactNode }) {
    const graphics = useGraphics();
    const values = useTuneValues();
    const moodName: SceneMood = look.mood && `Mood: ${look.mood}` in values ? look.mood : 'day';
    const mood = values[`Mood: ${moodName}`];
    const show = values['Show'];
    const room = look.room;                     // the scene's own Room setting (Settings → Room and candles)
    // Photo mode (Ultra only, the Photo button): the path tracer draws instead of the lens; weather and dust step aside
    // until they have photo stand-ins (board-ultra step 2)
    const photo = usePhotoOn() && graphics.ultra;
    const lens = show.effects && !noEffects && !photo;
    const [gliding, setGliding] = useState(false);       // the time of day is changing right now (MoodGlide)
    return (
        <TuneContext.Provider value={values}>
            <Clock />
            <TuneCamera kind={cameraKind} />
            {/* the time of day glides: every colour from the mood moves with the sun (moodGlide.ts) */}
            <MoodGlide mood={mood} onGliding={setGliding} />
            <primitive object={liveMood.background} attach="background" />
            <Lights mood={mood} moodName={moodName} radius={radius} shadowMapSize={graphics.shadowMapSize} castShadow={graphics.shadows !== 'off'} photo={photo} gliding={gliding} />
            {/* the felt goes on forever unless the Room or the World is on */}
            <Tabletop wood={values['Table'].wood} surface={values['Table'].felt} felt={!room && !values['World'].on} radius={radius} frame={frame} />
            {room && <Room radius={radius} />}
            {!room && values['World'].on && <World look={values['World']} moodName={moodName} radius={radius} />}

            {/* the game: hexes, tokens, overlays, the camera (BoardCanvas.tsx) */}
            {children}

            {show.weather && !photo && look.weather === 'rain' && <Rain radius={radius} look={values['Rain']} />}
            {show.weather && !photo && look.weather === 'snow' && <Snow radius={radius} look={values['Snow']} />}
            {show.weather && !photo && look.weather === 'fog' && <DriftingFog radius={radius} look={values['Fog']} />}
            {show.dust && !photo && <Dust radius={radius} look={{ ...values['Dust'], color: liveMood.dust }} />}
            {/* ?nofx in the address turns the lens off too: a quick test without opening the panel */}
            {lens && <Effects mood={mood} />}
            {/* Ultra: photo mode's path tracer (it draws the picture itself only while photo mode is on) */}
            {graphics.ultra && <BoardPhoto photo={photo} drawWhenOff={!lens} mood={mood} />}
        </TuneContext.Provider>
    );
}

// How sharp the board is drawn: the Graphics setting's, but on a huge screen at most maxPixels (graphicsSettings.ts):
// a 5120 x 1440 ultrawide on High draws at 75% and the browser scales it up. Follows the window's size.
function useCappedDpr(dpr: number, maxPixels: number | null) {
    const [area, setArea] = useState(() => window.innerWidth * window.innerHeight);
    useEffect(() => {
        const resized = () => setArea(window.innerWidth * window.innerHeight);
        window.addEventListener('resize', resized);
        return () => window.removeEventListener('resize', resized);
    }, []);
    if (!maxPixels) return dpr;
    return Math.min(dpr, Math.sqrt(maxPixels / Math.max(1, area)));
}

// The board's canvas: the renderer's own settings (from the player's Graphics settings), the stage, and the panel
export function TunedCanvas({ look, radius, frame, noEffects, cameraKind, children }: { look: SceneLook; radius: number; frame: BoardFrame; noEffects: boolean; cameraKind?: CameraKind; children: ReactNode }) {
    const graphics = useGraphics();
    const dpr = useCappedDpr(graphics.dpr, graphics.maxPixels);
    return (
        <>
            {/* the panel sits on the left, under the Boards button, so it never covers the toolbar */}
            <div style={{ position: 'fixed', left: 16, top: 72, width: 320, maxHeight: 'calc(100vh - 140px)', overflowY: 'auto', zIndex: 20, display: TUNING ? 'block' : 'none' }}>
                <Leva fill hidden={!TUNING} collapsed={false} titleBar={{ title: 'Tune (copy values to keep them)', filter: true }} />
            </div>
            {/* the camera is set inside, by TuneCamera (Tune -> Camera -> type) */}
            {/* frameloop demand: a new picture only when frameDriver.tsx asks (busy 60, gentle 30, still 0), not every screen refresh */}
            {/* antialias: the canvas smooths edges itself only when the effects don't (they smooth the picture with their own
                multisampling, and the canvas's would then only smooth the finished flat picture: work for nothing) */}
            <Canvas key={graphics.level} frameloop={DRAW_ALWAYS ? 'always' : 'demand'} shadows={graphics.shadows !== 'off'} dpr={dpr}
                gl={{ antialias: graphics.antialias && (noEffects || !TUNE['Show'].effects) }}>
                {!DRAW_ALWAYS && <FrameDriver />}
                <TuneStage look={look} radius={radius} frame={frame} noEffects={noEffects} cameraKind={cameraKind}>{children}</TuneStage>
            </Canvas>
        </>
    );
}
