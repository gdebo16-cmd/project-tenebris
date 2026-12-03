// The remote's pad (step 20, spec docs/specs/phone-controller.md): six arrows round a hexagon, one per side of a
// flat-top hex (up, up-right, down-right, down, down-left, up-left), and OK in the middle.
//   Moving (P3): one press = one hex. Up is up on the TV right now (useTvUp.ts), so the arrows turn with the TV's
//     camera. The server checks each step as it does for the board: whose turn it is, movement left, walls, ground
//     costs. The token moves at once and goes back if the server says no (useMoveToken).
//   Aiming (P4, after Attack or Help: useAim.ts): the arrows step through the targets (the right side and down = next,
//     the others = back), the TV rings the one picked, OK confirms, and the middle line says who it is.
// Above the pad: movement left, and the action / bonus / reaction dots (the board's action bar line).
import type { CSSProperties } from 'react';
import { padSteps } from '@tenebris/rules/board';
import { type Token, type Turns, useMoveToken, useTokenActions } from '../table/hooks/tableQueries.ts';
import { turnBudgetOf } from '../table/hooks/turnBudget.ts';
import { messageOf } from '../sheets/sheetTools.ts';
import styles from '../../styles/features/play/RemotePad.module.css';

const ARROWS = ['Up', 'Up right', 'Down right', 'Down', 'Down left', 'Up left'];   // clockwise from the top
const NEXT = new Set([1, 2, 3]);       // aiming: up-right, down-right and down go to the next target (Gabriel, 2026-12-03)

export type Aiming = { title: string; detail: string; ready: boolean; busy: boolean; step: (by: 1 | -1) => void; ok: () => void };

export function RemotePad({ campId, token, turns, up, aiming, setMessage }: {
    campId: string;
    token: Token | null;           // this character's token (null: not on the board yet)
    turns: Turns | null;
    up: number;                    // which hex side is up on the TV
    aiming: Aiming | null;         // picking a target (null: the arrows move)
    setMessage: (text: string) => void;
}) {
    const move = useMoveToken(campId);
    const actions = useTokenActions(token?.id ?? null);
    const steps = padSteps(up);

    if (!token) return <p className={styles.status}>Your character isn't on the board yet</p>;
    const b = turnBudgetOf(token, turns, actions.data?.speedFt ?? null);
    const movement = b.counted ? `${b.leftFt ?? '…'} ft left` : b.fight ? 'Not your turn' : 'Free to move';
    // off your turn in a fight the server would say no anyway: the arrows wait
    const waiting = !aiming && b.fight && !b.theirTurn;

    function press(i: number) {
        if (aiming) return aiming.step(NEXT.has(i) ? 1 : -1);
        if (!token || move.isPending) return;          // one step at a time: the next press counts from where it landed
        const s = steps[i];
        setMessage('');
        move.mutate({ tokenId: token.id, q: token.q + s.q, r: token.r + s.r }, { onError: (err) => setMessage(messageOf(err)) });
    }
    const dot = (used: boolean, label: string) => (
        <span className={used ? `${styles.dot} ${styles.spent}` : styles.dot} aria-label={`${label}: ${used ? 'used' : 'ready'}`}>{label}</span>
    );

    return (
        <section className={styles.area} aria-label={aiming ? 'Target' : 'Movement'}>
            {aiming ? (
                <div className={`${styles.status} ${styles.aimLine}`} aria-live="polite">
                    <strong>{aiming.title}</strong>
                    <span>{aiming.detail}</span>
                </div>
            ) : (
                <div className={styles.status}>
                    <span>{movement}</span>
                    {b.counted && <span className={styles.dots}>{dot(b.use.action, 'Action')}{dot(b.use.bonus, 'Bonus')}{dot(b.use.reaction, 'Reaction')}</span>}
                </div>
            )}
            <div className={`${styles.pad} ${aiming ? styles.aiming : ''}`} data-up={up}>
                {ARROWS.map((name, i) => (
                    <button key={name} type="button" className={styles.arrow} style={{ '--turn': `${i * 60}deg` } as CSSProperties}
                        disabled={waiting || (!!aiming && !aiming.ready)}
                        aria-label={aiming ? `${NEXT.has(i) ? 'Next' : 'Previous'} target (${name.toLowerCase()})` : `Move ${name.toLowerCase()}`}
                        onClick={() => press(i)}>
                        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 15l6-6 6 6" /></svg>
                    </button>
                ))}
                <button type="button" className={styles.ok} disabled={!aiming || !aiming.ready || aiming.busy} aria-label="OK" onClick={() => aiming?.ok()}>OK</button>
            </div>
        </section>
    );
}
