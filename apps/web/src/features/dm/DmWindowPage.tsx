// The DM window (turn economy E5, spec items 8–10): opened from the board's "DM sheet" button, in a window of its own
// (the laptop screen, while the board is on the TV). It has what the table never shows: the minimap of everything,
// monster HP and abilities. Pick a token on the minimap; a monster's (or anyone's) action block opens beside it; pick
// an attack, then click its target on the minimap. Drag tokens to move them; Dash and the turn order are here too.
// It talks to the server like any screen (the live socket keeps it up to date): the board and this window never
// need to talk to each other.
import { useEffect, useMemo, useState } from 'react'
import { useParams, Link } from 'react-router'
import { useQueryClient } from '@tanstack/react-query'
import { type Hex } from '@tenebris/rules/board'
import { useScene, useTableSync, useMoveToken, useTableAct, useTableFeed, type Token } from '../table/hooks/tableQueries.ts'
import { type Acting } from '../table/hooks/tableTypes.ts'
import { messageOf } from '../table/hooks/tableUtils.ts'
import { tokenFor } from '../../components/table/panels/TurnBar.tsx'
import { useDmPage, useDmChange, dmKey } from './dmQueries.ts'
import { Minimap, type MinimapToken } from '../../components/dm/Minimap.tsx'
import { ActionBlock } from '../../components/table/panels/ActionBlock.tsx'
import { ActCard } from '../../components/table/panels/ActCard.tsx'
import '../../styles/components/table/hud.css'
import { AfflictionAdd } from '../../components/dm/AfflictionAdd.tsx'
import { ReactionAsk, ReactionWait } from '../../components/table/panels/ReactionAsk.tsx'
import { MadnessWheel } from '../../components/table/panels/MadnessWheel.tsx'
import styles from '../../styles/features/dm/DmWindow.module.css'

