import { useRef, useState, useEffect } from 'react'
import { useSearchParams } from 'react-router'
import { type SceneLook } from '@tenebris/rules/board'
import { type TableController } from '../../../features/table/hooks/useTableController.ts'
import { Toolbar } from '../toolbar/Toolbar.tsx'
import { messageOf } from '../../../features/table/hooks/tableUtils.ts'
import { ActCard } from './ActCard.tsx'
import { ActionSide } from './ActionSide.tsx'
import { ShapeList } from '../toolbar/ShapePanels.tsx'
import { Feed } from './Feed.tsx'
import { TurnBar } from './TurnBar.tsx'
import { BoardSelector } from './BoardLibrary.tsx'
import { BoardSize } from '../toolbar/BoardSize.tsx'
import { SelectedObjectCard } from './SelectedObjectCard.tsx'
import { ReactionAsk, ReactionWait } from './ReactionAsk.tsx'
import { MadnessWheel } from './MadnessWheel.tsx'
import { BOARD_VIEWS } from '../board/BoardCamera.tsx'
import { useGraphics } from '../../../features/table/hooks/graphicsSettings.ts'
import { usePhotoMode, setPhotoMode } from '../../../features/table/hooks/photoMode.ts'
import styles from '../../../styles/components/table/panels/TablePanels.module.css'

