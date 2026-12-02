import { useState } from 'react'
import { SHAPE_FEATURE_KINDS, BOARD_MODELS, BUILDINGS, TURNS } from '@tenebris/rules/board'
import { FEATURE_LOOK } from '../../board/models/BoardFeatures.tsx'
import { TUNE } from '../../board/Tune.tsx'
import { type Tool } from '../../../../features/table/hooks/tableTypes.ts'
import { type PanelProps } from '../../../../features/table/hooks/toolbarTypes.ts'
import { ToggleButton } from '../parts/ToggleButton.tsx'
import { ButtonRow } from '../parts/ButtonRow.tsx'
import { Section } from '../parts/Section.tsx'
import { Field } from '../parts/Field.tsx'
import { BrushRow, titled } from '../parts/ToolParts.tsx'
import styles from '../../../../styles/components/table/toolbar/Toolbar.module.css'

// the colour a new Light starts with: 'Object lights' -> newLightColor in Tune.tsx (as written in the file; this panel
// sits outside the board, so it doesn't follow the ?tune sliders)
const NEW_LIGHT_COLOR = TUNE['Object lights'].newLightColor;

function LibraryObjects({ tool, setTool }: { tool: Tool; setTool: (t: Tool) => void }) {
    const [query, setQuery] = useState('');
    const needle = query.trim().toLowerCase();
    const groups = new Map<string, typeof BOARD_MODELS[number][]>();
    for (const model of BOARD_MODELS) {
        if (needle && !`${model.name} ${model.category ?? ''}`.toLowerCase().includes(needle)) continue;
        const category = model.category ?? 'props';
        const list = groups.get(category) ?? [];
        list.push(model);
        groups.set(category, list);
    }
    const size = tool.type === 'feature' ? tool.size : 1;
    const color = tool.type === 'feature' ? tool.color : NEW_LIGHT_COLOR;
    return (
        <section className={styles.objectsPanel}>
            <h2 className={styles.panelTitle}>Objects</h2>
            <ButtonRow className={styles.searchInput}>
                <input className={styles.input} type="search" value={query} placeholder="Search objects"
                    aria-label="Search objects" onChange={(e) => setQuery(e.target.value)} />
            </ButtonRow>
            <section className={styles.objectList}>
                {[...groups.entries()].map(([category, models]) => (
                    <div className={styles.objectCategory} key={category}>
                        <h3 className={styles.sectionTitle}>{titled(category)}</h3>
                        <ButtonRow>
                            {models.map((model) => (
                                <ToggleButton className={styles.objectButton} key={model.id}
                                    pressed={tool.type === 'feature' && tool.kind === 'model' && tool.model === model.id}
                                    onClick={() => setTool({ type: 'feature', kind: 'model', model: model.id, size, color })}>
                                    {model.name}
                                </ToggleButton>
                            ))}
                        </ButtonRow>
                    </div>
                ))}
            </section>
        </section>
    );
}

export function ObjectsPanel({ tool, setTool, brush, setBrush }: PanelProps) {
    const featureSize = tool.type === 'feature' ? tool.size : 1;
    const featureColor = tool.type === 'feature' ? tool.color : NEW_LIGHT_COLOR;
    return (
        <Section className={styles.objectsSection} id="board-tab-panel-objects" labelledBy="board-tab-objects">
            {/* the Object tab (table toolbar TB3, TB4): object brushes only. Tokens are placed from the Character tab,
                and a placed object is edited from the card by the board (SelectedObjectCard). */}
                <section className={styles.objectsPanel}>
                    {tool.type === 'feature' && (
                        <BrushRow brush={brush} setBrush={setBrush} />
                    )}
                    <LibraryObjects tool={tool} setTool={setTool} />
                    <h3 className={styles.sectionTitle}>Features</h3>
                    <ButtonRow>
                        {SHAPE_FEATURE_KINDS.map((k) => (
                            <ToggleButton className={styles.objectButton} key={k} pressed={tool.type === 'feature' && tool.kind === k}
                                onClick={() => setTool({ type: 'feature', kind: k, size: featureSize, color: featureColor })}>{FEATURE_LOOK[k].label}</ToggleButton>
                        ))}
                        <ToggleButton className={styles.objectButton} pressed={tool.type === 'feature' && tool.kind === null}
                            onClick={() => setTool({ type: 'feature', kind: null, size: featureSize, color: featureColor })}>Remove</ToggleButton>
                        {tool.type === 'feature' && (
                            <Field label="Size">
                                <input className={styles.inputRange} type="range" min={0.5} max={2} step={0.1} value={tool.size}
                                    onChange={(e) => setTool({ ...tool, size: Number(e.target.value) })} />
                            </Field>
                        )}
                        {tool.type === 'feature' && tool.kind === 'light' && (
                            <Field label="Colour">
                                <input className={styles.inputColor} type="color" value={tool.color} onChange={(e) => setTool({ ...tool, color: e.target.value })} />
                            </Field>
                        )}
                    </ButtonRow>

                    {/* buildings: one object each (a house over several hexes), its middle on the clicked hex; Select moves and turns it */}
                    <h3 className={styles.sectionTitle}>Buildings</h3>
                    <ButtonRow>
                        {BUILDINGS.map((b) => (
                            <ToggleButton className={styles.objectButton} key={b.id} pressed={tool.type === 'building' && tool.id === b.id}
                                onClick={() => setTool({ type: 'building', id: b.id, turn: tool.type === 'building' ? tool.turn : 0 })}>{b.name}</ToggleButton>
                        ))}
                    </ButtonRow>
                    {tool.type === 'building' && (
                        <ButtonRow>
                            <ToggleButton className={styles.objectButton} pressed={false} onClick={() => setTool({ ...tool, turn: (tool.turn + TURNS - 1) % TURNS })}>Turn left</ToggleButton>
                            <ToggleButton className={styles.objectButton} pressed={false} onClick={() => setTool({ ...tool, turn: (tool.turn + 1) % TURNS })}>Turn right</ToggleButton>
                            <span>Facing {tool.turn + 1} of {TURNS}: click a hex for its middle</span>
                        </ButtonRow>
                    )}
                </section>
        </Section>
    );
}
