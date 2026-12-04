// The Eldrathar Compendium (/books/compendium and /books/compendium/:chapter): the lore of Tales of Eldrathar, from
// packages/content/lore.json. That file is made from the HTML export of the "Tales of Eldrathar Compendium" on
// Gabriel's desktop by scripts/lore-from-html.mjs. The lore is loaded only when this book is opened (lazy import).
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router';
import type { TocEntry } from '../../../../../packages/rules/src/books.ts';
import Loader from '../../components/ui/Loader.jsx';
import BookLayout from './BookLayout.tsx';
import LoreBlocks, { blockText, type Lore } from './LoreBlocks.tsx';
import { Inline } from './Inline.tsx';
import styles from '../../styles/features/books/Compendium.module.css';

function useLore() {
    const [lore, setLore] = useState<Lore | null>(null);
    useEffect(() => {
        let alive = true;
        import('../../../../../packages/content/lore.json').then((m) => { if (alive) setLore(m.default as unknown as Lore); });
        return () => { alive = false; };
    }, []);
    return lore;
}

export default function CompendiumPage() {
    const { chapter } = useParams();
    const lore = useLore();
    if (!lore) return <Loader text="Opening the Compendium…" />;

    const toc: TocEntry[] = lore.chapters.map((c) => ({
        id: c.id,
        title: c.title,
        group: c.part ?? 'Front matter',
        note: c.kicker,
        text: `${c.deck} ${c.blocks.map(blockText).join(' ')}`,
    }));
    const index = lore.chapters.findIndex((c) => c.id === chapter);
    const current = index >= 0 ? lore.chapters[index] : null;
    const prev = index > 0 ? lore.chapters[index - 1] : null;
    const next = index >= 0 && index < lore.chapters.length - 1 ? lore.chapters[index + 1] : null;

    return (
        <BookLayout title="Eldrathar Compendium" basePath="/books/compendium" toc={toc} entryPath={(id) => `/books/compendium/${id}`}
            selectedId={chapter ?? null} searchPlaceholder="Search the lore…">
            {current ? (
                <article className={styles.chapter}>
                    <header className={styles.chapterHead}>
                        <p className={styles.kicker}>{current.kicker}</p>
                        <h2 className={styles.chapterTitle}>{current.title}</h2>
                        {current.deck && <p className={styles.deck}><Inline text={current.deck} /></p>}
                    </header>
                    <LoreBlocks blocks={current.blocks} />
                    <nav className={styles.pager} aria-label="Previous and next chapter">
                        {prev ? <Link to={`/books/compendium/${prev.id}`} className={styles.pagerLink}>‹ {prev.title}</Link> : <span />}
                        {next && <Link to={`/books/compendium/${next.id}`} className={styles.pagerLink}>{next.title} ›</Link>}
                    </nav>
                </article>
            ) : chapter ? (
                <p className={styles.note}>That chapter isn't in the compendium. <Link to="/books/compendium">Back to the contents</Link></p>
            ) : (
                <div className={styles.cover}>
                    <img className={styles.coverArt} src={lore.book.cover.src} alt={lore.book.cover.alt} />
                    <div className={styles.coverCopy}>
                        <p className={styles.kicker}>{lore.book.eyebrow}</p>
                        <h2 className={styles.coverTitle}><Inline text={lore.book.title} /></h2>
                        <p className={styles.coverSub}>{lore.book.subtitle}</p>
                        <p className={styles.coverTag}>{lore.book.tagline}</p>
                        <Link to={`/books/compendium/${lore.chapters[0].id}`} className={styles.start}>Start reading ›</Link>
                    </div>
                </div>
            )}
        </BookLayout>
    );
}