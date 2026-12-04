// Turns the Tales of Eldrathar Compendium (the HTML export in Gabriel's "Tales of Eldrathar Compendium" folder) into
// packages/content/lore.json, the static lore the Eldrathar Compendium book reads. No library: a tiny HTML reader.
//
//   node scripts/lore-from-html.mjs "<folder with index.html and images/>"
//
// The lore's pictures: most are already in assets/ (the campaign, species and glyph pictures), so the book points at
// those. Only the ones the repo doesn't have are copied into assets/books/compendium/.
import fs from 'node:fs';
import path from 'node:path';

const srcDir = process.argv[2];
if (!srcDir) { console.error('Usage: node scripts/lore-from-html.mjs <folder with index.html>'); process.exit(1); }
const root = path.resolve(import.meta.dirname, '..');
const html = fs.readFileSync(path.join(srcDir, 'index.html'), 'utf8');

// ---- a tiny HTML reader: tags -> a tree of { tag, cls, attrs, children } and text ----
const VOID = new Set(['br', 'img', 'hr', 'meta', 'link']);
function parse(src) {
    const doc = { tag: '#root', cls: '', attrs: {}, children: [] };
    const stack = [doc];
    const re = /<!--[\s\S]*?-->|<\/?([a-zA-Z0-9]+)([^>]*?)\/?>|[^<]+/g;
    for (const m of src.matchAll(re)) {
        const tok = m[0];
        if (tok.startsWith('<!--')) continue;
        if (tok.startsWith('<')) {
            const tag = m[1].toLowerCase();
            if (tok.startsWith('</')) {
                for (let i = stack.length - 1; i > 0; i--) if (stack[i].tag === tag) { stack.length = i; break; }
                continue;
            }
            const attrs = {};
            for (const a of m[2].matchAll(/([a-zA-Z-]+)="([^"]*)"/g)) attrs[a[1]] = decode(a[2]);
            const node = { tag, cls: attrs.class ?? '', attrs, children: [] };
            stack[stack.length - 1].children.push(node);
            if (!VOID.has(tag)) stack.push(node);
        } else {
            stack[stack.length - 1].children.push({ text: decode(tok) });
        }
    }
    return doc;
}
function decode(s) {
    return s.replace(/&nbsp;/g, '\u00a0').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
}
const isEl = (n, tag, cls) => n.tag === tag && (cls === undefined || n.cls.split(/\s+/).includes(cls));
const kids = (n, tag, cls) => n.children.filter((c) => isEl(c, tag, cls));
const textOf = (n) => (n.text !== undefined ? n.text : n.children.map(textOf).join('')).replace(/\s+/g, ' ').trim();

// Inline text keeps only bold, italic and line breaks, as **bold**, *italic* and \n (the page turns them back)
function inline(n) {
    if (n.text !== undefined) return n.text.replace(/\s+/g, ' ');
    const inner = n.children.map(inline).join('');
    if (n.tag === 'strong') return inner.trim() ? `**${inner.trim()}**` : '';
    if (n.tag === 'em') return inner.trim() ? `*${inner.trim()}*` : '';
    if (n.tag === 'br') return '\n';
    return inner;
}
const inlineOf = (n) => inline(n).replace(/ *\n */g, '\n').trim();

