// When the board draws a new picture (Gabriel, 2026-12-03: "it seems to be pushing my CPU pretty hard ... Shouldn't this
// be using my GPU?"). The GPU draws, but the CPU builds every picture first, and the canvas used to build one for every
// refresh of the screen: 240 a second on a 240 Hz screen, even with nothing moving. Now (the canvas is frameloop="demand"):
//   busy   : up to FRAMES.busy a second, for FRAMES.busyFor ms after anything happens (the mouse, a key, a change on
//            the board, news), and for as long as a piece walks or the camera moves
//   gentle : FRAMES.gentle a second while something on the board moves by itself (fire, rain, dust, water, the turn
//            ring's pulse): those parts ask for it with useFramesWhile
//   still  : no new picture at all; the last one stays on the screen
import { useEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Matrix4 } from 'three'
import { follow } from './followTarget.ts'

// ?always in the page address: the old way, a picture every screen refresh (to compare, or if something looks frozen)
export const DRAW_ALWAYS = typeof window !== 'undefined' && new URLSearchParams(window.location.search).has('always');

export const FRAMES = {
    busy: 60,          // pictures a second while something happens (smooth walks and camera glides)
    gentle: 30,        // pictures a second while only something on the board moves by itself
    drift: 20,         // the dust: slow motes, on by default, so a still board still draws this often (Show > dust off: none)
    busyFor: 3000,     // ms the board stays busy after the last thing that happened (eases and fades finish in this)
}

const STILL_SPEED = 0.25;  // world units a second (a hex is about 1.7): slower is still to the eye (the end of a glide creeps ~0.08)
let busyUntil = 0;
// Something happened: draw at the busy rate for a while
export function wake(ms = FRAMES.busyFor) {
    busyUntil = Math.max(busyUntil, performance.now() + ms);
}

// The parts that move by themselves, and how many pictures a second each needs while it is on the board
const needs = new Map<symbol, number>();
export function useFramesWhile(rate: number, on = true) {
    useEffect(() => {
        if (!on) return;
        const key = Symbol();
        needs.set(key, rate);
        wake();
        return () => { needs.delete(key); };
    }, [rate, on]);
}

// Busy right now: something happened lately, a piece walks, or a part that needs the busy rate is on
function isBusy() {
    if (performance.now() < busyUntil || follow.walking) return true;
    for (const r of needs.values()) if (r >= FRAMES.busy) return true;
    return false;
}

// Put inside a component that draws again whenever the board changes: each of its draws wakes the board
export function WakeOnChange() {
    useEffect(() => { wake(); });
    return null;
}

// The one clock that asks the canvas for pictures. Inside the Canvas, once.
export function FrameDriver() {
    const invalidate = useThree((s) => s.invalidate);
    const gl = useThree((s) => s.gl);
    const camera = useThree((s) => s.camera);
    const clock = useThree((s) => s.clock);
    // the camera is moving (a glide, a drag, the follow cam): stay busy until it settles. How fast it changes, per
    // second, so the answer doesn't depend on how often pictures are drawn; the very end of a glide is too slow to see.
    const seen = useRef(new Matrix4());
    // Shadows: the shadow map (4096 pixels a side on Ultra) is rebuilt only on busy pictures, when something may have
    // moved. The gentle ones (dust, flames, the rings pulsing) cast no shadows that change, so they reuse the last map.
    useEffect(() => {
        gl.shadowMap.autoUpdate = false;
        gl.shadowMap.needsUpdate = true;
        return () => { gl.shadowMap.autoUpdate = true; };
    }, [gl]);
    useFrame((_, delta) => {
        if (isBusy()) gl.shadowMap.needsUpdate = true;
        const a = seen.current.elements, b = camera.matrixWorld.elements;
        let most = 0;
        for (let i = 0; i < 16; i++) most = Math.max(most, Math.abs(b[i] - a[i]));
        seen.current.copy(camera.matrixWorld);
        if (most / Math.max(delta, 1 / 60) > STILL_SPEED) wake();     // two pictures close together: not a burst of speed
    });
    useEffect(() => {
        const input = () => wake();
        const kinds = ['pointermove', 'pointerdown', 'wheel', 'keydown', 'resize'] as const;
        for (const k of kinds) window.addEventListener(k, input, { passive: true });
        let raf = 0;
        let lastTick = performance.now();
        let refresh = 1000 / 60;      // how long the screen takes per refresh (measured): 4.2 ms at 240 Hz
        let ticks = 0;
        let lastDraw = 0;
        const loop = (now: number) => {
            raf = requestAnimationFrame(loop);
            const dt = now - lastTick;
            lastTick = now;
            if (dt < 100) refresh += (dt - refresh) * 0.05;
            let rate = now < busyUntil || follow.walking ? FRAMES.busy : 0;
            for (const r of needs.values()) rate = Math.max(rate, r);
            if (rate === 0) return;
            // every Nth refresh, so the pictures come evenly (240 Hz: every 4th for 60 a second; 144 Hz: every 2nd)
            ticks += 1;
            if (ticks < Math.max(1, Math.round(1000 / rate / refresh))) return;
            ticks = 0;
            // waking up after a still spell: the next picture's step starts now, not when the last one was drawn
            // (else a walking piece would leap a whole hex in its first picture)
            if (now - lastDraw > 250) clock.getDelta();
            lastDraw = now;
            invalidate();
        };
        raf = requestAnimationFrame(loop);
        return () => {
            cancelAnimationFrame(raf);
            for (const k of kinds) window.removeEventListener(k, input);
        };
    }, [invalidate, clock]);
    return null;
}
