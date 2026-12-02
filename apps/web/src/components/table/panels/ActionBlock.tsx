// A token's action block (turn economy E4, spec: docs/specs/turn-economy.md): what it can do this turn, grouped the way
// the character sheet groups it, by what it uses: the action (attacks, spells, Dash, Dodge, Help), the bonus action, and the
// reactions it has ready (shown, never picked: they are offered when their moment comes, E2b). In a fight, on its
// turn, what's already used is greyed out. Picking an attack or a spell turns the board into "click the target" (or
// "click where the area goes"); the server rolls it and marks the action used.
// One piece on purpose: the table shows it beside the board (ActionSide.tsx), the DM window beside the minimap, and the
// phone remote (Stage 4) will show the same thing.
import { useState } from 'react'
import { type Token, type Turns, useTokenActions, useDash, useDodge, useDisengage, useHide, useSearch, useUseObject, useConditionRoll, useAddAffliction, useScene } from '../../../features/table/hooks/tableQueries.ts'
import { CONDITIONS, CONDITION_WORDS } from '@tenebris/rules/afflictions'
import { type Acting, SIZE_WORD, SIZES_FT } from '../../../features/table/hooks/tableTypes.ts'
import { turnBudgetOf } from '../../../features/table/hooks/turnBudget.ts'
import { messageOf } from '../../../features/table/hooks/tableUtils.ts'
import { type ActChoice } from '@tenebris/rules/combat'
import { AREA_KINDS } from '@tenebris/rules/sight'
import { titled } from '../toolbar/parts/ToolParts.tsx'
import styles from '../../../styles/components/table/panels/ActionBlock.module.css'

