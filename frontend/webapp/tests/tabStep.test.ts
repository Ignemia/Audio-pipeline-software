// Arrow keys move around a row of tabs.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { tabAfter, tabPanelAttrs } from '../src/workstation/tabStep.ts';

test('the arrows move on and go around the ends', () => {
  const ids = ['levels', 'timing', 'detection'];
  assert.equal(tabAfter(ids, 'levels', 1), 'timing');
  assert.equal(tabAfter(ids, 'levels', -1), 'detection');
  assert.equal(tabAfter(ids, 'detection', 1), 'levels');
});

test('what a tab shows names its tab only while there are tabs', () => {
  assert.deepEqual(tabPanelAttrs(true, 'review-tab-sound'), { role: 'tabpanel', 'aria-labelledby': 'review-tab-sound' });
  assert.deepEqual(tabPanelAttrs(false, 'review-tab-sound'), {});
});
