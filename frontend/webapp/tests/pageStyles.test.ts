// What the compiled styles of the page do to a text or a control.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const stylus = createRequire(import.meta.url)('stylus');
const file = new URL('../src/styles/workstation.styl', import.meta.url);
const css: string = stylus(readFileSync(file, 'utf8')).set('filename', fileURLToPath(file)).render();
const rules = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(([, selectors, body]) => ({
  selectors: selectors.replace(/\/\*[\s\S]*?\*\//g, '').split(',').map((selector) => selector.trim()),
  body,
}));

/** The last value one selector gets for a property. */
function valueOf(selector: string, property: string): string | undefined {
  const values = rules
    .filter((rule) => rule.selectors.includes(selector))
    .flatMap((rule) => [...rule.body.matchAll(new RegExp(`(?:^|[;\\s])${property}:\\s*([^;]+);`, 'g'))])
    .map(([, value]) => value.trim());
  return values.at(-1);
}

test('the install commands and the path of the settings can be selected', () => {
  assert.equal(valueOf('*', 'user-select'), 'none');
  for (const selector of ['.ra-command', '.ra-storage-card__path']) {
    assert.equal(valueOf(selector, 'user-select'), 'text', selector);
  }
});
