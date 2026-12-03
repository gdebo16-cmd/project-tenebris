// The DM puts an affliction on a creature, and says who caused it (their DC is what it rolls against). In the DM
// window for now; board actions BA5 (docs/specs/board-actions.md) moves it to a skull in the board's toolbar.
import { useState } from 'react'
import { CONDITIONS, CONDITION_WORDS } from '@tenebris/rules/afflictions'
import { type Token, useAddAffliction, useScene } from '../../features/table/hooks/tableQueries.ts'
import { messageOf } from '../../features/table/hooks/tableUtils.ts'
import styles from '../../styles/components/table/panels/ActionBlock.module.css'

export function AfflictionAdd({ campId, token, setMessage }: { campId: string; token: Token; setMessage: (m: string) => void }) {
    const addAffliction = useAddAffliction(campId);
    const scene = useScene(campId);
    const [affliction, setAffliction] = useState<string>(CONDITIONS[0]);
    const [causedBy, setCausedBy] = useState<string>('');
    const others = (scene.data?.tokens ?? []).filter((t) => t.id !== token.id);
    return (
        <section className={styles.group} aria-label="Add affliction">
            <h3 className={styles.groupTitle}>Add affliction</h3>
            <div className={styles.row}>
                <label className={styles.field}>Affliction{' '}
                    <select value={affliction} onChange={(e) => setAffliction(e.target.value)}>
                        {CONDITIONS.map((c) => <option key={c} value={c}>{CONDITION_WORDS[c]}</option>)}
                    </select>
                </label>
                <label className={styles.field}>Caused by{' '}
                    <select value={causedBy} onChange={(e) => setCausedBy(e.target.value)}>
                        <option value="">Nobody (DC 10)</option>
                        {others.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
                    </select>
                </label>
                <button type="button" className={styles.chip} disabled={addAffliction.isPending}
                    onClick={() => addAffliction.mutate({ tokenId: token.id, condition: affliction, by: causedBy ? Number(causedBy) : null },
                        { onSuccess: () => setMessage(''), onError: (err) => setMessage(messageOf(err)) })}>
                    Add
                </button>
            </div>
        </section>
    );
}
