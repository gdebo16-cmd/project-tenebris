import { memo, useMemo } from 'react'
import { styleOf, gridOf } from '@tenebris/rules/board'
import { Terrain } from './ground/TableScenery.tsx'
import { Roofs } from './ground/Roofs.tsx'
import { Houses } from './models/Houses.tsx'
import { Towers } from './models/Towers.tsx'
import { BoardFeatures } from './models/BoardFeatures.tsx'
import { TurnSpotlight, TurnRing } from './moments/BoardMoments.tsx'
import { MapPicture } from './lighting/BoardWorld.tsx'
import { TunedCanvas } from './Tune.tsx'
import { type TableController } from '../../../features/table/hooks/useTableController.ts'
import { tableDebug } from '../../../features/table/hooks/tableDebug.ts'
import { FrameWatch } from './FrameWatch.tsx'
import { StatsGl } from '@react-three/drei'
import { HoverLayer } from './HoverLayer.tsx'
import { Overlays, AreaFlash, Fog } from './overlays/BoardActs.tsx'
import { SelectedObjectMark } from './overlays/SelectedObject.tsx'
import { TokenOnBoard } from './tokens/TokenOnBoard.tsx'
import { BoardCamera, cameraKindOf } from './BoardCamera.tsx'
import { hexToWorld, liftOf } from './ground/TableScenery.tsx'
import { EyeCamera } from './EyeCamera.tsx'
import { TvUp } from './TvUp.tsx'
import { AimRing } from './moments/AimRing.tsx'
import { HexGrid } from './HexGrid.tsx'
import { WakeOnChange, useFramesWhile, FRAMES } from './frameDriver.tsx'

// The 3D board: the GAME on it (hexes, walls, what's placed, tokens, overlays, fog of war, the camera).
// How it all LOOKS (the canvas, lights, moods, table and room, weather, dust, lens effects) lives in Tune.tsx.
// memo: these redraw only when their own props change (not every time anything on the page changes)
const StillTerrain = memo(Terrain);
const StillFeatures = memo(BoardFeatures);
const StillMap = memo(MapPicture);

