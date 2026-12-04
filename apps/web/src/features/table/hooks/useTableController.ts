import { useMemo, useState, useRef, useEffect, useCallback } from 'react'
import { boardOf, boardHexes, findWalk, wallsOf, sightOf, hexKey, hexFromKey, objectKeyAt, modelFootprint, TURNS, NEW_GROUP, type SceneLook, type Hex, type Feature, type FeatureChange } from '@tenebris/rules/board'
import { shownTurn } from '../../../components/table/board/models/BoardModels.tsx'
import { useParams, useSearchParams } from 'react-router'
import { useScene, usePaint, usePlaceToken, useMoveToken, useRemoveToken, useTableSync, useSetLook, useTableFeed, useTableAct, useAddAffliction, useAddOverlay, useRemoveOverlay, useResetFog, useClearMap, useChangeFeature, useTokenActions, type Token, type PlaceRequest } from './tableQueries.ts'
import { DECLARE, useDeclareAttack } from './attackQueries.ts'
import { useRemotesOpen } from './remoteQueries.ts'
import { turnBudgetOf, tokenKey } from './turnBudget.ts'
import { FEET_PER_HEX } from '@tenebris/rules/board'
import { visibleFrom } from '@tenebris/rules/sight'
import { type CameraStyle } from '../../../components/table/board/BoardCamera.tsx'
import { type Tool, type Acting, PAINT_TOOLS } from './tableTypes.ts'
import { frameOf } from '../../../components/table/board/ground/hexMath.ts'
import { gridLines, NO_OVERLAYS, brushOf, noticesFrom, messageOf, wasDrag, brushAround } from './tableUtils.ts'
import { tokenFor } from '../../../components/table/panels/TurnBar.tsx'
import { hexToWorld, liftOf } from '../../../components/table/board/ground/TableScenery.tsx'
import { type ThreeEvent } from '@react-three/fiber'
import { type Area } from '@tenebris/rules/sight'

