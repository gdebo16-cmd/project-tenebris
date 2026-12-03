// The table's camera (spec: docs/specs/board-camera.md). Two styles, and after that the camera is yours:
//   3D  : lean and turn freely. Left-drag turns around the table, right-drag pans, the wheel zooms towards the mouse.
//         (A Play Session starts here; its starting angle: Tune.tsx -> 'View: overview'.)
//   Map : straight down, like a map. Left-drag pans, right-drag turns the map, the wheel zooms.
//         (The Map Editor starts here; Tune.tsx -> 'View: top'.)
// The keys: W A S D or the arrows pan, + and - zoom. (V switches the style and F resets the view: CameraMenu.tsx.)
// Switching the style keeps where you're looking and how close you are: only the lean changes. Reset view (fitKey)
// glides back to the style's own framing of the whole board. With a paint tool on, left-drag paints instead.
// The camera itself (perspective or flat) and how it glides, zooms and pans by key: Tune.tsx -> Camera.
import { useEffect, useRef } from 'react'
import { CameraControls } from '@react-three/drei'
import CameraControlsImpl from 'camera-controls'
import { Box3, Vector3, PerspectiveCamera } from 'three'
import { rimOuter } from './ground/TableScenery.tsx'
import { RIM_WOOD, type BoardBox } from './ground/hexMath.ts'
import { useThree, useFrame } from '@react-three/fiber'
import { follow } from './followTarget.ts'
import { useTune } from './Tune.tsx'

export type CameraStyle = '3d' | 'map';
export const CAMERA_STYLE_LABEL: Record<CameraStyle, string> = { '3d': '3D', map: 'Map' };

const MAX_LEAN = Math.PI / 2.1;     // never let the camera drop below the table edge (about 86° from straight down)
const DEG = Math.PI / 180;
const { ACTION } = CameraControlsImpl;
const PADDING = { paddingTop: 1, paddingBottom: 0.5, paddingLeft: 0.5, paddingRight: 0.5 };

// A style's framing of the whole board: how far it leans from straight down and turns around the table (radians),
// the box it frames, and the perspective camera's lens
type Shot = { lean: number; turn: number; box: Box3; lens: number };

// The whole board, rim included, `fit` times as much room around it. Leaning, the board looks shorter top-to-bottom.
// box: a rect or square board's straight rim (its inside edge); null for a hexagon board.
function boardBox(radius: number, lean: number, fit: number, box: BoardBox | null) {
    const x = box ? (box.minX + box.maxX) / 2 : 0, z = box ? (box.minZ + box.maxZ) / 2 : 0;   // a rect board's middle is not exactly hex 0,0
    const halfWide = box ? (box.maxX - box.minX) / 2 + RIM_WOOD : rimOuter(radius);
    const halfDeep = box ? (box.maxZ - box.minZ) / 2 + RIM_WOOD : rimOuter(radius);
    const deep = (halfDeep * Math.cos(lean) + (lean > 0 ? 1 : 0)) * fit, wide = halfWide * fit;
    return new Box3(new Vector3(x - wide, -0.2, z - deep), new Vector3(x + wide, 1, z + deep));
}

// Frame the shot, then lean to its angle. The order matters: fitToBox also snaps the camera to the nearest
// straight-on angle, so the lean has to come after it.
function frame(c: CameraControlsImpl, shot: Shot, glide: boolean) {
    c.fitToBox(shot.box, glide, PADDING);
    c.rotateTo(shot.turn, Math.min(shot.lean, MAX_LEAN), glide);
}

