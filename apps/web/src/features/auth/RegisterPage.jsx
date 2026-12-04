import { useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../../api.ts';
import { keys } from '../../queries.ts';
import AuthLayout from './AuthLayout';
import ui from '../../styles/components/layout/Page.module.css';

// Make an account, then go straight Home logged in
function RegisterPage() {
    const navigate = useNavigate();
    // one state object for the whole form
    const [form, setForm] = useState({ username: '', password: '', email: '', name: '' });
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false); // blocks a second submit while the first is still running
    const queryClient = useQueryClient();

    const update = (e) => setForm({ ...form, [e.target.name]: e.target.value });

    const submit = async (e) => {
        e.preventDefault();
        if (busy) return;
        setBusy(true);
        try {
            const me = await api('/api/register', { method: 'POST', body: form });
            queryClient.clear();
            queryClient.setQueryData(keys.me, me);
            navigate('/home');
        } catch (err) {
            setError(err.message);
            setBusy(false);
        }
    };

    // one labelled box
    const field = (name, label, type = 'text', extra = {}) => (
        <div className={ui.field}>
            <label className={ui.fieldLabel} htmlFor={`reg-${name}`}>{label}</label>
            <input className={ui.input} id={`reg-${name}`} type={type} name={name} value={form[name]} onChange={update} {...extra} />
        </div>
    );

    return (
        <AuthLayout heading="Create your account" intro="A name and a password is all it takes.">
            <form onSubmit={submit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                {field('username', 'Username', 'text', { required: true, autoComplete: 'username' })}
                {field('password', 'Password', 'password', { required: true, autoComplete: 'new-password' })}
                {field('email', 'Email (optional)', 'email', { autoComplete: 'email' })}
                {field('name', 'Display name (optional)')}
                {error && <p className={ui.error} role="alert">{error}</p>}
                <button className={`${ui.btn} ${ui.primary}`} style={{ height: 42 }} type="submit" disabled={busy}>Create account</button>
                <p className={ui.hint} style={{ textAlign: 'center', fontSize: 13 }}>Already have one? <Link className={ui.more} style={{ fontSize: 13 }} to="/login">Log in</Link></p>
            </form>
        </AuthLayout>
    );
}

export default RegisterPage;
