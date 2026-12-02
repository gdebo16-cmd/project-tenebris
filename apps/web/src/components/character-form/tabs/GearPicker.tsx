// One gear list on the form's Gear tab (weapon, armour or items): the shared search and filter (GearFilter), then
// the matching gear as chips grouped by type. Tap a chip to pick it. Weapon and armour pick one; items pick many.
import { useState, type ReactNode } from 'react';
import { filterGear, EMPTY_GEAR_FILTER, type GearKind, type GearRow } from '@tenebris/rules/gearFilter';
import GearFilter from '../../ui/GearFilter.tsx';
import styles from '../../../styles/components/character-form/tabs/GearTab.module.css';

export type PickRow = GearRow & { id: number; proficient?: boolean };

type Props = {
    kind: GearKind;
    title: string;
    rows: PickRow[];
    picked: number[];
    onPick: (id: number) => void;
    note?: ReactNode;       // under the title, e.g. "Not proficient"
};

export default function GearPicker({ kind, title, rows, picked, onPick, note }: Props) {
    const [filter, setFilter] = useState(EMPTY_GEAR_FILTER);
    const groups = filterGear(kind, rows, filter);
    const shown = groups.reduce((n, [, list]) => n + list.length, 0);
    return (
        <div className={styles.field}>
            <span className={styles.fieldLabel}>{title}</span>
            {note}
            <GearFilter kind={kind} rows={rows} value={filter} onChange={setFilter} shown={shown} />
            <div className={styles.itemChips} role="group" aria-label={title}>
                {shown === 0 && <span className={styles.note}>Nothing matches.</span>}
                {groups.map(([type, list]) => (
                    <div key={type} className={styles.chipGroup}>
                        <h3 className={styles.groupTitle}>{type}</h3>
                        {list.map((row) => {
                            const on = picked.includes(row.id);
                            return (
                                <button key={row.id} type="button" className={on ? styles.itemOn : styles.item} aria-pressed={on}
                                    title={row.description ?? undefined} onClick={() => onPick(row.id)}>
                                    {row.name}{row.proficient === false ? ' ✗' : ''}
                                </button>
                            );
                        })}
                    </div>
                ))}
            </div>
        </div>
    );
}
