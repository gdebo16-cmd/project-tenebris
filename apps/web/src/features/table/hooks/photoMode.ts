// Photo mode on the board (Ultra graphics only): is it on, and how far has the picture developed. Kept on this device
// for this page visit only (not saved). The Photo button (TablePanels.tsx) switches it; Tune.tsx runs the path tracer.
import { useSyncExternalStore } from 'react'

type PhotoState = { on: boolean; samples: number };
let state: PhotoState = { on: false, samples: 0 };
const listeners = new Set<() => void>();

function set(next: PhotoState) {
    state = next;
    for (const l of listeners) l();
}

export function setPhotoMode(on: boolean) { set({ on, samples: 0 }); }
export function setPhotoSamples(samples: number) { if (state.on) set({ ...state, samples }); }

export function usePhotoMode(): PhotoState {
    return useSyncExternalStore((onChange) => { listeners.add(onChange); return () => listeners.delete(onChange); }, () => state, () => state);
}