export function ActionBlock({ campId, token, turns, acting, setActing, setMessage, dm = false }: {
    campId: string; token: Token; turns: Turns | null;
    dm?: boolean;                        // the DM: may act with anything at any time (only its own turn is counted)
    acting: Acting | null; setActing: (a: Acting | null) => void;
    setMessage: (m: string) => void;
}) {
    const { data, error } = useTokenActions(token.id);
    const dash = useDash(campId);
    const dodge = useDodge(campId);
    const disengage = useDisengage(campId);
    const hide = useHide(campId);
    const search = useSearch(campId);
    const useObject = useUseObject(campId);
    const [objectWords, setObjectWords] = useState('');
    const conditionRoll = useConditionRoll(campId);
    const addAffliction = useAddAffliction(campId);
    const scene = useScene(campId);
    const [affliction, setAffliction] = useState<string>(CONDITIONS[0]);
    const [causedBy, setCausedBy] = useState<string>('');
    if (error) return <p className={styles.note}>{messageOf(error)}</p>;
    if (!data) return <p className={styles.note}>Loading…</p>;

    const b = turnBudgetOf(token, turns, data.speedFt);
    const waiting = b.fight && !b.theirTurn && !dm;            // a player off its turn: everything waits (reactions still come)
    // Mad (A2b-5): the wheel chose who it attacks this turn; until it has, the action is kept for that (the server says so too)
    const madOn = b.counted && b.use.madTarget != null ? (scene.data?.tokens.find((t) => t.id === b.use.madTarget)?.name ?? 'the one the wheel chose') : null;
    const madHeld = madOn != null && !b.use.action;
    const spent = (cost: 'action' | 'bonus') => b.counted && b.use[cost];
    const pick = (c: ActChoice) => setActing(acting?.choice.key === c.key ? null
        : { choice: c, castLevel: c.baseLevel, mode: 'target', kind: 'circle', sizeFt: 10, keepTurns: 0 });
    const left = (level: number) => (data.slots[level - 1] ?? 0) - Number(data.usedSlots[level] ?? 0);
    const levels = acting?.choice.kind === 'spell' && acting.choice.baseLevel
        ? Array.from({ length: 10 - acting.choice.baseLevel }, (_, i) => acting.choice.baseLevel! + i).filter((l) => (data.slots[l - 1] ?? 0) > 0)
        : [];

    const button = (c: ActChoice) => {
        const used = spent(c.cost) || waiting;
        const on = acting?.choice.key === c.key;
        return (
            <button key={c.key} type="button" className={on ? `${styles.item} ${styles.on}` : styles.item} aria-pressed={on} disabled={used}
                title={used ? (waiting ? 'Not its turn' : `The ${c.cost === 'bonus' ? 'bonus action' : 'action'} is used`) : `${c.detail} · ${c.rangeFt ? `${c.rangeFt} ft` : 'self'}`}
                onClick={() => pick(c)}>
                <strong>{c.name}</strong>
                <span className={styles.detail}>{c.detail}{c.rangeFt ? ` · ${c.rangeFt} ft` : ''}{c.kind === 'spell' && c.baseLevel ? ` · level ${c.baseLevel}` : ''}</span>
            </button>
        );
    };
    const group = (title: string, cost: 'action' | 'bonus', extra?: React.ReactNode) => {
        const list = data.choices.filter((c) => c.cost === cost);
        if (list.length === 0 && !extra) return null;
        return (
            <section className={styles.group} aria-label={title}>
                <h3 className={styles.groupTitle}>{title}{spent(cost) && <span className={styles.usedTag}>used</span>}</h3>
                {list.map(button)}
                {extra}
            </section>
        );
    };

    // Dash, Dodge, Disengage, Hide, Search and Help: only in a fight, on its turn (each uses the action)
    const done = { onSuccess: () => setMessage(''), onError: (err: unknown) => setMessage(messageOf(err)) };
    // one of the buttons that use the action: greyed out when the action is used, or while Mad holds it for its attack
    const actionButton = (name: string, detail: string, why: string, mutation: { isPending: boolean; mutate: (tokenId: number, options: typeof done) => void }) => (
        <button type="button" className={styles.item} disabled={b.use.action || madHeld || mutation.isPending}
            title={madHeld ? `Mad: the action is the attack on ${madOn}` : b.use.action ? 'The action is used' : why}
            onClick={() => mutation.mutate(token.id, done)}>
            <strong>{name}</strong>
            <span className={styles.detail}>{detail}</span>
        </button>
    );
    const helpChoice: ActChoice = { key: 'help', name: 'Help', kind: 'help', rangeFt: 5, area: false, heals: false, baseLevel: null,
        detail: 'the next attack on a foe next to you has advantage', cost: 'action' };
    const turnActs = b.counted && (
        <>
            {actionButton('Dash', `another ${data.speedFt} ft of movement this turn`, 'Move another full speed this turn', dash)}
            {actionButton(`Dodge${b.use.dodging ? ' (dodging)' : ''}`, 'attacks against it have disadvantage until its next turn',
                'Until its next turn: attacks against it have disadvantage', dodge)}
            {actionButton(`Disengage${b.use.disengaged ? ' (disengaged)' : ''}`, 'move away this turn without opportunity attacks',
                'For the rest of this turn: moving away provokes no opportunity attacks', disengage)}
            {actionButton(`Hide${token.hidden ? ' (hidden)' : ''}`, 'a Stealth roll, out of every foe\'s sight; its next attack has advantage',
                'Only where no foe can see it. Hidden until it attacks, casts or is found', hide)}
            {actionButton('Search', 'an Awareness roll to find hidden foes', 'Find hidden foes it could see', search)}
            {actionButton('Use an Object', objectWords ? `"${objectWords}"` : 'drink a potion, pull a lever, open a door',
                'Uses the action; say what below if you like (healing is still done on the sheet)',
                { isPending: useObject.isPending, mutate: (tokenId, options) => useObject.mutate({ tokenId, what: objectWords },
                    { ...options, onSuccess: () => { setObjectWords(''); options.onSuccess(); } }) })}
            <input className={styles.objectWords} type="text" maxLength={60} value={objectWords} placeholder="What it uses (optional)"
                aria-label="What it uses (optional)" onChange={(e) => setObjectWords(e.target.value)} />
            {!madHeld && button(helpChoice)}
        </>
    );

    // the conditions' buttons (A2b-2): what they use, greyed out when it's gone
    const rollButtons = (data.conditionRolls ?? []).map((r) => {
        const onceDone = r.key === 'death' ? b.use.deathRolled : b.use.bleedSaved;      // once a turn, in a fight
        const used = waiting || (r.cost === 'action' ? spent('action') || madHeld : !b.counted || !!onceDone);
        return (
            <button key={r.key} type="button" className={styles.item} disabled={used || conditionRoll.isPending}
                title={used ? (waiting ? 'Not its turn' : r.cost === 'action' ? 'The action is used' : 'Once a turn, in a fight') : r.detail}
                onClick={() => conditionRoll.mutate({ tokenId: token.id, roll: r.key }, done)}>
                <strong>{r.name}</strong>
                <span className={styles.detail}>{r.detail}{r.cost === 'action' ? ' · uses the action' : ''}</span>
            </button>
        );
    });
    const others = (scene.data?.tokens ?? []).filter((t) => t.id !== token.id);

    return (
        <div className={styles.block}>
            {waiting && <p className={styles.note}>Not {token.name}'s turn: it acts on its turn.</p>}
            {madOn && <p className={styles.mad}>Mad: its attack this turn must be on {madOn}</p>}
            {rollButtons.length > 0 && (
                <section className={styles.group} aria-label="Afflictions">
                    <h3 className={styles.groupTitle}>Afflictions</h3>
                    {rollButtons}
                </section>
            )}
            {group('Action', 'action', turnActs)}
            {group('Bonus action', 'bonus')}
            {data.reactions.length > 0 && (
                <section className={styles.group} aria-label="Reactions">
                    <h3 className={styles.groupTitle}>Reactions{b.fight && b.use.reaction && <span className={styles.usedTag}>used</span>}</h3>
                    {data.reactions.map((r) => <p key={r.key} className={styles.reaction}>{r.name}{r.level ? ` (level ${r.level})` : ''}</p>)}
                    <p className={styles.note}>You'll be asked when one can be used.</p>
                </section>
            )}
            {data.choices.length === 0 && !turnActs && <p className={styles.note}>Nothing to act with.</p>}

            {/* a spell picked: its level, and one target or an area */}
            {acting && acting.choice.kind === 'spell' && (
                <section className={styles.group} aria-label={`${acting.choice.name}: how`}>
                    <h3 className={styles.groupTitle}>{acting.choice.name}</h3>
                    <div className={styles.row}>
                        {levels.length > 0 && (
                            <label className={styles.field}>Level{' '}
                                <select value={acting.castLevel ?? ''} onChange={(e) => setActing({ ...acting, castLevel: Number(e.target.value) })}>
                                    {levels.map((l) => <option key={l} value={l}>{l} ({left(l)} left)</option>)}
                                </select>
                            </label>
                        )}
                        {(['target', 'area'] as const).map((m) => (
                            <button key={m} type="button" aria-pressed={acting.mode === m} className={acting.mode === m ? `${styles.chip} ${styles.on}` : styles.chip}
                                onClick={() => setActing({ ...acting, mode: m })}>{m === 'target' ? 'One target' : 'Area'}</button>
                        ))}
                    </div>
                    {acting.mode === 'area' && (
                        <div className={styles.row}>
                            {AREA_KINDS.map((k) => (
                                <button key={k} type="button" aria-pressed={acting.kind === k} className={acting.kind === k ? `${styles.chip} ${styles.on}` : styles.chip}
                                    onClick={() => setActing({ ...acting, kind: k })}>{titled(k)}</button>
                            ))}
                            <label className={styles.field}>{SIZE_WORD[acting.kind]}{' '}
                                <select value={acting.sizeFt} onChange={(e) => setActing({ ...acting, sizeFt: Number(e.target.value) })}>
                                    {SIZES_FT.map((f) => <option key={f} value={f}>{f} ft</option>)}
                                </select>
                            </label>
                            <label className={styles.field}>Stays{' '}
                                <input type="number" min={0} max={100} value={acting.keepTurns} className={styles.number}
                                    onChange={(e) => setActing({ ...acting, keepTurns: Math.max(0, Math.min(100, Number(e.target.value) || 0)) })} /> turns
                            </label>
                        </div>
                    )}
                </section>
            )}
            {/* the DM: put an affliction on this creature, with who caused it (their DC is what it rolls against) */}
            {dm && (
                <section className={styles.group} aria-label="Add affliction">
                    <h3 className={styles.groupTitle}>Add affliction</h3>
                    <div className={styles.row}>
                        <label className={styles.field}>Affliction{' '}
                            <select value={affliction} onChange={(e) => setAffliction(e.target.value)}>
                                {CONDITIONS.map((c) => <option key={c} value={c}>{CONDITION_WORDS[c]}</option>)}
                            </select>
                        </label>
                        <label className={styles.field}>Caused by{' '}
                            <select value={causedBy} onChange={(e) => setCausedBy(e.target.value)}>
                                <option value="">Nobody (DC 10)</option>
                                {others.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
                            </select>
                        </label>
                        <button type="button" className={styles.chip} disabled={addAffliction.isPending}
                            onClick={() => addAffliction.mutate({ tokenId: token.id, condition: affliction, by: causedBy ? Number(causedBy) : null }, done)}>
                            Add
                        </button>
                    </div>
                </section>
            )}
            {acting && <p className={styles.note}>{acting.mode === 'target' ? `${acting.choice.name}: click the target on the board.` : `${acting.choice.name}: click where the ${acting.kind} goes.`} Pick it again to cancel.</p>}
        </div>
    );
}
