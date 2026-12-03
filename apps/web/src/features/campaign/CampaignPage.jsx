import { Link, useParams } from 'react-router';
import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../../api.ts';
import { keys, useCampaign, useCampaignMonsters, useHome, useMonsterCatalog } from '../../queries.ts';
import Loader from '../../components/ui/Loader';
import campaignImages from './campaignImages';
import ui from '../../styles/components/layout/Page.module.css';
import styles from '../../styles/features/campaign/CampaignPage.module.css';

// A tale's page. The banner (its picture, name, your role, the ways in: Play session, DM page, Map editor, Edit tale),
// then the players beside the invite and your character, then (the DM's) monsters. Edit tale swaps the banner for a
// form: name, description, picture.
function CampaignPage() {
    const { campId } = useParams();
    const queryClient = useQueryClient();
    const { data, isPending, error } = useCampaign(campId);
    const home = useHome(); // your characters, for the "Your character" picker
    const [picked, setPicked] = useState(null);
    const [editing, setEditing] = useState(false); // the DM's edit form
    const [form, setForm] = useState({ name: '', description: '', campaign_img_url: null });
    const [saving, setSaving] = useState(false);
    const [editError, setEditError] = useState('');
    const [copied, setCopied] = useState(false);
    const isDm = data?.campaign?.role === 'dm';
    const monsters = useCampaignMonsters(campId, isDm); // DM only: nothing is requested for players
    const catalog = useMonsterCatalog(isDm);
    const [pickMonster, setPickMonster] = useState('');

    if (error) return <p className={ui.page}>Failure is upon us: {error.message}</p>;
    if (isPending) return <Loader className={ui.page} text='Summoning your stories...' />;

    const { campaign, members } = data;
    const characters = home.data?.characters ?? [];
    const selectedId = picked ?? campaign.character_id ?? '';

    const chooseCharacter = async (e) => {
        const id = Number(e.target.value);
        setPicked(id);
        await api(`/api/campaigns/${campId}/character`, { method: 'PUT', body: { characterId: id } });
        queryClient.invalidateQueries({ queryKey: keys.campaign(campId) }); // refresh the members list
    };

    const startEdit = () => {
        setForm({ name: campaign.name ?? '', description: campaign.description ?? '', campaign_img_url: campaign.campaign_img_url ?? null });
        setEditError('');
        setEditing(true);
    };
    const saveEdit = async (e) => {
        e.preventDefault();
        if (!form.name.trim()) { setEditError('The tale needs a name.'); return; }
        setSaving(true);
        setEditError('');
        try {
            const body = { name: form.name.trim(), description: form.description, campaign_img_url: form.campaign_img_url };
            await api(`/api/campaigns/${campId}`, { method: 'PATCH', body });
            queryClient.invalidateQueries({ queryKey: keys.campaign(campId) });
            queryClient.invalidateQueries({ queryKey: keys.campaigns });
            queryClient.invalidateQueries({ queryKey: keys.home });
            setEditing(false);
        } catch (err) {
            setEditError(err.message || 'Could not save the tale.');
        } finally {
            setSaving(false);
        }
    };

    const shareInvite = async () => {
        const url = `${window.location.origin}/join/${campaign.invite_code}`;
        if (navigator.share) {
            try {
                await navigator.share({ title: campaign.name, text: `Join my campaign "${campaign.name}"`, url });
            } catch { /* they closed the share menu */ }
        } else if (navigator.clipboard) {
            await navigator.clipboard.writeText(url);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        } else {
            window.prompt('Copy this link:', url);
        }
    };

    const addMonster = async () => {
        if (!pickMonster) return;
        try {
            await api(`/api/campaigns/${campId}/monsters`, { method: 'POST', body: { monster_id: Number(pickMonster) } });
            queryClient.invalidateQueries({ queryKey: keys.campaignMonsters(campId) });
            setPickMonster('');
        } catch (err) {
            alert(`Could not add that monster: ${err.message}`);
        }
    };

    return (
        <main className={ui.page}>
            {editing ? (
                /* ---- the DM edits the tale ---- */
                <form onSubmit={saveEdit} className={`${ui.card} ${ui.cardPad} ${styles.edit}`}>
                    <h1 className={styles.editTitle}>Edit tale</h1>
                    <div className={ui.field}>
                        <label className={ui.fieldLabel} htmlFor="camp-edit-name">Name</label>
                        <input id="camp-edit-name" className={ui.input} type="text" maxLength={120} value={form.name}
                            onChange={(e) => setForm({ ...form, name: e.target.value })} />
                    </div>
                    <div className={ui.field}>
                        <label className={ui.fieldLabel} htmlFor="camp-edit-desc">Description</label>
                        <textarea id="camp-edit-desc" className={ui.input} rows={4} value={form.description}
                            onChange={(e) => setForm({ ...form, description: e.target.value })} />
                    </div>
                    <div className={ui.field}>
                        <span className={ui.fieldLabel}>Picture</span>
                        <div className={styles.imageGrid}>
                            {campaignImages.map((img) => (
                                <button type="button" key={img.url} title={img.label} aria-pressed={form.campaign_img_url === img.url}
                                    className={styles.imageChoice} onClick={() => setForm({ ...form, campaign_img_url: img.url })}>
                                    <img className={styles.imageSelect} src={img.url} alt={img.label} loading="lazy" />
                                </button>
                            ))}
                        </div>
                    </div>
                    {editError && <p className={ui.error} role="alert">{editError}</p>}
                    <div className={styles.editActions}>
                        <button type="button" className={ui.btn} disabled={saving} onClick={() => setEditing(false)}>Cancel</button>
                        <button type="submit" className={`${ui.btn} ${ui.primary}`} disabled={saving}>{saving ? 'Saving…' : 'Save'}</button>
                    </div>
                </form>
            ) : (
                /* ---- the banner ---- */
                <section className={`${ui.card} ${styles.banner}`}>
                    {campaign.campaign_img_url
                        ? <img className={styles.bannerImage} src={campaign.campaign_img_url} alt={`${campaign.name} picture`} />
                        : <div className={`${styles.bannerImage} ${ui.noPicture}`} role="img" aria-label={`${campaign.name} picture`} />}
                    <div className={styles.bannerBody}>
                        <div className={styles.bannerText}>
                            <div className={styles.nameRow}>
                                <h1 className={styles.name}>{campaign.name}</h1>
                                <span className={`${ui.badge} ${isDm ? ui.badgeAccent : ''}`}>{isDm ? 'You are the DM' : 'Player'}</span>
                            </div>
                            <p className={styles.description}>{campaign.description || 'No description yet.'}</p>
                        </div>
                        <div className={ui.actions}>
                            {isDm && <button type="button" className={ui.btn} onClick={startEdit}>Edit tale</button>}
                            {isDm && <Link className={ui.btn} to={`/campaign/${campId}/maps`}>Map editor</Link>}
                            {isDm && <Link className={ui.btn} to={`/campaign/${campId}/dm`}>DM page</Link>}
                            {/* step 20: the phone remote (players; the DM has the board and the DM page) */}
                            {!isDm && <Link className={ui.btn} to={`/campaign/${campId}/play`}>Remote</Link>}
                            <Link className={`${ui.btn} ${ui.primary}`} to={`/campaign/${campId}/table`}>Play session</Link>
                        </div>
                    </div>
                </section>
            )}

            <div className={styles.columns}>
                {/* ---- the players ---- */}
                <section className={`${ui.card} ${styles.players}`} aria-label="Players">
                    <h2 className={ui.label}>Players</h2>
                    <ul className={styles.playerList}>
                        {members.map((mem) => (
                            <li className={styles.player} key={mem.username}>
                                <span className={styles.playerInitial} aria-hidden="true">{(mem.username[0] ?? '?').toUpperCase()}</span>
                                <span className={styles.playerText}>
                                    <strong className={styles.playerName}>{mem.username}</strong>
                                    {/* players never see the DM's character status; the DM sees everything */}
                                    {!(mem.role === 'dm' && !isDm) && (
                                        <span className={styles.playerCharacter}>
                                            {mem.character_name
                                                ? (isDm ? <Link to={`/characters/${mem.character_id}`}>{mem.character_name}</Link> : mem.character_name)
                                                : (mem.role === 'dm' ? 'Runs the tale' : <span className={styles.waiting}>No character yet</span>)}
                                        </span>
                                    )}
                                </span>
                                <span className={`${ui.badge} ${mem.role === 'dm' ? ui.badgeAccent : ''}`}>{mem.role === 'dm' ? 'DM' : 'Player'}</span>
                            </li>
                        ))}
                    </ul>
                </section>

                <div className={styles.side}>
                    {/* ---- the invite (DM) ---- */}
                    {isDm && (
                        <section className={`${ui.card} ${ui.cardPad} ${styles.invite}`} aria-label="Invite players">
                            <p className={ui.label}>Invite code</p>
                            <p className={styles.code}>{campaign.invite_code}</p>
                            <button type="button" className={`${ui.btn} ${styles.share}`} onClick={shareInvite}>{copied ? 'Link copied' : 'Share invite link'}</button>
                            <p className={ui.hint}>Players enter the code on their Tales page, or open the link.</p>
                        </section>
                    )}
                    {/* ---- your character in this tale ---- */}
                    <section className={`${ui.card} ${ui.cardPad} ${ui.field}`} aria-label="Your character">
                        <label className={ui.label} htmlFor="camp-character">Your character</label>
                        <select id="camp-character" className={ui.input} value={selectedId} onChange={chooseCharacter}>
                            <option value="" disabled>Choose a character</option>
                            {characters.map((ch) => <option key={ch.id} value={ch.id}>{ch.name}</option>)}
                        </select>
                    </section>
                </div>
            </div>

            {/* ---- the monsters (DM) ---- */}
            {isDm && (
                <section className={`${ui.card} ${ui.cardPad} ${styles.monsters}`} aria-label="Monsters">
                    <div className={ui.sectionHead}>
                        <h2 className={ui.label}>Monsters</h2>
                        <div className={styles.monsterPick}>
                            <select className={`${ui.input} ${styles.monsterSelect}`} value={pickMonster} onChange={(e) => setPickMonster(e.target.value)} aria-label="Monster to add">
                                <option value="">Choose a monster…</option>
                                {(catalog.data || []).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
                            </select>
                            <button type="button" className={ui.btn} onClick={addMonster} disabled={!pickMonster}>Add monster</button>
                        </div>
                    </div>
                    <ul className={styles.monsterList}>
                        {(monsters.data || []).map((m) => (
                            <li key={m.id}><Link className={styles.monsterLink} to={`/monsters/${m.id}`}>{m.name}</Link></li>
                        ))}
                    </ul>
                    {monsters.data?.length === 0 && <p className={ui.hint}>No monsters yet: add them here, then place them from the board.</p>}
                </section>
            )}
        </main>
    );
}

export default CampaignPage;
