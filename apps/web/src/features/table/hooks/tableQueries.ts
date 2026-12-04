// Server data for the table (steps 12–13). Every change answers with the new state, which goes straight into the
// stored scene (setQueryData): one trip per click instead of two.
import type { ConditionRollChoice, ConditionRollKey } from '@tenebris/rules/afflictions'
import { useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import type { Feature, FeatureChange, SceneLook, Hex } from '@tenebris/rules/board';
import type { Area } from '@tenebris/rules/sight';
import type { ActChoice } from '@tenebris/rules/combat';
import type { TurnUses } from '@tenebris/rules/turns';
import { api } from '../../../api.ts';
import socket from '../../../utils/socket.js';
import { debugLog } from './tableDebug.ts';

export type Scene = {
    id: number;
    name: string;
    terrain: Record<string, string>;     // the rules: { "q,r": "wall" }
    surfaces: Record<string, string>;    // the looks: { "q,r": "cobble" } (unlisted hexes = DEFAULT_SURFACE)
    features: Record<string, Feature>;   // placed things: { "q,r": { kind: 'tree', size: 1 } }
    look: SceneLook;                     // mood, weather, room, map picture, heights
}

// The turn order the table shows (everyone sees it): whose turn, which round, and what each creature has used of its
// turn (turn economy E2: feet moved, Dashes, action / bonus action / reaction; by key "character:12", "monster:3")
// joining (Add to fight): players' characters the DM added to the running fight, waiting for their initiative roll
export type Turns = { round: number; turn: number; order: { kind: 'character' | 'monster'; id: number; name: string }[]; uses: TurnUses; lineup?: LineupView[];
    joining?: { kind: 'character' | 'monster'; id: number; name: string }[] };
// Initiate combat (board actions BA3): while the lineup is open (the order is still empty), who is in it, who is out
// (the DM's x), and who has rolled (a character's roll shows; a monster's stays the DM's)
export type LineupView = { kind: 'character' | 'monster'; id: number; name: string; out: boolean; rolled: boolean; roll: number | null };

export type Token = {
    id: number;
    kind: 'character' | 'monster' | 'summon';
    q: number;
    r: number;
    ownerId: number | null;     // null = the DM's
    name: string;
    portrait: string | null;
    monsterName: string | null;  // a monster's or summon's name in the pack ("Bandit"), even when nicknamed
    size: number | null;         // the pack's size id (1 Tiny, 2 Small, 3 Medium, 4 Large, 5 Enormous, 6 Titanic)
    characterId: number | null;  // which creature: to match the turn order
    monsterId: number | null;
    hp: { current: number; max: number; temp: number } | null;   // characters only
    health: string | null;      // 'Unhurt' | 'Wounded' | 'Bloodied' | 'Near death' | 'Down' (monsters show only this)
    conditions: string[];
    hidden?: true;              // hidden (actions A6): only its own side gets it, drawn faintly
    waiting?: string;           // TV2: the Map Editor group it waits in ("Ambush"): the DM's alone until revealed, drawn faintly
    running?: true;             // Dash out of combat (board actions BA4): the piece glides faster (looks only)
}

// What the DM can put on the table (only sent to the DM)
export type Placeable = {
    party: { characterId: number; name: string; ownerId: number; username: string }[];
    monsters: { id: number; name: string }[];
}

// A shape on the board: a spell area left behind, or one someone drew (step 17, spec: Overlays)
export type Overlay = { id: number; name: string; ownerId: number | null; area: Area; from: Hex | null; turnsLeft: number | null; countsTokenId: number | null };

// The fog (step 18): hexes the party sees now, and every hex it has seen. null = the fog is off.
export type Fog = { visible: string[]; explored: string[] };

// One entry in the table's feed: what an action did (step 17)
export type FeedEntry = {
    id: string; at: number; title: string; lines: string[];
    area: string[] | null;                     // hex keys the action covered (flashes on the board)
    outcomes: { tokenId: number; result: 'hit' | 'miss' | 'saved' | 'failed' | 'damage' | 'heal'; damage: number; heal: number }[];
    actorTokenId: number | null;
};

export type SceneData = {
    scene: Scene | null;
    isDm: boolean;               // this is the DM's view of the board (everything); false for players and the TV
    dmTools?: boolean;           // step 21: the TV's players' view, opened by the DM, who runs the session from it
    userId: number;              // who's asking: their tokens are the ones they can move
    tokens: Token[];
    overlays: Overlay[];
    fog: Fog | null;
    placeable?: Placeable;
    turns: Turns | null;           // null = no fight going on
    stopped?: string;              // a move only: why it ended short (A4: struck down by an opportunity attack)
}

// What token.place sends
export type PlaceRequest =
    | { kind: 'character'; characterId: number }
    | { kind: 'monster'; campaignMonsterId: number; group?: string }       // group: placed in the Map Editor, it waits (TV2)
    | { kind: 'summon'; monsterId: number; name: string; ownerId: number | null };      // monsterId: its stat block (E2c)

// Which board a page shows: "41" = campaign 41's live board (play session); "41@7" = board 7 in the map editor;
// "41~tv" = the live board as the players see it, on the DM's screen that is up on the TV (turn economy E6).
// Every hook below takes this "board" string, so the editor and the session keep separate copies of what they show.
export const campOf = (board: string) => board.split('@')[0].replace(/~tv$/, '');
export const editOf = (board: string) => (board.includes('@') ? Number(board.split('@')[1]) : null);
export const tvOf = (board: string) => board.endsWith('~tv');
export const sceneKey = (board: string) => ['campaign', board, 'scene'];

export function useScene(board: string) {
    const editId = editOf(board);
    return useQuery({
        queryKey: sceneKey(board),
        queryFn: () => {
            debugLog('loading the scene from the server');
            return api<SceneData>(editId ? `/api/scenes/${editId}/edit` : `/api/campaigns/${campOf(board)}/scene${tvOf(board) ? '?view=players' : ''}`);
        },
        refetchOnWindowFocus: false,       // the socket keeps it up to date; reloading on focus redrew the whole board
    });
}

export type Brush = { terrain: string | null; wallType?: string } | { surface: string | null } | { feature: Feature | null } | { height: number } | { cliff: boolean } | { roof: boolean } | { clear: true | 'paint' };

export function usePaint(campId: string) {
    const queryClient = useQueryClient();
    return useMutation({
        // a stroke of hexes and one brush: { terrain } (the rules), { surface } (the look), { feature }, { height },
        // or { clear: true } (the eraser: everything goes). null erases that one brush.
        mutationFn: ({ sceneId, hexes, ...brush }: { sceneId: number; hexes: { q: number; r: number }[] } & Brush) =>
            api<Pick<Scene, 'terrain' | 'surfaces' | 'features' | 'look'>>(`/api/scenes/${sceneId}/paint`, { method: 'POST', body: { hexes, ...brush } }),
        onSuccess: ({ terrain, surfaces, features, look }) => {
            if (tvOf(campId)) return;          // the TV gets the players' (fogged) ground from the table's news
            queryClient.setQueryData<SceneData>(sceneKey(campId), (old) =>
                old?.scene ? { ...old, scene: { ...old.scene, terrain, surfaces, features, look } } : old,
            );
        },
    });
}

// Object editor (O4): change one placed object. key = the hex it is saved under ("2,-1"). Answers like paint.
export function useChangeFeature(campId: string) {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ sceneId, key, ...change }: { sceneId: number; key: string } & FeatureChange) =>
            api<Pick<Scene, 'terrain' | 'surfaces' | 'features' | 'look'>>(`/api/scenes/${sceneId}/features/${encodeURIComponent(key)}`, { method: 'PATCH', body: change }),
        onSuccess: ({ terrain, surfaces, features, look }) => {
            if (tvOf(campId)) return;          // the TV gets the players' (fogged) ground from the table's news
            queryClient.setQueryData<SceneData>(sceneKey(campId), (old) =>
                old?.scene ? { ...old, scene: { ...old.scene, terrain, surfaces, features, look } } : old,
            );
        },
    });
}

