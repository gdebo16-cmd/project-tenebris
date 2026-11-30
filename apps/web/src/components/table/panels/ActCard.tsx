// The selected token's actions (step 17), on a card over the bottom of the board. It used to sit at the bottom of the
// tools panel, under whatever tab was open, and was often off the screen. Players get it for their own token, the DM
// for any token. Play Session only: the Map Editor prepares boards, it doesn't run fights.
import { type Token } from '../../../features/table/hooks/tableQueries.ts'
import { type Acting } from '../../../features/table/hooks/tableTypes.ts'
import { ActPanel } from '../toolbar/ActPanel.tsx'
import styles from '../../../styles/components/table/panels/SelectedObjectCard.module.css'

export function ActCard({ token, acting, setActing, message }: {
    token: Token;
    acting: Acting | null;
    setActing: (a: Acting | null) => void;
    message: string;                     // why the last action was refused, if it was
}) {
    // what the next click on the board does, once an action is picked
    const next = !acting ? 'Pick an action, or click a hex to move there.'
        : acting.mode === 'target' ? `${acting.choice.name}: click the target.`
        : `${acting.choice.name}: click where the ${acting.kind} goes.`;
    return (
        <section className={styles.card} aria-label={`${token.name}'s actions`}>
            <p className={styles.name}><strong>{token.name}</strong></p>
            <ActPanel token={token} acting={acting} setActing={setActing} />
            <p className={styles.hint}>{next}{acting ? ' Pick it again to cancel.' : ''}</p>
            {message && <p className={styles.error} role="alert">{message}</p>}
        </section>
    );
}
