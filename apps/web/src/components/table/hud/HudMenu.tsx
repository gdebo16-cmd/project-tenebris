// A HUD button that opens a small menu (the camera, the session's "more" menu). It closes when you pick something,
// click anywhere else, or press Esc. `up`: the menu opens above the button (the dock); otherwise below (the top pill).
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { HudIcon, type HudIconName } from './HudIcon.tsx'
import hud from '../../../styles/components/table/hud/Hud.module.css'

export function HudMenu({ icon, label, up = false, on = false, wordy = false, children }: {
    icon: HudIconName;
    label: string;
    up?: boolean;
    on?: boolean;                                   // the button looks pressed (something in the menu is on)
    wordy?: boolean;                                // show the label beside the icon (the board's Menu: easy to find)
    children: (close: () => void) => ReactNode;     // the menu's items; call close() after picking one
}) {
    const [open, setOpen] = useState(false);
    const wrap = useRef<HTMLDivElement>(null);
    useEffect(() => {
        if (!open) return;
        const away = (e: PointerEvent) => { if (!wrap.current?.contains(e.target as Node)) setOpen(false); };
        const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(false); };
        window.addEventListener('pointerdown', away);
        window.addEventListener('keydown', esc);
        return () => { window.removeEventListener('pointerdown', away); window.removeEventListener('keydown', esc); };
    }, [open]);
    return (
        <div className={hud.menuWrap} ref={wrap}>
            <button type="button" className={`${hud.iconBtn} ${wordy ? hud.wordy : ''} ${open || on ? hud.on : ''}`} aria-haspopup="menu" aria-expanded={open}
                aria-label={label} title={label} onClick={() => setOpen(!open)}>
                <HudIcon name={icon} />
                {wordy && <span>{label}</span>}
            </button>
            {open && (
                <div role="menu" className={`${hud.glass} ${hud.menu} ${up ? hud.up : hud.down}`}>
                    {children(() => setOpen(false))}
                </div>
            )}
        </div>
    );
}

// One line in a menu
export function HudMenuItem({ icon, label, pressed, note, onClick }: { icon?: HudIconName; label: string; pressed?: boolean; note?: string; onClick: () => void }) {
    return (
        <button type="button" role="menuitem" className={hud.menuItem} aria-pressed={pressed} onClick={onClick}>
            {icon && <HudIcon name={icon} size={16} />}
            {label}
            {note && <span className={hud.menuNote}>{note}</span>}
        </button>
    );
}
