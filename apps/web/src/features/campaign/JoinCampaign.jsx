import { useEffect, useRef, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../../api.ts';
import { keys } from '../../queries.ts';
import ui from '../../styles/components/layout/Page.module.css';
import styles from '../../styles/features/campaign/JoinCampaign.module.css';


export default function JoinCampaign() {
    const { code } = useParams();
    const [error, setError] = useState('');
    const ran = useRef(false);
    const navigate = useNavigate();
    const queryClient = useQueryClient();



    useEffect(() => {
        if (ran.current) return;
        ran.current = true;

        const join = async () => {
            try {
                const { id } = await api('/api/campaigns/join', { method: 'POST', body: { code } });
                queryClient.invalidateQueries({ queryKey: keys.campaigns });
                queryClient.invalidateQueries({ queryKey: keys.home });
                navigate(`/campaign/${id}`);
            } catch (err) {
                setError(err.message);
            }
        };
        join();
    }, [code]);

    return (
        <main className={ui.page}>
            <div className={`${ui.card} ${ui.cardPad} ${styles.box}`}>
                <h1 className={ui.title}>Join a tale</h1>
                {error ? (
                    <>
                        <p className={ui.error} role="alert">{error}</p>
                        <Link className={ui.btn} to="/campaign_list">Back to your tales</Link>
                    </>
                ) : (
                    <p className={ui.subtitle}>Joining the tale…</p>
                )}
            </div>
        </main>
    );
}