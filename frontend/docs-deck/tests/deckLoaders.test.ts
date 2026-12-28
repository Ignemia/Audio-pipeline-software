// A failed or wrong answer is not kept: the error reaches the page and the next load tries again.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { serve } from './deckHarness.ts';

const { loadPlanDocsLazy } = await import('../src/api/planLoader.ts');
const { loadClassCfgLazy } = await import('../src/api/deckLoader.ts');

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
  await assert.rejects(loadClassCfgLazy(7), /instead of JSON/);
  serve(async () => ({ class_id: 7, methods: {} }));
  assert.equal((await loadClassCfgLazy(7)).class_id, 7);
});
