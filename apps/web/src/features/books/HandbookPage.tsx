// The Players Handbook (/books/handbook, /books/handbook/:chapter, /books/handbook/:chapter/:entry).
// Its chapters are put together from what the game already has:
//   Species, Roles & Callings, Equipment   the content pack (/api/content)
//   Spells                                the spell pack (/api/content/spells)
//   Abilities & Stats, Skills             STATS and SKILLS in @tenebris/rules/stats, proficiency_levels in the pack
//   Conditions & Exhaustion               the afflictions table in @tenebris/rules (conditionEntries, exhaustionEntries)
//   Combat & Actions, Rests               what the rules code does (turns.ts, combat.ts, opportunity.ts, hiding.ts,
//                                         sheetState.ts), said in plain words
//   Glossary                              no source yet: "Coming soon"
// Nothing here is a new rule.
import { Link, useParams } from 'react-router';
import { useQuery } from '@tanstack/react-query';
import { STATS, SKILLS, statName } from '@tenebris/rules/stats';
import { modOf, signed } from '@tenebris/rules/math';
import { conditionEntries, exhaustionEntries, type TocEntry } from '../../../../../packages/rules/src/books.ts';
import { api } from '../../api.ts';
import useContent from '../../hooks/useContent';
import Loader from '../../components/ui/Loader.jsx';
import BookLayout from './BookLayout.tsx';
import { Inline } from './Inline.tsx';
import styles from '../../styles/features/books/Handbook.module.css';

// ---- shapes of the content we read ----
type Trait = { name: string; description?: string | null };
type Species = { id: number; key: string; name: string; parent_id?: number | null; description?: string | null; size?: string; speed?: number; image?: string | null; creature_type?: string; resistances?: string; traits?: Trait[] };
type Feature = { level?: number; name: string; description?: string | null };
type Calling = { id: number; key: string; name: string; description?: string | null; features?: Feature[] };
type Role = { id: number; key: string; name: string; hit_die?: string; primary_stat?: string; description?: string | null; armor_prof?: string | null; weapon_prof?: string | null; tool_prof?: string | null; skill_count?: number; skill_options?: string[]; saving_throws?: string[]; spellcasting?: string | null; img_url?: string | null; levels?: { level: number; proficiency: number; features: Feature[] }[]; callings?: Calling[] };
type Armor = { id: number; name: string; armor_type: string; ac_bonus: number; con_cap?: number | null; stealth_disadvantage?: boolean; rarity?: string; level?: number; description?: string | null; resist?: string[]; effect?: string | null };
type Weapon = { id: number; name: string; category: string; damage_dice: string; damage_type: string; properties?: string[]; range_normal?: number | null; range_long?: number | null; versatile_dice?: string | null; description?: string | null; rarity?: string; level?: number; is_unique?: boolean };
type Item = { id: number; name: string; item_category: string; rarity?: string; level?: number; description?: string | null; weight_lb?: string | null };
type WeaponCategory = { id: number; name: string; definition: string };
type Pack = { species?: Species[]; roles?: Role[]; armor?: Armor[]; weapons?: Weapon[]; items?: Item[]; weapon_category?: WeaponCategory[]; proficiency_levels?: { level: number; bonus: number }[] };
type Spell = { id: number; name: string; base_level: number; base_description?: string | null; casting_time?: number | null; range?: number | string | null; duration?: string | null; action_type?: string | null; base_damage_dice?: string | null; heal_dice?: string | null; opponent_save_roll?: string | null; attack_type?: string | null; state_id?: number; element_id?: number | null; alignment_id?: number };
type SpellPack = { spells?: Spell[]; spell_state?: { id: number; name: string; description?: string }[]; spell_element?: { id: number; name: string }[]; spell_alignment?: { id: number; Name: string; Type: string; meaning?: string }[] };

