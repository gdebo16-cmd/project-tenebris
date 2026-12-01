// Dash from the character sheet (turn economy E4, spec item 3: "a button on the card and on the character sheet"). The
// server finds the character's token on the board in play and Dashes it, as the card does: on its turn in a fight,
// it uses the action and adds another full speed of movement. The answer goes to the sheet's feed.
import { useState } from 'react';
import { api } from '../../../api.ts';
import { messageOf } from '../../../features/sheets/sheetTools.ts';
import styles from '../../../styles/components/sheets/blocks/SheetDash.module.css';

export function SheetDash({ id, onNote }: { id: string; onNote: (text: string) => void }) {
    const [busy, setBusy] = useState(false);
    const dash = () => {
        setBusy(true);
        api(`/api/characters/${id}/dash`, { method: 'POST' })
            .then(() => onNote('Dash: the action is used, and another full speed of movement is yours this turn.'), (err) => onNote(`Dash: ${messageOf(err)}`))
            .finally(() => setBusy(false));
    };
    return (
        <div className={styles.row}>
            <button type="button" className={styles.dash} disabled={busy} onClick={dash} title="On your turn in a fight: use the action to move another full speed">Dash</button>
        </div>
    );
}
