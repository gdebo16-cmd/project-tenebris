// Declared attacks (board actions BA2, spec: docs/specs/board-actions.md): Attack on the board, then a click on the
// target, declares the attack (useDeclareAttack); the board shows who attacks whom to everyone (useTableAttacks); the
// attacker's sheet lists what it has to roll (usePendingAttacks) and rolls one through the ordinary act route
// (useRollAttack). The server's side: apps/server/src/controllers/attackController.js.
import { useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import type { ActChoice } from '@tenebris/rules/combat';
import { api } from '../../../api.ts';
import socket from '../../../utils/socket.js';
import type { FeedEntry } from './tableQueries.ts';

export type DeclaredAttack = { id: number; attackerTokenId: number; targetTokenId: number; attacker: string; target: string };
// one the asker has to roll: with where it happens, how far, and what reaches
export type PendingAttack = DeclaredAttack & {
    campaignId: number; characterId: number | null; monsterId: number | null; feet: number; choices: ActChoice[];
};

// Attack on the board puts the board into "click the target" with this choice; the click declares the attack
// (useTableController's clickToken) instead of rolling anything
export const DECLARE: ActChoice = { key: 'declare', name: 'Attack', kind: 'weapon', rangeFt: 0, area: false, heals: false, baseLevel: null,
    detail: 'click the target; the attack is rolled on the sheet', cost: 'action' };

const tableKey = (campaignId: number) => ['attacks', 'table', campaignId] as const;
const PENDING_KEY = ['attacks', 'pending'] as const;

// Any declaration made or cleared: ask for this list again (both lists are small)
function useAttackNews(queryKey: readonly unknown[]) {
    const queryClient = useQueryClient();
    const keyText = JSON.stringify(queryKey);
    useEffect(() => {
        const onNews = () => queryClient.invalidateQueries({ queryKey: JSON.parse(keyText) });
        socket.connect();
        socket.on('attack-declared', onNews);
        socket.on('attack-cleared', onNews);
        return () => { socket.off('attack-declared', onNews); socket.off('attack-cleared', onNews); };
    }, [queryClient, keyText]);
}

// Who attacks whom at this table now (everyone sees it on the board, the TV too)
export function useTableAttacks(campaignId: number) {
    const query = useQuery({
        queryKey: tableKey(campaignId),
        queryFn: () => api<DeclaredAttack[]>(`/api/campaigns/${campaignId}/attacks`),
        enabled: Number.isInteger(campaignId) && campaignId > 0,
    });
    useAttackNews(tableKey(campaignId));
    return query.data ?? [];
}

// The attacks this person declared and still has to roll (their sheet shows them)
export function usePendingAttacks() {
    const query = useQuery({ queryKey: PENDING_KEY, queryFn: () => api<PendingAttack[]>('/api/attacks/pending') });
    useAttackNews(PENDING_KEY);
    return query.data ?? [];
}

export function useDeclareAttack() {
    return useMutation({
        mutationFn: ({ tokenId, target }: { tokenId: number; target: number }) =>
            api<DeclaredAttack>(`/api/tokens/${tokenId}/declare`, { method: 'POST', body: { target } }),
    });
}

export function useCancelAttack() {
    return useMutation({ mutationFn: (id: number) => api<{ ok: true }>(`/api/attacks/${id}`, { method: 'DELETE' }) });
}

// Roll it, from the sheet: the ordinary act (range, sight, edges, reactions, the feed), on the declared target
export function useRollAttack() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ attack, choice }: { attack: PendingAttack; choice: ActChoice }) =>
            api<FeedEntry>(`/api/tokens/${attack.attackerTokenId}/act`, {
                method: 'POST', body: { actionKey: choice.key, target: attack.targetTokenId, castLevel: choice.baseLevel ?? undefined, keepTurns: 0 },
            }),
        onSettled: () => queryClient.invalidateQueries({ queryKey: PENDING_KEY }),
    });
}
