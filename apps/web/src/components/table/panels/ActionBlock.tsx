// What a creature can attack with (turn economy E4; trimmed by board actions BA1, spec: docs/specs/board-actions.md):
// its weapons and spells, grouped by what they use (the action, the bonus action), and the reactions it has ready
// (shown, never picked: they are offered when their moment comes, E2b). Opened by Attack on the action choice
// (ActionChoice.tsx). Picking one turns the board into "click the target" (or "click where the area goes"); the server
// rolls it and marks the action used. Dash, Dodge and the other action choices are on the card, not here.
// BA2 moves this list to the sheet (the character sheet; the DM's monster sheet).
import { type Token, type Turns, useTokenActions, useScene } from '../../../features/table/hooks/tableQueries.ts'
import { type Acting, SIZE_WORD, SIZES_FT } from '../../../features/table/hooks/tableTypes.ts'
import { turnBudgetOf } from '../../../features/table/hooks/turnBudget.ts'
import { messageOf } from '../../../features/table/hooks/tableUtils.ts'
import { type ActChoice } from '@tenebris/rules/combat'
import { AREA_KINDS } from '@tenebris/rules/sight'
import { titled } from '../toolbar/parts/ToolParts.tsx'
import styles from '../../../styles/components/table/panels/ActionBlock.module.css'

export function ActionBlock({ campId, token, turns, acting, setActing, dm = false }: {
    campId: string; token: Token; turns: Turns | null;
    dm?: boolean;                        // the DM: may act with anything at any time (only its own turn is counted)
    acting: Acting | null; setActing: (a: Acting | null) => void;
}) {
    const { data, error } = useTokenActions(token.id);
    const scene = useScene(campId);
    if (error) return <p className={styles.note}>{messageOf(error)}</p>;
    if (!data) return <p className={styles.note}>Loading…</p>;

    const b = turnBudgetOf(token, turns, data.speedFt);
    const waiting = b.fight && !b.theirTurn && !dm;            // a player off its turn: everything waits (reactions still come)
    // Mad (A2b-5): the wheel chose who it attacks this turn; until it has, the action is kept for that (the server says so too)
    const madOn = b.counted && b.use.madTarget != null ? (scene.data?.tokens.find((t) => t.id === b.use.madTarget)?.name ?? 'the one the wheel chose') : null;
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

    return (
        <div className={styles.block}>
            {waiting && <p className={styles.note}>Not {token.name}'s turn: it acts on its turn.</p>}
            {madOn && <p className={styles.mad}>Mad: its attack this turn must be on {madOn}</p>}
            {group('Action', 'action')}
            {group('Bonus action', 'bonus')}
            {data.reactions.length > 0 && (
                <section className={styles.group} aria-label="Reactions">
                    <h3 className={styles.groupTitle}>Reactions{b.fight && b.use.reaction && <span className={styles.usedTag}>used</span>}</h3>
                    {data.reactions.map((r) => <p key={r.key} className={styles.reaction}>{r.name}{r.level ? ` (level ${r.level})` : ''}</p>)}
                    <p className={styles.note}>You'll be asked when one can be used.</p>
                </section>
            )}
            {data.choices.length === 0 && <p className={styles.note}>Nothing to attack with.</p>}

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
            {acting && <p className={styles.note}>{acting.mode === 'target' ? `${acting.choice.name}: click the target on the board.` : `${acting.choice.name}: click where the ${acting.kind} goes.`} Pick it again to cancel.</p>}
        </div>
    );
}
