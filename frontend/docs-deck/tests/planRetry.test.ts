// A plan that failed to load can be asked for again, without choosing another milestone first.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { serve } from './deckHarness.ts';
import { mountComponent, settle } from './deckPage.ts';

const { default: RaPlanView } = await import('../src/components/RaPlanView.vue');

const PLAN = {
  task_id: '1-001', title: 'Mixer', version: '1.0', status: 'done', summary: '', source_md: '',
  research: [], classes: [], relations: [], sequences: [], steps: [], tests: [], decisions: [],
};

test('"Try again" on the failed plan view loads and shows the plan', async () => {
  serve(async () => Promise.reject(new Error('offline')));
  const { page, unmount } = mountComponent(RaPlanView, { milestoneId: 'm01', codeClasses: [], layerOrder: [] });
  await settle();
  const alert = page.find('[role="alert"]');
  assert.equal(alert.textContent, 'Plan data failed to load. Try again');

  serve(async (url) =>
    url.endsWith('index.json') ? { schema: 1, plans: [{ milestone_id: 'm01', file: 'plans/m01.json' }] } : PLAN
  );
  alert.find('button').fire('click');
  await settle();
  assert.deepEqual(page.findAll('[role="alert"]'), []);
  assert.match(page.textContent, /1-001 · Mixer/);
  unmount();
});
