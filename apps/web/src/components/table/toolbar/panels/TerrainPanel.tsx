// The Terrain panel (Map Editor, DM): everything painted onto hexes, in four plain modes. Pick a mode, pick a brush,
// then click or drag on the board. One brush size serves them all.
//   Look     : what the ground looks like (grass, cobble …). Looks only.
//   Height   : raise the ground in 5 ft steps, and whether a raised edge slopes or drops sheer (a cliff)
//   Walls    : walls (block movement and sight; their style is looks only) and roofs over hexes
//   Movement : what the ground does to someone walking on it (difficult, climb, slippery, water)
// (Under the hood these are the older brushes: surface, height, cliff, paint with a terrain kind, roof. tableTypes.ts)
import { useState } from 'react'
import { MAX_HEIGHT, SURFACES, LIBRARY_PAINTS, WALL_TYPES, type TerrainKind } from '@tenebris/rules/board'
import { surfaceLook } from '../../board/ground/TableScenery.tsx'
import { type PanelProps } from '../../../../features/table/hooks/toolbarTypes.ts'
import { type Tool } from '../../../../features/table/hooks/tableTypes.ts'
import { ToggleButton } from '../parts/ToggleButton.tsx'
import { ButtonRow } from '../parts/ButtonRow.tsx'
import { BrushRow, titled } from '../parts/ToolParts.tsx'
import { Segmented } from '../../hud/Segmented.tsx'
import styles from '../../../../styles/components/table/toolbar/Toolbar.module.css'

type Mode = 'look' | 'height' | 'walls' | 'movement';
const MODES = [{ id: 'look', label: 'Look' }, { id: 'height', label: 'Height' }, { id: 'walls', label: 'Walls' }, { id: 'movement', label: 'Movement' }] as const;

// Which mode a brush belongs to (so the panel opens on the brush in hand)
function modeOf(tool: Tool): Mode {
    if (tool.type === 'height' || tool.type === 'cliff') return 'height';
    if (tool.type === 'roof' || (tool.type === 'paint' && tool.terrain === 'block')) return 'walls';
    if (tool.type === 'paint') return 'movement';
    return 'look';
}

// The movement rules, said plainly. null: plain ground (it also takes a wall off).
const MOVEMENT: { kind: TerrainKind | null; name: string; text: string }[] = [
    { kind: 'rough', name: 'Difficult', text: 'Costs 5 ft extra to enter: brush, rubble, mud' },
    { kind: 'steep', name: 'Climb', text: 'Costs 10 ft extra to enter: steep slopes, ledges' },
    { kind: 'slick', name: 'Slippery', text: 'Ice: a Balance roll, or slide a hex' },
    { kind: 'deep', name: 'Deep water', text: 'Half speed, unless the creature can swim' },
    { kind: null, name: 'Normal', text: 'Takes any rule (and any wall) off the hex' },
];

// One brush as a two-line row: its name, and what it does
function RuleButton({ name, text, dot, pressed, onClick }: { name: string; text: string; dot: string; pressed: boolean; onClick: () => void }) {
    return (
        <ToggleButton className={styles.rule} pressed={pressed} onClick={onClick}>
            <span className={styles.ruleDot} data-rule={dot} aria-hidden="true" />
            <span className={styles.ruleName}>{name}</span>
            <span className={styles.ruleText}>{text}</span>
        </ToggleButton>
    );
}

