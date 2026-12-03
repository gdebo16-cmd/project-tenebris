// Sheet layouts: the default for each kind of sheet (L3), and the player's own, saved to their account (L4)
// with a copy in this browser so the sheet shows the right layout at once, before the server answers.
// Each sheet has a desktop layout and a separate mobile one (layoutKey in @tenebris/rules/layout); the mobile one follows
// the desktop layout's reading order until the player has arranged it.
import { useCallback, useEffect, useMemo } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { checkLayout, layoutKey, mirrorLayout, phoneStack, type LayoutDevice, type SheetKind, type SheetLayout } from '@tenebris/rules/layout';
import { api } from '../../api.ts';
import { blocksFor } from '../../components/sheets/blocks/registry.tsx';

// The default layouts, on the 12 × 16 grid (GRID in @tenebris/rules/layout). Each block fills its cells; content that
// doesn't fit scrolls inside the block. On a phone the same blocks stack in reading order (top row first, then left to right).
export const DEFAULT_LAYOUTS: Record<SheetKind, SheetLayout> = {
    //  columns 1–8                                   9–12
    //  header (rows 1–3)                             actionPanel (rows 1–16)
    //  health (4–7)            core (4–7)
    //  stats (8–13)            skills (8–13)
    //  conditions (14–16)          rest (14–16)
    //  (the roll feed is hidden: it only ever shows to the DM, who can add it)
    character: {
        version: 2,
        items: [
            { block: 'header', col: 1, row: 1, colSpan: 8, rowSpan: 3 },
            { block: 'actionPanel', col: 9, row: 1, colSpan: 4, rowSpan: 16 },
            { block: 'health', col: 1, row: 4, colSpan: 4, rowSpan: 4 },
            { block: 'core', col: 5, row: 4, colSpan: 4, rowSpan: 4 },
            { block: 'stats', col: 1, row: 8, colSpan: 4, rowSpan: 6 },
            { block: 'skills', col: 5, row: 8, colSpan: 4, rowSpan: 6 },
            { block: 'conditions', col: 1, row: 14, colSpan: 5, rowSpan: 3 },
            { block: 'rest', col: 6, row: 14, colSpan: 3, rowSpan: 3 },
        ],
    },
    //  header (1–3)                                  actions (1–9)
    //  health (4–7)            core (4–7)
    //  stats (8–13)            skills (8–13)         features (10–12)
    //  conditions (14–16)      traits (14–16)        rollFeed (13–16)
    monster: {
        version: 2,
        items: [
            { block: 'header', col: 1, row: 1, colSpan: 8, rowSpan: 3 },
            { block: 'actions', col: 9, row: 1, colSpan: 4, rowSpan: 6 },
            { block: 'legendary', col: 9, row: 7, colSpan: 4, rowSpan: 3 },
            { block: 'health', col: 1, row: 4, colSpan: 4, rowSpan: 4 },
            { block: 'core', col: 5, row: 4, colSpan: 4, rowSpan: 4 },
            { block: 'stats', col: 1, row: 8, colSpan: 4, rowSpan: 6 },
            { block: 'skills', col: 5, row: 8, colSpan: 4, rowSpan: 6 },
            { block: 'features', col: 9, row: 10, colSpan: 4, rowSpan: 3 },
            { block: 'conditions', col: 1, row: 14, colSpan: 4, rowSpan: 3 },
            { block: 'traits', col: 5, row: 14, colSpan: 4, rowSpan: 3 },
            { block: 'rollFeed', col: 9, row: 13, colSpan: 4, rowSpan: 4 },
        ],
    },
    //  columns 1–3             4–7                       8–12
    //  initiative (1–7)        map (1–9)                 encounter (1–6)
    //  rolls (8–12)                                      monster header (7–9)
    //  notes (13–16)           party (10–16)             monster health (10–12)
    //                                                    monster actions (13–16)
    //  (the other current-monster / current-player blocks are hidden: add them in the editor)
    dm: {
        version: 2,
        items: [
            { block: 'initiative', col: 1, row: 1, colSpan: 3, rowSpan: 7 },
            { block: 'tableRolls', col: 1, row: 8, colSpan: 3, rowSpan: 5 },
            { block: 'dmNotes', col: 1, row: 13, colSpan: 3, rowSpan: 4 },
            { block: 'boardMap', col: 4, row: 1, colSpan: 4, rowSpan: 9 },
            { block: 'party', col: 4, row: 10, colSpan: 4, rowSpan: 7 },
            { block: 'encounter', col: 8, row: 1, colSpan: 5, rowSpan: 6 },
            { block: 'monHeader', col: 8, row: 7, colSpan: 5, rowSpan: 3 },
            { block: 'monHealth', col: 8, row: 10, colSpan: 5, rowSpan: 3 },
            { block: 'monActions', col: 8, row: 13, colSpan: 5, rowSpan: 4 },
        ],
    },
};

