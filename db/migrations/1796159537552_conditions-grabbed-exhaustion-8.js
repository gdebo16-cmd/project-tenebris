// Actions A2 (2026-12-01, Gabriel): the condition 'sleep' is now 'grabbed', and exhaustion tops out at 8 (it was 10).
// The code already reads an old 'sleep' as 'grabbed' and caps exhaustion at 8 (cleanConditions / cleanExhaustion in
// packages/rules/src/afflictions.ts), so this only tidies what is stored. Run it after the branch is merged into main.
//
// The two data updates are small generated SQL (moving a key inside a jsonb column has no pgm.* helper).

/**
 * @type {import('node-pg-migrate').ColumnDefinitions | undefined}
 */
export const shorthands = undefined;

// For both tables: 'sleep' becomes 'grabbed' (unless 'grabbed' is already set, which then wins), exhaustion is at most 8
const tidy = (table) => `
    UPDATE ${table} SET conditions = (conditions - 'sleep')
        || CASE WHEN conditions ? 'grabbed' THEN '{}'::jsonb ELSE jsonb_build_object('grabbed', conditions -> 'sleep') END
        WHERE conditions ? 'sleep';
    UPDATE ${table} SET exhaustion = 8 WHERE exhaustion > 8;
`;

/**
 * @param pgm {import('node-pg-migrate').MigrationBuilder}
 * @param run {() => void | undefined}
 * @returns {Promise<void> | void}
 */
export const up = (pgm) => {
    pgm.sql(tidy('characters'));
    pgm.sql(tidy('campaign_monsters'));
    // the monsters table checks the range itself: 0 to 8 now
    pgm.dropConstraint('campaign_monsters', 'campaign_monsters_exhaustion_check', { ifExists: true });
    pgm.addConstraint('campaign_monsters', 'campaign_monsters_exhaustion_check', { check: 'exhaustion BETWEEN 0 AND 8' });
};

/**
 * @param pgm {import('node-pg-migrate').MigrationBuilder}
 * @param run {() => void | undefined}
 * @returns {Promise<void> | void}
 */
export const down = (pgm) => {
    // the limit goes back to 10; 'grabbed' stays (the old code would simply not show it)
    pgm.dropConstraint('campaign_monsters', 'campaign_monsters_exhaustion_check', { ifExists: true });
    pgm.addConstraint('campaign_monsters', 'campaign_monsters_exhaustion_check', { check: 'exhaustion BETWEEN 0 AND 10' });
};
