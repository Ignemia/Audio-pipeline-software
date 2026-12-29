// The module map: its search moves the view only for a whole name, and its arrows point to what is used.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './deckHarness.ts';

const { buildModuleCanvasLayout, isModuleName } = await import('../src/components/moduleCanvasLayout.ts');

const modules = ['src.eq', 'src.equalizer'].map((module) => {
  return { module, layer: '', column: 0, inputs: [], class_ids: [], class_count: 1 };
});

test('a part of a name is no choice from the list', () => {
  assert.equal(isModuleName(modules, 'src.eq'), true);
  assert.equal(isModuleName(modules, 'eq'), false);
  assert.equal(isModuleName(modules, ''), false);
});

test('leaving the search field does not move the map', () => {
  const page = readFileSync(new URL('../src/pages/RaPageModuleFlow.vue', import.meta.url), 'utf8');
  assert.doesNotMatch(page, /@change="onSearch"/);
});

test('an arrow of the module map goes from the module that imports to the one it uses', () => {
  const pair = [
    { ...modules[0], class_ids: ['a'] },
    { ...modules[1], column: 1, inputs: ['src.eq'], class_ids: ['b'] },
  ];
  const { links, boxes } = buildModuleCanvasLayout(['low', 'high'], pair, [], [], new Set());
  assert.deepEqual(links.map((link) => [link.from, link.to]), [['src.equalizer', 'src.eq']]);
  // the path ends, where the arrow head is, at the right edge of the used module
  const used = boxes.find((box) => box.mod.module === 'src.eq');
  assert.ok(used && links[0].d.endsWith(`${used.x + used.w} ${used.y + used.h / 2}`), links[0].d);
});
