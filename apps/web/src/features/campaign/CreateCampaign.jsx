import { useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../../api.ts';
import { keys } from '../../queries.ts';
import ui from '../../styles/components/layout/Page.module.css';
import styles from '../../styles/features/campaign/CreateCampaign.module.css';

// Start a new tale: a name and a few words about it. Its picture and the rest are set on the tale's page (Edit tale).
function CreateCampaign() {
    const navigate = useNavigate();
    const [name, setName] = useState('');
    const [description, setDescription] = useState('');
    const [saveError, setSaveError] = useState('');
    const queryClient = useQueryClient();

    const submit = async (e) => {
        e.preventDefault();
        try {
            const { id } = await api('/api/campaigns', { method: 'POST', body: { name, description } });
            queryClient.invalidateQueries({ queryKey: keys.campaigns });
            queryClient.invalidateQueries({ queryKey: keys.home });
            navigate(`/campaign/${id}`);
        } catch (err) {
            setSaveError(err.message);
        }
    };

    return (
        <main className={`${ui.page} ${styles.narrow}`}>
            <div>
                <Link className={ui.more} to="/campaign_list">‹ Tales</Link>
                <h1 className={ui.title}>Tell a new tale</h1>
                <p className={ui.subtitle}>Give it a name. Its picture, players and monsters come next, on the tale's page.</p>
            </div>
            <form onSubmit={submit} className={`${ui.card} ${ui.cardPad} ${styles.form}`}>
                <div className={ui.field}>
                    <label className={ui.fieldLabel} htmlFor="name">Tale name</label>
                    <input className={ui.input} type="text" id="name" value={name} onChange={(e) => setName(e.target.value)} placeholder="A tale in the making" />
                </div>
                <div className={ui.field}>
                    <label className={ui.fieldLabel} htmlFor="description">Description</label>
                    <textarea className={ui.input} id="description" value={description} onChange={(e) => setDescription(e.target.value)} placeholder="A few words for your players (optional)" />
                </div>
                {saveError && <p className={ui.error} role="alert">{saveError}</p>}
                <div className={styles.actions}>
                    <Link className={ui.btn} to="/campaign_list">Cancel</Link>
                    <button type="submit" className={`${ui.btn} ${ui.primary}`}>Create tale</button>
                </div>
            </form>
        </main>
    );
}

export default CreateCampaign;