// Starting layouts the editor offers (Layouts menu), besides arranging by hand. Each is checked before it's offered.
//   Default  : the layout above
//   Mirrored : the default flipped left to right (the panel on the other side)
//   Wide panel (character): the action panel takes half the screen; the stats squeeze into the other half
const WIDE_PANEL: SheetLayout = {
    version: 2,
    items: [
        { block: 'header', col: 1, row: 1, colSpan: 6, rowSpan: 3 },
        { block: 'actionPanel', col: 7, row: 1, colSpan: 6, rowSpan: 16 },
        { block: 'health', col: 1, row: 4, colSpan: 3, rowSpan: 4 },
        { block: 'core', col: 4, row: 4, colSpan: 3, rowSpan: 4 },
        { block: 'stats', col: 1, row: 8, colSpan: 3, rowSpan: 6 },
        { block: 'skills', col: 4, row: 8, colSpan: 3, rowSpan: 6 },
        { block: 'conditions', col: 1, row: 14, colSpan: 4, rowSpan: 3 },
        { block: 'rest', col: 5, row: 14, colSpan: 2, rowSpan: 3 },
    ],
};
export type LayoutPreset = { id: string; label: string; note: string; layout: SheetLayout };
export function layoutPresets(kind: SheetKind): LayoutPreset[] {
    const all: LayoutPreset[] = [
        { id: 'default', label: 'Default', note: 'The standard arrangement', layout: DEFAULT_LAYOUTS[kind] },
        { id: 'mirrored', label: 'Mirrored', note: 'The default, flipped left to right', layout: mirrorLayout(DEFAULT_LAYOUTS[kind]) },
        ...(kind === 'character' ? [{ id: 'wide', label: 'Wide panel', note: 'Actions, spells and gear take half the screen', layout: WIDE_PANEL }] : []),
    ];
    return all.filter((p) => 'layout' in checkLayout(p.layout, blocksFor(kind), 'desktop', kind));
}

// Whether a kind of sheet groups its blocks under phone tabs on a phone
export const PHONE_TABS_ON: Record<SheetKind, boolean> = { character: true, monster: true, dm: true };

type SavedLayouts = Record<string, SheetLayout>;   // by layoutKey: 'character', 'character-mobile', ...
const layoutsKey = ['layouts'] as const;
const storageKey = (key: string) => `tenebris.sheetLayout.${key}`;

// A layout checked against this sheet's blocks, or null
const checked = (raw: unknown, kind: SheetKind, device: LayoutDevice): SheetLayout | null => {
    const r = checkLayout(raw, blocksFor(kind), device, kind);
    return 'layout' in r ? r.layout : null;
};

// The browser's copy. Browser storage can be missing or blocked: never throw.
function readCopy(kind: SheetKind, device: LayoutDevice): SheetLayout | null {
    try {
        const saved = localStorage.getItem(storageKey(layoutKey(kind, device)));
        return saved ? checked(JSON.parse(saved), kind, device) : null;
    } catch {
        return null;
    }
}
function writeCopy(kind: SheetKind, device: LayoutDevice, layout: SheetLayout | null) {
    try {
        const key = storageKey(layoutKey(kind, device));
        if (layout) localStorage.setItem(key, JSON.stringify(layout));
        else localStorage.removeItem(key);
    } catch { /* the account still has it */ }
}

// The player's saved layouts (one request for every kind and both devices)
export function useSavedLayouts() {
    return useQuery({ queryKey: layoutsKey, queryFn: () => api<SavedLayouts>('/api/layouts'), staleTime: 5 * 60 * 1000 });
}

export type LayoutControls = {
    layout: SheetLayout;                     // what to draw
    isDefault: boolean;                      // no layout of their own yet
    save: (next: SheetLayout | null) => Promise<string | null>;   // null = back to the default. Answers an error or null.
    saving: boolean;
};

// The layout for one device ('desktop' by default). The mobile layout falls back to the desktop layout stacked
// (their own saved desktop layout, else the default), so a phone looks as it always did until it's arranged.
export function useSheetLayout(kind: SheetKind, device: LayoutDevice = 'desktop'): LayoutControls {
    const saved = useSavedLayouts();
    const queryClient = useQueryClient();
    const key = layoutKey(kind, device);

    // The server's answer wins; until it comes, the browser's copy; else the default
    const own = useMemo(
        () => (saved.data ? checked(saved.data[key], kind, device) : readCopy(kind, device)),
        [saved.data, key, kind, device]);
    const desktop = useMemo(
        () => (device === 'mobile' ? (saved.data ? checked(saved.data[kind], kind, 'desktop') : readCopy(kind, 'desktop')) : null),
        [saved.data, kind, device]);
    const layout = own ?? (device === 'mobile' ? phoneStack(desktop ?? DEFAULT_LAYOUTS[kind]) : DEFAULT_LAYOUTS[kind]);

    // Keep the browser's copy in step with the account (e.g. after editing on another device)
    useEffect(() => {
        if (saved.data) writeCopy(kind, device, own);
    }, [saved.data, own, kind, device]);

    const mutation = useMutation({
        mutationFn: (next: SheetLayout | null) => next
            ? api<SheetLayout>(`/api/layouts/${key}`, { method: 'PUT', body: next })
            : api(`/api/layouts/${key}`, { method: 'DELETE' }).then(() => null),
        onSuccess: (result) => {
            writeCopy(kind, device, result);
            queryClient.setQueryData<SavedLayouts>(layoutsKey, (old) => {
                const next = { ...(old ?? {}) };
                if (result) next[key] = result;
                else delete next[key];
                return next;
            });
        },
    });

    const save = useCallback(async (next: SheetLayout | null) => {
        if (next) {
            const check = checkLayout(next, blocksFor(kind), device, kind);
            if ('error' in check) return check.error;
        }
        try {
            await mutation.mutateAsync(next);
            return null;
        } catch (err) {
            return err instanceof Error ? err.message : 'Could not save the layout';
        }
    }, [kind, device, mutation]);

    return { layout, isDefault: !own, save, saving: mutation.isPending };
}