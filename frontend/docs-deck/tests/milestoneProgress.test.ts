// A milestone with one open tick per task shows how much is done and what is open.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './deckHarness.ts';

const { milestoneProgress } = await import('../src/components/milestoneProgress.ts');

const task = (...items: Array<[boolean, string]>) => ({
  id: 't',
  title: 't',
  done: items.filter(([done]) => done).length,
  total: items.length,
  deliverables: items.map(([done, text]) => ({ done, text })),
});

test('ticked items count although their task is not complete, and open ones are named once', () => {
  const progress = milestoneProgress([
    task([true, 'Plan'], [true, 'Implement'], [false, 'Manual testing ([`plan`](./p.md))']),
    task([true, 'Plan'], [false, 'Manual testing (other)']),
  ]);
  assert.deepEqual([progress.done, progress.total], [3, 5]);
  assert.equal(progress.summary, '3 of 5 items ticked');
  assert.equal(progress.open, 'Manual testing');
});

test('many open items are cut off with their number, none leaves the line empty', () => {
  const many = milestoneProgress([task([false, 'a'], [false, 'b'], [false, 'c'], [false, 'd'], [false, 'e'])]);
  assert.equal(many.open, 'a, b, c and 2 more');
  assert.equal(milestoneProgress([task([true, 'a'])]).open, '');
});
