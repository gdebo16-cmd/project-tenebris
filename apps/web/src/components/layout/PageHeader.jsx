import { Link } from 'react-router';
import styles from '../../styles/components/layout/PageHeader.module.css';

// The top of a page: a small way back, the page's title, and room for the page's own buttons on the right.
//   back     : { to: '/characters/3', label: 'Character sheet' } (optional)
//   title    : the page's name
//   children : buttons or links for this page (optional)
export default function PageHeader({ back, title, children }) {
    return (
        <header className={styles.header}>
            <div className={styles.titles}>
                {back && <Link className={styles.back} to={back.to}>‹ {back.label}</Link>}
                <h1 className={styles.title}>{title}</h1>
            </div>
            {children && <div className={styles.actions}>{children}</div>}
        </header>
    );
}
