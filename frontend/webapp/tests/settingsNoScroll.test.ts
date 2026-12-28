// The Settings page never scrolls. Node has no layout, so this guards the measures that keep it inside the window.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8').replaceAll('\r\n', '\n');
const styles = read('../src/styles/sv-6-settings.styl');
const presets = read('../src/constants/overarchingPresets.ts');

/** The declarations of the rule with exactly this selector list. */
function rule(selectors: string): string {
  const start = `\n${selectors} {\n`;
  const at = styles.indexOf(start);
  return at < 0 ? '' : styles.slice(at + start.length, styles.indexOf('\n}', at + start.length));
}

test('the Advanced notice stays low, so the one page fits at 1100 x 800', () => {
  const notice = rule('.ra-settings-notice');
  assert.match(notice, /margin-top: 14px;/);
  assert.doesNotMatch(notice, /padding/);
});

test('the tabs of the smallest window stand close, so none scrolls at 720 x 480', () => {
  const tabbed = '.ra-app-window.is-compact .ra-settings-page.has-tabs';
  assert.match(rule(tabbed), /padding-bottom: 8px;/);
  assert.match(rule(`${tabbed} .ra-settings-body`), /padding-top: 8px;/);
  assert.match(rule(`${tabbed} .ra-storage-card`), /margin-top: 8px;/);
});

test('every preset text is short enough for four lines at 1100 px', () => {
  const lengths = [...presets.matchAll(/summary: '([^']*)'/g)].map(([, text]) => text.length);
  assert.equal(lengths.length, 7);
  assert.ok(Math.max(...lengths) <= 235, `longest preset text: ${Math.max(...lengths)} characters`);
});