// The tools, the feed, the turn order and the view buttons laid over the board (the Canvas itself is BoardCanvas.tsx).
export function TablePanels({ c }: { c: TableController }) {
    const { campId, editing, data, move, remove, view, setView, fitKey, setFitKey, look, setLook, tool, setTool, setSelected, placing, setPlacing, summonName, setSummonName, summonOwner, setSummonOwner, summonKind, setSummonKind, message, setMessage, isDm, tokens, overlays, feed, removeOverlay, resetFog, acting, setActing, brush, setBrush, clearMap, shapeOrigin, selectedToken, turns, canMove, done, mode } = c;
    const scene = data?.scene;
    const [, setSearch] = useSearchParams();
    // the selected token's action block beside the board (turn economy E3): opened by Attack on its card
    const [attackOpen, setAttackOpen] = useState(false);
    useEffect(() => setAttackOpen(false), [selectedToken?.id]);
    // E3: a monster has no card on the table (its abilities stay off the TV); the DM works it from the DM window
    const showCard = !editing && !!selectedToken && tool.type === 'move' && canMove(selectedToken) && selectedToken.kind !== 'monster';
    // Changes to the board's look are sent one at a time, each after the one before has come back. The server saves
    // the whole look on every change, so two sent together would each save over the other (pick Dusk, then Rain
    // quickly, and only one would stick).
    const lookQueue = useRef<Promise<void>>(Promise.resolve());
    const sendLook = (sceneId: number, change: Partial<SceneLook>) => {
        lookQueue.current = lookQueue.current.then(() =>
            setLook.mutateAsync({ sceneId, ...change }).then(() => setMessage(''), (err: unknown) => setMessage(messageOf(err))));
    };
    return (
        <>
            {/* E6: the players' view (the TV) has no tools panel: the DM works from the DM window */}
            {!c.tv && <Toolbar
                mode={mode}
                data={data}
                tool={tool}
                setTool={(t) => { setTool(t); setSelected(null); setMessage(''); }}
                placing={placing} setPlacing={setPlacing}
                summonName={summonName} setSummonName={setSummonName}
                summonOwner={summonOwner} setSummonOwner={setSummonOwner}
                summonKind={summonKind} setSummonKind={setSummonKind}
                selectedToken={selectedToken}
                selectedObject={c.selectedObject}
                onTurnObject={c.turnObject}
                onSizeObject={c.sizeObject}
                objectMode={c.objectMode} setObjectMode={(mode) => { c.setObjectMode(mode); setMessage(''); }}
                onDeleteObject={c.deleteObject}
                onLook={(change) => data?.scene && sendLook(data.scene.id, change)}
                look={look}
                onRemove={() => selectedToken && remove.mutate(selectedToken.id, { onSuccess: () => { setSelected(null); setMessage(''); }, onError: (err) => setMessage(messageOf(err)) })}
                onResetFog={() => data?.scene && resetFog.mutate(data.scene.id, { onError: (err) => setMessage(messageOf(err)) })}
                onClearMap={() => data?.scene && clearMap.mutate(data.scene.id, done)}
                brush={brush} setBrush={setBrush}
                boardSize={mode === 'editor' && scene ? (
                    <BoardSize scene={scene} error={setLook.error ? messageOf(setLook.error) : undefined}
                        onChange={(change) => sendLook(scene.id, change)} />
                ) : undefined}
                message={message || (acting ? (acting.mode === 'target' ? `${acting.choice.name}: click the target` : `${acting.choice.name}: click where the ${acting.kind} goes`) : '')
                    || (tool.type === 'shape' ? (shapeOrigin ? 'Now click where it points' : (tool.kind === 'cone' || tool.kind === 'line') ? 'Click where it starts' : 'Click where it goes') : '')}>
                {tool.type === 'shape' && (
                    <ShapeList overlays={overlays} userId={data?.userId ?? 0} isDm={isDm}
                        onRemove={(id) => removeOverlay.mutate(id, { onError: (err) => setMessage(messageOf(err)) })} />
                )}
            </Toolbar>}
            {/* step 17: what just happened (play session) */}
            {!editing && <Feed entries={feed} />}
            {/* E2b: "use your reaction?" when someone else's act sets one off (play session) */}
            {!editing && <ReactionAsk />}
            {!editing && <ReactionWait />}
            {/* A2b-5: a Mad creature's wheel, on every screen (the TV too) */}
            {!editing && <MadnessWheel />}
            {/* the turn order, portraits across the top (TurnBar.tsx) */}
            <TurnBar turns={turns} tokens={tokens} />
            {/* the selected object's controls (table toolbar TB4): there whatever tab is open */}
            <SelectedObjectCard object={c.selectedObject} onTurn={c.turnObject} onSize={c.sizeObject}
                mode={c.objectMode} setMode={(next) => { c.setObjectMode(next); setMessage(''); }}
                onDelete={c.deleteObject} message={c.selectedObject ? message : ''} />
            {/* E3: the selected token's turn (movement left, Dash, what it has used), on a card by the board (Play Session only) */}
            {showCard && selectedToken && (
                <ActCard campId={campId} token={selectedToken} turns={turns} acting={acting} message={message} setMessage={setMessage}
                    attackOpen={attackOpen} onAttack={() => { setAttackOpen(!attackOpen); if (attackOpen) setActing(null); }} />
            )}
            {/* E3/E4: its action block beside the board, opened by Attack */}
            {showCard && selectedToken && attackOpen && (
                <ActionSide campId={campId} token={selectedToken} turns={turns} acting={acting} setMessage={setMessage} dm={isDm}
                    setActing={(a) => { setActing(a); setMessage(''); }} onClose={() => { setAttackOpen(false); setActing(null); }} />
            )}
            <div className={styles.viewButtons}>
                {/* play session: which board is on the table (the DM can switch it) */}
                {!editing && <BoardSelector campId={campId} isDm={isDm} />}
                {/* E6: this screen shows what the players see (for the TV), or the DM's own view; the server decides what it gets */}
                {!editing && (isDm || c.tv) && (
                    <button type="button" className={styles.viewButton} aria-pressed={c.tv}
                        title={c.tv ? 'Back to the DM view' : "Show what the players see (the party's fog, no monster HP): put this screen on the TV"}
                        onClick={() => setSearch(c.tv ? {} : { tv: '1' })}>{c.tv ? "Players' view: on" : "Players' view"}</button>
                )}
                {/* E5: the DM sheet in a window of its own (the laptop), while this board can be on the TV */}
                {!editing && (isDm || c.tv) && (
                    <button type="button" className={styles.viewButton}
                        onClick={() => window.open(`/campaign/${campId}/dm-window`, `tenebris-dm-${campId}`, 'popup,width=1280,height=820')}>DM sheet</button>
                )}
                {/* C2: the camera angles (their values: Tune.tsx -> 'View: …') */}
                {BOARD_VIEWS.map((v) => (
                    <button key={v.view} type="button" className={styles.viewButton} aria-pressed={!c.eyesToken && view === v.view} onClick={() => { c.lookThrough(null); setView(v.view); }}>{v.label}</button>
                ))}
                {/* E7: first person, through the selected token's eyes (the DM: any token; a player: their own) */}
                {!editing && (c.eyesToken || (selectedToken && canMove(selectedToken))) && (
                    <button type="button" className={styles.viewButton} aria-pressed={!!c.eyesToken}
                        title={c.eyesToken ? `Looking through ${c.eyesToken.name}'s eyes: drag to look around` : `Look through ${selectedToken?.name}'s eyes`}
                        onClick={() => c.lookThrough(c.eyesToken ? null : selectedToken)}>{c.eyesToken ? 'Eyes: on' : 'Eyes'}</button>
                )}
                <button type="button" className={styles.viewButton} onClick={() => setFitKey(fitKey + 1)}>Fit</button>
                {/* Ultra graphics: photo mode, a path-traced picture that develops while nothing moves (Tune.tsx) */}
                <PhotoButton />
            </div>

        </>
    );
}

// The Photo button (Ultra graphics only): on, it says how far the picture has developed
function PhotoButton() {
    const graphics = useGraphics();
    const photo = usePhotoMode();
    if (!graphics.ultra) return null;
    return (
        <button type="button" className={styles.viewButton} aria-pressed={photo.on}
            title={photo.on ? 'Photo mode: the picture gets cleaner while the board holds still. Click to go back.' : 'Photo mode: a photographic, path-traced picture of the board'}
            onClick={() => setPhotoMode(!photo.on)}>{photo.on ? `Photo: ${photo.samples}` : 'Photo'}</button>
    );
}
