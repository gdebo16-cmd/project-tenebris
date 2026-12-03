// Initiate combat (board actions BA3, spec: docs/specs/board-actions.md). Gabriel (2026-12-02): a button on the board
// for the DM; monsters' initiative is rolled at once, each player rolls theirs on their own sheet (its Initiative tile)
// and the lineup fills in as they do; an x takes out anyone not taking part; the DM presses Start, and the turn bar
// takes over. Everyone sees the lineup (the TV too); only the DM gets the x, Start and the button.
import { useMutation } from '@tanstack/react-query'
import { api } from '../../../api.ts'
import { type Turns, campOf } from '../../../features/table/hooks/tableQueries.ts'
import { messageOf } from '../../../features/table/hooks/tableUtils.ts'
import { HudIcon } from '../hud/HudIcon.tsx'
import hud from '../../../styles/components/table/hud/Hud.module.css'
import styles from '../../../styles/components/table/hud/CombatSetup.module.css'

// The DM's lineup steps; the new turn order comes to every board as 'turns'
function useLineupStep(campId: string) {
    return useMutation({
        mutationFn: (body: { op: 'lineup' | 'out' | 'start' | 'clear'; key?: string }) =>
            api<unknown>(`/api/campaigns/${campOf(campId)}/initiative`, { method: 'POST', body }),
    });
}

export function CombatSetup({ campId, turns, isDm, tv, setMessage }: {
    campId: string; turns: Turns | null; isDm: boolean; tv: boolean; setMessage: (m: string) => void;
}) {
    const step = useLineupStep(campId);
    const done = { onSuccess: () => setMessage(''), onError: (err: unknown) => setMessage(messageOf(err)) };
    const lineup = turns?.lineup;
    const fighting = !!turns && turns.order.length > 0;
    const dm = isDm && !tv;

    // no fight and no lineup: the DM's button
    if (!fighting && !lineup) {
        if (!dm) return null;
        return (
            <button type="button" className={`${hud.glass} ${styles.start}`} disabled={step.isPending} onClick={() => step.mutate({ op: 'lineup' }, done)}>
                <HudIcon name="attack" size={18} />Initiate combat
            </button>
        );
    }
    if (!lineup) return null;

    const waiting = lineup.filter((e) => !e.out && !e.rolled).length;
    return (
        <section className={`${hud.glass} ${styles.lineup}`} aria-label="Initiative lineup">
            <h2 className={styles.title}>Roll initiative{waiting > 0 ? <span className={styles.waiting}>{waiting} still to roll on their sheet</span> : null}</h2>
            <ul className={styles.list}>
                {lineup.map((e) => {
                    const key = `${e.kind}:${e.id}`;
                    return (
                        <li key={key} className={e.out ? `${styles.entry} ${styles.out}` : styles.entry}>
                            <span className={styles.name}>{e.name}</span>
                            <span className={styles.roll}>{e.out ? 'not taking part' : e.roll != null ? e.roll : e.rolled ? 'rolled' : 'rolling…'}</span>
                            {dm && (
                                <button type="button" className={`${hud.iconBtn} ${hud.small}`} disabled={step.isPending}
                                    aria-label={e.out ? `Put ${e.name} back in` : `Take ${e.name} out of the fight`} title={e.out ? 'Put back in' : 'Not taking part'}
                                    onClick={() => step.mutate({ op: 'out', key }, done)}>
                                    <HudIcon name={e.out ? 'add' : 'close'} size={15} />
                                </button>
                            )}
                        </li>
                    );
                })}
            </ul>
            {dm && (
                <div className={styles.buttons}>
                    <button type="button" className={styles.quiet} disabled={step.isPending} onClick={() => step.mutate({ op: 'clear' }, done)}>Cancel</button>
                    <button type="button" className={styles.go} disabled={step.isPending}
                        title={waiting > 0 ? 'Anyone who hasn\'t rolled is rolled for' : 'Begin round 1'} onClick={() => step.mutate({ op: 'start' }, done)}>Start</button>
                </div>
            )}
        </section>
    );
}
