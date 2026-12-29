// Sizes the page and the server both need. Each side has one copy; these must stay equal.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { createDefaultNodePositions } = await import('../src/constants/pipelineDefaults.ts');

const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8').replaceAll('\r\n', '\n');
const python = read('../../../src/config/canvas_layout_constants/canvas_layout_constants.py');
const cardStyle = read('../src/styles/node-card.styl').match(/^\.ra-node \{\n([^}]*)\}/m)?.[1] ?? '';
const page = createDefaultNodePositions();

test('the card has the size the server arranges with', () => {
  for (const [side, name] of [['width', 'CARD_WIDTH'], ['height', 'CARD_HEIGHT']]) {
    const styled = cardStyle.match(new RegExp(`^  ${side}: (\\d+)px;`, 'm'))?.[1];
    assert.ok(styled, side);
    assert.equal(Number(styled), Number(python.match(new RegExp(`${name}: float = ([\\d.]+)`))?.[1]), side);
  }
});

test('the default places are the same on both sides', () => {
  const places = [...(python.match(/GRID_PLACES[^=]*= \(\n([\s\S]*?)\n    \)/)?.[1] ?? '').matchAll(/\(([\d.]+), ([\d.]+)\)/g)];
  // The server keys its places by the names of NodeIds; the ids themselves are declared there.
  const nodeIds = read('../../../src/dsp_core/node_ids/node_ids.py');
  const server = Object.fromEntries(
    [...python.matchAll(/NodeIds\.([A-Z_]+): GRID_PLACES\[(\d+)\]/g)].map(([, name, index]) => {
      const id = nodeIds.match(new RegExp(`^    ${name}: str = "([a-z_]+)"`, 'm'))?.[1];
      assert.ok(id, name);
      const place = places[Number(index)];
      return [id, { x: Number(place[1]), y: Number(place[2]) }];
    })
  );
  assert.equal(places.length, 12);
  assert.deepEqual(page, server);
});

test('the canvas is as wide as the last column of the default places and a card', () => {
  const columns = Object.values(page).map((place) => place.x);
  const card = Number(cardStyle.match(/^  width: (\d+)px;/m)?.[1]);
  const canvas = read('../src/styles/tokens.styl').match(/^  --canvas-min-width: (\d+)px;/m)?.[1];
  assert.equal(Number(canvas), Math.max(...columns) + card);
});

test('the wires and the room of the cards take the size of the canvas from the same tokens', () => {
  for (const [name, selector] of [['wires', '.ra-wires'], ['graph', '.ra-graph__nodes']]) {
    const sheet = read(`../src/styles/${name}.styl`);
    const rule = sheet.slice(sheet.indexOf(`\n${selector} {`)).split('}')[0];
    for (const side of ['width', 'height']) {
      assert.ok(rule.includes(`min-${side}: var(--canvas-min-${side});`), `${selector} ${side}`);
    }
  }
});