const CHAPTERS = [
    { id: 'species', title: 'Species' },
    { id: 'roles', title: 'Roles & Callings' },
    { id: 'stats', title: 'Abilities & Stats' },
    { id: 'skills', title: 'Skills' },
    { id: 'conditions', title: 'Conditions & Exhaustion' },
    { id: 'combat', title: 'Combat & Actions' },
    { id: 'rests', title: 'Rests' },
    { id: 'spells', title: 'Spellcasting & Spells' },
    { id: 'equipment', title: 'Equipment' },
    { id: 'glossary', title: 'Glossary' },
];

const EQUIPMENT = [
    { id: 'armor', title: 'Armor' },
    { id: 'weapons', title: 'Weapons' },
    { id: 'items', title: 'Items' },
];

// Score ranges that share a modifier (modifier = half the score, rounded down, minus 5), and one score in each
const MODIFIER_SCORES: [string, number][] = [['1', 1], ['2–3', 2], ['4–5', 4], ['6–7', 6], ['8–9', 8], ['10–11', 10], ['12–13', 12], ['14–15', 14], ['16–17', 16], ['18–19', 18], ['20–21', 20]];

const spellLevel = (n: number) => (n === 0 ? 'Cantrips' : `Level ${n}`);
const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

// ---- small pieces ----
function Facts({ rows }: { rows: [string, string | number | null | undefined][] }) {
    const shown = rows.filter(([, v]) => v !== null && v !== undefined && v !== '');
    if (shown.length === 0) return null;
    return (
        <dl className={styles.facts}>
            {shown.map(([k, v]) => <div key={k} className={styles.fact}><dt>{k}</dt><dd>{v}</dd></div>)}
        </dl>
    );
}

function FeatureList({ features, showLevel = false }: { features: Feature[]; showLevel?: boolean }) {
    if (features.length === 0) return null;
    return (
        <ul className={styles.features}>
            {features.map((f, i) => (
                <li key={i} className={styles.feature}>
                    <p className={styles.featureName}>{showLevel && f.level != null && <span className={styles.level}>Level {f.level}</span>} {f.name}</p>
                    {f.description && <p className={styles.featureText}><Inline text={f.description} /></p>}
                </li>
            ))}
        </ul>
    );
}

function ComingSoon({ what }: { what: string }) {
    return <p className={styles.coming}>Coming soon. {what}</p>;
}

function ChapterHead({ kicker, title, deck }: { kicker: string; title: string; deck?: string }) {
    return (
        <header className={styles.chapterHead}>
            <p className={styles.kicker}>{kicker}</p>
            <h2 className={styles.chapterTitle}>{title}</h2>
            {deck && <p className={styles.deck}>{deck}</p>}
        </header>
    );
}

