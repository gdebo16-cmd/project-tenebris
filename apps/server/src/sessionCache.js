// Recently read logins kept in memory, so a request doesn't wait a database trip just to know who's asking
// (Gabriel, 2026-12-03: performance is a core rule; every request, and every move, began with that trip).
//
// It sits in front of the session store (connect-pg-simple, index.js): a login read in the last few minutes comes
// from memory; one saved (logging in) is kept in memory and saved to the database as before; one destroyed (logging
// out) is forgotten at once. A session past its expiry is never handed out. The server runs as one process, so its
// memory sees every login and logout.
const KEEP_MS = 5 * 60_000;     // how long a read login is trusted from memory
const MAX_KEPT = 5_000;         // more than the site will have at once; the oldest goes first

export function withSessionCache(store) {
    const kept = new Map();      // session id -> { session, at }
    const read = store.get.bind(store);
    const save = store.set.bind(store);
    const forget = store.destroy.bind(store);

    const remember = (sid, session) => {
        kept.delete(sid);
        kept.set(sid, { session: structuredClone(session), at: Date.now() });
        if (kept.size > MAX_KEPT) kept.delete(kept.keys().next().value);
    };
    const expired = (session) => {
        const expires = session?.cookie?.expires;
        return !!expires && new Date(expires).getTime() <= Date.now();
    };

    store.get = (sid, done) => {
        const hit = kept.get(sid);
        if (hit && Date.now() - hit.at < KEEP_MS && !expired(hit.session)) return done(null, structuredClone(hit.session));
        kept.delete(sid);
        read(sid, (err, session) => {
            if (!err && session) remember(sid, session);
            done(err, session);
        });
    };
    store.set = (sid, session, done) => {
        remember(sid, session);
        save(sid, session, (err) => {
            if (err) kept.delete(sid);           // not saved: don't trust the copy either
            done?.(err);
        });
    };
    store.destroy = (sid, done) => {
        kept.delete(sid);
        forget(sid, done);
    };
    return store;
}
