import sheet from '../../styles/components/sheets/Sheet.module.css';
import styles from '../../styles/features/dm/DmPage.module.css';
import { useDmTools } from './DmContext.tsx';
import { ErrorLine } from './DmBlockParts.tsx';

export function InitiativeBlock() {
    const { data, change } = useDmTools();
    // a record with no order is no fight: it may hold a lineup (BA3) or who hid between fights (BA4)
    const init = data.initiative && data.initiative.order.length > 0 ? data.initiative : null;
    const between = data.initiative;
    const busy = change.initiative.isPending;
    // BA3: the lineup is open on the board (Initiate combat) and the fight hasn't started
    const gathering = !init && between?.lineup ? between.lineup.filter((e) => !e.out && e.roll == null).length : null;
    return (
        <section className={sheet.block} aria-label="Initiative">
            <div className={sheet.hpLine}>
                <h2 className={sheet.heading}>Initiative</h2>
                {init && gathering == null && <span className={sheet.muted}>Round {init.round}</span>}
            </div>
            {!init && gathering == null && <span className={sheet.muted}>No fight running. Roll to sort everyone in the party and the encounter.</span>}
            {gathering != null && <span className={sheet.muted}>The fight is being gathered on the board ({gathering} still to roll). Start it there.</span>}
            {init?.order.map((e, i) => (
                <div key={`${e.kind}-${e.id}`} className={`${styles.turn} ${i === init.turn ? styles.turnNow : ''}`} aria-current={i === init.turn ? 'step' : undefined}>
                    <span>{e.name}</span>
                    <span>{e.roll}</span>
                </div>
            ))}
            <div className={styles.quick}>
                <button type="button" className={`${sheet.button} ${sheet.primary}`} disabled={busy} onClick={() => change.initiative.mutate('roll')}>{init ? 'Re-roll' : 'Roll initiative'}</button>
                <button type="button" className={sheet.button} disabled={busy || !init} onClick={() => change.initiative.mutate('next')}>Next turn</button>
                <button type="button" className={sheet.button} disabled={busy || !init} onClick={() => change.initiative.mutate('clear')}>End fight</button>
            </div>
            <ErrorLine errors={[change.initiative.error]} />
        </section>
    );
}