// Placing, moving and removing tokens all answer with the whole scene, which replaces the stored one
function useTokenChange<Vars>(campId: string, send: (vars: Vars) => Promise<SceneData>) {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: send,
        // the TV (step 21) keeps the players' view: the DM's full answer isn't copied in; the table's news brings its own
        onSuccess: (answer) => { if (!tvOf(campId)) queryClient.setQueryData<SceneData>(sceneKey(campId), answer); },
    });
}

export function usePlaceToken(campId: string) {
    return useTokenChange(campId, ({ sceneId, q, r, place }: { sceneId: number; q: number; r: number; place: PlaceRequest }) =>
        api<SceneData>(`/api/scenes/${sceneId}/tokens`, { method: 'POST', body: { ...place, q, r } }));
}

// A move shows at once: the token starts walking the moment it's dropped, instead of waiting for the server's trip
// (Gabriel: play as smooth as possible). The server's answer then confirms it, or puts it where the server says (a
// walk that stopped early). If the server refuses, the token walks back to where it was and the page shows why.
// The answer is small (Gabriel, 2026-12-03: performance is a core rule): where the token ended and the turn order;
// the rest of the board (fog, the others' views) comes with the table's news, as for every other screen.
type MoveVars = { tokenId: number; q: number; r: number };
export type MoveAnswer = { moved: { tokenId: number; q: number; r: number }; turns: Turns | null; stopped?: string };
// Moves of this screen's own still on their way to the server: token id -> where it is going. News sent before the
// server saved such a move still has the piece where it was; it must not pull the piece back while the move is under
// way (Gabriel, 2026-12-03: "the character fazes back to where they were, or juts around"). n: which move, so an older
// move finishing doesn't clear a newer one.
const movesUnderWay = new Map<number, { q: number; r: number; n: number }>();
const withMovesUnderWay = (tokens: Token[]): Token[] =>
    movesUnderWay.size === 0 ? tokens : tokens.map((t) => { const to = movesUnderWay.get(t.id); return to ? { ...t, q: to.q, r: to.r } : t; });