// All the table's state, data and click handling in one place: TablePage.tsx, TablePanels.tsx and BoardCanvas.tsx read from it.
export function useTableController(mode: 'session' | 'editor', editSceneId: number | null) {
    const { campId = '' } = useParams();
    const [search] = useSearchParams();
    const editing = mode === 'editor';
    const tv = !editing && search.get('tv') === '1';           // E6: the players' view, for the screen on the TV
    const board = editing && editSceneId ? `${campId}@${editSceneId}` : tv ? `${campId}~tv` : campId;   // which board this page shows (tableQueries)
    const { data, error } = useScene(board);
    const terrain = data?.scene?.terrain ?? {};
    const paint = usePaint(board);
    const place = usePlaceToken(board);
    const move = useMoveToken(board);
    const remove = useRemoveToken(board);
    useTableSync(board);                       // other people's paints and moves appear here as they happen
    const [cameraStyle, setCameraStyle] = useState<CameraStyle>(mode === 'editor' ? 'map' : '3d');   // painting from above; play at an angle
    // the camera's helpers (BoardCamera.tsx): Follow the turn, the slow Showcase circle, and the TV director (on for the TV)
    const [followTurn, setFollowTurn] = useState(true);
    const [showcase, setShowcase] = useState(false);
    const [director, setDirector] = useState(tv);
    const [fitKey, setFitKey] = useState(0);                            // counts up each Fit: the camera glides back to the whole board
    const surfaces = data?.scene?.surfaces ?? {};
    const features = data?.scene?.features ?? {};
    const walls = useMemo(() => wallsOf(terrain, features), [terrain, features]);   // walls + trees, boulders, pillars
    const look: SceneLook = data?.scene?.look ?? {};
    // this board's outline (B3): a hexagon of its radius (old boards: 12), a rectangle or a square
    const outline = boardOf(look);
    const outlineKey = JSON.stringify(outline);
    const frame = useMemo(() => frameOf(outline), [outlineKey]);     // where it sits in the world; changes only with its size or shape
    const radius = frame.reach;                                      // how big it is, for the lights, weather and room
    const hexes = useMemo(() => boardHexes(frame.board), [frame]);       // the grid changes only with the board's size or shape
    const heights = useMemo(() => look.heights ?? {}, [look.heights]);
    const setLook = useSetLook(board);
    // sharpness: fixed for the whole visit. (Changing it on the fly resized the drawing surface mid-game, which
    // flashed a black box over part of the screen.)
    const dpr = Math.min(2, window.devicePixelRatio);
    const showPerf = new URLSearchParams(window.location.search).has('perf');   // /table?perf shows a frame counter
    const noEffects = new URLSearchParams(window.location.search).has('nofx');
    const [tool, setTool] = useState<Tool>({ type: 'move' });
    const [selected, setSelected] = useState<number | null>(null);    // the token about to move
    const [placing, setPlacing] = useState('');                       // 'character:3', 'monster:7' or 'summon'
    const [summonName, setSummonName] = useState('');
    const [summonOwner, setSummonOwner] = useState('');               // a player's user id, or '' for the DM
    const [placeGroup, setPlaceGroup] = useState('');                 // TV2: the Map Editor group a monster waits in ("Ambush")
    const [summonKind, setSummonKind] = useState('');                 // the stat block it gets: a monster's id from the pack (E2c)
    const [message, setMessage] = useState('');
    // Token names are page elements drawn over the board. They go in the board's own box: without a box named
    // here, drei puts them next to the canvas, and the first one can be made before that spot exists and get lost.
    const boardRef = useRef<HTMLDivElement>(null);
    const lines = useMemo(() => gridLines(hexes, heights), [hexes, heights]);

    // Two different things (step 21, the TV runs the session; Gabriel, 2026-12-03: "player display needs the same bar"):
    //   seesAsDm : this board holds the DM's view (everything). Only what's DRAWN follows it (the fog): on the TV it's
    //              false, so the room sees the players' view: their fog, no monster HP, no hidden monsters.
    //   isDm     : this person may use the DM's tools here: the DM's own board, and the TV the DM opened (dmTools).
    const seesAsDm = data?.isDm ?? false;
    const isDm = seesAsDm || !!data?.dmTools;
    const tokens = data?.tokens ?? [];
    // ---- step 17: acting, shapes on the board, the feed. Step 18: the fog. ----
    const overlays = data?.overlays ?? NO_OVERLAYS;
    const fog = editing ? null : data?.fog ?? null;     // the editor always shows the whole board
    const feed = useTableFeed(board).data;
    const tableAct = useTableAct(board);
    const addAffliction = useAddAffliction(board);
    const declare = useDeclareAttack();
    const addOverlay = useAddOverlay();
    const removeOverlay = useRemoveOverlay();
    const resetFog = useResetFog();
    const [acting, setActing] = useState<Acting | null>(null);
    // ---- the map editor: paint tools work by clicking or dragging; brush = how many rings around the mouse ----
    const [brush, setBrush] = useState(0);
    const clearMap = useClearMap(board);
    // Sweep (the DM's pointer): a drag across the board selects every object it passes, instead of turning the camera
    const [sweep, setSweep] = useState(false);
    const sweeping = isDm && tool.type === 'move' && sweep;
    const painting = isDm && (PAINT_TOOLS.includes(tool.type) || sweeping);   // (the Delete tool is one: 'erase')
    function paintHexes(hexes: Hex[]) {
        const what = brushOf(tool);
        if (!data?.scene || !what || hexes.length === 0) return;
        paint.mutate({ sceneId: data.scene.id, hexes, ...what }, done);
    }
    // ---- the Delete tool (table toolbar TB5, spec: docs/specs/table-toolbar.md) ----
    // A click removes ONE thing, the top one: a token on that hex, else the object covering it, else what is painted
    // there. A drag removes what eraseWhat says, from every hex under the brush: 'all' (objects and painted ground),
    // 'objects' or 'ground'. Tokens are never swept away: each one is a click, and asks first.
    // In a Play Session nothing is painted by hand, so a drag removes objects only.
    const [eraseWhat, setEraseWhat] = useState<EraseWhat>('all');
    const erasing: EraseWhat = editing ? eraseWhat : 'objects';
    const lastDelete = useRef({ key: '', at: 0 });
    function deleteAt(hexes: Hex[], click: Hex | null) {
        if (!data?.scene || hexes.length === 0) return;
        const sceneId = data.scene.id;
        if (click) {
            // a click on a tree or a wall reaches here twice (from the object itself and from the board under it):
            // the second one, a moment later on the same hex, is the same click and is dropped
            const key = hexKey(click), now = Date.now();
            if (lastDelete.current.key === key && now - lastDelete.current.at < 400) return;
            lastDelete.current = { key, at: now };
            const token = tokens.find((t) => t.q === click.q && t.r === click.r);
            if (token) {
                if (!window.confirm(`Remove ${token.name} from the board?`)) return;
                return remove.mutate(token.id, { onSuccess: () => { setSelected(null); setMessage(''); }, onError: (err) => setMessage(messageOf(err)) });
            }
            const objectKey = objectKeyAt(features, key);
            const objectHex = objectKey ? hexFromKey(objectKey) : null;
            if (objectHex) return paint.mutate({ sceneId, hexes: [objectHex], feature: null }, done);
        }
        // the objects under the stroke, by the hex each is saved under (a house covers several: it goes whole)
        const objectHexes = erasing === 'ground' ? [] : [...new Set(hexes.map((h) => objectKeyAt(features, hexKey(h))).filter((k): k is string => !!k))]
            .map(hexFromKey).filter((h): h is Hex => !!h);
        const removeObjects = () => objectHexes.length > 0 && paint.mutate({ sceneId, hexes: objectHexes, feature: null }, done);
        if (erasing === 'objects') return removeObjects();
        // the ground first, then the objects: one after the other, so the two saves never cross
        paint.mutate({ sceneId, hexes, clear: 'paint' }, { onSuccess: () => { setMessage(''); if (erasing === 'all') removeObjects(); }, onError: done.onError });
    }
    // a finished stroke from the board: the Delete tool has its own rule, every other brush paints
    // when the last drag ended: an object's click straight after it is the same press, and is dropped (two saves at once
    // would each save over the other)
    const lastDrag = useRef(0);
    function strokeOn(hexes: Hex[], click: Hex | null) {
        if (!click) lastDrag.current = Date.now();
        if (sweeping) sweepSelect(hexes);
        else if (tool.type === 'erase') deleteAt(hexes, click);
        else paintHexes(hexes);
    }
    // ---- object editor (O3): the DM's pointer selects objects. An object is known by the hex it is saved under ("2,-1"). ----
    // Several can be selected at once (Shift + click, or Sweep): then the card offers what works on all of them (Delete).
    const [picked, setPicked] = useState<string[]>([]);
    const selecting = isDm && tool.type === 'move';       // the DM, in the Map Editor and in a Play Session (Gabriel, 2026-11-30)
    useEffect(() => { if (tool.type !== 'move') setPicked([]); }, [tool.type]);   // another tool: nothing stays selected
    // every selected object as the board and the card need it; an object that is gone (erased, the board cleared) drops out
    const selectedObjects = useMemo<SelectedObject[]>(() => {
        if (!selecting) return [];
        return picked.flatMap((key) => {
            const feature = features[key];
            const hex = hexFromKey(key);
            return feature && hex ? [{ key, hex, feature, covers: modelFootprint(hex, feature) }] : [];
        });
    }, [selecting, picked, features]);
    // turning, sizing, moving and copying work on one object at a time
    const selectedObject = selectedObjects.length === 1 ? selectedObjects[0] : null;
    const setPickedObject = (key: string | null) => setPicked(key ? [key] : []);
    // a click: that object alone (empty ground: nothing). With Shift: add it to the selection, or take it off again.
    // A click on an object reaches here twice (from the object, then from the board under it): the second, a moment
    // later on the same object, is the same click and is dropped. (Without this, Shift + click added it, then took it off.)
    const lastPick = useRef({ key: '', at: 0 });
    function pickAt(hex: Hex, add: boolean) {
        const key = objectKeyAt(features, hexKey(hex));
        const now = Date.now();
        if (key && lastPick.current.key === key && now - lastPick.current.at < 400) return;
        lastPick.current = { key: key ?? '', at: now };
        if (!add) return setPickedObject(key);
        if (key) setPicked((keys) => (keys.includes(key) ? keys.filter((k) => k !== key) : [...keys, key]));
    }
    // a sweep: every object under the stroke joins the selection; a click on empty ground clears it
    function sweepSelect(hexes: Hex[]) {
        const found = [...new Set(hexes.map((h) => objectKeyAt(features, hexKey(h))).filter((k): k is string => !!k))];
        if (found.length === 0) return setPicked([]);
        setPicked((keys) => [...new Set([...keys, ...found])]);
    }
    // O4: turn and size. The server checks and saves; the board redraws from its answer (and a refusal shows as the message).
    const changeFeature = useChangeFeature(board);
    function changeObject(change: FeatureChange) {
        if (!data?.scene || !selectedObject) return;
        changeFeature.mutate({ sceneId: data.scene.id, key: selectedObject.key, ...change }, done);
    }
    // steps: 1 = one 60 degree step to the right (clockwise), -1 = to the left
    // Fast presses all count: while one turn is being saved, the next presses only move `turning.turn` (the facing
    // the DM wants). When the save comes back, one more save is sent if the wanted facing has moved on.
    const turning = useRef<{ key: string; turn: number } | null>(null);
    useEffect(() => { turning.current = null; }, [selectedObject?.key]);   // another object (or none): start again from what is on show
    function turnObject(steps: 1 | -1) {
        if (!data?.scene || !selectedObject) return;
        const { key } = selectedObject;
        const saving = turning.current?.key === key ? turning.current : null;
        const turn = ((saving ? saving.turn : shownTurn(selectedObject.hex, selectedObject.feature)) + steps + TURNS) % TURNS;
        turning.current = { key, turn };
        if (!saving) saveTurn(data.scene.id, key, turn);
    }
    function saveTurn(sceneId: number, key: string, turn: number) {
        changeFeature.mutateAsync({ sceneId, key, turn }).then(() => {
            setMessage('');
            const wanted = turning.current;
            if (wanted?.key === key && wanted.turn !== turn) saveTurn(sceneId, key, wanted.turn);   // more presses came in meanwhile
            else if (wanted?.key === key) turning.current = null;
        }, (err: unknown) => {
            if (turning.current?.key === key) turning.current = null;   // refused: the object faces the way it did
            setMessage(messageOf(err));
        });
    }
    const sizeObject = (size: number) => changeObject({ size });
    // O5: move, duplicate, delete. Move and Duplicate wait for one more click on the board (objectMode says which).
    const [objectMode, setObjectMode] = useState<ObjectMode>(null);
    const hasObject = selectedObjects.length > 0;
    useEffect(() => { if (!selectedObject) setObjectMode(null); }, [selectedObject?.key]);
    const refused = (err: unknown) => { setMessage(messageOf(err)); setObjectMode(null); };   // nothing changed: the object is where it was
    function moveObjectTo(hex: Hex) {
        if (!data?.scene || !selectedObject) return;
        if (hexKey(hex) === selectedObject.key) return setObjectMode(null);
        changeFeature.mutate({ sceneId: data.scene.id, key: selectedObject.key, moveTo: hex },
            { onSuccess: () => { setMessage(''); setObjectMode(null); setPickedObject(hexKey(hex)); }, onError: refused });
    }
    function copyObjectTo(hex: Hex) {
        if (!data?.scene || !selectedObject) return;
        if (objectKeyAt(features, hexKey(hex))) return refused(new Error('Something is already placed on that hex'));
        // the copy faces the way the original looks, and is the same size
        const copy: Feature = { ...selectedObject.feature, turn: shownTurn(selectedObject.hex, selectedObject.feature) };
        paint.mutate({ sceneId: data.scene.id, hexes: [hex], feature: copy },
            { onSuccess: () => { setMessage(''); setObjectMode(null); setPickedObject(hexKey(hex)); }, onError: refused });
    }
    // Delete: every selected object, in one go
    function deleteObject() {
        if (!data?.scene || selectedObjects.length === 0) return;
        paint.mutate({ sceneId: data.scene.id, hexes: selectedObjects.map((o) => o.hex), feature: null },
            { onSuccess: () => { setMessage(''); setPicked([]); }, onError: refused });
    }
    // the keyboard: Q / E turn, M move, D duplicate, Delete, Esc (not while typing in a box)
    const keys = useRef({ turnObject, deleteObject, objectMode, one: !!selectedObject });
    keys.current = { turnObject, deleteObject, objectMode, one: !!selectedObject };
    useEffect(() => {
        if (!hasObject) return;
        const onKey = (e: KeyboardEvent) => {
            const el = e.target as HTMLElement | null;
            // a slider is an INPUT too, but nobody types letters into it: the keys keep working after the size slider is used
            const slider = el?.tagName === 'INPUT' && (el as HTMLInputElement).type === 'range';
            if (e.ctrlKey || e.metaKey || e.altKey || (el && !slider && (el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName)))) return;
            const key = e.key.toLowerCase();
            const one = keys.current.one;       // turning, moving and copying: one object at a time
            if (key === 'delete' || key === 'backspace') keys.current.deleteObject();
            else if (key === 'escape') { if (keys.current.objectMode) setObjectMode(null); else setPickedObject(null); }   // first out of Move / Duplicate, then deselect
            else if (!one) return;
            else if (key === 'q') keys.current.turnObject(-1);
            else if (key === 'e') keys.current.turnObject(1);
            else if (key === 'm') setObjectMode((mode) => (mode === 'move' ? null : 'move'));
            else if (key === 'd') setObjectMode((mode) => (mode === 'copy' ? null : 'copy'));
            else return;
            e.preventDefault();
        };
        // capture: these keys go first, so the camera's (W A S D pan, BoardCamera.tsx) skips the ones used here
        window.addEventListener('keydown', onKey, true);
        return () => window.removeEventListener('keydown', onKey, true);
    }, [hasObject]);
    const [shapeOrigin, setShapeOrigin] = useState<Hex | null>(null);     // cones and lines: the first click
    useEffect(() => setActing(null), [selected]);                         // a new selection starts fresh
    // the newest feed entry: its area flashes; its misses and saves float over their tokens
    const newest = feed[0] ?? null;
    const notices = useMemo(() => noticesFrom(newest), [newest]);
    const selectedToken = tokens.find((t) => t.id === selected) ?? null;
    // whose turn it is, and where they stand (for the spotlight, the ring and the camera)
    const turns = editing ? null : data?.turns ?? null;   // the editor has no turn order on show
    const current = turns && turns.order.length > 0 ? tokenFor(turns.order[turns.turn % turns.order.length], tokens) : null;
    const currentId = current?.id ?? null;                           // whose turn it is (their token)
    const spotId = currentId ?? selectedToken?.id ?? null;      // who the turn ring and spotlight are on (currentAt ?? selectedAt)
    const currentAt = useMemo<[number, number, number] | null>(() => {
        if (!current) return null;
        const [x, , z] = hexToWorld(current, 1);
        return [x, 0.1 + liftOf(heights, current), z];
    }, [current?.q, current?.r, heights]);

        // where the selected token stands (for its spotlight and the follow cam)
    const selectedAt = useMemo<[number, number, number] | null>(() => {
        if (!selectedToken) return null;
        const [x, , z] = hexToWorld(selectedToken, 1);
        return [x, 0.1 + liftOf(heights, selectedToken), z];
    }, [selectedToken?.q, selectedToken?.r, heights]);

    // step 20: while this player's phone remote is open, they move and act from it, not from this board
    const onPhone = useRemotesOpen(board).includes(data?.userId ?? -1) && !isDm;
    // In a fight only the creature whose turn it is may be picked to move or act, the DM's too (Gabriel, 2026-12-03; the
    // server refuses the rest as well). A summon always has a turn of its own (Gabriel, 2026-12-03).
    const offTurn = (t: Token) => {
        if (!turns || turns.order.length === 0) return false;           // out of a fight (and in the Map Editor)
        return t.id !== current?.id;                                    // (no current: a creature this board isn't shown has the turn)
    };
    const canMove = (t: Token) => !offTurn(t) && (isDm || (t.ownerId === data?.userId && !onPhone));

    // ---- first person (camera C4 / turn economy E7): look through a token's eyes ----
    // The DM can look through any token, a player through their own (the same tokens they may move). Fog applies: the
    // board shows only what that token can see from where it stands. It only ever hides more of what this screen was
    // already sent (the server decides what reaches a player), so nothing hidden is shown.
    const [eyesId, setEyesId] = useState<number | null>(null);
    const eyesToken = editing ? null : tokens.find((t) => t.id === eyesId) ?? null;
    const eyesAt = useMemo<[number, number, number] | null>(() => {
        if (!eyesToken) return null;
        const [x, , z] = hexToWorld(eyesToken, 1);
        return [x, 0.1 + liftOf(heights, eyesToken), z];
    }, [eyesToken?.q, eyesToken?.r, heights]);
    const eyesSees = useMemo(() => {
        if (!eyesToken) return null;
        const b = frame.board;
        const reach = b.shape === 'hex' ? b.radius * 2 : b.cols + b.rows;     // right across the board, as the server's
        return visibleFrom([{ q: eyesToken.q, r: eyesToken.r }], sightOf(terrain, features), reach, b);
    }, [eyesToken?.q, eyesToken?.r, terrain, features, frame]);
    const shownTokens = useMemo(() => (eyesSees ? tokens.filter((t) => t.id === eyesId || eyesSees.has(hexKey(t))) : tokens), [tokens, eyesSees, eyesId]);
    const shownFog = useMemo(() => (eyesSees ? { visible: [...eyesSees], explored: fog?.explored ?? hexes.map(hexKey) } : fog), [eyesSees, fog, hexes]);
    // Which way Eyes faces when it opens: the nearest creature it can see, a foe before a friend (a monster for the party,
    // the party for a monster); the board's middle if it sees nobody. Facing the middle alone left a token standing ON
    // the middle looking at empty ground. Worked out once per token: walking doesn't turn the head.
    const eyesFace = useMemo<[number, number, number] | null>(() => {
        if (!eyesToken || !eyesAt) return null;
        const foeOf = (t: Token) => (t.kind === 'monster') !== (eyesToken.kind === 'monster');
        const others = shownTokens.filter((t) => t.id !== eyesToken.id);
        const pool = others.some(foeOf) ? others.filter(foeOf) : others;
        let best: [number, number, number] | null = null, bestD = Infinity;
        for (const t of pool) {
            const [x, , z] = hexToWorld(t, 1);
            const d = Math.hypot(x - eyesAt[0], z - eyesAt[2]);
            if (d > 0 && d < bestD) { bestD = d; best = [x, 0, z]; }
        }
        return best;
    }, [eyesId]);   // eslint-disable-line react-hooks/exhaustive-deps -- on purpose: only when Eyes opens on a token
    const lookThrough = (t: Token | null) => setEyesId(t && (isDm || t.ownerId === data?.userId) ? t.id : null);   // looking is fine with a remote open
    // E3: in a fight, on the selected token's own turn, the way it would walk is shown, red past the movement it has
    // left (HoverLayer). Out of a fight, or off its turn, nothing is drawn (the board stays clean, as before).
    const movable = !editing && selectedToken && canMove(selectedToken) ? selectedToken : null;
    const movableActions = useTokenActions(movable?.id ?? null);
    const walkPlan = useMemo(() => {
        if (!movable || acting || tool.type !== 'move') return null;
        const b = turnBudgetOf(movable, turns, movableActions.data?.speedFt ?? null);
        if (!b.counted || b.leftFt == null) return null;
        return { from: { q: movable.q, r: movable.r }, budget: Math.floor(b.leftFt / FEET_PER_HEX), board: { terrain, features, heights } };
    }, [movable?.id, movable?.q, movable?.r, acting, tool.type, turns, movableActions.data?.speedFt, terrain, features, heights]);
    const done = { onSuccess: () => setMessage(''), onError: (err: unknown) => setMessage(messageOf(err)) };

    // The token to place, from the Place picker
    function placeRequest(): PlaceRequest | null {
        const [kind, id] = placing.split(':');
        if (kind === 'character') return { kind, characterId: Number(id) };
        // TV2: a monster placed in the Map Editor always waits in a group, off the players' board until revealed
        if (kind === 'monster') return { kind, campaignMonsterId: Number(id), ...(editing ? { group: placeGroup.trim() || NEW_GROUP } : {}) };
        if (kind === 'summon') return summonKind ? { kind, monsterId: Number(summonKind), name: summonName, ownerId: summonOwner ? Number(summonOwner) : null } : null;
        return null;
    }

    // BA5, the skull: give this creature the affliction picked in the skull's card
    function afflict(token: Token) {
        if (tool.type !== 'afflict') return;
        addAffliction.mutate({ tokenId: token.id, condition: tool.condition, by: tool.by },
            { onSuccess: () => setMessage(''), onError: (err) => setMessage(messageOf(err)) });
    }

    function clickHex(hex: Hex, e: ThreeEvent<MouseEvent>) {
        if (wasDrag(e) || !data?.scene) return;
        const sceneId = data.scene.id;
        if (acting && selectedToken && acting.mode === 'area') {
            const area: Area = { kind: acting.kind, at: hex, sizeFt: acting.sizeFt };
            tableAct.mutate({ tokenId: selectedToken.id, actionKey: acting.choice.key, castLevel: acting.castLevel ?? undefined, area, keepTurns: acting.keepTurns },
                { onSuccess: () => { setActing(null); setMessage(''); }, onError: (err) => setMessage(messageOf(err)) });
        } else if (tool.type === 'shape') {
            const pointed = tool.kind === 'cone' || tool.kind === 'line';
            if (pointed && !shapeOrigin) { setShapeOrigin(hex); return setMessage('Now click where it points'); }
            addOverlay.mutate({ sceneId, name: tool.name.trim() || undefined, area: { kind: tool.kind, at: hex, sizeFt: tool.sizeFt }, from: shapeOrigin ?? hex, turns: tool.turns || null },
                { onSuccess: () => { setShapeOrigin(null); setMessage(''); }, onError: (err) => { setShapeOrigin(null); setMessage(messageOf(err)); } });
        } else if (tool.type === 'afflict' && isDm) {
            // a small figure is easy to miss: a click on its hex counts too
            const there = tokens.find((t) => t.q === hex.q && t.r === hex.r);
            if (there) afflict(there);
            else setMessage('Click a creature');
        } else if (tool.type === 'move' && selectedToken) {
            // the turn moved on since it was picked
            if (offTurn(selectedToken)) return setMessage(`It's ${current?.name ?? 'someone else'}'s turn`);
            // In a counted move (a fight, its turn) check the walk first, as the server will: a move it can't afford
            // isn't sent, so the piece never jumps there and back (Gabriel, 2026-12-03: "that seems to make the computer
            // lag out"). walkPlan is the path preview's own plan (movement left, in hexes).
            if (walkPlan && !findWalk(walkPlan.from, hex, walkPlan.board, walkPlan.budget, { radius: frame.board })) {
                return setMessage(`Not enough movement to get there (${walkPlan.budget * FEET_PER_HEX} ft left)`);
            }
            // the piece stays picked after it moves, ready for its next move or action (Gabriel, 2026-12-03)
            move.mutate({ tokenId: selectedToken.id, q: hex.q, r: hex.r }, {
                onSuccess: (answer) => setMessage(answer.stopped ?? ''),
                onError: (err) => setMessage(messageOf(err)),
            });
        } else if (selecting && !sweeping) {
            if (objectMode === 'move' && selectedObject) return moveObjectTo(hex);
            if (objectMode === 'copy' && selectedObject) return copyObjectTo(hex);
            // a click on an object (or on any hex it covers) selects it; a click on empty ground deselects
            pickAt(hex, e.shiftKey);
            setMessage('');
        } else if (painting) {
            if (Date.now() - lastDrag.current < 400) return;
            strokeOn(brushAround(hex, brush, frame.board), hex);   // a click on a wall or a placed tree (clicks on open ground come as strokes)
        } else if (tool.type === 'building' && isDm) {
            // a building is one object, standing on its middle (select, move, turn, copy and delete it like any object)
            paint.mutate({ sceneId, hexes: [hex], feature: { kind: 'building', building: tool.id, turn: tool.turn } }, done);
        } else if (tool.type === 'place' && isDm) {
            const request = placeRequest();
            if (!request) return setMessage('Choose what to place first');
            place.mutate({ sceneId, q: hex.q, r: hex.r, place: request }, done);
        }
    }

    // The board's pieces get these two, which never change, instead of clickHex / clickToken (new on every draw).
    // A piece whose props didn't change can then skip redrawing (memo, below): moving one token no longer
    // redraws every hex and rock.
    const latest = useRef({ clickHex, clickToken: (t: Token, e: ThreeEvent<MouseEvent>) => clickToken(t, e) });
    latest.current = { clickHex, clickToken: (t: Token, e: ThreeEvent<MouseEvent>) => clickToken(t, e) };
    const onHexClick = useCallback((hex: Hex, e: ThreeEvent<MouseEvent>) => latest.current.clickHex(hex, e), []);
    const strokeLatest = useRef(strokeOn);
    strokeLatest.current = strokeOn;
    const onStroke = useCallback((hexes: Hex[], click: Hex | null) => strokeLatest.current(hexes, click), []);
    const onTokenClick = useCallback((t: Token, e: ThreeEvent<MouseEvent>) => latest.current.clickToken(t, e), []);

    function clickToken(token: Token, e: ThreeEvent<MouseEvent>) {
        if (acting && selectedToken) {               // step 17: the click picks the target (or the area's hex)
            e.stopPropagation();
            if (wasDrag(e)) return;
            if (acting.mode === 'area') return clickHex({ q: token.q, r: token.r }, e);
            if (acting.choice.key === DECLARE.key) {       // BA2: Attack, then the target: declared, rolled on the sheet
                return declare.mutate({ tokenId: selectedToken.id, target: token.id },
                    { onSuccess: () => { setActing(null); setMessage(''); }, onError: (err) => setMessage(messageOf(err)) });
            }
            tableAct.mutate({ tokenId: selectedToken.id, actionKey: acting.choice.key, castLevel: acting.castLevel ?? undefined, target: token.id },
                { onSuccess: () => { setActing(null); setMessage(''); }, onError: (err) => setMessage(messageOf(err)) });
            return;
        }
        if (tool.type === 'afflict' && isDm) {      // BA5, the skull: the click gives this creature the affliction
            e.stopPropagation();
            if (wasDrag(e)) return;
            return afflict(token);
        }
        if (tool.type !== 'move') return;           // other tools act on the hex underneath
        e.stopPropagation();                        // don't also click the hex below
        if (wasDrag(e)) return;
        if (onPhone && token.ownerId === data?.userId) return setMessage('Playing from your phone: move and act on the remote');
        // in a fight the DM may still pick a piece that isn't in it (Add to fight's card); it doesn't move
        const outsideFight = isDm && !!turns && !turns.order.some((o) => `${o.kind}:${o.id}` === tokenKey(token));
        if (offTurn(token) && !outsideFight) return setMessage(`It's ${current?.name ?? 'someone else'}'s turn: only they move now`);
        if (!canMove(token) && !outsideFight) return setMessage(`${token.name} isn't yours to move`);
        setMessage('');
        setPicked([]);                              // a token or objects: one kind of selection at a time
        setSelected(selected === token.id ? null : token.id);
    }


    return {
        hexes, radius, frame, campId, editing, tv, seesAsDm, eyesToken, eyesAt, eyesFace, shownTokens, shownFog, lookThrough, data, error, terrain, walkPlan, move, remove, cameraStyle, setCameraStyle, followTurn, setFollowTurn, showcase, setShowcase, director, setDirector, fitKey, setFitKey, surfaces, features, walls, look, heights, setLook, dpr, showPerf, noEffects, tool, setTool, selected, setSelected, placing, setPlacing, summonName, setSummonName, summonOwner, setSummonOwner, summonKind, setSummonKind, placeGroup, setPlaceGroup, message, setMessage, boardRef, lines, isDm, tokens, overlays, fog, feed, removeOverlay, resetFog, acting, setActing, brush, setBrush, clearMap, painting, shapeOrigin, newest, notices, selectedToken, turns, currentAt, selectedAt, spotId, currentId, canMove, done, onHexClick, onStroke, onTokenClick, mode, selectedObject, selectedObjects, clearObjects: () => setPicked([]), sweep, setSweep, eraseWhat: erasing, setEraseWhat, turnObject, sizeObject, objectMode, setObjectMode, deleteObject,
    };
}

// What a drag with the Delete tool removes: everything, only objects, or only painted ground
export type EraseWhat = 'all' | 'objects' | 'ground';

// O5: what the next click on the board does to the selected object. null = an ordinary click (select / deselect).
export type ObjectMode = 'move' | 'copy' | null;

// A placed object picked with the Select tool: the hex it is saved under, what it is, and the hexes it covers
export type SelectedObject = { key: string; hex: Hex; feature: Feature; covers: Hex[] };

export type TableController = ReturnType<typeof useTableController>;
