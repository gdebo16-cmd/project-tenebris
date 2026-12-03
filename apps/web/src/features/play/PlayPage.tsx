// The phone remote (step 20, spec docs/specs/phone-controller.md): /campaign/:campId/play.
// A player opens it by scanning the QR code on the TV (the Join button on the TV, components/table/hud/RemoteJoin.tsx)
// or with the Remote button on the tale's page. It fills the whole phone screen (no site menus), like a game remote,
// and keeps the screen awake.
//
// Built so far: P1 the page and the way in; P2 the health (RemoteHealth.tsx), kept live by useLiveSheet.ts.
// Still to come: the pad (P3), the board's actions (P4) and the drawers (P5).
import { useState } from 'react';
import { Link, useParams } from 'react-router';
import { useCampaign } from '../../queries.ts';
import Loader from '../../components/ui/Loader';
import { messageOf, useCharacterSheetTools, type Reporter } from '../sheets/sheetTools.ts';
import { useWakeLock } from './useWakeLock.ts';
import { useLiveSheet } from './useLiveSheet.ts';
import { RemoteHealth } from './RemoteHealth.tsx';
import styles from '../../styles/features/play/PlayPage.module.css';

function PlayPage() {
    const { campId = '' } = useParams();
    const { data, isPending, error } = useCampaign(campId);
    useWakeLock();

    if (isPending) return <Loader text="Picking up the remote..." />;
    if (error) return <Notice text={`The remote couldn't load: ${error.message}`} campId={campId} />;

    const { campaign } = data;
    // the DM plays from the board and the DM page, not a remote
    if (campaign.role === 'dm') return <Notice text="The remote is for players. You run the tale from the board and the DM page." campId={campId} />;
    // each player has one character per tale, chosen on the tale's page
    if (campaign.character_id == null) return <Notice text="Choose your character on the tale's page first." campId={campId} />;

    return <Remote campId={campId} characterId={campaign.character_id} taleName={campaign.name} />;
}

// The remote itself, for one character in one tale
function Remote({ campId, characterId, taleName }: { campId: string; characterId: number; taleName: string }) {
    // the last thing the server said (a death roll's result, or why something didn't work), under the controls
    const [message, setMessage] = useState('');
    const report: Reporter = { done: setMessage, failed: setMessage, note: setMessage, feed: [] };
    const { tools, sheet } = useCharacterSheetTools(String(characterId), report);
    useLiveSheet(campId, characterId);

    if (sheet.isPending) return <Loader text="Picking up the remote..." />;
    if (sheet.error) return <Notice text={`The remote couldn't load: ${messageOf(sheet.error)}`} campId={campId} />;
    if (!tools) return null;
    const { creature } = tools;

    return (
        <main className={styles.remote}>
            <header className={styles.top}>
                {creature.portrait
                    ? <img className={styles.portrait} src={creature.portrait} alt="" />
                    : <span className={styles.portrait} aria-hidden="true">{creature.name[0] ?? '?'}</span>}
                <span className={styles.who}>
                    <strong className={styles.name}>{creature.name}</strong>
                    <span className={styles.tale}>Level {creature.level} · {taleName}</span>
                </span>
            </header>

            <RemoteHealth tools={tools} />
            {message && <p className={styles.message} role="status">{message}</p>}

            {/* P3–P4 fill this: the pad and the board's actions */}
            <section className={styles.body}>
                <p className={styles.soon}>The pad and your actions come in the next steps.</p>
            </section>

            {/* P5: the drawer buttons */}
            <footer className={styles.bottom}>
                <Link className={styles.round} to={`/characters/${characterId}`}>Full sheet</Link>
            </footer>
        </main>
    );
}

// A message in place of the remote, with the way back to the tale's page
function Notice({ text, campId }: { text: string; campId: string }) {
    return (
        <main className={styles.remote}>
            <section className={styles.body}>
                <p className={styles.soon}>{text}</p>
                <Link className={styles.round} to={`/campaign/${campId}`}>The tale's page</Link>
            </section>
        </main>
    );
}

export default PlayPage;
