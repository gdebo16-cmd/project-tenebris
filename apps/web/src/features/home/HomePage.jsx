import { Link } from 'react-router';
import { useHome } from '../../queries.ts';
import Loader from '../../components/ui/Loader';
import ui from '../../styles/components/layout/Page.module.css';
import styles from '../../styles/features/home/HomePage.module.css';

// Home: a welcome, then "continue" (your newest character and tale, one click from playing), then your characters
// and tales in small cards. Deleting lives on the Characters and Tales pages, not here.
function HomePage() {
    const { data, isPending, error } = useHome();

    if (error) return <p className={ui.page}>Failure is upon us: {error.message}</p>;
    if (isPending) return <Loader className={ui.page} text='Summoning your stories...' />;

    const { username, characters, campaigns, drafts = [] } = data;
    const lastCharacter = characters[0];
    const lastTale = campaigns[0];

    return (
        <main className={ui.page}>
            <div className={ui.head}>
                <div>
                    <h1 className={ui.title}>Welcome back, {username}</h1>
                    <p className={ui.subtitle}>Pick up where you left off.</p>
                </div>
                <div className={ui.actions}>
                    <Link className={ui.btn} to="/characters/new">New character</Link>
                    <Link className={ui.btn} to="/create_campaign">New tale</Link>
                </div>
            </div>

            {/* continue: your newest character and tale */}
            {(lastCharacter || lastTale) && (
                <section className={ui.grid2} aria-label="Continue">
                    {lastCharacter && <ContinueCharacter ch={lastCharacter} />}
                    {lastTale && <ContinueTale camp={lastTale} />}
                </section>
            )}

            {/* your characters, finished and not */}
            <section className={ui.section} aria-label="Your characters">
                <div className={ui.sectionHead}>
                    <h2 className={ui.label}>Your characters</h2>
                    <Link className={ui.more} to="/characters">See all</Link>
                </div>
                <div className={ui.grid4}>
                    {characters.map((ch) => <CharacterCard key={ch.id} ch={ch} />)}
                    {drafts.map((ch) => <CharacterCard key={ch.id} ch={ch} draft />)}
                    <Link className={ui.newCard} to="/characters/new" aria-label="Create a character">
                        <PlusIcon /> Create a character
                    </Link>
                </div>
            </section>

            {/* your tales */}
            <section className={ui.section} aria-label="Your tales">
                <div className={ui.sectionHead}>
                    <h2 className={ui.label}>Your tales</h2>
                    <Link className={ui.more} to="/campaign_list">See all</Link>
                </div>
                <div className={ui.grid4}>
                    {campaigns.map((camp) => <TaleCard key={camp.id} camp={camp} />)}
                    <Link className={`${ui.newCard} ${styles.tallNew}`} to="/campaign_list">
                        <span>Join with a code</span>
                        <span className={ui.hint}>or start a new tale</span>
                    </Link>
                </div>
            </section>
        </main>
    );
}

// ---- the parts (CharacterCard, TaleCard and PlusIcon are shared with the Characters and Tales pages) ----

const portrait = (ch) => ch.portrait_url ?? '/images/default-character.png';
const roleLine = (ch) => [ch.race, ch.class && (ch.subclass ? `${ch.class} (${ch.subclass})` : ch.class)].filter(Boolean).join(' · ');

function ContinueCharacter({ ch }) {
    return (
        <Link className={`${ui.card} ${ui.cardLink} ${styles.continue}`} to={`/characters/${ch.id}`}>
            <img className={styles.continuePortrait} src={portrait(ch)} alt="" />
            <span className={styles.continueText}>
                <span className={ui.label}>Continue</span>
                <strong className={styles.continueName}>{ch.name}</strong>
                <span className={styles.muted}>{roleLine(ch) || 'A character'}</span>
                <span className={`${ui.btn} ${ui.primary} ${styles.continueBtn}`}>Open sheet</span>
            </span>
        </Link>
    );
}

function ContinueTale({ camp }) {
    const dm = camp.role === 'dm';
    return (
        <div className={`${ui.card} ${styles.tale}`}>
            <Link to={`/campaign/${camp.id}`} className={styles.taleLink} aria-label={camp.name}>
                {camp.campaign_img_url
                    ? <img className={styles.taleImage} src={camp.campaign_img_url} alt="" />
                    : <span className={`${styles.taleImage} ${ui.noPicture}`} />}
            </Link>
            <div className={styles.taleBody}>
                <div className={styles.taleTitleRow}>
                    <Link to={`/campaign/${camp.id}`} className={styles.taleName}>{camp.name}</Link>
                    <span className={`${ui.badge} ${dm ? ui.badgeAccent : ''}`}>{dm ? 'DM' : 'Player'}</span>
                </div>
                <div className={ui.actions}>
                    <Link className={`${ui.btn} ${ui.primary}`} to={`/campaign/${camp.id}/table`}>Play session</Link>
                    {dm && <Link className={ui.btn} to={`/campaign/${camp.id}/dm`}>DM page</Link>}
                    {dm && <Link className={ui.btn} to={`/campaign/${camp.id}/maps`}>Map editor</Link>}
                </div>
            </div>
        </div>
    );
}

// children: extra buttons at the card's end (the Characters page's Delete)
export function CharacterCard({ ch, draft = false, children }) {
    return (
        <div className={`${ui.card} ${styles.charCard}`}>
            <Link className={styles.charLink} to={draft ? `/characters/${ch.id}/edit` : `/characters/${ch.id}`}>
                <img className={styles.charPortrait} src={portrait(ch)} alt="" />
                <span className={styles.charText}>
                    <strong className={styles.charName}>{ch.name || 'One with no name'}</strong>
                    {draft
                        ? <span className={styles.draft}>Unfinished{ch.class ? ` · ${ch.class}` : ''}</span>
                        : <span className={styles.muted}>{ch.class || ch.race || 'A character'}</span>}
                </span>
            </Link>
            {children}
        </div>
    );
}

// children: extra buttons under the card (the Tales page's Delete)
export function TaleCard({ camp, children }) {
    const dm = camp.role === 'dm';
    return (
        <div className={`${ui.card} ${styles.taleCard}`}>
            <Link className={styles.taleCardLink} to={`/campaign/${camp.id}`}>
                {camp.campaign_img_url
                    ? <img className={styles.taleCardImage} src={camp.campaign_img_url} alt="" />
                    : <span className={`${styles.taleCardImage} ${ui.noPicture}`} />}
                <span className={styles.taleCardText}>
                    <strong className={styles.charName}>{camp.name}</strong>
                    <span className={styles.muted}>{dm ? 'You run it' : 'You play'}{camp.description ? ` · ${camp.description}` : ''}</span>
                </span>
            </Link>
            {children}
        </div>
    );
}

export function PlusIcon() {
    return <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>;
}

export default HomePage;
