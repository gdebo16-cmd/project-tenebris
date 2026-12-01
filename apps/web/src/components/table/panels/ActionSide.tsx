// The token's action block beside the board (turn economy E3/E4): opened by Attack on its card (ActionBlock.tsx).
import { type Token, type Turns } from '../../../features/table/hooks/tableQueries.ts'
import { type Acting } from '../../../features/table/hooks/tableTypes.ts'
import { ActionBlock } from './ActionBlock.tsx'
import styles from '../../../styles/components/table/panels/ActionSide.module.css'

export function ActionSide({ campId, token, turns, acting, setActing, setMessage, onClose, dm }: {
    campId: string; token: Token; turns: Turns | null; dm: boolean;
    acting: Acting | null; setActing: (a: Acting | null) => void; setMessage: (m: string) => void; onClose: () => void;
}) {
    return (
        <aside className={styles.side} aria-label={`${token.name}'s actions`}>
            <div className={styles.head}>
                <h2 className={styles.title}>{token.name}</h2>
                <button type="button" className={styles.close} aria-label="Close the action block" onClick={onClose}>✕</button>
            </div>
            <ActionBlock campId={campId} token={token} turns={turns} acting={acting} setActing={setActing} setMessage={setMessage} dm={dm} />
        </aside>
    );
}
