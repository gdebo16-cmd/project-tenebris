// The phone remote's way in (step 20 P1): a Join button on the TV's dock (the players' view). A click opens a big QR
// code in the middle of the screen; a player scans it with their phone's camera and lands on /campaign/<id>/play
// (the login page first, if the phone isn't logged in). A click anywhere, the × or Escape closes it.
// Gabriel (2026-12-03): "a join button in the toolbar on the tv that when clicked opens the QR code in the middle".
import { useEffect, useMemo, useState } from 'react';
import { createPortal } from 'react-dom';
import qrcode from 'qrcode-generator';
import { HudIcon } from './HudIcon.tsx';
import hud from '../../../styles/components/table/hud/Hud.module.css';
import styles from '../../../styles/components/table/hud/RemoteJoin.module.css';

export function RemoteJoin({ campId }: { campId: string }) {
    const [open, setOpen] = useState(false);
    return (
        <>
            <span className={hud.divider} />
            <button type="button" className={`${hud.iconBtn} ${styles.join} ${open ? hud.on : ''}`} onClick={() => setOpen(true)}
                aria-label="Join with your phone: show the QR code">
                <HudIcon name="phone" />
                <span>Join</span>
            </button>
            {/* drawn into <body>, not the dock: the dock's transform and blur would pin a fixed child to the dock */}
            {open && createPortal(<JoinCode campId={campId} onClose={() => setOpen(false)} />, document.body)}
        </>
    );
}

// The QR code in the middle of the screen, over a dimmed board
function JoinCode({ campId, onClose }: { campId: string; onClose: () => void }) {
    // the address this TV is on, so the phone reaches the same site (on a home network: the laptop's address, not localhost)
    const url = `${window.location.origin}/campaign/${campId}/play`;
    const cells = useMemo(() => qrCells(url), [url]);

    useEffect(() => {
        const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
        window.addEventListener('keydown', onKey);
        return () => window.removeEventListener('keydown', onKey);
    }, [onClose]);

    return (
        <div className={styles.veil} onClick={onClose}>
            <div className={`${hud.glass} ${styles.card}`} role="dialog" aria-label="Join with your phone">
                <svg className={styles.code} viewBox={`0 0 ${cells.size} ${cells.size}`} role="img" aria-label={`QR code for ${url}`} shapeRendering="crispEdges">
                    <rect width={cells.size} height={cells.size} fill="#fff" />
                    <path d={cells.path} fill="#000" />
                </svg>
                <strong className={styles.title}>Scan with your phone's camera</strong>
                <span className={styles.text}>It opens your remote for this tale</span>
                <button type="button" className={`${hud.iconBtn} ${styles.close}`} onClick={onClose} aria-label="Close">
                    <HudIcon name="close" />
                </button>
            </div>
        </div>
    );
}

// The QR code as one SVG path (a 1 x 1 square per dark cell), with the 4-cell white border QR readers expect
function qrCells(text: string) {
    const qr = qrcode(0, 'M');           // 0 = the smallest size that fits; M = it still reads with some of it hidden
    qr.addData(text);
    qr.make();
    const count = qr.getModuleCount();
    const margin = 4;
    let path = '';
    for (let row = 0; row < count; row++) {
        for (let col = 0; col < count; col++) {
            if (qr.isDark(row, col)) path += `M${col + margin} ${row + margin}h1v1h-1z`;
        }
    }
    return { size: count + margin * 2, path };
}
