// The phone remote (step 20, spec docs/specs/phone-controller.md): /campaign/:campId/play.
// A player opens it by scanning the QR code on the TV (the Join button on the TV, components/table/hud/RemoteJoin.tsx)
// or with the Remote button on the tale's page. It fills the whole phone screen (no site menus), like a game remote,
// and keeps the screen awake. While it's open, the player's laptop board doesn't offer them moves or actions.
//
//   top      who you are, and whose turn it is (amber on yours, and the phone buzzes)        useYourTurn.ts
//   health   the bar, condition notes, − / + / Ward, the death rolls at 0 HP                 RemoteHealth.tsx
//   pad      a trackpad: hold toward a side to walk; after Attack or Help, swipe for targets, tap to pick   RemotePad.tsx, useTrackpad.ts, useAim.ts
//   actions  the board's action choice (Attack, Dash, Dodge... End turn)                     RemoteActions.tsx
//   bottom   round buttons opening drawers with parts of the sheet; Sheet opens the full sheet RemoteDrawers.tsx
// Pop-ups: the attack card after OK (pick what to attack with), and "use your reaction?".
import { useState } from 'react';
import { Link, useParams } from 'react-router';
import { useCampaign } from '../../queries.ts';
import Loader from '../../components/ui/Loader';
import { PendingAttacks } from '../../components/sheets/PendingAttacks.tsx';
import { ReactionAsk } from '../../components/table/panels/ReactionAsk.tsx';
import { useRemoteOpen } from '../table/hooks/remoteQueries.ts';
import { messageOf, useCharacterSheetTools, type Reporter } from '../sheets/sheetTools.ts';
import { useWakeLock } from './useWakeLock.ts';
import { useLiveSheet } from './useLiveSheet.ts';
import { useTvUp } from './useTvUp.ts';
import { useAim } from './useAim.ts';
import { useYourTurn } from './useYourTurn.ts';
import { RemoteHealth } from './RemoteHealth.tsx';
import { RemotePad, type Aiming } from './RemotePad.tsx';
import { RemoteActions } from './RemoteActions.tsx';
import { RemoteDrawers } from './RemoteDrawers.tsx';
import { useKeepAwake } from '../../hooks/useKeepAwake.ts';
import styles from '../../styles/features/play/PlayPage.module.css';

function PlayPage() {
    const { campId = '' } = useParams();
    const { data, isPending, error } = useCampaign(campId);
    useWakeLock();                  // the phone's screen stays on
    useKeepAwake();                 // and the free server doesn't fall asleep mid-session (hooks/useKeepAwake.ts)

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
    // the last thing the server said (a death roll's result, or why something didn't work), under the health
    const [message, setMessage] = useState('');
    const report: Reporter = { done: setMessage, failed: setMessage, note: setMessage, feed: [] };
    const { tools, sheet } = useCharacterSheetTools(String(characterId), report);
    const scene = useLiveSheet(campId, characterId);
    useRemoteOpen(campId);
    const up = useTvUp();
    const tokens = scene.data?.tokens ?? [];
    const token = tokens.find((t) => t.characterId === characterId) ?? null;
    const turns = scene.data?.turns ?? null;
    const turn = useYourTurn(turns, characterId);
    const aim = useAim(campId, token, tokens, setMessage);

    if (sheet.isPending) return <Loader text="Picking up the remote..." />;
    if (sheet.error) return <Notice text={`The remote couldn't load: ${messageOf(sheet.error)}`} campId={campId} />;
    if (!tools) return null;
    const { creature } = tools;

    const aimWord = aim.aim?.kind === 'help' ? 'Help against' : 'Attack';
    const aiming: Aiming | null = aim.aim && {
        title: aim.picked ? `${aimWord} ${aim.picked.token.name}` : aim.aim.kind === 'help' ? 'No foe next to you' : 'No one in reach',
        detail: aim.picked ? `${aim.picked.feet} ft${aim.count > 1 ? ' · swipe for the next one' : ''} · tap to pick` : `Press ${aim.aim.kind === 'help' ? 'Help' : 'Attack'} again to stop`,
        ready: !!aim.picked,
        busy: aim.busy,
        step: aim.step,
        ok: aim.confirm,
    };

    return (
        <main className={styles.remote}>
            <header className={`${styles.top} ${turn.yours ? styles.yourTurn : ''}`}>
                {creature.portrait
                    ? <img className={styles.portrait} src={creature.portrait} alt="" />
                    : <span className={styles.portrait} aria-hidden="true">{creature.name[0] ?? '?'}</span>}
                <span className={styles.who}>
                    <strong className={styles.name}>{creature.name}</strong>
                    <span className={styles.tale}>Level {creature.level} · {taleName}</span>
                </span>
                {turn.fight && <span className={styles.turn}>{turn.yours ? 'Your turn' : `${turn.whose}'s turn`}</span>}
            </header>

            <RemoteHealth tools={tools} />
            {message && <p className={styles.message} role="status">{message}</p>}

            <section className={styles.body}>
                <RemotePad campId={campId} token={token} turns={turns} up={up} aiming={aiming} setMessage={setMessage} />
            </section>
            {token && <RemoteActions campId={campId} token={token} turns={turns} aiming={aim.aim?.kind ?? null}
                start={aim.start} stop={aim.stop} setMessage={setMessage} />}

            {/* the round buttons and their drawers: parts of the sheet (Actions, Rolls, Inventory, Spellbook, Rest, Sheet) */}
            <RemoteDrawers tools={tools} characterId={characterId} message={message} />

            {/* after OK on Attack: what to attack with (the sheet's attack card, BA2) */}
            <PendingAttacks which={(a) => a.characterId === characterId} />
            {/* "use your reaction?" when someone else's act sets one off */}
            <ReactionAsk />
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
