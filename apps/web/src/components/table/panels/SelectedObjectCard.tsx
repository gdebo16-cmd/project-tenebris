// The card for a selected object (table toolbar TB4, spec: docs/specs/table-toolbar.md; the object editor O3–O5).
// It sits over the bottom of the board and shows only while the Select tool has an object picked, so its controls
// are there whatever tab is open, or with the tools closed. The keys still work: Q / E turn, M move, D duplicate,
// Delete, Esc.
import { useState, useEffect } from 'react'
import { modelById, type Feature } from '@tenebris/rules/board'
import { FEATURE_LOOK } from '../board/models/BoardFeatures.tsx'
import { type SelectedObject, type ObjectMode } from '../../../features/table/hooks/useTableController.ts'
import styles from '../../../styles/components/table/panels/SelectedObjectCard.module.css'

// What a placed object is called: a model's own name, or the simple shape's label
function objectName(feature: Feature): string {
    if (feature.kind === 'model') return modelById(feature.model ?? '')?.name ?? 'Object';
    return FEATURE_LOOK[feature.kind]?.label ?? 'Object';
}

// The size slider. It keeps its own number while it is dragged and sends ONE change when the DM lets go
// (a change on every little movement would be dozens of saves).
function ObjectSize({ size, onSize }: { size: number; onSize: (size: number) => void }) {
    const [draft, setDraft] = useState(size);
    useEffect(() => setDraft(size), [size]);            // the saved size changed (this object, or another one picked)
    const send = () => { if (draft !== size) onSize(draft); };
    return (
        <label className={styles.size}>
            Size {draft.toFixed(1)}
            <input className={styles.slider} type="range" min={0.5} max={2} step={0.1} value={draft} aria-label="Object size"
                onChange={(e) => setDraft(Number(e.target.value))} onPointerUp={send} onKeyUp={send} onBlur={send} />
        </label>
    );
}

export function SelectedObjectCard({ object, onTurn, onSize, mode, setMode, onDelete, message }: {
    object: SelectedObject | null;
    onTurn: (steps: 1 | -1) => void;
    onSize: (size: number) => void;
    mode: ObjectMode;                              // Move or Duplicate is waiting for a click on the board
    setMode: (mode: ObjectMode) => void;
    onDelete: () => void;
    message: string;                               // why the last change was refused, if it was
}) {
    if (!object) return null;
    const press = (on: boolean) => (on ? `${styles.button} ${styles.on}` : styles.button);
    return (
        <section className={styles.card} aria-label="Selected object">
            <p className={styles.name} role="status"><strong>{objectName(object.feature)}</strong> · hex {object.key}</p>
            <div className={styles.row}>
                <button type="button" className={styles.button} onClick={() => onTurn(-1)} title="Turn left (Q)">⟲ Turn left</button>
                <button type="button" className={styles.button} onClick={() => onTurn(1)} title="Turn right (E)">Turn right ⟳</button>
                <ObjectSize key={object.key} size={object.feature.size ?? 1} onSize={onSize} />
                <button type="button" className={press(mode === 'move')} aria-pressed={mode === 'move'} title="Move (M)"
                    onClick={() => setMode(mode === 'move' ? null : 'move')}>Move</button>
                <button type="button" className={press(mode === 'copy')} aria-pressed={mode === 'copy'} title="Duplicate (D)"
                    onClick={() => setMode(mode === 'copy' ? null : 'copy')}>Duplicate</button>
                <button type="button" className={`${styles.button} ${styles.danger}`} onClick={onDelete} title="Delete (Del)">Delete</button>
            </div>
            {/* what the next click does, or why the last change was refused */}
            {mode && <p className={styles.hint}>{mode === 'move' ? 'Click the hex to move it to.' : 'Click the hex for the copy.'} Esc cancels.</p>}
            {message && <p className={styles.error} role="alert">{message}</p>}
        </section>
    );
}
