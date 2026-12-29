// A failed or wrong answer is not kept: the error reaches the page and the next load tries again.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { serve } from './deckHarness.ts';

const { loadPlanDocsLazy } = await import('../src/api/planLoader.ts');
const { loadClassCfgLazy, loadDeckEnvelope } = await import('../src/api/deckLoader.ts');

test('a failed plan index is an error and is loaded again the next time', async () => {
  serve(async () => Promise.reject(new Error('offline')));
  await assert.rejects(loadPlanDocsLazy('m01'), /offline/);
  serve(async (url) =>
    url.endsWith('index.json')
      ? { schema: 1, plans: [{ milestone_id: 'm01', file: 'plans/m01.json' }] }
      : { task_id: '1-001', classes: [] }
  );
  const { docs } = await loadPlanDocsLazy('m01');
  assert.equal(docs.length, 1);
});

test('a page of HTML in place of a flowchart file is refused and not cached', async () => {
  serve(async () => '<!DOCTYPE html>');
  await assert.rejects(loadClassCfgLazy('Meter'), /instead of JSON/);
  serve(async () => ({ class_id: 'Meter', methods: {} }));
  assert.equal((await loadClassCfgLazy('Meter')).class_id, 'Meter');
});

test('classes and relations are named by the class, not by a place in a list', async () => {
  const uml = {
    strings: ['Peak', 'src.audio', 'src/audio/peak.py', '', 'Meter', 'uses'],
    classes: [
      [0, 0, 1, 2, 5, 3, [], []],
      [4, 4, 1, 2, 9, 3, [], []],
    ],
    edges: [[0, 4, 5]],
  };
  serve(async (url) => {
    if (url.endsWith('uml.bundle.json')) return uml;
    if (url.endsWith('modules.bundle.json')) return { columns: [], layer_order: [], modules: [] };
    return url.endsWith('metadata.json') ? {} : [];
  });
  const deck = await loadDeckEnvelope();
  assert.deepEqual(deck.classes.map((cls) => cls.id), ['Peak', 'Meter']);
  assert.deepEqual(deck.edges, [{ srcId: 'Peak', dstId: 'Meter', kind: 'uses' }]);
});
