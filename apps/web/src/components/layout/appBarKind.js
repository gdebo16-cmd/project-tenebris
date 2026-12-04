// Which top bar a page gets (AppBar.jsx):
//   'full' : the brand, Home · Tales · Characters, the menu and you; on a phone, a tab bar at the bottom too
//   'slim' : a thin strip for the sheets (character, monster, DM page), so the room goes to the sheet
//   null   : none: the board, the map editor and the dice lab fill the whole screen (they keep the menu button)
export function appBarKind(pathname) {
    if (/^\/campaign\/[^/]+\/(table|maps|dice)(\/|$)/.test(pathname)) return null;
    if (/^\/characters\/\d+\/?$/.test(pathname)) return 'slim';
    if (/^\/monsters\/\d+\/?$/.test(pathname)) return 'slim';
    if (/^\/campaign\/[^/]+\/dm\/?$/.test(pathname)) return 'slim';
    return 'full';
}

// The app bar's menu button opens the site menu (Sidebar.jsx listens for this)
export const OPEN_MENU = 'tenebris:open-menu';
export const openMenu = () => window.dispatchEvent(new Event(OPEN_MENU));
