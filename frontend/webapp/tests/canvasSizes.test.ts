// Sizes the page and the server both need. Each side has one copy; these must stay equal.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8').replaceAll('\r\n', '\n');
const python = read('../../../src/config/canvas_layout_constants/canvas_layout_constants.py');
const cardStyle = read('../src/styles/sv-4-nodes.styl').match(/^\.ra-audio-node \{\n([^}]*)\}/m)?.[1] ?? '';
// Read as text: the module's own imports are written for Vite, not for Node.
const page = read('../src/constants/pipelineDefaults.ts').match(/createDefaultNodePositions\(\)[^{]*\{([\s\S]*?)\n\}/)?.[1] ?? '';

test('the card has the size the server arranges with', () => {
  for (const [side, name] of [['width', 'CARD_WIDTH'], ['height', 'CARD_HEIGHT']]) {
    const styled = cardStyle.match(new RegExp(`^  ${side}: (\\d+)px;`, 'm'))?.[1];
    assert.ok(styled, side);
    assert.equal(Number(styled), Number(python.match(new RegExp(`${name}: float = ([\\d.]+)`))?.[1]), side);
  }
});

test('the default places are the same on both sides', () => {
  const places = [...(python.match(/GRID_PLACES[^=]*= \(\n([\s\S]*?)\n    \)/)?.[1] ?? '').matchAll(/\(([\d.]+), ([\d.]+)\)/g)];
  const server = Object.fromEntries(
    [...python.matchAll(/"node-([a-z-]+)": GRID_PLACES\[(\d+)\]/g)].map(([, id, index]) => {
      const place = places[Number(index)];
      return [id.replaceAll('-', '_'), { x: Number(place[1]), y: Number(place[2]) }];
    })
  );
  assert.equal(places.length, 12);
  const shown = [...page.matchAll(/^ {4}([a-z_]+): \{ x: ([\d.]+), y: ([\d.]+) \},$/gm)];
  assert.deepEqual(Object.fromEntries(shown.map(([, id, x, y]) => [id, { x: Number(x), y: Number(y) }])), server);
});

test('the canvas is as wide as the last column of the default places and a card', () => {
  const columns = [...page.matchAll(/\{ x: ([\d.]+),/g)].map(([, x]) => Number(x));
  const card = Number(cardStyle.match(/^  width: (\d+)px;/m)?.[1]);
  const sheet = read('../src/styles/sv-4-nodes.styl');
  const canvas = sheet.match(/\.ra-wires-svg \{\n  min-width: (\d+)px;/)?.[1];
  assert.equal(Number(canvas), Math.max(...columns) + card);
});
