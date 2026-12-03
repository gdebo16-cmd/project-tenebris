import { useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../../api.ts';
import { keys, useCampaigns } from '../../queries.ts';
import Loader from '../../components/ui/Loader';
import { TaleCard, PlusIcon } from '../home/HomePage';
import ui from '../../styles/components/layout/Page.module.css';
import styles from '../../styles/features/campaign/CampaignList.module.css';

// Tales: every tale you run or play in, as picture cards. Join one with a code, or start a new one, from the top.
// The DM can delete a tale from its card.
function CampaignList() {
    const [code, setCode] = useState('');
    const [joinError, setJoinError] = useState('');
    const navigate = useNavigate();
    const { data, isPending, error } = useCampaigns();
    const queryClient = useQueryClient();

    const deleteCampaign = async (camp) => {
        if (!window.confirm(`Do you want to delete ${camp.name}? This cannot be undone.`)) return;
        try {
            await api(`/api/campaigns/${camp.id}`, { method: 'DELETE' });
            queryClient.invalidateQueries({ queryKey: keys.campaigns });
            queryClient.invalidateQueries({ queryKey: keys.home });
        } catch (err) {
            alert(`Couldn't delete ${camp.name}: ${err.message}`);
        }
    };

    const joinCampaign = async (e) => {
        e.preventDefault();
        setJoinError('');
        try {
            const { id } = await api('/api/campaigns/join', { method: 'POST', body: { code } });
            queryClient.invalidateQueries({ queryKey: keys.campaigns });
            queryClient.invalidateQueries({ queryKey: keys.home });
            navigate(`/campaign/${id}`);
        } catch (err) {
            setJoinError(err.message);
        }
    };

    if (error) return <p className={ui.page}>Failure is upon us: {error.message}</p>;
    if (isPending) return <Loader className={ui.page} text='Gathering your tales...' />;
    const campaigns = data.campaigns;

    return (
        <main className={ui.page}>
            <div className={ui.head}>
                <div>
                    <h1 className={ui.title}>Your tales</h1>
                    <p className={ui.subtitle}>The tales you run or play in.</p>
                </div>
                <div className={ui.actions}>
                    <form onSubmit={joinCampaign} className={styles.join}>
                        <label className={styles.hidden} htmlFor="join-code">Invite code</label>
                        <input id="join-code" className={`${ui.input} ${styles.code}`} type="text" placeholder="Invite code"
                            value={code} onChange={(e) => setCode(e.target.value)} />
                        <button className={ui.btn} type="submit" disabled={!code.trim()}>Join</button>
                    </form>
                    <Link className={`${ui.btn} ${ui.primary}`} to="/create_campaign"><PlusIcon /> New tale</Link>
                </div>
            </div>
            {joinError && <p className={ui.error} role="alert">{joinError}</p>}

            <div className={ui.grid3}>
                {campaigns.map((camp) => (
                    <TaleCard key={camp.id} camp={camp}>
                        {camp.role === 'dm' && (
                            <div className={styles.cardFoot}>
                                <button type="button" className={`${ui.btn} ${ui.small} ${ui.danger}`} onClick={() => deleteCampaign(camp)}>Delete</button>
                            </div>
                        )}
                    </TaleCard>
                ))}
                <Link className={`${ui.newCard} ${styles.newTale}`} to="/create_campaign">
                    <PlusIcon />
                    <span>Tell a new tale</span>
                </Link>
            </div>
            {campaigns.length === 0 && <p className={ui.hint}>No tales yet: start one, or ask your DM for their invite code.</p>}
        </main>
    );
}

export default CampaignList;
