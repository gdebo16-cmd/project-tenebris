// The phone remote's aim (step 20 P4, spec docs/specs/phone-controller.md): while a player steps through targets with
// their phone's pad (after Attack or Help), every board at the table, the TV too, puts a red ring under the creature
// they're on, so they can look up at the TV, not down at the phone. The server passes the phone's 'aim' news on
// (POST /api/tokens/:id/aim, attackController.js); a target of null, or the attack declared, takes the ring away.
import { useEffect, useMemo, useState } from 'react';
import { type Token } from '../../../../features/table/hooks/tableQueries.ts';
import socket from '../../../../utils/socket.js';
import { hexToWorld, liftOf } from '../ground/TableScenery.tsx';
import { TurnRing } from './BoardMoments.tsx';

type Aim = { tokenId: number; targetTokenId: number | null };

export function AimRing({ tokens, heights }: { tokens: Token[]; heights: Record<string, number> }) {
    const [aims, setAims] = useState<Map<number, number>>(new Map());    // the aiming token -> its target
    useEffect(() => {
        const onAim = ({ tokenId, targetTokenId }: Aim) => setAims((old) => {
            const next = new Map(old);
            if (targetTokenId == null) next.delete(tokenId); else next.set(tokenId, targetTokenId);
            return next;
        });
        const onDeclared = ({ attackerTokenId }: { attackerTokenId: number }) => setAims((old) => {
            if (!old.has(attackerTokenId)) return old;
            const next = new Map(old);
            next.delete(attackerTokenId);
            return next;
        });
        socket.on('aim', onAim);
        socket.on('attack-declared', onDeclared);
        return () => { socket.off('aim', onAim); socket.off('attack-declared', onDeclared); };
    }, []);

    // where each target stands (one ring per target, even if two players aim at it)
    const spots = useMemo(() => {
        const ids = new Set(aims.values());
        return tokens.filter((t) => ids.has(t.id)).map((t) => {
            const [x, , z] = hexToWorld(t, 1);
            return { id: t.id, at: [x, 0.1 + liftOf(heights, t), z] as [number, number, number] };
        });
    }, [aims, tokens, heights]);

    return <>{spots.map((s) => <TurnRing key={s.id} at={s.at} who={s.id} aim />)}</>;
}
