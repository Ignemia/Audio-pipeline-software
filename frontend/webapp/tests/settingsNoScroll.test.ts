// The Settings page never scrolls. Node has no layout, so only the length of the preset texts is guarded here.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8');
const presets = read('../src/constants/overarchingPresets.ts');

test('every preset text is short enough for four lines at 1100 px', () => {
  const lengths = [...presets.matchAll(/summary: '([^']*)'/g)].map(([, text]) => text.length);
  assert.equal(lengths.length, 7);
  assert.ok(Math.max(...lengths) <= 235, `longest preset text: ${Math.max(...lengths)} characters`);
});