export function useMoveToken(campId: string) {
    const queryClient = useQueryClient();
    const key = sceneKey(campId);
    const place = (tokenId: number, q: number, r: number, turns?: Turns | null) =>
        queryClient.setQueryData<SceneData>(key, (old) => old ? {
            ...old,
            tokens: old.tokens.map((t) => (t.id === tokenId ? { ...t, q, r } : t)),
            ...(turns !== undefined ? { turns } : {}),
        } : old);
    return useMutation({
        mutationFn: ({ tokenId, q, r }: MoveVars) => api<MoveAnswer>(`/api/tokens/${tokenId}/move`, { method: 'POST', body: { q, r } }),
        onMutate: async ({ tokenId, q, r }) => {
            await queryClient.cancelQueries({ queryKey: key });          // a scene still loading mustn't overwrite the move
            const was = queryClient.getQueryData<SceneData>(key)?.tokens.find((t) => t.id === tokenId);
            const n = (movesUnderWay.get(tokenId)?.n ?? 0) + 1;
            movesUnderWay.set(tokenId, { q, r, n });
            place(tokenId, q, r);
            return { was, n };
        },
        // answered (or refused): news can move this piece again, unless a newer move of it is under way
        onSettled: (_answer, _err, { tokenId }, context) => {
            if (movesUnderWay.get(tokenId)?.n === context?.n) movesUnderWay.delete(tokenId);
        },
        // refused: only this token goes back where it was (anything else that changed meanwhile stays)
        onError: (_err, { tokenId }, context) => {
            if (context?.was) place(tokenId, context.was.q, context.was.r);
        },
        onSuccess: ({ moved, turns }) => place(moved.tokenId, moved.q, moved.r, turns),
    });
}

