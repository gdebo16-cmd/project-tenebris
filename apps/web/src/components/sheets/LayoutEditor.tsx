// The layout editor's dock: a slim bar floating at the bottom of the screen while arranging, so the sheet keeps all its
// room. Left to right: Desktop / Mobile, undo / redo, the menus (Add a hidden block, the action panel's tabs, starting
// layouts and Mirror), help, then Cancel and Save (a dot while there are unsaved changes). Moving and resizing happen on
// the grid itself (SheetLayout.tsx).
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { LAYOUT_DEVICES, PANEL_TABS, addBlock, addToStack, panelTabsOf, setPanelTabs, type LayoutDevice, type PanelTab, type SheetKind, type SheetLayout } from '@tenebris/rules/layout';
import css from '../../styles/components/sheets/SheetLayout.module.css';
import { PHONE_TABS, blockDef, type BlockId, type PhoneTab } from './blocks/registry.tsx';
import { type LayoutPreset } from '../../features/sheets/layouts.ts';

type Result = { error: string } | { layout: SheetLayout };
const TAB_LABELS: Record<PanelTab, string> = { actions: 'Actions', spells: 'Spells', gear: 'Gear', features: 'Features' };
const DEVICE_LABELS: Record<LayoutDevice, string> = { desktop: 'Desktop', mobile: 'Mobile' };

type Props = {
    layout: SheetLayout;               // the layout of the device being arranged
    device: LayoutDevice;              // desktop (the grid) or mobile (a stack): each is saved on its own
    canDesktop: boolean;               // the grid can only be arranged on a wide screen
    kind: SheetKind;
    onDevice: (device: LayoutDevice) => void;
    blocks: BlockId[];                 // every block this sheet can use
    onChange: (result: Result) => void;
    presets: LayoutPreset[];           // starting layouts (desktop only)
    onMirror: () => void;
    onUndo: () => void;
    onRedo: () => void;
    canUndo: boolean;
    canRedo: boolean;
    dirty: boolean;                    // unsaved changes
    onSave: () => void;
    onCancel: () => void;
    onReset: () => void;
    saving: boolean;
    message: string;
};

export function LayoutEditor(p: Props) {
    const { layout, device, canDesktop, kind, blocks, onChange, saving } = p;
    const shown = new Set(layout.items.map((i) => i.block));
    const hidden = blocks.filter((b) => !shown.has(b));
    const tabs = panelTabsOf(layout);
    const toggleTab = (tab: PanelTab) =>
        onChange(setPanelTabs(layout, tabs.includes(tab) ? tabs.filter((t) => t !== tab) : PANEL_TABS.filter((t) => t === tab || tabs.includes(t)), blocks, device, kind));
    const desktop = device === 'desktop';

    return (
        <>
            {p.message && <p className={css.dockMessage} role="alert">{p.message}</p>}
            <section className={css.dock} aria-label="Arrange the sheet">
                {/* which layout: each is saved on its own */}
                <span className={css.seg} role="group" aria-label="Layout to arrange">
                    {LAYOUT_DEVICES.filter((d) => d === device || d === 'mobile' || canDesktop).map((d) => (
                        <button key={d} type="button" className={d === device ? `${css.segBtn} ${css.segOn}` : css.segBtn}
                            aria-pressed={d === device} disabled={saving} onClick={() => p.onDevice(d)}>{DEVICE_LABELS[d]}</button>
                    ))}
                </span>
                <span className={css.dockDivider} aria-hidden="true" />

                <button type="button" className={css.dockIcon} aria-label="Undo" title="Undo (Ctrl+Z)" disabled={!p.canUndo} onClick={p.onUndo}>
                    <Icon d="M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3" />
                </button>
                <button type="button" className={css.dockIcon} aria-label="Redo" title="Redo (Ctrl+Shift+Z)" disabled={!p.canRedo} onClick={p.onRedo}>
                    <Icon d="M15 14l5-5-5-5M20 9H10a6 6 0 0 0 0 12h3" />
                </button>
                <span className={css.dockDivider} aria-hidden="true" />

                {/* the hidden blocks: pick one to put it back */}
                <DockMenu label={`Add block${hidden.length ? ` (${hidden.length})` : ''}`} disabled={hidden.length === 0}>
                    {(close) => hidden.map((b) => (
                        <button key={b} type="button" className={css.menuItem}
                            onClick={() => { onChange(desktop ? addBlock(layout, b) : addToStack(layout, b)); close(); }}>
                            {blockDef(b).label}
                        </button>
                    ))}
                </DockMenu>

                {/* the action panel's tabs, when the sheet has the panel */}
                {shown.has('actionPanel') && (
                    <DockMenu label="Panel tabs">
                        {() => PANEL_TABS.map((tab) => (
                            <label key={tab} className={css.menuCheck}>
                                <input type="checkbox" checked={tabs.includes(tab)} disabled={tabs.length === 1 && tabs.includes(tab)} onChange={() => toggleTab(tab)} />
                                {TAB_LABELS[tab]}
                            </label>
                        ))}
                    </DockMenu>
                )}

                {/* starting layouts, Mirror, and back to the start */}
                <DockMenu label="Layouts">
                    {(close) => (
                        <>
                            {desktop && p.presets.map((preset) => (
                                <button key={preset.id} type="button" className={css.menuItem} onClick={() => { onChange({ layout: preset.layout }); close(); }}>
                                    <span>{preset.label}</span><span className={css.menuNote}>{preset.note}</span>
                                </button>
                            ))}
                            {desktop && (
                                <button type="button" className={css.menuItem} onClick={() => { p.onMirror(); close(); }}>
                                    <span>Mirror this layout</span><span className={css.menuNote}>Flip it left to right</span>
                                </button>
                            )}
                            <div className={css.menuSep} />
                            <button type="button" className={css.menuItem} onClick={() => { p.onReset(); close(); }}>
                                <span>{desktop ? 'Reset to default' : 'Match desktop'}</span>
                                <span className={css.menuNote}>{desktop ? 'Forget your arrangement when you save' : 'Stack the desktop layout again'}</span>
                            </button>
                        </>
                    )}
                </DockMenu>

                <DockMenu label="?" title="How to arrange" round>
                    {() => (
                        <div className={css.help}>
                            {desktop ? (
                                <>
                                    <p><b>Move</b> · drag a block. Drop it on another block to swap the two.</p>
                                    <p><b>Resize</b> · drag its bottom-right corner.</p>
                                    <p><b>Phone tab</b> · the Tab menu on a block (hover it).</p>
                                    <p><b>Hide</b> · × on a block; Add block brings it back.</p>
                                    <p><b>Keys</b> · arrows move, Shift + arrows resize, Delete hides, Ctrl+Z undoes.</p>
                                </>
                            ) : (
                                <>
                                    <p>The phone layout, saved separately from the desktop one.</p>
                                    <p>▲ ▼ move a block, − + change its height, the Tab menu picks its phone tab, × hides it.</p>
                                </>
                            )}
                        </div>
                    )}
                </DockMenu>
                <span className={css.dockDivider} aria-hidden="true" />

                <button type="button" className={css.dockBtn} disabled={saving} onClick={p.onCancel}>Cancel</button>
                <button type="button" className={`${css.dockBtn} ${css.dockPrimary}`} disabled={saving} onClick={p.onSave}>
                    {p.dirty && <span className={css.dirtyDot} aria-label="Unsaved changes" />}
                    {saving ? 'Saving…' : 'Save'}
                </button>
            </section>
        </>
    );
}