export function TerrainPanel({ tool, setTool, brush, setBrush }: PanelProps) {
    const [mode, setMode] = useState<Mode>(() => modeOf(tool));
    const is = (t: Tool) => JSON.stringify(t) === JSON.stringify(tool);    // is this brush the one in hand?
    return (
        <div className={styles.section}>
            <Segmented label="What to paint" options={MODES} value={mode} onChange={setMode} wide />
            <BrushRow brush={brush} setBrush={setBrush} />

            {mode === 'look' && (
                <>
                    <p className={styles.lead}>What the ground looks like. Looks only: walking is the same.</p>
                    <div className={styles.paintList}>
                        <h4 className={styles.surfaceTitle}>Basic</h4>
                        <ButtonRow className={styles.surfaceButtonRow}>
                            {SURFACES.map((s) => (
                                <ToggleButton className={styles.surfaceButton} key={s} pressed={is({ type: 'surface', surface: s })} onClick={() => setTool({ type: 'surface', surface: s })}>
                                    <span className={styles.swatch} data-surface={s} aria-hidden="true" />
                                    {surfaceLook(s).label}
                                </ToggleButton>
                            ))}
                            <ToggleButton className={styles.surfaceButton} pressed={is({ type: 'surface', surface: null })} onClick={() => setTool({ type: 'surface', surface: null })}>
                                <span className={`${styles.swatch} ${styles.swatchNone}`} aria-hidden="true" />
                                Default
                            </ToggleButton>
                        </ButtonRow>
                        {paintCategories().map(([category, paints]) => (
                            <div className={styles.paintCategory} key={category}>
                                <h4 className={styles.surfaceTitle}>{titled(category)}</h4>
                                <ButtonRow className={styles.surfaceButtonRow}>
                                    {paints.map((p) => (
                                        <ToggleButton className={styles.surfaceButton} key={p.id} pressed={is({ type: 'surface', surface: p.id })} onClick={() => setTool({ type: 'surface', surface: p.id })}>
                                            <span className={styles.swatchThumb} style={{ backgroundImage: 'url(' + p.thumb + ')' }} aria-hidden="true" />
                                            {p.name}
                                        </ToggleButton>
                                    ))}
                                </ButtonRow>
                            </div>
                        ))}
                    </div>
                </>
            )}

            {mode === 'height' && (
                <>
                    <p className={styles.lead}>Raise the ground, 5 ft a step. Stepping up two steps or more counts as a climb.</p>
                    <ButtonRow>
                        {Array.from({ length: MAX_HEIGHT + 1 }, (_, h) => (
                            <ToggleButton key={h} pressed={is({ type: 'height', height: h })} onClick={() => setTool({ type: 'height', height: h })}>{h === 0 ? 'Flat' : `${h * 5} ft`}</ToggleButton>
                        ))}
                    </ButtonRow>
                    <h3 className={styles.sectionTitle}>Edges</h3>
                    <RuleButton name="Slope" text="Raised ground slopes down to its neighbours" dot="slope"
                        pressed={is({ type: 'cliff', cliff: false })} onClick={() => setTool({ type: 'cliff', cliff: false })} />
                    <RuleButton name="Cliff" text="Raised ground drops straight down (looks only)" dot="cliff"
                        pressed={is({ type: 'cliff', cliff: true })} onClick={() => setTool({ type: 'cliff', cliff: true })} />
                </>
            )}

            {mode === 'walls' && (
                <>
                    <p className={styles.lead}>A wall stops movement and sight. Its style is looks only.</p>
                    <ButtonRow>
                        {WALL_TYPES.map((w) => (
                            <ToggleButton key={w} pressed={tool.type === 'paint' && tool.terrain === 'block' && (tool.wallType ?? 'stone') === w}
                                onClick={() => setTool({ type: 'paint', terrain: 'block', wallType: w })}>{titled(w)}</ToggleButton>
                        ))}
                        <ToggleButton pressed={is({ type: 'paint', terrain: null })} onClick={() => setTool({ type: 'paint', terrain: null })}>No wall</ToggleButton>
                    </ButtonRow>
                    <h3 className={styles.sectionTitle}>Roofs</h3>
                    <p className={styles.lead}>Covers the hexes; it fades while someone stands under it.</p>
                    <ButtonRow>
                        <ToggleButton pressed={is({ type: 'roof', roof: true })} onClick={() => setTool({ type: 'roof', roof: true })}>Add roof</ToggleButton>
                        <ToggleButton pressed={is({ type: 'roof', roof: false })} onClick={() => setTool({ type: 'roof', roof: false })}>Remove roof</ToggleButton>
                    </ButtonRow>
                </>
            )}

            {mode === 'movement' && (
                <>
                    <p className={styles.lead}>What the ground does to someone walking on it.</p>
                    {MOVEMENT.map((m) => (
                        <RuleButton key={m.kind ?? 'none'} name={m.name} text={m.text} dot={m.kind ?? 'none'}
                            pressed={is({ type: 'paint', terrain: m.kind })} onClick={() => setTool({ type: 'paint', terrain: m.kind })} />
                    ))}
                </>
            )}
        </div>
    );
}

// The library's paints, by category
function paintCategories() {
    const groups = new Map<string, typeof LIBRARY_PAINTS[number][]>();
    for (const paint of LIBRARY_PAINTS) {
        const list = groups.get(paint.category) ?? [];
        list.push(paint);
        groups.set(paint.category, list);
    }
    return [...groups.entries()];
}
