// Six numbers side by side do not fit a narrower Compare page, so its labels and numbers would end in "…".
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { windowSize } = await import('../src/workstation/wsState.ts');
const { isNarrowCompare, isSplitCompare } = await import('../src/workstation/windowLayout.ts');

const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8').replaceAll('\r\n', '\n');
const style = read('../src/styles/sv-11-compare-take.styl');

test('Compare is narrow below the default window width', () => {
  for (const [width, narrow] of [[720, true], [1000, true], [1199, true], [1200, false], [1600, false]] as const) {
    Object.assign(windowSize, { width, height: 800 });
    assert.equal(isNarrowCompare.value, narrow, `${width} px`);
  }
});

test('a narrow Compare page shows three numbers in a row', () => {
  assert.match(read('../src/components/ReviewWorkspace.vue'), /'is-narrow': isNarrowCompare/);
  assert.match(style, /^\.is-narrow \.ra-kpi-row \{\n  grid-template-columns: repeat\(3, /m);
});

test('the labels of the numbers have no extra letter spacing', () => {
  assert.doesNotMatch(style.match(/^\.ra-kpi-label \{\n([^}]*)\}/m)?.[1] ?? 'letter-spacing', /letter-spacing/);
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
  assert.match(read('../src/components/ReviewWorkspace.vue'), /'is-split': isSplitCompare/);
  assert.match(style, /^\.is-split \.ra-tracks-grid \{/m);
});
