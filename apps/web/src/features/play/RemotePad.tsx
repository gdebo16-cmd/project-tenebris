// The remote's pad (step 20 P3, spec docs/specs/phone-controller.md): six arrows round a hexagon, one per side of a
// flat-top hex (up, up-right, down-right, down, down-left, up-left). One press = one hex. Up is up on the TV right now
// (useTvUp.ts), so the arrows turn with the TV's camera. The server checks each step as it does for the board: whose
// turn it is, movement left, walls, ground costs. The token moves at once and goes back if the server says no
// (useMoveToken). Above the pad: movement left, and the action / bonus / reaction dots (the board's action bar line).
// The middle button (OK) picks a target in P4; until then it does nothing.
import type { CSSProperties } from 'react';
import { padSteps } from '@tenebris/rules/board';
import { type Token, type Turns, useMoveToken, useTokenActions } from '../table/hooks/tableQueries.ts';
import { turnBudgetOf } from '../table/hooks/turnBudget.ts';
import { messageOf } from '../sheets/sheetTools.ts';
import styles from '../../styles/features/play/RemotePad.module.css';

const ARROWS = ['Up', 'Up right', 'Down right', 'Down', 'Down left', 'Up left'];   // clockwise from the top

export function RemotePad({ campId, token, turns, up, setMessage }: {
    campId: string;
    token: Token | null;           // this character's token (null: not on the board yet)
    turns: Turns | null;
    up: number;                    // which hex side is up on the TV
    setMessage: (text: string) => void;
}) {
    const move = useMoveToken(campId);
    const actions = useTokenActions(token?.id ?? null);
    const steps = padSteps(up);

    if (!token) return <p className={styles.status}>Your character isn't on the board yet</p>;
    const b = turnBudgetOf(token, turns, actions.data?.speedFt ?? null);
    const movement = b.counted ? `${b.leftFt ?? '…'} ft left` : b.fight ? 'Not your turn' : 'Free to move';
    // off your turn in a fight the server would say no anyway: the arrows wait (and say why)
    const waiting = b.fight && !b.theirTurn;

    function step(i: number) {
        if (!token || move.isPending) return;          // one step at a time: the next press counts from where it landed
        const s = steps[i];
        setMessage('');
        move.mutate({ tokenId: token.id, q: token.q + s.q, r: token.r + s.r }, { onError: (err) => setMessage(messageOf(err)) });
    }
    const dot = (used: boolean, label: string) => (
        <span className={used ? `${styles.dot} ${styles.spent}` : styles.dot} aria-label={`${label}: ${used ? 'used' : 'ready'}`}>{label}</span>
    );

    return (
        <section className={styles.area} aria-label="Movement">
            <div className={styles.status}>
                <span>{movement}</span>
                {b.counted && <span className={styles.dots}>{dot(b.use.action, 'Action')}{dot(b.use.bonus, 'Bonus')}{dot(b.use.reaction, 'Reaction')}</span>}
            </div>
            <div className={styles.pad} data-up={up}>
                {ARROWS.map((name, i) => (
                    <button key={name} type="button" className={styles.arrow} style={{ '--turn': `${i * 60}deg` } as CSSProperties}
                        disabled={waiting} aria-label={`Move ${name.toLowerCase()}`} onClick={() => step(i)}>
                        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 15l6-6 6 6" /></svg>
                    </button>
                ))}
                <button type="button" className={styles.ok} disabled aria-label="OK">OK</button>
            </div>
        </section>
    );
}
