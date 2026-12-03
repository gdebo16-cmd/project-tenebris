// The phone remote (step 20, spec docs/specs/phone-controller.md): /campaign/:campId/play.
// A player opens it by scanning the QR code on the TV (the Join button on the TV, components/table/hud/RemoteJoin.tsx) or with the Remote button on
// the tale's page. It fills the whole phone screen (no site menus), like a game remote, and keeps the screen awake.
//
// P1 (this step): the page, who you're playing, and the way in. The health bar (P2), the pad (P3), the board's actions
// (P4) and the drawers (P5) are added in the next steps.
import { Link, useParams } from 'react-router';
import { useCampaign } from '../../queries.ts';
import Loader from '../../components/ui/Loader';
import { useWakeLock } from './useWakeLock.ts';
import styles from '../../styles/features/play/PlayPage.module.css';

function PlayPage() {
    const { campId = '' } = useParams();
    const { data, isPending, error } = useCampaign(campId);
    useWakeLock();

    if (isPending) return <Loader text="Picking up the remote..." />;
    if (error) return <Notice text={`The remote couldn't load: ${error.message}`} campId={campId} />;

    const { campaign, members } = data;
    // the DM plays from the board and the DM page, not a remote
    if (campaign.role === 'dm') return <Notice text="The remote is for players. You run the tale from the board and the DM page." campId={campId} />;
    // each player has one character per tale, chosen on the tale's page
    const me = members.find((m) => m.character_id != null && m.character_id === campaign.character_id);
    if (!me || campaign.character_id == null) return <Notice text="Choose your character on the tale's page first." campId={campId} />;

    return (
        <main className={styles.remote}>
            <header className={styles.top}>
                {me.portrait_url
                    ? <img className={styles.portrait} src={me.portrait_url} alt="" />
                    : <span className={styles.portrait} aria-hidden="true">{(me.character_name ?? '?')[0]}</span>}
                <span className={styles.who}>
                    <strong className={styles.name}>{me.character_name}</strong>
                    <span className={styles.tale}>{campaign.name}</span>
                </span>
            </header>

            {/* P2–P5 fill this: the health bar, the pad, the board's actions and the drawer buttons */}
            <section className={styles.body}>
                <p className={styles.soon}>Your remote is connected. Its controls come in the next steps.</p>
            </section>

            <footer className={styles.bottom}>
                <Link className={styles.round} to={`/characters/${campaign.character_id}`}>Full sheet</Link>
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
