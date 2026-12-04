import { useState } from 'react';
import useFetch from '../../hooks/useFetch';
import TabList from '../ui/TabList';
import { sendJson } from '../../utils/api';
import Loader from '../ui/Loader';
import ItemDetails from './ItemDetails';
import GearFilter from '../ui/GearFilter';
import { filterGear, gearType, EMPTY_GEAR_FILTER } from '@tenebris/rules/gearFilter';
import styles from '../../styles/components/inventory/ItemShop.module.css';

const TABS = [
    { id: 'armor', label: 'Armor' },
    { id: 'weapons', label: 'Weapons' },
    { id: 'items', label: 'Items' },
];

// The "shop": the armour, weapons and items this character can use at their level, each tab with the same
// search and filter (GearFilter) and Add / Remove buttons. Used on the /inventory page.
// onDone runs when you click "Done browsing".
function ItemShop({ characterId, onDone }) {
    const { data, setData, loading, error } = useFetch(`/api/characters/${characterId}/inventory`);
    const [tab, setTab] = useState('armor');
    const [saveError, setSaveError] = useState('');
    // one filter per tab: { search, type, tier, sort } (@tenebris/rules/gearFilter)
    const [filters, setFilters] = useState({ armor: EMPTY_GEAR_FILTER, weapon: EMPTY_GEAR_FILTER, item: EMPTY_GEAR_FILTER });
    const [openItem, setOpenItem] = useState(null);   // { kind: 'armor' | 'weapon', data }


    // kind is 'armor', 'weapon' or 'item', action is 'add' or 'remove'
    const changeItem = async (kind, itemId, action) => {
        const url = `/api/characters/${characterId}/inventory/${kind}${action === 'remove' ? '/remove' : ''}`;
        try {
            const owned = await sendJson(url, 'POST', { [`${kind}_id`]: itemId });
            setData((prev) => ({ ...prev, ...owned })); // swap in the new owned id lists
            setSaveError('');
        } catch (err) {
            setSaveError(err.message);
        }
    };

    // one Add/Remove button, shared by both lists
    const itemButton = (kind, itemId, owned) => (
        owned ? (
            <>
                <form className={styles.shopForm} onSubmit={(e) => { e.preventDefault(); changeItem(kind, itemId, 'remove'); }}>
                    <button type="submit" className={styles.shopBtn}>Remove</button>
                </form>
            </>
        ) : (
            <form className={styles.shopForm} onSubmit={(e) => { e.preventDefault(); changeItem(kind, itemId, 'add'); }}>
                <button type="submit" className={styles.shopBtn}>Add</button>
            </form>
        )
    );

    if (loading) return <Loader />;
    if (error) return <p>Failure is upon us: {error}</p>;

    const { armor, weapons, items = [], ownedArmorIds, ownedWeaponIds, ownedItemIds = [] } = data;
    const owned = { armor: ownedArmorIds, weapon: ownedWeaponIds, item: ownedItemIds };
    const lists = { armor, weapon: weapons, item: items };

    // One tab: the filter, then the matching rows grouped by type, each with Add / Remove
    const shopList = (kind) => {
        const groups = filterGear(kind, lists[kind], filters[kind]);
        const shown = groups.reduce((n, [, rows]) => n + rows.length, 0);
        return (
            <>
                <GearFilter kind={kind} rows={lists[kind]} value={filters[kind]} shown={shown}
                    onChange={(next) => setFilters({ ...filters, [kind]: next })} />
                {shown === 0 && <p>Nothing matches.</p>}
                {groups.map(([type, rows]) => (
                    <section key={type}>
                        <h3 className={styles.actionTitle}>{type}</h3>
                        <ul className={styles.actionSet}>
                            {rows.map((row) => (
                                <li key={row.id} className={styles.actionItem}>
                                    <button type="button" className={styles.captionBtn} onClick={() => setOpenItem({ kind, data: row })}>{row.name}</button>
                                    {itemButton(kind, row.id, owned[kind].includes(Number(row.id)))}
                                </li>
                            ))}
                        </ul>
                    </section>
                ))}
            </>
        );
    };

    // details popup: shared with the Inventory tab (read-only here: shop rows aren't owned yet)
    const itemDetails = openItem && <ItemDetails item={openItem} onClose={() => setOpenItem(null)} typeLabel={(it) => gearType('item', it)} />;

    return (
        <>
            <section className={styles.shopHead}>
                <h3 className={styles.shopTitle}>Item shop</h3>
                {saveError && <p className={styles.saveError} role="alert">{saveError}</p>}
                <button type="button" className={styles.shopButton} onClick={onDone}>Done browsing</button>
            </section>
            
            <section className={`${styles.panelShell} ${styles.itemShop}`}>
            <TabList tabs={TABS} active={tab} onChange={setTab} prefix="inv-" />

            <article role="tabpanel" id="inv-panel-armor" className={styles.actionContainer} aria-labelledby="inv-tab-armor" hidden={tab !== 'armor'}>
                {shopList('armor')}
            </article>

            <article role="tabpanel" id="inv-panel-weapons" className={styles.actionContainer} aria-labelledby="inv-tab-weapons" hidden={tab !== 'weapons'}>
                {shopList('weapon')}
            </article>

            <article role="tabpanel" id="inv-panel-items" className={styles.actionContainer} aria-labelledby="inv-tab-items" hidden={tab !== 'items'}>
                {shopList('item')}
            </article>
            </section>
            {itemDetails}
        </>
    );
}

export default ItemShop;