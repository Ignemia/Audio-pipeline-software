// The graph shows a change only as far as the server has it.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { applyWhenSaved, restoreUnlessSaved } = await import('../src/workstation/savedChange.ts');
const { connection } = await import('../src/workstation/connection.ts');

/** Run applyWhenSaved and say whether the change was made. */
async function isApplied(isSaved: boolean, isOnline: boolean): Promise<boolean> {
  let applied = false;
  connection.online = isOnline;
  await applyWhenSaved(async () => isSaved, () => (applied = true));
  return applied;
}

test('a node is switched only when the server took it, or when there is no server', async () => {
  assert.equal(await isApplied(true, true), true);
  assert.equal(await isApplied(false, true), false);
  assert.equal(await isApplied(false, false), true);
});

test('wires come back when saving fails', async () => {
  let restored = 0;
  const restore = (): void => void (restored += 1);
  await restoreUnlessSaved(async () => true, restore);
  assert.equal(restored, 0);
  await restoreUnlessSaved(async () => false, restore);
  assert.equal(restored, 1);
});
