// Choosing a monster from the catalog (the DM's Encounter block, the table's summon picker).
// Two lists: a rank filter (Chorus … Origin), and the monsters grouped by faction, weakest first.
// The grouping and order live in the rules (groupCatalog in @tenebris/rules/monster), so every picker agrees.
import { useState } from 'react';
import { MONSTER_RANKS, groupCatalog, rankLabel, type CatalogMonster } from '@tenebris/rules/monster';

type Props = {
    monsters: CatalogMonster[] | undefined;    // the catalog (still loading = undefined)
    value: string;                             // the chosen monster's id, '' = none
    onChange: (id: string) => void;
    placeholder?: string;                      // the empty choice's text
    label?: string;                            // what a screen reader says for the monster list
    selectClassName?: string;                  // each screen keeps its own look
    optionClassName?: string;
};

export function MonsterPicker({ monsters, value, onChange, placeholder = 'Choose a monster…', label = 'Monster', selectClassName, optionClassName }: Props) {
    const [rank, setRank] = useState('');
    const groups = groupCatalog(monsters ?? [], rank);
    return (
        <>
            <select className={selectClassName} value={rank} aria-label="Filter by rank" onChange={(e) => setRank(e.target.value)}>
                <option className={optionClassName} value="">Every rank</option>
                {MONSTER_RANKS.map((r) => <option className={optionClassName} key={r.key} value={r.key}>{r.label} ({r.job})</option>)}
            </select>
            <select className={selectClassName} value={value} aria-label={label} onChange={(e) => onChange(e.target.value)}>
                <option className={optionClassName} value="">{monsters ? placeholder : 'Loading monsters…'}</option>
                {groups.map((g) => (
                    <optgroup key={g.label} label={g.label}>
                        {g.monsters.map((m) => (
                            <option className={optionClassName} key={m.id} value={m.id}>
                                {m.name} ({rankLabel(m.rank)}, threat {m.threat ?? '?'})
                            </option>
                        ))}
                    </optgroup>
                ))}
            </select>
        </>
    );
}
