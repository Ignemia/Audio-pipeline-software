// The echo canceller names the speakers it really listens to, also when they are not in the list.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, settle } from './appHarness.ts';
import { mountComponent, type PageNode } from './mountComponent.ts';

const { default: RaAecReferenceCard } = await import('../src/components/panels/RaAecReferenceCard.vue');
const { loadServerDevices, outputRouting } = await import('../src/workstation/wsOutputRouting.ts');

const SAVED = '{0.0.0.00000000}.{headset}';
const LISTED = { endpoint_id: 'desk', name: 'Desk Speakers', sample_rate: 48000 };

const show = (device: string): PageNode => mountComponent(RaAecReferenceCard, { label: 'Speakers to listen to', device }).page;
/** The text of the marked option. */
const chosen = (page: PageNode): string[] => page.findAll('option').filter((option) => option.attr('selected') !== null).map((option) => option.textContent);

beforeEach(() => {
  resetPage();
  outputRouting.devicesRead = null;
});

test('a saved speaker that is not listed stays chosen and says why', async () => {
  const page = show(SAVED);
  assert.deepEqual(chosen(page), ['The speakers you chose before (looking for devices…)']);
  answers['GET /api/devices'] = { data: { playback_outputs: [LISTED] } };
  await loadServerDevices();
  await settle();
  assert.deepEqual(chosen(page), ['The speakers you chose before (not connected)']);
  answers['GET /api/devices'] = { data: { playback_problem: 'Windows could not list the speakers' } };
  await loadServerDevices();
  await settle();
  assert.deepEqual(chosen(page), ['The speakers you chose before (could not be checked)']);
});

test('a listed speaker and the default one are shown once', async () => {
  answers['GET /api/devices'] = { data: { playback_outputs: [LISTED] } };
  await loadServerDevices();
  for (const [device, name] of [['desk', /^Desk Speakers/], ['default', /^Windows Default Playback Speakers/]] as const) {
    const page = show(device);
    assert.equal(page.findAll('option').length, 2);
    assert.match(chosen(page).join(), name);
  }
});
