// The turn bar (Stage 2 polish): portraits across the top of the TV in initiative order, the current one big and lit,
// turning round as the fight goes on. Everyone sees it; it shows names and pictures only (no rolls, no monster HP).
// After the portraits: whoever was added to the fight and is still to roll ("rolling…"), and for the DM, End combat
// (Gabriel, 2026-12-03: "there is no end combat button"; it asks first).
import { useState } from 'react'
import { type Token, type Turns, useFightStep } from '../../../features/table/hooks/tableQueries.ts'
// from the sheets' tools, not the table's: tableUtils.ts brings the 3D engine into every page that uses it
import { messageOf } from '../../../features/sheets/sheetTools.ts'
import styles from '../../../styles/components/table/panels/TurnBar.module.css'

type Entry = Turns['order'][number];

// Which token on the board is this creature (characters by their character, monsters by the campaign's monster)
export function tokenFor(entry: Entry, tokens: Token[]) {
    return tokens.find((t) => entry.kind === 'character' ? t.characterId === entry.id : t.monsterId === entry.id) ?? null;
}

export function TurnBar({ turns, tokens, campId, dm = false, setMessage }: {
    turns: Turns | null; tokens: Token[];
    campId?: string; dm?: boolean;                  // the DM gets End combat
    setMessage?: (m: string) => void;
}) {
    if (!turns || turns.order.length === 0) return null;
    const n = turns.order.length;
    // start the row at whoever's turn it is, then the ones after them, wrapping round
    const rotated = Array.from({ length: n }, (_, i) => turns.order[(turns.turn + i) % n]);
    return (
        <div className={styles.bar} aria-label={`Round ${turns.round}, turn order`}>
            <span className={styles.round}>Round {turns.round}</span>
            <ol className={styles.list}>
                {rotated.map((entry, i) => {
                    const token = tokenFor(entry, tokens);
                    const down = token?.health === 'Down';
                    const cls = [styles.face, i === 0 && styles.current, entry.kind === 'monster' && styles.monster, down && styles.down]
                        .filter(Boolean).join(' ');
                    return (
                        // the key is the creature, so the browser slides each portrait to its new place rather than redrawing
                        <li key={`${entry.kind}:${entry.id}`} className={cls} aria-current={i === 0 ? 'true' : undefined}>
                            {token?.portrait
                                ? <img src={token.portrait} alt="" className={styles.picture} />
                                : <span className={styles.letter} aria-hidden="true">{(entry.name.trim()[0] ?? '?').toUpperCase()}</span>}
                            <span className={styles.name}>{entry.name}</span>
                        </li>
                    );
                })}
                {/* Add to fight: a player's character joins once they roll initiative on their sheet or remote */}
                {(turns.joining ?? []).map((entry) => (
                    <li key={`joining:${entry.kind}:${entry.id}`} className={`${styles.face} ${styles.joining}`} title={`${entry.name} joins once they roll initiative`}>
                        <span className={styles.letter} aria-hidden="true">{(entry.name.trim()[0] ?? '?').toUpperCase()}</span>
                        <span className={styles.name}>{entry.name} · rolling…</span>
                    </li>
                ))}
            </ol>
            {dm && campId && <EndCombat campId={campId} setMessage={setMessage} />}
        </div>
    );
}

// The DM's End combat: asks first (one click on the wrong button shouldn't end a fight), then clears the turn order
function EndCombat({ campId, setMessage }: { campId: string; setMessage?: (m: string) => void }) {
    const step = useFightStep(campId);
    const [asking, setAsking] = useState(false);
    if (!asking) return <button type="button" className={styles.end} onClick={() => setAsking(true)}>End combat</button>;
    return (
        <span className={styles.ask} role="group" aria-label="End the fight?">
            End the fight?
            <button type="button" className={styles.yes} disabled={step.isPending}
                onClick={() => step.mutate({ op: 'clear' }, { onSuccess: () => { setAsking(false); setMessage?.(''); }, onError: (err) => setMessage?.(messageOf(err)) })}>
                End it
            </button>
            <button type="button" className={styles.no} onClick={() => setAsking(false)}>Keep fighting</button>
        </span>
    );
}
