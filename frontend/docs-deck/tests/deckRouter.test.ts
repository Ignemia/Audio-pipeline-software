// The address keeps what a move does not name, and drops what belonged to the old choice.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './deckHarness.ts';

const { encodeNavHash, mergeNav, parseNavHash } = await import('../src/composables/useDeckRouter.ts');

const start = parseNavHash('#/milestone?m=m13&task=13-002&tab=plan&cls=Meter&fn=m_run');

test('the chosen plan of a milestone is part of the address', () => {
  assert.equal(start.task, '13-002');
  assert.equal(parseNavHash(encodeNavHash(start)).task, '13-002');
});

test('going to a class and back keeps the milestone and its plan', () => {
  const uml = mergeNav(start, { page: 'uml', cls: 'Amp' });
  assert.deepEqual([uml.m, uml.task, uml.cls, uml.fn], ['m13', '13-002', 'Amp', undefined]);
  const back = mergeNav(uml, { page: 'milestone' });
  assert.deepEqual([back.m, back.task, back.tab], ['m13', '13-002', 'plan']);
});

test('another milestone starts without the old plan', () => {
  const other = mergeNav(start, { page: 'milestone', m: 'm16' });
  assert.deepEqual([other.m, other.task, other.cls, other.fn], ['m16', undefined, 'Meter', 'm_run']);
});
