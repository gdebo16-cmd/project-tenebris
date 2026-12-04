// The shared frame of the three reference books (Players Handbook, Monster Manual, Eldrathar Compendium):
// a searchable table of contents on the left and the reading pane on the right. On a phone the contents become a
// list on top; once you open an entry, the list folds away behind a "Contents" button so the entry gets the screen.
import { useEffect, useState, type ReactNode } from 'react';
import { Link, useLocation } from 'react-router';
import { countToc, groupToc, type TocEntry } from '../../../../../packages/rules/src/books.ts';
import styles from '../../styles/features/books/BookLayout.module.css';

export type BookLink = { to: string; label: string };

type Props = {
    title: string;                       // the book's name
    basePath: string;                    // '/books/monsters'
    toc: TocEntry[];                     // every entry, in reading order
    entryPath: (id: string) => string;   // where one entry lives
    selectedId: string | null;           // the entry open now (null = the book's front page)
    searchPlaceholder?: string;
    filters?: ReactNode;                 // extra filters under the search (the Monster Manual's ranks and factions)
    children: ReactNode;                 // the reading pane
};

const BOOKS: BookLink[] = [
    { to: '/books/handbook', label: 'Players Handbook' },
    { to: '/books/monsters', label: 'Monster Manual' },
    { to: '/books/compendium', label: 'Eldrathar Compendium' },
];

export default function BookLayout({ title, basePath, toc, entryPath, selectedId, searchPlaceholder, filters, children }: Props) {
    const [search, setSearch] = useState('');
    const [contentsOpen, setContentsOpen] = useState(false);     // phones: show the list even while an entry is open
    const { pathname } = useLocation();
    const groups = groupToc(toc, search);

    // opening another entry on a phone folds the contents away again
    useEffect(() => { setContentsOpen(false); }, [pathname]);

    const folded = selectedId !== null && !contentsOpen;

    return (
        <main className={styles.page}>
            <div className={styles.head}>
                <h1 className={styles.title}>{title}</h1>
                <nav className={styles.books} aria-label="Books">
                    {BOOKS.map((b) => (
                        <Link key={b.to} to={b.to} className={styles.bookLink} aria-current={b.to === basePath ? 'page' : undefined}>{b.label}</Link>
                    ))}
                </nav>
            </div>

            <div className={styles.layout}>
                <aside className={folded ? `${styles.toc} ${styles.tocFolded}` : styles.toc} aria-label={`${title} contents`}>
                    <input type="search" className={styles.search} value={search} onChange={(e) => setSearch(e.target.value)}
                        placeholder={searchPlaceholder ?? 'Search the contents…'} aria-label={`Search ${title}`} />
                    {filters}
                    <p className={styles.count} aria-live="polite">
                        {search ? `${countToc(groups)} of ${toc.length} entries` : `${toc.length} entries`}
                    </p>
                    <nav className={styles.list}>
                        {groups.length === 0 && <p className={styles.none}>Nothing matches. Try fewer words.</p>}
                        {groups.map((g) => (
                            <div key={g.label || '_'} className={styles.group}>
                                {g.label && <h2 className={styles.groupLabel}>{g.label}</h2>}
                                <ul className={styles.items}>
                                    {g.entries.map((e) => (
                                        <li key={e.id}>
                                            <Link to={entryPath(e.id)} className={styles.item} aria-current={e.id === selectedId ? 'page' : undefined}>
                                                <span className={styles.itemTitle}>{e.title}</span>
                                                {e.note && <span className={styles.itemNote}>{e.note}</span>}
                                            </Link>
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        ))}
                    </nav>
                </aside>

                <article className={folded ? styles.reading : `${styles.reading} ${styles.readingFolded}`}>
                    {selectedId !== null && (
                        <button type="button" className={styles.contentsBtn} onClick={() => setContentsOpen((o) => !o)} aria-expanded={contentsOpen}>
                            {contentsOpen ? 'Hide contents' : '☰ Contents'}
                        </button>
                    )}
                    {children}
                </article>
            </div>
        </main>
    );
}