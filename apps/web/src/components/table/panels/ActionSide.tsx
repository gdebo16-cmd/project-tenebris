// The token's action block beside the board (turn economy E3/E4): opened by Attack on its card. Picking an attack or a
// spell here turns the board into "click the target" (or "click where the area goes"), as the Act menu did.
import { type Token, type Turns } from '../../../features/table/hooks/tableQueries.ts'
import { type Acting } from '../../../features/table/hooks/tableTypes.ts'
import { ActPanel } from '../toolbar/ActPanel.tsx'
import styles from '../../../styles/components/table/panels/ActionSide.module.css'

export function ActionSide({ token, acting, setActing, onClose }: {
    campId: string; token: Token; turns: Turns | null;
    acting: Acting | null; setActing: (a: Acting | null) => void; onClose: () => void;
}) {
    return (
        <aside className={styles.side} aria-label={`${token.name}'s actions`}>
            <div className={styles.head}>
                <h2 className={styles.title}>{token.name}</h2>
                <button type="button" className={styles.close} aria-label="Close the action block" onClick={onClose}>✕</button>
            </div>
            <ActPanel token={token} acting={acting} setActing={setActing} />
        </aside>
    );
}
