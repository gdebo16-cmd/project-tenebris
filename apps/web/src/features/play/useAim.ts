// Picking a target on the phone remote (step 20 P4, spec docs/specs/phone-controller.md). Attack or Help turns the pad
// into target mode: the arrows step through the creatures in reach, nearest first (foes before friends), and every
// board at the table rings the one picked (POST /api/tokens/:id/aim -> AimRing.tsx on the TV). OK then:
//   Attack -> declares the attack (as a click on the board does, BA2); the attack card opens to pick what to use
//   Help   -> helps against that foe (the act route, as the board does)
// "In reach": for Attack, as far as the furthest weapon or spell aimed at one creature reaches; for Help, next to you.
import { useEffect, useMemo, useRef, useState } from 'react';
import { distance, FEET_PER_HEX } from '@tenebris/rules/board';
import { api } from '../../api.ts';
import { type Token, useTableAct, useTokenActions } from '../table/hooks/tableQueries.ts';
import { useDeclareAttack } from '../table/hooks/attackQueries.ts';
import { messageOf } from '../sheets/sheetTools.ts';

export type AimKind = 'attack' | 'help';
export type Target = { token: Token; feet: number };

const isFoe = (t: Token) => t.kind === 'monster' || (t.kind === 'summon' && t.ownerId == null);

export function useAim(campId: string, me: Token | null, tokens: Token[], setMessage: (text: string) => void) {
    const [aim, setAim] = useState<{ kind: AimKind; index: number } | null>(null);
    const actions = useTokenActions(me?.id ?? null);
    const declare = useDeclareAttack();
    const tableAct = useTableAct(campId);

    // the furthest a weapon or spell aimed at one creature reaches (null: not loaded yet, so everyone counts)
    const reachFt = useMemo(() => {
        const ranges = (actions.data?.choices ?? []).filter((c) => (c.kind === 'weapon' || c.kind === 'spell') && !c.area && !c.heals).map((c) => c.rangeFt);
        return actions.data ? Math.max(0, ...ranges) : null;
    }, [actions.data]);

    const targets = useMemo<Target[]>(() => {
        if (!me || !aim) return [];
        const near = tokens.filter((t) => t.id !== me.id).map((t) => ({ token: t, feet: distance(me, t) * FEET_PER_HEX }));
        const inReach = aim.kind === 'help'
            ? near.filter((n) => n.feet <= FEET_PER_HEX && isFoe(n.token))
            : near.filter((n) => reachFt == null || n.feet <= reachFt);
        return inReach.sort((a, b) => Number(isFoe(b.token)) - Number(isFoe(a.token)) || a.feet - b.feet || a.token.name.localeCompare(b.token.name));
    }, [me, tokens, aim, reachFt]);
    const picked = aim && targets.length ? targets[((aim.index % targets.length) + targets.length) % targets.length] : null;

    // tell the table who's picked (and nobody, when aiming stops); only when it changes
    const told = useRef<number | null>(null);
    const pickedId = picked?.token.id ?? null;
    useEffect(() => {
        if (!me || pickedId === told.current) return;
        told.current = pickedId;
        api(`/api/tokens/${me.id}/aim`, { method: 'POST', body: { target: pickedId } }).catch(() => {});   // only news: a miss is fine
    }, [me, pickedId]);

    return {
        aim,
        picked,
        count: targets.length,
        busy: declare.isPending || tableAct.isPending,
        start(kind: AimKind) {
            setMessage('');
            setAim({ kind, index: 0 });
        },
        stop() { setAim(null); },
        step(by: 1 | -1) { setAim((a) => (a ? { ...a, index: a.index + by } : a)); },
        // OK: declare the attack, or help
        confirm() {
            if (!me || !aim || !picked) return;
            const done = { onSuccess: () => setAim(null), onError: (err: unknown) => setMessage(messageOf(err)) };
            if (aim.kind === 'attack') declare.mutate({ tokenId: me.id, target: picked.token.id }, done);
            else tableAct.mutate({ tokenId: me.id, actionKey: 'help', target: picked.token.id }, done);
        },
    };
}
