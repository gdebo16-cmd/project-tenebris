// The remote's drawers (step 20 P5, spec docs/specs/phone-controller.md; Gabriel 2026-12-03: "circular buttons with
// symbols that open parts of the sheet for them to use that slide in like a drawer"). Round buttons along the bottom:
//   Actions    weapon attacks, Dash, spells to cast, features to use
//   Rolls      initiative / armour / speed, the six stats and their saves, skills
//   Inventory  money and gear (equip, use a potion...)
//   Spellbook  learn and prepare spells
//   Rest       short and long rest
//   Sheet      the full character sheet page
// A drawer slides up over the pad and holds the sheet's own blocks (the same code as the sheet: components/sheets/
// blocks/registry.tsx), so what works on the sheet works here. The last roll's result shows at its top. It closes with
// its button again, the ×, a tap above it, or a swipe down on its handle.
import { useRef, useState, type PointerEvent, type ReactNode } from 'react';
import { Link } from 'react-router';
import { blockDef, type BlockId } from '../../components/sheets/blocks/registry.tsx';
import { SheetContext, type SheetTools } from '../../components/sheets/blocks/SheetContext.tsx';
import SpellsBlock from '../../components/sheets/blocks/SpellsBlock.tsx';
import SpellBookBlock from '../../components/sheets/blocks/SpellBookBlock.tsx';
import { DEFAULT_LAYOUTS } from '../sheets/layouts.ts';
import { HudIcon, type HudIconName } from '../../components/table/hud/HudIcon.tsx';
import styles from '../../styles/features/play/RemoteDrawers.module.css';

type DrawerId = 'actions' | 'rolls' | 'inventory' | 'spellbook' | 'rest';

// a block from the sheet's block list, drawn as on the sheet. A "fills" block (tiles that stretch to their box: core
// stats, stats, skills) needs a height of its own, as the sheet's layout grid gives it: RemoteDrawers.module.css
const Block = ({ id }: { id: BlockId }) => {
    const { Component, fills } = blockDef(id);
    const drawn = <Component layout={DEFAULT_LAYOUTS.character} />;
    return fills ? <div className={`${styles.box} ${styles[id] ?? ''}`}>{drawn}</div> : drawn;
};
const castWith = (t: SheetTools) => (actionKey: string, castLevel: number) => t.run({ path: 'cast', body: { actionKey, castLevel } });

const DRAWERS: { id: DrawerId; label: string; icon: HudIconName; body: (t: SheetTools) => ReactNode }[] = [
    { id: 'actions', label: 'Actions', icon: 'attack', body: (t) => (
        <>
            <Block id="actions" />
            <SpellsBlock creature={t.creature} canEdit={t.canEdit} onAct={t.act} onNote={t.note} onCast={castWith(t)} />
            <Block id="features" />
        </>
    ) },
    { id: 'rolls', label: 'Rolls', icon: 'dice', body: () => <><Block id="core" /><Block id="stats" /><Block id="skills" /></> },
    { id: 'inventory', label: 'Inventory', icon: 'bag', body: () => <Block id="gear" /> },
    { id: 'spellbook', label: 'Spellbook', icon: 'book', body: (t) => <SpellBookBlock creature={t.creature} canEdit={t.canEdit} id={t.id} /> },
    { id: 'rest', label: 'Rest', icon: 'moon', body: () => <Block id="rest" /> },
];

export function RemoteDrawers({ tools, characterId, message }: { tools: SheetTools; characterId: number; message: string }) {
    const [open, setOpen] = useState<DrawerId | null>(null);
    const drawer = DRAWERS.find((d) => d.id === open) ?? null;
    const toggle = (id: DrawerId) => setOpen((now) => (now === id ? null : id));

    return (
        <>
            <nav className={styles.buttons} aria-label="Sheet">
                {DRAWERS.map((d) => (
                    <button key={d.id} type="button" className={`${styles.round} ${open === d.id ? styles.on : ''}`}
                        aria-pressed={open === d.id} onClick={() => toggle(d.id)}>
                        <span className={styles.circle}><HudIcon name={d.icon} size={22} /></span>
                        {d.label}
                    </button>
                ))}
                <Link className={styles.round} to={`/characters/${characterId}`}>
                    <span className={styles.circle}><HudIcon name="sheet" size={22} /></span>
                    Sheet
                </Link>
            </nav>
            {drawer && (
                <Drawer title={drawer.label} message={message} onClose={() => setOpen(null)}>
                    <SheetContext.Provider value={tools}>{drawer.body(tools)}</SheetContext.Provider>
                </Drawer>
            )}
        </>
    );
}

// One drawer: slides up from the bottom, above the round buttons; a swipe down on its handle closes it
function Drawer({ title, message, onClose, children }: { title: string; message: string; onClose: () => void; children: ReactNode }) {
    const startY = useRef<number | null>(null);
    const [pull, setPull] = useState(0);     // how far the handle is being dragged down
    const grab = {
        onPointerDown(e: PointerEvent<HTMLElement>) { e.currentTarget.setPointerCapture(e.pointerId); startY.current = e.clientY; },
        onPointerMove(e: PointerEvent<HTMLElement>) { if (startY.current !== null) setPull(Math.max(0, e.clientY - startY.current)); },
        onPointerUp() { if (pull > 70) onClose(); startY.current = null; setPull(0); },
        onPointerCancel() { startY.current = null; setPull(0); },
    };
    return (
        <>
            <div className={styles.veil} onClick={onClose} aria-hidden="true" />
            <section className={styles.drawer} role="dialog" aria-label={title} style={pull ? { transform: `translateY(${pull}px)` } : undefined}>
                <header className={styles.head} {...grab}>
                    <span className={styles.handle} aria-hidden="true" />
                    <h2 className={styles.title}>{title}</h2>
                    <button type="button" className={styles.close} aria-label="Close" onClick={onClose}
                        onPointerDown={(e) => e.stopPropagation()}>
                        <HudIcon name="close" size={18} />
                    </button>
                </header>
                {message && <p className={styles.result} role="status">{message}</p>}
                <div className={styles.body}>{children}</div>
            </section>
        </>
    );
}
