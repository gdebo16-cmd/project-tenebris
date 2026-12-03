// The action choice (board actions BA1, spec: docs/specs/board-actions.md): what a creature intends to do, picked on the
// board. The same for a player's character and the DM's monster: Attack, Dash, Dodge, Disengage, Hide, Search, Help,
// Use an Object, and End turn on its own turn. Everything else (which weapon or spell, rolls, conditions) is done on
// the sheet. One piece on purpose: the board's card (ActCard.tsx) and the DM window both show it.
// For now Attack still opens the weapon and spell list beside the board (ActionBlock.tsx); BA2 moves that to the sheet.
import { useState } from 'react'
import { type Token, type Turns, useTokenActions, useDash, useDodge, useDisengage, useHide, useSearch, useUseObject, useEndTurn, useScene } from '../../../features/table/hooks/tableQueries.ts'
import { type Acting } from '../../../features/table/hooks/tableTypes.ts'
import { turnBudgetOf, tokenKey } from '../../../features/table/hooks/turnBudget.ts'
import { messageOf } from '../../../features/table/hooks/tableUtils.ts'
import { type ActChoice } from '@tenebris/rules/combat'
import styles from '../../../styles/components/table/panels/SelectedObjectCard.module.css'

// Help is picked like an attack: then the foe next to the helper is clicked on the board
const HELP: ActChoice = { key: 'help', name: 'Help', kind: 'help', rangeFt: 5, area: false, heals: false, baseLevel: null,
    detail: 'the next attack on a foe next to you has advantage', cost: 'action' };

export function ActionChoice({ campId, token, turns, acting, setActing, setMessage, attackOpen, onAttack, dm }: {
    campId: string; token: Token; turns: Turns | null; dm: boolean;
    acting: Acting | null; setActing: (a: Acting | null) => void; setMessage: (m: string) => void;
    attackOpen: boolean; onAttack: () => void;          // the weapon and spell list beside the board (until BA2)
}) {
    const actions = useTokenActions(token.id);
    const dash = useDash(campId);
    const dodge = useDodge(campId);
    const disengage = useDisengage(campId);
    const hide = useHide(campId);
    const search = useSearch(campId);
    const useObject = useUseObject(campId);
    const endTurn = useEndTurn(campId);
    const scene = useScene(campId);
    const [objectWords, setObjectWords] = useState('');
    const b = turnBudgetOf(token, turns, actions.data?.speedFt ?? null);

    // Mad (A2b-5): until it has attacked the one the wheel chose, its action is kept for that attack
    const madOn = b.counted && b.use.madTarget != null ? (scene.data?.tokens.find((t) => t.id === b.use.madTarget)?.name ?? 'the one the wheel chose') : null;
    const madHeld = madOn != null && !b.use.action;
    // Why the action buttons can't be used now ('' when they can). Out of combat they come with BA4 (free roam).
    const why = !b.fight ? 'Out of combat these come in the next steps; Attack and moving work now'
        : !b.theirTurn ? `Not ${token.name}'s turn`
        : madHeld ? `Mad: the action is the attack on ${madOn}`
        : b.use.action ? 'The action is used' : '';
    const done = { onSuccess: () => setMessage(''), onError: (err: unknown) => setMessage(messageOf(err)) };
    const choice = (name: string, title: string, onClick: () => void, pending = false, pressed?: boolean) => (
        <button type="button" className={styles.button} disabled={!!why || pending} title={why || title} aria-pressed={pressed} onClick={onClick}>{name}</button>
    );
    // Attack: a player off its turn waits; the DM may attack with anything at any time (only its own turn is counted)
    const attackWhy = b.fight && !b.theirTurn && !dm ? `Not ${token.name}'s turn` : '';

    return (
        <>
            {madOn && <p className={styles.error}>Mad: its attack this turn must be on {madOn}</p>}
            <div className={styles.row} aria-label="Action">
                <button type="button" className={styles.button} aria-pressed={attackOpen} disabled={!!attackWhy || !actions.data}
                    title={attackWhy || 'Pick what to attack with, then click the target'} onClick={onAttack}>Attack</button>
                {choice('Dash', `Another ${b.speedFt ?? '…'} ft of movement this turn`, () => dash.mutate(token.id, done), dash.isPending)}
                {choice('Dodge', 'Until its next turn: attacks against it have disadvantage', () => dodge.mutate(token.id, done), dodge.isPending)}
                {choice('Disengage', 'For the rest of this turn: moving away provokes no opportunity attacks', () => disengage.mutate(token.id, done), disengage.isPending)}
                {choice('Hide', "Only where no foe can see it: a Stealth roll. Hidden until it attacks, casts or is found", () => hide.mutate(token.id, done), hide.isPending)}
                {choice('Search', 'An Awareness roll to find hidden foes it could see', () => search.mutate(token.id, done), search.isPending)}
                {choice('Help', 'Then click the foe next to it: the next attack on that foe by someone else has advantage',
                    () => setActing(acting?.choice.key === 'help' ? null : { choice: HELP, castLevel: null, mode: 'target', kind: 'circle', sizeFt: 10, keepTurns: 0 }),
                    false, acting?.choice.key === 'help')}
                {choice('Use an Object', 'Uses the action; say what in the box if you like (healing is still done on the sheet)',
                    () => useObject.mutate({ tokenId: token.id, what: objectWords }, { ...done, onSuccess: () => { setObjectWords(''); setMessage(''); } }), useObject.isPending)}
            </div>
            {!why && (
                <input className={styles.words} type="text" maxLength={60} value={objectWords} placeholder="What it uses (optional)"
                    aria-label="What it uses (optional)" onChange={(e) => setObjectWords(e.target.value)} />
            )}
            {b.fight && b.theirTurn && (
                <div className={styles.row}>
                    <button type="button" className={styles.button} disabled={endTurn.isPending}
                        onClick={() => endTurn.mutate(tokenKey(token) ?? '', done)}>End turn</button>
                </div>
            )}
        </>
    );
}
