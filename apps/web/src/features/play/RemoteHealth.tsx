// The remote's health (step 20 P2, spec docs/specs/phone-controller.md): the bar with HP / max and the ward, the
// conditions as small notes under it, and Damage / Heal / Ward with an amount (for when the board's rules don't work
// it out for any reason). At 0 HP the bar's place shows the death boxes and the Death roll button (as the sheet's
// health block does, board actions BA6). It changes HP through the same server routes as the sheet.
import { useState } from 'react';
import { lifeOf, DEATH_MARKS_NEEDED, CONDITIONS, CONDITION_WORDS } from '@tenebris/rules/afflictions';
import type { SheetTools } from '../../components/sheets/blocks/SheetContext.tsx';
import styles from '../../styles/features/play/RemoteHealth.module.css';

export function RemoteHealth({ tools }: { tools: SheetTools }) {
    const { creature } = tools;
    const [amount, setAmount] = useState('');
    const { current, max, temp } = creature.hp;
    const percent = max > 0 ? Math.max(0, Math.min(100, Math.round((current / max) * 100))) : 0;
    const level = percent > 50 ? styles.good : percent > 25 ? styles.hurt : styles.low;    // green, amber, red
    const life = lifeOf(creature);
    const n = Number(amount);
    const valid = Number.isInteger(n) && n > 0;

    // the conditions that are on, in words ("Bleeding"), and exhaustion if any
    const notes = CONDITIONS.filter((name) => creature.conditions[name]).map((name) => CONDITION_WORDS[name]);
    if (creature.exhaustion > 0) notes.push(`Exhaustion ${creature.exhaustion}`);

    function apply(action: 'damage' | 'heal' | 'ward') {
        if (!valid) return;
        if (action === 'ward') tools.ward(n);
        else tools.hp(action, n);
        setAmount('');
    }

    return (
        <section className={styles.health} aria-label="Health">
            {life === 'dying' ? (
                // 0 HP: the death rolls in the bar's place
                <div className={styles.death} aria-label="Death rolls">
                    <span className={styles.deathTitle}>Death rolls</span>
                    <Marks count={creature.causes.dying?.successes ?? 0} kind="success" />
                    <Marks count={creature.causes.dying?.failures ?? 0} kind="failure" />
                    <button type="button" className={styles.deathRoll} disabled={tools.busy}
                        onClick={() => tools.run({ path: 'death-roll', body: {} })}>Death roll</button>
                </div>
            ) : (
                <div className={styles.bar} role="meter" aria-valuemin={0} aria-valuemax={max} aria-valuenow={current} aria-label="Health">
                    <div className={`${styles.fill} ${level}`} style={{ width: `${percent}%` }} />
                    <span className={styles.numbers}>
                        {life === 'dead' ? 'Dead' : <>{current} / {max}{temp > 0 && <span className={styles.ward}> +{temp} ward</span>}</>}
                    </span>
                </div>
            )}

            {notes.length > 0 && <p className={styles.notes}>{notes.join(' · ')}</p>}

            <div className={styles.controls}>
                <button type="button" className={`${styles.change} ${styles.damage}`} disabled={!valid} onClick={() => apply('damage')}
                    aria-label="Damage">−</button>
                {/* inputMode: the phone shows its number pad; 16px+ text so iPhones don't zoom in */}
                <input className={styles.amount} type="number" inputMode="numeric" min={1} placeholder="0" value={amount}
                    onChange={(e) => setAmount(e.target.value)} aria-label="Amount" />
                <button type="button" className={`${styles.change} ${styles.heal}`} disabled={!valid} onClick={() => apply('heal')}
                    aria-label="Heal">+</button>
                <button type="button" className={styles.wardBtn} disabled={!valid} onClick={() => apply('ward')}>Ward</button>
            </div>
            {tools.changeError && <p className={styles.error} role="alert">{tools.changeError}</p>}
        </section>
    );
}

// The death roll boxes: how many are checked, in one colour
function Marks({ count, kind }: { count: number; kind: 'success' | 'failure' }) {
    return (
        <span className={styles.marks} aria-label={`${count} of ${DEATH_MARKS_NEEDED} ${kind === 'success' ? 'successes' : 'failures'}`}>
            {Array.from({ length: DEATH_MARKS_NEEDED }, (_, i) => (
                <span key={i} className={`${styles.mark} ${styles[kind]} ${i < count ? styles.checked : ''}`} aria-hidden="true" />
            ))}
        </span>
    );
}