// A dock button that opens a small menu above it; it closes on a pick, a click elsewhere, or Esc
function DockMenu({ label, title, round = false, disabled = false, children }: {
    label: string; title?: string; round?: boolean; disabled?: boolean; children: (close: () => void) => ReactNode;
}) {
    const [open, setOpen] = useState(false);
    const wrap = useRef<HTMLSpanElement>(null);
    useEffect(() => {
        if (!open) return;
        const away = (e: globalThis.PointerEvent) => { if (!wrap.current?.contains(e.target as Node)) setOpen(false); };
        const esc = (e: globalThis.KeyboardEvent) => { if (e.key === 'Escape') setOpen(false); };
        window.addEventListener('pointerdown', away);
        window.addEventListener('keydown', esc);
        return () => { window.removeEventListener('pointerdown', away); window.removeEventListener('keydown', esc); };
    }, [open]);
    return (
        <span className={css.menuWrap} ref={wrap}>
            <button type="button" className={round ? css.dockIcon : css.dockBtn} title={title} aria-label={title} aria-haspopup="menu" aria-expanded={open}
                disabled={disabled} onClick={() => setOpen(!open)}>
                {label}{!round && <Icon d="M7 14l5-5 5 5" small />}
            </button>
            {open && <div className={css.menu} role="menu">{children(() => setOpen(false))}</div>}
        </span>
    );
}

function Icon({ d, small = false }: { d: string; small?: boolean }) {
    const size = small ? 12 : 16;
    return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>;
}

const MAIN_TAB = '';   // the <select> value for the main area (always shown, not behind a tab)

// The tab this block sits in: the layout's assignment if it has one, otherwise the block's default
export function tabOf(item: { tab?: string | null }, def: { phoneTab: PhoneTab | null }, kind: SheetKind): PhoneTab | null {
    if ('tab' in item) {
        if (item.tab === null) return null;
        if (PHONE_TABS[kind].some((t) => t.id === item.tab)) return item.tab as PhoneTab;
    }
    return def.phoneTab;
}

// A small menu on a block in the layout editor: move it to any tab, or to Always shown
export function TabPicker({ kind, value, label, onChange }: {
    kind: SheetKind;
    value: PhoneTab | null;
    label: string;
    onChange: (tab: PhoneTab | null) => void;
}) {
    return (
        <label className={css.tabPick} onPointerDown={(e) => e.stopPropagation()}>
            <span className={css.tabPickLabel}>Tab</span>
            <select className={css.tabSelect} aria-label={`Move ${label} to a tab`} value={value ?? MAIN_TAB}
                onClick={(e) => e.stopPropagation()}
                onChange={(e) => onChange(e.target.value === MAIN_TAB ? null : e.target.value as PhoneTab)}>
                <option value={MAIN_TAB}>Always shown</option>
                {PHONE_TABS[kind].map((t) => (
                    <option key={t.id} value={t.id}>{t.label}</option>
                ))}
            </select>
        </label>
    );
}
