// The board's tools, in the HUD's dock at the bottom centre (spec: docs/specs/table-toolbar.md; look: hud.css).
// Two groups of buttons in the dock, then whatever the page adds (the camera menu: TablePanels.tsx):
//   tools : Move, Select, Delete (and Shapes, Measure in a session). A tool changes what a click on the board does.
//   tabs  : Paint, Object, Character, Settings. A tab opens its panel, a card on the right; the same button (or Esc)
//           closes it again, so the board is free whenever no panel is needed.
// No button does both: picking a tool leaves the panel alone, and picking a tab picks no tool.
// What a tool needs (a shape's kind and size, Delete's brush) shows in a small card above the dock, only while picked;
// the hint (what a click does now, or what went wrong) is one quiet line above the dock.
import { type ReactNode, useEffect, useState } from 'react'
import { type Tool } from '../../../features/table/hooks/tableTypes.ts'
import { type AreaKind } from '@tenebris/rules/sight'
import hud from '../../../styles/components/table/hud/Hud.module.css'
import { HudIcon, type HudIconName } from '../hud/HudIcon.tsx'
import { isPressed } from './parts/ToolButton.tsx'
import { type ToolbarProps, type PanelProps } from '../../../features/table/hooks/toolbarTypes.ts'
import { StatusLine } from './parts/StatusLine.tsx'
import { BrushRow } from './parts/ToolParts.tsx'
import { ShapeControls } from './ShapePanels.tsx'
import { PaintPanel } from './panels/PaintPanel.tsx'
import { ObjectsPanel } from './panels/ObjectsPanel.tsx'
import { CharacterPanel } from './panels/CharacterPanel.tsx'
import { SettingsPanel } from './panels/SettingsPanel.tsx'

const TOOLS_OPEN_KEY = 'tenebris-board-tools'
const TOOLS_TAB_KEY = 'tenebris-board-tools-tab'

// ---- the tools: what a click on the board does ----
type ToolChoice = { id: string; label: string; icon: HudIconName; tool: Tool };

function toolsFor(isDm: boolean, editing: boolean, current: Tool): ToolChoice[] {
    const tools: ToolChoice[] = [{ id: 'move', label: 'Move', icon: 'move', tool: { type: 'move' } }];
    if (isDm) tools.push({ id: 'select', label: 'Select', icon: 'select', tool: { type: 'select' } });
    if (isDm) tools.push({ id: 'delete', label: 'Delete', icon: 'delete', tool: { type: 'erase' } });
    if (!isDm || !editing) {        // a play session, and players: draw a shape, measure
        const shape: Tool = current.type === 'shape' ? current : { type: 'shape', kind: 'circle' as AreaKind, sizeFt: 10, turns: 0, name: '' };
        tools.push({ id: 'shapes', label: 'Shapes', icon: 'shapes', tool: shape });
        tools.push({ id: 'measure', label: 'Measure', icon: 'measure', tool: { type: 'measure' } });
    }
    return tools;
}

// ---- the tabs: what the panel shows ----
const TOOL_TABS = ['paint', 'object', 'character', 'settings'] as const;
type ToolTab = (typeof TOOL_TABS)[number];
const TAB_LABEL: Record<ToolTab, string> = { paint: 'Paint', object: 'Objects', character: 'Characters', settings: 'Settings' };
const TAB_ICON: Record<ToolTab, HudIconName> = { paint: 'paint', object: 'objects', character: 'characters', settings: 'settings' };

function tabsFor(isDm: boolean, editing: boolean): ToolTab[] {
    if (!isDm) return [];
    return editing ? ['paint', 'object', 'character', 'settings'] : ['character', 'settings'];
}

// What each tab's panel holds. Each has its own file: Paint (TB2), Object and Character (TB3), Settings (TB6).
function panelFor(tab: ToolTab, props: PanelProps): ReactNode {
    if (tab === 'paint') return <PaintPanel {...props} />;
    if (tab === 'object') return <ObjectsPanel {...props} />;
    if (tab === 'character') return <CharacterPanel {...props} />;
    return <SettingsPanel {...props} />;
}

