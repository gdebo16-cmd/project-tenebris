// The remote's trackpad (step 20, Gabriel 2026-12-03: "holding your finger in a direction moves the piece continuously
// in the closest angle to your finger ... swiping cycles the options"). Touch handling only; RemotePad.tsx draws it.
//
//   move mode  hold your thumb off the middle: the side of the hexagon nearest your thumb is the way to go, and the
//              piece steps that way straight away, then again every HOLD_STEP_MS while you hold. Slide your thumb round
//              to turn; lift to stop. A step the server refuses (a wall, no movement left) stops the walking that way
//              until you turn or lift.
//   aim mode   a swipe steps through the targets (which way: the side it points at); a tap anywhere is OK.
//
// Sides are numbered like the old arrows, clockwise from the top: 0 up, 1 up-right, 2 down-right, 3 down, 4 down-left,
// 5 up-left (padSteps turns them into board steps).
import { useEffect, useRef, useState, type PointerEvent } from 'react';

const HOLD_STEP_MS = 280;      // while held: one hex this often (the server answers each first)
const DEAD_ZONE = 0.2;         // the middle (as a share of the pad's width) means "no direction"
const SWIPE_PX = 28;           // aiming: a slide at least this long is a swipe; shorter is a tap

// the side a direction on the screen points at (dx right, dy down)
export function sideAt(dx: number, dy: number): number {
    const degrees = (Math.atan2(dx, -dy) * 180) / Math.PI;     // 0 = up, 90 = right
    return ((Math.round(degrees / 60) % 6) + 6) % 6;
}

export type TrackpadMode = 'move' | 'aim' | 'off';

export function useTrackpad({ mode, onStep, onSwipe, onTap }: {
    mode: TrackpadMode;
    onStep: (side: number) => Promise<boolean>;    // true: it moved; false: refused
    onSwipe: (side: number) => void;
    onTap: () => void;
}) {
    const [held, setHeld] = useState<number | null>(null);    // the side being held (move mode), for the highlight
    const pressing = useRef(false);
    const start = useRef({ x: 0, y: 0 });
    const side = useRef<number | null>(null);
    const blocked = useRef<number | null>(null);               // refused that way: wait for a turn or a lift
    const busy = useRef(false);
    const lastStep = useRef(0);
    const latest = useRef({ onStep, onSwipe, onTap });
    latest.current = { onStep, onSwipe, onTap };

    // where the thumb is on the pad (for the glow under it), in pixels from the pad's top left
    const [thumb, setThumb] = useState<{ x: number; y: number } | null>(null);
    function track(e: PointerEvent<HTMLElement>) {
        const box = e.currentTarget.getBoundingClientRect();
        setThumb({ x: e.clientX - box.left, y: e.clientY - box.top });
    }

    // which side the thumb is on, from the pad's middle
    function aimFrom(e: PointerEvent<HTMLElement>) {
        const box = e.currentTarget.getBoundingClientRect();
        const dx = e.clientX - (box.left + box.width / 2);
        const dy = e.clientY - (box.top + box.height / 2);
        const next = Math.hypot(dx, dy) < box.width * DEAD_ZONE ? null : sideAt(dx, dy);
        if (next !== side.current) blocked.current = null;     // turned: try again
        side.current = next;
        setHeld(next);
    }

    // while held in move mode: step, wait for the server, step again
    useEffect(() => {
        if (mode !== 'move') return;
        const timer = setInterval(() => {
            const s = side.current;
            if (!pressing.current || s === null || busy.current || s === blocked.current) return;
            if (Date.now() - lastStep.current < HOLD_STEP_MS) return;
            busy.current = true;
            lastStep.current = Date.now();
            latest.current.onStep(s).then((ok) => {
                busy.current = false;
                if (!ok) blocked.current = s;
            });
        }, 30);
        return () => clearInterval(timer);
    }, [mode]);

    const stop = () => { pressing.current = false; side.current = null; setHeld(null); setThumb(null); };

    return {
        held,
        thumb,
        handlers: {
            onPointerDown(e: PointerEvent<HTMLElement>) {
                if (mode === 'off') return;
                e.currentTarget.setPointerCapture(e.pointerId);
                pressing.current = true;
                start.current = { x: e.clientX, y: e.clientY };
                lastStep.current = 0;                          // the first step goes at once
                track(e);
                if (mode === 'move') aimFrom(e);
            },
            onPointerMove(e: PointerEvent<HTMLElement>) {
                if (!pressing.current) return;
                track(e);
                if (mode === 'move') aimFrom(e);
            },
            onPointerUp(e: PointerEvent<HTMLElement>) {
                if (pressing.current && mode === 'aim') {
                    const dx = e.clientX - start.current.x, dy = e.clientY - start.current.y;
                    if (Math.hypot(dx, dy) >= SWIPE_PX) latest.current.onSwipe(sideAt(dx, dy));
                    else latest.current.onTap();
                }
                stop();
            },
            onPointerCancel: stop,
        },
    };
}
