// The Add panel (DM): everything you put on the board, then click a hex to place it.
//   Objects   : one search over the model library and the simple objects (trees, lights, crates …); Map Editor only
//   Buildings : a house over several hexes, its middle on the clicked hex, and which way it faces; Map Editor only
//   Tokens    : the party, the campaign's monsters, and summons or pets (a creature from the monster list with an
//               owner and, if you like, its own name). Picking one is enough: the next click places it.
//               In the Map Editor a monster goes in a named group ("Ambush") and waits there, off the players' and
//               the TV's boards, until the DM reveals the group in the session (step 21, TV2).
// Taking something off the board is the Delete tool; changing a placed object is Select (its card by the board).
import { useState } from 'react'
import { SHAPE_FEATURE_KINDS, BOARD_MODELS, BUILDINGS, TURNS, NEW_GROUP, MAX_GROUP_NAME } from '@tenebris/rules/board'
import { FEATURE_LOOK } from '../../board/models/BoardFeatures.tsx'
import { TUNE } from '../../board/Tune.tsx'
import { type PanelProps } from '../../../../features/table/hooks/toolbarTypes.ts'
import { useMonsterCatalog } from '../../../../queries.ts'
import { MonsterPicker } from '../../../dm/MonsterPicker.tsx'
import { ToggleButton } from '../parts/ToggleButton.tsx'
import { ButtonRow } from '../parts/ButtonRow.tsx'
import { Field } from '../parts/Field.tsx'
import { BrushRow, titled } from '../parts/ToolParts.tsx'
import { Segmented } from '../../hud/Segmented.tsx'
import styles from '../../../../styles/components/table/toolbar/Toolbar.module.css'
import controls from '../../../../styles/components/table/toolbar/TableControls.module.css'

// the colour a new Light starts with: 'Object lights' -> newLightColor in Tune.tsx (as written in the file; this panel
// sits outside the board, so it doesn't follow the ?tune sliders)
const NEW_LIGHT_COLOR = TUNE['Object lights'].newLightColor;

type Mode = 'objects' | 'buildings' | 'tokens';
const MODES = [{ id: 'objects', label: 'Objects' }, { id: 'buildings', label: 'Buildings' }, { id: 'tokens', label: 'Tokens' }] as const;

export function AddPanel(props: PanelProps) {
    const { editing, tool } = props;
    const [mode, setMode] = useState<Mode>(() => !editing || tool.type === 'place' ? 'tokens' : tool.type === 'building' ? 'buildings' : 'objects');
    return (
        <div className={styles.section}>
            {/* a play session only adds tokens: no modes to pick from */}
            {editing && <Segmented label="What to add" options={MODES} value={mode} onChange={setMode} wide />}
            {editing && mode === 'objects' && <Objects {...props} />}
            {editing && mode === 'buildings' && <Buildings {...props} />}
            {(!editing || mode === 'tokens') && <Tokens {...props} />}
        </div>
    );
}

// ---- Objects: the library and the simple objects, under one search ----
function Objects({ tool, setTool, brush, setBrush }: PanelProps) {
    const [query, setQuery] = useState('');
    const needle = query.trim().toLowerCase();
    const matches = (words: string) => !needle || words.toLowerCase().includes(needle);
    const size = tool.type === 'feature' ? tool.size : 1;
    const color = tool.type === 'feature' ? tool.color : NEW_LIGHT_COLOR;
    // the library's models, by category, then the simple objects as one more category
    const groups = new Map<string, { id: string; name: string; on: boolean; pick: () => void }[]>();
    for (const model of BOARD_MODELS) {
        const category = model.category ?? 'props';
        if (!matches(`${model.name} ${category}`)) continue;
        groups.set(category, [...(groups.get(category) ?? []), {
            id: model.id, name: model.name,
            on: tool.type === 'feature' && tool.kind === 'model' && tool.model === model.id,
            pick: () => setTool({ type: 'feature', kind: 'model', model: model.id, size, color }),
        }]);
    }
    const simple = SHAPE_FEATURE_KINDS.filter((k) => matches(`${FEATURE_LOOK[k].label} simple`)).map((k) => ({
        id: k, name: FEATURE_LOOK[k].label,
        on: tool.type === 'feature' && tool.kind === k,
        pick: () => setTool({ type: 'feature', kind: k, size, color }),
    }));
    if (simple.length) groups.set('simple', simple);
    return (
        <>
            <input className={styles.input} type="search" value={query} placeholder="Search objects" aria-label="Search objects" onChange={(e) => setQuery(e.target.value)} />
            {/* what the picked object needs: how many hexes a click fills, its size, a light's colour */}
            {tool.type === 'feature' && tool.kind && (
                <div className={styles.picked}>
                    <BrushRow brush={brush} setBrush={setBrush} />
                    <Field label="Size">
                        <input className={styles.inputRange} type="range" min={0.5} max={2} step={0.1} value={tool.size}
                            onChange={(e) => setTool({ ...tool, size: Number(e.target.value) })} />
                    </Field>
                    {tool.kind === 'light' && (
                        <Field label="Colour">
                            <input className={styles.inputColor} type="color" value={tool.color} onChange={(e) => setTool({ ...tool, color: e.target.value })} />
                        </Field>
                    )}
                </div>
            )}
            <div className={styles.objectList}>
                {[...groups.entries()].map(([category, items]) => (
                    <div className={styles.objectCategory} key={category}>
                        <h3 className={styles.sectionTitle}>{titled(category)}</h3>
                        <ButtonRow>
                            {items.map((item) => (
                                <ToggleButton className={styles.objectButton} key={item.id} pressed={item.on} onClick={item.pick}>{item.name}</ToggleButton>
                            ))}
                        </ButtonRow>
                    </div>
                ))}
                {groups.size === 0 && <p className={styles.hint}>Nothing matches "{query}".</p>}
            </div>
        </>
    );
}

