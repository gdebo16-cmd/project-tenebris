// The camera's buttons in the dock (how the camera itself moves: board/BoardCamera.tsx):
//   the style switch : one click (or V) goes round 3D -> Isometric -> Map. Its icon shows the style you're in.
//   the camera menu  : every style (Shoulder and Fly too), the three helpers (Follow the turn, Showcase, TV director),
//                      Reset view (F), a token's eyes, Photo mode (Ultra only), and how the mouse and keys work
import { useEffect, useRef, type ReactNode } from 'react'
import { type TableController } from '../../../features/table/hooks/useTableController.ts'
import { type CameraStyle, CAMERA_STYLES, CAMERA_STYLE_LABEL, SWITCH_STYLES } from '../board/BoardCamera.tsx'
import { useGraphics } from '../../../features/table/hooks/graphicsSettings.ts'
import { usePhotoMode, setPhotoMode } from '../../../features/table/hooks/photoMode.ts'
import { HudMenu, HudMenuItem } from './HudMenu.tsx'
import { HudIcon, type HudIconName } from './HudIcon.tsx'
import hud from '../../../styles/components/table/hud/Hud.module.css'

const STYLE_ICON: Record<CameraStyle, HudIconName> = { '3d': 'cube', iso: 'iso', map: 'map', shoulder: 'shoulder', fly: 'fly' };
// how the mouse and keys work in each style, for the menu's last lines
const HELP: Record<CameraStyle, [string, string]> = {
    '3d': ['Drag to turn · right-drag to pan · wheel to zoom', 'W A S D or arrows to pan · + − to zoom'],
    iso: ['Drag to pan · right-drag to turn · wheel to zoom', 'W A S D or arrows to pan · + − to zoom'],
    map: ['Drag to pan · right-drag to turn · wheel to zoom', 'W A S D or arrows to pan · + − to zoom'],
    shoulder: ['Drag to turn around them · wheel to come closer', 'A D to turn · W S closer and back'],
    fly: ['Drag to look around', 'W A S D to fly · Q E down and up · Shift faster'],
};

export function CameraMenu({ c }: { c: TableController }) {
    const { cameraStyle, setCameraStyle, fitKey, setFitKey, selectedToken, canMove, editing } = c;
    const graphics = useGraphics();
    const photo = usePhotoMode();
    // the switch goes round 3D, Isometric, Map; from Shoulder or Fly it goes back to 3D
    const at = SWITCH_STYLES.indexOf(cameraStyle);
    const next = SWITCH_STYLES[(at + 1) % SWITCH_STYLES.length];
    const pick = (style: CameraStyle) => { c.lookThrough(null); setCameraStyle(style); };   // a style also leaves a token's eyes
    const resetView = () => { c.lookThrough(null); setFitKey(fitKey + 1); };

    // the keys: V switches the style, F resets the view (not while typing, and not with Ctrl / Cmd / Alt)
    const keys = useRef({ next: () => pick(next), resetView });
    keys.current = { next: () => pick(next), resetView };
    useEffect(() => {
        const onKey = (e: KeyboardEvent) => {
            const el = e.target as HTMLElement | null;
            if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || (el && (el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName)))) return;
            const key = e.key.toLowerCase();
            if (key === 'v') keys.current.next();
            else if (key === 'f') keys.current.resetView();
            else return;
            e.preventDefault();
        };
        window.addEventListener('keydown', onKey);
        return () => window.removeEventListener('keydown', onKey);
    }, []);

    // Shoulder stands behind the selected token, or whoever's turn it is
    const someone = selectedToken ?? (c.currentAt ? 'turn' : null);
    // E7: first person, through the selected token's eyes (the DM: any token; a player: their own)
    const eyesOffer = !editing && (c.eyesToken || (selectedToken && canMove(selectedToken)));
    const help = HELP[cameraStyle];
    return (
        <>
            <button type="button" className={hud.iconBtn} onClick={() => pick(next)}
                aria-label={`Camera: ${CAMERA_STYLE_LABEL[cameraStyle]}. Switch to ${CAMERA_STYLE_LABEL[next]}`}
                title={`Camera: ${CAMERA_STYLE_LABEL[cameraStyle]} · click (or V) for ${CAMERA_STYLE_LABEL[next]}`}>
                <HudIcon name={STYLE_ICON[cameraStyle]} />
            </button>
            <HudMenu icon="camera" label="Camera" up on={!!c.eyesToken || photo.on || c.director}>
                {(close) => (
                    <>
                        <div className={hud.menuLabel}>Style</div>
                        {CAMERA_STYLES.map((s) => {
                            const needsSomeone = s.id === 'shoulder' && !someone;
                            return (
                                <HudMenuItem key={s.id} icon={STYLE_ICON[s.id]} label={s.label} pressed={!c.eyesToken && cameraStyle === s.id}
                                    note={needsSomeone ? 'select a token' : s.id === 'shoulder' && selectedToken ? selectedToken.name : SWITCH_STYLES.includes(s.id) ? 'V' : undefined}
                                    onClick={() => { pick(s.id); close(); }} />
                            );
                        })}
                        <div className={hud.menuSep} />
                        <div className={hud.menuLabel}>Helpers</div>
                        <HudMenuItem icon="follow" label="Follow the turn" pressed={c.followTurn} note={c.followTurn ? 'on' : 'off'}
                            onClick={() => c.setFollowTurn(!c.followTurn)} />
                        <HudMenuItem icon="orbit" label="Showcase when idle" pressed={c.showcase} note={c.showcase ? 'on' : 'off'}
                            onClick={() => c.setShowcase(!c.showcase)} />
                        <HudMenuItem icon="director" label="TV director" pressed={c.director} note={c.director ? 'on' : 'off'}
                            onClick={() => c.setDirector(!c.director)} />
                        <div className={hud.menuSep} />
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
                        <p className={hud.menuHelp}>{help[0]}<br />{help[1]}</p>
                    </>
                )}
            </HudMenu>
        </>
    );
}

// The camera on its own little dock: the players' view (the TV) has no tools, but still needs the camera.
// `children` go after it (the TV's Join button, RemoteJoin.tsx).
export function CameraDock({ c, children }: { c: TableController; children?: ReactNode }) {
    return (
        <nav className={`${hud.glass} ${hud.dock}`} aria-label="Camera">
            <CameraMenu c={c} />
            {children}
        </nav>
    );
}
