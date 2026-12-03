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

const subscribe = (onChange: () => void) => { listeners.add(onChange); return () => { listeners.delete(onChange); }; };

// Everything: is it on, and the sample count (the Photo button). Re-draws on every count update.
export function usePhotoMode(): PhotoState {
    return useSyncExternalStore(subscribe, () => state, () => state);
}

// Only whether photo mode is on (the board itself): not re-drawn as the picture develops
export function usePhotoOn(): boolean {
    return useSyncExternalStore(subscribe, () => state.on, () => state.on);
}
