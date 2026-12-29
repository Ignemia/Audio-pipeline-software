// The add dialog says "every device is listed" only after the devices were read.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, resetPage, settle } from './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const { default: RaAddVirtualInputDialog } = await import('../src/components/RaAddVirtualInputDialog.vue');
const { micOptionsFor } = await import('../src/workstation/micOptions.ts');
const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { loadOutputRouting, loadServerDevices, noCableText, noPlaybackText, outputRouting } = await import('../src/workstation/wsOutputRouting.ts');

test('an empty device list says whether it is still read, failed or really empty', async () => {
  resetPage();
  assert.match(noPlaybackText(), /^Looking/);
  answers['GET /api/devices'] = { isLost: true };
  await loadServerDevices();
  assert.match(noPlaybackText(), /Check that the app is running/);
  answers['GET /api/devices'] = { isRefused: true };
  await loadServerDevices();
  assert.match(noPlaybackText(), /^The sound devices could not be read\. /);
  assert.deepEqual(micOptionsFor([], 'Desk Mic', outputRouting.devicesRead).map((option) => option.label), [
    'The sound devices could not be read', 'Desk Mic (could not be checked)',
  ]);
  answers['GET /api/devices'] = { data: { inputs: [], outputs: [] } };
  await loadServerDevices();
  assert.match(noPlaybackText(), /already listed/);
});

test('the output dialog asks for a virtual cable only when the app reported none', async () => {
  resetPage();
  outputRouting.routingRead = null;
  assert.equal(noCableText(), 'Looking for devices…');
  answers['GET /api/output-routing'] = { isLost: true };
  await loadOutputRouting();
  assert.equal(noCableText(), 'The app does not answer');
  answers['GET /api/output-routing'] = { data: { virtual_outputs: [] } };
  await loadOutputRouting();
  assert.match(noCableText(), /^No virtual cable found\. Install one/);
});

test('devices the app cannot read are not called missing, and the last list stays', async () => {
  resetPage();
  answers['GET /api/output-routing'] = { data: { virtual_outputs: [{ index: 1, name: 'CABLE Input' }] } };
  await loadOutputRouting();
  answers['GET /api/output-routing'] = { data: { device_problem: 'The sound devices could not be read' } };
  await loadOutputRouting();
  assert.match(noCableText(), /^The sound devices could not be read\. /);
  assert.deepEqual(outputRouting.virtualOutputs.map((device) => device.name), ['CABLE Input']);
  outputRouting.virtualOutputs = [];
});

test('speakers that cannot be read keep the last list and give the reason', async () => {
  resetPage();
  answers['GET /api/devices'] = { data: { playback_outputs: [{ endpoint_id: 'a', name: 'Headset' }] } };
  await loadServerDevices();
  assert.equal(audioDevices.playbackProblem, '');
  answers['GET /api/devices'] = { data: { playback_problem: 'Windows could not list the speakers' } };
  await loadServerDevices();
  assert.equal(audioDevices.playbackOutputs.length, 1);
  assert.equal(audioDevices.playbackProblem, 'Windows could not list the speakers');
});

test('the add dialog names the recording devices only when there are some', async () => {
  resetPage();
  audioDevices.inputDevices = [];
  const { page, unmount } = mountComponent(RaAddVirtualInputDialog);
  outputRouting.addOpen = true;
  await settle();
  const titles = (): string[] => page.findAll('.ra-settings__title').map((title) => title.textContent);
  assert.equal(titles().length, 1);
  audioDevices.inputDevices = [{ index: 1, name: 'Desk Mic' }] as typeof audioDevices.inputDevices;
  await settle();
  assert.match(titles()[1], /^Recording devices/);
  outputRouting.addOpen = false;
  audioDevices.inputDevices = [];
  unmount();
});
