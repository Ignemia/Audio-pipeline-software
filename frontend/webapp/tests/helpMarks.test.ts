// Every setting card of the node dialogs has a help mark, and every mark has its text.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import { PARAM_CLARIFICATIONS } from '../src/constants/clarifications.ts';

const PANELS = new URL('../src/components/panels/', import.meta.url);
const sources = readdirSync(PANELS)
  // The dialogs and their output picker; the status and model cards show no setting of their own.
  .filter((name) => /^(RaPanel\w+|RaOutputDestinationPicker)\.vue$/.test(name))
  .map((name) => ({ name, text: readFileSync(new URL(name, PANELS), 'utf8') }));

test('no setting name stands without a help mark', () => {
  const bare = /<span class="ra-param-card__name"><span>[^<]*<\/span><\/span>/g;
  const found = sources.flatMap(({ name, text }) => [...text.matchAll(bare)].map(([card]) => `${name}: ${card}`));
  assert.deepEqual(found, []);
});

test('every help mark has its text', () => {
  const keys = sources.flatMap(({ text }) => [...text.matchAll(/(?:help-key="|\bhelp: '|\bhelp=")([a-z_0-9]+)/g)].map(([, key]) => key));
  assert.ok(keys.length > 80);
  const texts: Partial<Record<string, object>> = PARAM_CLARIFICATIONS;
  assert.deepEqual(keys.filter((key) => !texts[key]), []);
});