// ---- the page ----
export default function HandbookPage() {
    const { chapter, entry } = useParams();
    const { content } = useContent() as unknown as { content: Pack | null };
    const spells = useQuery({ queryKey: ['content', 'spells'], queryFn: () => api<SpellPack>('/api/content/spells', { cache: 'no-cache' }), staleTime: Infinity });

    if (!content) return <Loader text="Opening the Players Handbook…" />;
    const species = content.species ?? [];
    const roles = content.roles ?? [];
    const spellList = spells.data?.spells ?? [];

    // the contents: chapters, with their entries under them
    const toc: TocEntry[] = [];
    for (const ch of CHAPTERS) {
        if (ch.id === 'species') {
            for (const s of species) toc.push({ id: `species/${s.key}`, title: s.name, group: 'Species', text: `${s.description ?? ''} ${(s.traits ?? []).map((t) => t.name).join(' ')}` });
        } else if (ch.id === 'roles') {
            for (const r of roles) toc.push({ id: `roles/${r.key}`, title: r.name, group: 'Roles & Callings', text: `${r.description ?? ''} ${(r.callings ?? []).map((k) => k.name).join(' ')}` });
        } else if (ch.id === 'spells') {
            toc.push({ id: 'spells', title: 'How spellcasting works', group: 'Spellcasting & Spells' });
            for (const s of [...spellList].sort((a, b) => a.base_level - b.base_level || a.name.localeCompare(b.name))) {
                toc.push({ id: `spells/${s.id}`, title: s.name, group: `Spells · ${spellLevel(s.base_level)}`, text: s.base_description ?? '' });
            }
        } else if (ch.id === 'equipment') {
            for (const e of EQUIPMENT) toc.push({ id: `equipment/${e.id}`, title: e.title, group: 'Equipment' });
        } else {
            toc.push({ id: ch.id, title: ch.title, group: 'Playing the Game' });
        }
    }
    const selectedId = chapter ? (entry ? `${chapter}/${entry}` : chapter) : null;

    let body;
    if (!chapter) body = <Front species={species.length} roles={roles.length} />;
    else if (chapter === 'species') body = entry ? <SpeciesEntry species={species} keyName={entry} /> : <SpeciesIndex species={species} />;
    else if (chapter === 'roles') body = entry ? <RoleEntry roles={roles} keyName={entry} /> : <RoleIndex roles={roles} />;
    else if (chapter === 'stats') body = <StatsChapter prof={content.proficiency_levels ?? []} />;
    else if (chapter === 'skills') body = <SkillsChapter />;
    else if (chapter === 'conditions') body = <ConditionsChapter />;
    else if (chapter === 'combat') body = <CombatChapter />;
    else if (chapter === 'rests') body = <RestsChapter />;
    else if (chapter === 'spells') body = spells.isPending ? <Loader text="Loading spells…" /> : entry ? <SpellEntry pack={spells.data ?? {}} id={entry} /> : <SpellsChapter pack={spells.data ?? {}} />;
    else if (chapter === 'equipment') body = <EquipmentChapter pack={content} which={entry} />;
    else if (chapter === 'glossary') body = <><ChapterHead kicker="Reference" title="Glossary" /><ComingSoon what="The glossary hasn't been written into the game's content yet." /></>;
    else body = <p className={styles.note}>That chapter isn't in the handbook. <Link to="/books/handbook">Back to the contents</Link></p>;

    return (
        <BookLayout title="Players Handbook" basePath="/books/handbook" toc={toc} entryPath={(id) => `/books/handbook/${id}`}
            selectedId={selectedId} searchPlaceholder="Search the handbook…">
            {body}
        </BookLayout>
    );
}

function Front({ species, roles }: { species: number; roles: number }) {
    return (
        <div className={styles.front}>
            <p className={styles.kicker}>Reference</p>
            <h2 className={styles.frontTitle}>Players Handbook</h2>
            <p className={styles.frontText}>
                The rules of Tales of Eldrathar: the {species} species and {roles} roles you can play, the eight stats and
                fifteen skills, conditions and exhaustion, combat, rests, spells and equipment. Pick a chapter from the contents.
            </p>
        </div>
    );
}

// ---- Species ----
function SpeciesIndex({ species }: { species: Species[] }) {
    return (
        <>
            <ChapterHead kicker="Chapter" title="Species" deck="The peoples of Eldrathar. Pick one to read its traits." />
            <ul className={styles.cards}>
                {species.map((s) => (
                    <li key={s.id}>
                        <Link to={`/books/handbook/species/${s.key}`} className={styles.card}>
                            {s.image && <img className={styles.cardPic} src={s.image} alt="" loading="lazy" />}
                            <span>{s.name}</span>
                        </Link>
                    </li>
                ))}
            </ul>
        </>
    );
}

