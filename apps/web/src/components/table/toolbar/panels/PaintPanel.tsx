// The Paint tab (table toolbar TB2, spec: docs/specs/table-toolbar.md): everything that paints hexes, in two sections.
//   Effects  : the rules of a hex (rough, deep, block, slick, steep), raised ground, and the Cliff and Roof marks
//   Surfaces : the look of a hex (grass, cobble, the library paints)
// One brush size serves both, shown at the top while a paint brush is the tool.
import { TERRAIN_KINDS, MAX_HEIGHT, SURFACES, LIBRARY_PAINTS, WALL_TYPES } from '@tenebris/rules/board'
import { surfaceLook } from '../../board/ground/TableScenery.tsx'
import { type PanelProps } from '../../../../features/table/hooks/toolbarTypes.ts'
import { ToolButton } from '../parts/ToolButton.tsx'
import { ToggleButton } from '../parts/ToggleButton.tsx'
import { ButtonRow } from '../parts/ButtonRow.tsx'
import { Section } from '../parts/Section.tsx'
import { BrushRow, titled } from '../parts/ToolParts.tsx'
import styles from '../../../../styles/components/table/toolbar/Toolbar.module.css'

function paintCategories() {
    const groups = new Map<string, typeof LIBRARY_PAINTS[number][]>();
    for (const paint of LIBRARY_PAINTS) {
        const list = groups.get(paint.category) ?? [];
        list.push(paint);
        groups.set(paint.category, list);
    }
    return [...groups.entries()];
}

export function PaintPanel({ tool, setTool, brush, setBrush }: PanelProps) {
    const painting = tool.type === 'paint' || tool.type === 'height' || tool.type === 'cliff' || tool.type === 'roof' || tool.type === 'surface';
    return (
        <Section className={styles.paintSection} id="board-tab-panel-paint" labelledBy="board-tab-paint">
            <h2 className={styles.panelTitle}>Paint</h2>
            {painting && <BrushRow brush={brush} setBrush={setBrush} />}

            {/* Effects: what a hex does to whoever walks on it */}
            <h3 className={styles.sectionTitle}>Effects</h3>
            <ButtonRow>
                {TERRAIN_KINDS.map((kind) => <span key={kind}><ToolButton className={styles.toolButton} label={titled(kind)}
                    t={kind === 'block' && tool.type === 'paint' && tool.terrain === 'block' ? tool : { type: 'paint', terrain: kind }} tool={tool} setTool={setTool} /></span>)}
                <ToolButton className={styles.toolButton} label="Height" t={tool.type === 'height' ? tool : { type: 'height', height: 1 }} tool={tool} setTool={setTool} />
                <ToolButton className={styles.toolButton} label="Cliff" t={tool.type === 'cliff' ? tool : { type: 'cliff', cliff: true }} tool={tool} setTool={setTool} />
                <ToolButton className={styles.toolButton} label="Roof" t={tool.type === 'roof' ? tool : { type: 'roof', roof: true }} tool={tool} setTool={setTool} />
            </ButtonRow>
            {/* T8: a cliff hex drops sheer to any lower neighbour instead of sloping (looks only) */}
            {tool.type === 'cliff' && (
                <ButtonRow>
                    <ToggleButton pressed={tool.cliff} onClick={() => setTool({ type: 'cliff', cliff: true })}>Mark cliff</ToggleButton>
                    <ToggleButton pressed={!tool.cliff} onClick={() => setTool({ type: 'cliff', cliff: false })}>Unmark</ToggleButton>
                </ButtonRow>
            )}
            {/* the Block wall's type: how it looks (stone, castle, palisade...); every type blocks the same */}
            {tool.type === 'paint' && tool.terrain === 'block' && (
                <ButtonRow>
                    {WALL_TYPES.map((w) => (
                        <ToggleButton key={w} pressed={(tool.wallType ?? 'stone') === w} onClick={() => setTool({ type: 'paint', terrain: 'block', wallType: w })}>{titled(w)}</ToggleButton>
                    ))}
                </ButtonRow>
            )}
            {/* T10: hexes under a roof; each joined patch gets one roof (looks only) */}
            {tool.type === 'roof' && (
                <ButtonRow>
                    <ToggleButton pressed={tool.roof} onClick={() => setTool({ type: 'roof', roof: true })}>Add roof</ToggleButton>
                    <ToggleButton pressed={!tool.roof} onClick={() => setTool({ type: 'roof', roof: false })}>Remove</ToggleButton>
                </ButtonRow>
            )}
            {tool.type === 'height' && (
                <ButtonRow>
                    {Array.from({ length: MAX_HEIGHT + 1 }, (_, h) => (
                        <ToggleButton key={h} pressed={tool.height === h} onClick={() => setTool({ type: 'height', height: h })}>{h === 0 ? 'Flat' : `Up ${h}`}</ToggleButton>
                    ))}
                </ButtonRow>
            )}

            {/* Surfaces: what a hex looks like */}
            <h3 className={styles.sectionTitle}>Surfaces</h3>
            <ToggleButton className={styles.objectButton} pressed={tool.type === 'surface' && tool.surface === null} onClick={() => setTool({ type: 'surface', surface: null })}>Clear</ToggleButton>
            <div className={styles.paintList}>
                {paintCategories().map(([category, paints]) => (
                    <div className={styles.paintCategory} key={category}>
                        <h4 className={styles.surfaceTitle}>{titled(category)}</h4>
                        <ButtonRow className={styles.surfaceButtonRow}>
                            {paints.map((p) => (
                                <ToggleButton className={styles.surfaceButton} key={p.id} pressed={tool.type === 'surface' && tool.surface === p.id} onClick={() => setTool({ type: 'surface', surface: p.id })}>
                                    <span className={styles.swatchThumb} style={{ backgroundImage: 'url(' + p.thumb + ')' }} aria-hidden="true" />
                                    {p.name}
                                </ToggleButton>
                            ))}
                        </ButtonRow>
                    </div>
                ))}
                <h4 className={styles.surfaceTitle}>Core</h4>
                <ButtonRow className={styles.surfaceButtonRow}>
                    {SURFACES.map((s) => (
                        <ToggleButton className={styles.surfaceButton} key={s} pressed={tool.type === 'surface' && tool.surface === s} onClick={() => setTool({ type: 'surface', surface: s })}>
                            <span className={styles.swatch} data-surface={s} aria-hidden="true" />
                            {surfaceLook(s).label}
                        </ToggleButton>
                    ))}
                </ButtonRow>
            </div>
        </Section>
    );
}
