// Add to fight (Gabriel, 2026-12-03: "nor is there a feature that lets you add someone new to the fight"). During a
// fight the DM picks a piece that isn't in it; this card offers to add it. A monster rolls its initiative at once and
// slots into the order; a player's character waits ("rolling…" on the turn bar) until they roll initiative on their
// sheet or remote. Whose turn it is doesn't change. The server: op 'join' (dmController.js).
import { type Token, type Turns, useFightStep } from '../../../features/table/hooks/tableQueries.ts'
import { tokenKey } from '../../../features/table/hooks/turnBudget.ts'
// from the sheets' tools, not the table's: tableUtils.ts brings the 3D engine into every page that uses it
import { messageOf } from '../../../features/sheets/sheetTools.ts'
import { HudIcon } from '../hud/HudIcon.tsx'
import hud from '../../../styles/components/table/hud/Hud.module.css'
import styles from '../../../styles/components/table/panels/AddToFight.module.css'

// Is this piece in the running fight's order (or waiting to roll its way in)?
export function inFight(token: Token, turns: Turns | null): 'in' | 'joining' | 'out' {
    const key = tokenKey(token);
    if (!turns || !key) return 'out';
    if (turns.order.some((e) => `${e.kind}:${e.id}` === key)) return 'in';
    return (turns.joining ?? []).some((e) => `${e.kind}:${e.id}` === key) ? 'joining' : 'out';
}

export function AddToFight({ campId, token, turns, setMessage }: {
    campId: string; token: Token; turns: Turns | null; setMessage: (m: string) => void;
}) {
    const step = useFightStep(campId);
    const key = tokenKey(token);
    const where = inFight(token, turns);
    if (!key || where === 'in') return null;
    return (
        <section className={`${hud.glass} ${styles.card}`} aria-label={`${token.name} and the fight`}>
            {where === 'joining' ? (
                <p className={styles.text}>{token.name} joins the fight once they roll initiative (on their sheet or remote)</p>
            ) : (
                <>
                    <p className={styles.text}>{token.name} isn't in the fight</p>
                    <button type="button" className={styles.add} disabled={step.isPending}
                        onClick={() => step.mutate({ op: 'join', key }, { onSuccess: () => setMessage(''), onError: (err) => setMessage(messageOf(err)) })}>
                        <HudIcon name="add" size={18} />Add to fight
                    </button>
                </>
            )}
        </section>
    );
}
