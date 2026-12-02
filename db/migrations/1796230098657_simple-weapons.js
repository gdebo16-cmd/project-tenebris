// RUN IT AFTER THE BRANCH IS MERGED INTO MAIN: rework is shared with staging, which runs main's (old) weapon list.
// Simple weapons (Gabriel, 2026-12-02): the 140 old weapons became 84 (19 base weapons in the tiers Common, Magical,
// Arcane, Mythical, plus 8 MasterCraft weapons at level 20; packages/content/source/weapons.json). Every weapon a
// character owns moves to its match: the same training category, the base of the same name (else the same damage
// type, else the first), and the tier of its old rarity (Calamity became that category's MasterCraft weapon).
//
// A character can own each weapon only once (UNIQUE character_id, weapon_id), and two old weapons can now be the same
// new one. Then one row is kept: the one a character's Sigil mark or Tome of Inscription points at, else one with
// runes, else the soul-branded one, else the equipped one. The other's runes move onto it (unless already there), what
// pointed at the other points at it, and it stays equipped / soul-branded if either was.
//
// The mapping and the SQL are generated (there's no pgm.* helper for this). It can't be undone exactly (several old
// weapons became one), so down() does nothing.

/**
 * @type {import('node-pg-migrate').ColumnDefinitions | undefined}
 */
export const shorthands = undefined;

// [old weapon id, new weapon id]
const OLD_TO_NEW = [[1, 305], [2, 301], [3, 329], [4, 333], [5, 369], [6, 325], [7, 305], [8, 369], [9, 349], [10, 341], [11, 325], [12, 353], [13, 361], [14, 361], [15, 369], [16, 341], [17, 309], [18, 313], [19, 321], [20, 345], [21, 306], [22, 302], [23, 330], [24, 334], [25, 370], [26, 326], [27, 306], [28, 370], [29, 350], [30, 342], [31, 326], [32, 354], [33, 362], [34, 362], [35, 370], [36, 342], [37, 310], [38, 314], [39, 322], [40, 346], [41, 307], [42, 303], [43, 331], [44, 335], [45, 371], [46, 327], [47, 307], [48, 371], [49, 351], [50, 343], [51, 327], [52, 355], [53, 363], [54, 363], [55, 371], [56, 343], [57, 311], [58, 315], [59, 323], [60, 347], [61, 308], [62, 304], [63, 332], [64, 336], [65, 372], [66, 328], [67, 308], [68, 372], [69, 352], [70, 344], [71, 328], [72, 356], [73, 364], [74, 364], [75, 372], [76, 344], [77, 312], [78, 316], [79, 324], [80, 348], [81, 377], [82, 377], [83, 379], [84, 380], [85, 384], [86, 379], [87, 377], [88, 384], [89, 381], [90, 381], [91, 379], [92, 382], [93, 383], [94, 383], [95, 384], [96, 381], [97, 378], [98, 378], [99, 379], [100, 381], [101, 314], [102, 370], [103, 302], [104, 311], [105, 347], [106, 371], [107, 364], [108, 356], [109, 381], [110, 384], [112, 361], [113, 317], [115, 362], [116, 318], [118, 363], [119, 319], [121, 364], [122, 320], [124, 383], [125, 378], [252, 305], [253, 333], [254, 353], [255, 321], [256, 365], [257, 357], [258, 305], [259, 365], [261, 333], [262, 373], [263, 349], [264, 321], [265, 301], [266, 305], [267, 357], [268, 365], [269, 337], [270, 305], [271, 313], [272, 333]];

/**
 * @param pgm {import('node-pg-migrate').MigrationBuilder}
 */
export const up = (pgm) => {
    pgm.sql(`
        CREATE TEMP TABLE weapon_map (old_id integer PRIMARY KEY, new_id integer NOT NULL) ON COMMIT DROP;
        INSERT INTO weapon_map (old_id, new_id) VALUES ${OLD_TO_NEW.map(([o, n]) => `(${o}, ${n})`).join(', ')};

        -- every owned weapon with its new id; within one character and one new id, the first row is the one we keep
        CREATE TEMP TABLE weapon_rows ON COMMIT DROP AS
            SELECT cw.id, cw.character_id, m.new_id, cw.is_equipped, cw.soul_branded,
                   row_number() OVER (PARTITION BY cw.character_id, m.new_id ORDER BY
                       EXISTS (SELECT 1 FROM characters c WHERE c.sigil_item_id = cw.id OR c.runed_weapon_item_id = cw.id) DESC,
                       EXISTS (SELECT 1 FROM item_runes r WHERE r.character_weapon_id = cw.id) DESC,
                       cw.soul_branded DESC, cw.is_equipped DESC, cw.id) AS place
            FROM character_weapons cw JOIN weapon_map m ON m.old_id = cw.weapon_id;
        CREATE TEMP TABLE weapon_keep ON COMMIT DROP AS
            SELECT character_id, new_id, min(id) FILTER (WHERE place = 1) AS keep_id,
                   bool_or(is_equipped) AS equipped, bool_or(soul_branded) AS branded
            FROM weapon_rows GROUP BY character_id, new_id;

        -- runes, Sigil marks and the Tome of Inscription on a weapon that goes move to the kept one
        UPDATE item_runes r SET character_weapon_id = k.keep_id
            FROM weapon_rows x JOIN weapon_keep k ON k.character_id = x.character_id AND k.new_id = x.new_id
            WHERE r.character_weapon_id = x.id AND x.place > 1
              AND NOT EXISTS (SELECT 1 FROM item_runes r2 WHERE r2.character_weapon_id = k.keep_id AND r2.rune_id = r.rune_id);
        UPDATE characters c SET sigil_item_id = k.keep_id
            FROM weapon_rows x JOIN weapon_keep k ON k.character_id = x.character_id AND k.new_id = x.new_id
            WHERE c.sigil_item_id = x.id AND x.place > 1;
        UPDATE characters c SET runed_weapon_item_id = k.keep_id
            FROM weapon_rows x JOIN weapon_keep k ON k.character_id = x.character_id AND k.new_id = x.new_id
            WHERE c.runed_weapon_item_id = x.id AND x.place > 1;
        DELETE FROM character_weapons WHERE id IN (SELECT id FROM weapon_rows WHERE place > 1);

        -- the kept weapons become the new ones (new ids start at 301, so they can't clash with an old one)
        UPDATE character_weapons cw SET weapon_id = k.new_id, is_equipped = k.equipped, soul_branded = k.branded
            FROM weapon_keep k WHERE cw.id = k.keep_id;
    `);
};

/**
 * @param pgm {import('node-pg-migrate').MigrationBuilder}
 */
export const down = () => {
    // nothing to undo: the old weapon list is gone, and several old weapons became one
};