export default function DmWindowPage() {
    const { campId = '' } = useParams();
    const scene = useScene(campId);
    useTableSync(campId);                                          // joins the campaign (and, as the DM, its DM room)
    const dm = useDmPage(campId);
    const change = useDmChange(campId);
    const move = useMoveToken(campId);
    const act = useTableAct(campId);
    const feed = useTableFeed(campId);
    const queryClient = useQueryClient();
    const [selected, setSelected] = useState<number | null>(null);
    const [acting, setActing] = useState<Acting | null>(null);
    const [attackOpen, setAttackOpen] = useState(false);          // the weapon and spell list, under Attack (BA1)
    const [message, setMessage] = useState('');

    const data = scene.data;
    // monster HP lives on the DM page's data; refresh it whenever the board changes (a hit, a heal)
    useEffect(() => { queryClient.invalidateQueries({ queryKey: dmKey(campId) }); }, [data?.tokens, campId, queryClient]);
    useEffect(() => { setActing(null); setAttackOpen(false); }, [selected]);

    const tokens = useMemo<MinimapToken[]>(() => (data?.tokens ?? []).map((t) => {
        const m = t.monsterId != null ? dm.data?.encounter.find((e) => e.id === t.monsterId) : undefined;
        const hp = m?.hp ?? t.hp;
        return { ...t, hpText: hp ? `${hp.current}/${hp.max}` : null };
    }), [data?.tokens, dm.data?.encounter]);

    if (scene.error) return <p className={styles.note}>{messageOf(scene.error)}</p>;
    if (!data) return <p className={styles.note}>Loading…</p>;
    if (!data.isDm) return <p className={styles.note}>Only the DM can open the DM window.</p>;
    if (!data.scene) return <p className={styles.note}>No board is in play yet. Open the table and pick one.</p>;

    const turns = data.turns;
    const current = turns && turns.order.length > 0 ? tokenFor(turns.order[turns.turn % turns.order.length], data.tokens) : null;
    const selectedToken = data.tokens.find((t) => t.id === selected) ?? null;
    const monster = selectedToken?.monsterId != null ? dm.data?.encounter.find((e) => e.id === selectedToken.monsterId) : undefined;
    const done = { onSuccess: () => setMessage(''), onError: (err: unknown) => setMessage(messageOf(err)) };

    const onToken = (t: Token) => {
        if (acting && selectedToken && acting.mode === 'target') {
            return act.mutate({ tokenId: selectedToken.id, actionKey: acting.choice.key, castLevel: acting.castLevel ?? undefined, target: t.id, keepTurns: 0 },
                { onSuccess: () => { setActing(null); setMessage(''); }, onError: (err) => setMessage(messageOf(err)) });
        }
        if (acting && acting.mode === 'area') return onHex(t);
        setSelected(t.id === selected ? null : t.id);
    };
    const onHex = (h: Hex) => {
        if (!selectedToken) return;
        if (acting && acting.mode === 'area') {
            return act.mutate({ tokenId: selectedToken.id, actionKey: acting.choice.key, castLevel: acting.castLevel ?? undefined,
                area: { kind: acting.kind, at: { q: h.q, r: h.r }, sizeFt: acting.sizeFt }, keepTurns: acting.keepTurns },
                { onSuccess: () => { setActing(null); setMessage(''); }, onError: (err) => setMessage(messageOf(err)) });
        }
        if (!acting) move.mutate({ tokenId: selectedToken.id, q: h.q, r: h.r }, done);
    };

    const hint = acting ? (acting.mode === 'target' ? `${acting.choice.name}: click the target on the map.` : `${acting.choice.name}: click where the ${acting.kind} goes.`)
        : selectedToken ? 'Click a hex (or drag the token) to move it.' : 'Click a token to pick it. Drag one to move it.';

    return (
        <div className={styles.page}>
            <header className={styles.top}>
                <h1 className={styles.title}>{dm.data?.campaign.name ?? 'DM window'}</h1>
                {turns && turns.order.length > 0 ? (
                    <span className={styles.turn}>Round {turns.round} · {turns.order[turns.turn]?.name}'s turn</span>
                ) : <span className={styles.turn}>No fight</span>}
                <button type="button" className={styles.button} disabled={change.initiative.isPending}
                    onClick={() => change.initiative.mutate(turns ? 'next' : 'roll', { onError: (err) => setMessage(messageOf(err)) })}>
                    {turns ? 'Next turn' : 'Roll initiative'}
                </button>
                {turns && <button type="button" className={styles.button} onClick={() => change.initiative.mutate('clear')}>End fight</button>}
                <Link className={styles.link} to={`/campaign/${campId}/dm`} target="_blank" rel="noreferrer">Full DM page</Link>
            </header>

            <main className={styles.body}>
                <section className={styles.mapBox} aria-label="Minimap">
                    <Minimap look={data.scene.look} terrain={data.scene.terrain} features={data.scene.features} tokens={tokens} fog={data.fog}
                        selectedId={selected} currentId={current?.id ?? null} onToken={onToken} onHex={onHex}
                        onDrag={(t, to) => move.mutate({ tokenId: t.id, q: to.q, r: to.r }, done)} />
                    <p className={styles.hint}>{hint}</p>
                    {message && <p className={styles.error} role="alert">{message}</p>}
                </section>

                <aside className={styles.side}>
                    {selectedToken ? (
                        <>
                            <h2 className={styles.name}>{selectedToken.name}</h2>
                            {monster && (
                                <p className={styles.stats}>
                                    HP {monster.hp.current}/{monster.hp.max}{monster.hp.temp ? ` (+${monster.hp.temp})` : ''} · AC {monster.armor} · {monster.health}
                                    {monster.conditions.length > 0 && ` · ${monster.conditions.join(', ')}`}
                                    {' · '}<Link to={`/monsters/${monster.id}`} target="_blank" rel="noreferrer">Sheet</Link>
                                </p>
                            )}
                            {!monster && selectedToken.hp && <p className={styles.stats}>HP {selectedToken.hp.current}/{selectedToken.hp.max} · {selectedToken.health}</p>}
                            <ActCard campId={campId} token={selectedToken} turns={turns} acting={acting} setActing={setActing} setMessage={setMessage} dm inline
                                attackOpen={attackOpen} onAttack={() => { setAttackOpen(!attackOpen); if (attackOpen) setActing(null); }} />
                            {attackOpen && <ActionBlock campId={campId} token={selectedToken} turns={turns} acting={acting} setActing={setActing} dm />}
                            <AfflictionAdd campId={campId} token={selectedToken} setMessage={setMessage} />
                        </>
                    ) : <p className={styles.note}>Pick a token on the map to see its sheet and act with it.</p>}

                    <h2 className={styles.feedTitle}>What happened</h2>
                    <ul className={styles.feed}>
                        {feed.data.slice(0, 8).map((e) => (
                            <li key={e.id}><strong>{e.title}</strong>{e.lines.map((l, i) => <span key={i} className={styles.line}>{l}</span>)}</li>
                        ))}
                    </ul>
                </aside>
            </main>
            {/* E2b: monsters' reactions ask the DM here too */}
            <ReactionAsk />
            <ReactionWait />
            {/* A2b-5: a Mad creature's wheel */}
            <MadnessWheel />
        </div>
    );
}
