// Role, calling, species and gift features, with their dice and uses per rest, then the picked talents.
// Use (only when you may edit) asks the server to spend one use and roll the feature's dice;
// the uses left come back with the sheet. A short or long rest gives them back.
// A talent with uses is also a feature row (key "talent-<key>", talents.ts talentFeatures), so its Use button works the same way.
import { talentTags } from '@tenebris/rules/talents';
import type { CreatureFeature } from '@tenebris/rules/creature';
import styles from '../../../styles/components/sheets/blocks/FeaturesBlock.module.css';
import panelCss from '../../../styles/components/sheets/blocks/ActionPanel.module.css';
import type { BlockProps } from '../../../features/sheets/types.ts';

type Props = Pick<BlockProps, 'creature' | 'canEdit'> & { onUse: (featureKey: string) => void };

export default function FeaturesBlock({ creature, canEdit, onUse }: Props) {
    // a monster's legendary actions have their own block (LegendaryBlock); talents are listed under Talents
    const features = creature.features.filter((f) => f.action_type !== 'legendary' && f.source !== 'talent');
    const talentRow = (key: string) => creature.features.find((f) => f.key === `talent-${key}`);
    return (
        <section className={styles.block} aria-label="Features">
            <h2 className={`${styles.heading} ${panelCss.title}`}>Features</h2>
            {features.length === 0 && <span className={styles.muted}>No features with actions yet.</span>}
            {features.map((f) => (
                <FeatureRow key={f.key} name={f.name} feature={f} canEdit={canEdit} onUse={onUse}
                    info={[f.action_type, f.diceNow].filter(Boolean).join(' · ')}
                    text={typeof f.description === 'string' ? f.description : null} />
            ))}

            {creature.talents.length > 0 && (
                <>
                    <h2 className={`${styles.heading} ${panelCss.title}`}>Talents</h2>
                    {creature.talents.map((t) => (
                        <FeatureRow key={t.key} name={t.name} feature={talentRow(t.key)} canEdit={canEdit} onUse={onUse}
                            info={talentTags(t).filter((tag) => !tag.includes(' rest')).join(' · ')} text={t.text} />
                    ))}
                </>
            )}
        </section>
    );
}

type RowProps = {
    name: string;
    feature: CreatureFeature | undefined;   // the row with uses and dice, if it has any
    info: string;
    text: string | null;
    canEdit: boolean;
    onUse: (featureKey: string) => void;
};

// One feature or talent: its name, a short line (action, dice, uses left), its text, and a Use button
function FeatureRow({ name, feature, info, text, canEdit, onUse }: RowProps) {
    const uses = feature?.perRest ?? null;
    const canUse = canEdit && !!feature && (uses != null || feature.diceNow != null);
    const line = [info, uses ? `${uses.left}/${uses.max} uses left · back on a ${uses.rest} rest` : null].filter(Boolean).join(' · ');
    return (
        <div className={`${styles.row} ${panelCss.row}`}>
            <div className={styles.rowText}>
                <span className={`${styles.rowName} ${panelCss.name}`}>{name}</span>
                {line && <div className={styles.muted}>{line}</div>}
                {text && <div className={styles.muted}>{text}</div>}
            </div>
            {canUse && (
                <div className={`${styles.rowButtons} ${panelCss.buttons}`}>
                    <button type="button" className={`${styles.button} ${styles.primary}`} disabled={uses != null && uses.left <= 0}
                        aria-label={`Use ${name}`} onClick={() => onUse(feature.key)}>
                        {uses != null && uses.left <= 0 ? `Used (${uses.rest} rest)` : 'Use'}
                    </button>
                </div>
            )}
        </div>
    );
}
