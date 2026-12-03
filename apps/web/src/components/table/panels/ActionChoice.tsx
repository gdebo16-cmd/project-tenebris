// The action choice (board actions BA1, spec: docs/specs/board-actions.md): what a creature intends to do, picked on the
// board. The same for a player's character and the DM's monster: Attack, Dash, Dodge, Disengage, Hide, Search, Help,
// Use an Object, and End turn on its own turn. Everything else (which weapon or spell, rolls, conditions) is done on
// the sheet. Drawn inside the action bar (ActCard.tsx).
// Attack (BA2): then a click on the target declares the attack; it is rolled on the attacker's sheet (PendingAttacks.tsx).
// While one is declared, Attack shows pressed, and pressing it again cancels it.
import { type Token, type Turns, campOf, useTokenActions, useDash, useDodge, useDisengage, useHide, useSearch, useUseObject, useEndTurn, useScene } from '../../../features/table/hooks/tableQueries.ts'
import { type Acting } from '../../../features/table/hooks/tableTypes.ts'
import { turnBudgetOf, tokenKey } from '../../../features/table/hooks/turnBudget.ts'
// from the sheets' tools, not the table's: tableUtils.ts brings the 3D engine into every page that uses this (the phone remote)
import { messageOf } from '../../../features/sheets/sheetTools.ts'
import { type ActChoice } from '@tenebris/rules/combat'
import { HudIcon, type HudIconName } from '../hud/HudIcon.tsx'
import { DECLARE, useTableAttacks, useCancelAttack } from '../../../features/table/hooks/attackQueries.ts'
import styles from '../../../styles/components/table/hud/ActionBar.module.css'

// Help is picked like an attack: then the foe next to the helper is clicked on the board
const HELP: ActChoice = { key: 'help', name: 'Help', kind: 'help', rangeFt: 5, area: false, heals: false, baseLevel: null,
    detail: 'the next attack on a foe next to you has advantage', cost: 'action' };

export function ActionChoice({ campId, token, turns, acting, setActing, setMessage, dm }: {
    campId: string; token: Token; turns: Turns | null; dm: boolean;
    acting: Acting | null; setActing: (a: Acting | null) => void; setMessage: (m: string) => void;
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
    const declared = useTableAttacks(Number(campOf(campId))).find((a) => a.attackerTokenId === token.id);
    const cancel = useCancelAttack();
    const aiming = acting?.choice.key === DECLARE.key;
    const b = turnBudgetOf(token, turns, actions.data?.speedFt ?? null);

    // Mad (A2b-5): until it has attacked the one the wheel chose, its action is kept for that attack
    const madOn = b.counted && b.use.madTarget != null ? (scene.data?.tokens.find((t) => t.id === b.use.madTarget)?.name ?? 'the one the wheel chose') : null;
    const madHeld = madOn != null && !b.use.action;
    // Why the action buttons can't be used now ('' when they can). Out of combat (BA4) they all work, nothing counted.
    const why = !b.fight ? ''
        : !b.theirTurn ? `Not ${token.name}'s turn`
        : madHeld ? `Mad: the action is the attack on ${madOn}`
        : b.use.action ? 'The action is used' : '';
    const done = { onSuccess: () => setMessage(''), onError: (err: unknown) => setMessage(messageOf(err)) };
    const button = (icon: HudIconName, word: string, title: string, onClick: () => void, { off = why, pending = false, pressed }: { off?: string; pending?: boolean; pressed?: boolean } = {}) => (
        <button type="button" className={styles.act} disabled={!!off || pending} title={off || title} aria-pressed={pressed} onClick={onClick}>
            <HudIcon name={icon} size={20} />{word}
        </button>
    );
    // Attack: a player off its turn waits; the DM may attack with anything at any time (only its own turn is counted)
    const attackOff = b.fight && !b.theirTurn && !dm ? `Not ${token.name}'s turn` : !actions.data ? 'Loading…' : '';

    return (
        <div className={styles.row} aria-label="Action">
            {declared
                ? button('attack', 'Attack', `Attacking ${declared.target}: roll it on the sheet. Press to cancel`, () => cancel.mutate(declared.id, done), { off: '', pressed: true })
                : button('attack', 'Attack', 'Click the target; the attack is rolled on the sheet',
                    () => setActing(aiming ? null : { choice: DECLARE, castLevel: null, mode: 'target', kind: 'circle', sizeFt: 10, keepTurns: 0 }),
                    { off: attackOff, pressed: aiming })}
            {b.fight
                ? button('dash', 'Dash', `Another ${b.speedFt ?? '…'} ft of movement this turn`, () => dash.mutate(token.id, done), { pending: dash.isPending })
                : button('dash', 'Dash', token.running ? 'Running: press to walk again' : 'Out of combat: the piece moves faster',
                    () => dash.mutate(token.id, done), { pending: dash.isPending, pressed: !!token.running })}
            {button('dodge', 'Dodge', 'Until its next turn: attacks against it have disadvantage', () => dodge.mutate(token.id, done), { pending: dodge.isPending })}
            {button('disengage', 'Disengage', 'For the rest of this turn: moving away provokes no opportunity attacks', () => disengage.mutate(token.id, done), { pending: disengage.isPending })}
            {button('hide', 'Hide', b.fight ? 'Only where no foe can see it: a Stealth roll. Hidden until it attacks, casts or is found'
                : dm ? 'Out of combat: it hides (a Stealth roll for Search to beat)' : 'Out of combat: a Stealth roll, and the DM says whether it works',
                () => hide.mutate(token.id, done), { pending: hide.isPending })}
            {button('search', 'Search', 'An Awareness roll to find hidden foes it could see', () => search.mutate(token.id, done), { pending: search.isPending })}
            {button('help', 'Help', 'Then click the foe next to it: the next attack on that foe by someone else has advantage',
                () => setActing(acting?.choice.key === 'help' ? null : { choice: HELP, castLevel: null, mode: 'target', kind: 'circle', sizeFt: 10, keepTurns: 0 }),
                { pressed: acting?.choice.key === 'help' })}
            {button('object', 'Object', 'Use an Object: drink a potion, pull a lever (uses the action; healing is still done on the sheet)',
                () => useObject.mutate({ tokenId: token.id, what: '' }, done), { pending: useObject.isPending })}
            {b.fight && b.theirTurn && (
                <>
                    <span className={styles.divider} aria-hidden="true" />
                    <button type="button" className={`${styles.act} ${styles.end}`} disabled={endTurn.isPending} title="End this turn"
                        onClick={() => endTurn.mutate(tokenKey(token) ?? '', done)}>
                        <HudIcon name="endTurn" size={20} />End turn
                    </button>
                </>
            )}
        </div>
    );
}
