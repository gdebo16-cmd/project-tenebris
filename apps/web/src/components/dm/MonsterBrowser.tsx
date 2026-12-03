// Finding monsters to add to a tale: a search box, the ranks as chips and a faction list, then the matches as cards
// (picture, name, rank and threat) with an Add button each, so several can be added one after another.
// The finding and grouping live in the rules (findInCatalog, groupCatalog in @tenebris/rules/monster), so every
// monster picker lists them the same way: by faction, weakest first.
import { useState } from 'react';
import { MONSTER_FACTIONS, MONSTER_RANKS, findInCatalog, groupCatalog, rankLabel, type CatalogMonster } from '@tenebris/rules/monster';
import styles from '../../styles/components/dm/MonsterBrowser.module.css';

type Props = {
    monsters: CatalogMonster[] | undefined;    // the catalog (still loading = undefined)
    onAdd: (monster: CatalogMonster) => Promise<void>;
};

export function MonsterBrowser({ monsters, onAdd }: Props) {
    const [search, setSearch] = useState('');
    const [rank, setRank] = useState('');
    const [faction, setFaction] = useState('');
    const [adding, setAdding] = useState<number | null>(null);    // the one being added right now
    const [added, setAdded] = useState<number | null>(null);      // the last one added: its button says so for a moment

    if (!monsters) return <p className={styles.note}>Loading monsters…</p>;
    const groups = groupCatalog(findInCatalog(monsters, { search, faction }), rank);
    const shown = groups.reduce((n, g) => n + g.monsters.length, 0);

    async function add(m: CatalogMonster) {
        setAdding(m.id);
        try {
            await onAdd(m);
            setAdded(m.id);
            setTimeout(() => setAdded((now) => (now === m.id ? null : now)), 1500);
        } finally {
            setAdding(null);
        }
    }

    return (
        <div className={styles.browser}>
            <div className={styles.controls}>
                <input type="search" className={styles.search} placeholder="Search monsters…" aria-label="Search monsters"
                    value={search} onChange={(e) => setSearch(e.target.value)} />
                <select className={styles.faction} aria-label="Faction" value={faction} onChange={(e) => setFaction(e.target.value)}>
                    <option value="">Every faction</option>
                    {MONSTER_FACTIONS.map((f) => <option key={f.key} value={f.key}>{f.kind === 'Factions' ? f.label : `${f.kind} · ${f.label}`}</option>)}
                </select>
            </div>
            <div className={styles.ranks} role="group" aria-label="Rank">
                <button type="button" className={styles.rank} aria-pressed={rank === ''} onClick={() => setRank('')}>Every rank</button>
                {MONSTER_RANKS.map((r) => (
                    <button key={r.key} type="button" className={styles.rank} aria-pressed={rank === r.key} title={r.job}
                        onClick={() => setRank(rank === r.key ? '' : r.key)}>{r.label}</button>
                ))}
            </div>
            <p className={styles.note} aria-live="polite">{shown} of {monsters.length} monsters</p>

            <div className={styles.results}>
                {shown === 0 && <p className={styles.note}>No monster matches. Try fewer words or every rank.</p>}
                {groups.map((g) => (
                    <section key={g.label} aria-label={g.label}>
                        <h3 className={styles.group}>{g.label}</h3>
                        <ul className={styles.cards}>
                            {g.monsters.map((m) => (
                                <li key={m.id} className={styles.card}>
                                    {m.art_url
                                        ? <img className={styles.picture} src={m.art_url} alt="" loading="lazy" />
                                        : <span className={styles.picture} aria-hidden="true">{m.name[0]}</span>}
                                    <span className={styles.text}>
                                        <span className={styles.name}>{m.name}</span>
                                        <span className={styles.meta}>{rankLabel(m.rank)} · threat {m.threat ?? '?'}</span>
                                    </span>
                                    <button type="button" className={styles.add} aria-label={`Add ${m.name}`}
                                        disabled={adding === m.id} onClick={() => void add(m)}>
                                        {added === m.id ? 'Added' : adding === m.id ? '…' : 'Add'}
                                    </button>
                                </li>
                            ))}
                        </ul>
                    </section>
                ))}
            </div>
        </div>
    );
}
