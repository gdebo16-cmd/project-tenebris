// Monster catalog from packages/content/content.json (built from source/ by npm run content:build). In-memory Maps; hot-reloads in non-production.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const MONSTERS_FILE = path.join(__dirname, '..', '..', '..', '..', 'packages', 'content', 'content.json');

let monstersById = new Map();
let allMonsters = [];

function rebuild(raw) {
    allMonsters = raw.monsters ?? [];
    monstersById = new Map(allMonsters.map((m) => [Number(m.id), m]));
}

export function loadMonsterPack() {
    const raw = JSON.parse(fs.readFileSync(MONSTERS_FILE, 'utf8'));
    rebuild(raw);
}

loadMonsterPack();

if (process.env.NODE_ENV !== 'production') {
    let timer = null;
    try {
        fs.watch(MONSTERS_FILE, { persistent: false }, () => {
            clearTimeout(timer);
            timer = setTimeout(() => {
                try {
                    loadMonsterPack();
                    console.log('[monsterPack] reloaded', MONSTERS_FILE);
                } catch (err) {
                    console.error('[monsterPack] reload failed:', err.message);
                }
            }, 100);
        });
    } catch (err) {
        console.error('[monsterPack] watch failed:', err.message);
    }
}

export function getMonster(id) {
    if (id == null || id === '') return undefined;
    return monstersById.get(Number(id));
}

// The short catalog for the pickers: enough to group by faction, filter by rank and sort by threat (groupCatalog in
// @tenebris/rules/monster)
export function listMonsters() {
    return allMonsters.map((m) => ({
        id: m.id, name: m.name, art_url: m.art_url, size_id: m.size_id,
        faction: m.faction ?? null, rank: m.rank ?? null, threat: m.threat_level ?? null,
    }));
}

