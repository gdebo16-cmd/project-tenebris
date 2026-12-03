// The remote's pad (step 20, spec docs/specs/phone-controller.md): a hexagon-shaped trackpad (useTrackpad.ts).
//   Moving: hold your thumb toward a side and the piece walks that way, one hex at a time, while you hold. Up is up on
//     the TV right now (useTvUp.ts), so the sides turn with the TV's camera. The server checks each step as it does for
//     the board: whose turn it is, movement left, walls, ground costs. The token moves at once and goes back if the
//     server says no (useMoveToken). A short buzz on each step (Android).
//   Aiming (after Attack or Help: useAim.ts): a swipe steps through the targets (right / down = next, left / up = back),
//     the TV rings the one picked, a tap is OK; the line above says who it is.
// Faint marks show the six sides; the one being held lights up. Above the pad: movement left, and the action / bonus /
// reaction dots (the board's action bar line).
import type { CSSProperties } from 'react';
import { padSteps } from '@tenebris/rules/board';
import { type Token, type Turns, useMoveToken, useTokenActions } from '../table/hooks/tableQueries.ts';
import { turnBudgetOf } from '../table/hooks/turnBudget.ts';
import { messageOf } from '../sheets/sheetTools.ts';
import { useTrackpad } from './useTrackpad.ts';
import styles from '../../styles/features/play/RemotePad.module.css';

const NEXT = new Set([1, 2, 3]);       // aiming: a swipe up-right, down-right or down goes to the next target (Gabriel, 2026-12-03)

export type Aiming = { title: string; detail: string; ready: boolean; busy: boolean; step: (by: 1 | -1) => void; ok: () => void };

export function RemotePad({ campId, token, turns, up, aiming, setMessage }: {
    campId: string;
    token: Token | null;           // this character's token (null: not on the board yet)
    turns: Turns | null;
    up: number;                    // which hex side is up on the TV
    aiming: Aiming | null;         // picking a target (null: the pad moves)
    setMessage: (text: string) => void;
}) {
    const move = useMoveToken(campId);
    const actions = useTokenActions(token?.id ?? null);
    const steps = padSteps(up);
    const b = token ? turnBudgetOf(token, turns, actions.data?.speedFt ?? null) : null;
    // off your turn in a fight the server would say no anyway: the pad waits
    const waiting = !aiming && !!b && b.fight && !b.theirTurn;

    const pad = useTrackpad({
        mode: !token || waiting ? 'off' : aiming ? 'aim' : 'move',
        // one hex toward the held side; the next waits for this answer, so it counts from where the piece landed
        onStep: (side) => {
            if (!token) return Promise.resolve(false);
            const s = steps[side];
            setMessage('');
            return move.mutateAsync({ tokenId: token.id, q: token.q + s.q, r: token.r + s.r })
                .then(() => { navigator.vibrate?.(8); return true; }, (err) => { setMessage(messageOf(err)); return false; });
        },
        onSwipe: (side) => aiming?.step(NEXT.has(side) ? 1 : -1),
        onTap: () => { if (aiming?.ready && !aiming.busy) aiming.ok(); },
    });

    if (!token || !b) return <p className={styles.status}>Your character isn't on the board yet</p>;
    const movement = b.counted ? `${b.leftFt ?? '…'} ft left` : b.fight ? 'Not your turn' : 'Free to move';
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
            <div className={`${styles.pad} ${aiming ? styles.aiming : ''} ${waiting ? styles.waiting : ''}`} data-up={up}
                role="application" aria-label={aiming ? 'Trackpad: swipe for the next target, tap to pick' : 'Trackpad: hold toward a side to walk'}
                {...pad.handlers}>
                {[0, 1, 2, 3, 4, 5].map((i) => (
                    <span key={i} aria-hidden="true" className={`${styles.mark} ${pad.held === i ? styles.markOn : ''}`}
                        style={{ '--turn': `${i * 60}deg` } as CSSProperties}>
                        <svg viewBox="0 0 24 24"><path d="M6 15l6-6 6 6" /></svg>
                    </span>
                ))}
                <span className={styles.middle} aria-hidden="true">{aiming ? 'OK' : ''}</span>
            </div>
        </section>
    );
}
