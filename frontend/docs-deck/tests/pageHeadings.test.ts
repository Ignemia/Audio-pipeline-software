// A screen reader can jump between the parts of the long pages: they are headings, and no level is left out.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { Component } from 'vue';
import { serve } from './deckHarness.ts';
import { mountComponent, settle } from './deckPage.ts';

const { default: RaPageMilestoneDetail } = await import('../src/pages/RaPageMilestoneDetail.vue');
const { default: RaPageModuleFlow } = await import('../src/pages/RaPageModuleFlow.vue');
const { default: RaPageUmlGraph } = await import('../src/pages/RaPageUmlGraph.vue');

const methods = [{ name: 'm_run', signature: '()', doc: '' }];
const meter = { id: 'Meter', name: 'Meter', module: 'src.audio', file: '', line: 1, doc: '', bases: [], methods };
const audio = { module: 'src.audio', layer: 'Host', column: 0, inputs: [], class_ids: ['Meter'], class_count: 1 };
const map = { classes: [meter], edges: [], modules: [audio], columns: ['Host'] };

/** The headings of a page as "level text", in their order. */
async function headings(component: Component, props: object): Promise<string[]> {
  const { page, unmount } = mountComponent(component, { ...props });
  await settle();
  const found = page.querySelectorAll('h1, h2, h3, h4, h5, h6');
  const lines = found.map((heading) => `${heading.tag.slice(1)} ${heading.textContent}`);
  unmount();
  return lines;
}

test('the plan of a milestone', async () => {
  const plan = {
    task_id: '1-001', title: 'Mixer', version: '1.0', status: 'done', summary: '', source_md: '', research: [],
    classes: [], relations: [], steps: [], tests: [], decisions: [],
    sequences: [{ id: 's1', title: 'Start', participants: [], messages: [] }],
  };
  const index = { schema: 1, plans: [{ milestone_id: 'm01', file: 'plans/m01.json' }] };
  serve(async (url) => (url.endsWith('index.json') ? index : plan));
  const milestone = { id: 'm01', label: '1', title: 'Mixer', focus: '', phase_id: 'p1', status: 'done', tasks: [] };
  const props = { milestones: [milestone], classes: [], layerOrder: [], tab: 'plan' };
  assert.deepEqual(await headings(RaPageMilestoneDetail, props), [
    '2 Milestone 1 — Mixer', '3 Class diagram', '3 Sequence · Start', '3 Implementation steps', '3 Tests', '3 Decisions',
  ]);
});

test('the module map', async () => {
  assert.deepEqual(await headings(RaPageModuleFlow, map), ['2 Module Flow']);
});

test('the classes: the whole application and one class', async () => {
  serve(async () => ({ class_id: 'Meter', methods: {} }));
  const list = ['2 Classes and functions (1 / 1)', '3 Host'];
  assert.deepEqual(await headings(RaPageUmlGraph, map), [...list, '3 Whole application']);
  assert.deepEqual(await headings(RaPageUmlGraph, { ...map, selectedClassId: 'Meter' }), [
    ...list, '3 Meter', '4 Functions — click one to see its flowchart',
  ]);
});