// ---- Buildings: one object each, its middle on the clicked hex ----
function Buildings({ tool, setTool }: PanelProps) {
    const turn = tool.type === 'building' ? tool.turn : 0;
    return (
        <>
            <ButtonRow className={styles.objectGrid}>
                {BUILDINGS.map((b) => (
                    <ToggleButton className={styles.objectButton} key={b.id} pressed={tool.type === 'building' && tool.id === b.id}
                        onClick={() => setTool({ type: 'building', id: b.id, turn })}>{b.name}</ToggleButton>
                ))}
            </ButtonRow>
            {tool.type === 'building' && (
                <ButtonRow>
                    <ToggleButton pressed={false} onClick={() => setTool({ ...tool, turn: (tool.turn + TURNS - 1) % TURNS })}>⟲ Turn</ToggleButton>
                    <ToggleButton pressed={false} onClick={() => setTool({ ...tool, turn: (tool.turn + 1) % TURNS })}>Turn ⟳</ToggleButton>
                    <span className={styles.hint}>Facing {tool.turn + 1} of {TURNS}</span>
                </ButtonRow>
            )}
        </>
    );
}

// ---- Tokens: pick who, then click a hex ----
function Tokens({ data, editing, setTool, placing, setPlacing, summonName, setSummonName, summonOwner, setSummonOwner, summonKind, setSummonKind, placeGroup, setPlaceGroup }: PanelProps) {
    const catalog = useMonsterCatalog(placing === 'summon');
    // the board's waiting groups so far, to pick from (or type a new one)
    const groups = [...new Set((data?.tokens ?? []).map((t) => t.waiting).filter((g): g is string => !!g))];
    const choose = (value: string) => { setPlacing(value); if (value) setTool({ type: 'place' }); };
    return (
        <>
            <select className={styles.select} value={placing} aria-label="What to place" onChange={(e) => choose(e.target.value)}>
                <option className={controls.option} value="">Choose a token…</option>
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
                    <MonsterPicker monsters={catalog.data} value={summonKind} onChange={setSummonKind} placeholder="What is it?…"
                        label="What the summon is" selectClassName={styles.select} optionClassName={controls.option} />
                    <input className={styles.input} type="text" maxLength={60} placeholder="Name (optional)" aria-label="Summon's name"
                        value={summonName} onChange={(e) => setSummonName(e.target.value)} />
                    <select className={styles.select} value={summonOwner} aria-label="Summon's owner" onChange={(e) => setSummonOwner(e.target.value)}>
                        <option className={controls.option} value="">Owner: the DM</option>
                        {data?.placeable?.party.map((p) => <option className={controls.option} key={p.ownerId} value={p.ownerId}>Owner: {p.username}</option>)}
                    </select>
                </>
            )}
            {editing && placing.startsWith('monster:') && (
                <>
                    <input className={styles.input} type="text" list="waiting-groups" maxLength={MAX_GROUP_NAME} placeholder={`Group (${NEW_GROUP})`}
                        aria-label="Group it waits in" value={placeGroup} onChange={(e) => setPlaceGroup(e.target.value)} />
                    <datalist id="waiting-groups">{groups.map((g) => <option key={g} value={g} />)}</datalist>
                    <p className={styles.hint}>It waits off the players' board until you Reveal its group in the session.</p>
                </>
            )}
            <p className={styles.hint}>Then click a hex to place it. To take a token off, use Delete.</p>
        </>
    );
}
