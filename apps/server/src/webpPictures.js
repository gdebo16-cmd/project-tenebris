// Pictures as WebP, and how long browsers may keep the site's files.
//
// webpPictures: a request for bandit.png (or .jpg) from a browser that can show WebP gets bandit.png.webp instead, when
// scripts/webp.js made one: about a tenth of the size, and it looks the same. Nothing that names a picture changes
// (the content pack, saved character portraits, CSS). A browser that can't show WebP gets the original.
//
// cacheHeaders: the code Vite builds (/assets/...) has a fingerprint in each name, so a browser may keep it for a
// year: a new version comes under a new name. Pictures are kept a day, then checked. index.html is always checked,
// so a deploy reaches everyone on their next visit.
import path from 'node:path';
import { stat } from 'node:fs/promises';

const YEAR = 365 * 24 * 60 * 60;
const DAY = 24 * 60 * 60;
const PICTURE = /\.(png|jpe?g|webp|gif|svg)$/i;

export function webpPictures(root) {
    const base = path.resolve(root);
    const known = new Map();    // file -> whether it has a WebP copy (the files don't change while the server runs)
    const hasCopy = async (file) => {
        if (!known.has(file)) known.set(file, await stat(file).then((s) => s.isFile(), () => false));
        return known.get(file);
    };
    return async (req, res, next) => {
        if ((req.method !== 'GET' && req.method !== 'HEAD') || !/\.(png|jpe?g)$/i.test(req.path)) return next();
        res.vary('Accept');                                       // the answer depends on what the browser can show
        if (!(req.headers.accept ?? '').includes('image/webp')) return next();
        let file;
        try { file = path.join(base, decodeURIComponent(req.path) + '.webp'); } catch { return next(); }
        if (!file.startsWith(base + path.sep) || !(await hasCopy(file))) return next();
        res.sendFile(file, { maxAge: DAY * 1000, headers: { 'Content-Type': 'image/webp' } }, (err) => err && next());
    };
}

// For express.static: how long each kind of file may be kept
export function cacheHeaders(res, filePath) {
    const rel = filePath.split(path.sep).join('/');
    if (rel.includes('/assets/')) res.setHeader('Cache-Control', `public, max-age=${YEAR}, immutable`);
    else if (rel.endsWith('/index.html')) res.setHeader('Cache-Control', 'no-cache');
    else if (PICTURE.test(rel)) res.setHeader('Cache-Control', `public, max-age=${DAY}`);
}
