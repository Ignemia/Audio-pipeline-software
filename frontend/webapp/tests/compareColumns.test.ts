// Six numbers side by side do not fit a narrower Compare page, so its labels and numbers would end in "…".
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { windowSize } = await import('../src/workstation/wsState.ts');
const { isNarrowCompare } = await import('../src/workstation/windowLayout.ts');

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
