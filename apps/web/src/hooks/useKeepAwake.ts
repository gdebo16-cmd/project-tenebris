// Keeps the server awake while someone is playing (Gabriel, 2026-12-03: no paid services). The site runs on Render's
// free plan, which puts the server to sleep after 15 minutes without a visit; the next visit then waits 30-60 seconds
// while it starts again. A long roleplay stretch with nobody clicking could do that mid-session.
//
// So while a play page is open (the board, the TV, the phone remote, the DM page), it asks the server's /health every
// few minutes: a tiny request that touches nothing. When everyone closes the game, the server sleeps as before (which
// keeps the free plan's monthly hours for when they're needed).
import { useEffect } from 'react';

const EVERY_MS = 5 * 60_000;      // well inside the 15 minutes before the server sleeps

export function useKeepAwake() {
    useEffect(() => {
        const ping = () => { fetch('/health', { cache: 'no-store' }).catch(() => {}); };   // a miss is fine: the next one tries again
        const timer = setInterval(ping, EVERY_MS);
        return () => clearInterval(timer);
    }, []);
}
