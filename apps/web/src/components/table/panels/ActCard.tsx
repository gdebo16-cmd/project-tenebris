// The selected token's card, over the bottom of the board (turn economy E3, board actions BA1; specs:
// docs/specs/turn-economy.md, docs/specs/board-actions.md). The board does mechanics only: the movement left this turn,
// the marks for the action, bonus action and reaction, and the action choice (ActionChoice.tsx: Attack, Dash, Dodge,
// Disengage, Hide, Search, Help, Use an Object, End turn). A player sees it for their own creature; the DM for any
// token, monsters included (never on the TV's players' view). A character's card links to its full sheet.
import { Link } from 'react-router'
import { type Token, type Turns, useTokenActions } from '../../../features/table/hooks/tableQueries.ts'
import { turnBudgetOf } from '../../../features/table/hooks/turnBudget.ts'
import { type Acting } from '../../../features/table/hooks/tableTypes.ts'
import { ActionChoice } from './ActionChoice.tsx'
import styles from '../../../styles/components/table/panels/SelectedObjectCard.module.css'

export function ActCard({ campId, token, turns, acting, setActing, attackOpen, onAttack, message, setMessage, dm }: {
    campId: string;
    token: Token;
    turns: Turns | null;
    dm: boolean;
    acting: Acting | null;
    setActing: (a: Acting | null) => void;
    attackOpen: boolean;                 // the weapon and spell list is open beside the board
    onAttack: () => void;                // open or close it
    message: string;                     // why the last move or action was refused, if it was
    setMessage: (m: string) => void;
}) {
    const actions = useTokenActions(token.id);
    const b = turnBudgetOf(token, turns, actions.data?.speedFt ?? null);
    const speed = b.speedFt != null ? `${b.speedFt} ft` : '…';

    const movement = b.counted ? `Movement: ${b.leftFt ?? '…'} of ${b.speedFt != null ? b.speedFt * (1 + b.use.dashes) : '…'} ft left`
        : b.fight ? `Not ${token.name}'s turn`
        : `No fight: moves up to ${speed} at a time`;
    const next = acting ? (acting.mode === 'target' ? `${acting.choice.name}: click the target.` : `${acting.choice.name}: click where the ${acting.kind} goes.`)
        : b.fight && !b.theirTurn ? 'It can move and act on its turn.'
        : 'Click a hex to move there.';
    const mark = (used: boolean, label: string) => (
        <span className={used ? styles.used : styles.ready} title={used ? `${label}: used` : `${label}: ready`}>{used ? '○' : '●'} {label}</span>
    );

    return (
        <section className={styles.card} aria-label={`${token.name}'s turn`}>
            <p className={styles.name}><strong>{token.name}</strong>
                {token.kind === 'character' && token.characterId != null && (
                    <> · <Link to={`/characters/${token.characterId}`} target="_blank" rel="noreferrer">Sheet</Link></>
                )}
            </p>
            <p className={styles.name}>{movement}</p>
            {b.counted && (
                <div className={styles.row} aria-label="Used this turn">
                    {mark(b.use.action, 'Action')}{mark(b.use.bonus, 'Bonus')}{mark(b.use.reaction, 'Reaction')}
                    {b.use.dodging && <span className={styles.ready} title="Attacks against it have disadvantage until its next turn">Dodging</span>}
                    {b.use.disengaged && <span className={styles.ready} title="Moving away provokes no opportunity attacks this turn">Disengaged</span>}
                    {token.hidden && <span className={styles.ready} title="Foes can't see it until it attacks, casts or is found. Its first attack has advantage">Hidden</span>}
                    {b.use.helping != null && <span className={styles.ready} title="The next attack on that foe by someone else has advantage">Helping</span>}
                </div>
            )}
            <ActionChoice campId={campId} token={token} turns={turns} acting={acting} setActing={setActing} setMessage={setMessage}
                attackOpen={attackOpen} onAttack={onAttack} dm={dm} />
            <p className={styles.hint}>{next}{acting ? ' Pick it again to cancel.' : ''}</p>
            {message && <p className={styles.error} role="alert">{message}</p>}
        </section>
    );
}
