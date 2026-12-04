// Makes a small WebP copy next to every big picture players download: bandit.png -> bandit.png.webp.
// The server sends the copy instead of the original to any browser that can show WebP (every current one), so
// nothing that names a picture has to change: the content pack, saved character portraits and CSS all keep their
// .png / .jpg paths (apps/server/src/webpPictures.js). The originals stay as they are.
//
// Run it again after adding pictures:  node scripts/webp.js
// It skips pictures whose copy is already up to date, and keeps no copy that isn't at least 10% smaller.
// Not for assets/textures, hdri or models: those go to the graphics card, where lossy pictures show (normal maps).
import { readdir, stat, unlink } from 'node:fs/promises';
import path from 'node:path';
import sharp from 'sharp';

const FOLDERS = ['assets/images', 'assets/portraits', 'assets/races', 'assets/subclasses', 'assets/glyphs', 'assets/classes', 'assets/campaigns', 'assets/books'];
const LONGEST = 1920;     // wider than any place shows them, even on a big screen
const QUALITY = 80;

async function* picturesIn(dir) {
    for (const entry of await readdir(dir, { withFileTypes: true })) {
        const full = path.join(dir, entry.name);
        if (entry.isDirectory()) yield* picturesIn(full);
        else if (/\.(png|jpe?g)$/i.test(entry.name)) yield full;
    }
}

let made = 0, kept = 0, skipped = 0, before = 0, after = 0;
for (const folder of FOLDERS) {
    const dir = path.resolve(folder);
    try { await stat(dir); } catch { continue; }
    for await (const source of picturesIn(dir)) {
        const copy = `${source}.webp`;
        const original = await stat(source);
        const existing = await stat(copy).catch(() => null);
        if (existing && existing.mtimeMs >= original.mtimeMs) { skipped++; before += original.size; after += existing.size; continue; }

        const data = await sharp(source)
            .resize({ width: LONGEST, height: LONGEST, fit: 'inside', withoutEnlargement: true })
            .webp({ quality: QUALITY, alphaQuality: 90 })
            .toBuffer();
        before += original.size;
        if (data.length > original.size * 0.9) {           // not worth it: the original is served
            if (existing) await unlink(copy);
            after += original.size; kept++;
            continue;
        }
        await sharp(data).toFile(copy);
        after += data.length; made++;
    }
}
const mb = (n) => (n / 1024 / 1024).toFixed(1);
console.log(`${made} copies made, ${skipped} already up to date, ${kept} originals kept (already small)`);
console.log(`what players download: ${mb(before)} MB -> ${mb(after)} MB`);
