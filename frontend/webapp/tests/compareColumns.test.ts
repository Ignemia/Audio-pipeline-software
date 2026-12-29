// Six numbers side by side do not fit a narrower Compare page, so its labels and numbers would end in "…".
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { windowSize } = await import('../src/workstation/wsState.ts');
const { isNarrowCompare, isSplitCompare } = await import('../src/workstation/windowLayout.ts');

test('Compare is narrow below the default window width', () => {
  for (const [width, narrow] of [[720, true], [1000, true], [1199, true], [1200, false], [1600, false]] as const) {
    Object.assign(windowSize, { width, height: 800 });
    assert.equal(isNarrowCompare.value, narrow, `${width} px`);
  }
});

test('Compare splits Sound and Details into tabs below 790 px of height and in compact windows', () => {
  const cases = [
    [1280, 720, true],
    [1000, 660, true],
    [960, 580, true],
    [720, 480, true],
    [900, 800, true],
    [1200, 789, true],
    [1200, 790, false],
    [1200, 800, false],
    [1600, 900, false],
  ] as const;
  for (const [width, height, expectedSplit] of cases) {
    Object.assign(windowSize, { width, height });
    assert.equal(isSplitCompare.value, expectedSplit, `${width}x${height}`);
  }
});
