// The camera's buttons in the dock (how the camera itself moves: board/BoardCamera.tsx):
//   the style switch : 3D or Map; one click (or V) switches. Its icon shows the style you're in.
//   the camera menu  : Reset view (F), through a token's eyes, and Photo mode (Ultra only)
import { useEffect, useRef } from 'react'
import { type TableController } from '../../../features/table/hooks/useTableController.ts'
import { CAMERA_STYLE_LABEL } from '../board/BoardCamera.tsx'
import { useGraphics } from '../../../features/table/hooks/graphicsSettings.ts'
import { usePhotoMode, setPhotoMode } from '../../../features/table/hooks/photoMode.ts'
import { HudMenu, HudMenuItem } from './HudMenu.tsx'
import { HudIcon } from './HudIcon.tsx'
import hud from '../../../styles/components/table/hud/Hud.module.css'

export function CameraMenu({ c }: { c: TableController }) {
    const { cameraStyle, setCameraStyle, fitKey, setFitKey, selectedToken, canMove, editing } = c;
    const graphics = useGraphics();
    const photo = usePhotoMode();
    const other = cameraStyle === '3d' ? 'map' : '3d';
    // switching style also leaves a token's eyes, so the switch always does what it shows
    const switchStyle = () => { c.lookThrough(null); setCameraStyle(other); };
    const resetView = () => { c.lookThrough(null); setFitKey(fitKey + 1); };

    // the keys: V switches the style, F resets the view (not while typing, and not with Ctrl / Cmd / Alt)
    const keys = useRef({ switchStyle, resetView });
    keys.current = { switchStyle, resetView };
    useEffect(() => {
        const onKey = (e: KeyboardEvent) => {
            const el = e.target as HTMLElement | null;
            if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || (el && (el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName)))) return;
            const key = e.key.toLowerCase();
            if (key === 'v') keys.current.switchStyle();
            else if (key === 'f') keys.current.resetView();
            else return;
            e.preventDefault();
        };
        window.addEventListener('keydown', onKey);
        return () => window.removeEventListener('keydown', onKey);
    }, []);

    // E7: first person, through the selected token's eyes (the DM: any token; a player: their own)
    const eyesOffer = !editing && (c.eyesToken || (selectedToken && canMove(selectedToken)));
    return (
        <>
            <button type="button" className={hud.iconBtn} onClick={switchStyle}
                aria-label={`Camera: ${CAMERA_STYLE_LABEL[cameraStyle]}. Switch to ${CAMERA_STYLE_LABEL[other]}`}
                title={`Camera: ${CAMERA_STYLE_LABEL[cameraStyle]} · click (or V) for ${CAMERA_STYLE_LABEL[other]}`}>
                <HudIcon name={cameraStyle === '3d' ? 'cube' : 'map'} />
            </button>
            <HudMenu icon="camera" label="Camera" up on={!!c.eyesToken || photo.on}>
                {(close) => (
                    <>
                        <HudMenuItem icon="reset" label="Reset view" note="F" onClick={() => { resetView(); close(); }} />
                        {eyesOffer && (
                            <HudMenuItem icon="eye" pressed={!!c.eyesToken}
                                label={c.eyesToken ? `${c.eyesToken.name}'s eyes` : `Through ${selectedToken?.name}'s eyes`}
                                note={c.eyesToken ? 'drag to look' : undefined}
                                onClick={() => { c.lookThrough(c.eyesToken ? null : selectedToken); close(); }} />
                        )}
                        {/* Ultra graphics: a path-traced picture that gets cleaner while nothing moves */}
                        {graphics.ultra && (
                            <HudMenuItem icon="photo" label="Photo mode" pressed={photo.on}
                                note={photo.on ? `${photo.samples} samples` : undefined}
                                onClick={() => setPhotoMode(!photo.on)} />
                        )}
                        <div className={hud.menuSep} />
                        <p className={hud.menuHelp}>
                            {cameraStyle === '3d' ? 'Drag to turn · right-drag to pan' : 'Drag to pan · right-drag to turn'} · wheel to zoom<br />W A S D or arrows to pan · + − to zoom · V switches
                        </p>
                    </>
                )}
            </HudMenu>
        </>
    );
}

// The camera on its own little dock: the players' view (the TV) has no tools, but still needs the camera
export function CameraDock({ c }: { c: TableController }) {
    return (
        <nav className={`${hud.glass} ${hud.dock}`} aria-label="Camera">
            <CameraMenu c={c} />
        </nav>
    );
}
