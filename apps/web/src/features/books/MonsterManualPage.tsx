// The Monster Manual (/books/monsters and /books/monsters/:id): every monster in the content pack, A to Z, with the
// same search, rank chips and faction list as the tale page's monster browser (findInCatalog in @tenebris/rules/monster).
// Each monster opens as a classic stat block (StatBlock.tsx). The pack comes from /api/content, loaded once you're
// logged in, so every logged-in player and DM can read it.
import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router';
import { MONSTER_FACTIONS, MONSTER_RANKS, findInCatalog, rankLabel } from '@tenebris/rules/monster';
import { alphabetical, letterOf, type TocEntry } from '../../../../../packages/rules/src/books.ts';
import useContent from '../../hooks/useContent';
import Loader from '../../components/ui/Loader.jsx';
import BookLayout from './BookLayout.tsx';
import StatBlock, { factionLabel, type BookMonster, type SizeRow } from './StatBlock.tsx';
import styles from '../../styles/features/books/MonsterManual.module.css';

export default function MonsterManualPage() {
    const { id } = useParams();
    const { content } = useContent() as unknown as { content: { monsters?: BookMonster[]; sizes?: SizeRow[] } | null };
    const [rank, setRank] = useState('');
    const [faction, setFaction] = useState('');

    const monsters = useMemo(() => alphabetical(content?.monsters ?? []), [content]);
    // the rank and faction filters narrow the contents (the search box in the contents searches names)
    const shown = useMemo(() => {
        const found = new Set(findInCatalog(monsters, { faction }).map((m) => m.id));
        return monsters.filter((m) => found.has(m.id) && (!rank || m.rank === rank));
    }, [monsters, faction, rank]);

    const toc: TocEntry[] = shown.map((m) => ({
        id: String(m.id),
        title: m.name,
        group: letterOf(m.name),
        note: rankLabel(m.rank),
        text: `${factionLabel(m.faction)} ${m.type ?? ''}`,
    }));

    if (!content) return <Loader text="Opening the Monster Manual…" />;
    const selected = id ? monsters.find((m) => String(m.id) === id) ?? null : null;
    const index = selected ? shown.findIndex((m) => m.id === selected.id) : -1;
    const prev = index > 0 ? shown[index - 1] : null;
    const next = index >= 0 && index < shown.length - 1 ? shown[index + 1] : null;

    const filters = (
        <div className={styles.filters}>
            <select className={styles.faction} aria-label="Faction" value={faction} onChange={(e) => setFaction(e.target.value)}>
                <option value="">Every faction</option>
                {MONSTER_FACTIONS.map((f) => <option key={f.key} value={f.key}>{f.kind === 'Factions' ? f.label : `${f.kind} · ${f.label}`}</option>)}
            </select>
            <div className={styles.ranks} role="group" aria-label="Rank">
                <button type="button" className={styles.rank} aria-pressed={rank === ''} onClick={() => setRank('')}>Every rank</button>
                {MONSTER_RANKS.map((r) => (
                    <button key={r.key} type="button" className={styles.rank} aria-pressed={rank === r.key} title={r.job}
                        onClick={() => setRank(rank === r.key ? '' : r.key)}>{r.label}</button>
                ))}
            </div>
        </div>
    );

    return (
        <BookLayout title="Monster Manual" basePath="/books/monsters" toc={toc} entryPath={(mid) => `/books/monsters/${mid}`}
            selectedId={id ?? null} searchPlaceholder="Search monsters…" filters={filters}>
            {selected ? (
                <>
                    <StatBlock m={selected} sizes={content.sizes ?? []} />
                    <nav className={styles.pager} aria-label="Previous and next monster">
                        {prev ? <Link to={`/books/monsters/${prev.id}`} className={styles.pagerLink}>‹ {prev.name}</Link> : <span />}
                        {next && <Link to={`/books/monsters/${next.id}`} className={styles.pagerLink}>{next.name} ›</Link>}
                    </nav>
                </>
            ) : id ? (
                <p className={styles.note}>That monster isn't in the manual. <Link to="/books/monsters">Back to the contents</Link></p>
            ) : (
                <div className={styles.front}>
                    <p className={styles.kicker}>Reference</p>
                    <h2 className={styles.frontTitle}>Monster Manual</h2>
                    <p className={styles.frontText}>
                        All {monsters.length} monsters of Eldrathar, A to Z. Pick one from the contents to read its stat block:
                        Armor Class, Hit Points, Speed, its stats, traits, actions and its description.
                    </p>
                    <p className={styles.hint}>Search by name, or narrow the list by rank and faction.</p>
                </div>
            )}
        </BookLayout>
    );
}