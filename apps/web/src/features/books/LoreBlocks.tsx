// Draws the lore of the Eldrathar Compendium: the blocks in packages/content/lore.json (made from the HTML export by
// scripts/lore-from-html.mjs). Paragraphs, headings, pictures, tables, sidebars, "Pending canon" boxes, cards for
// peoples and roles, glyph grids and the list of Gehenna's nobles.
import { Inline } from './Inline.tsx';
import styles from '../../styles/features/books/LoreBlocks.module.css';

export type Figure = { type: 'figure'; src: string; alt: string; caption?: string; hero?: boolean };
export type LoreBlock =
    | { type: 'p' | 'lead' | 'closing' | 'fine' | 'row'; text: string }
    | { type: 'h2' | 'h3' | 'h4'; id: string; text: string }
    | Figure
    | { type: 'table'; head: string[]; rows: string[][] }
    | { type: 'box'; kind: 'sidebar' | 'pending' | 'hook'; label?: string; title?: string; blocks: LoreBlock[] }
    | { type: 'card'; title?: string; glyph?: string; look?: string; blocks: LoreBlock[] }
    | { type: 'stat'; title?: string; sub?: string; blocks: LoreBlock[] }
    | { type: 'glyphs'; items: { src: string; name: string }[] }
    | { type: 'swatches'; items: Figure[] }
    | { type: 'nobles'; items: string[] }
    | { type: 'epigraph'; text: string; cite?: string };

export type LoreChapter = { id: string; part: string | null; kicker: string; title: string; deck: string; blocks: LoreBlock[] };
export type Lore = {
    book: { title: string; subtitle: string; eyebrow: string; tagline: string; cover: { src: string; alt: string } };
    parts: { title: string; chapters: string[] }[];
    chapters: LoreChapter[];
};

// Plain text of a block and everything in it, for the contents search
export function blockText(b: LoreBlock): string {
    const own = 'text' in b ? b.text : '';
    const title = 'title' in b && b.title ? b.title : '';
    const inner = 'blocks' in b ? b.blocks.map(blockText).join(' ') : '';
    const items = 'items' in b ? b.items.map((i) => (typeof i === 'string' ? i : 'name' in i ? i.name : i.caption ?? '')).join(' ') : '';
    const rows = b.type === 'table' ? [...b.head, ...b.rows.flat()].join(' ') : '';
    return `${own} ${title} ${inner} ${items} ${rows}`.replace(/\*/g, ' ');
}

function Pic({ f, className }: { f: Figure; className?: string }) {
    return (
        <figure className={className ?? (f.hero ? styles.hero : styles.figure)}>
            <img src={f.src} alt={f.alt} loading="lazy" />
            {f.caption && <figcaption className={styles.caption}><Inline text={f.caption} /></figcaption>}
        </figure>
    );
}

export default function LoreBlocks({ blocks }: { blocks: LoreBlock[] }) {
    return (
        <>
            {blocks.map((b, i) => {
                switch (b.type) {
                    case 'p': return <p key={i} className={styles.p}><Inline text={b.text} /></p>;
                    case 'lead': return <p key={i} className={styles.lead}><Inline text={b.text} /></p>;
                    case 'closing': return <p key={i} className={styles.closing}><Inline text={b.text} /></p>;
                    case 'fine': return <p key={i} className={styles.fine}><Inline text={b.text} /></p>;
                    case 'row': return <p key={i} className={styles.row}><Inline text={b.text} /></p>;
                    case 'h2': return <h2 key={i} id={b.id} className={styles.h2}><Inline text={b.text} /></h2>;
                    case 'h3': return <h3 key={i} id={b.id} className={styles.h3}><Inline text={b.text} /></h3>;
                    case 'h4': return <h4 key={i} id={b.id} className={styles.h4}><Inline text={b.text} /></h4>;
                    case 'figure': return <Pic key={i} f={b} />;
                    case 'epigraph':
                        return (
                            <blockquote key={i} className={styles.epigraph}>
                                <p><Inline text={b.text} /></p>
                                {b.cite && <cite>{b.cite}</cite>}
                            </blockquote>
                        );
                    case 'table':
                        return (
                            <div key={i} className={styles.tableWrap}>
                                <table className={styles.table}>
                                    {b.head.length > 0 && <thead><tr>{b.head.map((h, j) => <th key={j}><Inline text={h} /></th>)}</tr></thead>}
                                    <tbody>{b.rows.map((r, j) => <tr key={j}>{r.map((c, k) => <td key={k}><Inline text={c} /></td>)}</tr>)}</tbody>
                                </table>
                            </div>
                        );
                    case 'box':
                        return (
                            <aside key={i} className={`${styles.box} ${styles[b.kind]}`}>
                                {b.label && <p className={styles.boxLabel}>{b.label}</p>}
                                {b.title && <h4 className={styles.boxTitle}><Inline text={b.title} /></h4>}
                                <LoreBlocks blocks={b.blocks} />
                            </aside>
                        );
                    case 'card':
                        return (
                            <section key={i} className={styles.card}>
                                {b.glyph && <img className={styles.cardGlyph} src={b.glyph} alt="" loading="lazy" />}
                                <div className={styles.cardBody}>
                                    {b.title && <h3 className={styles.cardTitle}><Inline text={b.title} /></h3>}
                                    {b.look && <p className={styles.look}><Inline text={b.look} /></p>}
                                    <LoreBlocks blocks={b.blocks} />
                                </div>
                            </section>
                        );
                    case 'stat':
                        return (
                            <section key={i} className={styles.stat}>
                                {b.title && <p className={styles.statHead}><Inline text={b.title} />{b.sub && <span className={styles.statSub}>{b.sub}</span>}</p>}
                                <LoreBlocks blocks={b.blocks} />
                            </section>
                        );
                    case 'glyphs':
                        return (
                            <ul key={i} className={styles.glyphs}>
                                {b.items.map((g) => <li key={g.src} className={styles.glyph}><img src={g.src} alt="" loading="lazy" /><span>{g.name}</span></li>)}
                            </ul>
                        );
                    case 'swatches':
                        return <div key={i} className={styles.swatches}>{b.items.map((f) => <Pic key={f.src} f={f} className={styles.swatch} />)}</div>;
                    case 'nobles':
                        return <ol key={i} className={styles.nobles}>{b.items.map((n, j) => <li key={j}><Inline text={n.replace(/^\*\*\d+\.\*\*\s*/, '')} /></li>)}</ol>;
                    default: return null;
                }
            })}
        </>
    );
}