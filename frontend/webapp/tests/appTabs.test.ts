// The address decides which view opens.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { APP_TABS, compareHash, hashOf, parseAppHash, takeIdOf } from '../src/constants/appTabs.ts';

test('every tab opens from its own address', () => {
  for (const tab of APP_TABS) assert.equal(parseAppHash(hashOf(tab.id)), tab.id);
});

test('a query after the address does not matter', () => {
  assert.equal(parseAppHash('#stats?from=link'), 'stats');
});

test('an empty or unknown address opens the graph', () => {
  assert.equal(parseAppHash(''), 'graph');
  assert.equal(parseAppHash('#nothing'), 'graph');
});

test('the address of a recording opens Compare with that recording', () => {
  const hash = compareHash('rec 1&2');
  assert.equal(parseAppHash(hash), 'compare');
  assert.equal(takeIdOf(hash), 'rec 1&2');
  assert.equal(takeIdOf(compareHash()), null);
});