// ---- pictures: lore file name -> the site path ----
const IMAGES = {
    'battlefield-aftermath.jpg': '/campaigns/battlefield-aftermath.webp',
    'cavern-city.jpg': '/campaigns/cavern-city.webp',
    'coastal-port.jpg': '/campaigns/coastal-port.webp',
    'desert-ruins.jpg': '/campaigns/desert-ruins.webp',
    'fall-of-gestalt.jpg': '/campaigns/the-fall-of-gestalt.webp',
    'frozen-keep.jpg': '/campaigns/frozen-keep.webp',
    'haunted-swamp.jpg': '/campaigns/haunted-swamp.webp',
    'misty-forest.jpg': '/campaigns/misty-forest-road.webp',
    'royal-capital.jpg': '/campaigns/royal-capital-dusk.webp',
    'shadow-of-the-mountains.jpg': '/campaigns/shadow-of-the-mountains.webp',
    'tree-of-life.jpg': '/campaigns/tree-of-life.webp',
    'white-galleries.jpg': '/campaigns/umbermere-galleries.webp',
    'dawn-elf.jpg': '/races/ochre.png',
    'dross.jpg': '/races/saltborn.png',
    'dusk-elf.jpg': '/races/sable-elf.png',
    'dwarf.jpg': '/races/dwarf.png',
    'ent.jpg': '/races/rootborn.png',
    'gehennan.jpg': '/races/gehennan.png',
    'gehennan-gold.jpg': '/races/gehennan-gold.png',
    'gehennan-orange.jpg': '/races/gehennan-orange.png',
    'gehennan-purple.jpg': '/races/gehennan-purple.png',
    'gehennan-red.jpg': '/races/gehennan-red.png',
    'gemine.jpg': '/races/graniar.png',
    'halfling.jpg': '/races/gnome.png',
    'homunculi.jpg': '/races/homunculi.png',
    'human.jpg': '/races/human.png',
    'igni.jpg': '/races/cindral.png',
    'lumen.jpg': '/races/lumenwing.png',
    'lupine.jpg': '/races/lupine.png',
    'lupine-breeds.jpg': '/races/lupine-breeds.png',
    'morrow-elf.jpg': '/races/umber.png',
    'morvyne.jpg': '/races/corvani.png',
    'orc.jpg': '/races/orc.png',
    'ouros.jpg': '/races/wyrmkin.png',
    'quillary.jpg': '/races/quillary.png',
    'radiant.jpg': '/races/radiants.png',
    'uron.jpg': '/races/uron.png',
    'vantus.jpg': '/races/hollowkin.png',
    'vellari.jpg': '/races/vellari.png',
    'vespar.jpg': '/races/vespar-cumulus.png',
    'wyrdling.jpg': '/races/wyrdling.png',
};
const copied = [];
function imageUrl(src) {
    const name = path.basename(src);
    if (IMAGES[name]) return IMAGES[name];
    let guess = null;
    if (name.startsWith('align-')) guess = `/glyphs/alignments/${name.slice(6)}`;
    else if (name.startsWith('element-')) guess = `/glyphs/elements/${name.slice(8)}`;
    else if (name.startsWith('state-')) guess = `/glyphs/states/${name.slice(6)}`;
    else if (name.startsWith('role-')) guess = `/glyphs/classes/${name.slice(5)}`;
    if (guess && fs.existsSync(path.join(root, 'assets', guess))) return guess;
    // not in the repo yet: copy it in
    const dest = path.join(root, 'assets', 'books', 'compendium', name);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.copyFileSync(path.join(srcDir, 'images', name), dest);
    copied.push(name);
    return `/books/compendium/${name}`;
}

// ---- blocks ----
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

function figure(n, hero = false) {
    const img = n.children.find((c) => c.tag === 'img');
    const cap = kids(n, 'figcaption')[0];
    const out = { type: 'figure', src: imageUrl(img.attrs.src), alt: img.attrs.alt ?? '' };
    if (cap) out.caption = inlineOf(cap);
    if (hero || n.cls.includes('hero')) out.hero = true;
    return out;
}

function table(n) {
    const rows = (part) => kids(n, part).flatMap((p) => kids(p, 'tr')).map((tr) => tr.children.filter((c) => c.tag === 'td' || c.tag === 'th').map(inlineOf));
    return { type: 'table', head: rows('thead')[0] ?? [], rows: rows('tbody') };
}

function box(n, kind) {
    const label = kids(n, 'p', 'label')[0];
    const title = n.children.find((c) => c.tag === 'h4' || c.tag === 'h3');
    const out = { type: 'box', kind };
    if (label) out.label = inlineOf(label);
    if (title) out.title = inlineOf(title);
    out.blocks = blocksOf(n.children.filter((c) => c !== label && c !== title));
    return out;
}

function card(n) {
    const out = { type: 'card' };
    const glyphTitle = kids(n, 'div', 'glyph-title')[0];
    const h3 = kids(n, 'h3')[0] ?? (glyphTitle && kids(glyphTitle, 'h3')[0]);
    if (h3) out.title = inlineOf(h3);
    if (glyphTitle) {
        const g = glyphTitle.children.find((c) => c.tag === 'img');
        if (g) out.glyph = imageUrl(g.attrs.src);
    }
    const look = kids(n, 'div', 'look')[0];
    if (look) out.look = inlineOf(look);
    const skip = new Set([h3, glyphTitle, look].filter(Boolean));
    out.blocks = blocksOf(n.children.filter((c) => !skip.has(c)));
    return out;
}

function stat(n) {
    const head = kids(n, 'div', 'stat-head')[0];
    const sub = head && kids(head, 'span', 'sub')[0];
    const body = kids(n, 'div', 'stat-body')[0];
    const out = { type: 'stat' };
    if (head) out.title = inlineOf({ children: head.children.filter((c) => c !== sub) });
    if (sub) out.sub = inlineOf(sub);
    out.blocks = body ? blocksOf(body.children) : [];
    return out;
}

