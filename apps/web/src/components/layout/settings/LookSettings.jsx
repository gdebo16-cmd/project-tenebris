import { useQueryClient } from '@tanstack/react-query';
import { api } from '../../../api.ts';
import { keys } from '../../../queries.ts';
import styles from '../../../styles/components/layout/settings/Settings.module.css';

// The colour schemes (themes.css), all muted to sit with the board's frost. The ids are what accounts have saved;
// the names are what people see.
const THEMES = [
    ['default', 'Ember'], ['frozen', 'Frost'], ['blue', 'Slate'], ['green', 'Moss'], ['purple', 'Amethyst'],
    ['neon', 'Dusk'], ['prestige', 'Royal'], ['red', 'Rosewood'], ['hellfire', 'Cinder'], ['orange', 'Clay'],
    ['yellow', 'Wheat'], ['pilgrim', 'Pilgrim'], ['gothic', 'Gothic'], ['dark', 'Ink'], ['light', 'Mist'],
    ['gestalt', 'Gestalt'], ['shadow-of-the-mountains', 'Shadow of the Mountains'],
    ['glass-blue', 'Slate glass'], ['glass-green', 'Moss glass'], ['frozen-glass', 'Frost glass'], ['neon-glass', 'Dusk glass'],
    ['glass-red', 'Rosewood glass'], ['glass-fire', 'Cinder glass'], ['glass-orange', 'Clay glass'],
    ['glass-yellow', 'Wheat glass'], ['dark-glass', 'Ink glass'], ['light-glass', 'Mist glass'],
];
// How things are shaped (themes.css). Older saved displays (neon, parchment, bold …) still work: each maps to one of these.
const DISPLAYS = [['standard', 'Frost'], ['compact', 'Compact'], ['glass', 'Clear glass'], ['minimal', 'Minimal'], ['classic', 'Classic lettering']];
const BACKGROUNDS = ['default', 'green', 'purple', 'blue', 'red', 'orange', 'yellow', 'dark', 'light', 'hellfire', 'frozen', 'neon', 'gestalt', 'shadow-of-the-mountains', 'dark-map', 'light-map', 'hellfire-map', 'frozen-map', 'gothic', 'haunted-forest', 'frozen-fortress', 'volcanic-forge', 'sunken-ruins', 'elven-grove', 'desert-tomb', 'storm-lighthouse', 'throne-hall', 'arcane-observatory', 'autumn-village', 'teal', 'rose', 'amber-dusk', 'moonlit', 'emerald-mist', 'twilight', 'ash', 'copper', 'ocean', 'aurora', 'crimson-night', 'ivory-dawn', 'lavender'].map((id) => [id, pretty(id)]);
// 'glass-blue' -> 'Glass Blue'
function pretty(s) { return s.split('-').map((w) => w[0].toUpperCase() + w.slice(1)).join(' '); }

// Color scheme, display and background: shown at once, remembered on this device, saved to the account.
export default function LookSettings() {
    const queryClient = useQueryClient();
    const pick = (field, storageKey, attr) => async (e) => {
        const next = e.target.value;
        document.documentElement.setAttribute(attr, next);
        localStorage.setItem(storageKey, next);
        await api('/api/profile', { method: 'PUT', body: { [field]: next } });
        queryClient.invalidateQueries({ queryKey: keys.profile });
    };

    const select = (id, label, list, storageKey, fallback, onChange) => (
        <article className={styles.profileTile}>
            <label className={styles.tileLabel} htmlFor={id}>{label}</label>
            <select className={styles.tileValue} id={id} defaultValue={localStorage.getItem(storageKey) || fallback} onChange={onChange}>
                {list.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
            </select>
        </article>
    );

    return (
        <section className={styles.group} aria-label="Look">
            <h3 className={styles.title}>Look</h3>
            {select('theme-select', 'Color scheme', THEMES, 'siteTheme', 'default', pick('site_theme', 'siteTheme', 'data-theme'))}
            {select('display-select', 'Display', DISPLAYS, 'siteDisplay', 'standard', pick('site_display', 'siteDisplay', 'data-display'))}
            {select('background-select', 'Background', BACKGROUNDS, 'siteBackground', 'default', pick('site_background', 'siteBackground', 'data-background'))}
        </section>
    );
}