import { Vector3 } from 'three'
import { type Token } from '../../../features/table/hooks/tableQueries.ts'

// Where the walking token is. The walking token writes it every frame, the camera reads it every frame.
export const follow = { at: new Vector3(), walking: false, id: null as Token['id'] | null }

// Where each piece is DRAWN right now (token id -> its foot on the ground), written by the piece every frame.
// A move changes where a token IS at once, while its piece is still walking there; the turn ring, its spotlight and
// the camera read this so they stay with the piece instead of jumping to where it is going (Gabriel, 2026-12-03:
// "the second you click where you want to go is when the jitter happens").
export const drawnAt = new Map<Token['id'], Vector3>()

// The spot to show something at: where that piece is drawn, else (not drawn yet) where it stands
export function spotOf(tokenId: Token['id'] | null | undefined, at: [number, number, number]): [number, number, number] {
    const d = tokenId == null ? undefined : drawnAt.get(tokenId);
    return d ? [d.x, d.y, d.z] : at;
}
