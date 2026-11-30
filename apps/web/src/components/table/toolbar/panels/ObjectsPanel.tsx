import { useState, useEffect } from 'react'
import { SHAPE_FEATURE_KINDS, BOARD_MODELS, modelById, type Feature } from '@tenebris/rules/board'
import { FEATURE_LOOK } from '../../board/models/BoardFeatures.tsx'
import { type Tool } from '../../../../features/table/hooks/tableTypes.ts'
import { type PanelProps } from '../../../../features/table/hooks/toolbarTypes.ts'
import { ToolButton } from '../parts/ToolButton.tsx'
import { ToggleButton } from '../parts/ToggleButton.tsx'
import { ButtonRow } from '../parts/ButtonRow.tsx'
import { Section } from '../parts/Section.tsx'
import { Field } from '../parts/Field.tsx'
import { ActionButton } from '../parts/ActionButton.tsx'
import { BrushRow, titled } from '../parts/ToolParts.tsx'
import styles from '../../../../styles/components/table/toolbar/Toolbar.module.css'
import controls from '../../../../styles/components/table/toolbar/TableControls.module.css'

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
    const color = tool.type === 'feature' ? tool.color : '#ffd08a';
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

// What a placed object is called: a model's own name, or the simple shape's label
function objectName(feature: Feature): string {
    if (feature.kind === 'model') return modelById(feature.model ?? '')?.name ?? 'Object';
    return FEATURE_LOOK[feature.kind]?.label ?? 'Object';
}

// The size slider for the selected object. It keeps its own number while it is dragged and sends ONE change when
// the DM lets go (a change on every little movement would be dozens of saves).
function ObjectSize({ size, onSize }: { size: number; onSize: (size: number) => void }) {
    const [draft, setDraft] = useState(size);
    useEffect(() => setDraft(size), [size]);            // the saved size changed (this object, or another one picked)
    const send = () => { if (draft !== size) onSize(draft); };
    return (
        <Field label={`Size ${draft.toFixed(1)}`}>
            <input className={styles.inputRange} type="range" min={0.5} max={2} step={0.1} value={draft} aria-label="Object size"
                onChange={(e) => setDraft(Number(e.target.value))} onPointerUp={send} onKeyUp={send} onBlur={send} />
        </Field>
    );
}

export function ObjectsPanel({ editing, data, tool, setTool, brush, setBrush, placing, setPlacing, summonName, setSummonName, summonOwner, setSummonOwner, selectedToken, selectedObject, onTurnObject, onSizeObject, objectMode, setObjectMode, onDeleteObject, onRemove, message }: PanelProps) {
    const featureSize = tool.type === 'feature' ? tool.size : 1;
    const featureColor = tool.type === 'feature' ? tool.color : '#ffd08a';
    return (
        <Section className={styles.objectsSection} id="board-tab-panel-objects" labelledBy="board-tab-objects">
            {editing && (
                <section className={styles.objectsPanel}>
                    {/* object editor (O3): pick an object that is already on the board */}
                    <h3 className={styles.sectionTitle}>Edit</h3>
                    <ButtonRow>
                        <ToolButton className={styles.objectButton} label="Select" t={{ type: 'select' }} tool={tool} setTool={setTool} />
                    </ButtonRow>
                    {tool.type === 'select' && (
                        <p className={styles.hint} role="status" aria-label="Selected object">
                            {selectedObject
                                ? <><strong>{objectName(selectedObject.feature)}</strong> · hex {selectedObject.key}</>
                                : 'Click an object on the board to select it.'}
                        </p>
                    )}
                    {/* O4: turn in 60 degree steps (Q / E on the keyboard) and size. A light's size is how far it reaches. */}
                    {tool.type === 'select' && selectedObject && (
                        <ButtonRow>
                            <ActionButton onClick={() => onTurnObject(-1)}>⟲ Turn left (Q)</ActionButton>
                            <ActionButton onClick={() => onTurnObject(1)}>Turn right (E) ⟳</ActionButton>
                            <ObjectSize key={selectedObject.key} size={selectedObject.feature.size ?? 1} onSize={onSizeObject} />
                        </ButtonRow>
                    )}
                    {/* O5: Move and Duplicate wait for a click on the board; Delete acts at once */}
                    {tool.type === 'select' && selectedObject && (
                        <>
                            <ButtonRow>
                                <ToggleButton className={styles.objectButton} pressed={objectMode === 'move'}
                                    onClick={() => setObjectMode(objectMode === 'move' ? null : 'move')}>Move (M)</ToggleButton>
                                <ToggleButton className={styles.objectButton} pressed={objectMode === 'copy'}
                                    onClick={() => setObjectMode(objectMode === 'copy' ? null : 'copy')}>Duplicate (D)</ToggleButton>
                                <ActionButton danger onClick={onDeleteObject}>Delete (Del)</ActionButton>
                            </ButtonRow>
                            {objectMode && (
                                <p className={styles.hint} role="status">
                                    {objectMode === 'move' ? 'Click the hex to move it to.' : 'Click the hex for the copy.'} Esc cancels.
                                </p>
                            )}
                        </>
                    )}
                    {/* why a change was refused, right under the buttons: the status line at the bottom of the toolbar
                        is below this long panel and off the screen (it is the one that speaks the message aloud) */}
                    {tool.type === 'select' && message && <p className={`${styles.hint} ${styles.error}`}>{message}</p>}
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

                </section>
            )}
            <h3 className={styles.sectionTitle}>Place</h3>
            <ButtonRow>
                <ToolButton className={styles.objectButton} label="Place" t={{ type: 'place' }} tool={tool} setTool={setTool} />
                {tool.type === 'place' && (
                    <>
                        <select className={styles.select} value={placing} aria-label="What to place" onChange={(e) => setPlacing(e.target.value)}>
                            <option className={controls.option} value="">Choose…</option>
                            <optgroup label="Party">
                                {data?.placeable?.party.map((p) => <option className={controls.option} key={p.characterId} value={`character:${p.characterId}`}>{p.name} ({p.username})</option>)}
                            </optgroup>
                            <optgroup label="Monsters">
                                {data?.placeable?.monsters.map((m) => <option className={controls.option} key={m.id} value={`monster:${m.id}`}>{m.name}</option>)}
                            </optgroup>
                            <option className={controls.option} value="summon">A summon or pet…</option>
                        </select>
                        {placing === 'summon' && (
                            <>
                                <input className={controls.input} type="text" maxLength={60} placeholder="Summon's name" aria-label="Summon's name"
                                    value={summonName} onChange={(e) => setSummonName(e.target.value)} />
                                <select className={controls.select} value={summonOwner} aria-label="Summon's owner" onChange={(e) => setSummonOwner(e.target.value)}>
                                    <option className={controls.option} value="">Owner: the DM</option>
                                    {data?.placeable?.party.map((p) => <option className={controls.option} key={p.ownerId} value={p.ownerId}>Owner: {p.username}</option>)}
                                </select>
                            </>
                        )}
                    </>
                )}
            </ButtonRow>
            {selectedToken && (
                <ButtonRow>
                    <ActionButton onClick={onRemove}>Remove {selectedToken.name}</ActionButton>
                </ButtonRow>
            )}
        </Section>
    );
}
