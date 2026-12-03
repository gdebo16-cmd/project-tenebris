// The skull's card above the dock (board actions BA5, spec: docs/specs/board-actions.md): the DM picks an affliction
// and who caused it (their DC is what it rolls against; Charmed and Panicked follow them), then clicks the creature
// on the board (useTableController's clickToken sends it).
import { CONDITIONS, CONDITION_WORDS } from '@tenebris/rules/afflictions'
import { type Tool } from '../../../features/table/hooks/tableTypes.ts'
import { type Token } from '../../../features/table/hooks/tableQueries.ts'
import controls from '../../../styles/components/table/toolbar/TableControls.module.css'

export function AfflictOptions({ tool, setTool, tokens }: { tool: Extract<Tool, { type: 'afflict' }>; setTool: (t: Tool) => void; tokens: Token[] }) {
    return (
        <div className={controls.row}>
            <label className={controls.field}>Affliction{' '}
                <select className={controls.select} value={tool.condition} onChange={(e) => setTool({ ...tool, condition: e.target.value })}>
                    {CONDITIONS.map((c) => <option className={controls.option} key={c} value={c}>{CONDITION_WORDS[c]}</option>)}
                </select>
            </label>
            <label className={controls.field}>Caused by{' '}
                <select className={controls.select} value={tool.by ?? ''} onChange={(e) => setTool({ ...tool, by: e.target.value ? Number(e.target.value) : null })}>
                    <option className={controls.option} value="">Nobody (DC 10)</option>
                    {tokens.map((t) => <option className={controls.option} key={t.id} value={t.id}>{t.name}</option>)}
                </select>
            </label>
        </div>
    );
}
