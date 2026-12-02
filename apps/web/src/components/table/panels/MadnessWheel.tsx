// The madness wheel (actions A2b-5). When a Mad creature's turn starts, the server picks who it goes for and sends
// every screen 'madness-wheel': the slices (who it could reach, friend or foe), the one it stops on and how long it
// turns. This draws the wheel turning to that slice, says where it landed, and goes away by itself. Nothing here
// decides anything: the server already has. On the table (the TV too) and in the DM window.
import { useEffect, useState } from 'react'
import socket from '../../../utils/socket.js'
import styles from '../../../styles/components/table/panels/MadnessWheel.module.css'

type Wheel = { id: string; tokenId: number; name: string; spinMs: number; landed: number; slices: { name: string; friend: boolean }[] };

const SIZE = 260;               // the wheel's width in px
const R = SIZE / 2;
const SHOW_AFTER_MS = 2500;     // how long "lands on ..." stays after it stops
const TURNS = 5;                // whole turns before it settles

// A point on the wheel's edge, `deg` clockwise from the top
const at = (deg: number, radius: number) => {
    const rad = ((deg - 90) * Math.PI) / 180;
    return { x: R + radius * Math.cos(rad), y: R + radius * Math.sin(rad) };
};
// One slice as an SVG path, from `from` to `to` degrees
function slicePath(from: number, to: number) {
    if (to - from >= 360) return `M ${R} 0 A ${R} ${R} 0 1 1 ${R - 0.01} 0 Z`;      // a wheel of one
    const a = at(from, R), b = at(to, R);
    return `M ${R} ${R} L ${a.x} ${a.y} A ${R} ${R} 0 ${to - from > 180 ? 1 : 0} 1 ${b.x} ${b.y} Z`;
}
const short = (name: string) => (name.length > 14 ? `${name.slice(0, 13)}…` : name);

export function MadnessWheel() {
    const [wheel, setWheel] = useState<Wheel | null>(null);
    const [turned, setTurned] = useState(0);         // the wheel's angle now (it starts at 0, then is set to where it stops)
    const [stopped, setStopped] = useState(false);

    useEffect(() => {
        const onWheel = (w: Wheel) => { setWheel(w); setTurned(0); setStopped(false); };
        socket.on('madness-wheel', onWheel);
        return () => { socket.off('madness-wheel', onWheel); };
    }, []);

    // start turning on the next frame (so the turn animates from 0), stop, then go away
    useEffect(() => {
        if (!wheel) return;
        const step = 360 / wheel.slices.length;
        const wobble = (Math.random() - 0.5) * step * 0.6;            // not always dead centre on the slice
        const frame = requestAnimationFrame(() => setTurned(TURNS * 360 - (wheel.landed + 0.5) * step + wobble));
        const stop = setTimeout(() => setStopped(true), wheel.spinMs);
        const hide = setTimeout(() => setWheel(null), wheel.spinMs + SHOW_AFTER_MS);
        return () => { cancelAnimationFrame(frame); clearTimeout(stop); clearTimeout(hide); };
    }, [wheel]);

    if (!wheel) return null;
    const step = 360 / wheel.slices.length;
    const landed = wheel.slices[wheel.landed];
    return (
        <div className={styles.box} role="status" aria-live="polite">
            <p className={styles.title}>{wheel.name} is Mad</p>
            <div className={styles.stage}>
                <span className={styles.pointer} aria-hidden="true">▼</span>
                <svg width={SIZE} height={SIZE} viewBox={`0 0 ${SIZE} ${SIZE}`} className={styles.wheel} aria-hidden="true"
                    style={{ transform: `rotate(${turned}deg)`, transitionDuration: `${wheel.spinMs}ms` }}>
                    {wheel.slices.map((s, i) => {
                        const mid = (i + 0.5) * step;
                        const label = at(mid, R * 0.62);
                        return (
                            <g key={i}>
                                <path d={slicePath(i * step, (i + 1) * step)}
                                    className={`${s.friend ? styles.friend : styles.foe} ${i % 2 ? styles.odd : ''}`} />
                                <text x={label.x} y={label.y} className={styles.label} textAnchor="middle" dominantBaseline="middle"
                                    transform={`rotate(${mid > 180 ? mid + 90 : mid - 90} ${label.x} ${label.y})`}>{short(s.name)}</text>
                            </g>
                        );
                    })}
                </svg>
            </div>
            <p className={styles.result}>
                {stopped ? <>Lands on <strong>{landed.name}</strong> ({landed.friend ? 'a friend' : 'a foe'})</> : 'The wheel turns…'}
            </p>
            <p className={styles.key}><span className={styles.friendKey}>■</span> friend <span className={styles.foeKey}>■</span> foe</p>
        </div>
    );
}
