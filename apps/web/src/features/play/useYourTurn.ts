// Whose turn it is, for the remote's top line (step 20 P4). When this character's turn starts, the phone buzzes where it
// can (Android; iPhones can't vibrate from a web page), and the top line turns amber on every phone (Gabriel, 2026-12-03).
import { useEffect, useRef } from 'react';
import { type Turns } from '../table/hooks/tableQueries.ts';

export function useYourTurn(turns: Turns | null, characterId: number) {
    const now = turns && turns.order.length > 0 ? turns.order[turns.turn] : null;
    const yours = !!now && now.kind === 'character' && now.id === characterId;
    // the turn's own key: a new round with the same creature is a new turn too
    const turnKey = now ? `${turns!.round}:${turns!.turn}` : '';

    const buzzed = useRef('');
    useEffect(() => {
        if (!yours || buzzed.current === turnKey) return;
        buzzed.current = turnKey;
        navigator.vibrate?.([120, 80, 120]);
    }, [yours, turnKey]);

    return { yours, whose: now?.name ?? null, fight: !!now };
}