function SpeciesEntry({ species, keyName }: { species: Species[]; keyName: string }) {
    const s = species.find((x) => x.key === keyName);
    if (!s) return <p className={styles.note}>That species isn't in the handbook.</p>;
    const parent = s.parent_id ? species.find((x) => x.id === s.parent_id) : null;
    const subs = species.filter((x) => x.parent_id === s.id);
    return (
        <>
            <div className={styles.entryHead}>
                <div>
                    <p className={styles.kicker}>Species{parent && <> · a kind of <Link to={`/books/handbook/species/${parent.key}`}>{parent.name}</Link></>}</p>
                    <h2 className={styles.chapterTitle}>{s.name}</h2>
                </div>
                {s.image && <img className={styles.entryPic} src={s.image} alt="" />}
            </div>
            {s.description && <p className={styles.lead}><Inline text={s.description} /></p>}
            <Facts rows={[['Size', s.size], ['Speed', s.speed ? `${s.speed} ft` : null], ['Creature type', s.creature_type], ['Resistances', s.resistances && s.resistances !== 'none' ? s.resistances : null]]} />
            {(s.traits ?? []).length > 0 && <><h3 className={styles.h3}>Traits</h3><FeatureList features={s.traits ?? []} /></>}
            {subs.length > 0 && (
                <>
                    <h3 className={styles.h3}>Kinds of {s.name}</h3>
                    <p className={styles.links}>{subs.map((x) => <Link key={x.id} to={`/books/handbook/species/${x.key}`} className={styles.pill}>{x.name}</Link>)}</p>
                </>
            )}
        </>
    );
}

// ---- Roles & Callings ----
function RoleIndex({ roles }: { roles: Role[] }) {
    return (
        <>
            <ChapterHead kicker="Chapter" title="Roles & Callings" deck="A hero's path is a role; at level 3 you choose a calling." />
            <ul className={styles.cards}>
                {roles.map((r) => (
                    <li key={r.id}>
                        <Link to={`/books/handbook/roles/${r.key}`} className={styles.card}>
                            {r.img_url && <img className={styles.cardPic} src={r.img_url} alt="" loading="lazy" />}
                            <span>{r.name}</span>
                        </Link>
                    </li>
                ))}
            </ul>
        </>
    );
}

// Level rows that only say "Choose Subclass" / "Subclass Feature", or have nothing, add nothing to read
const realFeatures = (fs: Feature[]) => fs.filter((f) => f.description || !/^(choose subclass|subclass feature)$/i.test(f.name));

