import { useRef } from 'react'
import { type SceneLook } from '@tenebris/rules/board'
import { type TableController } from '../../../features/table/hooks/useTableController.ts'
import { Toolbar } from '../toolbar/Toolbar.tsx'
import { messageOf } from '../../../features/table/hooks/tableUtils.ts'
import { ActCard } from './ActCard.tsx'
import { AttackBanner } from './AttackBanner.tsx'
import { CombatSetup } from './CombatSetup.tsx'
import { ShapeList } from '../toolbar/ShapePanels.tsx'
import { Feed } from './Feed.tsx'
import { TurnBar } from './TurnBar.tsx'
import { AddToFight, inFight } from './AddToFight.tsx'
import { BoardSize } from '../toolbar/BoardSize.tsx'
import { SelectedObjectCard } from './SelectedObjectCard.tsx'
import { ReactionAsk, ReactionWait } from './ReactionAsk.tsx'
import { MadnessWheel } from './MadnessWheel.tsx'
import { CameraMenu, CameraDock } from '../hud/CameraMenu.tsx'
import { BoardPill } from '../hud/BoardPill.tsx'
import { RemoteJoin } from '../hud/RemoteJoin.tsx'
import '../../../styles/components/table/hud.css'

// The HUD laid over the board (the Canvas itself is BoardCanvas.tsx). Its look: styles/components/table/hud.css.
//   top left     : the board pill (play session: which board, and the DM's "more" menu)  hud/BoardPill.tsx
//   top centre   : the turn order                                                         TurnBar.tsx
//   bottom centre: the dock (tools, panels, camera)                                       toolbar/Toolbar.tsx, hud/CameraMenu.tsx
//   right        : the open panel, and the selected token's or object's card
//   left         : what just happened (the feed)
export function TablePanels({ c }: { c: TableController }) {
    const { campId, editing, data, remove, look, setLook, tool, setTool, setSelected, placing, setPlacing, summonName, setSummonName, summonOwner, setSummonOwner, summonKind, setSummonKind, placeGroup, setPlaceGroup, message, setMessage, isDm, tokens, overlays, feed, removeOverlay, resetFog, acting, setActing, brush, setBrush, clearMap, shapeOrigin, selectedToken, turns, canMove, done, mode } = c;
    const scene = data?.scene;
    // BA1: the card (the action choice) for anything this person may act for: a player's own, any token for the DM.
    // On the TV too when the DM runs the session from it (step 21: the card shows actions, never a monster's numbers)
    const showCard = !editing && !!selectedToken && tool.type === 'move' && canMove(selectedToken);
    // the TV's players' view: with the DM's tools (the DM opened it, step 21) or, for anyone else, only the camera
    const tvTools = c.tv && isDm;
    // Add to fight: the DM picked a piece that isn't in the running fight
    const fightOn = !!turns && turns.order.length > 0;
    const showJoin = !editing && isDm && fightOn && !!selectedToken && inFight(selectedToken, turns) !== 'in';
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
            {/* the tools: the DM's (the TV's too, step 21) or a player's; a TV view without the DM gets only the camera, below */}
            {(!c.tv || tvTools) && <Toolbar
                isDm={isDm}
                mode={mode}
                data={data}
                tool={tool}
                setTool={(t) => { setTool(t); setSelected(null); setMessage(''); }}
                placing={placing} setPlacing={setPlacing}
                summonName={summonName} setSummonName={setSummonName}
                summonOwner={summonOwner} setSummonOwner={setSummonOwner}
                summonKind={summonKind} setSummonKind={setSummonKind} placeGroup={placeGroup} setPlaceGroup={setPlaceGroup}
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
                sweep={c.sweep} setSweep={c.setSweep}
                eraseWhat={c.eraseWhat} setEraseWhat={c.setEraseWhat}
                dockExtras={<><CameraMenu c={c} />{c.tv && <RemoteJoin campId={campId} />}</>}
                boardSize={mode === 'editor' && scene ? (
                    <BoardSize scene={scene} error={setLook.error ? messageOf(setLook.error) : undefined}
                        onChange={(change) => sendLook(scene.id, change)} />
                ) : undefined}
                message={message}
                guide={(acting ? (acting.mode === 'target' ? `${acting.choice.name}: click the target` : `${acting.choice.name}: click where the ${acting.kind} goes`) : '')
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
            <TurnBar turns={turns} tokens={tokens} campId={campId} dm={isDm} setMessage={setMessage} />
            {/* Add to fight (the DM's): a piece picked during a fight that isn't in it */}
            {showJoin && selectedToken && <AddToFight campId={campId} token={selectedToken} turns={turns} setMessage={setMessage} />}
            {/* BA3: Initiate combat (the DM's button) and the lineup while players roll on their sheets */}
            {!editing && <CombatSetup campId={campId} turns={turns} isDm={isDm} tv={c.tv && !isDm} setMessage={setMessage} />}
            {/* the selected objects' controls (table toolbar TB4): there whatever panel is open */}
            <SelectedObjectCard objects={c.selectedObjects} onTurn={c.turnObject} onSize={c.sizeObject}
                mode={c.objectMode} setMode={(next) => { c.setObjectMode(next); setMessage(''); }}
                onDelete={c.deleteObject} onClear={c.clearObjects} message={c.selectedObjects.length ? message : ''} />
            {/* E3: the selected token's turn (movement left, Dash, what it has used), on a card by the board (Play Session only) */}
            {showCard && selectedToken && (
                <ActCard campId={campId} token={selectedToken} turns={turns} acting={acting} setMessage={setMessage} dm={isDm}
                    setActing={(a) => { setActing(a); setMessage(''); }} />
            )}
            {/* BA2: who attacks whom, on every board at the table (the TV too) */}
            {!editing && <AttackBanner campId={campId} />}
            {/* a TV view without the DM's tools: only the camera, and Join (step 20: the QR code for the phone remote) */}
            {c.tv && !tvTools && <CameraDock c={c}><RemoteJoin campId={campId} /></CameraDock>}
            {!editing && <BoardPill c={c} />}
        </>
    );
}
