import { Link, useLocation, useMatch } from 'react-router';
import { useMe, useCampaign } from '../../queries.ts';
import { useSheet } from '../../features/sheets/queries.ts';
import { appBarKind, openMenu } from './appBarKind';
import styles from '../../styles/components/layout/AppBar.module.css';

// The top of every logged-in page (appBarKind.js says which kind). The site menu (Sidebar.jsx) still holds the rest:
// settings, the character editor, the table's links.
export default function AppBar() {
    const { pathname } = useLocation();
    const kind = appBarKind(pathname);
    if (!kind) return null;
    return kind === 'slim' ? <SlimBar /> : <FullBar />;
}

// The brand: the mark, and the name (on the full bar)
function Brand({ withName }) {
    return (
        <Link to="/home" className={styles.brand} aria-label="Eldrid Tales: home">
            <span className={styles.mark} aria-hidden="true">ET</span>
            {withName && <span className={styles.name}>Eldrid Tales</span>}
        </Link>
    );
}

function MenuButton() {
    return (
        <button type="button" className={styles.iconBtn} aria-label="Open menu" aria-haspopup="dialog" onClick={openMenu}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
        </button>
    );
}

// Your initials, from your username
function Me() {
    const me = useMe();
    const name = me.data?.username ?? '';
    const initials = name.split(/[\s_-]+/).map((w) => w[0]).join('').slice(0, 2).toUpperCase() || '·';
    return <span className={styles.avatar} title={name} aria-label={`Signed in as ${name}`}>{initials}</span>;
}

// The main places. The phone's tab bar shows the same ones at the bottom.
const PLACES = [
    { to: '/home', label: 'Home', icon: 'M4 11l8-6 8 6v8a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z' },
    { to: '/campaign_list', label: 'Tales', icon: 'M5 4h11l3 3v13H5zM9 9h7M9 13h7M9 17h4', also: ['/campaign/', '/create_campaign', '/join/'] },
    { to: '/characters', label: 'Characters', icon: 'M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c.7-4 4-6.5 8-6.5s7.3 2.5 8 6.5', also: ['/characters/'] },
];
// A place is "here" on its own page and on the pages under it (a tale's page is under Tales). Plain Links, not
// NavLinks: a NavLink decides "here" for itself and ignores this.
const isHere = (place, pathname) => pathname === place.to || (place.also ?? []).some((p) => pathname.startsWith(p));

function FullBar() {
    const { pathname } = useLocation();
    return (
        <>
            <header className={styles.bar}>
                <Brand withName />
                <nav className={styles.nav} aria-label="Main">
                    {PLACES.map((p) => (
                        <Link key={p.to} to={p.to} className={styles.navLink} aria-current={isHere(p, pathname) ? 'page' : undefined}>{p.label}</Link>
                    ))}
                </nav>
                <span className={styles.spacer} />
                <MenuButton />
                <Me />
            </header>
            {/* phones: the main places at the bottom, under the thumb */}
            <nav className={styles.tabBar} aria-label="Main">
                {PLACES.map((p) => (
                    <Link key={p.to} to={p.to} className={styles.tab} aria-current={isHere(p, pathname) ? 'page' : undefined}>
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={p.icon} /></svg>
                        {p.label}
                    </Link>
                ))}
                <button type="button" className={styles.tab} onClick={openMenu}>
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
                    More
                </button>
            </nav>
        </>
    );
}

// The sheets' strip: where you are, the sheet's own buttons, the menu
function SlimBar() {
    const character = useMatch('/characters/:id');
    const dm = useMatch('/campaign/:campId/dm');
    return (
        <header className={`${styles.bar} ${styles.slim}`}>
            <Brand />
            {character && <CharacterTrail id={character.params.id} />}
            {dm && <DmTrail campId={dm.params.campId} />}
            {!character && !dm && <nav className={styles.trail} aria-label="Where you are"><span className={styles.here}>Monster</span></nav>}
            <span className={styles.spacer} />
            {character && <CharacterButtons id={character.params.id} />}
            <MenuButton />
        </header>
    );
}

function CharacterTrail({ id }) {
    const sheet = useSheet(id);
    return (
        <nav className={styles.trail} aria-label="Where you are">
            <Link to="/characters">Characters</Link>
            <span aria-hidden="true">›</span>
            <span className={styles.here}>{sheet.data?.creature.name ?? '…'}</span>
        </nav>
    );
}

// Only the owner edits a character, so only the owner gets these
function CharacterButtons({ id }) {
    const sheet = useSheet(id);
    if (sheet.data?.access !== 'owner') return null;
    return (
        <>
            <Link to={`/characters/${id}/inventory`} className={styles.textBtn}>Inventory</Link>
            <Link to={`/characters/${id}/edit`} className={styles.textBtn}>Edit</Link>
        </>
    );
}

function DmTrail({ campId }) {
    const camp = useCampaign(campId);
    return (
        <nav className={styles.trail} aria-label="Where you are">
            <Link to={`/campaign/${campId}`}>{camp.data?.campaign?.name ?? 'Tale'}</Link>
            <span aria-hidden="true">›</span>
            <span className={styles.here}>DM page</span>
        </nav>
    );
}
