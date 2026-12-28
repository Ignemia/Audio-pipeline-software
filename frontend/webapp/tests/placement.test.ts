// Menus and help boxes never leave the window.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { EDGE_GAP_PX, placeBeside, placeInside } from '../src/workstation/placement.ts';

const VIEW = { width: 720, height: 480 };
const BOX = { width: 200, height: 150 };

test('a place with enough room is kept', () => {
  assert.deepEqual(placeInside({ left: 100, top: 90 }, BOX, VIEW), { left: 100, top: 90 });
});

test('a box at the corner moves inside', () => {
  assert.deepEqual(placeInside({ left: 700, top: 470 }, BOX, VIEW), { left: 512, top: 322 });
  assert.deepEqual(placeInside({ left: -50, top: -50 }, BOX, VIEW), { left: EDGE_GAP_PX, top: EDGE_GAP_PX });
});

test('a box larger than the window shows its start', () => {
  assert.equal(placeInside({ left: 0, top: 300 }, { width: 200, height: 900 }, VIEW).top, EDGE_GAP_PX);
});

test('help is below its button, or above it without room below', () => {
  assert.equal(placeBeside({ left: 40, top: 80, bottom: 94 }, BOX, VIEW).top, 102);
  assert.equal(placeBeside({ left: 40, top: 400, bottom: 414 }, BOX, VIEW).top, 242);
});
