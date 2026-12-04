// The table's camera (spec: docs/specs/board-camera.md). Pick a style, and after that the camera is yours:
//   3D        : lean and turn freely. Drag turns around the table, right-drag pans, the wheel zooms to the mouse.
//   Isometric : a flat camera (no perspective) at a fixed lean, like a tactics game. Drag pans, right-drag turns.
//   Map       : straight down, like a map. Drag pans, right-drag turns the map.
//   Shoulder  : behind and above the selected token (or whoever's turn it is), following it. Drag turns around it.
//   Fly       : fly anywhere: drag to look, W A S D to move, Q E down and up, Shift faster.
// The keys (all but Fly): W A S D or the arrows pan, + and - zoom. V and F (switch, reset): CameraMenu.tsx.
// And three helpers, each on or off in the camera menu:
//   Follow the turn : on a new turn, glide in on whoever's turn it is; slide over to the selected token; follow a walk
//   Showcase        : after a while with nobody touching anything, circle the board slowly (3D and Isometric)
//   TV director     : picks the shots by itself (the players' view): the turn, a close-up on a hit, a slow circle
//                     between fights. Someone moving the camera pauses it for a moment.
// Every number: Tune.tsx -> Camera, 'View: …', Follow, Showcase, Director.
import { useEffect, useRef } from 'react'
import { CameraControls } from '@react-three/drei'
import CameraControlsImpl from 'camera-controls'
import { Box3, Vector3, PerspectiveCamera, OrthographicCamera } from 'three'
import { rimOuter } from './ground/TableScenery.tsx'
import { RIM_WOOD, type BoardBox } from './ground/hexMath.ts'
import { useThree, useFrame } from '@react-three/fiber'
import { follow, spotOf } from './followTarget.ts'
import { useFramesWhile, FRAMES } from './frameDriver.tsx'
import { useTune, type CameraKind } from './Tune.tsx'

export type CameraStyle = '3d' | 'iso' | 'map' | 'shoulder' | 'fly';
export const CAMERA_STYLES: { id: CameraStyle; label: string }[] = [
    { id: '3d', label: '3D' }, { id: 'iso', label: 'Isometric' }, { id: 'map', label: 'Map' },
    { id: 'shoulder', label: 'Shoulder' }, { id: 'fly', label: 'Fly' },
];
export const CAMERA_STYLE_LABEL = Object.fromEntries(CAMERA_STYLES.map((s) => [s.id, s.label])) as Record<CameraStyle, string>;
// the dock's switch (and V) goes round these three; Shoulder and Fly are picked from the camera menu
export const SWITCH_STYLES: CameraStyle[] = ['3d', 'iso', 'map'];

// The kind of camera a style needs (Tune.tsx swaps it): Isometric is flat; Shoulder and Fly need perspective
export function cameraKindOf(style: CameraStyle): CameraKind | undefined {
    if (style === 'iso') return 'orthographic';
    if (style === 'shoulder' || style === 'fly') return 'perspective';
    return undefined;                                   // 3D and Map: Tune -> Camera -> type
}

type Spot = [number, number, number];
const MAX_LEAN = Math.PI / 2.1;     // never let the camera drop below the table edge (about 86° from straight down)
const DEG = Math.PI / 180;
const { ACTION } = CameraControlsImpl;
const PADDING = { paddingTop: 1, paddingBottom: 0.5, paddingLeft: 0.5, paddingRight: 0.5 };

// A framing of the whole board: how far it leans from straight down and turns around the table (radians), the box
// it frames, and the perspective camera's lens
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
// A small area around one spot (a turn, a hit): `size` world units each way
function spotBox(at: Spot, lean: number, size: number) {
    const deep = size * Math.cos(lean) + 0.5;
    return new Box3(new Vector3(at[0] - size, at[1] - 0.2, at[2] - deep), new Vector3(at[0] + size, at[1] + 1, at[2] + deep));
}

