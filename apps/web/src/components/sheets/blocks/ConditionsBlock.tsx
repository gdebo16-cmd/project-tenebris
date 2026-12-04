// Afflictions as chips, each as wide as its name (lit when on): tap to toggle when you may edit. They wrap onto as many
// lines as the block needs, so a name is never cut short. Exhaustion is a small stepper on the title line.
// Others only see the afflictions that are on.
import styles from '../../../styles/components/sheets/blocks/ConditionsBlock.module.css';
import type { BlockProps } from '../../../features/sheets/types.ts';

// The 12 conditions (characters.conditions keys) and the exhaustion cap come from the rules, which the server checks too
import { CONDITIONS, MAX_EXHAUSTION } from '@tenebris/rules/sheetState';
const label = (name: string) => name[0].toUpperCase() + name.slice(1);

type Props = Pick<BlockProps, 'creature' | 'canEdit'> & {
    onChange: (patch: { conditions?: Record<string, boolean>; exhaustion?: number }) => void;
};

export default function ConditionsBlock({ creature, canEdit, onChange }: Props) {
    const on = creature.conditions;
    const shown = canEdit ? CONDITIONS : CONDITIONS.filter((name) => on[name]);
    const tired = creature.exhaustion > 0;
    return (
        <section className={styles.block} aria-label="Conditions">
            <div className={styles.head}>
                <h2 className={styles.title}>Afflictions</h2>
                {/* exhaustion: "Exhaustion 1 / 8", then − and + (just the level for those who can't change it) */}
                <div className={`${styles.exhaustion} ${tired ? styles.exhaustionOn : ''}`} role="group" aria-label="Exhaustion">
                    <span className={styles.exhaustionLabel}>Exhaustion</span>{' '}
                    <span className={styles.exhaustionValue}>{creature.exhaustion} / {MAX_EXHAUSTION}</span>
                    {canEdit && (
                        <button type="button" className={styles.step} aria-label="Less exhaustion" disabled={creature.exhaustion <= 0}
                            onClick={() => onChange({ exhaustion: creature.exhaustion - 1 })}>−</button>
                    )}
                    {canEdit && (
                        <button type="button" className={styles.step} aria-label="More exhaustion" disabled={creature.exhaustion >= MAX_EXHAUSTION}
                            onClick={() => onChange({ exhaustion: creature.exhaustion + 1 })}>+</button>
                    )}
                </div>
            </div>
            {shown.length === 0 && <span className={styles.muted}>None</span>}
            <div className={styles.chips}>
                {shown.map((name) => (
                    <button key={name} type="button" disabled={!canEdit} aria-pressed={!!on[name]}
                        title={on[name] && creature.causes?.[name]?.name ? `Caused by ${creature.causes[name].name}` : undefined}
                        className={`${styles.chip} ${on[name] ? styles.chipOn : ''}`}
                        onClick={() => onChange({ conditions: { [name]: !on[name] } })}>
                        {label(name)}
                    </button>
                ))}
            </div>
        </section>
    );
}
