// The Stats tiles get the small window's tight spacing already in a window that is too low for their rows.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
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

test('the Stats page takes the tight spacing', () => {
  const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8');
  assert.match(read('../src/components/StatsPage.vue'), /'is-tight': isTightStats/);
  assert.match(read('../src/styles/sv-5-stats.styl'), /\.ra-stats-page\.is-tight \.ra-stat-tile__row/);
});
