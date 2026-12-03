// An attack declared on the board, to roll here on the sheet (board actions BA2, spec: docs/specs/board-actions.md).
// The character sheet shows its own character's; the DM sheet shows the DM's (monsters'). One card per attack:
// "Pip attacks the Bandit (20 ft)", the weapons and spells that reach, and Cancel. Picking one rolls it through the
// ordinary act route (range, sight, advantage, reactions, the table's feed); the card then shows what happened.
import { useState } from 'react'
import type { ActChoice } from '@tenebris/rules/combat'
import { usePendingAttacks, useRollAttack, useCancelAttack, type PendingAttack } from '../../features/table/hooks/attackQueries.ts'
// from the sheets' tools, not the table's: tableUtils.ts brings the whole 3D engine into every page's download
import { messageOf } from '../../features/sheets/sheetTools.ts'
import { HudIcon } from '../table/hud/HudIcon.tsx'
import hud from '../../styles/components/table/hud/Hud.module.css'
import styles from '../../styles/components/sheets/PendingAttacks.module.css'
import '../../styles/components/table/hud.css'          // the HUD's colours (this card is drawn in the board's style)

type Rolled = { title: string; lines: string[] };

export function PendingAttacks({ which }: { which: (a: PendingAttack) => boolean }) {
    const pending = usePendingAttacks().filter(which);
    const roll = useRollAttack();
    const cancel = useCancelAttack();
    const [rolled, setRolled] = useState<Rolled | null>(null);
    const [error, setError] = useState('');
    if (pending.length === 0 && !rolled) return null;

    const pick = (attack: PendingAttack, choice: ActChoice) => {
        setError('');
        roll.mutate({ attack, choice }, { onSuccess: (entry) => setRolled({ title: entry.title, lines: entry.lines }), onError: (err) => setError(messageOf(err)) });
    };

    return (
        <aside className={`${hud.glass} ${styles.card}`} aria-label="Attacks to roll">
            {rolled && (
                <section className={styles.attack}>
                    <h2 className={styles.title}>{rolled.title}</h2>
                    {rolled.lines.map((l, i) => <p key={i} className={styles.line}>{l}</p>)}
                    <button type="button" className={styles.quiet} onClick={() => setRolled(null)}>Done</button>
                </section>
            )}
            {pending.map((a) => (
                <section key={a.id} className={styles.attack} aria-label={`${a.attacker} attacks ${a.target}`}>
                    <div className={styles.head}>
                        <h2 className={styles.title}><HudIcon name="attack" size={16} /> {a.attacker} attacks {a.target} <span className={styles.feet}>{a.feet} ft</span></h2>
                        <button type="button" className={`${hud.iconBtn} ${hud.small}`} aria-label={`Cancel ${a.attacker}'s attack`} title="Cancel"
                            disabled={cancel.isPending} onClick={() => cancel.mutate(a.id)}><HudIcon name="close" size={16} /></button>
                    </div>
                    {a.choices.length === 0 && <p className={styles.note}>Nothing {a.attacker} has reaches {a.feet} ft. Cancel, and move closer.</p>}
                    {a.choices.map((c) => (
                        <button key={c.key} type="button" className={styles.choice} disabled={roll.isPending} onClick={() => pick(a, c)}>
                            <strong>{c.name}</strong>
                            <span className={styles.detail}>{c.detail}{c.kind === 'spell' && c.baseLevel ? ` · level ${c.baseLevel}` : ''}{c.cost === 'bonus' ? ' · bonus action' : ''}</span>
                        </button>
                    ))}
                </section>
            ))}
            {error && <p className={styles.error} role="alert">{error}</p>}
        </aside>
    );
}
