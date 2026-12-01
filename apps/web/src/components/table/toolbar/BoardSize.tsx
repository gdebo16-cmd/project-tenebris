// The Map Editor's board picker: the board's shape (hexagon, rectangle or square) and its size, saved on the board
// itself (board shapes B4, spec: docs/specs/board-shapes.md).
// The DM sets it up here and presses Apply: nothing is sent while they are still choosing. If the new board is
// smaller anywhere, Apply first says how many hexes of work would be removed and asks.
import { useState, useEffect } from 'react'
import {
    BOARD_SIZES, MIN_BOARD_SIDE, MAX_BOARD_SIDE, boardOf, radiusOf, isRectSize, squareCols, hexesOutside,
    type BoardOutline, type BoardShape, type SceneLook,
} from '@tenebris/rules/board'
import { ActionButton } from './parts/ActionButton.tsx'
import styles from '../../../styles/components/table/toolbar/BoardSize.module.css'

const SHAPE_NAMES: Record<BoardShape, string> = { hex: 'Hexagon', rect: 'Rectangle', square: 'Square' };
const COLUMN_FT = 5 * Math.sqrt(3) / 2;     // columns of hexes are about 4.33 ft apart; hexes in a column are 5 ft apart
const feet = (n: number) => `${Math.round(n / 5) * 5} ft`;

// What the board holds, for counting what a smaller board would remove
type Painted = { terrain?: Record<string, unknown>; surfaces?: Record<string, unknown>; features?: Record<string, unknown>; look?: SceneLook | null };

export function BoardSize({ scene, onChange, error }: { scene: Painted; onChange: (change: Partial<SceneLook>) => void; error?: string }) {
    const saved = boardOf(scene.look);
    const savedKey = JSON.stringify(saved);
    // what the DM is choosing; it starts as the saved board and goes back to it whenever the saved board changes
    const [shape, setShape] = useState<BoardShape>(saved.shape);
    const [radius, setRadius] = useState(radiusOf(scene.look));
    const [cols, setCols] = useState(saved.shape === 'rect' ? saved.cols : 24);
    const [rows, setRows] = useState(saved.shape === 'hex' ? 16 : saved.rows);
    useEffect(() => {
        setShape(saved.shape);
        setRadius(radiusOf(scene.look));
        if (saved.shape === 'rect') setCols(saved.cols);
        if (saved.shape !== 'hex') setRows(saved.rows);
    }, [savedKey]);

    // the board those choices make, or null when the size isn't allowed
    const sizeOk = shape === 'hex' || isRectSize(shape === 'square' ? squareCols(rows) : cols, rows);
    const wanted: BoardOutline | null = !sizeOk ? null
        : shape === 'hex' ? { shape, radius }
        : { shape, cols: shape === 'square' ? squareCols(rows) : cols, rows };
    const changed = wanted !== null && JSON.stringify(wanted) !== savedKey;

    function apply() {
        if (!wanted || !changed) return;
        const lost = hexesOutside([scene.terrain, scene.surfaces, scene.features, scene.look?.heights, scene.look?.cliffs, scene.look?.roofs, scene.look?.wallTypes], wanted);
        if (lost > 0 && !window.confirm(`The new board doesn't cover all of this one: whatever is painted or placed on ${lost} ${lost === 1 ? 'hex' : 'hexes'} outside it will be removed. This can't be undone. Change the board?`)) return;
        onChange(wanted.shape === 'hex' ? { shape: 'hex', radius: wanted.radius }
            : wanted.shape === 'square' ? { shape: 'square', rows: wanted.rows }
            : { shape: 'rect', cols: wanted.cols, rows: wanted.rows });
    }

    const side = (label: string, value: number, set: (n: number) => void) => (
        <label className={styles.side}>
            {label}
            <input className={styles.number} type="number" min={MIN_BOARD_SIDE} max={MAX_BOARD_SIDE} step={1} value={value}
                onChange={(e) => set(Math.round(Number(e.target.value)))} />
        </label>
    );

    return (
        <div className={styles.picker}>
            <label htmlFor="board-shape-select">Board shape</label>
            <select id="board-shape-select" className={styles.select} value={shape} onChange={(e) => setShape(e.target.value as BoardShape)}>
                {(Object.keys(SHAPE_NAMES) as BoardShape[]).map((s) => <option key={s} value={s}>{SHAPE_NAMES[s]}</option>)}
            </select>

            {shape === 'hex' && (
                <>
                    <label htmlFor="board-radius-select">Board size</label>
                    <select id="board-radius-select" className={styles.select} value={radius} onChange={(e) => setRadius(Number(e.target.value))}>
                        {BOARD_SIZES.map((r) => <option key={r} value={r}>Radius {r}</option>)}
                    </select>
                </>
            )}
            {shape === 'rect' && (
                <div className={styles.sides}>
                    {side('Columns', cols, setCols)}
                    {side('Rows', rows, setRows)}
                </div>
            )}
            {shape === 'square' && <div className={styles.sides}>{side('Rows', rows, setRows)}</div>}

            {shape !== 'hex' && (
                <span className={styles.hint}>
                    {sizeOk
                        ? `About ${feet((shape === 'square' ? squareCols(rows) : cols) * COLUMN_FT)} wide and ${feet(rows * 5)} deep`
                            + (shape === 'square' ? ` (${squareCols(rows)} columns)` : '')
                        : `Each side is ${MIN_BOARD_SIDE} to ${MAX_BOARD_SIDE} hexes, and the board can't be bigger than the biggest hexagon.`}
                </span>
            )}

            {changed && <ActionButton onClick={apply}>Apply</ActionButton>}
            {error && <span className={styles.error} role="alert">{error}</span>}
        </div>
    );
}