export function useRemoveToken(campId: string) {
    return useTokenChange(campId, (tokenId: number) =>
        api<SceneData>(`/api/tokens/${tokenId}`, { method: 'DELETE' }));
}

// Step 14: live updates. Joins the campaign's room; when anyone paints or moves something, the server sends the new
// terrain and tokens ('table'), which go straight into the stored scene. This page's own isDm / userId / placeable
// stay as they are (they're about who's looking, not what's on the board).
type TableUpdate = { seq?: number; sceneId: number; terrain: Record<string, string>; surfaces: Record<string, string>; features: Record<string, Feature>; look: SceneLook; tokens: Token[]; overlays: Overlay[]; fog: Fog | null };

type PiecesUpdate = Pick<TableUpdate, 'seq' | 'sceneId' | 'tokens' | 'overlays' | 'fog'>;
// the copy already held when the new one is the same (so whatever is drawn from it isn't redrawn)
const same = <T,>(held: T, next: T): T => (JSON.stringify(held) === JSON.stringify(next) ? held : next);

export function useTableSync(campId: string) {
    const queryClient = useQueryClient();
    useEffect(() => {
        if (!campId) return;
        // the players' view (E6) stays out of the DM's room: the server then sends it only what players may see
        // the newest news so far (its seq): older news arriving late doesn't move the pieces back (tableNews.js tellTable).
        // Back to 0 on every (re)connect, as a restarted server counts from 1 again.
        let newest = 0;
        const isOld = (seq?: number) => { if (seq == null) return false; if (seq < newest) return true; newest = seq; return false; };
        const join = () => { newest = 0; socket.emit('join-campaign', campOf(campId), { view: tvOf(campId) ? 'players' : 'own' }); };
        // The whole board ('table', after the board itself changed). A part that didn't really change keeps the copy the
        // board already has: the 3D board redraws what it's handed anew, and a fresh copy of the same ground would
        // rebuild it all (Gabriel, 2026-12-03: performance is a core rule).
        const onTable = (update: TableUpdate) => {
            debugLog("socket: 'table' news (someone painted or moved)");
            const late = isOld(update.seq);      // late: its ground still counts, its pieces are out of date
            queryClient.setQueryData<SceneData>(sceneKey(campId), (old) =>
                old?.scene && old.scene.id === update.sceneId
                    ? { ...old, scene: { ...old.scene, terrain: same(old.scene.terrain, update.terrain), surfaces: same(old.scene.surfaces, update.surfaces),
                        features: same(old.scene.features, update.features), look: same(old.scene.look, update.look) },
                        ...(late ? {} : { tokens: withMovesUnderWay(update.tokens), overlays: update.overlays, fog: update.fog }) }
                    : old,
            );
        };
        // Only the pieces, overlays and fog changed ('table-pieces': a move, an act, an HP change): the ground is untouched
        const onPieces = (update: PiecesUpdate) => {
            debugLog("socket: 'table-pieces' news (a piece moved or changed)");
            if (isOld(update.seq)) return;
            queryClient.setQueryData<SceneData>(sceneKey(campId), (old) =>
                old?.scene && old.scene.id === update.sceneId ? { ...old, tokens: withMovesUnderWay(update.tokens), overlays: update.overlays, fog: same(old.fog, update.fog) } : old,
            );
        };
        socket.on('table-pieces', onPieces);
        // the DM opened the table for the first time: anyone waiting loads it
        const onOpened = () => queryClient.invalidateQueries({ queryKey: sceneKey(campId) });
        // the DM switched the table to another board: the session loads it (the editor keeps the board it's on)
        const onSwitch = () => {
            queryClient.invalidateQueries({ queryKey: boardsKey(campOf(campId)) });
            if (!editOf(campId)) queryClient.invalidateQueries({ queryKey: sceneKey(campId) });
        };
        socket.on('table-switch', onSwitch);

        socket.connect();
        if (socket.connected) join();
        socket.on('connect', join);              // also after a dropped connection comes back
        socket.on('table', onTable);
        const onTurns = ({ turns }: { turns: Turns | null }) =>
            queryClient.setQueryData<SceneData>(sceneKey(campId), (old) => (old ? { ...old, turns } : old));
        socket.on('turns', onTurns);
        // ?perf: note every time the connection drops or comes back
        const onConnect = () => debugLog('socket: connected');
        const onDisconnect = (reason: string) => debugLog('socket: disconnected:', reason);
        const onConnectError = (err: Error) => debugLog('socket: could not connect:', err.message);
        socket.on('connect', onConnect);
        socket.on('disconnect', onDisconnect);
        socket.on('connect_error', onConnectError);
        socket.on('table-opened', onOpened);
        // step 17: what actions did, for the feed and the effects on the board
        const onFeed = (entry: FeedEntry) => addToFeed(queryClient, campId, entry);
        socket.on('table-feed', onFeed);
        return () => {
            socket.off('table-feed', onFeed);
            socket.off('table-switch', onSwitch);
            socket.off('connect', join);
            socket.off('table', onTable);
            socket.off('table-pieces', onPieces);
            socket.off('turns', onTurns);
            socket.off('connect', onConnect);
            socket.off('disconnect', onDisconnect);
            socket.off('connect_error', onConnectError);
            socket.off('table-opened', onOpened);
            socket.disconnect();
        };
    }, [campId, queryClient]);
}

