// Adds a Server-Timing header to every response: how long the server took, in milliseconds.
// Browser DevTools shows it under Network -> (a request) -> Timing -> "Server Timing".
// Put it first, before the session middleware, so the session's database read is counted too.
//
// Reading it: Timing's "Waiting for server response" minus this number is the network trip.
//
// It also writes slow requests to the log (Render's Logs page): one that took over 5 s, and one still unanswered after
// 15 s (a hang never finishes, so it would otherwise leave no trace). Only the method and path, never the query or body.
const SLOW_MS = 5_000;
const STUCK_MS = 15_000;

export function serverTiming(req, res, next) {
    const start = process.hrtime.bigint();
    const elapsed = () => Number(process.hrtime.bigint() - start) / 1e6;
    const what = `${req.method} ${req.originalUrl.split('?')[0]}`;

    const writeHead = res.writeHead;
    // Headers are sent at writeHead, so measure just before it
    res.writeHead = function (...args) {
        if (!res.headersSent) res.setHeader('Server-Timing', `total;dur=${elapsed().toFixed(1)}`);
        return writeHead.apply(this, args);
    };

    const stuck = setTimeout(() => console.warn(`Still waiting: ${what} has had no answer for ${STUCK_MS / 1000} s`), STUCK_MS);
    res.on('finish', () => {
        clearTimeout(stuck);
        const ms = elapsed();
        if (ms > SLOW_MS) console.warn(`Slow request: ${what} took ${(ms / 1000).toFixed(1)} s`);
    });
    res.on('close', () => clearTimeout(stuck));   // the browser gave up or left: nothing more to wait for
    next();
}
