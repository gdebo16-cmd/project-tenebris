import { test } from 'node:test';
import assert from 'node:assert/strict';
import { alphabetical, conditionEntries, countToc, exhaustionEntries, groupToc, letterOf, tocMatches, type TocEntry } from '../src/books.ts';

const toc: TocEntry[] = [
    { id: 'human', title: 'Human', group: 'Species', text: 'Practiced Jack of Trades' },
    { id: 'dwarf', title: 'Dwarf', group: 'Species' },
    { id: 'warrior', title: 'Warrior', group: 'Roles & Callings', note: 'd12' },
    { id: 'rests', title: 'Rests', group: 'Playing the Game' },
];

test('groupToc keeps the order and groups by the entry group', () => {
    const groups = groupToc(toc);
    assert.deepEqual(groups.map((g) => g.label), ['Species', 'Roles & Callings', 'Playing the Game']);
    assert.deepEqual(groups[0].entries.map((e) => e.id), ['human', 'dwarf']);
    assert.equal(countToc(groups), 4);
});

test('the contents search needs every word, in the title, group, note or text', () => {
    assert.deepEqual(groupToc(toc, 'species dw').map((g) => g.entries.map((e) => e.id)), [['dwarf']]);
    assert.equal(tocMatches(toc[0], 'trades'), true);          // in its text
    assert.equal(tocMatches(toc[2], 'D12'), true);             // in its note, any case
    assert.equal(tocMatches(toc[3], 'warrior'), false);
    assert.deepEqual(groupToc(toc, 'nothing here'), []);
});

test('the Monster Manual is A to Z, and "The" does not count', () => {
    const list = [{ name: 'Wisp' }, { name: 'The Hollow' }, { name: 'ash hound' }, { name: 'Bandit' }];
    assert.deepEqual(alphabetical(list).map((m) => m.name), ['ash hound', 'Bandit', 'The Hollow', 'Wisp']);
    assert.equal(list[0].name, 'Wisp');                         // the list given is not changed
    assert.equal(letterOf('The Hollow'), 'H');
});

test('conditions and exhaustion 1-8 are said in words from the afflictions table', () => {
    const conditions = conditionEntries();
    assert.equal(conditions.length, 12);
    const paralyzed = conditions.find((c) => c.key === 'lock');
    assert.ok(paralyzed?.lines.includes("It can't take actions."));
    const levels = exhaustionEntries();
    assert.deepEqual(levels.map((l) => l.level), [1, 2, 3, 4, 5, 6, 7, 8]);
    assert.ok(levels[5].lines.includes('Its HP drops to 0.'));
    assert.ok(levels[7].lines.some((l) => l.startsWith('It dies')));
});