function blocksOf(nodes) {
    const out = [];
    for (const n of nodes) {
        if (n.text !== undefined) { if (n.text.trim()) out.push({ type: 'p', text: n.text.trim() }); continue; }
        if (n.tag === 'p') {
            const cls = n.cls.split(/\s+/);
            const kind = ['lead', 'closing', 'fine', 'row', 'end-rule'].find((k) => cls.includes(k));
            if (kind === 'end-rule') continue;
            out.push({ type: kind ?? 'p', text: inlineOf(n) });
        } else if (/^h[2-4]$/.test(n.tag)) {
            out.push({ type: n.tag, id: slug(textOf(n)), text: inlineOf(n) });
        } else if (n.tag === 'figure') out.push(figure(n));
        else if (n.tag === 'table') out.push(table(n));
        else if (isEl(n, 'div', 'sidebar')) out.push(box(n, 'sidebar'));
        else if (isEl(n, 'div', 'pending')) out.push(box(n, 'pending'));
        else if (isEl(n, 'div', 'hook')) out.push(box(n, 'hook'));
        else if (isEl(n, 'div', 'card')) out.push(card(n));
        else if (isEl(n, 'div', 'stat')) out.push(stat(n));
        else if (isEl(n, 'div', 'glyph-grid')) {
            out.push({ type: 'glyphs', items: kids(n, 'div', 'glyph-item').map((g) => ({ src: imageUrl(g.children.find((c) => c.tag === 'img').attrs.src), name: textOf(kids(g, 'div', 'gname')[0]) })) });
        } else if (isEl(n, 'div', 'swatch-row')) {
            out.push({ type: 'swatches', items: kids(n, 'figure').map((f) => figure(f)) });
        } else if (isEl(n, 'div', 'nobles')) {
            out.push({ type: 'nobles', items: kids(n, 'p').map(inlineOf) });
        } else if (n.tag === 'div' || n.tag === 'section') {
            out.push(...blocksOf(n.children));
        } else if (n.tag === 'hr') {
            // decoration only
        } else {
            console.warn('skipped tag', n.tag, n.cls);
        }
    }
    return out;
}

// ---- the book ----
const doc = parse(html);
const body = doc.children.find((c) => c.tag === 'html').children.find((c) => c.tag === 'body');

const cover = kids(body, 'section', 'cover')[0];
const coverImg = cover.children.find((c) => c.tag === 'img');
const copy = kids(cover, 'div', 'cover-copy')[0];
const h1 = kids(copy, 'h1')[0];
const h1sub = kids(h1, 'span')[0];
const book = {
    title: inlineOf({ children: h1.children.filter((c) => c !== h1sub) }),
    subtitle: h1sub ? textOf(h1sub) : '',
    eyebrow: textOf(kids(copy, 'p', 'eyebrow')[0]),
    tagline: textOf(kids(copy, 'p', 'tag')[0]),
    cover: { src: imageUrl(coverImg.attrs.src), alt: coverImg.attrs.alt ?? '' },
};

// front matter: the epigraph and "About This Book"
const front = kids(body, 'section', 'front')[0];
const epi = kids(front, 'p', 'epigraph')[0];
const cite = kids(epi, 'cite')[0];
const about = {
    id: 'about',
    part: null,
    kicker: 'Front matter',
    title: textOf(kids(front, 'h2')[0]),
    deck: '',
    blocks: [
        { type: 'epigraph', text: inlineOf({ children: epi.children.filter((c) => c !== cite) }), cite: cite ? textOf(cite) : '' },
        ...blocksOf(kids(front, 'div', 'colophon').flatMap((c) => c.children)),
    ],
};

// the contents: parts and chapter order
const toc = kids(body, 'nav', 'toc')[0];
const parts = [];
const partOf = {};
let current = null;
for (const li of toc.children.find((c) => c.tag === 'ol').children.filter((c) => c.tag === 'li')) {
    if (li.cls.includes('toc-part')) { current = textOf(li); parts.push({ title: current, chapters: [] }); continue; }
    const a = kids(li, 'a')[0];
    const id = a.attrs.href.replace('#', '');
    partOf[id] = current;
    parts[parts.length - 1].chapters.push(id);
}

const chapters = [about];
for (const art of kids(body, 'article', 'chapter')) {
    const head = kids(art, 'header', 'chapter-open')[0];
    const columns = kids(art, 'div', 'columns')[0];
    const after = art.children.filter((c) => c !== head && c !== columns);
    chapters.push({
        id: art.attrs.id,
        part: partOf[art.attrs.id] ?? null,
        kicker: textOf(kids(head, 'p', 'ch-kicker')[0]),
        title: textOf(kids(head, 'h1')[0]),
        deck: inlineOf(kids(head, 'p', 'ch-deck')[0]),
        blocks: [...blocksOf(columns.children), ...blocksOf(after)],
    });
}

const lore = { book, parts, chapters };
const outFile = path.join(root, 'packages', 'content', 'lore.json');
fs.writeFileSync(outFile, JSON.stringify(lore, null, 1) + '\n');
console.log(`wrote ${path.relative(root, outFile)}: ${chapters.length} chapters, ${Math.round(fs.statSync(outFile).size / 1024)} KB`);
console.log('pictures copied into assets/books/compendium:', copied.length ? copied.join(', ') : 'none');
