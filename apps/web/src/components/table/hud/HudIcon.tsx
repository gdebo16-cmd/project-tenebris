// The HUD's icons: one set of thin line drawings (24 x 24, 1.75 stroke), all drawn in the text colour, so an icon is
// soft white normally and gold when its button is on (hud.css). Add an icon: one more entry in PATHS.
const PATHS: Record<string, string> = {
    move: 'M12 3v18M3 12h18M12 3l-3 3M12 3l3 3M12 21l-3-3M12 21l3-3M3 12l3-3M3 12l3 3M21 12l-3-3M21 12l-3 3',
    select: 'M5 4l13 6.5-5.6 1.7L10 18z',
    delete: 'M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3',
    shapes: 'M9.5 14.5a5.5 5.5 0 1 1 5-8M13 11h8v8h-8z',
    measure: 'M3 16.5L16.5 3 21 7.5 7.5 21zM7 12.5l2 2M10 9.5l2 2M13 6.5l2 2',
    paint: 'M18.5 3.5a2.1 2.1 0 0 1 3 3L12 16l-4-4zM8 12c-2.5 0-4 1.6-4 4 0 1.8-1 3-2 3.5 1.5.6 3.5.5 5-.5 1.6-1.1 2.5-2.6 2.5-4',
    objects: 'M12 2.8l8 4.6v9.2l-8 4.6-8-4.6V7.4zM4 7.4l8 4.6 8-4.6M12 12v9.2',
    characters: 'M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20c.6-3.4 3.2-5.5 6.5-5.5s5.9 2.1 6.5 5.5M16 4.3a3.5 3.5 0 0 1 0 6.4M18 14.8c1.9.7 3.2 2.5 3.5 5.2',
    settings: 'M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0M16 4v4M10 10v4M18 16v4',
    camera: 'M3 7.5h3.5L8 5h8l1.5 2.5H21v11.5H3zM12 16.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z',
    fit: 'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5',
    eye: 'M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z',
    photo: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM14.3 3.3L9.5 11.6M20.4 9H10.9M18.4 18.2L13.6 9.9M9.7 20.7l4.8-8.3M3.6 15h9.5M5.6 5.8l4.8 8.3',
    close: 'M6 6l12 12M18 6L6 18',
    more: 'M5 12h.01M12 12h.01M19 12h.01',
    boards: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
    tv: 'M3 5h18v12H3zM8 21h8M12 17v4',
    menu: 'M4 7h16M4 12h16M4 17h16',
    phone: 'M7 2.5h10a1 1 0 0 1 1 1v17a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1v-17a1 1 0 0 1 1-1zM11 18.5h2',
    // the phone remote's drawers (step 20 P5): rolls, inventory, spell book, rest
    dice: 'M5 4h14a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zM8.5 8.5h.01M15.5 8.5h.01M12 12h.01M8.5 15.5h.01M15.5 15.5h.01',
    bag: 'M5.5 8h13l-1.2 12H6.7zM9 8V6.5a3 3 0 0 1 6 0V8',
    book: 'M5 4.5h9.5A2.5 2.5 0 0 1 17 7v13H7.5A2.5 2.5 0 0 1 5 17.5zM5 17.5A2.5 2.5 0 0 1 7.5 15H17M19 6v14',
    moon: 'M20 14.5A8.5 8.5 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z',
    sheet: 'M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h7',
    play: 'M7 4.5v15L19.5 12z',
    chevron: 'M8 10l4 4 4-4',
    add: 'M12 5v14M5 12h14',
    cube: 'M12 2.8l8 4.6v9.2l-8 4.6-8-4.6V7.4zM4 7.4l8 4.6 8-4.6M12 12v9.2',
    map: 'M3 6.5l6-2.5 6 2.5 6-2.5v13.5l-6 2.5-6-2.5-6 2.5zM9 4v13.5M15 6.5V20',
    reset: 'M4 12a8 8 0 1 0 2.4-5.7M4 4v4.5h4.5',
    iso: 'M12 3l8.5 4.5L12 12 3.5 7.5zM3.5 7.5v9L12 21l8.5-4.5v-9M12 12v9',
    shoulder: 'M15 7.5a3 3 0 1 0 0-.01M9.5 21c.4-3.6 2.6-6 5.5-6s5.1 2.4 5.5 6M3 14l4-3 4 3',
    fly: 'M2.5 13.5l19-8-5.5 15-3.5-6.5zM12.5 14l9-8.5',
    follow: 'M12 21s-7-6.2-7-11.5a7 7 0 1 1 14 0C19 14.8 12 21 12 21zM12 12a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z',
    orbit: 'M12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM3 12c0-2.8 4-5 9-5s9 2.2 9 5-4 5-9 5c-2 0-3.8-.3-5.3-1M6.7 16l.8-2.4M6.7 16l2.5.5',
    director: 'M3 8h13v10H3zM16 11l5-3v10l-5-3M5.5 5.5a2 2 0 1 0 0-.01M11 5.5a2 2 0 1 0 0-.01',
    terrain: 'M2.5 19.5l6-10 4 6.5 2.5-3.5 6.5 7zM15.5 7.5a2 2 0 1 0 0-.01',
    scene: 'M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 2.5v2M12 19.5v2M4.6 4.6l1.4 1.4M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4L6 18M18 6l1.4-1.4',
    // the action choice (board actions BA1)
    attack: 'M14.5 3.5h6v6L9 21l-6-6zM6.5 11.5l6 6M3 21l3-3',
    dash: 'M4 6l6 6-6 6M12 6l6 6-6 6',
    dodge: 'M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z',
    disengage: 'M19 12H6M10 7l-5 5 5 5M21 5v14',
    hide: 'M3 3l18 18M10.6 6.2A9.6 9.6 0 0 1 12 6c6.4 0 10 6 10 6a17 17 0 0 1-3.2 3.9M6.6 7.6A17 17 0 0 0 2 12s3.6 6 10 6a9.5 9.5 0 0 0 4.4-1.1M9.9 10a3 3 0 0 0 4.1 4.1',
    search: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM16 16l5 5',
    help: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 8v8M8 12h8',
    object: 'M9 3h6M10 3v5l-5 9a2 2 0 0 0 1.8 3h10.4a2 2 0 0 0 1.8-3l-5-9V3M7.5 14h9',
    endTurn: 'M5 5l9 7-9 7zM18 5v14',
    // the DM's affliction tool (board actions BA5)
    skull: 'M12 3a8 8 0 0 0-8 8c0 2.6 1.2 4.4 3 5.5V20h10v-3.5c1.8-1.1 3-2.9 3-5.5a8 8 0 0 0-8-8zM9 13a1.5 1.5 0 1 0 0-.01M15 13a1.5 1.5 0 1 0 0-.01M10 20v-2M14 20v-2',
};

export type HudIconName = keyof typeof PATHS;

export function HudIcon({ name, size = 18 }: { name: HudIconName; size?: number }) {
    return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}
            strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
            <path d={PATHS[name]} />
        </svg>
    );
}