// Frame the shot, then lean to its angle. fitToBox measures the box from the nearest straight angle (a quarter turn, and
// straight above or from the side) to where the camera is heading, and the boxes here are made for measuring from
// straight above, at the shot's own turn (boardBox, spotBox: their depth is already
// shortened for the lean). So: head for straight above first, then fit, then lean. Only where the camera is heading
// changes on the way: on screen it glides once, from where it is to the end.
function frame(c: CameraControlsImpl, shot: Shot, glide: boolean) {
    measured(c, () => {
        c.rotateTo(shot.turn, 0, glide);                // from the style's own turn, so every framing comes out the same
        c.fitToBox(shot.box, glide, PADDING);
    });
    c.rotateTo(shot.turn, Math.min(shot.lean, MAX_LEAN), glide);
}
// While measuring, the lean may go to straight above even where the style locks it (Isometric's is fixed, and a
// locked lean turned "straight above" into "from the side"). The lock is back before the camera leans again.
function measured(c: CameraControlsImpl, measure: () => void) {
    const min = c.minPolarAngle, max = c.maxPolarAngle;
    c.minPolarAngle = 0; c.maxPolarAngle = Math.PI;
    measure();
    c.minPolarAngle = min; c.maxPolarAngle = max;
}
// Frame a spot; the angle stays as it is unless one is given
function frameSpot(c: CameraControlsImpl, at: Spot, size: number, angle?: { lean: number; turn: number }) {
    const lean = angle?.lean ?? c.polarAngle, turn = angle?.turn ?? c.azimuthAngle;
    measured(c, () => {                                 // from straight above (see frame)
        c.rotateTo(turn, 0, true);
        c.fitToBox(spotBox(at, lean, size), true, PADDING);
    });
    c.rotateTo(turn, Math.min(lean, MAX_LEAN), true);
}

