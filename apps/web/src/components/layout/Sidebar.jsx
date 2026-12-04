import { useEffect, useRef, useState } from 'react';
import { NavLink, useLocation } from 'react-router';
import LogoutLink from './LogoutLink';
import LookSettings from './settings/LookSettings';
import GraphicsSettings from './settings/GraphicsSettings';
import AccountSettings from './settings/AccountSettings';
import styles from '../../styles/components/layout/Sidebar.module.css';
import SidebarCharacter from './SidebarCharacter';
import SidebarCampaign from './SidebarCampaign';
import SidebarSheetLayout from './SidebarSheetLayout';
import SidebarTable from './SidebarTable';
import { appBarKind, OPEN_MENU } from './appBarKind';

// The site menu: a side panel. The top bar's menu button opens it (AppBar.jsx); pages without a top bar (the board,
// the map editor, the dice lab) get this file's own floating button.
// Two views in the same panel: the menu (Home, Adventures, Settings, Log Out) and Settings (look + account).
export default function Sidebar() {
    const dialog = useRef(null);
    const [view, setView] = useState('menu');
    const { pathname } = useLocation();
    const location = useLocation();

    const open = () => { setView('menu'); dialog.current.showModal(); };
    const close = () => dialog.current?.close();

    // the top bar's menu button (and the phone tab bar's More) ask for the menu with an event
    const opener = useRef(open);
    opener.current = open;
    useEffect(() => {
        const onOpen = () => opener.current();
        window.addEventListener(OPEN_MENU, onOpen);
        return () => window.removeEventListener(OPEN_MENU, onOpen);
    }, []);
    const ownButton = appBarKind(pathname) === null;      // no top bar on this page: show the floating button

    // Following a link changes the page: close the panel
    useEffect(() => { close(); }, [pathname]);

    // A click on the dimmed area outside the panel closes it
    // (inside the panel, the click lands on .inner or its children, never on the <dialog> itself)
    const onDialogClick = (e) => { if (e.target === dialog.current) close(); };

    useEffect(() => { close(); }, [location.key]);

    return (
        <>
            {ownButton && (
                <button type="button" className={styles.hamburger} aria-label="Open menu" aria-haspopup="dialog" onClick={open}>
                    <span /><span /><span />
                </button>
            )}

            <dialog ref={dialog} className={styles.panel} aria-label="Menu" onClick={onDialogClick}>
                
                <div className={styles.inner}>
                    <div className={styles.top}>
                        <div className={styles.titleContainer}>
                                {view === 'settings' && (
                                <button type="button" className={styles.backButton} onClick={() => setView('menu')}>‹ Back</button>  
                            )} 
                            <h2 className={styles.title}>{view === 'menu' ? 'Menu' : 'Settings'}</h2>
                            <button type="button" className={styles.iconButton} aria-label="Close menu" onClick={close}>×</button> 
                        </div>
                    </div>

                    {view === 'menu' ? (
                        <nav className={styles.links}>
                            {/* what belongs to this page first (this character, this tale, the table), then the rest */}
                            <div className={styles.sections}>
                                <SidebarCharacter />
                                <SidebarCampaign />
                                <SidebarTable />
                                <SidebarSheetLayout onDone={close} />
                                <h3 className={styles.group}>Adventures</h3>
                                <NavLink className={styles.link} to="/campaign_list">Tale list</NavLink>
                                <NavLink className={styles.link} to="/create_campaign">Create a tale</NavLink>
                                <NavLink className={styles.link} to="/characters/new">Create a character</NavLink>
                                <h3 className={styles.group}>Books</h3>
                                <NavLink className={styles.link} to="/books/handbook">Players Handbook</NavLink>
                                <NavLink className={styles.link} to="/books/monsters">Monster Manual</NavLink>
                                <NavLink className={styles.link} to="/books/compendium">Eldrathar Compendium</NavLink>
                            </div>
                            {/* always at the foot */}
                            <div className={styles.foot}>
                                <NavLink className={styles.link} to="/home" onClick={close}>Home</NavLink>
                                <button type="button" className={styles.link} onClick={() => setView('settings')}>Settings <span className={styles.chev}>›</span></button>
                                <LogoutLink className={`${styles.link} ${styles.logout}`} />
                            </div>
                        </nav>
                    ) : (
                        <div className={styles.settings}>
                            <LookSettings />
                            <GraphicsSettings />
                            <AccountSettings />
                        </div>
                    )}
                </div>
            </dialog>
        </>
    );
}