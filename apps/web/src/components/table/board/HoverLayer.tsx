import { type RefObject, useState, useRef, useEffect, useMemo } from 'react'
import { type Token } from '../../../features/table/hooks/tableQueries.ts'
import { type Hex, type BoardOutline, type Board, hexKey, onBoard, findWalk, stepCost } from '@tenebris/rules/board'
import { type ThreeEvent } from '@react-three/fiber'
import { type AreaKind, hexLine } from '@tenebris/rules/sight'
import { brushAround, hexUnder } from '../../../features/table/hooks/tableUtils.ts'
import { Html } from '@react-three/drei'
import { worldToHex, rimOuter, hexToWorld, liftOf } from './ground/TableScenery.tsx'
import { HoverGlow, PathPreview } from './moments/BoardMoments.tsx'
import { HexPatches, AreaPreview } from './overlays/BoardActs.tsx'
import { MeasureLine } from '../panels/BoardLibrary.tsx'
import styles from '../../../styles/components/table/board/HoverLayer.module.css'
import { useTune } from './Tune.tsx'

// The hex under the mouse, and the footprints to it. Kept in its own small component on purpose: the mouse crosses
// hexes many times a second, and only this little piece needs to redraw when it does (not the whole board).
export function HoverLayer({ radius, board, heights, walls, walker, walkPlan, preview, onHexClick, brush, onStroke, measuring, labels }: {
    radius: number;                            // how far the board reaches (sizes the sheet that feels the mouse)
    board: BoardOutline;                       // its outline: which hexes are on it
    measuring: boolean;                        // the Measure tool: press, drag, see how far
    labels: RefObject<HTMLDivElement | null>;
    heights: Record<string, number>; walls: Set<string>; walker: Token | null;
    // turn economy E3: in a fight, on the selected token's turn: where it stands, how many hexes of movement it has
    // left, and the ground. The way to the hex under the mouse is drawn, red past what's left.
    walkPlan: { from: Hex; budget: number; board: Board } | null;
    onHexClick: (hex: Hex, e: ThreeEvent<MouseEvent>) => void;
    brush: number | null;                      // painting: rings around the mouse (0 = one hex); null = not painting
    // a finished stroke, sent to the server at once. click: the hex, when the mouse never left it (a plain click);
    // null when it was dragged across hexes. The Delete tool treats the two differently (table toolbar TB5).
    onStroke: (hexes: Hex[], click: Hex | null) => void;
    preview: { kind: AreaKind; sizeFt: number; from: Hex | null } | null;   // a shape to show under the mouse
}) {
    const look = useTune()['Highlights'];
    const [hover, setHover] = useState<Hex | null>(null);
    // ---- painting: press, drag across hexes (they're collected and shown), let go: one request for the whole stroke ----
    const stroke = useRef<Map<string, Hex> | null>(null);
    const lastHex = useRef<Hex | null>(null);   // where the stroke was at the last mouse move
    const firstHex = useRef<Hex | null>(null);  // where the stroke started
    const dragged = useRef(false);              // the stroke has reached another hex
    // the press began on an object (a tree, a wall, a house): a plain click there is the object's own (it knows which
    // object it is; the hex under the mouse's line can be the one behind a tall tree), so the stroke stays out of it.
    // A drag that starts on one is still a drag. (Objects used to swallow the press, so such a drag did nothing.)
    const onObject = useRef(false);
    const [strokeHexes, setStrokeHexes] = useState<Hex[]>([]);
    const addToStroke = (h: Hex) => {
        if (!stroke.current || brush === null) return;
        // a fast drag jumps several hexes between two mouse moves: fill in the straight line between them
        const along = lastHex.current ? hexLine(lastHex.current, h) : [h];
        if (!firstHex.current) firstHex.current = h;
        else if (h.q !== firstHex.current.q || h.r !== firstHex.current.r) dragged.current = true;
        lastHex.current = h;
        let grew = false;
        for (const step of along) {
            for (const x of brushAround(step, brush, board)) {
                const k = hexKey(x);
                if (!stroke.current.has(k)) { stroke.current.set(k, x); grew = true; }
            }
        }
        if (grew) setStrokeHexes([...stroke.current.values()]);
    };
    const endStroke = () => {
        if (!stroke.current) return;
        const hexes = [...stroke.current.values()];
        stroke.current = null;
        setStrokeHexes([]);
        if (!dragged.current && onObject.current) return;
        if (hexes.length) onStroke(hexes, dragged.current ? null : firstHex.current);
    };
    // ---- measuring: from where the mouse was pressed to where it is now (stays on show until the next press) ----
    const [measure, setMeasure] = useState<{ from: Hex; to: Hex } | null>(null);
    const measuringNow = useRef(false);
    useEffect(() => { if (!measuring) setMeasure(null); }, [measuring]);
    const footprint = useMemo(() => (brush !== null && hover ? brushAround(hover, brush, board) : []), [brush, board, hover?.q, hover?.r]);
    // the cheapest walk to the hover hex (as the server finds it: findWalk), and how far along it the movement lasts
    const walk = useMemo(() => {
        if (!walkPlan || !hover) return null;
        const w = findWalk(walkPlan.from, hover, walkPlan.board, 200, { radius: board });
        if (!w || w.path.length < 2) return null;
        let spent = 0, reach = 0;
        for (let i = 1; i < w.path.length; i++) {
            spent += stepCost(walkPlan.board, hexKey(w.path[i - 1]), hexKey(w.path[i]), { radius: board }) ?? 0;
            if (spent <= walkPlan.budget) reach = i;
        }
        // feet: each step's cost is in hexes of 5 ft (rough ground costs more); budget is the movement left, in hexes
        return { path: w.path, reach, ft: spent * 5, overFt: Math.max(0, spent - walkPlan.budget) * 5 };
    }, [walkPlan, board, hover?.q, hover?.r]);
    return (
        <>
            {/* an invisible sheet over the board that only notices which hex the mouse is over */}
            <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.1, 0]}
                onPointerMove={(e) => {
                    const h = worldToHex(e.point.x, e.point.z);
                    const inside = onBoard(h, board);
                    setHover((old) => (!inside ? null : old && old.q === h.q && old.r === h.r ? old : h));
                    if (stroke.current && inside) addToStroke(hexUnder(e.ray, heights));
                    if (measuringNow.current && inside) {
                        const to = hexUnder(e.ray, heights);
                        setMeasure((m) => (m && (m.to.q !== to.q || m.to.r !== to.r) ? { ...m, to } : m));
                    }
                }}
                onPointerOut={() => setHover(null)}
                onPointerDown={(e) => {
                    if (measuring && e.button === 0) {
                        (e.target as Element).setPointerCapture?.(e.pointerId);
                        const at = hexUnder(e.ray, heights);
                        measuringNow.current = true;
                        setMeasure({ from: at, to: at });
                        return;
                    }
                    if (brush === null || e.button !== 0) return;        // only the left button paints
                    (e.target as Element).setPointerCapture?.(e.pointerId); // keep the stroke even if the mouse leaves the board
                    stroke.current = new Map();
                    lastHex.current = null;
                    firstHex.current = null;
                    dragged.current = false;
                    onObject.current = !!e.intersections[0] && e.intersections[0].eventObject !== e.eventObject;   // something nearer, with its own click
                    addToStroke(hexUnder(e.ray, heights));
                }}
                onPointerUp={() => { measuringNow.current = false; endStroke(); }}
                onPointerCancel={() => { measuringNow.current = false; endStroke(); }}
                onClick={(e) => {
                    if (brush !== null || measuring) return;             // painting / measuring: handled by press and drag
                    // Which hex was clicked: one answer per click, from where the mouse's line meets the board.
                    // (Before, every tile listened for itself, and a click could reach dozens of them at once.)
                    const hex = hexUnder(e.ray, heights);
                    if (onBoard(hex, board)) onHexClick(hex, e);
                }}>
                <planeGeometry args={[rimOuter(radius) * 2 + 10, rimOuter(radius) * 2 + 10]} />
                <meshBasicMaterial transparent opacity={0} depthWrite={false} />
            </mesh>
            <HoverGlow hex={hover} heights={heights} />
            {walk && <PathPreview path={walk.path} reach={walk.reach} heights={heights} />}
            {walk && <WalkLabel end={walk.path[walk.path.length - 1]} ft={walk.ft} overFt={walk.overFt} heights={heights} labels={labels} />}
            {/* painting: the brush under the mouse, and the stroke so far */}
            {brush !== null && <HexPatches hexes={footprint} color={look.brush} opacity={look.brushOpacity} heights={heights} y={0.113} />}
            {strokeHexes.length > 0 && <HexPatches hexes={strokeHexes} color={look.stroke} opacity={look.strokeOpacity} heights={heights} y={0.114} />}
            {measure && <MeasureLine from={measure.from} to={measure.to} heights={heights} labels={labels} />}
            <AreaPreview area={preview && hover ? { kind: preview.kind, at: hover, sizeFt: preview.sizeFt } : null}
                from={preview?.from ? { q: preview.from.q, r: preview.from.r } : null} heights={heights} />
        </>
    );
}

// How far the walk to the hex under the mouse is, by the end of its footprints (turn economy E3): "25 ft", or
// "50 ft · 5 ft too far" in red past the movement left. The same kind of label as the Measure tool's.
function WalkLabel({ end, ft, overFt, heights, labels }: { end: Hex; ft: number; overFt: number; heights: Record<string, number>; labels: RefObject<HTMLDivElement | null> }) {
    const [x, , z] = hexToWorld(end, 1);
    return (
        <Html position={[x, 0.6 + liftOf(heights, end), z]} center pointerEvents="none" portal={labels as RefObject<HTMLElement>}>
            <span className={overFt > 0 ? `${styles.walk} ${styles.tooFar}` : styles.walk}>
                {ft} ft{overFt > 0 ? ` · ${overFt} ft too far` : ''}
            </span>
        </Html>
    );
}