export function BoardCamera({ style, fitKey, focus, focusId = null, turnAt, turnId = null, anchor, moment, followTurn, showcase, director, painting = false, radius, box = null }: {
    style: CameraStyle;
    fitKey: number;                               // change it (count up) to reset the view
    focus?: Spot | null;                          // the selected token, else whoever's turn it is: Follow slides over to them
    focusId?: number | null;                      // which token focus (and anchor) is on: when that same piece moves, the walk is followed instead
    turnId?: number | null;                       // which token turnAt is on
    turnAt?: Spot | null;                         // whoever's turn it is (Follow and the director frame them)
    anchor?: Spot | null;                         // who Shoulder stands behind (the selected token, else whoever's turn it is)
    moment?: { key: string; at: Spot } | null;    // the last big moment (a hit): the director's close-up
    followTurn: boolean;
    showcase: boolean;
    director: boolean;
    painting?: boolean;                           // a paint tool is on: left-drag paints, the camera keeps the right button
    radius: number;
    box?: BoardBox | null;
}) {
    const controls = useRef<CameraControlsImpl>(null);
    useFramesWhile(FRAMES.busy, showcase || director);     // the showcase circle and the TV director move the camera by themselves
    const size = useThree((s) => s.size);
    const camera = useThree((s) => s.camera);            // swapped when the camera's kind changes
    const tune = useTune();
    const cam = tune['Camera'];
    // Shoulder needs someone to stand behind; without anyone it works like 3D
    const mode: CameraStyle = style === 'shoulder' && !anchor ? '3d' : style;

    // this style's framing of the whole board, from its preset in Tune
    function shotOf(): Shot {
        if (mode === 'map') { const p = tune['View: top']; return { lean: 0, turn: p.turn * DEG, box: boardBox(radius, 0, p.fit, box), lens: p.lens }; }
        const lens = tune['View: overview'].lens;
        if (mode === 'iso') { const p = tune['View: iso']; return { lean: p.lean * DEG, turn: p.turn * DEG, box: boardBox(radius, p.lean * DEG, p.fit, box), lens }; }
        const p = tune['View: overview'];
        return { lean: p.lean * DEG, turn: p.turn * DEG, box: boardBox(radius, p.lean * DEG, p.fit, box), lens };
    }
    const shot = shotOf();

    // the perspective camera's lens comes from the style
    const lens = mode === 'shoulder' ? tune['View: shoulder'].lens : mode === 'fly' ? tune['View: fly'].lens : shot.lens;
    useEffect(() => {
        if (camera instanceof PerspectiveCamera && camera.fov !== lens) {
            camera.fov = lens;
            camera.updateProjectionMatrix();
        }
    }, [camera, lens]);

    // ---- how the mouse works in each style (and with a paint tool on) ----
    function setUp(c: CameraControlsImpl) {
        const flat = c.camera instanceof OrthographicCamera;
        c.azimuthRotateSpeed = 1; c.polarRotateSpeed = 1;
        c.minDistance = cam.nearest; c.maxDistance = cam.farthest;
        c.mouseButtons.wheel = flat ? ACTION.ZOOM : ACTION.DOLLY;
        c.touches.one = ACTION.TOUCH_ROTATE;
        const iso = tune['View: iso'].lean * DEG;
        switch (mode) {
            case 'map':
            case 'iso':
                c.minPolarAngle = c.maxPolarAngle = mode === 'map' ? 0 : iso;     // the lean is fixed
                c.mouseButtons.left = painting ? ACTION.NONE : ACTION.TRUCK;
                c.mouseButtons.right = painting ? ACTION.TRUCK : ACTION.ROTATE;
                c.touches.one = ACTION.TOUCH_TRUCK;
                break;
            case 'shoulder':
                c.minPolarAngle = 0.2; c.maxPolarAngle = MAX_LEAN;
                c.minDistance = 3; c.maxDistance = 30;
                c.mouseButtons.left = painting ? ACTION.NONE : ACTION.ROTATE;
                c.mouseButtons.right = painting ? ACTION.ROTATE : ACTION.NONE;      // it stays on the token: no panning
                break;
            case 'fly':
                // the camera looks at a point just ahead of itself, so "turning" is looking around (hence the minus)
                c.minPolarAngle = 0.05; c.maxPolarAngle = Math.PI - 0.05;
                c.minDistance = c.maxDistance = 1;
                c.azimuthRotateSpeed = -0.35; c.polarRotateSpeed = -0.35;
                c.mouseButtons.left = painting ? ACTION.NONE : ACTION.ROTATE;
                c.mouseButtons.right = painting ? ACTION.ROTATE : ACTION.NONE;
                c.mouseButtons.wheel = ACTION.NONE;
                break;
            default:   // 3D
                c.minPolarAngle = 0; c.maxPolarAngle = MAX_LEAN;
                c.mouseButtons.left = painting ? ACTION.NONE : ACTION.ROTATE;
                c.mouseButtons.right = painting ? ACTION.ROTATE : ACTION.TRUCK;
        }
    }
    useEffect(() => { if (controls.current) setUp(controls.current); }, [painting]);   // eslint-disable-line react-hooks/exhaustive-deps

    // Fly: keep the camera where it is, and look at a point 1 unit ahead of it
    function enterFly(c: CameraControlsImpl) {
        const at = c.getPosition(new Vector3()), target = c.getTarget(new Vector3());
        const ahead = target.sub(at).normalize().add(at);
        c.setLookAt(at.x, at.y, at.z, ahead.x, ahead.y, ahead.z, false);
    }
    // Shoulder: up close behind the token, a little low (useFrame keeps it on the token)
    function enterShoulder(c: CameraControlsImpl) {
        const p = tune['View: shoulder'];
        if (anchor) c.moveTo(anchor[0], anchor[1] + p.lift, anchor[2], true);
        c.dollyTo(p.distance, true);
        c.rotatePolarTo(p.lean * DEG, true);
    }
    // Reset view in each style
    function reset(c: CameraControlsImpl) {
        if (mode === 'shoulder') return enterShoulder(c);
        if (mode === 'fly') {
            // above the board's near edge, looking at its middle
            const mid = shot.box.getCenter(new Vector3()), r = rimOuter(radius);
            c.setLookAt(mid.x, r * 0.9, mid.z + r * 1.1, mid.x, 0, mid.z, true);
            return;
        }
        frame(c, shot, true);
    }

    // ---- the first look: from high above, turned a quarter away, a slow swoop down into the style's framing ----
    // It runs on the first frame the controls exist (they come a moment after this component), and again, without the
    // swoop, when the camera is swapped (Isometric's flat camera, and back).
    const setUpFor = useRef<CameraControlsImpl | null>(null);
    const reframeIn = useRef(0);          // frames left until a swapped camera is framed (0: nothing waiting)
    function firstLook(c: CameraControlsImpl) {
        const swoop = setUpFor.current === null;
        setUpFor.current = c;
        if (mode === 'fly') {               // fly in from above the near edge
            c.minDistance = cam.nearest; c.maxDistance = cam.farthest;
            reset(c);
            c.addEventListener('rest', function settled() { c.removeEventListener('rest', settled); enterFly(c); setUp(c); });
            return;
        }
        setUp(c);
        if (mode === 'shoulder') return enterShoulder(c);
        // A swapped camera (Isometric's flat one, and back): frame it once it has settled in (it learns the screen's size
        // over its first few frames, and a slow machine draws those late, so this counts frames, not time)
        if (!swoop) { reframeIn.current = 8; return; }
        c.rotateTo(shot.turn + Math.PI / 2, 0.05, false);
        if (c.camera instanceof PerspectiveCamera) c.dollyTo(c.distance * 2.2, false);   // a perspective camera zooms by moving away
        else c.zoomTo(c.camera.zoom * 0.4, false);                                       // a flat one by scaling
        c.smoothTime = cam.introGlide;
        const settle = () => { c.smoothTime = cam.glide; c.removeEventListener('rest', settle); };
        c.addEventListener('rest', settle);
        frame(c, shot, true);
    }

    // ---- a new style (on the same camera; a swapped camera goes through firstLook) ----
    const lastMode = useRef(mode);
    useEffect(() => {
        const c = controls.current;
        const was = lastMode.current;
        lastMode.current = mode;
        if (!c || was === mode || setUpFor.current !== c) return;
        if (mode === 'fly') { enterFly(c); setUp(c); return; }
        setUp(c);
        if (mode === 'shoulder') return enterShoulder(c);
        // from Fly or Shoulder, frame the whole board again; between 3D and Map keep the spot and only lean
        if (was === 'fly' || was === 'shoulder') return frame(c, shot, true);
        // into or out of Isometric the camera itself is swapped (flat <-> perspective): a zoom from one means nothing to
        // the other, so frame again once the new camera has settled in
        if (was === 'iso' || mode === 'iso') { reframeIn.current = 8; return; }
        c.rotatePolarTo(Math.min(shot.lean, MAX_LEAN), true);
    }, [mode]);   // eslint-disable-line react-hooks/exhaustive-deps

    // Reset view (F)
    const fits = useRef(fitKey);
    useEffect(() => {
        if (fits.current === fitKey) return;
        fits.current = fitKey;
        const c = controls.current;
        if (!c) return;
        if (mode === 'fly') {               // glide out to the vantage point, then look from there
            c.minDistance = cam.nearest; c.maxDistance = cam.farthest;
            reset(c);
            c.addEventListener('rest', function settled() { c.removeEventListener('rest', settled); enterFly(c); setUp(c); });
        } else reset(c);
    }, [fitKey]);   // eslint-disable-line react-hooks/exhaustive-deps

    // ---- someone using the camera: the keys held down, and when anyone last touched anything ----
    const held = useRef(new Set<KeyMove>());
    const lastInput = useRef(performance.now() / 1000);
    useEffect(() => {
        const touched = () => { lastInput.current = performance.now() / 1000; };
        const typing = (e: KeyboardEvent) => {
            const el = e.target as HTMLElement | null;
            return !!el && (el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName));
        };
        const down = (e: KeyboardEvent) => {
            touched();
            // e.defaultPrevented: the key was already used (the selected object's Q E D: useTableController.ts)
            if (e.defaultPrevented || typing(e) || e.ctrlKey || e.metaKey || e.altKey) return;
            const move = KEY_MOVES[e.key.toLowerCase()];
            if (!move) return;
            held.current.add(move);
            if (move !== 'fast') e.preventDefault();
        };
        const up = (e: KeyboardEvent) => { const move = KEY_MOVES[e.key.toLowerCase()]; if (move) held.current.delete(move); };
        const clear = () => held.current.clear();             // the window lost focus: let go of everything
        window.addEventListener('keydown', down);
        window.addEventListener('keyup', up);
        window.addEventListener('blur', clear);
        window.addEventListener('pointerdown', touched);
        window.addEventListener('wheel', touched, { passive: true });
        return () => {
            window.removeEventListener('keydown', down); window.removeEventListener('keyup', up); window.removeEventListener('blur', clear);
            window.removeEventListener('pointerdown', touched); window.removeEventListener('wheel', touched);
        };
    }, []);
    const now = () => performance.now() / 1000;
    const directing = () => director && now() - lastInput.current > tune['Director'].pause;   // someone moved the camera: wait

    // ---- Follow the turn: a new turn glides in on them; a new selection slides over (zoom kept) ----
    const turnKey = turnAt ? `${turnAt[0].toFixed(2)},${turnAt[2].toFixed(2)}` : '';
    const focusKey = focus ? `${focus[0].toFixed(2)},${focus[2].toFixed(2)}` : '';
    const moves = mode !== 'fly' && mode !== 'shoulder';
    const swing = useRef(1);
    // The same piece moving is not a new turn or a new pick: its walk is followed (below), so these don't glide to where
    // it is going while it is still walking there (Gabriel, 2026-12-03: "the second you click where you want to go is
    // when the jitter happens"). A fight's turn token moving also kept re-framing the whole view.
    const lastTurnId = useRef<number | null>(null);
    const lastFocusId = useRef<number | null>(null);
    useEffect(() => {
        const c = controls.current;
        const sameOne = turnId != null && turnId === lastTurnId.current;
        lastTurnId.current = turnId;
        if (sameOne || !c || !turnAt || !moves) return;
        if (director) {
            if (!directing()) return;
            // the director frames each turn from a slightly different angle, so the TV doesn't look static
            const d = tune['Director'];
            swing.current = -swing.current;
            frameSpot(c, turnAt, d.turnSize, { lean: d.lean * DEG, turn: c.azimuthAngle + swing.current * 20 * DEG });
        } else if (followTurn) frameSpot(c, turnAt, tune['Follow'].size);
    }, [turnKey]);   // eslint-disable-line react-hooks/exhaustive-deps
    useEffect(() => {
        const sameOne = focusId != null && focusId === lastFocusId.current;
        lastFocusId.current = focusId;
        if (sameOne) return;
        if (!director && followTurn && moves && focus && controls.current) controls.current.moveTo(focus[0], focus[1], focus[2], true);
    }, [focusKey]);   // eslint-disable-line react-hooks/exhaustive-deps

    // ---- the TV director: a close-up on a hit, then back to the turn (or the whole board) ----
    useEffect(() => {
        const c = controls.current;
        if (!c || !moment || !moves || !directing()) return;
        const d = tune['Director'];
        frameSpot(c, moment.at, d.hitSize, { lean: d.lean * DEG, turn: c.azimuthAngle });
        const back = window.setTimeout(() => {
            if (!directing()) return;
            if (turnAt) frameSpot(c, turnAt, d.turnSize);
            else frame(c, shot, true);
        }, d.hitHold * 1000);
        return () => window.clearTimeout(back);
    }, [moment?.key]);   // eslint-disable-line react-hooks/exhaustive-deps
    // the director turned on outside a fight: the whole board (then the slow circle, below)
    useEffect(() => {
        const c = controls.current;
        if (director && c && moves && !turnAt) frame(c, shot, true);
    }, [director]);   // eslint-disable-line react-hooks/exhaustive-deps

    useFrame((_, delta) => {
        const c = controls.current;
        if (!c) return;
        if (setUpFor.current !== c) firstLook(c);
        // (at once: the picture changes kind anyway, and a glide from the new camera's own zoom looked like a lurch)
        if (reframeIn.current > 0 && --reframeIn.current === 0) frame(c, shot, false);
        // Shoulder stays on its token (walking or not); Follow and the director follow a walk
        if (mode === 'shoulder' && anchor) {
            const [ax, ay, az] = spotOf(focusId, anchor);        // behind the piece as it is drawn, walking or not
            c.moveTo(ax, ay + tune['View: shoulder'].lift, az, true);
        } else if ((followTurn || director) && moves && follow.walking) c.moveTo(follow.at.x, follow.at.y, follow.at.z, true);

        // the keys
        const keys = held.current;
        if (keys.size > 0) keyMove(c, keys, delta);

        // Showcase (and the director between fights): after a while untouched, a slow circle
        const s = tune['Showcase'];
        const circling = (showcase || (director && !turnAt)) && (mode === '3d' || mode === 'iso') && now() - lastInput.current > s.after;
        if (circling) c.rotate(s.speed * DEG * delta, 0, false);
    });

    function keyMove(c: CameraControlsImpl, keys: Set<KeyMove>, delta: number) {
        const x = (keys.has('right') ? 1 : 0) - (keys.has('left') ? 1 : 0);
        const y = (keys.has('up') ? 1 : 0) - (keys.has('down') ? 1 : 0);
        const zoom = (keys.has('in') ? 1 : 0) - (keys.has('out') ? 1 : 0);
        if (mode === 'fly') {
            const step = tune['View: fly'].speed * delta * (keys.has('fast') ? 3 : 1);
            const rise = (keys.has('rise') ? 1 : 0) - (keys.has('sink') ? 1 : 0);
            if (y) {   // where it looks, up and down included
                const at = c.getPosition(new Vector3()), target = c.getTarget(new Vector3());
                const go = target.clone().sub(at).normalize().multiplyScalar(y * step);
                c.setLookAt(at.x + go.x, at.y + go.y, at.z + go.z, target.x + go.x, target.y + go.y, target.z + go.z, false);
            }
            if (x) c.truck(x * step, 0, false);
            if (rise) c.elevate(rise * step, false);
            return;
        }
        if (mode === 'shoulder') {   // A D turn around the token, W S come closer and go back
            if (x) c.rotate(-x * 1.6 * delta, 0, true);
            if (y || zoom) c.dolly((y + zoom) * 8 * delta, true);
            return;
        }
        // pan about as fast as the view is big, so it feels the same zoomed in or out
        const flat = c.camera instanceof OrthographicCamera;
        const step = cam.keyPan * delta * (flat ? 400 / c.camera.zoom : c.distance);
        if (x) c.truck(x * step, 0, true);
        if (y) { if (mode === 'map') c.truck(0, -y * step, true); else c.forward(y * step, true); }   // Map: up the screen; the others: along the ground
        if (zoom) { if (flat) c.zoom(zoom * c.camera.zoom * delta, true); else c.dolly(zoom * step * 0.8, true); }
    }

    // the window (or TV) changed size: frame again
    const sized = useRef(false);
    useEffect(() => {
        if (!sized.current) { sized.current = true; return; }      // the first size is the first look's job
        if (controls.current && moves) frame(controls.current, shot, false);
    }, [size.width, size.height]);   // eslint-disable-line react-hooks/exhaustive-deps

    return (
        <CameraControls ref={controls} makeDefault
            smoothTime={cam.glide}            // how long a glide takes to settle (seconds, roughly)
            draggingSmoothTime={cam.dragGlide}   // how closely a drag follows the hand
            dollyToCursor                     // zoom towards the mouse, not the middle of the screen
            minZoom={cam.zoomMin} maxZoom={cam.zoomMax} />   // the flat camera's zoom limits (distances: setUp)
    );
}

// which key does what (lower case; the arrows keep their names). Q E: Fly only.
type KeyMove = 'up' | 'down' | 'left' | 'right' | 'in' | 'out' | 'rise' | 'sink' | 'fast';
const KEY_MOVES: Record<string, KeyMove> = {
    w: 'up', arrowup: 'up', s: 'down', arrowdown: 'down', a: 'left', arrowleft: 'left', d: 'right', arrowright: 'right',
    '+': 'in', '=': 'in', '-': 'out', _: 'out', e: 'rise', q: 'sink', shift: 'fast',
};