function RoleEntry({ roles, keyName }: { roles: Role[]; keyName: string }) {
    const r = roles.find((x) => x.key === keyName);
    if (!r) return <p className={styles.note}>That role isn't in the handbook.</p>;
    const levels = (r.levels ?? []).map((l) => ({ level: l.level, features: realFeatures(l.features ?? []) })).filter((l) => l.features.length > 0);
    return (
        <>
            <div className={styles.entryHead}>
                <div>
                    <p className={styles.kicker}>Role</p>
                    <h2 className={styles.chapterTitle}>{r.name}</h2>
                </div>
                {r.img_url && <img className={`${styles.entryPic} ${styles.entryPicSquare}`} src={r.img_url} alt="" />}
            </div>
            {r.description && <p className={styles.lead}><Inline text={r.description} /></p>}
            <Facts rows={[
                ['Hit die', r.hit_die],
                ['Primary stat', r.primary_stat],
                ['Saving throws', (r.saving_throws ?? []).map(statName).join(', ')],
                ['Armor', r.armor_prof],
                ['Weapons', r.weapon_prof],
                ['Tools', r.tool_prof],
                ['Skills', r.skill_count != null ? `Choose ${r.skill_count}${(r.skill_options ?? []).length ? ` from: ${(r.skill_options ?? []).join(', ')}` : ''}` : null],
                ['Spellcasting', r.spellcasting],
            ]} />
            {levels.length > 0 && (
                <>
                    <h3 className={styles.h3}>Features by level</h3>
                    <div className={styles.tableWrap}>
                        <table className={styles.table}>
                            <thead><tr><th>Level</th><th>Features</th></tr></thead>
                            <tbody>
                                {levels.map((l) => (
                                    <tr key={l.level}>
                                        <td className={styles.num}>{l.level}</td>
                                        <td>
                                            {l.features.map((f, i) => (
                                                <p key={i} className={styles.featureText}><strong>{f.name}.</strong> <Inline text={f.description} /></p>
                                            ))}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </>
            )}
            {(r.callings ?? []).length > 0 && (
                <>
                    <h3 className={styles.h3}>Callings</h3>
                    {(r.callings ?? []).map((k) => (
                        <section key={k.id} className={styles.calling} id={slug(k.name)}>
                            <h4 className={styles.h4}>{k.name}</h4>
                            {k.description && <p className={styles.featureText}><Inline text={k.description} /></p>}
                            <FeatureList features={k.features ?? []} showLevel />
                        </section>
                    ))}
                </>
            )}
        </>
    );
}

// ---- Abilities & Stats ----
function StatsChapter({ prof }: { prof: { level: number; bonus: number }[] }) {
    // one row per bonus, with the levels it covers
    const bands: { bonus: number; from: number; to: number }[] = [];
    for (const p of prof) {
        const last = bands[bands.length - 1];
        if (last && last.bonus === p.bonus) last.to = p.level;
        else bands.push({ bonus: p.bonus, from: p.level, to: p.level });
    }
    return (
        <>
            <ChapterHead kicker="Playing the Game" title="Abilities & Stats" deck="Every creature has eight stats. A stat's modifier is half the score, rounded down, minus 5." />
            <div className={styles.tableWrap}>
                <table className={styles.table}>
                    <thead><tr><th>Stat</th><th>Short</th></tr></thead>
                    <tbody>{STATS.map((s) => <tr key={s.key}><td>{s.label}</td><td>{s.key.toUpperCase()}</td></tr>)}</tbody>
                </table>
            </div>
            <h3 className={styles.h3}>Modifiers</h3>
            <div className={styles.tableWrap}>
                <table className={styles.table}>
                    <thead><tr><th>Score</th>{MODIFIER_SCORES.map(([label, n]) => <th key={label}>{label}</th>)}</tr></thead>
                    <tbody><tr><td>Modifier</td>{MODIFIER_SCORES.map(([label, n]) => <td key={label}>{signed(modOf(n))}</td>)}</tr></tbody>
                </table>
            </div>
            {bands.length > 0 && (
                <>
                    <h3 className={styles.h3}>Proficiency bonus by level</h3>
                    <div className={styles.tableWrap}>
                        <table className={styles.table}>
                            <thead><tr><th>Level</th><th>Proficiency bonus</th></tr></thead>
                            <tbody>{bands.map((b) => <tr key={b.bonus}><td>{b.from === b.to ? b.from : `${b.from}–${b.to}`}</td><td>{signed(b.bonus)}</td></tr>)}</tbody>
                        </table>
                    </div>
                </>
            )}
        </>
    );
}

// ---- Skills ----
function SkillsChapter() {
    return (
        <>
            <ChapterHead kicker="Playing the Game" title="Skills" deck="Each skill adds the modifiers of two stats, plus your proficiency bonus when you are trained in it." />
            <div className={styles.tableWrap}>
                <table className={styles.table}>
                    <thead><tr><th>Skill</th><th>Stats</th></tr></thead>
                    <tbody>{SKILLS.map((s) => <tr key={s.id}><td>{s.name}</td><td>{s.stats.map(statName).join(' + ')}</td></tr>)}</tbody>
                </table>
            </div>
        </>
    );
}

// ---- Conditions & Exhaustion ----
function ConditionsChapter() {
    const conditions = conditionEntries();
    const exhaustion = exhaustionEntries();
    return (
        <>
            <ChapterHead kicker="Playing the Game" title="Conditions & Exhaustion" deck="What each condition does to a creature's rolls, movement and actions, as the game applies it." />
            <div className={styles.conds}>
                {conditions.map((c) => (
                    <section key={c.key} className={styles.cond}>
                        <h3 className={styles.h3}>{c.name}</h3>
                        {c.lines.length > 0 ? <ul className={styles.lines}>{c.lines.map((l) => <li key={l}>{l}</li>)}</ul> : <p className={styles.note}>No roll effects.</p>}
                    </section>
                ))}
            </div>
            <h3 className={styles.h3}>Exhaustion (levels 1–8)</h3>
            <p className={styles.featureText}>Each level keeps everything from the levels below it.</p>
            <div className={styles.tableWrap}>
                <table className={styles.table}>
                    <thead><tr><th>Level</th><th>Effect</th></tr></thead>
                    <tbody>{exhaustion.map((e) => <tr key={e.level}><td className={styles.num}>{e.level}</td><td>{e.lines.join(' ') || '—'}</td></tr>)}</tbody>
                </table>
            </div>
        </>
    );
}

// ---- Combat & Actions ----
// Said in plain words from the rules code: turns.ts (turn economy), combat.ts (attacks and saves),
// opportunity.ts (opportunity attacks), hiding.ts (Hide and Search).
function CombatChapter() {
    return (
        <>
            <ChapterHead kicker="Playing the Game" title="Combat & Actions" />
            <h3 className={styles.h3}>Your turn</h3>
            <ul className={styles.lines}>
                <li>On your turn you have your movement (up to your speed), one action and one bonus action. You also have one reaction per round, which comes back at the start of your turn.</li>
                <li>Dash uses your action and adds another full speed of movement this turn.</li>
                <li>You move your token only on its own turn, or freely when no fight is running. The DM can always move anything.</li>
            </ul>
            <h3 className={styles.h3}>Attacks</h3>
            <ul className={styles.lines}>
                <li>An attack rolls d20 + your to-hit against the target's Armor Class. A natural 20 always hits and doubles the damage dice; a natural 1 always misses.</li>
            </ul>
            <h3 className={styles.h3}>Saving throws</h3>
            <ul className={styles.lines}>
                <li>The target rolls d20 + its save bonus against the caster's save DC. On a success it takes no damage (not half).</li>
            </ul>
            <h3 className={styles.h3}>Opportunity attacks</h3>
            <ul className={styles.lines}>
                <li>A creature that moves out of a foe's reach by its own move gives that foe one melee attack, paid for with the foe's reaction. Being pushed or pulled doesn't count.</li>
            </ul>
            <h3 className={styles.h3}>Hide and Search</h3>
            <ul className={styles.lines}>
                <li>Hide uses your action, and only works where no foe can see you. You roll d20 + Stealth, and must reach every foe's bar: its Awareness + its proficiency bonus.</li>
                <li>Search uses your action: d20 + Awareness. Every hidden foe you could see whose Stealth total you reach is found.</li>
                <li>Hiding ends when you attack or cast a spell, or are found. Your first attack from hiding has advantage.</li>
            </ul>
        </>
    );
}

// ---- Rests ----
// From takeRest in @tenebris/rules/sheetState.
function RestsChapter() {
    return (
        <>
            <ChapterHead kicker="Playing the Game" title="Rests" />
            <h3 className={styles.h3}>Long rest</h3>
            <ul className={styles.lines}>
                <li>A long rest restores everything: HP, spent spell slots, conditions, exhaustion and uses per rest. Temporary HP is gone after a long rest.</li>
            </ul>
            <h3 className={styles.h3}>Short rest</h3>
            <ul className={styles.lines}>
                <li>A short rest rolls 1d41 + 19 (20–60%) for how much comes back: that share of your missing HP, of your spent spell slots and of your exhaustion.</li>
                <li>Each condition you have rolls a percent and stays only if it beats that recovery.</li>
                <li>Feature uses come back if they recover on a short rest. Rune and Body Magic uses wait for a long rest.</li>
                <li>Bond Magic (the Wraith): every spell slot comes back on a short rest too.</li>
            </ul>
        </>
    );
}

// ---- Spellcasting & Spells ----
function SpellsChapter({ pack }: { pack: SpellPack }) {
    const spells = pack.spells ?? [];
    const levels = [...new Set(spells.map((s) => s.base_level))].sort((a, b) => a - b);
    return (
        <>
            <ChapterHead kicker="Chapter" title="Spellcasting & Spells" deck={`${spells.length} spells. Each spell is a magic state (what it does), an element (what it's made of) and an alignment (what it's for).`} />
            {(pack.spell_state ?? []).length > 0 && (
                <>
                    <h3 className={styles.h3}>States</h3>
                    <ul className={styles.lines}>{(pack.spell_state ?? []).filter((s) => !(s as { retired?: boolean }).retired).map((s) => <li key={s.id}><strong>{s.name}.</strong> {s.description}</li>)}</ul>
                </>
            )}
            {(pack.spell_alignment ?? []).length > 0 && (
                <>
                    <h3 className={styles.h3}>Alignments</h3>
                    <ul className={styles.lines}>{(pack.spell_alignment ?? []).map((a) => <li key={a.id}><strong>{a.Name}</strong> ({a.Type}){a.meaning ? `. ${a.meaning}` : ''}</li>)}</ul>
                </>
            )}
            {levels.map((lvl) => (
                <section key={lvl}>
                    <h3 className={styles.h3}>{spellLevel(lvl)}</h3>
                    <p className={styles.links}>
                        {spells.filter((s) => s.base_level === lvl).sort((a, b) => a.name.localeCompare(b.name)).map((s) => (
                            <Link key={s.id} to={`/books/handbook/spells/${s.id}`} className={styles.pill}>{s.name}</Link>
                        ))}
                    </p>
                </section>
            ))}
        </>
    );
}

function SpellEntry({ pack, id }: { pack: SpellPack; id: string }) {
    const s = (pack.spells ?? []).find((x) => String(x.id) === id);
    if (!s) return <p className={styles.note}>That spell isn't in the handbook.</p>;
    const state = (pack.spell_state ?? []).find((x) => x.id === s.state_id)?.name;
    const element = (pack.spell_element ?? []).find((x) => x.id === s.element_id)?.name;
    const alignment = (pack.spell_alignment ?? []).find((x) => x.id === s.alignment_id);
    const range = s.range != null && s.range !== '' ? (Number(s.range) ? `${String(s.range)} ft` : String(s.range)) : null;
    const duration = s.duration == null ? null : Number(s.duration) === 0 ? 'Instant' : `${String(s.duration).replace(/\.0$/, '')} turns`;
    const timing = s.action_type === 'bonus' ? 'Bonus action' : s.action_type === 'reaction' ? 'Reaction' : s.action_type === 'action' ? 'Action' : null;
    return (
        <>
            <p className={styles.kicker}><Link to="/books/handbook/spells">Spellcasting & Spells</Link> · {spellLevel(s.base_level)}</p>
            <h2 className={styles.chapterTitle}>{s.name}</h2>
            <Facts rows={[
                ['Level', s.base_level === 0 ? 'Cantrip' : s.base_level],
                ['Casting', timing],
                ['Cast time', s.casting_time ? `${s.casting_time} turn(s)` : null],
                ['Range', range],
                ['Duration', duration],
                ['Damage', s.base_damage_dice],
                ['Heals', s.heal_dice],
                ['Save', s.opponent_save_roll ? statName(s.opponent_save_roll) : null],
                ['State', state],
                ['Element', element],
                ['Alignment', alignment ? `${alignment.Name} (${alignment.Type})` : null],
            ]} />
            {s.base_description && <p className={styles.lead}><Inline text={s.base_description} /></p>}
        </>
    );
}

// ---- Equipment ----
function EquipmentChapter({ pack, which }: { pack: Pack; which?: string }) {
    if (!which) {
        return (
            <>
                <ChapterHead kicker="Chapter" title="Equipment" />
                <p className={styles.links}>{EQUIPMENT.map((e) => <Link key={e.id} to={`/books/handbook/equipment/${e.id}`} className={styles.pill}>{e.title}</Link>)}</p>
            </>
        );
    }
    if (which === 'armor') {
        const armor = [...(pack.armor ?? [])].sort((a, b) => (a.level ?? 0) - (b.level ?? 0) || a.name.localeCompare(b.name));
        return (
            <>
                <ChapterHead kicker="Equipment" title="Armor" />
                <div className={styles.tableWrap}>
                    <table className={styles.table}>
                        <thead><tr><th>Armor</th><th>Type</th><th>AC bonus</th><th>Endurance cap</th><th>Stealth</th><th>Rarity</th><th>Level</th></tr></thead>
                        <tbody>
                            {armor.map((a) => (
                                <tr key={a.id}>
                                    <td><strong>{a.name}</strong>{a.description && <p className={styles.cellText}><Inline text={a.description} /></p>}{a.effect && <p className={styles.cellText}>{a.effect}</p>}{(a.resist ?? []).length > 0 && <p className={styles.cellText}>Resistance: {(a.resist ?? []).join(', ')}</p>}</td>
                                    <td>{a.armor_type}</td>
                                    <td className={styles.num}>{signed(a.ac_bonus)}</td>
                                    <td className={styles.num}>{a.con_cap ?? '—'}</td>
                                    <td>{a.stealth_disadvantage ? 'Disadvantage' : '—'}</td>
                                    <td>{a.rarity}</td>
                                    <td className={styles.num}>{a.level}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </>
        );
    }
    if (which === 'weapons') {
        const weapons = [...(pack.weapons ?? [])].sort((a, b) => (a.level ?? 0) - (b.level ?? 0) || a.name.localeCompare(b.name));
        return (
            <>
                <ChapterHead kicker="Equipment" title="Weapons" />
                {(pack.weapon_category ?? []).length > 0 && (
                    <ul className={styles.lines}>{(pack.weapon_category ?? []).map((c) => <li key={c.id}><strong>{c.name}.</strong> {c.definition}</li>)}</ul>
                )}
                <div className={styles.tableWrap}>
                    <table className={styles.table}>
                        <thead><tr><th>Weapon</th><th>Damage</th><th>Properties</th><th>Range</th><th>Rarity</th><th>Level</th></tr></thead>
                        <tbody>
                            {weapons.map((w) => (
                                <tr key={w.id}>
                                    <td><strong>{w.name}</strong>{w.is_unique && <span className={styles.tag}>Unique</span>}{w.description && <p className={styles.cellText}><Inline text={w.description} /></p>}</td>
                                    <td>{w.damage_dice} {w.damage_type}{w.versatile_dice && ` (${w.versatile_dice} two-handed)`}</td>
                                    <td>{(w.properties ?? []).join(', ') || '—'}</td>
                                    <td>{w.range_normal ? `${w.range_normal}${w.range_long ? `/${w.range_long}` : ''} ft` : '—'}</td>
                                    <td>{w.rarity}</td>
                                    <td className={styles.num}>{w.level}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </>
        );
    }
    if (which === 'items') {
        const items = [...(pack.items ?? [])].sort((a, b) => a.item_category.localeCompare(b.item_category) || (a.level ?? 0) - (b.level ?? 0) || a.name.localeCompare(b.name));
        const catName = (c: string) => ({ potion: 'Potions', spell_scroll: 'Spell scrolls', magical_item: 'Magical items', common_item: 'Common items' } as Record<string, string>)[c] ?? c;
        return (
            <>
                <ChapterHead kicker="Equipment" title="Items" />
                <div className={styles.tableWrap}>
                    <table className={styles.table}>
                        <thead><tr><th>Item</th><th>Kind</th><th>Rarity</th><th>Level</th><th>Weight</th></tr></thead>
                        <tbody>
                            {items.map((it) => (
                                <tr key={it.id}>
                                    <td><strong>{it.name}</strong>{it.description && <p className={styles.cellText}><Inline text={it.description} /></p>}</td>
                                    <td>{catName(it.item_category)}</td>
                                    <td>{it.rarity}</td>
                                    <td className={styles.num}>{it.level}</td>
                                    <td className={styles.num}>{it.weight_lb && Number(it.weight_lb) > 0 ? `${it.weight_lb} lb` : '—'}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </>
        );
    }
    return <p className={styles.note}>That equipment list isn't in the handbook.</p>;
}