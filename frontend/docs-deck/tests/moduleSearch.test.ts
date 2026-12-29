// The module search of the map moves the view only for a whole module name.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './deckHarness.ts';

const { isModuleName } = await import('../src/components/moduleCanvasLayout.ts');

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
