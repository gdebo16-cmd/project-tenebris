// Waiting groups (step 21, TV2): monsters the DM places in the Map Editor wait, in a group the DM names ("Ambush",
// "Boss room"), until the DM reveals the group. Players and the TV don't get a waiting monster at all.
// Kept on the board's look as { "Ambush": [tokenId, ...] }: per board, no migration, and it survives fights.

export type Waiting = Record<string, number[]>;

export const MAX_GROUP_NAME = 40;
export const NEW_GROUP = 'Waiting';      // the group a monster goes in when the DM names none

// The board's waiting groups (an old board has none)
export function waitingOf(look: { waiting?: Waiting } | null | undefined): Waiting {
    return look?.waiting ?? {};
}

// A group name as typed: trimmed and cut to length; '' when there's nothing left
export function cleanGroupName(name: unknown): string {
    return typeof name === 'string' ? name.trim().slice(0, MAX_GROUP_NAME) : '';
}

// Put a token in a group (it leaves any other group it was in)
export function addWaiting(waiting: Waiting, group: string, tokenId: number): Waiting {
    const rest = dropWaiting(waiting, [tokenId]);
    return { ...rest, [group]: [...(rest[group] ?? []), tokenId] };
}

// Take tokens out of their groups (deleted from the board); a group left empty is gone
export function dropWaiting(waiting: Waiting, tokenIds: number[]): Waiting {
    const out: Waiting = {};
    for (const [group, ids] of Object.entries(waiting)) {
        const left = ids.filter((id) => !tokenIds.includes(id));
        if (left.length) out[group] = left;
    }
    return out;
}

// The group a token waits in, or null when it is on everyone's board
export function groupOf(waiting: Waiting, tokenId: number): string | null {
    for (const [group, ids] of Object.entries(waiting)) if (ids.includes(tokenId)) return group;
    return null;
}

// Reveal a group: it is no longer waiting. Returns the board's groups after, and the tokens it brought out.
export function revealGroup(waiting: Waiting, group: string): { waiting: Waiting; revealed: number[] } {
    const { [group]: revealed = [], ...rest } = waiting;
    return { waiting: rest, revealed };
}