// The DM changes the scene's mood, weather, room or map picture
export function useSetLook(campId: string) {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ sceneId, ...change }: { sceneId: number } & Partial<SceneLook>) =>
            api<SceneLook>(`/api/scenes/${sceneId}/look`, { method: 'PUT', body: change }),
        onSuccess: (look, change) => {
            if (tvOf(campId)) return;          // the TV gets the players' look (known heights only) from the table's news
            queryClient.setQueryData<SceneData>(sceneKey(campId), (old) =>
                old?.scene ? { ...old, scene: { ...old.scene, look } } : old);
            // a new size or shape can trim the board on the server (terrain, objects, fog memory): fetch it again
            if ('radius' in change || 'shape' in change) queryClient.invalidateQueries({ queryKey: sceneKey(campId) });
        },
    });
}

// ---- Step 17: acting on the table ----

// The feed: the last few things that happened, newest first. Kept in the query cache so any component can read it.
export const feedKey = (campId: string) => ['campaign', campId, 'table-feed'];
const FEED_LENGTH = 8;

// answer: the entry came back from this screen's own request. On the TV (step 21) that's the DM's version (a monster's
// numbers), so it waits for the players' version, which the table's news brings ('table-feed').
function addToFeed(queryClient: ReturnType<typeof useQueryClient>, campId: string, entry: FeedEntry, answer = false) {
    if (answer && tvOf(campId)) return;
    queryClient.setQueryData<FeedEntry[]>(feedKey(campId), (old = []) =>
        old.some((e) => e.id === entry.id) ? old : [entry, ...old].slice(0, FEED_LENGTH));
}

export function useTableFeed(campId: string) {
    return useQuery({ queryKey: feedKey(campId), queryFn: () => [] as FeedEntry[], initialData: [] as FeedEntry[], staleTime: Infinity });
}

// What a token can do: its weapons and spells, with how far each reaches (only its owner or the DM may ask)
export type TokenActions = { tokenId: number; name: string; choices: ActChoice[]; slots: number[]; usedSlots: Record<string, number>; speedFt: number;
    reactions: { key: string; name: string; level: number }[];       // ready, offered when their moment comes (E2b)
    conditionRolls: ConditionRollChoice[] };                         // Break free, Pick up weapon, Bleeding save (A2b-2)

export function useTokenActions(tokenId: number | null) {
    return useQuery({
        queryKey: ['token-actions', tokenId],
        queryFn: () => api<TokenActions>(`/api/tokens/${tokenId}/actions`),
        enabled: tokenId != null,
        staleTime: 10_000,
    });
}

export type ActRequest = { tokenId: number; actionKey: string; castLevel?: number; target?: number; area?: Area; keepTurns?: number };

