import { useParams, useNavigate } from 'react-router';
import PageHeader from '../../components/layout/PageHeader';
import ItemShop from '../../components/inventory/ItemShop';
import styles from '../../styles/features/inventory/InventoryPage.module.css';

// Replaces views/inventory.ejs. The list itself lives in ItemShop.
function InventoryPage() {
    const { id } = useParams();
    const navigate = useNavigate();

    return (
        <>
            <PageHeader back={{ to: `/characters/${id}`, label: 'Character sheet' }} title="Inventory" />
            <main className={styles.page}>
                <ItemShop characterId={id} onDone={() => navigate(`/characters/${id}`)} />
            </main>
        </>
    );
}

export default InventoryPage;