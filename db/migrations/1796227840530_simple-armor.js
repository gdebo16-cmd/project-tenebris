// RUN IT AFTER THE BRANCH IS MERGED INTO MAIN: rework is shared with staging, which runs main's (old) armour list.
// Simple armour (Gabriel, 2026-12-02): the 92 old armour pieces became 20 (Leather / Chain / Plate / Shield in the
// tiers Common, Magical, Arcane, Mythical, plus four MasterCraft pieces at level 20; packages/content/source/armor.json).
// Every piece a character already owns moves to its match: same type, and the tier of its old rarity (Blessed became
// MasterCraft). Ownership is stored by armour id, so this changes character_armor.armor_id.
//
// A character can own each armour only once (UNIQUE character_id, armor_id), and two old pieces can now be the same
// new one. Then the row with runes (or the worn one) is kept, the other's runes move onto it when they're not already
// there, and the other row goes. Kept rows stay worn if either was worn.
//
// The mapping is generated from the old armor.json; the SQL is generated too (there's no pgm.* helper for this).
// It can't be undone exactly (several old pieces became one), so down() does nothing.

/**
 * @type {import('node-pg-migrate').ColumnDefinitions | undefined}
 */
export const shorthands = undefined;

// [old armour id, new armour id]
const OLD_TO_NEW = [[1, 101], [2, 101], [3, 105], [4, 105], [5, 109], [6, 109], [7, 113], [8, 113], [9, 101], [10, 101], [11, 101], [12, 101], [13, 101], [14, 101], [15, 105], [16, 105], [17, 105], [18, 105], [19, 105], [20, 105], [21, 109], [22, 109], [23, 109], [24, 109], [25, 113], [26, 113], [27, 113], [28, 113], [29, 101], [30, 101], [31, 101], [32, 101], [33, 101], [34, 101], [35, 102], [36, 102], [37, 102], [38, 102], [39, 103], [40, 103], [41, 103], [42, 104], [43, 104], [44, 117], [45, 105], [46, 105], [47, 105], [48, 105], [49, 105], [50, 105], [51, 106], [52, 106], [53, 106], [54, 106], [55, 107], [56, 107], [57, 107], [58, 108], [59, 108], [60, 118], [61, 109], [62, 109], [63, 109], [64, 109], [65, 109], [66, 109], [67, 110], [68, 110], [69, 110], [70, 110], [71, 111], [72, 111], [73, 111], [74, 112], [75, 112], [76, 119], [77, 113], [78, 113], [79, 113], [80, 113], [81, 113], [82, 113], [83, 114], [84, 114], [85, 114], [86, 114], [87, 115], [88, 115], [89, 115], [90, 116], [91, 116], [92, 120]];

/**
 * @param pgm {import('node-pg-migrate').MigrationBuilder}
 */
export const up = (pgm) => {
    pgm.sql(`
        CREATE TEMP TABLE armor_map (old_id integer PRIMARY KEY, new_id integer NOT NULL) ON COMMIT DROP;
        INSERT INTO armor_map (old_id, new_id) VALUES ${OLD_TO_NEW.map(([o, n]) => `(${o}, ${n})`).join(', ')};

        -- every owned piece with its new id; within one character and one new id, the first row is the one we keep
        CREATE TEMP TABLE armor_rows ON COMMIT DROP AS
            SELECT ca.id, ca.character_id, m.new_id, ca.is_equipped,
                   row_number() OVER (PARTITION BY ca.character_id, m.new_id
                       ORDER BY EXISTS (SELECT 1 FROM item_runes r WHERE r.character_armor_id = ca.id) DESC, ca.is_equipped DESC, ca.id) AS place
            FROM character_armor ca JOIN armor_map m ON m.old_id = ca.armor_id;
        CREATE TEMP TABLE armor_keep ON COMMIT DROP AS
            SELECT character_id, new_id, min(id) FILTER (WHERE place = 1) AS keep_id, bool_or(is_equipped) AS worn
            FROM armor_rows GROUP BY character_id, new_id;

        -- runes on a piece that goes move to the kept piece (unless it already has that rune)
        UPDATE item_runes r SET character_armor_id = k.keep_id
            FROM armor_rows x JOIN armor_keep k ON k.character_id = x.character_id AND k.new_id = x.new_id
            WHERE r.character_armor_id = x.id AND x.place > 1
              AND NOT EXISTS (SELECT 1 FROM item_runes r2 WHERE r2.character_armor_id = k.keep_id AND r2.rune_id = r.rune_id);
        DELETE FROM character_armor WHERE id IN (SELECT id FROM armor_rows WHERE place > 1);

        -- the kept pieces become the new armour (new ids start at 101, so they can't clash with an old one)
        UPDATE character_armor ca SET armor_id = k.new_id, is_equipped = k.worn
            FROM armor_keep k WHERE ca.id = k.keep_id;
    `);
};

/**
 * @param pgm {import('node-pg-migrate').MigrationBuilder}
 */
export const down = () => {
    // nothing to undo: the old armour list is gone, and several old pieces became one
};
