// The tools beside the board (spec: docs/specs/table-toolbar.md). One row of buttons, in two groups:
//   tools : Move, Select, Delete (and Shapes, Measure in a session). A tool changes what a click on the board does.
//   tabs  : Paint, Object, Character, Settings. A tab changes what the panel shows.
// No button does both: picking a tool leaves the panel alone, and picking a tab picks no tool.
import { type ReactNode, useState } from 'react'
import { type Tool } from '../../../features/table/hooks/tableTypes.ts'
import { type AreaKind } from '@tenebris/rules/sight'
import styles from '../../../styles/components/table/toolbar/Toolbar.module.css'
import { isPressed } from './parts/ToolButton.tsx'
import { type ToolbarProps, type PanelProps } from '../../../features/table/hooks/toolbarTypes.ts'
import { StatusLine } from './parts/StatusLine.tsx'
import { BrushRow } from './parts/ToolParts.tsx'
import { ButtonRow } from './parts/ButtonRow.tsx'
import { ActionButton } from './parts/ActionButton.tsx'
import { ShapeControls } from './ShapePanels.tsx'
import { EffectsPanel } from './panels/EffectsPanel.tsx'
import { PaintPanel } from './panels/PaintPanel.tsx'
import { ObjectsPanel } from './panels/ObjectsPanel.tsx'
import { ScenePanel } from './panels/ScenePanel.tsx'

const icon = (name: string) => `/icons/toolbar/${name}.svg`;
const sidebarOpenIcon = icon('SidebarOpen');
const sidebarCloseIcon = icon('SidebarClose');

const TOOLS_OPEN_KEY = 'tenebris-board-tools'
const TOOLS_TAB_KEY = 'tenebris-board-tools-tab'

// ---- the tools: what a click on the board does ----
type ToolChoice = { id: string; label: string; icon: string; tool: Tool };

function toolsFor(isDm: boolean, editing: boolean, current: Tool): ToolChoice[] {
    const tools: ToolChoice[] = [{ id: 'move', label: 'Move', icon: icon('Move'), tool: { type: 'move' } }];
    if (isDm && editing) {
        tools.push({ id: 'select', label: 'Select', icon: icon('Select'), tool: { type: 'select' } });
        tools.push({ id: 'delete', label: 'Delete', icon: icon('Remove'), tool: { type: 'erase' } });
    }
    if (!isDm || !editing) {        // a play session, and players: draw a shape, measure
        const shape: Tool = current.type === 'shape' ? current : { type: 'shape', kind: 'circle' as AreaKind, sizeFt: 10, turns: 0, name: '' };
        tools.push({ id: 'shapes', label: 'Shapes', icon: icon('Shapes'), tool: shape });
        tools.push({ id: 'measure', label: 'Measure', icon: icon('Measure'), tool: { type: 'measure' } });
    }
    return tools;
}

// ---- the tabs: what the panel shows ----
const TOOL_TABS = ['paint', 'object', 'character', 'settings'] as const;
type ToolTab = (typeof TOOL_TABS)[number];
const TAB_LABEL: Record<ToolTab, string> = { paint: 'Paint', object: 'Object', character: 'Character', settings: 'Settings' };
const TAB_ICON: Record<ToolTab, string> = { paint: icon('Paint'), object: icon('Objects'), character: icon('Character'), settings: icon('Scene') };

function tabsFor(isDm: boolean, editing: boolean): ToolTab[] {
    if (!isDm) return [];
    return editing ? ['paint', 'object', 'character', 'settings'] : ['character', 'settings'];
}

// What each tab's panel holds. For now these are the panels from before the rebuild, under their new buttons
// (TB1); TB2, TB3 and TB6 give Paint, Object / Character and Settings their own.
function panelFor(tab: ToolTab, props: PanelProps): ReactNode {
    if (tab === 'paint') return <><EffectsPanel {...props} /><PaintPanel {...props} /></>;
    if (tab === 'object') return <ObjectsPanel {...props} />;
    if (tab === 'character') return <ObjectsPanel {...props} editing={false} />;      // only its Place section: tokens
    return (
        <>
            <ScenePanel {...props} />
            {props.editing && <ButtonRow><ActionButton onClick={props.onClearMap}>Clear Map</ActionButton></ButtonRow>}
        </>
    );
}

