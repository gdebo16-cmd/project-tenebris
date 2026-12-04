// Per-device graphics quality for the table. Stored in localStorage on this machine only;
// it is not part of the board Look and is never saved with the scene or the account.
import { useSyncExternalStore } from 'react'

// ultra: for strong graphics cards: High, plus photo mode and the heavier live effects (board-ultra)
export const GRAPHICS_LEVELS = ['low', 'medium', 'high', 'ultra'] as const;
export type GraphicsLevel = (typeof GRAPHICS_LEVELS)[number];
export const GRAPHICS_STORAGE_KEY = 'tenebris-graphics';
export const GRAPHICS_EVENT = 'tenebris-graphics';
const MOBILE_QUERY = '(pointer: coarse) and (max-width: 900px)';

export type TextureQuality = '1k' | '2k';
export type ShadowQuality = 'off' | 'low' | 'medium' | 'high';

export type GraphicsOptions = {
    level: GraphicsLevel;
    dpr: number;
    antialias: boolean;
    shadows: ShadowQuality;
    shadowMapSize: number;
    textureQuality: TextureQuality;
    lightModels: boolean;
    maxPixels: number | null;    // the most pixels the board draws (a huge screen draws smaller and is scaled up); null: no limit
    ultra: boolean;              // Ultra: photo mode and the heavier live effects
};

export function isGraphicsLevel(value: unknown): value is GraphicsLevel {
    return value === 'low' || value === 'medium' || value === 'high' || value === 'ultra';
}

// A coarse pointer and a narrow screen (phones and small tablets). Desktops and large touch screens stay on High.
export function isCoarseMobile(): boolean {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false;
    try {
        return window.matchMedia(MOBILE_QUERY).matches;
    } catch {
        return false;
    }
}

export function defaultGraphicsLevel(): GraphicsLevel {
    return isCoarseMobile() ? 'low' : 'high';
}

// The most pixels Low to High draw: about a 2560 x 1440 screen's (a 5120 x 1440 ultrawide draws at 75% and is scaled up)
export const HIGH_PIXELS = 4_000_000;

export function graphicsOptions(level: GraphicsLevel, devicePixelRatio = 1): GraphicsOptions {
    if (level === 'low') {
        return { level, dpr: 1, antialias: false, shadows: 'off', shadowMapSize: 0, textureQuality: '1k', lightModels: true, maxPixels: HIGH_PIXELS, ultra: false };
    }
    if (level === 'medium') {
        return { level, dpr: Math.min(1.5, devicePixelRatio), antialias: true, shadows: 'medium', shadowMapSize: 2048, textureQuality: '1k', lightModels: true, maxPixels: HIGH_PIXELS, ultra: false };
    }
    if (level === 'ultra') {
        return { level, dpr: Math.min(2, devicePixelRatio), antialias: true, shadows: 'high', shadowMapSize: 4096, textureQuality: '2k', lightModels: false, maxPixels: null, ultra: true };
    }
    // High: the fast one for long sessions (Gabriel, 2026-12-03): 2048 shadows, the light trees and figures, and at most
    // HIGH_PIXELS drawn. Ultra keeps the full looks (4096 shadows, the full models, every pixel) and photo mode.
    return { level, dpr: Math.min(2, devicePixelRatio), antialias: true, shadows: 'high', shadowMapSize: 2048, textureQuality: '2k', lightModels: true, maxPixels: HIGH_PIXELS, ultra: false };
}

export function readGraphicsLevel(): GraphicsLevel {
    try {
        const saved = localStorage.getItem(GRAPHICS_STORAGE_KEY);
        if (isGraphicsLevel(saved)) return saved;
    } catch { /* private mode */ }
    return defaultGraphicsLevel();
}

export function writeGraphicsLevel(level: GraphicsLevel) {
    try { localStorage.setItem(GRAPHICS_STORAGE_KEY, level); } catch { /* private mode */ }
    try { window.dispatchEvent(new Event(GRAPHICS_EVENT)); } catch { /* no window */ }
}

function subscribe(onChange: () => void) {
    window.addEventListener(GRAPHICS_EVENT, onChange);
    window.addEventListener('storage', onChange);
    return () => {
        window.removeEventListener(GRAPHICS_EVENT, onChange);
        window.removeEventListener('storage', onChange);
    };
}

export function useGraphics(): GraphicsOptions {
    const level = useSyncExternalStore(subscribe, readGraphicsLevel, defaultGraphicsLevel);
    const devicePixelRatio = typeof window === 'undefined' ? 1 : window.devicePixelRatio;
    return graphicsOptions(level, devicePixelRatio);
}