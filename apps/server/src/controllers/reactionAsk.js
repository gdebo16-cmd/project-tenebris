// Asking someone whether to use a reaction (turn economy E2b, spec item 11). The act that set the reaction off waits
// here (no database lock is held) until the answer comes or ASK_SECONDS pass, whichever is first. A player is asked on
// their own screens (socket room user:<id>), the DM for a monster (campaign:<id>:dm). Nobody connected: no question.
// The answer comes back through POST /api/reactions/:id (answerReaction).
import crypto from 'node:crypto';
import * as Monsters from '../models/monsterModel.js';

export const ASK_SECONDS = 10;      // Gabriel, 2026-11-30
const waiting = new Map();          // question id -> { to, keys, done(key) }

const roomOf = (to) => (to.userId ? `user:${to.userId}` : `campaign:${to.dmOf}:dm`);

// to: { userId } (a player) or { dmOf: campId } (the DM). question: { title, reactor, options: [{ key, name, detail }] },
// and optionally ask (the question's own words instead of "Use Pip's reaction?") and no (instead of "Don't").
// seconds: how long it waits (10 for a reaction; the DM's Hide decision gets longer, BA4)
// Answers the key of the reaction picked, or null (no, no answer in time, or nobody there to ask).
// onAsked (optional): called once the question has really gone out, so the actor's screens can say they're waiting.
export async function ask(io, to, question, onAsked = () => {}, seconds = ASK_SECONDS) {
    if (!io) return null;
    const room = roomOf(to);
    if ((await io.in(room).fetchSockets()).length === 0) return null;
    onAsked();
    const id = crypto.randomUUID();
    return new Promise((resolve) => {
        const done = (key) => {
            clearTimeout(timer);
            waiting.delete(id);
            io.to(room).emit('reaction-closed', { id });       // every screen of theirs closes the pop-up
            resolve(key);
        };
        const timer = setTimeout(() => done(null), seconds * 1000 + 500);     // a little grace for the network
        waiting.set(id, { to, keys: question.options.map((o) => o.key), done });
        io.to(room).emit('reaction-ask', { id, seconds, ...question });
    });
}

// POST /api/reactions/:id  body { key: string | null }  -> { ok: true }
// key: the reaction to use, or null for "no". Only the person asked may answer.
export async function answerReaction(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const entry = waiting.get(req.params.id);
    if (!entry) return res.status(410).json({ error: 'Too late: the moment has passed' });
    const mine = entry.to.userId ? entry.to.userId === req.session.userId : await Monsters.isDm(entry.to.dmOf, req.session.userId);
    if (!mine) return res.status(403).json({ error: "That question isn't yours" });
    const key = req.body?.key ?? null;
    if (key !== null && !entry.keys.includes(key)) return res.status(400).json({ error: 'That reaction was not offered' });
    entry.done(key);
    res.json({ ok: true });
}
