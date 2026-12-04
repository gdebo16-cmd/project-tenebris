// The board's tools, in the HUD's dock at the bottom centre (spec: docs/specs/table-toolbar.md; look: hud.css).
// The dock has two groups of buttons, then whatever the page adds (the camera menu: TablePanels.tsx):
//   tools  : what a click on the board does
//            Select  : click a token to move it; the DM also selects objects (Shift + click or Sweep for several)
//            Measure : a distance, or an area shape (circle, square, cone, line)
//            Delete  : the DM removes tokens, objects and painted ground
//   panels : the DM's Terrain, Add and Scene. A panel opens as a card on the right; the same button (or Esc)
//            closes it again, so the board is free whenever no panel is needed.
// What the picked tool needs (Click or Sweep, a shape's size, the brush) shows in a small card above the dock, only
// while it is picked, with the hint (what a click does now, or what went wrong).
import { type ReactNode, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { type Tool } from '../../../features/table/hooks/tableTypes.ts'
import hud from '../../../styles/components/table/hud/Hud.module.css'
import { HudIcon, type HudIconName } from '../hud/HudIcon.tsx'
import { Segmented } from '../hud/Segmented.tsx'
import { type ToolbarProps, type PanelProps } from '../../../features/table/hooks/toolbarTypes.ts'
import { StatusLine } from './parts/StatusLine.tsx'
import { BrushRow } from './parts/ToolParts.tsx'
import { MeasureOptions } from './ShapePanels.tsx'
import { AfflictOptions } from './AfflictOptions.tsx'
import { TerrainPanel } from './panels/TerrainPanel.tsx'
import { AddPanel } from './panels/AddPanel.tsx'
import { SettingsPanel } from './panels/SettingsPanel.tsx'

const TOOLS_OPEN_KEY = 'tenebris-board-tools'
const TOOLS_TAB_KEY = 'tenebris-board-tools-tab'

// ---- the tools: what a click on the board does ----
type ToolChoice = { id: string; label: string; icon: HudIconName; on: boolean; pick: Tool };

function toolsFor(isDm: boolean, current: Tool, editing: boolean): ToolChoice[] {
    const measuring = current.type === 'measure' || current.type === 'shape';
    const tools: ToolChoice[] = [
        { id: 'select', label: isDm ? 'Select' : 'Move', icon: 'select', on: current.type === 'move', pick: { type: 'move' } },
        // Measure and the area shapes are one tool: the card above the dock picks which
        { id: 'measure', label: 'Measure', icon: 'measure', on: measuring, pick: measuring ? current : { type: 'measure' } },
    ];
    // BA5: the skull, beside the area shapes: give a creature an affliction (the DM, in a play session)
    if (isDm && !editing) tools.push({ id: 'afflict', label: 'Add affliction', icon: 'skull', on: current.type === 'afflict',
        pick: current.type === 'afflict' ? current : { type: 'afflict', condition: 'blind', by: null } });
    if (isDm) tools.push({ id: 'delete', label: 'Delete', icon: 'delete', on: current.type === 'erase', pick: { type: 'erase' } });
    return tools;
}

// ---- the panels ----
const TOOL_TABS = ['terrain', 'add', 'scene'] as const;
type ToolTab = (typeof TOOL_TABS)[number];
const TAB_LABEL: Record<ToolTab, string> = { terrain: 'Terrain', add: 'Add', scene: 'Scene' };
const TAB_ICON: Record<ToolTab, HudIconName> = { terrain: 'terrain', add: 'add', scene: 'scene' };

// The panel a brush comes from: its dock button turns amber while that brush is in hand, like a tool
const BRUSH_PANEL: Partial<Record<Tool['type'], ToolTab>> = {
    paint: 'terrain', surface: 'terrain', height: 'terrain', cliff: 'terrain', roof: 'terrain',
    feature: 'add', building: 'add', place: 'add',
};

function tabsFor(isDm: boolean, editing: boolean): ToolTab[] {
    if (!isDm) return [];
    return editing ? ['terrain', 'add', 'scene'] : ['add', 'scene'];
}

function panelFor(tab: ToolTab, props: PanelProps): ReactNode {
    if (tab === 'terrain') return <TerrainPanel {...props} />;
    if (tab === 'add') return <AddPanel {...props} />;
    return <SettingsPanel {...props} />;
}

function panelWasOpen() {
    try { return sessionStorage.getItem(TOOLS_OPEN_KEY) === 'open' } catch { return false }
}

function tabFromStorage(allowed: ToolTab[]): ToolTab {
    const fallback = allowed[0] ?? 'scene';
    try {
        const saved = sessionStorage.getItem(TOOLS_TAB_KEY);
        if (saved && allowed.some((tab) => tab === saved)) return saved as ToolTab;
    } catch { /* private mode */ }
    return fallback;
}

function rememberTab(tab: ToolTab) {
    try { sessionStorage.setItem(TOOLS_TAB_KEY, tab) } catch { /* private mode */ }
}

// The DM's pointer: one click picks one thing, or Sweep (a drag selects every object it passes)
function SelectOptions({ sweep, setSweep, brush, setBrush }: Pick<ToolbarProps, 'sweep' | 'setSweep' | 'brush' | 'setBrush'>) {
    return (
        <>
            <Segmented label="How to select" value={sweep ? 'sweep' : 'click'} onChange={(id) => setSweep(id === 'sweep')}
                options={[{ id: 'click', label: 'Click', title: 'Click one thing (Shift + click adds more)' }, { id: 'sweep', label: 'Sweep', title: 'Drag across the board to select every object it passes' }]} />
            {sweep && <BrushRow brush={brush} setBrush={setBrush} />}
        </>
    );
}

// The Delete tool: what a drag removes (the Map Editor; a Play Session has no painted ground, so objects), and the brush
function DeleteOptions({ editing, eraseWhat, setEraseWhat, brush, setBrush }: Pick<ToolbarProps, 'eraseWhat' | 'setEraseWhat' | 'brush' | 'setBrush'> & { editing: boolean }) {
    return (
        <>
            {editing && (
                <Segmented label="What a drag removes" value={eraseWhat} onChange={setEraseWhat}
                    options={[{ id: 'all', label: 'Everything', title: 'Objects and painted ground' }, { id: 'objects', label: 'Objects' }, { id: 'ground', label: 'Ground', title: 'What is painted: walls, rules, looks, height' }]} />
            )}
            <BrushRow brush={brush} setBrush={setBrush} />
        </>
    );
}

// The dock and its panel. Players see Move and Measure; the DM also gets Delete and the panels.
// dockExtras: more dock buttons from the page (the camera menu), after a divider.
// isDm: may use the DM's tools here (the board says; on the TV the DM has them though its data is the players').
export function Toolbar(props: ToolbarProps & { dockExtras?: ReactNode; isDm?: boolean }) {
    const { data, tool, setTool, selectedToken, message, brush, setBrush, sweep, setSweep } = props;
    const isDm = props.isDm ?? data?.isDm ?? false;
    const editing = props.mode === 'editor';
    const tools = toolsFor(isDm, tool, editing);
    const allowedTabs = tabsFor(isDm, editing);
    const [open, setOpen] = useState(panelWasOpen);
    const [tab, setTab] = useState<ToolTab>(() => tabFromStorage([...TOOL_TABS]));
    const currentTab = allowedTabs.includes(tab) ? tab : tabFromStorage(allowedTabs);
    const show = (next: boolean) => {
        setOpen(next);
        try { sessionStorage.setItem(TOOLS_OPEN_KEY, next ? 'open' : 'closed') } catch { /* private mode */ }
    };
    // a panel button opens its panel; pressing the open panel's button again closes it. It never picks a tool.
    const pressTab = (next: ToolTab) => {
        if (open && currentTab === next) return show(false);
        setTab(next);
        rememberTab(next);
        show(true);
    };
    // Esc closes the panel (unless you're typing in it)
    useEffect(() => {
        if (!open) return;
        const esc = (e: KeyboardEvent) => {
            const typing = e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement || e.target instanceof HTMLSelectElement;
            if (e.key === 'Escape' && !typing) show(false);
        };
        window.addEventListener('keydown', esc);
        return () => window.removeEventListener('keydown', esc);
    }, [open]);

    const panelOpen = open && allowedTabs.length > 0;
    // what the picked tool needs: a small card above the dock, only while that tool is picked
    const options: ReactNode =
        // Click | Sweep picks objects: Map Editor only (Gabriel, 2026-12-03: "not necessary during the session")
        tool.type === 'move' && isDm && editing && !selectedToken ? <SelectOptions sweep={sweep} setSweep={setSweep} brush={brush} setBrush={setBrush} />
        : tool.type === 'measure' || tool.type === 'shape' ? <MeasureOptions tool={tool} setTool={setTool}>{props.children}</MeasureOptions>
        : tool.type === 'afflict' && isDm ? <AfflictOptions tool={tool} setTool={setTool} tokens={data?.tokens ?? []} />
        : tool.type === 'erase' && isDm ? <DeleteOptions editing={editing} eraseWhat={props.eraseWhat} setEraseWhat={props.setEraseWhat} brush={brush} setBrush={setBrush} />
        : null;
    const hint = <StatusLine message={message} guide={props.guide} selectedToken={selectedToken} tool={tool} editing={editing} isDm={isDm} sweep={sweep} eraseWhat={props.eraseWhat} inline={!!options} />;

    // The options box is as tall as the picked tool needs (Click / Sweep and a hint, a brush, a shape...). Its top edge
    // goes into --hud-over-dock, so the selected-object card (SelectedObjectCard.module.css) floats just above it and
    // the two never overlap. With no options box the variable is unset and the card keeps its usual place.
    const optionsBox = useRef<HTMLDivElement>(null);
    const hasOptions = !!options;
    useLayoutEffect(() => {
        const root = document.documentElement.style;
        const el = optionsBox.current;
        if (!el) { root.removeProperty('--hud-over-dock'); return; }
        const measure = () => root.setProperty('--hud-over-dock', `${Math.ceil(window.innerHeight - el.getBoundingClientRect().top) + 8}px`);
        measure();
        const watcher = new ResizeObserver(measure);
        watcher.observe(el);
        window.addEventListener('resize', measure);
        return () => { watcher.disconnect(); window.removeEventListener('resize', measure); root.removeProperty('--hud-over-dock'); };
    }, [hasOptions]);

    return (
        <>
            {panelOpen && (
                <aside id="board-tools-body" className={`${hud.glass} ${hud.card} ${currentTab === 'scene' ? hud.cardWide : ''}`} aria-label={TAB_LABEL[currentTab]}>
                    <header className={hud.cardHeader}>
                        <h2 className={hud.cardTitle}>{TAB_LABEL[currentTab]}</h2>
                        <button type="button" className={`${hud.iconBtn} ${hud.small}`} aria-label="Close" title="Close (Esc)" onClick={() => show(false)}>
                            <HudIcon name="close" size={16} />
                        </button>
                    </header>
                    <div className={hud.cardBody}>{panelFor(currentTab, { ...props, editing })}</div>
                </aside>
            )}
            {options ? <div ref={optionsBox} className={`${hud.glass} ${hud.options}`}>{options}{hint}</div> : hint}
            <nav className={`${hud.glass} ${hud.dock}`} aria-label="Table tools">
                {tools.map((t) => (
                    <button key={t.id} type="button" className={`${hud.iconBtn} ${t.on ? hud.tool : ''}`}
                        aria-pressed={t.on} aria-label={t.label} title={t.label} onClick={() => setTool(t.pick)}>
                        <HudIcon name={t.icon} />
                    </button>
                ))}
                {allowedTabs.length > 0 && <span className={hud.divider} aria-hidden="true" />}
                {allowedTabs.map((id) => (
                    <button key={id} type="button" aria-expanded={open && currentTab === id} aria-controls="board-tools-body"
                        aria-label={TAB_LABEL[id]} title={TAB_LABEL[id]}
                        className={`${hud.iconBtn} ${BRUSH_PANEL[tool.type] === id ? hud.tool : open && currentTab === id ? hud.on : ''}`}
                        onClick={() => pressTab(id)}>
                        <HudIcon name={TAB_ICON[id]} />
                    </button>
                ))}
                {props.dockExtras && <span className={hud.divider} aria-hidden="true" />}
                {props.dockExtras}
            </nav>
        </>
    );
}
