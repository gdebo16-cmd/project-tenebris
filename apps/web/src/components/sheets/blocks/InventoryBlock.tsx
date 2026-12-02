// The Gear tab's equipment: armor, weapons and magical items, each with Equip / Unequip (owner or DM).
// An equipped weapon also offers its options (dual wield, two hands, Soul Brand for a Reaver, sigil mark for a Wraith)
// and a Tome of Inscription Mage can inscribe runes, as on the old sheet. The server checks every change; after each one the
// sheet reloads, so Armor Class and the Actions tab follow. Buying and selling stay on the inventory page.
import { useState } from 'react';
import { Link } from 'react-router';
import { ITEM_SLOTS, weaponOptions, wielderPowers, type ItemRune, type RuneInfo } from '@tenebris/rules/equipment';
import { EMPTY_GEAR_FILTER, filterGear, type GearFilter as Filter, type GearKind, type GearRow } from '@tenebris/rules/gearFilter';
import type { SheetArmor, SheetItem, SheetWeapon } from '@tenebris/rules/creature';
import { activePotions, wornText, VENOM_DICE, type ItemWorn } from '@tenebris/rules/items';
import styles from '../../../styles/components/sheets/blocks/InventoryBlock.module.css';
import panelCss from '../../../styles/components/sheets/blocks/ActionPanel.module.css';
import { useGear, useRuneInfo } from '../../../features/sheets/queries.ts';
import GearFilter from '../../ui/GearFilter.tsx';
import RuneControl from './RuneControl.tsx';
import DetailsPanel from './DetailsPanel.tsx';
import { ArmorInfo } from './ArmorInfo.tsx';
import { ItemInfo } from './ItemInfo.tsx';
import { WeaponInfo } from './WeaponInfo.tsx';
import type { BlockProps } from '../../../features/sheets/types.ts';

type Props = Pick<BlockProps, 'creature' | 'canEdit' | 'onNote'> & { id: string; onUseItem: (itemId: number) => void };

const runesOf = (item: SheetArmor | SheetWeapon) => (item.runes ?? []) as unknown as ItemRune[];
const armorLabel = (a: SheetArmor) => `${a.armor_type ?? 'armor'}, +${String(a.ac_bonus ?? 0)} AC`;
const weaponLabel = (w: SheetWeapon) => [w.damage_dice, w.weapon_category ?? w.category].filter(Boolean).join(' ');
// A list gets the search and filter once it has this many pieces (a short list is easier to just read)
const FILTER_FROM = 5;

// The rows that match the filter as one list. Best first keeps the types together (Healing, then Camping…);
// A to Z sorts the whole list, since the sheet has no type headings to sort under
function filtered<R extends GearRow>(kind: GearKind, rows: readonly R[], filter: Filter): R[] {
    const list = filterGear(kind, rows, filter).flatMap(([, group]) => group);
    return filter.sort === 'name' ? list.sort((a, b) => a.name.localeCompare(b.name)) : list;
}

// "Magical ×3 · +1 armour": tier, how many, and what a worn item adds
const itemLabel = (it: SheetItem) => [
    `${String(it.rarity ?? '')}${Number(it.quantity) > 1 ? ` ×${String(it.quantity)}` : ''}`.trim(),
    wornText(it.worn as ItemWorn | null),
].filter(Boolean).join(' · ');

// The potions working until the next rest
const POTION_TEXT: Record<string, (n: number) => string> = {
    strength: (n) => `Strength +${n} to hit and damage`,
    speed: (n) => `Speed +${n} ft`,
    warding: (n) => `Warding +${n} armour`,
    venom: (n) => `Blade Poison +${VENOM_DICE[n] ?? ''} poison`,
};