function toolsAreOpen() {
    try { return sessionStorage.getItem(TOOLS_OPEN_KEY) !== 'closed' } catch { return true }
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

// The tools beside the board. Players see Move, Shapes, Measure and their status line; the DM also gets the tabs.
export function Toolbar(props: ToolbarProps) {
    const { data, tool, setTool, selectedToken, message, brush, setBrush } = props;
    const isDm = data?.isDm ?? false;
    const editing = props.mode === 'editor';
    const tools = toolsFor(isDm, editing, tool);
    const allowedTabs = tabsFor(isDm, editing);
    const [open, setOpen] = useState(toolsAreOpen);
    const [tab, setTab] = useState<ToolTab>(() => tabFromStorage([...TOOL_TABS]));
    const currentTab = allowedTabs.includes(tab) ? tab : tabFromStorage(allowedTabs);
    const toggleOpen = () => setOpen((was) => {
        const next = !was;
        try { sessionStorage.setItem(TOOLS_OPEN_KEY, next ? 'open' : 'closed') } catch { /* private mode */ }
        return next;
    });
    // a tab only changes the panel (and opens it): it never picks a tool
    const openTo = (next: ToolTab) => {
        setTab(next);
        rememberTab(next);
        if (!open) toggleOpen();
    };

    return (
        <div className={`${styles.toolbar} ${open ? styles.toolbarOpen : styles.toolbarClosed}`} aria-label="Table tools">
            <div className={styles.header}>
                <div className={styles.headerTools}>
                    <button type="button" className={styles.collapse} aria-expanded={open} aria-controls="board-tools-body"
                        aria-label={open ? 'Close tools' : 'Open tools'} title={open ? 'Close tools' : 'Open tools'}
                        onClick={toggleOpen}>
                        <img src={open ? sidebarCloseIcon : sidebarOpenIcon} alt="" className={styles.tabIcon} />
                    </button>
                    {/* the tools: picking one leaves the panel as it is */}
                    {tools.map((t) => {
                        const on = isPressed(tool, t.tool);
                        return (
                            <button key={t.id} type="button" className={on ? `${styles.headerTab} ${styles.tabOn}` : styles.headerTab}
                                aria-pressed={on} aria-label={t.label} title={t.label} onClick={() => setTool(t.tool)}>
                                <img src={t.icon} alt="" className={styles.tabIcon} />
                            </button>
                        );
                    })}
                    {allowedTabs.length > 0 && <span className={styles.toolGap} aria-hidden="true" />}
                    {/* the tabs: picking one shows its panel and picks no tool */}
                    {allowedTabs.map((id) => (
                        <button key={id} type="button" role="tab" aria-selected={open && currentTab === id}
                            aria-label={TAB_LABEL[id]} title={TAB_LABEL[id]}
                            className={open && currentTab === id ? `${styles.headerTab} ${styles.tabOn}` : styles.headerTab}
                            onClick={() => openTo(id)}>
                            <img src={TAB_ICON[id]} alt="" className={styles.tabIcon} />
                        </button>
                    ))}
                </div>
            </div>
            {open && (
                <div id="board-tools-body" className={styles.body}>
                    {/* what the picked tool needs: a shape's kind and size, the eraser's brush size */}
                    {tool.type === 'shape' && <ShapeControls tool={tool} setTool={setTool} />}
                    {tool.type === 'erase' && <BrushRow brush={brush} setBrush={setBrush} />}
                    {allowedTabs.length > 0 && panelFor(currentTab, { ...props, editing })}
                    {props.children}
                    <StatusLine message={message} selectedToken={selectedToken} tool={tool} editing={editing} isDm={isDm} />
                </div>
            )}
        </div>
    );
}
