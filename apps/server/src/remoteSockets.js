// The phone remote's live news (step 20, spec docs/specs/phone-controller.md), on the socket (index.js calls these).
//
//   'tv-up'  (P3)  the DM's TV says which hex side points up on its screen (0-5, HEX_DIRECTIONS in @tenebris/rules);
//                  every phone at the table turns its pad arrows to match. A phone that joins gets the latest at once.
//   'remote-open' / 'remote-closed'  (P4)  a player's phone remote opened or closed. While it's open, their laptop's
//                  board doesn't offer them moves or actions (Gabriel: one device at a time). Everyone at the table
//                  hears the list as 'remotes' { campaignId, userIds }.
//
// Both are kept in memory: a restart forgets them until the TV's camera next turns (phones use north up meanwhile)
// and until each phone reconnects (which it does by itself, and says it's open again).
import pool from './db.js';

const tvUp = new Map();          // campaignId -> the side that is up on its TV
const remotes = new Map();       // campaignId -> Map(userId -> how many remotes that person has open)

const isMember = async (campId, userId, role) => {
    const { rows } = await pool.query(
        `SELECT role FROM campaign_members WHERE campaign_id = $1 AND user_id = $2`, [campId, userId]);
    return !!rows[0] && (!role || rows[0].role === role);
};
const remoteList = (campId) => [...(remotes.get(campId)?.keys() ?? [])];

// After join-campaign: what a newcomer to the table needs to know straight away
export function greetRemote(socket, campId) {
    if (tvUp.has(campId)) socket.emit('tv-up', { up: tvUp.get(campId) });
    socket.emit('remotes', { campaignId: campId, userIds: remoteList(campId) });
}

export function listenForRemote(io, socket, userId) {
    const tellRemotes = (campId) => io.to(`campaign:${campId}`).emit('remotes', { campaignId: campId, userIds: remoteList(campId) });

    socket.on('tv-up', async (campaignId, up) => {
        const campId = Number(campaignId);
        if (!Number.isInteger(campId) || !Number.isInteger(up) || up < 0 || up > 5) return;
        // only the tale's DM (the TV is the DM's screen)
        if (!socket.data.dmOf?.has(campId)) {
            if (!(await isMember(campId, userId, 'dm'))) return;
            (socket.data.dmOf ??= new Set()).add(campId);
        }
        if (tvUp.get(campId) === up) return;
        tvUp.set(campId, up);
        io.to(`campaign:${campId}`).emit('tv-up', { up });
    });

    // this socket's remote is no longer open (closed, or the phone dropped off)
    const closeRemote = () => {
        const campId = socket.data.remoteOf;
        if (campId == null) return;
        socket.data.remoteOf = null;
        const users = remotes.get(campId);
        const left = (users?.get(userId) ?? 1) - 1;
        if (left > 0) users.set(userId, left); else users?.delete(userId);
        tellRemotes(campId);
    };
    socket.on('remote-open', async (campaignId) => {
        const campId = Number(campaignId);
        if (!Number.isInteger(campId) || socket.data.remoteOf === campId) return;
        if (!(await isMember(campId, userId))) return;
        closeRemote();
        socket.data.remoteOf = campId;
        if (!remotes.has(campId)) remotes.set(campId, new Map());
        const users = remotes.get(campId);
        users.set(userId, (users.get(userId) ?? 0) + 1);
        tellRemotes(campId);
    });
    socket.on('remote-closed', closeRemote);
    socket.on('disconnect', closeRemote);
}
