// HP / max, temp HP, a health bar, and Damage / Heal / Ward with an amount (only when you may edit).
// At 0 HP a character's death rolls show here (board actions BA6): 3 green boxes for successes, 3 red for failures,
// checked as they come, and the Death roll button (once a turn in a fight, on its own turn).
import { useState } from 'react';
import { lifeOf, DEATH_MARKS_NEEDED } from '@tenebris/rules/afflictions';
import styles from '../../../styles/components/sheets/blocks/HealthBlock.module.css';
import type { BlockProps } from '../../../features/sheets/types.ts';

type Props = Pick<BlockProps, 'creature' | 'canEdit'> & {
    onHp: (action: 'heal' | 'damage', amount: number) => void;
    onWard: (amount: number) => void;
    onDeathRoll?: () => void;           // a character's death roll (monsters have none: at 0 HP they're down)
    busy?: boolean;
    error?: string;
};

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

export default function HealthBlock({ creature, canEdit, onHp, onWard, onDeathRoll, busy = false, error }: Props) {
    const [amount, setAmount] = useState('');
    const { current, max, temp } = creature.hp;
    const percent = max > 0 ? Math.max(0, Math.min(100, Math.round((current / max) * 100))) : 0;
    // Green above half, amber above a quarter, red below
    const color = percent > 50 ? '#5c9a52' : percent > 25 ? '#d9a13b' : '#c4553f';
    const n = Number(amount);
    const valid = Number.isInteger(n) && n > 0;

    function apply(action: 'heal' | 'damage' | 'ward') {
        if (!valid) return;
        if (action === 'ward') onWard(n);
        else onHp(action, n);
        setAmount('');
    }

    return (
        <section className={styles.block} aria-label="Health">
            <div className={styles.healthblockTitle}>
                <h2 className={styles.titleHealth}>Health</h2>
                <span className={styles.hpValue}>
                    {current} <span className={styles.muted}>/ {max}</span>
                    {temp > 0 && <span className={styles.muted}> +{temp} ward</span>}
                </span>
            </div>
            <div className={styles.bar} role="meter" aria-valuemin={0} aria-valuemax={max} aria-valuenow={current} aria-label="Health">
                <div className={styles.barFill} style={{ width: `${percent}%`, background: color }} />
            </div>
            {onDeathRoll && lifeOf(creature) === 'dying' && (
                <div className={styles.deathRolls} aria-label="Death rolls">
                    <span className={styles.deathTitle}>Death rolls</span>
                    <Marks count={creature.causes.dying?.successes ?? 0} kind="success" />
                    <Marks count={creature.causes.dying?.failures ?? 0} kind="failure" />
                    {canEdit && <button type="button" className={styles.button} disabled={busy} onClick={onDeathRoll}>Death roll</button>}
                </div>
            )}
            {lifeOf(creature) === 'dead' && <p className={styles.dead}>Dead</p>}
            {canEdit && (
                <div className={styles.hpControls}>
                    <label className={styles.amount}>
                        Amount
                        <input className={styles.input} type="number" min={1} value={amount} onChange={(e) => setAmount(e.target.value)} />
                    </label>
                    <button type="button" className={`${styles.button} ${styles.damage}`} disabled={!valid} onClick={() => apply('damage')}>Damage</button>
                    <button type="button" className={`${styles.button} ${styles.heal}`} disabled={!valid} onClick={() => apply('heal')}>Heal</button>
                    <button type="button" className={`${styles.button} ${styles.ward}`} disabled={!valid} onClick={() => apply('ward')}>Ward</button>
                </div>
            )}
            {error && <p className={styles.error} role="alert">{error}</p>}
        </section>
    );
}
