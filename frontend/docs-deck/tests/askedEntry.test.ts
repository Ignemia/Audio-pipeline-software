// An address that names a function or plan which is gone must not show another one in its place.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { serve } from './deckHarness.ts';
import { mountComponent, settle } from './deckPage.ts';

const { askedOrFirst } = await import('../src/components/askedEntry.ts');
const { default: RaPlanView } = await import('../src/components/RaPlanView.vue');
const { default: RaPageUmlGraph } = await import('../src/pages/RaPageUmlGraph.vue');

const NAMES = ['first', 'second'];
const same = (name: string): string => name;

test('the address picks by name, and only no name means the first', () => {
  assert.equal(askedOrFirst(NAMES, same, 'second'), 'second');
  assert.equal(askedOrFirst(NAMES, same, undefined), 'first');
  assert.equal(askedOrFirst(NAMES, same, 'gone'), undefined);
});

test('the class page says that the function of the address is gone', () => {
  const methods = [{ name: 'm_run', signature: '()', doc: '' }];
  const meter = { id: 'Meter', name: 'Meter', module: 'src.audio', file: '', line: 1, doc: '', bases: [], methods };
  serve(async () => ({ class_id: 'Meter', methods: {} }));
  /** What the page warns about when the address names this function. */
  const warnings = (selectedFnName: string): string[] => {
    const props = { classes: [meter], edges: [], modules: [], columns: [], selectedClassId: 'Meter', selectedFnName };
    const { page, unmount } = mountComponent(RaPageUmlGraph, props);
    const texts = page.findAll('[role="alert"]').map((alert) => alert.textContent);
    unmount();
    return texts;
  };
  assert.deepEqual(warnings('m_gone'), ['There is no function "m_gone" in this class any more.']);
  assert.deepEqual(warnings('m_run'), []);
});

test('the plan view says that the plan of the address is gone and offers the others', async () => {
  serve(async (url) =>
    url.endsWith('index.json')
      ? { schema: 1, plans: [{ milestone_id: 'm01', file: 'plans/m01.json' }] }
      : { task_id: '1-001', status: 'done', classes: [] }
  );
  const picked: string[] = [];
  const onPickTask = (task: string): void => void picked.push(task);
  const props = { milestoneId: 'm01', codeClasses: [], layerOrder: [], task: '1-009', onPickTask };
  const { page, unmount } = mountComponent(RaPlanView, props);
  await settle();
  const alert = page.find('[role="alert"]');
  assert.match(alert.textContent, /There is no plan "1-009" for this milestone\./);
  alert.find('button').fire('click');
  assert.deepEqual(picked, ['1-001']);
  unmount();
});
