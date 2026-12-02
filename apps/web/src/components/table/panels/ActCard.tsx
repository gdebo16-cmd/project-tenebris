// The selected token's card, over the bottom of the board (turn economy E3, spec: docs/specs/turn-economy.md). It holds
// only movement: how much is left this turn, Dash, and marks for the action, bonus action and reaction. Attacks and
// spells are no longer on it: Attack opens the token's action block beside the board (ActionSide.tsx). A character's
// card links to its full sheet. Monsters have no card on the table (the DM moves and acts with them from the DM
// window), so the table never shows a monster's abilities. Play Session only.
import { Link } from 'react-router'
import { type Token, type Turns, useTokenActions, useDash, useScene } from '../../../features/table/hooks/tableQueries.ts'
import { turnBudgetOf } from '../../../features/table/hooks/turnBudget.ts'
import { messageOf } from '../../../features/table/hooks/tableUtils.ts'
import { type Acting } from '../../../features/table/hooks/tableTypes.ts'
import styles from '../../../styles/components/table/panels/SelectedObjectCard.module.css'

export function ActCard({ campId, token, turns, acting, attackOpen, onAttack, message, setMessage }: {
    campId: string;
    token: Token;
    turns: Turns | null;
    acting: Acting | null;
    attackOpen: boolean;                 // its action block is open beside the board
    onAttack: () => void;                // open or close it
    message: string;                     // why the last move or action was refused, if it was
    setMessage: (m: string) => void;
}) {
    const actions = useTokenActions(token.id);
    const dash = useDash(campId);
    const b = turnBudgetOf(token, turns, actions.data?.speedFt ?? null);
    // Mad (A2b-5): who the wheel chose; until it has attacked, the action is kept for that
    const scene = useScene(campId);
    const madOn = b.counted && b.use.madTarget != null ? (scene.data?.tokens.find((t) => t.id === b.use.madTarget)?.name ?? 'the one the wheel chose') : null;
    const madHeld = madOn != null && !b.use.action;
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
            <p className={styles.name}><strong>{token.name}</strong></p>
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
            {madOn && <p className={styles.error}>Mad: its attack this turn must be on {madOn}</p>}
            <div className={styles.row}>
                {b.counted && (
                    <button type="button" className={styles.button} disabled={b.use.action || madHeld || dash.isPending}
                        title={madHeld ? `Mad: the action is the attack on ${madOn}` : b.use.action ? 'The action is already used' : 'Use the action to move another full speed'}
                        onClick={() => dash.mutate(token.id, { onSuccess: () => setMessage(''), onError: (err) => setMessage(messageOf(err)) })}>
                        Dash
                    </button>
                )}
                {actions.data && (
                    <button type="button" className={styles.button} aria-pressed={attackOpen} onClick={onAttack}>Attack</button>
                )}
                {token.kind === 'character' && token.characterId != null && (
                    <Link className={styles.button} to={`/characters/${token.characterId}`} target="_blank" rel="noreferrer">Sheet</Link>
                )}
            </div>
            <p className={styles.hint}>{next}{acting ? ' Pick it again to cancel.' : ''}</p>
            {message && <p className={styles.error} role="alert">{message}</p>}
        </section>
    );
}
