// Every node is listed once; the ones that cannot be added come last.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { addNodeSections } from '../src/constants/addNodeMenu.ts';
import { NODE_CATALOG_META } from '../src/constants/pipelineDefaults.ts';

const idsOf = (sections: ReturnType<typeof addNodeSections>): string[] => sections.flatMap((section) => section.entries.map((entry) => entry.id));

test('without blocked nodes there is no last section', () => {
  const sections = addNodeSections(() => null);
  assert.equal(sections.length, 3);
  assert.equal(new Set(idsOf(sections)).size, 10);
});

test('a blocked node moves to the end and says why', () => {
  const sections = addNodeSections((id) => (id === 'anc_filter' ? 'needs a microphone' : null));
  const last = sections[sections.length - 1];
  assert.deepEqual(last.entries.map((entry) => [entry.id, entry.desc]), [['anc_filter', 'needs a microphone']]);
  assert.equal(idsOf(sections).length, 10);
});

test('a section without nodes is left out', () => {
  const sections = addNodeSections((id) => (id.startsWith('anc') ? '' : null));
  assert.equal(sections[0].entries[0].id, 'aec');
});

test('the menu names every node as its card and dialog do', () => {
  for (const entry of addNodeSections(() => null).flatMap((section) => section.entries)) {
    assert.equal(entry.name, NODE_CATALOG_META[entry.id].title);
  }
});
