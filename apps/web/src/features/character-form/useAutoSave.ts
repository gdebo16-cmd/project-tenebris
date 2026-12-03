// Auto-save for the character form's tabs (Gabriel, 2026-12-03: "Is it possible to have it auto save?").
// A tab passes what it would save right now (its body; null = nothing yet, e.g. still loading). About a second after
// the last change the body is sent, and again whenever the tab closes or the page is left, so nothing is lost by
// switching tabs. The server checks a whole tab and refuses one that isn't finished (a 400 with the reason): that shows
// as "Not saved yet: ..." and the tab simply saves once it's complete.
//
//   const autosave = useAutoSave(body, (b) => save.mutateAsync(b));
//   <SaveStatus status={autosave.status} />        await autosave.flush()   (before Create character)
import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError } from '../../api.ts';
import { messageOf } from './messageOf.ts';

const WAIT_MS = 900;      // quiet time after the last change before saving

export type SaveStatus =
    | { kind: 'idle' }                       // nothing changed yet
    | { kind: 'saving' }
    | { kind: 'saved' }
    | { kind: 'waiting'; reason: string }    // the tab isn't finished yet (the server said why)
    | { kind: 'failed'; reason: string };    // something else went wrong (it tries again on the next change)

export function useAutoSave<T>(body: T | null, save: (body: T) => Promise<unknown>) {
    const key = body === null ? null : JSON.stringify(body);
    const [status, setStatus] = useState<SaveStatus>({ kind: 'idle' });
    const latest = useRef({ body, key, save });
    latest.current = { body, key, save };
    const tried = useRef<string | null>(null);         // the last body sent (or loaded): never sent twice in a row
    const running = useRef<Promise<void> | null>(null);

    // Send the latest body if it hasn't been sent; if it changes while saving, send that too
    const flush = useCallback(async (): Promise<void> => {
        if (running.current) await running.current;
        const go = async () => {
            for (;;) {
                const { body, key, save } = latest.current;
                if (body === null || key === null || key === tried.current) return;
                tried.current = key;
                setStatus({ kind: 'saving' });
                try {
                    await save(body);
                    setStatus({ kind: 'saved' });
                } catch (err) {
                    const reason = messageOf(err);
                    setStatus(err instanceof ApiError && err.status === 400 ? { kind: 'waiting', reason } : { kind: 'failed', reason });
                }
            }
        };
        running.current = go().finally(() => { running.current = null; });
        return running.current;
    }, []);

    // the first body seen is what was just loaded: already saved. After that, each change saves after a quiet moment.
    useEffect(() => {
        if (key === null) return;
        if (tried.current === null) { tried.current = key; return; }
        if (key === tried.current) return;
        const timer = setTimeout(() => void flush(), WAIT_MS);
        return () => clearTimeout(timer);
    }, [key, flush]);

    // leaving: the tab closes (another tab, another page), or the phone switches app / locks
    useEffect(() => {
        const onHide = () => { if (document.visibilityState === 'hidden') void flush(); };
        document.addEventListener('visibilitychange', onHide);
        window.addEventListener('pagehide', onHide);
        return () => {
            document.removeEventListener('visibilitychange', onHide);
            window.removeEventListener('pagehide', onHide);
            void flush();
        };
    }, [flush]);

    return { status, flush };
}
