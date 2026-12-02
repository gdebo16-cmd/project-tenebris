// RUN IT AFTER THE BRANCH IS MERGED INTO MAIN: rework is shared with staging, which runs main's (old) item list.
// Simple items (Gabriel, 2026-12-02): the 172 old items became 131 that work (packages/content/source/items.json):
// potions, bombs and scrolls with a Use button, worn magic items whose bonuses the sheet adds, Objects of Power,
// and practical everyday gear (the old gear included). Every item a character carries moves to its match (the same kind, the same tier).
//
// A character holds each item once (UNIQUE character_id, item_id) with a quantity, and several old items can now be
// the same new one: then the counts add up into one row, which stays equipped if any of them was.
//
// The mapping and the SQL are generated (there's no pgm.* helper for this). It can't be undone exactly (several old
// items became one), so down() does nothing.

/**
 * @type {import('node-pg-migrate').ColumnDefinitions | undefined}
 */
export const shorthands = undefined;

// [old item id, new item id]
const OLD_TO_NEW = [[1, 501], [2, 502], [3, 503], [4, 504], [5, 525], [6, 513], [7, 518], [8, 515], [9, 516], [10, 516], [11, 505], [12, 506], [13, 507], [14, 508], [15, 508], [16, 535], [17, 536], [18, 537], [19, 538], [20, 538], [21, 526], [22, 531], [23, 528], [24, 529], [25, 529], [26, 501], [27, 501], [28, 502], [29, 502], [30, 503], [31, 504], [32, 525], [33, 517], [34, 513], [35, 514], [36, 514], [37, 523], [38, 516], [39, 516], [40, 505], [41, 505], [42, 506], [43, 506], [44, 507], [45, 508], [46, 508], [47, 535], [48, 535], [49, 536], [50, 536], [51, 537], [52, 538], [53, 538], [54, 534], [55, 526], [56, 527], [57, 527], [58, 532], [59, 529], [60, 529], [61, 539], [62, 539], [63, 539], [64, 542], [65, 542], [66, 542], [67, 546], [68, 546], [69, 546], [70, 550], [71, 550], [72, 550], [73, 553], [74, 553], [75, 553], [76, 539], [77, 539], [78, 539], [79, 542], [80, 542], [81, 542], [82, 546], [83, 546], [84, 546], [85, 550], [86, 550], [87, 550], [88, 553], [89, 553], [90, 553], [91, 571], [92, 555], [93, 556], [94, 556], [95, 572], [96, 576], [97, 558], [98, 558], [99, 559], [100, 570], [101, 560], [102, 577], [103, 567], [104, 567], [105, 568], [106, 572], [107, 578], [108, 578], [109, 561], [110, 561], [111, 565], [112, 562], [113, 563], [114, 563], [115, 563], [116, 563], [117, 566], [118, 580], [119, 579], [120, 579], [121, 555], [122, 556], [123, 571], [124, 576], [125, 558], [126, 559], [127, 560], [128, 577], [129, 567], [130, 568], [131, 568], [132, 569], [133, 561], [134, 561], [135, 564], [136, 561], [137, 565], [138, 562], [139, 563], [140, 563], [141, 579], [142, 579], [143, 600], [144, 603], [145, 586], [146, 590], [147, 589], [148, 593], [149, 594], [150, 607], [151, 582], [152, 604], [153, 602], [154, 628], [155, 587], [156, 616], [157, 624], [158, 595], [159, 592], [160, 609], [161, 629], [162, 597], [163, 598], [164, 606], [165, 619], [166, 615], [167, 626], [168, 627], [169, 625], [170, 605], [171, 599], [172, 585]];

/**
 * @param pgm {import('node-pg-migrate').MigrationBuilder}
 */
export const up = (pgm) => {
    pgm.sql(`
        CREATE TEMP TABLE item_map (old_id integer PRIMARY KEY, new_id integer NOT NULL) ON COMMIT DROP;
        INSERT INTO item_map (old_id, new_id) VALUES ${OLD_TO_NEW.map(([o, n]) => `(${o}, ${n})`).join(', ')};

        -- one row per character and new item: the lowest row id is kept, with every count added up
        CREATE TEMP TABLE item_keep ON COMMIT DROP AS
            SELECT ci.character_id, m.new_id, min(ci.id) AS keep_id, sum(ci.quantity)::int AS quantity, bool_or(ci.is_equipped) AS equipped
            FROM character_items ci JOIN item_map m ON m.old_id = ci.item_id
            GROUP BY ci.character_id, m.new_id;
        DELETE FROM character_items ci USING item_map m
            WHERE m.old_id = ci.item_id AND ci.id NOT IN (SELECT keep_id FROM item_keep);

        -- the kept rows become the new items (new ids start at 501, so they can't clash with an old one)
        UPDATE character_items ci SET item_id = k.new_id, quantity = k.quantity, is_equipped = k.equipped
            FROM item_keep k WHERE ci.id = k.keep_id;
    `);
};

/**
 * @param pgm {import('node-pg-migrate').MigrationBuilder}
 */
export const down = () => {
    // nothing to undo: the old item list is gone, and several old items became one
};
