// The DM sheet's "Map" tile (Gabriel, 2026-12-02: "the dm sheet should also have the 2d map as a sheet tile"): the
// board in play, flat, seen from above, with everything only the DM may see (Minimap.tsx). Click a token to show its
// sheet on this page (as "Show" in Party or Encounter does); drag a token to move it. Whose turn it is is ringed.
import { useMemo, useState } from 'react';
import { type Hex } from '@tenebris/rules/board';
import sheet from '../../styles/components/sheets/Sheet.module.css';
import { useScene, useTableSync, useMoveToken, type Token } from '../../features/table/hooks/tableQueries.ts';
// from the sheets' tools, not the table's: tableUtils.ts brings the whole 3D engine into every page's download
import { messageOf } from '../../features/sheets/sheetTools.ts';
import { tokenFor } from '../table/panels/TurnBar.tsx';
import { useDmTools } from './DmContext.tsx';
import { Minimap, type MinimapToken } from './Minimap.tsx';
import map from '../../styles/components/dm/Minimap.module.css';

export function DmMapBlock() {
    const { campaignId, data, monsterId, playerId, pickMonster, pickPlayer } = useDmTools();
    const scene = useScene(campaignId);
    useTableSync(campaignId);                     // the board's changes (moves, hits) come in live
    const move = useMoveToken(campaignId);
    const [message, setMessage] = useState('');
    const board = scene.data;

    // monster HP comes from the DM page's own data (the board only sends a health word for monsters)
    const tokens = useMemo<MinimapToken[]>(() => (board?.tokens ?? []).map((t) => {
        const m = t.monsterId != null ? data.encounter.find((e) => e.id === t.monsterId) : undefined;
        const hp = m?.hp ?? t.hp;
        return { ...t, hpText: hp ? `${hp.current}/${hp.max}` : null };
    }), [board?.tokens, data.encounter]);

    if (!board?.scene) {
        return (
            <section className={sheet.block} aria-label="Map">
                <h2 className={sheet.heading}>Map</h2>
                <span className={sheet.muted}>{scene.error ? messageOf(scene.error) : board ? 'No board is in play yet. Open the table and pick one.' : 'Loading…'}</span>
            </section>
        );
    }
    const turns = board.turns;
    const current = turns && turns.order.length > 0 ? tokenFor(turns.order[turns.turn % turns.order.length], board.tokens) : null;
    const shown = tokens.find((t) => (t.monsterId != null && t.monsterId === monsterId) || (t.characterId != null && t.characterId === playerId));
    const show = (t: Token) => {
        if (t.monsterId != null) pickMonster(t.monsterId);
        else if (t.characterId != null) pickPlayer(t.characterId);
    };
    const drag = (t: Token, to: Hex) => move.mutate({ tokenId: t.id, q: to.q, r: to.r },
        { onSuccess: () => setMessage(''), onError: (err) => setMessage(messageOf(err)) });

    return (
        <section className={`${sheet.block} ${map.tile}`} aria-label="Map">
            <h2 className={sheet.heading}>Map</h2>
            <div className={map.fit}><Minimap look={board.scene.look} terrain={board.scene.terrain} features={board.scene.features} tokens={tokens} fog={board.fog}
                selectedId={shown?.id ?? null} currentId={current?.id ?? null} onToken={show} onHex={() => {}} onDrag={drag} /></div>
            {message && <span className={sheet.muted} role="alert">{message}</span>}
        </section>
    );
}
