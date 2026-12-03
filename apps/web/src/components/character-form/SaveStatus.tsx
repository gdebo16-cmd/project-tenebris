// Where a form tab's Save button was: what auto-save is doing (features/character-form/useAutoSave.ts).
import type { SaveStatus as Status } from '../../features/character-form/useAutoSave.ts';
import styles from '../../styles/features/character-form/CharacterForm.module.css';

export function SaveStatus({ status }: { status: Status }) {
    switch (status.kind) {
        case 'saving': return <p className={styles.saveStatus} role="status">Saving…</p>;
        case 'saved': return <p className={`${styles.saveStatus} ${styles.saveDone}`} role="status">Saved ✓</p>;
        case 'waiting': return <p className={`${styles.saveStatus} ${styles.saveWaiting}`} role="status">Not saved yet: {status.reason}</p>;
        case 'failed': return <p className={`${styles.saveStatus} ${styles.saveFailed}`} role="alert">Couldn't save: {status.reason}. It tries again on your next change.</p>;
        default: return <p className={styles.saveStatus}>Changes save by themselves</p>;
    }
}
