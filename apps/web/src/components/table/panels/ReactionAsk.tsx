// "Use your reaction?" (turn economy E2b, spec item 11). The server asks when someone else's act sets off one of your
// reactions (or, for the DM, a monster's): this pop-up shows what happened, the reactions you could use, and a
// countdown. Pick one, or "Don't"; with no answer in time the act goes on without it. The server closes it on every
// screen of yours once it's answered ('reaction-closed'). Used on the table and in the DM window.
import { useEffect, useState } from 'react'
import { api } from '../../../api.ts'
import socket from '../../../utils/socket.js'
import styles from '../../../styles/components/table/panels/ReactionAsk.module.css'

type Question = { id: string; seconds: number; title: string; reactor: string; options: { key: string; name: string; detail: string }[] };

export function ReactionAsk() {
    const [questions, setQuestions] = useState<(Question & { until: number })[]>([]);
    const [now, setNow] = useState(() => Date.now());
    const [error, setError] = useState('');

    useEffect(() => {
        const onAsk = (q: Question) => setQuestions((old) => [...old, { ...q, until: Date.now() + q.seconds * 1000 }]);
        const onClosed = ({ id }: { id: string }) => setQuestions((old) => old.filter((q) => q.id !== id));
        socket.on('reaction-ask', onAsk);
        socket.on('reaction-closed', onClosed);
        return () => { socket.off('reaction-ask', onAsk); socket.off('reaction-closed', onClosed); };
    }, []);

    // the countdown ticks while a question is open
    useEffect(() => {
        if (questions.length === 0) return;
        const timer = setInterval(() => setNow(Date.now()), 250);
        return () => clearInterval(timer);
    }, [questions.length]);

    const q = questions[0];
    if (!q) return null;
    const left = Math.max(0, Math.ceil((q.until - now) / 1000));

    function answer(key: string | null) {
        setQuestions((old) => old.filter((x) => x.id !== q.id));
        setError('');
        api(`/api/reactions/${q.id}`, { method: 'POST', body: { key } }).catch((err: unknown) => setError(err instanceof Error ? err.message : 'Could not answer'));
    }

    return (
        <div className={styles.box} role="alertdialog" aria-labelledby="reaction-title">
            <p id="reaction-title" className={styles.title}>{q.title}</p>
            <p className={styles.ask}>Use {q.reactor}'s reaction? <span className={styles.left}>{left}s</span></p>
            <div className={styles.options}>
                {q.options.map((o) => (
                    <button key={o.key} type="button" className={styles.option} onClick={() => answer(o.key)}>
                        <strong>{o.name}</strong>
                        <span className={styles.detail}>{o.detail}</span>
                    </button>
                ))}
                <button type="button" className={styles.no} onClick={() => answer(null)}>Don't</button>
            </div>
            {error && <p className={styles.error}>{error}</p>}
        </div>
    );
}
