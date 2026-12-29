// A plan that failed to load can be asked for again, without choosing another milestone first.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

test('the failed plan view offers "Try again"', () => {
  const view = readFileSync(new URL('../src/components/RaPlanView.vue', import.meta.url), 'utf8');
  const card = view.slice(view.indexOf("state === 'error' || !doc"), view.indexOf('v-else class'));
  assert.match(card, /@click="loadPlans">Try again</);
});
