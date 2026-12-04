// What the DM page reads and saves per campaign (R5.7): the party, the notes and the turn order.
import pool from '../db.js';

// Each member's finished character in this campaign, with its owner (the sheet is loaded as the owner)
export async function partyOf(campId) {
    const { rows } = await pool.query(
        `SELECT m.user_id, u.username, m.character_id
         FROM campaign_members m
         JOIN users u ON u.id = m.user_id
         JOIN characters ch ON ch.id = m.character_id AND ch.user_id = m.user_id AND NOT ch.is_draft
         WHERE m.campaign_id = $1
         ORDER BY m.joined_at`,
        [campId]);
    return rows;
}

export async function getDmState(campId) {
    const { rows } = await pool.query(`SELECT id, name, dm_notes, initiative FROM campaigns WHERE id = $1`, [campId]);
    return rows[0];
}

export async function saveNotes(campId, notes) {
    const { rows } = await pool.query(`UPDATE campaigns SET dm_notes = $2 WHERE id = $1 RETURNING dm_notes`, [campId, notes]);
    return rows[0];
}

export async function saveInitiative(campId, state) {
    const { rows } = await pool.query(
        `UPDATE campaigns SET initiative = $2 WHERE id = $1 RETURNING initiative`, [campId, state == null ? null : JSON.stringify(state)]);
    return rows[0];
}

// The campaigns this character plays in (board actions BA3: its sheet's initiative roll goes to their lineups)
export async function campaignsWithCharacter(characterId) {
    const { rows } = await pool.query(`SELECT campaign_id FROM campaign_members WHERE character_id = $1`, [characterId]);
    return rows.map((r) => r.campaign_id);
}

// Change the turn order safely (turn economy E2). A move, an act, a Dash and the DM's "Next turn" all read and rewrite
// the same saved turn order, and nothing may be lost when two arrive together.
//   work(raw) gets the saved turn order (or null: no fight) and answers:
//     { error }                      nothing is saved
//     { initiative: newState, ... }  the new turn order is saved; the whole answer is handed back
//     anything else                  saved as it was (nothing to change)
// Two database trips (Gabriel, 2026-12-03: performance is a core rule): read the turn order, then save the new one
// only if it is still what was read. If someone changed it meanwhile, it's read again and work runs again (work must
// not save anything itself: what it decided, its dice included, was never shown or kept, so trying again is fair).
// A work that writes other things in the same transaction takes a second argument, `client`, and gets the locked
// version below instead (begin, lock, its writes, save, commit).
export async function withTurnOrder(campId, work) {
    if (work.length >= 2) return withLockedTurnOrder(campId, work);
    for (let tries = 0; tries < 6; tries++) {
        const { rows } = await pool.query(`SELECT initiative FROM campaigns WHERE id = $1`, [campId]);
        const before = rows[0]?.initiative ?? null;
        const out = await work(before);
        if (out?.error || !(out && 'initiative' in out)) return out;
        const saved = await pool.query(
            `UPDATE campaigns SET initiative = $2::jsonb WHERE id = $1 AND initiative IS NOT DISTINCT FROM $3::jsonb`,
            [campId, out.initiative == null ? null : JSON.stringify(out.initiative), before == null ? null : JSON.stringify(before)]);
        if (saved.rowCount > 0) return out;
    }
    return { status: 409, error: 'The turn order kept changing: try again' };
}

// The locked version: work(raw, client) also writes through `client` in the same transaction; if it throws (a taken
// hex, say), everything it did is undone too.
async function withLockedTurnOrder(campId, work) {
    const client = await pool.connect();
    try {
        await client.query('BEGIN');
        const { rows } = await client.query(`SELECT initiative FROM campaigns WHERE id = $1 FOR UPDATE`, [campId]);
        const out = await work(rows[0]?.initiative ?? null, client);
        if (out?.error) {
            await client.query('ROLLBACK');
            return out;
        }
        if (out && 'initiative' in out) {
            await client.query(`UPDATE campaigns SET initiative = $2 WHERE id = $1`,
                [campId, out.initiative == null ? null : JSON.stringify(out.initiative)]);
        }
        await client.query('COMMIT');
        return out;
    } catch (error) {
        await client.query('ROLLBACK');
        throw error;
    } finally {
        client.release();
    }
}

// A token's move in ONE database trip (Gabriel, 2026-12-03: performance is a core rule; withTurnOrder above takes four:
// begin, lock, update, commit). The move was planned from `before`, the turn order as it was read. If the move spends
// movement (`after`: the new turn order), both are saved only if the turn order is still exactly `before`: then two
// quick moves can't both spend the same feet. Answers true when saved, false when the turn order changed meanwhile
// (read it again and plan again). Throws the database's "unique" error (23505) when the hex is taken: nothing is saved.
//   before / after: initiative objects (or null); after === undefined: the move spends nothing (out of a fight)
export async function saveMove(campId, { tokenId, q, r, before, after }) {
    if (after === undefined) {
        await pool.query(`UPDATE tokens SET q = $1, r = $2 WHERE id = $3`, [q, r, tokenId]);
        return true;
    }
    const { rows } = await pool.query(
        `WITH turn AS (
             UPDATE campaigns SET initiative = $2::jsonb
             WHERE id = $1 AND initiative IS NOT DISTINCT FROM $3::jsonb
             RETURNING id
         ), moved AS (
             UPDATE tokens SET q = $5, r = $6 WHERE id = $4 AND EXISTS (SELECT 1 FROM turn) RETURNING id
         )
         SELECT (SELECT count(*) FROM turn)::int AS saved`,
        [campId, after == null ? null : JSON.stringify(after), before == null ? null : JSON.stringify(before), tokenId, q, r]);
    return rows[0].saved > 0;
}
