// The class of computer in the test bar only pretends; the app is never told to save it.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { resetPage, writes } from './appHarness.ts';

const { simulatedTier, simulateNextTier, simulateTier } = await import('../src/workstation/hardwareTier.ts');

beforeEach(() => {
  resetPage();
  simulatedTier.value = null;
});

test('the same class again leads back to the real computer, and nothing is saved', () => {
  simulateTier('mid');
  assert.equal(simulatedTier.value, 'mid');
  simulateTier('budget');
  assert.equal(simulatedTier.value, 'budget');
  simulateTier('budget');
  assert.equal(simulatedTier.value, null);
  assert.deepEqual(writes(), []);
});

test('the button goes through every class and then to the real computer', () => {
  const seen = [1, 2, 3, 4].map(() => {
    simulateNextTier();
    return simulatedTier.value;
  });
  assert.deepEqual(seen, ['budget', 'mid', 'high', null]);
});
