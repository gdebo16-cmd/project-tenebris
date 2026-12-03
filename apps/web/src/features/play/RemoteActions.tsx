// The board's actions on the phone remote (step 20 P4, spec docs/specs/phone-controller.md): the same action choice as
// the board's action bar (ActionChoice.tsx: Attack, Dash, Dodge, Disengage, Hide, Search, Help, Object, and End turn
// on your turn), so the rules and the server routes are one and the same. The only difference: on the board, Attack
// and Help wait for a click on the target; here they switch the pad to aiming (useAim.ts), and pressing them again
// stops it.
import { ActionChoice } from '../../components/table/panels/ActionChoice.tsx';
import { type Token, type Turns } from '../table/hooks/tableQueries.ts';
import { type Acting } from '../table/hooks/tableTypes.ts';
import { DECLARE } from '../table/hooks/attackQueries.ts';
import { type AimKind } from './useAim.ts';
import '../../styles/components/table/hud.css';            // the HUD's colours (the action choice is drawn in the board's style)
import styles from '../../styles/features/play/RemoteActions.module.css';

// what ActionChoice shows as pressed while aiming (Attack, or Help)
const aimingAs = (kind: AimKind): Acting => ({
    choice: kind === 'attack' ? DECLARE : { ...DECLARE, key: 'help', name: 'Help' },
    castLevel: null, mode: 'target', kind: 'circle', sizeFt: 10, keepTurns: 0,
});

export function RemoteActions({ campId, token, turns, aiming, start, stop, setMessage }: {
    campId: string;
    token: Token;
    turns: Turns | null;
    aiming: AimKind | null;
    start: (kind: AimKind) => void;
    stop: () => void;
    setMessage: (text: string) => void;
}) {
    // ActionChoice asks for "click the target" (Attack or Help) or for nothing (pressed again): aim with the pad instead
    const setActing = (a: Acting | null) => {
        if (!a) return stop();
        start(a.choice.key === DECLARE.key ? 'attack' : 'help');
    };
    return (
        <div className={styles.actions}>
            <ActionChoice campId={campId} token={token} turns={turns} dm={false}
                acting={aiming ? aimingAs(aiming) : null} setActing={setActing} setMessage={setMessage} />
        </div>
    );
}
