// Keeps the phone's screen on while the remote is open (Gabriel, 2026-12-03), so it doesn't go dark between turns.
// Uses the browser's Screen Wake Lock: navigator.wakeLock.request('screen') gives back a "sentinel"; while it is held,
// the screen stays on. The browser lets go of it by itself whenever the page is hidden (another app, the phone
// locked), so it has to be asked for again when the page comes back. Old browsers without it: nothing happens.
import { useEffect } from 'react';

export function useWakeLock() {
    useEffect(() => {
        if (!('wakeLock' in navigator)) return;    // an old browser: the screen just sleeps as normal
        let lock = null as WakeLockSentinel | null;   // the lock while it's held
        let stopped = false;                       // the remote was closed: don't ask again

        // ask for the lock; a refusal (low battery, the tab not in front yet) is ignored: the screen just sleeps as normal
        const ask = () => {
            if (stopped || document.visibilityState !== 'visible') return;
            navigator.wakeLock.request('screen').then((l) => { lock = l; }, () => {});
        };
        ask();                                                  // now
        document.addEventListener('visibilitychange', ask);     // and each time the page comes back into view

        return () => {
            stopped = true;
            document.removeEventListener('visibilitychange', ask);
            lock?.release();
        };
    }, []);
}
