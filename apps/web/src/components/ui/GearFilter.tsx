// The one search and filter for armour, weapons and items (rules: @tenebris/rules/gearFilter).
// A search box, then the type, the tier and the sort. The type and tier choices come from the list itself,
// so it only offers what's there; the tier picker hides when everything is one tier (the character form).
import { gearOptions, type GearFilter as Filter, type GearKind, type GearRow, type GearSort } from '@tenebris/rules/gearFilter';
import styles from '../../styles/components/ui/GearFilter.module.css';

const NOUN: Record<GearKind, string> = { armor: 'armour', weapon: 'weapons', item: 'items' };

type Props = {
    kind: GearKind;
    rows: readonly GearRow[];     // the whole list (for the choices)
    value: Filter;
    onChange: (next: Filter) => void;
    shown?: number;               // how many match, shown as "12 of 40"
};

export default function GearFilter({ kind, rows, value, onChange, shown }: Props) {
    const { types, tiers } = gearOptions(kind, rows);
    const set = (key: keyof Filter) => (e: { target: { value: string } }) => onChange({ ...value, [key]: e.target.value });
    return (
        <div className={styles.filter}>
            <input type="search" className={styles.search} placeholder={`Search ${NOUN[kind]}…`} aria-label={`Search ${NOUN[kind]}`}
                value={value.search} onChange={set('search')} />
            <div className={styles.selects}>
                <select className={styles.select} aria-label={`Type of ${NOUN[kind]}`} value={value.type} onChange={set('type')}>
                    <option value="">All types</option>
                    {types.map((t) => <option key={t} value={t}>{t}</option>)}
                </select>
                {tiers.length > 1 && (
                    <select className={styles.select} aria-label="Tier" value={value.tier} onChange={set('tier')}>
                        <option value="">All tiers</option>
                        {tiers.map((t) => <option key={t} value={t}>{t}</option>)}
                    </select>
                )}
                <select className={styles.select} aria-label={`Sort ${NOUN[kind]}`} value={value.sort}
                    onChange={(e) => onChange({ ...value, sort: e.target.value as GearSort })}>
                    <option value="best">Best first</option>
                    <option value="name">A to Z</option>
                </select>
            </div>
            {shown != null && <span className={styles.count}>{shown} of {rows.length}</span>}
        </div>
    );
}