function panelWasOpen() {
    try { return sessionStorage.getItem(TOOLS_OPEN_KEY) === 'open' } catch { return false }
}

function tabFromStorage(allowed: ToolTab[]): ToolTab {
    const fallback = allowed[0] ?? 'settings';
    try {
        const saved = sessionStorage.getItem(TOOLS_TAB_KEY);
        if (saved && allowed.some((tab) => tab === saved)) return saved as ToolTab;
    } catch { /* private mode */ }
    return fallback;
}

function rememberTab(tab: ToolTab) {
    try { sessionStorage.setItem(TOOLS_TAB_KEY, tab) } catch { /* private mode */ }
}

// The dock and its panel. Players see Move, Shapes, Measure; the DM also gets the panel buttons.
// dockExtras: more dock buttons from the page (the camera menu), after a divider.
export function Toolbar(props: ToolbarProps & { dockExtras?: ReactNode }) {
    const { data, tool, setTool, selectedToken, message, brush, setBrush } = props;
    const isDm = data?.isDm ?? false;
    const editing = props.mode === 'editor';
    const tools = toolsFor(isDm, editing, tool);
    const allowedTabs = tabsFor(isDm, editing);
    const [open, setOpen] = useState(panelWasOpen);
    const [tab, setTab] = useState<ToolTab>(() => tabFromStorage([...TOOL_TABS]));
    const currentTab = allowedTabs.includes(tab) ? tab : tabFromStorage(allowedTabs);
    const show = (next: boolean) => {
        setOpen(next);
        try { sessionStorage.setItem(TOOLS_OPEN_KEY, next ? 'open' : 'closed') } catch { /* private mode */ }
    };
    // a tab button opens its panel; pressing the open tab's button again closes it. It never picks a tool.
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
    const hasOptions = tool.type === 'shape' || (tool.type === 'erase' && editing) || !!props.children;

    return (
        <>
            {panelOpen && (
                <aside id="board-tools-body" className={`${hud.glass} ${hud.card} ${currentTab === 'settings' ? hud.cardWide : ''}`} aria-label={TAB_LABEL[currentTab]}>
                    <header className={hud.cardHeader}>
                        <h2 className={hud.cardTitle}>{TAB_LABEL[currentTab]}</h2>
                        <button type="button" className={`${hud.iconBtn} ${hud.small}`} aria-label="Close" title="Close (Esc)" onClick={() => show(false)}>
                            <HudIcon name="close" size={16} />
                        </button>
                    </header>
                    <div className={hud.cardBody}>{panelFor(currentTab, { ...props, editing })}</div>
                </aside>
            )}
            {hasOptions ? (
                <div className={`${hud.glass} ${hud.options}`}>
                    {tool.type === 'shape' && <ShapeControls tool={tool} setTool={setTool} />}
                    {tool.type === 'erase' && editing && <BrushRow brush={brush} setBrush={setBrush} />}
                    {props.children}
                    {message && <p className={hud.optionsError} role="alert">{message}</p>}
                </div>
            ) : (
                <StatusLine message={message} selectedToken={selectedToken} tool={tool} editing={editing} isDm={isDm} />
            )}
            <nav className={`${hud.glass} ${hud.dock}`} aria-label="Table tools">
                {/* the tools: picking one leaves the panel as it is */}
                {tools.map((t) => {
                    const on = isPressed(tool, t.tool);
                    return (
                        <button key={t.id} type="button" className={`${hud.iconBtn} ${on ? hud.on : ''}`}
                            aria-pressed={on} aria-label={t.label} title={t.label} onClick={() => setTool(t.tool)}>
                            <HudIcon name={t.icon} />
                        </button>
                    );
                })}
                {/* the panels: a button opens its panel, the same button closes it */}
                {allowedTabs.length > 0 && <span className={hud.divider} aria-hidden="true" />}
                {allowedTabs.map((id) => (
                    <button key={id} type="button" aria-expanded={open && currentTab === id} aria-controls="board-tools-body"
                        aria-label={TAB_LABEL[id]} title={TAB_LABEL[id]}
                        className={`${hud.iconBtn} ${open && currentTab === id ? hud.on : ''}`}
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
