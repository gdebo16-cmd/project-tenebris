import { createPortal } from 'react-dom';
import styles from '../../styles/components/inventory/ItemDetails.module.css';
import { enduranceText } from '../../utils/armor';
import { wornText } from '@tenebris/rules/items';

// Shared details popup for armor, weapons and items (shop and inventory).
// item = { kind: 'armor' | 'weapon' | 'item', data }; children render under the stats (e.g. rune controls).
const signed = (n) => (n >= 0 ? `+${n}` : `${n}`);
const props = (w) => w.properties ?? [];

function ItemDetails({ item, onClose, typeLabel, children }) {
    return createPortal(
        <article className={styles.popup}>
            <button type='button' className={`btn-round ${styles.close}`} onClick={onClose}>X</button>
            <h3 className={styles.title}>{item.data.name}</h3>
            <section className={styles.container}>
                <section className={styles.box}>
                    {item.kind === 'weapon' ? (
                        <>
                            <article className="combat-box-title"><h4>Weapon Details</h4></article>
                            <article className="combat-box-content">
                                <p>Range: <strong>{item.data.range_normal ? `${item.data.range_normal}/${item.data.range_long ?? item.data.range_normal} ft` : (props(item.data).includes('reach') ? '10 ft (reach)' : '5 ft')}</strong></p>
                                <p>Damage: <strong>{item.data.damage_dice}{item.data.damage_type ? ` ${item.data.damage_type}` : ''}</strong>{item.data.versatile_dice ? <> ({item.data.versatile_dice} two hands)</> : null}</p>
                                <p>Hands: <strong>{props(item.data).includes('two-handed') ? 'Two hands' : props(item.data).includes('versatile') ? 'One or two hands' : 'One hand'}</strong></p>
                                {item.data.weapon_category && <p>Category: <strong>{item.data.weapon_category}</strong></p>}
                                {item.data.attack_bonus ? <p>Magic: <strong>{signed(item.data.attack_bonus)}</strong> to hit and damage</p> : null}
                                {item.data.rider && <p>Extra damage: <strong>{item.data.rider.dice} {item.data.rider.type}</strong></p>}
                                {item.data.rarity && <p>Tier: <strong>{item.data.rarity}</strong>{item.data.level > 1 ? ` (level ${item.data.level})` : ''}</p>}
                            </article>
                        </>
                    ) : item.kind === 'item' ? (
                        <>
                            <article className="combat-box-title"><h4>Item Details</h4></article>
                            <article className="combat-box-content">
                                <p>Type: <strong>{typeLabel ? typeLabel(item.data) : (item.data.item_category ?? '-')}</strong></p>
                                <p>Tier: <strong>{item.data.rarity}</strong>{item.data.level > 1 ? ` (level ${item.data.level})` : ''}</p>
                                {wornText(item.data.worn) && <p>While worn: <strong>{wornText(item.data.worn)}</strong></p>}
                                {item.data.spell_name && <p>Spell: <strong>{item.data.spell_name}</strong></p>}
                                {item.data.uses != null && <p>Uses: <strong>{item.data.uses}{item.data.recharge ? ` (${item.data.recharge})` : ''}</strong></p>}
                                {item.data.consumable && <p>Consumable: <strong>Yes</strong></p>}
                                {item.data.weight_lb != null && <p>Weight: <strong>{Number(item.data.weight_lb)} lb</strong></p>}
                            </article>
                        </>
                    ) : (
                        <>
                            <article className="combat-box-title"><h4>Armor Details</h4></article>
                            <article className="combat-box-content">
                                <p>Type: <strong>{item.data.armor_type ?? '-'}</strong></p>
                                <p>Armour: <strong>+{item.data.ac_bonus ?? 0}</strong></p>
                                {item.data.armor_type !== 'shield' && <p>Endurance counts: <strong>{enduranceText(item.data.con_cap)}</strong></p>}
                                {item.data.stealth_disadvantage && <p>Stealth: <strong>Disadvantage</strong></p>}
                                {item.data.rarity && <p>Tier: <strong>{item.data.rarity}</strong>{item.data.level > 1 ? ` (level ${item.data.level})` : ''}</p>}
                                {item.data.resist?.length > 0 && <p>Resists: <strong>{item.data.resist.join(', ')}</strong></p>}
                                {item.data.effect && <p>{item.data.effect}</p>}
                            </article>
                        </>
                    )}
                </section>
            </section>
            {children}
            {item.data.description && (
                <section className={styles.description}>
                    <p><strong>Description:</strong> <br /> {item.data.description}</p>
                </section>
            )}
        </article>
    , document.body);
}

export default ItemDetails;
