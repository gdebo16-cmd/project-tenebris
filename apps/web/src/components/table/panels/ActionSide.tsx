// What the token can attack with, beside the board (turn economy E3/E4): opened by Attack on its card (ActionBlock.tsx).
import { type Token, type Turns } from '../../../features/table/hooks/tableQueries.ts'
import { type Acting } from '../../../features/table/hooks/tableTypes.ts'
import { ActionBlock } from './ActionBlock.tsx'
import { HudIcon } from '../hud/HudIcon.tsx'
import hud from '../../../styles/components/table/hud/Hud.module.css'
import styles from '../../../styles/components/table/panels/ActionSide.module.css'

export function ActionSide({ campId, token, turns, acting, setActing, onClose, dm }: {
    campId: string; token: Token; turns: Turns | null; dm: boolean;
    acting: Acting | null; setActing: (a: Acting | null) => void; onClose: () => void;
}) {
    return (
        <aside className={`${hud.glass} ${styles.side}`} aria-label={`${token.name}: attack with`}>
            <div className={styles.head}>
                <h2 className={styles.title}>Attack with</h2>
                <button type="button" className={`${hud.iconBtn} ${hud.small}`} aria-label="Close the attack list" title="Close" onClick={onClose}><HudIcon name="close" size={16} /></button>
            </div>
            <ActionBlock campId={campId} token={token} turns={turns} acting={acting} setActing={setActing} dm={dm} />
        </aside>
    );
}
