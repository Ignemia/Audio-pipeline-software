// Text to read or type is at least 11 px (--size-base). Only the places listed here stay smaller.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';

const folder = new URL('../src/styles/', import.meta.url);

/** Symbols, and texts of the small node card that have no room for more. */
const SMALLER = [
  '.ra-help-btn',
  '.ra-vout__flag-close',
  '.is-compact .ra-badge.is-longest, .is-compact .ra-badge--fault.is-longest',
  '.is-compact .ra-node__value.is-long:not(.is-long-by-extra),'
    + ' .is-compact .ra-node__row:has(.is-wrapped) ~ .ra-node__row .ra-node__value.is-wrapped',
];

test('no other text is smaller than 11 px', () => {
  const found = readdirSync(folder).filter((name) => name !== 'tokens.styl').flatMap((name) => {
    const source = readFileSync(new URL(name, folder), 'utf8').replace(/\/\/ .*$/gm, '');
    return [...source.matchAll(/([^{}]+)\{([^{}]*)/g)]
      .filter(([, , body]) => /--size-(tiny|small)\b/.test(body))
      .map(([, selector]) => selector.trim().replace(/\s+/g, ' '));
  });
  assert.deepEqual(found.sort(), [...SMALLER].sort());
});