export function useTableAct(campId: string) {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ tokenId, ...body }: ActRequest) => api<FeedEntry>(`/api/tokens/${tokenId}/act`, { method: 'POST', body }),
        onSuccess: (entry, { tokenId }) => {
            addToFeed(queryClient, campId, entry, true);
            queryClient.invalidateQueries({ queryKey: ['token-actions', tokenId] });     // spell slots changed
        },
    });
}

// Dash (turn economy E2/E3): on the token's turn, uses its action and adds another full speed of movement. Every
// card follows from the 'turns' news; this screen gets the new turn order straight from the answer.
export function useDash(campId: string) {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (tokenId: number) => api<{ turns: Turns | null }>(`/api/tokens/${tokenId}/dash`, { method: 'POST' }),
        onSuccess: ({ turns }) => queryClient.setQueryData<SceneData>(sceneKey(campId), (old) => (old ? { ...old, turns } : old)),
    });
}

// Dodge (actions A3): on the token's turn, uses its action; attacks against it have disadvantage until its next turn.
export const useDodge = (campId: string) => useTurnMark(campId, 'dodge');
// Disengage (actions A5): on the token's turn, uses its action; its movement provokes no opportunity attacks this turn.
export const useDisengage = (campId: string) => useTurnMark(campId, 'disengage');
// Hide and Search (actions A6): each uses the action. Hide works only out of every foe's sight; Search finds hidden foes.
// Who is hidden then comes with the table (Token.hidden).
export const useHide = (campId: string) => useTurnMark(campId, 'hide');
export const useSearch = (campId: string) => useTurnMark(campId, 'search');

// End turn (board actions BA1): the creature whose turn it is ends it (its player, or the DM). key: that turn
// ("character:12"), so a second click can't end the next one too. The new turn order comes to every board as 'turns'.
export function useEndTurn(campId: string) {
    return useMutation({
        mutationFn: (key: string) => api<unknown>(`/api/campaigns/${campId}/end-turn`, { method: 'POST', body: { key } }),
    });
}

// The DM's fight steps on the board (Gabriel, 2026-12-03): End combat (clear) and Add to fight (join, with the
// creature's key "monster:5"). Every board hears the new turn order as 'turns'.
export function useFightStep(campId: string) {
    return useMutation({
        mutationFn: (body: { op: 'clear' } | { op: 'join'; key: string }) =>
            api<unknown>(`/api/campaigns/${campOf(campId)}/initiative`, { method: 'POST', body }),
    });
}

// Use an Object (actions A7): uses the action; what: a few words for the feed ("drinks a potion"), may be empty
export function useUseObject(campId: string) {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ tokenId, what }: { tokenId: number; what: string }) =>
            api<{ turns: Turns | null; entry: FeedEntry }>(`/api/tokens/${tokenId}/use-object`, { method: 'POST', body: { what } }),
        onSuccess: ({ turns, entry }) => {
            queryClient.setQueryData<SceneData>(sceneKey(campId), (old) => (old ? { ...old, turns } : old));
            addToFeed(queryClient, campId, entry, true);
        },
    });
}

// An action that only uses the action on the turn (Dodge, Disengage, Hide, Search). The answer carries the new turn
// order and the feed line.
function useTurnMark(campId: string, route: 'dodge' | 'disengage' | 'hide' | 'search') {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (tokenId: number) => api<{ turns: Turns | null; entry: FeedEntry }>(`/api/tokens/${tokenId}/${route}`, { method: 'POST' }),
        onSuccess: ({ turns, entry }) => {
            queryClient.setQueryData<SceneData>(sceneKey(campId), (old) => (old ? { ...old, turns } : old));
            addToFeed(queryClient, campId, entry, true);
        },
    });
}

// The conditions' buttons (A2b-2): Break free, Pick up weapon, the bleeding save. The answer is the feed line; the
// token's buttons change with its conditions, so they are asked for again.
export function useConditionRoll(campId: string) {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ tokenId, roll }: { tokenId: number; roll: ConditionRollKey }) =>
            api<FeedEntry>(`/api/tokens/${tokenId}/condition-roll`, { method: 'POST', body: { roll } }),
        onSuccess: (entry, { tokenId }) => {
            addToFeed(queryClient, campId, entry, true);
            queryClient.invalidateQueries({ queryKey: ['token-actions', tokenId] });
        },
    });
}

