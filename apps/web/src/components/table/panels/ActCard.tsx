// The action bar (turn economy E3, board actions BA1; specs: docs/specs/turn-economy.md, docs/specs/board-actions.md):
// bottom centre, above the dock, while a token is picked. The board does mechanics only, so it holds one quiet line
// (movement left this turn; the action, bonus action and reaction dots; Dodging and the other marks) and the action
// choice (ActionChoice.tsx). Why a click was refused, and "click the target", show in the HUD's hint line (Toolbar).
// A player sees it for their own creature; the DM for any token, monsters included (never on the TV's players' view).
// The DM window shows the same bar in its side panel (inline).
import { type Token, type Turns, useTokenActions, useScene } from '../../../features/table/hooks/tableQueries.ts'
import { turnBudgetOf } from '../../../features/table/hooks/turnBudget.ts'
import { type Acting } from '../../../features/table/hooks/tableTypes.ts'
import { ActionChoice } from './ActionChoice.tsx'
import hud from '../../../styles/components/table/hud/Hud.module.css'
import styles from '../../../styles/components/table/hud/ActionBar.module.css'

export function ActCard({ campId, token, turns, acting, setActing, attackOpen, onAttack, setMessage, dm, inline = false }: {
    campId: string;
    token: Token;
    turns: Turns | null;
    dm: boolean;
    acting: Acting | null;
    setActing: (a: Acting | null) => void;
    attackOpen: boolean;                 // the weapon and spell list is open beside the board
    onAttack: () => void;                // open or close it
    setMessage: (m: string) => void;     // why the last move or action was refused (shown in the hint line)
    inline?: boolean;                    // in a page's flow (the DM window), not floating over the board
}) {
    const actions = useTokenActions(token.id);
    const scene = useScene(campId);
    const b = turnBudgetOf(token, turns, actions.data?.speedFt ?? null);
    const madOn = b.counted && b.use.madTarget != null ? (scene.data?.tokens.find((t) => t.id === b.use.madTarget)?.name ?? 'the one the wheel chose') : null;

    const movement = b.counted ? `${b.leftFt ?? '…'} ft left`
        : b.fight ? `Not ${token.name}'s turn`
        : 'Free to move';
    const dot = (used: boolean, label: string) => (
        <span className={used ? `${styles.dot} ${styles.spent}` : styles.dot} title={used ? `${label}: used` : `${label}: ready`}>{label}</span>
    );
    const marks = [b.use.dodging && 'Dodging', b.use.disengaged && 'Disengaged', token.hidden && 'Hidden', b.use.helping != null && 'Helping'].filter(Boolean);

    return (
        <section className={inline ? `${hud.glass} ${styles.inline}` : `${hud.glass} ${styles.bar}`} aria-label={`${token.name}'s turn`}>
            <div className={styles.status}>
                <span>{movement}</span>
                {b.counted && <span className={styles.dots}>{dot(b.use.action, 'Action')}{dot(b.use.bonus, 'Bonus')}{dot(b.use.reaction, 'Reaction')}</span>}
                {marks.length > 0 && <span className={styles.mark}>{marks.join(' · ')}</span>}
                {madOn && <span className={styles.mad}>Mad: attacks {madOn}</span>}
            </div>
            <ActionChoice campId={campId} token={token} turns={turns} acting={acting} setActing={setActing} setMessage={setMessage}
                attackOpen={attackOpen} onAttack={onAttack} dm={dm} />
        </section>
    );
}
