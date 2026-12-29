// The Stats tiles get the small window's tight spacing already in a window that is too low for their rows.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { windowSize } = await import('../src/workstation/wsState.ts');
const { isTightStats } = await import('../src/workstation/windowLayout.ts');

/** Whether the Stats page of a window of this size is tight. */
function isTight(width: number, height: number): boolean {
  Object.assign(windowSize, { width, height });
  return isTightStats.value;
}

test('the tiles are tight below 670 px of height and in every small window', () => {
  assert.equal(isTight(1200, 800), false);
  assert.equal(isTight(1200, 670), false);
  assert.equal(isTight(1200, 669), true);
  assert.equal(isTight(960, 580), true);
  assert.equal(isTight(720, 480), true);
  assert.equal(isTight(900, 800), true);
});