// The DM puts an affliction on a token, and says which token caused it (A2b-2). by: null when nothing did.
export function useAddAffliction(campId: string) {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ tokenId, condition, by }: { tokenId: number; condition: string; by: number | null }) =>
            api<FeedEntry>(`/api/tokens/${tokenId}/affliction`, { method: 'POST', body: { condition, by } }),
        onSuccess: (entry, { tokenId }) => {
            addToFeed(queryClient, campId, entry, true);
            queryClient.invalidateQueries({ queryKey: ['token-actions', tokenId] });
        },
    });
}

// Shapes on the board (overlay.add / overlay.remove). The board updates from the 'table' news.
export function useAddOverlay() {
    return useMutation({
        mutationFn: ({ sceneId, ...body }: { sceneId: number; name?: string; area: Area; from?: Hex; turns?: number | null; countsTokenId?: number | null }) =>
            api<unknown>(`/api/scenes/${sceneId}/overlays`, { method: 'POST', body }),
    });
}

export function useRemoveOverlay() {
    return useMutation({ mutationFn: (overlayId: number) => api<unknown>(`/api/overlays/${overlayId}`, { method: 'DELETE' }) });
}

// Step 18: the DM hides the whole map again
export function useResetFog() {
    return useMutation({ mutationFn: (sceneId: number) => api<unknown>(`/api/scenes/${sceneId}/fog/reset`, { method: 'POST' }) });
}

// Clear map: the DM starts the map over (tokens stay). Answers like paint.
export function useClearMap(campId: string) {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (sceneId: number) => api<Pick<Scene, 'terrain' | 'surfaces' | 'features' | 'look'>>(`/api/scenes/${sceneId}/clear`, { method: 'POST' }),
        onSuccess: ({ terrain, surfaces, features, look }) => { if (!tvOf(campId)) queryClient.setQueryData<SceneData>(sceneKey(campId), (old) =>
            old?.scene ? { ...old, scene: { ...old.scene, terrain, surfaces, features, look } } : old); },
    });
}

// ---- The board library (map editor) and the live board (play session) ----

export type BoardInfo = { id: number; name: string; isActive: boolean; tokenCount: number };
export const boardsKey = (campId: string) => ['campaign', campId, 'boards'];

export function useBoards(campId: string) {
    return useQuery({ queryKey: boardsKey(campId), queryFn: () => api<{ scenes: BoardInfo[] }>(`/api/campaigns/${campId}/scenes`) });
}

function useBoardChange<Vars, Answer>(campId: string, send: (vars: Vars) => Promise<Answer>) {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: send,
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: boardsKey(campId) });
            queryClient.invalidateQueries({ queryKey: sceneKey(campId) });     // the live board may have changed
        },
    });
}

// A new board (copyFrom: start from another board's map)
export const useCreateBoard = (campId: string) => useBoardChange(campId, (v: { name: string; copyFrom?: number }) =>
    api<{ id: number; name: string }>(`/api/campaigns/${campId}/scenes`, { method: 'POST', body: v }));
export const useRenameBoard = (campId: string) => useBoardChange(campId, ({ id, name }: { id: number; name: string }) =>
    api<unknown>(`/api/scenes/${id}`, { method: 'PATCH', body: { name } }));
export const useDeleteBoard = (campId: string) => useBoardChange(campId, (id: number) =>
    api<unknown>(`/api/scenes/${id}`, { method: 'DELETE' }));
// The DM puts a board on the table: everyone's session switches to it
export const useSetLiveBoard = (campId: string) => useBoardChange(campId, (sceneId: number) =>
    api<unknown>(`/api/campaigns/${campId}/active-scene`, { method: 'PUT', body: { sceneId } }));
