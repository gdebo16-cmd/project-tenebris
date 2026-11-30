// The Settings tab (table toolbar TB6, spec: docs/specs/table-toolbar.md): everything about how the board looks
// and feels, in headed groups. The panel is wider than the tool tabs (Toolbar.tsx widens it), so the groups sit in
// two columns and the choices are short chips, not one long list.
//   Mood and weather : mood, weather, the room and candles
//   Board            : style (Tiles / Natural), grid, the board's shape and size, Clear Map (Map Editor)
//   Map picture      : a picture under the hexes (Map Editor)
//   Fog              : hide what the party can't see, and cover the map again (Play Session)
import { useState, type ReactNode } from 'react'
import { SCENE_MOODS, SCENE_WEATHERS, BOARD_STYLES, styleOf, GRID_MODES, gridOf } from '@tenebris/rules/board'
import { type PanelProps } from '../../../../features/table/hooks/toolbarTypes.ts'
import { ToggleButton } from '../parts/ToggleButton.tsx'
import { ActionButton } from '../parts/ActionButton.tsx'
import { Section } from '../parts/Section.tsx'
import { titled } from '../parts/ToolParts.tsx'
import toolbar from '../../../../styles/components/table/toolbar/Toolbar.module.css'
import styles from '../../../../styles/components/table/toolbar/SettingsPanel.module.css'

// One headed group of settings
function Group({ title, children }: { title: string; children: ReactNode }) {
    return (
        <section className={styles.group} aria-label={title}>
            <h3 className={styles.groupTitle}>{title}</h3>
            {children}
        </section>
    );
}

// One setting inside a group: a small label, then its choices side by side
function Choice({ label, children }: { label: string; children: ReactNode }) {
    return (
        <div className={styles.choice} role="group" aria-label={label}>
            <span className={styles.choiceLabel}>{label}</span>
            <div className={styles.chips}>{children}</div>
        </div>
    );
}

export function SettingsPanel({ editing, look, onLook, onResetFog, onClearMap, boardSize }: PanelProps) {
    const [url, setUrl] = useState(look.map?.url ?? '');
    const [size, setSize] = useState(look.map?.size ?? 30);
    return (
        <Section className={styles.panel} id="board-tab-panel-settings" labelledBy="board-tab-settings">
            <h2 className={toolbar.panelTitle}>Settings</h2>
            <div className={styles.groups}>
                <Group title="Mood and weather">
                    <Choice label="Mood">
                        {SCENE_MOODS.map((m) => (
                            <ToggleButton className={styles.chip} pressed={(look.mood ?? 'day') === m} onClick={() => onLook({ mood: m })} key={m}>{titled(m)}</ToggleButton>
                        ))}
                    </Choice>
                    <Choice label="Weather">
                        {SCENE_WEATHERS.map((w) => (
                            <ToggleButton className={styles.chip} pressed={(look.weather ?? 'clear') === w} onClick={() => onLook({ weather: w })} key={w}>{titled(w)}</ToggleButton>
                        ))}
                    </Choice>
                    <Choice label="Room">
                        <ToggleButton className={styles.chip} pressed={look.room ?? false} onClick={() => onLook({ room: !look.room })}>Room and candles</ToggleButton>
                    </Choice>
                </Group>

                <Group title="Board">
                    <Choice label="Style">
                        {BOARD_STYLES.map((s) => (
                            <ToggleButton className={styles.chip} pressed={styleOf(look) === s} onClick={() => onLook({ style: s })} key={s}>{titled(s)}</ToggleButton>
                        ))}
                    </Choice>
                    <Choice label="Grid">
                        {GRID_MODES.map((g) => (
                            <ToggleButton className={styles.chip} pressed={gridOf(look) === g} onClick={() => onLook({ grid: g })} key={g}>{titled(g)}</ToggleButton>
                        ))}
                    </Choice>
                    {boardSize}
                    {editing && (
                        <div className={styles.choice}>
                            <span className={styles.choiceLabel}>Start over</span>
                            <div className={styles.chips}><ActionButton danger onClick={onClearMap}>Clear Map</ActionButton></div>
                        </div>
                    )}
                </Group>

                {editing && (
                    <Group title="Map picture">
                        <form className={styles.mapForm} onSubmit={(e) => { e.preventDefault(); onLook({ map: { url: url.trim(), size } }); }}>
                            <input className={`${toolbar.input} ${toolbar.textInput}`} type="url" placeholder="Map picture link (https://…)" aria-label="Map picture link"
                                value={url} onChange={(e) => setUrl(e.target.value)} />
                            <label className={styles.slider}>
                                Width {size}
                                <input className={toolbar.inputRange} type="range" min={10} max={80} step={1} value={size} aria-label="Map picture width"
                                    onChange={(e) => setSize(Number(e.target.value))} />
                            </label>
                            <div className={styles.chips}>
                                <button type="submit" className={toolbar.send} disabled={!url.trim()} aria-label="Show map">→</button>
                                {look.map && <ActionButton onClick={() => { setUrl(''); onLook({ map: null }); }}>Remove map</ActionButton>}
                            </div>
                        </form>
                    </Group>
                )}

                {!editing && (
                    <Group title="Fog">
                        <Choice label="What the party can't see">
                            <ToggleButton className={styles.chip} pressed={look.fog ?? false} onClick={() => onLook({ fog: !look.fog })}>Fog</ToggleButton>
                            {look.fog && <ActionButton onClick={onResetFog}>Cover the map again</ActionButton>}
                        </Choice>
                    </Group>
                )}
            </div>
        </Section>
    );
}
