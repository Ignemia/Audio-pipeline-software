// What cannot be undone needs a second click on the same button, and only "Remove" removes a node.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { nextTick } from 'vue';
import { resetPage, sentTo, settle } from './appHarness.ts';
import { mountComponent, type PageNode } from './mountComponent.ts';

const { default: RaAddNodeDropup } = await import('../src/components/RaAddNodeDropup.vue');
const { default: RaSettingsStorageCard } = await import('../src/components/RaSettingsStorageCard.vue');
const { default: RaReviewSidebar } = await import('../src/components/RaReviewSidebar.vue');
const { connection } = await import('../src/workstation/connection.ts');
const { review } = await import('../src/review/reviewState.ts');
const { activeNodes } = await import('../src/workstation/wsState.ts');

beforeEach(async () => {
  await settle();
  resetPage();
  connection.online = true;
});

/** Click the button, leave it, and click it twice; the requests after each step. */
async function pressed(button: PageNode, key: string): Promise<number[]> {
  const counts: number[] = [];
  for (const step of ['click', 'blur', 'click', 'click']) {
    button.fire(step);
    await settle();
    counts.push(sentTo(key).length);
  }
  return counts;
}

test('Reset Defaults asks, takes the question back, and then resets', async () => {
  const button = mountComponent(RaSettingsStorageCard).page.find('.is-danger');
  assert.match(button.attr('title') ?? '', /own equalizer presets.*stay/);
  assert.deepEqual(await pressed(button, 'POST /api/settings/reset'), [0, 0, 0, 1]);
});

test('Reset Wires asks in the add node menu', async () => {
  const button = mountComponent(RaAddNodeDropup).page.find('.ra-add-node__tools').findAll('button')[1];
  assert.deepEqual(await pressed(button, 'POST /api/graph/edges'), [0, 0, 0, 1]);
});

test('the × of a recording asks before the sound files go', async () => {
  review.takes = [{ recording_id: 'one' }] as typeof review.takes;
  const button = mountComponent(RaReviewSidebar).page.find('.ra-take__delete');
  button.fire('click');
  await nextTick();
  assert.equal(button.textContent, 'Delete?');
  button.fire('blur');
  await nextTick();
  assert.equal(button.textContent, '×');
  assert.deepEqual(await pressed(button, 'DELETE /api/recordings/one'), [0, 0, 0, 1]);
  review.takes = [];
});

test('a click on the row of a node adds it, and only Remove takes it away', async () => {
  activeNodes.delete('hpf');
  const { page } = mountComponent(RaAddNodeDropup);
  const row = page.findAll('.ra-add-node__item').find((item) => item.textContent.includes('High-Pass Filter')) as PageNode;
  row.fire('click');
  await settle();
  assert.equal(activeNodes.has('hpf'), true);
  row.fire('click');
  await settle();
  assert.equal(activeNodes.has('hpf'), true);
  const button = row.find('button');
  assert.equal(button.textContent, 'Remove');
  button.fire('click');
  await settle();
  assert.equal(activeNodes.has('hpf'), false);
});

test('a double click asks and does not confirm', async () => {
  const button = mountComponent(RaSettingsStorageCard).page.find('.is-danger');
  button.fire('click', { detail: 1 });
  button.fire('click', { detail: 2 });
  await settle();
  assert.equal(sentTo('POST /api/settings/reset').length, 0);
  button.fire('click', { detail: 1 });
  await settle();
  assert.equal(sentTo('POST /api/settings/reset').length, 1);
});
