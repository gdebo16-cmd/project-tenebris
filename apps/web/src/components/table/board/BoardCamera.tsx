// The table's camera (Stage 2 polish, piece 8; angles: side track C2, spec docs/specs/board-camera.md).
// Made for a TV: the board frames itself to fill the screen, every change of view glides instead of jumping, and the
// DM can still pan, turn and zoom by hand. Four angles, each a preset in Tune.tsx ('View: …'), picked by the board:
//   Overview          : the whole board at a medium lean, the general play view (a Play Session starts here)
//   Across the table  : low, as if sitting at the table
//   Close on the turn : closer in on whoever's turn it is, following them as the turn moves on
//   Top-down          : straight down, like a map, for painting (the Map Editor starts here). Drag pans, no turning.
//   Fit               : glide back to the angle's own framing.
// The camera itself (flat orthographic, or perspective) and how it glides and zooms: Tune.tsx -> Camera.
import { useEffect, useRef } from 'react'
import { CameraControls } from '@react-three/drei'
import CameraControlsImpl from 'camera-controls'
import { Box3, Vector3, PerspectiveCamera } from 'three'
import { rimOuter } from './ground/TableScenery.tsx'
import { RIM_WOOD, type BoardBox } from './ground/hexMath.ts'
import { useThree, useFrame } from '@react-three/fiber'
import { follow } from './followTarget.ts'
import { useTune } from './Tune.tsx'

export type BoardView = 'overview' | 'across' | 'close' | 'top';
export const BOARD_VIEWS: { view: BoardView; label: string }[] = [
    { view: 'overview', label: 'Overview' },
    { view: 'across', label: 'Across' },
    { view: 'close', label: 'Close' },
    { view: 'top', label: 'Top-down' },
];

const MAX_LEAN = Math.PI / 2.1;     // never let the camera drop below the table edge (about 86° from straight down)
const DEG = Math.PI / 180;
const { ACTION } = CameraControlsImpl;
const PADDING = { paddingTop: 1, paddingBottom: 0.5, paddingLeft: 0.5, paddingRight: 0.5 };

// One angle, as the camera uses it: how far it leans from straight down and turns around the table (radians), what it
// frames, and the perspective camera's lens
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
// A small area around one spot (Close on the turn): `size` world units each way
function spotBox(at: [number, number, number], lean: number, size: number) {
    const deep = size * Math.cos(lean) + 0.5;
    return new Box3(new Vector3(at[0] - size, at[1] - 0.2, at[2] - deep), new Vector3(at[0] + size, at[1] + 1, at[2] + deep));
}

// Frame the shot, then lean to its angle. The order matters: fitToBox also snaps the camera to the nearest
// straight-on angle, so the lean has to come after it.
function frame(c: CameraControlsImpl, shot: Shot, glide: boolean) {
    c.fitToBox(shot.box, glide, PADDING);
    c.rotateTo(shot.turn, Math.min(shot.lean, MAX_LEAN), glide);
}

// fitKey: change it (e.g. count up) to glide back to the angle's framing
// focus: whose turn it is; Close on the turn frames them, the other angles slide over without changing the zoom
// painting: a paint tool is on, so a left-drag paints; the camera moves with the right button instead
export function BoardCamera({ view, fitKey, focus, painting = false, radius, box = null }: { view: BoardView; fitKey: number; focus?: [number, number, number] | null; painting?: boolean; radius: number; box?: BoardBox | null }) {
    const controls = useRef<CameraControlsImpl>(null);
    const size = useThree((s) => s.size);
    const camera = useThree((s) => s.camera);            // swapped when Tune -> Camera -> type changes
    const tune = useTune();
    const cam = tune['Camera'];
    const perspective = cam.type === 'perspective';
    const first = useRef(true);

    // this angle's preset from Tune, worked out into a shot
    const focusKey = focus ? `${focus[0].toFixed(2)},${focus[2].toFixed(2)}` : '';
    function shotOf(): Shot {
        if (view === 'top') {
            const p = tune['View: top'];
            return { lean: 0, turn: p.turn * DEG, box: boardBox(radius, 0, p.fit, box), lens: p.lens };
        }
        if (view === 'close') {
            const p = tune['View: close'];
            const lean = p.lean * DEG;
            return { lean, turn: p.turn * DEG, box: focus ? spotBox(focus, lean, p.size) : boardBox(radius, lean, 1, box), lens: p.lens };
        }
        const p = tune[view === 'across' ? 'View: across' : 'View: overview'];
        return { lean: p.lean * DEG, turn: p.turn * DEG, box: boardBox(radius, p.lean * DEG, p.fit, box), lens: p.lens };
    }
    const shot = shotOf();
    // what the framing depends on, as one text: when it changes (a new angle, a slider, the turn in Close), glide there
    const shotKey = [view, shot.lean, shot.turn, shot.box.min.toArray(), shot.box.max.toArray()].join('|');

    // the perspective camera's lens comes from the angle
    useEffect(() => {
        if (camera instanceof PerspectiveCamera && camera.fov !== shot.lens) {
            camera.fov = shot.lens;
            camera.updateProjectionMatrix();
        }
    }, [camera, shot.lens]);

    // a new angle (or the first draw, or a new camera): set up how the mouse works, then frame the shot
    useEffect(() => {
        const c = controls.current;
        if (!c) return;
        const glide = !first.current;          // the very first framing happens at once, after that everything glides
        first.current = false;
        if (view === 'top') {
            c.minPolarAngle = 0;
            c.maxPolarAngle = 0;                               // straight down only
            c.touches.one = ACTION.TOUCH_TRUCK;
        } else {
            c.minPolarAngle = 0;
            c.maxPolarAngle = MAX_LEAN;
            c.touches.one = ACTION.TOUCH_ROTATE;
        }
        setButtons(c, painting, view);
        if (!glide) {
            // the very first time: start high, turned and far out, then sweep down onto the table
            c.rotateTo(-Math.PI * 0.6, 0.15, false);
            if (perspective) c.dollyTo(c.distance * 2.5, false);       // a perspective camera zooms by moving away
            else c.zoomTo(c.camera.zoom * 0.35, false);               // an orthographic one by scaling
            frame(c, shot, true);
        } else frame(c, shot, glide);
    }, [shotKey, fitKey, camera]);   // eslint-disable-line react-hooks/exhaustive-deps

    // a paint tool turned on or off: only the mouse buttons change
    useEffect(() => { if (controls.current) setButtons(controls.current, painting, view); }, [painting, view]);

    useFrame(() => {
        const c = controls.current;
        if (c && follow.walking) c.moveTo(follow.at.x, follow.at.y, follow.at.z, true);
    });

    // whose turn it is changed: the other angles slide over to them (Close on the turn frames them, above)
    useEffect(() => {
        if (view !== 'close' && focus && controls.current) controls.current.moveTo(focus[0], focus[1], focus[2], true);
    }, [focusKey]);   // eslint-disable-line react-hooks/exhaustive-deps

    // the window (or TV) changed size: frame again
    const sized = useRef(false);
    useEffect(() => {
        if (!sized.current) { sized.current = true; return; }      // the first size is the fly-in's job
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

// Left-drag turns around the table (pans in Top-down); with a paint tool on, left paints and right turns instead
function setButtons(c: CameraControlsImpl, painting: boolean, view: BoardView) {
    c.mouseButtons.left = painting ? ACTION.NONE : view === 'top' ? ACTION.TRUCK : ACTION.ROTATE;
    c.mouseButtons.right = painting && view !== 'top' ? ACTION.ROTATE : ACTION.TRUCK;
}
