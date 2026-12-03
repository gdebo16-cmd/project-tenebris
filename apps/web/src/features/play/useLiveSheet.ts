// Keeps the remote's character up to date while it's open (step 20 P2). The remote listens to the table's live news
// (useTableSync, the same as the board): whenever this character's token changes its HP or conditions (a hit on the
// board, the DM's skull, a change on the sheet, which the server also tells the tables about), the remote reloads the
// character's sheet. A character not on the board yet gets no news: the sheet still reloads when the phone wakes up.
import { useEffect, useRef } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { useScene, useTableSync } from '../table/hooks/tableQueries.ts';

export function useLiveSheet(campId: string, characterId: number) {
    const queryClient = useQueryClient();
    useTableSync(campId);
    const scene = useScene(campId);
    const token = scene.data?.tokens.find((t) => t.characterId === characterId);
    // one string that changes whenever the token's health or conditions do
    const signature = token ? `${token.hp?.current}/${token.hp?.max}/${token.hp?.temp}|${token.conditions.join(',')}` : '';
    const last = useRef(signature);

    useEffect(() => {
        if (signature === last.current) return;
        const first = last.current === '';      // the board just loaded: the sheet is already fresh
        last.current = signature;
        if (!first) queryClient.invalidateQueries({ queryKey: ['sheet', 'character', String(characterId)] });
    }, [signature, characterId, queryClient]);

    return scene;
}
