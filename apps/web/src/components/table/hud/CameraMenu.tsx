// The camera button in the dock: one menu for every way of looking at the board.
// The angles (their values: Tune.tsx -> 'View: …'), first person through a token's eyes, Fit, and Photo (Ultra only).
import { type TableController } from '../../../features/table/hooks/useTableController.ts'
import { BOARD_VIEWS } from '../board/BoardCamera.tsx'
import { useGraphics } from '../../../features/table/hooks/graphicsSettings.ts'
import { usePhotoMode, setPhotoMode } from '../../../features/table/hooks/photoMode.ts'
import { HudMenu, HudMenuItem } from './HudMenu.tsx'
import hud from '../../../styles/components/table/hud/Hud.module.css'

export function CameraMenu({ c }: { c: TableController }) {
    const { view, setView, fitKey, setFitKey, selectedToken, canMove, editing } = c;
    const graphics = useGraphics();
    const photo = usePhotoMode();
    // E7: first person, through the selected token's eyes (the DM: any token; a player: their own)
    const eyesOffer = !editing && (c.eyesToken || (selectedToken && canMove(selectedToken)));
    return (
        <HudMenu icon="camera" label="Camera" up on={!!c.eyesToken || photo.on}>
            {(close) => (
                <>
                    <div className={hud.menuLabel}>View</div>
                    {BOARD_VIEWS.map((v) => (
                        <HudMenuItem key={v.view} label={v.label} pressed={!c.eyesToken && view === v.view}
                            onClick={() => { c.lookThrough(null); setView(v.view); close(); }} />
                    ))}
                    {eyesOffer && (
                        <HudMenuItem icon="eye" pressed={!!c.eyesToken}
                            label={c.eyesToken ? `${c.eyesToken.name}'s eyes` : `Through ${selectedToken?.name}'s eyes`}
                            note={c.eyesToken ? 'drag to look' : undefined}
                            onClick={() => { c.lookThrough(c.eyesToken ? null : selectedToken); close(); }} />
                    )}
                    <div className={hud.menuSep} />
                    <HudMenuItem icon="fit" label="Fit the board" onClick={() => { setFitKey(fitKey + 1); close(); }} />
                    {/* Ultra graphics: a path-traced picture that gets cleaner while nothing moves */}
                    {graphics.ultra && (
                        <HudMenuItem icon="photo" label="Photo mode" pressed={photo.on}
                            note={photo.on ? `${photo.samples} samples` : undefined}
                            onClick={() => setPhotoMode(!photo.on)} />
                    )}
                </>
            )}
        </HudMenu>
    );
}

// The camera menu on its own little dock: the players' view (the TV) has no tools, but still needs the camera
export function CameraDock({ c }: { c: TableController }) {
    return (
        <nav className={`${hud.glass} ${hud.dock}`} aria-label="Camera">
            <CameraMenu c={c} />
        </nav>
    );
}
