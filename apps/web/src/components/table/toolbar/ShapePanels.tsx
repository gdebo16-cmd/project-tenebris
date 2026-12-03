import { type Tool, SIZE_WORD, SIZES_FT } from '../../../features/table/hooks/tableTypes.ts'
import { type ReactNode } from 'react'
import { AREA_KINDS, type AreaKind } from '@tenebris/rules/sight'
import { Segmented } from '../hud/Segmented.tsx'
import { titled } from './parts/ToolParts.tsx'
import { Fog } from '../board/overlays/BoardActs.tsx'
import { type Overlay } from '../../../features/table/hooks/tableQueries.ts'
import controls from '../../../styles/components/table/toolbar/TableControls.module.css'

// The Measure tool's card: a distance, or an area shape and its size, how long it stays, and its name.
// children: the shapes already on the board (ShapeList), shown while a shape is picked.
type ShapeTool = Extract<Tool, { type: 'shape' }>;
const MEASURE_MODES = [{ id: 'distance', label: 'Distance' }, ...AREA_KINDS.map((k) => ({ id: k, label: titled(k) }))] as const;

export function MeasureOptions({ tool, setTool, children }: { tool: Extract<Tool, { type: 'measure' | 'shape' }>; setTool: (t: Tool) => void; children?: ReactNode }) {
    const pick = (id: string) => {
        if (id === 'distance') return setTool({ type: 'measure' });
        const kind = id as AreaKind;
        setTool(tool.type === 'shape' ? { ...tool, kind } : { type: 'shape', kind, sizeFt: 10, turns: 0, name: '' });
    };
    return (
        <>
            <Segmented label="What to measure" options={MEASURE_MODES} value={tool.type === 'measure' ? 'distance' : tool.kind} onChange={pick} />
            {tool.type === 'shape' && <ShapeFields tool={tool} setTool={setTool} />}
            {tool.type === 'shape' && children}
        </>
    );
}

function ShapeFields({ tool, setTool }: { tool: ShapeTool; setTool: (t: Tool) => void }) {
    return (
        <div className={controls.row}>
            <label className={controls.field}>{SIZE_WORD[tool.kind]}{' '}
                <select className={controls.select} value={tool.sizeFt} onChange={(e) => setTool({ ...tool, sizeFt: Number(e.target.value) })}>
                    {SIZES_FT.map((f) => <option className={controls.option} key={f} value={f}>{f} ft</option>)}
                </select>
            </label>
            <label className={controls.field}>Rounds{' '}
                <input className={`${controls.input} ${controls.number}`} type="number" min={0} max={100} value={tool.turns} title="0 = stays until removed"
                    onChange={(e) => setTool({ ...tool, turns: Math.max(0, Math.min(100, Number(e.target.value) || 0)) })} />
            </label>
            <input className={controls.input} type="text" maxLength={40} placeholder="Name (e.g. Fog Cloud)" aria-label="Shape name"
                value={tool.name} onChange={(e) => setTool({ ...tool, name: e.target.value })} />
        </div>
    );
}

// The shapes on the board, with Remove for your own (the DM can remove any)
export function ShapeList({ overlays, userId, isDm, onRemove }: { overlays: Overlay[]; userId: number; isDm: boolean; onRemove: (id: number) => void }) {
    if (overlays.length === 0) return null;
    return (
        <div className={controls.row}>
            {overlays.map((o) => (
                <span key={o.id} className={controls.field}>
                    {o.name}{o.turnsLeft != null ? ` (${o.turnsLeft})` : ''}
                    {(isDm || o.ownerId === userId) && (
                        <button type="button" className={controls.tool} onClick={() => onRemove(o.id)} aria-label={`Remove ${o.name}`}>×</button>
                    )}
                </span>
            ))}
        </div>
    );
}
