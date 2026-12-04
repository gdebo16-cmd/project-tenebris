import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../../api.ts';
import { keys } from '../../queries.ts';
import AuthLayout from './AuthLayout';
import ui from '../../styles/components/layout/Page.module.css';

// Log in. ?next=/somewhere sends you there afterwards (a page that asked you to log in first), else Home.
function LoginPage() {
    const navigate = useNavigate();
    const [params] = useSearchParams();
    const next = params.get('next');
    const dest = next && next.startsWith('/') && !next.startsWith('//') ? next : '/home';
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);       // the login is on its way: the button says so and can't be pressed twice
    const [slow, setSlow] = useState(false);       // still waiting after a few seconds: the server is probably waking up
    const queryClient = useQueryClient();

    const submit = async (e) => {
        e.preventDefault(); // stop the browser from reloading the page
        setError('');
        setBusy(true);
        const slowTimer = setTimeout(() => setSlow(true), 4000);
        try {
            const me = await api('/api/login', { method: 'POST', body: { username, password } });
            queryClient.clear();                  // forget anything cached for a previous account
            queryClient.setQueryData(keys.me, me); // we already know who is logged in now
            navigate(dest);
        } catch (err) {
            setError(err.message);
        } finally {
            clearTimeout(slowTimer);
            setBusy(false);
            setSlow(false);
        }
    };

    return (
        <AuthLayout heading="Log in" intro="Good to see you again.">
            <form onSubmit={submit} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                <div className={ui.field}>
                    <label className={ui.fieldLabel} htmlFor="userName">Username</label>
                    <input className={ui.input} type="text" id="userName" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} required />
                </div>
                <div className={ui.field}>
                    <label className={ui.fieldLabel} htmlFor="password">Password</label>
                    <input className={ui.input} type="password" id="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
                </div>
                {error && <p className={ui.error} role="alert">{error}</p>}
                <button className={`${ui.btn} ${ui.primary}`} style={{ height: 42 }} type="submit" disabled={busy} aria-busy={busy}>
                    {busy ? 'Logging in…' : 'Log in'}
                </button>
                {slow && <p className={ui.hint} role="status" style={{ textAlign: 'center' }}>Waking the server up. The first visit in a while can take up to a minute.</p>}
                <p className={ui.hint} style={{ textAlign: 'center', fontSize: 13 }}>New here? <Link className={ui.more} style={{ fontSize: 13 }} to="/register">Create an account</Link></p>
            </form>
        </AuthLayout>
    );
}

export default LoginPage;
