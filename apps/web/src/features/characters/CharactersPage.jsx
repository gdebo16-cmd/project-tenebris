import { Link } from 'react-router';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../../api.ts';
import { keys, useHome } from '../../queries.ts';
import Loader from '../../components/ui/Loader';
import { CharacterCard, PlusIcon } from '../home/HomePage';
import ui from '../../styles/components/layout/Page.module.css';
import styles from '../../styles/features/characters/CharactersPage.module.css';

// Characters: every character you have, finished and not, with a way to delete each (the top bar's "Characters").
export default function CharactersPage() {
    const { data, isPending, error } = useHome();
    const queryClient = useQueryClient();

    // ask, delete on the server, then refresh every list that showed it
    const remove = async (ch) => {
        const name = ch.name || 'this unfinished character';
        if (!window.confirm(`Delete ${name}? This cannot be undone.`)) return;
        try {
            await api(`/api/characters/${ch.id}`, { method: 'DELETE' });
            queryClient.invalidateQueries({ queryKey: keys.home });
            queryClient.invalidateQueries({ queryKey: keys.campaigns });
        } catch (err) {
            alert(`Couldn't delete ${name}: ${err.message}`);
        }
    };

    if (error) return <p className={ui.page}>Failure is upon us: {error.message}</p>;
    if (isPending) return <Loader className={ui.page} text='Gathering your heroes...' />;
    const { characters, drafts = [] } = data;

    const deleteButton = (ch) => (
        <button type="button" className={styles.delete} aria-label={`Delete ${ch.name || 'this unfinished character'}`} title="Delete" onClick={() => remove(ch)}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3" /></svg>
        </button>
    );

    return (
        <main className={ui.page}>
            <div className={ui.head}>
                <div>
                    <h1 className={ui.title}>Your characters</h1>
                    <p className={ui.subtitle}>Open one to play, or keep building the unfinished ones.</p>
                </div>
                <Link className={`${ui.btn} ${ui.primary}`} to="/characters/new"><PlusIcon /> Create a character</Link>
            </div>

            <section className={ui.section} aria-label="Finished">
                <h2 className={ui.label}>Finished</h2>
                <div className={ui.grid3}>
                    {characters.map((ch) => <CharacterCard key={ch.id} ch={ch}>{deleteButton(ch)}</CharacterCard>)}
                </div>
                {characters.length === 0 && <p className={ui.hint}>No finished characters yet.</p>}
            </section>

            {drafts.length > 0 && (
                <section className={ui.section} aria-label="Unfinished">
                    <h2 className={ui.label}>Unfinished</h2>
                    <div className={ui.grid3}>
                        {drafts.map((ch) => <CharacterCard key={ch.id} ch={ch} draft>{deleteButton(ch)}</CharacterCard>)}
                    </div>
                </section>
            )}
        </main>
    );
}
