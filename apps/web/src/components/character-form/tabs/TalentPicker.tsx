// The talent picks on the Role tab (rules: @tenebris/rules/talents, spec docs/specs/talents.md).
// One row per pick the character's level has opened. A row shows its talent; "Choose" or "Change" opens that
// pick's list, with a search box. The lists come from talentChoices, the same rule the server's save check uses.
// A finished character (retrain) fills new picks freely but swaps only one saved pick per level (checkTalentSwap).
import { useState } from 'react';
import { changedTalentSlots, keepTalentsUpTo, slotLabel, talentChoiceEntries, talentChoices, talentPicksFrom, talentSlots, talentTags, isTalentKey, type Talent, type TalentSlot } from '@tenebris/rules/talents';
import type { TalentPool } from '@tenebris/rules/characterOptions';
import styles from '../../../styles/components/character-form/tabs/TalentPicker.module.css';

type Picks = Record<string, string[]>;
// For a finished character: its saved picks, and whether this level's swap is already used
export type Retrain = { saved: Record<string, string>; swapUsed: boolean };
type Props = { pool: TalentPool; picks: Picks; onChange: (next: Picks) => void; retrain?: Retrain | null };

export default function TalentPicker({ pool, picks, onChange, retrain = null }: Props) {
    const [openSlot, setOpenSlot] = useState<string | null>(null);
    const [search, setSearch] = useState('');

    const { roleKey, callingKey, level } = pool;
    const chosen = talentPicksFrom(picks);
    const slots = talentSlots(pool.pool, roleKey, callingKey, level, chosen);
    if (slots.length === 0) return null;

    // Save one pick. Picks that no longer fit (Second Style swapped away closes its extra pick) are dropped.
    function choose(slot: TalentSlot, talent: Talent) {
        const kept = keepTalentsUpTo(pool.pool, roleKey, callingKey, level, { ...chosen, [slot.id]: talent.key });
        const others = Object.fromEntries(Object.entries(picks).filter(([key]) => !isTalentKey(key)));
        onChange({ ...others, ...talentChoiceEntries(kept) });
        setOpenSlot(null);
        setSearch('');
    }

    function toggle(slotId: string) {
        setOpenSlot((open) => (open === slotId ? null : slotId));
        setSearch('');
    }

    // Retraining: which saved picks this save changes, and whether a saved pick may still be changed
    const changed = retrain ? changedTalentSlots(retrain.saved, chosen, slots) : [];
    const locked = (slotId: string) => !!retrain && !!retrain.saved[slotId] && !changed.includes(slotId)
        && (changed.length > 0 || retrain.swapUsed);
    const swapNote = !retrain ? null
        : changed.length > 0 ? 'You are swapping one earlier talent. The others stay as they are until your next level.'
            : retrain.swapUsed ? 'You already swapped a talent at this level. The next swap comes with your next level.'
                : 'New picks are free. You may also swap one earlier talent at this level.';

    const filled = slots.filter((s) => chosen[s.id]).length;
    return (
        <div className={styles.picker}>
            <p className={styles.count}>{filled} of {slots.length} chosen</p>
            {swapNote && <p className={styles.note}>{swapNote}</p>}
            <ol className={styles.slots}>
                {slots.map((slot) => {
                    const current = pool.pool.find((t) => t.key === chosen[slot.id]);
                    const open = openSlot === slot.id;
                    return (
                        <li key={slot.id} className={styles.slot}>
                            <div className={styles.slotHead}>
                                <div>
                                    <p className={styles.slotLabel}>{slotLabel(slot, roleKey)}</p>
                                    {current ? <p className={styles.slotPick}>{current.name}</p> : <p className={styles.slotEmpty}>Not chosen yet</p>}
                                </div>
                                <button type="button" className={styles.slotButton} aria-expanded={open} disabled={locked(slot.id)} onClick={() => toggle(slot.id)}>
                                    {locked(slot.id) ? 'Locked' : open ? 'Close' : current ? 'Change' : 'Choose'}
                                </button>
                            </div>
                            {open && (
                                <ChoiceList choices={talentChoices(pool.pool, slot, chosen, level)} currentKey={current?.key ?? null}
                                    search={search} onSearch={setSearch} onPick={(t) => choose(slot, t)} />
                            )}
                        </li>
                    );
                })}
            </ol>
        </div>
    );
}

type ListProps = {
    choices: Talent[];
    currentKey: string | null;
    search: string;
    onSearch: (s: string) => void;
    onPick: (t: Talent) => void;
};

// One pick's list: a search box (when the list is long), then each talent with its text, its tier and its tags
function ChoiceList({ choices, currentKey, search, onSearch, onPick }: ListProps) {
    const words = search.trim().toLowerCase();
    const shown = words ? choices.filter((t) => `${t.name} ${t.text}`.toLowerCase().includes(words)) : choices;
    return (
        <div className={styles.choices}>
            {choices.length > 5 && (
                <input type="search" className={styles.search} placeholder="Search talents…" aria-label="Search talents"
                    value={search} onChange={(e) => onSearch(e.target.value)} />
            )}
            {shown.length === 0 && <p className={styles.slotEmpty}>Nothing matches.</p>}
            <ul className={styles.choiceList}>
                {shown.map((t) => (
                    <li key={t.key}>
                        <button type="button" className={t.key === currentKey ? styles.choiceSelected : styles.choice}
                            aria-pressed={t.key === currentKey} onClick={() => onPick(t)}>
                            <span className={styles.choiceName}>{t.name}</span>
                            {t.pool === 'talent' && <span className={styles.tag}>from level {t.level}</span>}
                            {talentTags(t).map((tag) => <span key={tag} className={styles.tag}>{tag}</span>)}
                            <span className={styles.choiceText}>{t.text}</span>
                        </button>
                    </li>
                ))}
            </ul>
        </div>
    );
}
