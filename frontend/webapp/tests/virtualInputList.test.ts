// The add dialog says "every device is listed" only after the devices were read.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, resetPage } from './appHarness.ts';

const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { loadOutputRouting, loadServerDevices, noCableText, noPlaybackText, outputRouting } = await import('../src/workstation/wsOutputRouting.ts');

test('an empty device list says whether it is still read, failed or really empty', async () => {
  resetPage();
  assert.match(noPlaybackText(), /^Looking/);
  answers['GET /api/devices'] = { isRefused: true };
  await loadServerDevices();
  assert.match(noPlaybackText(), /could not be read/);
  answers['GET /api/devices'] = { data: { inputs: [], outputs: [] } };
  await loadServerDevices();
  assert.match(noPlaybackText(), /already listed/);
});

test('the output dialog asks for a virtual cable only when the app reported none', async () => {
  resetPage();
  outputRouting.routingRead = null;
  assert.equal(noCableText(), 'Looking for devices…');
  answers['GET /api/output-routing'] = { isRefused: true };
  await loadOutputRouting();
  assert.equal(noCableText(), 'The app does not answer');
  answers['GET /api/output-routing'] = { data: { virtual_outputs: [] } };
  await loadOutputRouting();
  assert.match(noCableText(), /^No virtual cable found\. Install one/);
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
