// A list that was not read yet, or not at all, never says that a device is missing.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, resetPage } from './appHarness.ts';

const { micOptionsFor } = await import('../src/workstation/micOptions.ts');
const { missingDeviceLabel } = await import('../src/components/panels/denoiseDevices.ts');
const { refreshModelStatus, speechGateModel } = await import('../src/workstation/speechGateModelStore.ts');

const labels = (saved: string, read: boolean | null): string[] => micOptionsFor([], saved, read).map((option) => option.label);

test('an empty microphone list names its reason and keeps the saved microphone', () => {
  assert.deepEqual(labels('Desk Mic', null), ['Looking for devices…', 'Desk Mic (looking for devices…)']);
  assert.deepEqual(labels('Desk Mic', false), ['The app does not answer', 'Desk Mic (the app does not answer)']);
  assert.deepEqual(labels('Desk Mic', true), ['No microphone found', 'Desk Mic (not connected)']);
  assert.deepEqual(labels('', true), ['No microphone found']);
});

test('a listed microphone is shown once and a missing one is marked', () => {
  const devices = [{ name: 'Desk Mic', host_api: 'WASAPI', rates: [48000], is_default: false }];
  const names = (saved: string): string[] => micOptionsFor(devices as never, saved, true).map((option) => option.value);
  assert.deepEqual(names('Desk Mic'), ['Desk Mic']);
  assert.deepEqual(names('Headset'), ['Desk Mic', 'Headset']);
});

test('a saved graphics card is missing only when the list was read', () => {
  assert.equal(missingDeviceLabel('directml:1', null), 'Looking for devices…');
  assert.equal(missingDeviceLabel('directml:1', false), 'The app does not answer');
  assert.equal(missingDeviceLabel('directml:1', true), 'A device that is not connected');
});

test('the model of the speech gate knows when the app is silent', async () => {
  resetPage();
  answers['GET /api/models/silero'] = { isRefused: true };
  assert.equal(await refreshModelStatus(), false);
  assert.deepEqual([speechGateModel.known, speechGateModel.offline], [false, true]);
});
