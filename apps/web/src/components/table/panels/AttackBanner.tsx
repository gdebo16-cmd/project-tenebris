// Who attacks whom (board actions BA2): a declared attack shows on every board at the table, the TV too ("Pip attacks
// the Bandit"), until it is rolled on the attacker's sheet or cancelled. In the HUD's look, under the turn bar.
import { campOf } from '../../../features/table/hooks/tableQueries.ts'
import { useTableAttacks } from '../../../features/table/hooks/attackQueries.ts'
import { HudIcon } from '../hud/HudIcon.tsx'
import hud from '../../../styles/components/table/hud/Hud.module.css'
import styles from '../../../styles/components/table/hud/AttackBanner.module.css'

export function AttackBanner({ campId }: { campId: string }) {
    const attacks = useTableAttacks(Number(campOf(campId)));
    if (attacks.length === 0) return null;
    return (
        <div className={styles.list} role="status" aria-live="polite">
            {attacks.map((a) => (
                <p key={a.id} className={`${hud.glass} ${styles.banner}`}>
                    <HudIcon name="attack" size={16} /><span><strong>{a.attacker}</strong> attacks <strong>{a.target}</strong></span>
                </p>
            ))}
        </div>
    );
}
