// The output gain slider of the equalizer keeps a gap to the words on both sides.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';

const stylus = createRequire(import.meta.url)('stylus') as { render: (source: string) => string };
const css = stylus.render(readFileSync(new URL('../src/styles/ws-8-eq-faders.styl', import.meta.url), 'utf8')
  .replace(/token-mix\([^)]*\)/g, 'transparent'));

test('no other rule of the output gain slider takes its side margins away', () => {
  // A selector with `input[type=range]` in front is the stronger one, so it must set no margin.
  const margins = [...css.matchAll(/([^{}]*\.ra-eq-output-slider[^{}]*)\{([^{}]*)\}/g)]
    .flatMap(([, , body]) => [...body.matchAll(/\bmargin: ([^;]+);/g)].map(([, value]) => value));
  assert.deepEqual(margins, ['0 6px']);
});
