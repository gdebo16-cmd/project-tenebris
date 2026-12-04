import styles from '../../styles/features/auth/AuthLayout.module.css';

// The frame of the login and register pages: the brand and your chosen background picture on one side, the form on
// the other. On a phone the picture side shrinks to a band at the top.
export default function AuthLayout({ heading, intro, children }) {
    return (
        <div className={styles.page}>
            <aside className={styles.art}>
                <div className={styles.brand}>
                    <span className={styles.mark} aria-hidden="true">ET</span>
                    <span className={styles.name}>Eldrid Tales</span>
                </div>
                <div className={styles.tagline}>
                    <p className={styles.big}>Welcome to your legend</p>
                    <p className={styles.small}>Characters, tales and a living table for your group.</p>
                </div>
            </aside>
            <main className={styles.formSide}>
                <div className={styles.formBox}>
                    <h1 className={styles.heading}>{heading}</h1>
                    {intro && <p className={styles.intro}>{intro}</p>}
                    {children}
                </div>
            </main>
        </div>
    );
}