// fitKey: change it (e.g. count up) to glide back to the style's framing
// focus: whose turn it is (or the selected token): the camera slides over to them without changing the zoom
// painting: a paint tool is on, so a left-drag paints; the camera moves with the right button instead
export function BoardCamera({ style, fitKey, focus, painting = false, radius, box = null }: { style: CameraStyle; fitKey: number; focus?: [number, number, number] | null; painting?: boolean; radius: number; box?: BoardBox | null }) {
    const controls = useRef<CameraControlsImpl>(null);
    const size = useThree((s) => s.size);
    const camera = useThree((s) => s.camera);            // swapped when Tune -> Camera -> type changes
    const tune = useTune();
    const cam = tune['Camera'];
    const perspective = cam.type === 'perspective';

    // this style's framing, from its preset in Tune
    const p = style === 'map' ? { ...tune['View: top'], lean: 0 } : tune['View: overview'];
    const shot: Shot = { lean: p.lean * DEG, turn: p.turn * DEG, box: boardBox(radius, p.lean * DEG, p.fit, box), lens: p.lens };

    // the perspective camera's lens comes from the style
    useEffect(() => {
        if (camera instanceof PerspectiveCamera && camera.fov !== shot.lens) {
            camera.fov = shot.lens;
            camera.updateProjectionMatrix();
        }
    }, [camera, shot.lens]);

    // how the mouse works in this style (and with a paint tool on)
    function setUp(c: CameraControlsImpl) {
        c.minPolarAngle = 0;
        c.maxPolarAngle = style === 'map' ? 0 : MAX_LEAN;       // Map: straight down only
        c.touches.one = style === 'map' ? ACTION.TOUCH_TRUCK : ACTION.TOUCH_ROTATE;
        setButtons(c, painting, style);
    }
    useEffect(() => { if (controls.current) setUp(controls.current); }, [style, painting]);   // eslint-disable-line react-hooks/exhaustive-deps

    // The first look: start high above the board, turned a quarter away and further out, then swoop slowly down into
    // the style's own framing (how slow: Tune -> Camera -> introGlide). It runs on the first frame the controls exist
    // (they come a moment after this component), and again, without the swoop, if the camera is swapped.
    const setUpFor = useRef<CameraControlsImpl | null>(null);
    function firstLook(c: CameraControlsImpl) {
        const swoop = setUpFor.current === null;
        setUpFor.current = c;
        setUp(c);
        if (!swoop) return frame(c, shot, false);
        c.rotateTo(shot.turn + Math.PI / 2, 0.05, false);
        if (perspective) c.dollyTo(c.distance * 2.2, false);       // a perspective camera zooms by moving away
        else c.zoomTo(c.camera.zoom * 0.4, false);                 // an orthographic one by scaling
        c.smoothTime = cam.introGlide;
        const settle = () => { c.smoothTime = cam.glide; c.removeEventListener('rest', settle); };
        c.addEventListener('rest', settle);
        frame(c, shot, true);
    }

    // Reset view (F): glide back to the style's framing of the whole board
    const fits = useRef(fitKey);
    useEffect(() => {
        if (fits.current === fitKey) return;
        fits.current = fitKey;
        if (controls.current) frame(controls.current, shot, true);
    }, [fitKey]);   // eslint-disable-line react-hooks/exhaustive-deps

    // A new style: keep where you're looking and how close you are, and only lean (straight down for Map)
    const lastStyle = useRef(style);
    useEffect(() => {
        const c = controls.current;
        if (!c || lastStyle.current === style) return;
        lastStyle.current = style;
        c.rotatePolarTo(Math.min(shot.lean, MAX_LEAN), true);
    }, [style]);   // eslint-disable-line react-hooks/exhaustive-deps

    // the keys: pan with W A S D or the arrows, zoom with + and -. Held keys move smoothly, frame by frame.
    const held = useRef(new Set<string>());
    useEffect(() => {
        const typing = (e: KeyboardEvent) => {
            const el = e.target as HTMLElement | null;
            return !!el && (el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName));
        };
        const down = (e: KeyboardEvent) => {
            // e.defaultPrevented: the key was already used (the selected object's D, Duplicate: useTableController.ts)
            if (e.defaultPrevented || typing(e) || e.ctrlKey || e.metaKey || e.altKey) return;
            const key = KEY_MOVES[e.key.toLowerCase()];
            if (!key) return;
            held.current.add(key);
            e.preventDefault();
        };
        const up = (e: KeyboardEvent) => { const key = KEY_MOVES[e.key.toLowerCase()]; if (key) held.current.delete(key); };
        const clear = () => held.current.clear();             // the window lost focus: let go of everything
        window.addEventListener('keydown', down);
        window.addEventListener('keyup', up);
        window.addEventListener('blur', clear);
        return () => { window.removeEventListener('keydown', down); window.removeEventListener('keyup', up); window.removeEventListener('blur', clear); };
    }, []);

    useFrame((_, delta) => {
        const c = controls.current;
        if (!c) return;
        if (setUpFor.current !== c) firstLook(c);
        if (follow.walking) c.moveTo(follow.at.x, follow.at.y, follow.at.z, true);
        const keys = held.current;
        if (keys.size === 0) return;
        // pan about as fast as the view is big, so it feels the same zoomed in or out
        const step = cam.keyPan * delta * (perspective ? c.distance : 400 / c.camera.zoom);
        const x = (keys.has('right') ? 1 : 0) - (keys.has('left') ? 1 : 0);
        const y = (keys.has('up') ? 1 : 0) - (keys.has('down') ? 1 : 0);
        if (x) c.truck(x * step, 0, true);
        if (y) { if (style === 'map') c.truck(0, -y * step, true); else c.forward(y * step, true); }   // Map: up the screen; 3D: along the ground
        const zoom = (keys.has('in') ? 1 : 0) - (keys.has('out') ? 1 : 0);
        if (zoom) { if (perspective) c.dolly(zoom * step * 0.8, true); else c.zoom(zoom * c.camera.zoom * delta, true); }
    });

    // whose turn it is (or who is selected) changed: slide over to them, keeping the zoom
    const focusKey = focus ? `${focus[0].toFixed(2)},${focus[2].toFixed(2)}` : '';
    useEffect(() => {
        if (focus && controls.current) controls.current.moveTo(focus[0], focus[1], focus[2], true);
    }, [focusKey]);   // eslint-disable-line react-hooks/exhaustive-deps

    // the window (or TV) changed size: frame again
    const sized = useRef(false);
    useEffect(() => {
        if (!sized.current) { sized.current = true; return; }      // the first size is the first look's job
        if (controls.current) frame(controls.current, shot, false);
    }, [size.width, size.height]);   // eslint-disable-line react-hooks/exhaustive-deps

    return (
        <CameraControls ref={controls} makeDefault
            smoothTime={cam.glide}            // how long a glide takes to settle (seconds, roughly)
            draggingSmoothTime={cam.dragGlide}   // how closely a drag follows the hand
            dollyToCursor                     // zoom towards the mouse, not the middle of the screen
            minZoom={cam.zoomMin} maxZoom={cam.zoomMax}            // the orthographic camera's zoom limits
            minDistance={cam.nearest} maxDistance={cam.farthest} />   // the perspective camera's
    );
}

// which key does what (lower case; the arrows keep their names)
const KEY_MOVES: Record<string, 'up' | 'down' | 'left' | 'right' | 'in' | 'out'> = {
    w: 'up', arrowup: 'up', s: 'down', arrowdown: 'down', a: 'left', arrowleft: 'left', d: 'right', arrowright: 'right',
    '+': 'in', '=': 'in', '-': 'out', _: 'out',
};

// 3D: left-drag turns, right-drag pans. Map: left-drag pans, right-drag turns the map.
// With a paint tool on, left paints: the camera keeps only the right button (3D: turn; Map: pan).
function setButtons(c: CameraControlsImpl, painting: boolean, style: CameraStyle) {
    if (style === 'map') {
        c.mouseButtons.left = painting ? ACTION.NONE : ACTION.TRUCK;
        c.mouseButtons.right = painting ? ACTION.TRUCK : ACTION.ROTATE;
    } else {
        c.mouseButtons.left = painting ? ACTION.NONE : ACTION.ROTATE;
        c.mouseButtons.right = painting ? ACTION.ROTATE : ACTION.TRUCK;
    }
}
