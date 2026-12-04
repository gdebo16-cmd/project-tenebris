// One monster in the Monster Manual, laid out like a classic monster manual stat block:
//   name · size, type, faction · rank and threat
//   the full uncropped painting (assets/images/monsters/full/{slug}.webp), falling back to the portrait (art_url)
//   Armor Class, Hit Points, Speed
//   the eight stats with their modifiers
//   saves, skills, damage resistances / immunities / weaknesses, condition immunities, senses, languages
//   Traits · Actions · Reactions · Legendary Actions
//   the description
// Only what the content pack (content.json, "monsters") has for this monster is shown; nothing is worked out or added.
// The pack's art_url stays the cropped portrait, so the board, sheets and the tale-page browser are unchanged.
import { useState, type ReactNode } from 'react';
import { modOf, signed, capitalize } from '@tenebris/rules/math';
import { STATS, SKILLS, statName } from '@tenebris/rules/stats';
import { MONSTER_FACTIONS, rankLabel, type PackAttack, type PackAbility } from '@tenebris/rules/monster';
import { Inline } from './Inline.tsx';
import styles from '../../styles/features/books/StatBlock.module.css';

// A monster as the content pack holds it (PackMonster plus the faction; sizes come from the pack's "sizes" list)
export type BookMonster = {
    id: number; name: string; description?: string | null; art_url?: string | null; size_id?: number | null;
    type?: string | null; faction?: string | null; rank?: string | null; threat_level?: number | null;
    str?: number; dex?: number; con?: number; int?: number; wis?: number; cha?: number; spd?: number; luc?: number;
    save_proficiencies?: string[] | null; skill_bonuses?: Record<string, number> | null;
    max_hp: number; armor?: number | null;
    speed?: Record<string, number> | null; senses?: Record<string, number> | null; languages?: string[] | null;
    resistances?: string[] | null; immunities?: string[] | null; weaknesses?: string[] | null; condition_immunities?: string[] | null;
    attacks?: PackAttack[] | null; features?: PackAbility[] | null; reactions?: PackAbility[] | null; legendary_actions?: PackAbility[] | null;
};
export type SizeRow = { id: number; name: string };

const list = (xs: string[] | null | undefined) => (xs ?? []).filter(Boolean);
const moves = (speed: Record<string, number> | null | undefined) =>
    Object.entries(speed ?? {}).filter(([, ft]) => Number(ft) > 0).map(([kind, ft]) => (kind === 'walk' ? `${ft} ft` : `${kind} ${ft} ft`));
const senses = (s: Record<string, number> | null | undefined) =>
    Object.entries(s ?? {}).filter(([, ft]) => Number(ft) > 0).map(([kind, ft]) => `${kind.replace(/_/g, ' ')} ${ft} ft`);

export const factionLabel = (key: string | null | undefined): string => {
    const f = MONSTER_FACTIONS.find((x) => x.key === key);
    return f ? (f.kind === 'Factions' ? f.label : `${f.kind} · ${f.label}`) : '';
};

// art_url is /images/monsters/{slug}.png (the portrait). The full painting lives next to it at
// /images/monsters/full/{slug}.webp. If that file isn't there, the <img> falls back to the portrait.
function fullArtUrl(art_url: string | null | undefined): string | null {
    const match = art_url?.match(/^\/images\/monsters\/([^/]+)\.(?:png|jpe?g|webp)$/i);
    return match ? `/images/monsters/full/${match[1]}.webp` : null;
}

function Art({ name, art_url }: { name: string; art_url: string }) {
    const portrait = art_url;
    const full = fullArtUrl(art_url);
    const [src, setSrc] = useState(full ?? portrait);
    return (
        <div className={styles.artWrap}>
            <img
                className={styles.art}
                src={src}
                alt={name}
                loading="lazy"
                onError={() => { if (src !== portrait) setSrc(portrait); }}
            />
        </div>
    );
}

// "Hungry Grasp. Melee attack: Might +1 to hit, reach 5 ft. Hit: 1d6 + 1 (Might) bludgeoning plus 1d4 necrotic."
function Attack({ a }: { a: PackAttack }) {
    // The pack gives the attack's dice and the stat it uses, not one fixed to-hit number (that depends on the fight),
    // so the block says which stat and adds the attack's own bonus when it has one.
    const stat = a.stat ? statName(a.stat) : '';
    const bonus = a.to_hit_bonus ? ` ${signed(a.to_hit_bonus)}` : '';
    const reachOrRange = a.range ? `range ${a.range}` : a.reach ? `reach ${a.reach} ft` : '';
    const damage = [a.damage_dice, a.damage_type].filter(Boolean).join(' ');
    const extra = a.extra_dice ? ` plus ${[a.extra_dice, a.extra_type].filter(Boolean).join(' ')}` : '';
    return (
        <p className={styles.ability}>
            <em className={styles.abilityName}>{a.name}.</em>{' '}
            {stat && <><em>Attack:</em> {stat}{bonus}.</>}{reachOrRange && <> <em>{a.range ? 'Range' : 'Reach'}:</em> {reachOrRange.replace(/^(range|reach) /, '')}.</>}
            {damage && <> <em>Hit:</em> {damage}{stat && ` + ${stat}`}{extra}.</>}
        </p>
    );
}

