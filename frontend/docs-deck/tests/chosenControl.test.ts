// The chosen page, filter, tab, plan and function are named to a screen reader, not only coloured.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { Component } from 'vue';
import { serve } from './deckHarness.ts';
import { mountComponent, settle } from './deckPage.ts';

// the address of the deck, which its router reads
Object.assign(window, { location: { hash: '#/milestones' } });

const { default: RaAppDeck } = await import('../src/RaAppDeck.vue');
const { default: RaPlanView } = await import('../src/components/RaPlanView.vue');
const { default: RaPageMilestoneDetail } = await import('../src/pages/RaPageMilestoneDetail.vue');
const { default: RaPageMilestones } = await import('../src/pages/RaPageMilestones.vue');
const { default: RaPageUmlGraph } = await import('../src/pages/RaPageUmlGraph.vue');

const milestone = {
  id: 'm01', label: '1', title: 'Mixer', focus: '', phase_id: 'p1', status: 'done', tasks: [],
};

/** The texts of the buttons that are marked as the chosen one. */
async function chosen(component: Component, props: object, mark: string): Promise<string[]> {
  const { page, unmount } = mountComponent(component, { ...props });
  await settle();
  const texts = page.findAll(`button[${mark}]`).map((button) => button.textContent);
  unmount();
  return texts;
}

test('the page of the deck', async () => {
  serve(async () => Promise.reject(new Error('offline')));
  assert.deepEqual(await chosen(RaAppDeck, {}, 'aria-current="page"'), ['3. Milestones']);
});

test('the filter of the milestones', async () => {
  const props = { milestones: [milestone], phaseCount: 1 };
  assert.deepEqual(await chosen(RaPageMilestones, props, 'aria-pressed="true"'), ['All']);
});

test('the tab of a milestone', async () => {
  const props = { milestones: [milestone], classes: [], layerOrder: [], tab: 'progress' };
  assert.deepEqual(await chosen(RaPageMilestoneDetail, props, 'aria-current="true"'), ['Progress']);
});

test('the plan of a milestone', async () => {
  const index = ['1', '2'].map((name) => ({ milestone_id: 'm01', file: `plans/${name}.json` }));
  serve(async (url) =>
    url.endsWith('index.json')
      ? { schema: 1, plans: index }
      : {
          task_id: url.endsWith('1.json') ? '1-001' : '1-002', title: '', version: '1.0', status: 'done',
          summary: '', source_md: '', research: [], classes: [], relations: [], sequences: [], steps: [],
          tests: [], decisions: [],
        }
  );
  const props = { milestoneId: 'm01', codeClasses: [], layerOrder: [], task: '1-002' };
  assert.deepEqual(await chosen(RaPlanView, props, 'aria-current="true"'), ['1-002 · done']);
});

test('the function of a class', async () => {
  const methods = ['m_run', 'm_stop'].map((name) => ({ name, signature: '()', doc: '' }));
  const meter = { id: 'Meter', name: 'Meter', module: 'src.audio', file: '', line: 1, doc: '', bases: [], methods };
  serve(async () => ({ class_id: 'Meter', methods: {} }));
  const props = {
    classes: [meter], edges: [], modules: [], columns: [], selectedClassId: 'Meter', selectedFnName: 'm_stop',
  };
  assert.deepEqual(await chosen(RaPageUmlGraph, props, 'aria-current="true"'), ['m_stop()']);
});