export default function InventoryBlock({ creature, canEdit, id, onNote, onUseItem }: Props) {
    const gear = useGear(id);
    const powers = wielderPowers(creature);
    const runeInfo = useRuneInfo(id, canEdit && powers.runes);
    const info: RuneInfo | undefined = runeInfo.data?.isRuneCaller ? runeInfo.data : undefined;
    const [error, setError] = useState('');
    // one search and filter per list (the same one as the shop and the character form)
    const [filters, setFilters] = useState<Record<GearKind, Filter>>({ armor: EMPTY_GEAR_FILTER, weapon: EMPTY_GEAR_FILTER, item: EMPTY_GEAR_FILTER });
    // The armor, weapon or item whose name was clicked (shown in the details panel)
    const [openGear, setOpenGear] = useState<{ kind: 'armor' | 'weapon' | 'item'; id: number } | null>(null);
    const busy = gear.isPending;

    async function send(path: string, body: Record<string, unknown>) {
        setError('');
        try {
            const answer = await gear.mutateAsync({ path, body });
            if (answer.endedOldest) onNote(`Active rune limit reached: your oldest rune (${answer.endedOldest}) ended.`);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Something went wrong');
        }
    }

    // Equipped + Unequip, or Equip, the same for every kind
    const equipButton = (kind: 'armor' | 'weapon' | 'item', itemId: number, name: string, equipped: boolean) => canEdit && (
        <button type="button" className={`${styles.button} ${equipped ? '' : styles.primary}`} disabled={busy}
            aria-label={`${equipped ? 'Unequip' : 'Equip'} ${name}`}
            onClick={() => send(`inventory/${kind}/${equipped ? 'unequip' : 'equip'}`, { [`${kind}_id`]: itemId })}>
            {equipped ? 'Unequip' : 'Equip'}
        </button>
    );

    const toggle = (label: string, on: boolean, path: string, flag: string, weaponId: number) => (
        <label className={styles.option}>
            <input type="checkbox" className={styles.optionBox} checked={on} disabled={!canEdit || busy}
                onChange={() => send(`inventory/weapon/${path}`, { weapon_id: weaponId, [flag]: !on })} />
            {label}
        </label>
    );

    const { armor, weapons, items } = creature.gear;
    const magicItems = items.filter((it) => it.item_category === 'magical_item');
    const slotsUsed = magicItems.filter((it) => it.is_equipped).length;
    const potions = activePotions(creature.restUses);
    const ownedItems = items as (SheetItem & GearRow)[];
    const shown = {
        armor: filtered('armor', armor, filters.armor),
        weapon: filtered('weapon', weapons, filters.weapon),
        item: filtered('item', ownedItems, filters.item),
    };
    const openArmor = openGear?.kind === 'armor' ? armor.find((a) => a.id === openGear.id) : undefined;
    const openWeapon = openGear?.kind === 'weapon' ? weapons.find((w) => w.id === openGear.id) : undefined;
    const openItem = openGear?.kind === 'item' ? items.find((it) => it.id === openGear.id) : undefined;
    const openName = openArmor?.name ?? openWeapon?.name ?? openItem?.name;

    // The filter over a list, and "Nothing matches." when it hides everything; nothing for a short list
    const filterFor = (kind: GearKind, rows: readonly GearRow[], count: number) => rows.length >= FILTER_FROM && (
        <>
            <GearFilter kind={kind} rows={rows} value={filters[kind]} shown={count}
                onChange={(next) => setFilters({ ...filters, [kind]: next })} />
            {count === 0 && <span className={styles.muted}>Nothing matches.</span>}
        </>
    );

    return (
        <section className={styles.block} aria-label="Gear">
            <h2 className={`${styles.heading} ${panelCss.title}`}>Gear</h2>
            {error && <p className={styles.error} role="alert">{error}</p>}

            <h3 className={styles.subheading}>Armor</h3>
            {armor.length === 0 && <span className={styles.muted}>No armor yet.</span>}
            {filterFor('armor', armor, shown.armor.length)}
            {shown.armor.map((a) => (
                <div key={`a${a.id}`} className={`${styles.row} ${styles.gearRow} ${panelCss.row}`}>
                    <div className={styles.gearLine}>
                        <div className={styles.rowText}>
                            <button type="button" className={`${styles.nameButton} ${panelCss.name}`} onClick={() => setOpenGear({ kind: 'armor', id: a.id })}>{a.name}</button>
                            <span className={styles.muted}>{armorLabel(a)}{a.is_equipped ? ' · Equipped' : ''}</span>
                        </div>
                        {equipButton('armor', a.id, a.name, !!a.is_equipped)}
                    </div>
                    {info && (
                        <RuneControl info={info} kind="armor" itemId={a.id} itemName={a.name} itemType={a.armor_type === 'shield' ? 'shield' : 'armor'}
                            itemRunes={runesOf(a)} busy={busy} onSend={send} />
                    )}
                </div>
            ))}

            <h3 className={styles.subheading}>Weapons</h3>
            {weapons.length === 0 && <span className={styles.muted}>No weapons yet.</span>}
            {filterFor('weapon', weapons, shown.weapon.length)}
            {shown.weapon.map((w) => {
                const opts = weaponOptions(creature, w);
                const dice = opts.twoHands ? w.versatile_dice : w.damage_dice;
                return (
                    <div key={`w${w.id}`} className={`${styles.row} ${styles.gearRow} ${panelCss.row}`}>
                        <div className={styles.gearLine}>
                            <div className={styles.rowText}>
                                <button type="button" className={`${styles.nameButton} ${panelCss.name}`} onClick={() => setOpenGear({ kind: 'weapon', id: w.id })}>{w.name}</button>
                                <span className={styles.muted}>{weaponLabel(w)}{w.is_equipped ? ' · Equipped' : ''}</span>
                            </div>
                            {equipButton('weapon', w.id, w.name, !!w.is_equipped)}
                        </div>
                        {(opts.dualWield !== null || opts.soulBrand !== null || opts.sigilMark !== null) && (
                            <div className={styles.options} aria-label={`${w.name} options`}>
                                {opts.dualWield !== null && (
                                    <>
                                        {toggle('Dual wield', opts.dualWield, 'dual-wield', 'dual_wield', w.id)}
                                        {opts.twoHands !== null && toggle('Two hands', opts.twoHands, 'two-hands', 'two_handed', w.id)}
                                        <span className={styles.muted}>
                                            {opts.dualWield ? 'Bonus action; no ability modifier on damage.' : opts.twoHands ? `Attack action; two hands (${dice ?? ''}).` : 'Attack action.'}
                                        </span>
                                    </>
                                )}
                                {opts.sigilMark !== null && (
                                    <>
                                        {toggle('Sigil mark', opts.sigilMark, 'sigil-mark', 'marked', w.id)}
                                        <span className={styles.muted}>{opts.sigilMark ? 'Intellect for attack and damage; Sigil Strike applies.' : 'One weapon at a time.'}</span>
                                    </>
                                )}
                                {opts.soulBrand !== null && (
                                    <>
                                        {toggle('Soul Brand', opts.soulBrand, 'soul-brand', 'soul_branded', w.id)}
                                        <span className={styles.muted}>
                                            {opts.soulBrand ? `Confidence for attack and damage; Soul Strike +${creature.strikes.soulStrikeDice} force.` : 'One weapon at a time.'}
                                        </span>
                                    </>
                                )}
                            </div>
                        )}
                        {opts.runes && info && (
                            <RuneControl info={info} kind="weapon" itemId={w.id} itemName={w.name} itemType="weapon"
                                itemRunes={runesOf(w)} isRunedWeapon={!!w.is_runed} busy={busy} onSend={send} />
                        )}
                    </div>
                );
            })}

            <h3 className={styles.subheading}>Items: {slotsUsed}/{ITEM_SLOTS} slots</h3>
            {potions.length > 0 && (
                <p className={styles.muted} aria-label="Potions working">
                    Until your next rest: {potions.map((p) => POTION_TEXT[p.kind](p.strength)).join(' · ')}
                </p>
            )}
            {items.length === 0 && <span className={styles.muted}>No items yet.</span>}
            {filterFor('item', ownedItems, shown.item.length)}
            {shown.item.map((it) => (
                <div key={`i${it.id}`} className={`${styles.row} ${panelCss.row}`}>
                    <div className={styles.rowText}>
                        <button type="button" className={`${styles.nameButton} ${panelCss.name}`} onClick={() => setOpenGear({ kind: 'item', id: it.id })}>{it.name}</button>
                        <span className={styles.muted}>{itemLabel(it)}{it.is_equipped ? `${itemLabel(it) ? ' · ' : ''}Equipped` : ''}</span>
                    </div>
                    {it.item_category === 'magical_item' && equipButton('item', it.id, it.name, !!it.is_equipped)}
                    {canEdit && !!it.use && (
                        <button type="button" className={`${styles.button} ${styles.primary}`} disabled={busy}
                            aria-label={`Use ${it.name}`} onClick={() => onUseItem(it.id)}>
                            Use
                        </button>
                    )}
                </div>
            ))}

            {canEdit && <Link to={`/characters/${creature.id}/inventory`}>Manage inventory</Link>}

            {openName && (
                <DetailsPanel title={openName} onClose={() => setOpenGear(null)}>
                    {openArmor && <ArmorInfo armor={openArmor} />}
                    {openWeapon && <WeaponInfo weapon={openWeapon} />}
                    {openItem && <ItemInfo item={openItem} />}
                </DetailsPanel>
            )}
        </section>
    );
}