function Ability({ a }: { a: PackAbility }) {
    const tags = [a.uses ? `${a.uses} use${a.uses === 1 ? '' : 's'}` : '', a.recharge ? `recharge ${a.recharge}` : ''].filter(Boolean).join(', ');
    return (
        <p className={styles.ability}>
            <em className={styles.abilityName}>{a.name}{tags && ` (${tags})`}.</em> <Inline text={a.description} />
        </p>
    );
}

function Line({ label, children }: { label: string; children: ReactNode }) {
    return <p className={styles.line}><strong>{label}</strong> {children}</p>;
}

export default function StatBlock({ m, sizes }: { m: BookMonster; sizes: SizeRow[] }) {
    const size = sizes.find((s) => s.id === m.size_id)?.name;
    const subtitle = [size, m.type ? capitalize(m.type) : '', factionLabel(m.faction)].filter(Boolean).join(', ');
    const features = m.features ?? [];
    const traits = features.filter((f) => !f.action_type || f.action_type === 'passive');
    const actionFeatures = features.filter((f) => f.action_type === 'action');
    const bonusFeatures = features.filter((f) => f.action_type === 'bonus');
    const reactions = [...features.filter((f) => f.action_type === 'reaction'), ...(m.reactions ?? [])];
    const legendary = [...features.filter((f) => f.action_type === 'legendary'), ...(m.legendary_actions ?? [])];
    const attacks = m.attacks ?? [];
    const saves = list(m.save_proficiencies).map(statName);
    const skills = Object.entries(m.skill_bonuses ?? {}).map(([id, n]) => `${SKILLS.find((s) => s.id === id)?.name ?? capitalize(id)} ${signed(Number(n))}`);
    const speed = moves(m.speed);
    const sense = senses(m.senses);

    return (
        <div className={styles.block}>
            <div className={styles.top}>
                <div className={styles.topText}>
                    <h2 className={styles.name}>{m.name}</h2>
                    {subtitle && <p className={styles.subtitle}>{subtitle}</p>}
                    <p className={styles.rankLine}>
                        {m.rank && <span className={styles.chip}>{rankLabel(m.rank)}</span>}
                        {m.threat_level != null && <span className={styles.chip}>Threat {m.threat_level}</span>}
                    </p>
                </div>
            </div>
            {m.art_url && <Art name={m.name} art_url={m.art_url} />}

            <hr className={styles.rule} />
            {m.armor != null && <Line label="Armor Class">{m.armor}</Line>}
            <Line label="Hit Points">{m.max_hp}</Line>
            {speed.length > 0 && <Line label="Speed">{speed.join(', ')}</Line>}
            <hr className={styles.rule} />

            <div className={styles.stats}>
                {STATS.map((s) => {
                    const score = (m as unknown as Record<string, number | undefined>)[s.key];
                    if (score == null) return null;
                    return (
                        <div key={s.key} className={styles.stat}>
                            <span className={styles.statName}>{s.label}</span>
                            <span className={styles.statScore}>{score} <span className={styles.statMod}>({signed(modOf(score))})</span></span>
                        </div>
                    );
                })}
            </div>
            <hr className={styles.rule} />

            {saves.length > 0 && <Line label="Saving Throws">{saves.join(', ')}</Line>}
            {skills.length > 0 && <Line label="Skills">{skills.join(', ')}</Line>}
            {list(m.resistances).length > 0 && <Line label="Damage Resistances">{list(m.resistances).join(', ')}</Line>}
            {list(m.immunities).length > 0 && <Line label="Damage Immunities">{list(m.immunities).join(', ')}</Line>}
            {list(m.weaknesses).length > 0 && <Line label="Damage Weaknesses">{list(m.weaknesses).join(', ')}</Line>}
            {list(m.condition_immunities).length > 0 && <Line label="Condition Immunities">{list(m.condition_immunities).join(', ')}</Line>}
            {sense.length > 0 && <Line label="Senses">{sense.join(', ')}</Line>}
            {list(m.languages).length > 0 && <Line label="Languages">{list(m.languages).join(', ')}</Line>}

            {traits.length > 0 && (
                <section className={styles.section}>
                    <h3 className={styles.sectionTitle}>Traits</h3>
                    {traits.map((a, i) => <Ability key={i} a={a} />)}
                </section>
            )}
            {(attacks.length > 0 || actionFeatures.length > 0 || bonusFeatures.length > 0) && (
                <section className={styles.section}>
                    <h3 className={styles.sectionTitle}>Actions</h3>
                    {attacks.map((a, i) => <Attack key={`a${i}`} a={a} />)}
                    {actionFeatures.map((a, i) => <Ability key={`f${i}`} a={a} />)}
                    {bonusFeatures.map((a, i) => <Ability key={`b${i}`} a={{ ...a, name: `${a.name} (bonus action)` }} />)}
                </section>
            )}
            {reactions.length > 0 && (
                <section className={styles.section}>
                    <h3 className={styles.sectionTitle}>Reactions</h3>
                    {reactions.map((a, i) => <Ability key={i} a={a} />)}
                </section>
            )}
            {legendary.length > 0 && (
                <section className={styles.section}>
                    <h3 className={styles.sectionTitle}>Legendary Actions</h3>
                    {legendary.map((a, i) => <Ability key={i} a={a} />)}
                </section>
            )}

            {m.description && (
                <section className={styles.lore}>
                    <h3 className={styles.sectionTitle}>Description</h3>
                    <p className={styles.loreText}><Inline text={m.description} /></p>
                </section>
            )}
        </div>
    );
}
