// The table's camera (Stage 2 polish, piece 8). Made for a TV: the board frames itself to fill the screen,
// every change of view glides instead of jumping, and the DM can still pan, turn and zoom by hand.
//   Tilted view  : the default, a slight angle like looking across a real table. Drag turns, right-drag pans.
//   Top-down view: straight down, like a map. Drag pans (no turning).
//   Fit          : glide back to the whole board.
// The camera itself (flat orthographic, or perspective with a lens) and how it glides and zooms: Tune.tsx -> Camera.
import { useEffect, useRef } from 'react'
import { CameraControls } from '@react-three/drei'
import CameraControlsImpl from 'camera-controls'
import { Box3, Vector3 } from 'three'
import { rimOuter } from './ground/TableScenery.tsx'
import { RIM_WOOD, type BoardBox } from './ground/hexMath.ts'
import { useThree, useFrame } from '@react-three/fiber'
import { follow } from './followTarget.ts'
import { useTune } from './Tune.tsx'

export type BoardView = 'tilt' | 'top';

const TILT = 2.15;                  // how far the tilted view leans from straight down (radians, about 43°)
const MAX_LEAN = Math.PI / 2.1;     // never let the camera drop below the table edge
// The whole board, rim included: what "fit" frames. Built for this board's radius so a small board fills the screen.
// box: a rect or square board's straight rim (its inside edge); null for a hexagon board.
function boardBox(radius: number, view: BoardView, box: BoardBox | null = null) {
    if (box) {
        const x = (box.minX + box.maxX) / 2, z = (box.minZ + box.maxZ) / 2;     // a rect board's middle is not exactly hex 0,0
        const halfWide = (box.maxX - box.minX) / 2 + RIM_WOOD, halfDeep = (box.maxZ - box.minZ) / 2 + RIM_WOOD;
        const deep = view === 'top' ? halfDeep : halfDeep * Math.cos(TILT) + 1;
        return new Box3(new Vector3(x - halfWide, -0.2, z - deep), new Vector3(x + halfWide, 1, z + deep));
    }
    const outer = rimOuter(radius);
    const depth = view === 'top' ? outer : outer * Math.cos(TILT) + 1;   // leaning, the board looks shorter top-to-bottom
    return new Box3(new Vector3(-outer, -0.2, -depth), new Vector3(outer, 1, depth));
}
const { ACTION } = CameraControlsImpl;

const PADDING = { paddingTop: 1, paddingBottom: 0.5, paddingLeft: 0.5, paddingRight: 0.5 };

// Frame the whole board, then lean to the view's angle. The order matters: fitToBox also snaps the camera to the
// nearest straight-on angle, so the lean has to come after it.
function frame(c: CameraControlsImpl, view: BoardView, glide: boolean, radius: number, box: BoardBox | null) {
    c.fitToBox(boardBox(radius, view, box), glide, PADDING);
    c.rotateTo(0, view === 'top' ? 0 : TILT, glide);
}

// fitKey: change it (e.g. count up) to glide back to the whole board
// focus: a spot to glide to (whose turn it is); changes to it slide the camera over without changing the zoom
// painting: a paint tool is on, so a left-drag paints; the camera moves with the right button instead
export function BoardCamera({ view, fitKey, focus, painting = false, radius, box = null }: { view: BoardView; fitKey: number; focus?: [number, number, number] | null; painting?: boolean; radius: number; box?: BoardBox | null }) {
    const controls = useRef<CameraControlsImpl>(null);
    const size = useThree((s) => s.size);
    const camera = useThree((s) => s.camera);            // swapped when Tune -> Camera -> type changes
    const cam = useTune()['Camera'];
    const perspective = cam.type === 'perspective';
    const first = useRef(true);

    // the view changed (or it's the first draw): set up how the mouse works, lean the camera, frame the board
    useEffect(() => {
        const c = controls.current;
        if (!c) return;
        const glide = !first.current;          // the very first framing happens at once, after that everything glides
        first.current = false;
        if (view === 'top') {
            c.minPolarAngle = 0;
            c.maxPolarAngle = 0;                               // straight down only
            c.mouseButtons.left = painting ? ACTION.NONE : ACTION.TRUCK;     // drag = pan, like a map
            c.mouseButtons.right = ACTION.TRUCK;
            c.touches.one = ACTION.TOUCH_TRUCK;
        } else {
            c.minPolarAngle = 0;
            c.maxPolarAngle = MAX_LEAN;
            c.mouseButtons.left = painting ? ACTION.NONE : ACTION.ROTATE;    // drag = turn around the table
            c.mouseButtons.right = painting ? ACTION.ROTATE : ACTION.TRUCK;
            c.touches.one = ACTION.TOUCH_ROTATE;
        }
        if (!glide) {
            // the very first time: start high, turned and far out, then sweep down onto the table
            c.rotateTo(-Math.PI * 0.6, 0.15, false);
            if (perspective) c.dollyTo(c.distance * 2.5, false);       // a perspective camera zooms by moving away
            else c.zoomTo(c.camera.zoom * 0.35, false);               // an orthographic one by scaling
            frame(c, view, true, radius, box);
        } else frame(c, view, glide, radius, box);
    }, [view, fitKey, radius, box, camera]);   // camera: a new one (Tune -> Camera -> type) gets new controls, set up and framed here

    // a paint tool turned on or off: only the mouse buttons change
    useEffect(() => {
        const c = controls.current;
        if (!c) return;
        c.mouseButtons.left = painting ? ACTION.NONE : view === 'top' ? ACTION.TRUCK : ACTION.ROTATE;
        c.mouseButtons.right = painting && view !== 'top' ? ACTION.ROTATE : ACTION.TRUCK;
    }, [painting, view]);


    useFrame(() => {
        const c = controls.current;
        if (c && follow.walking) c.moveTo(follow.at.x, follow.at.y, follow.at.z, true);
    });

    // whose turn it is changed: slide over to them (the DM can still move the camera any time)
    const focusKey = focus ? `${focus[0].toFixed(2)},${focus[2].toFixed(2)}` : '';
    useEffect(() => {
        if (focus && controls.current) controls.current.moveTo(focus[0], focus[1], focus[2], true);
    }, [focusKey]);

    // the window (or TV) changed size: frame the board again
    const sized = useRef(false);
    useEffect(() => {
        if (!sized.current) { sized.current = true; return; }      // the first size is the fly-in's job
        if (controls.current) frame(controls.current, view, false, radius, box);
    }, [size.width, size.height, view, radius, box]);
    return (
        <CameraControls ref={controls} makeDefault
            smoothTime={cam.glide}            // how long a glide takes to settle (seconds, roughly)
            draggingSmoothTime={cam.dragGlide}   // how closely a drag follows the hand
            dollyToCursor                     // zoom towards the mouse, not the middle of the screen
            minZoom={cam.zoomMin} maxZoom={cam.zoomMax}            // the orthographic camera's zoom limits
            minDistance={cam.nearest} maxDistance={cam.farthest} />   // the perspective camera's
    );
}
