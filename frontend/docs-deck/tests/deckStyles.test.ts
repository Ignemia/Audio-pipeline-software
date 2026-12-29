// Every class a template names has a rule in the built styles, and every mixin call was filled in.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { before, test } from 'node:test';
import { preprocessCSS, resolveConfig } from 'vite';

const DECK = fileURLToPath(new URL('../', import.meta.url));
const STYLES = join(DECK, 'src/styles');
let css = '';

/** The text of every component under a folder. */
function components(folder: string): string {
  const names = readdirSync(folder, { recursive: true, encoding: 'utf8' });
  return names
    .filter((name) => name.endsWith('.vue'))
    .map((name) => readFileSync(join(folder, name), 'utf8'))
    .join('\n');
}

before(async () => {
  const config = await resolveConfig({ root: DECK, configFile: join(DECK, 'vite.config.ts') }, 'build');
  for (const name of readdirSync(STYLES)) {
    const file = join(STYLES, name);
    css += (await preprocessCSS(readFileSync(file, 'utf8'), file, config)).code;
  }
});

test('the top bar grows with tabs that wrap', () => {
  const bar = /\.ra-deck-nav \{[^}]*\}/.exec(css)?.[0] ?? '';
  assert.match(bar, /min-height: 54px/);
  assert.doesNotMatch(bar, /\sheight:/);
});

test('every class of a template has a rule', () => {
  const values = [...components(join(DECK, 'src')).matchAll(/class="([^"]*)"/g)].map((found) => found[1]!);
  const used = new Set(values.flatMap((value) => value.match(/\bra-[\w-]+/g) ?? []));
  const styled = new Set(css.match(/\.ra-[\w-]+/g)?.map((name) => name.slice(1)));
  assert.ok(used.size > 50);
  assert.deepEqual([...used].filter((name) => !styled.has(name)), []);
});

test('no line of the maps has the colour of another meaning', () => {
  /** The line colour of the rule that ends with these classes. */
  const strokeOf = (classes: string): string | undefined =>
    css.split('}').find((rule) => rule.split('{')[0]!.trimEnd().endsWith(classes))?.match(/stroke: ([^;]+);/)?.[1];
  const builtOn = strokeOf('.ra-modcanvas-uml__link.is-inherits');
  assert.ok(builtOn);
  assert.equal(strokeOf('.ra-appgraph .ra-modcanvas__link.is-inherits'), builtOn);
  const meanings = [builtOn, strokeOf('.ra-modcanvas__link.is-out'), strokeOf('.ra-modcanvas__link.is-in')];
  assert.equal(new Set(meanings).size, 3, meanings.join());
});

test('each place that uses a shared mixin gets its rules', () => {
  /** The rules of one class. */
  const rulesOf = (name: string): string => css.match(new RegExp(`(?:^|\\n)\\.${name} \\{([^}]*)\\}`))?.[1] ?? '';
  assert.match(rulesOf('ra-modcanvas'), /background: var\(--ra-bg-node\)/);
  assert.match(rulesOf('ra-modcanvas__toolbar'), /display: flex/);
});