export function BoardCanvas({ c }: { c: TableController }) {
    const { radius, frame, hexes, data, terrain, surfaces, features, walls, look, heights, showPerf, noEffects, tool, selected, boardRef, isDm, tokens, overlays, fog, acting, brush, painting, shapeOrigin, newest, notices, selectedToken, currentAt, selectedAt, onHexClick, onStroke, onTokenClick, fitKey } = c;
    const style = styleOf(look);              // T1: Tiles or Natural
    // water ripples by itself: the board keeps drawing gently while there is any (frameDriver.tsx)
    const hasWater = useMemo(() => Object.values(surfaces).includes('water') || Object.values(terrain).includes('deep'), [surfaces, terrain]);
    useFramesWhile(FRAMES.gentle, hasWater);
    const tokensAt = useMemo(() => tokens.map((t) => `${t.q},${t.r}`).sort().join(' '), [tokens]);   // T10.4: which roofs have someone under them
    // the TV director's close-up: the newest feed entry's first creature hit or hurt, where it stands
    const moment = useMemo(() => {
        const hit = newest?.outcomes.find((o) => o.result === 'hit' || o.result === 'damage' || o.result === 'failed');
        const token = hit ? tokens.find((t) => t.id === hit.tokenId) : null;
        if (!newest || !token) return null;
        const [x, , z] = hexToWorld(token, 1);
        return { key: newest.id, at: [x, 0.1 + liftOf(heights, token), z] as [number, number, number] };
    }, [newest?.id]);   // eslint-disable-line react-hooks/exhaustive-deps -- once per entry
    return (
        <TunedCanvas look={look} radius={radius} frame={frame} noEffects={noEffects} cameraKind={cameraKindOf(c.cameraStyle)}>
            {/* anything on the board changed (a move, news, a pick): draw at the busy rate for a moment (frameDriver.tsx) */}
            <WakeOnChange />
            {tableDebug && <FrameWatch />}
            {showPerf && <StatsGl />}

            {/* the hexes: terrain, walls, raised ground (TableScenery.tsx); Natural = one blended ground (TableNatural.tsx) */}
            <StillTerrain hexes={hexes} terrain={terrain} surfaces={surfaces} heights={heights} cliffs={look.cliffs} features={features} roofs={look.roofs} wallTypes={look.wallTypes} onHexClick={onHexClick} style={style} radius={radius} frame={frame} />
            {/* T10: a roof over each patch of Roof hexes; it fades while a token is under it, and is faint in the Map Editor */}
            <Roofs roofs={look.roofs} heights={heights} tokensAt={tokensAt} peek={c.editing && painting} />
            {/* the DM's map picture over the hexes, if there is one */}
            <StillMap map={look.map} />
            {/* the hex under the mouse glows, and a selected token shows the way it would walk */}
            <HoverLayer radius={radius} board={frame.board} heights={heights} walls={walls} onHexClick={onHexClick} brush={painting ? brush : null} onStroke={onStroke}
                measuring={tool.type === 'measure'} labels={boardRef} walker={tool.type === 'move' && !acting ? selectedToken : null} walkPlan={c.walkPlan}
                preview={acting?.mode === 'area' && selectedToken ? { kind: acting.kind, sizeFt: acting.sizeFt, from: selectedToken }
                    : tool.type === 'shape' && (shapeOrigin || (tool.kind !== 'cone' && tool.kind !== 'line')) ? { kind: tool.kind, sizeFt: tool.sizeFt, from: shapeOrigin }
                    : null} />
            {/* step 17: shapes left on the board, and the flash of what an action just hit (BoardActs.tsx) */}
            <Overlays overlays={overlays} userId={data?.userId ?? 0} heights={heights} labels={boardRef} />
            <AreaFlash keys={newest?.area ?? null} flashId={newest?.id ?? null} heights={heights} />
            {/* step 18: the fog over what the party hasn't seen */}
            <Fog hexes={hexes} fog={c.shownFog} dm={c.seesAsDm && !c.eyesToken} />   {/* the drawn fog follows the view, not the tools: the TV keeps the players fog */}
            {/* T4: thin hex lines from a shader on one sheet (not as objects). Off = the sheet is not drawn. */}
            <HexGrid frame={frame} heights={heights} cliffs={look.cliffs} mode={gridOf(look)} />
            {/* buildings: one object each, drawn as a house (Houses.tsx) */}
            <Houses features={features} heights={heights} tokensAt={tokensAt} peek={c.editing && painting} selectedKey={c.selectedObject?.key ?? null} onHexClick={onHexClick} />
            {/* castle towers (W4, Towers.tsx) */}
            <Towers features={features} heights={heights} onHexClick={onHexClick} />
            {/* what the DM placed: lights, trees, pillars, crates... (BoardFeatures.tsx) */}
            <StillFeatures features={features} heights={heights} onHexClick={onHexClick} style={style} />
            {/* object editor (O3): the selected object's hexes tinted, a ring on its anchor hex */}
            {c.selectedObjects.map((o) => <SelectedObjectMark key={o.key} object={o} heights={heights} />)}
            {c.shownTokens.map((token) => (
                <TokenOnBoard key={token.id} token={token} mine={token.ownerId === data?.userId} labels={boardRef}
                    walls={walls} heights={heights} selected={token.id === selected}
                    notice={notices.get(token.id) ?? null} onPick={onTokenClick} />
            ))}

            {/* the camera: frames the board, glides between views, DM can still pan / turn / zoom (BoardCamera.tsx) */}
            {c.eyesToken && c.eyesAt
                ? <EyeCamera key={c.eyesToken.id} tokenId={c.eyesToken.id} at={c.eyesAt} lookAt={c.eyesFace ?? (frame.box ? [(frame.box.minX + frame.box.maxX) / 2, 0, (frame.box.minZ + frame.box.maxZ) / 2] : [0, 0, 0])} />   /* E7: first person, facing the nearest creature it sees (else the board's middle) */
                : <BoardCamera style={c.cameraStyle} fitKey={fitKey} focus={selectedAt ?? currentAt} focusId={selectedToken?.id ?? c.currentId} turnAt={currentAt} turnId={c.currentId} anchor={selectedAt ?? currentAt} moment={moment}
                    followTurn={c.followTurn} showcase={c.showcase} director={c.director} painting={painting || tool.type === 'measure'} radius={radius} box={frame.box} />}
            {/* whose turn it is: a soft spotlight and a glowing ring under them (BoardMoments.tsx; their look is in Tune.tsx).
                In a fight they follow the turn (Gabriel, 2026-12-03: "shouldn't a spotlight illuminate who's turn it is?"),
                so the TV shows it with nobody selecting; out of a fight, the selected token (2026-11-27). A hidden
                monster's turn isn't on the players' board, so the TV's spotlight doesn't give it away. */}
            <TurnSpotlight at={currentAt ?? selectedAt} who={c.spotId} />
            <TurnRing at={currentAt ?? selectedAt} who={c.spotId} />
            {/* step 20: the TV tells the phone remotes which way is up on its screen (TvUp.tsx) */}
            {c.tv && <TvUp campId={c.campId} />}
            {/* step 20: a red ring on the creature a player is aiming at from their phone (AimRing.tsx) */}
            {!c.editing && <AimRing tokens={c.shownTokens} heights={heights} />}
        </TunedCanvas>
    );
}
