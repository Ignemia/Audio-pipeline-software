// Without WASAPI one microphone is listed once per sound system: each entry can be chosen and stays chosen.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { resetPage, sentTo, settle } from './appHarness.ts';

const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { globalState } = await import('../src/workstation/wsState.ts');
const { micDeviceIndex } = await import('../src/workstation/micDevices.ts');
const { micListValue, micOptionsFor } = await import('../src/workstation/micOptions.ts');
const { saveSettings } = await import('../src/workstation/settingsApply.ts');
const { discardSettings, enterSettings } = await import('../src/workstation/settingsSession.ts');
const { onSelectGlobalMic } = await import('../src/workstation/settingsEdit.ts');

const DEVICES = [
  { index: 3, name: 'USB Mic', host_api: 'ALSA' },
  { index: 9, name: 'USB Mic', host_api: 'PulseAudio' },
  { index: 4, name: 'Webcam', host_api: 'ALSA' },
];

beforeEach(async () => {
  discardSettings();
  await settle();
  resetPage();
  connection.online = true;
  audioDevices.inputDevices = DEVICES;
  Object.assign(globalState, { mic: 'USB Mic', micSystem: 'PulseAudio' });
});

test('the list holds both entries and shows the one in use', () => {
  const values = micOptionsFor(DEVICES, 'USB Mic', true, 'PulseAudio').map((option) => option.value);
  assert.equal(new Set(values).size, 3);
  assert.equal(micListValue(DEVICES, 'USB Mic', 'PulseAudio'), values[1]);
  assert.equal(values[2], 'Webcam');
});

test('the index sent is that of the sound system in use, and none when it is not known', () => {
  assert.equal(micDeviceIndex('USB Mic', 'PulseAudio'), 9);
  assert.equal(micDeviceIndex('USB Mic'), null);
  assert.equal(micDeviceIndex('Webcam'), 4);
});

test('the other entry of the same name can be chosen and is saved', async () => {
  enterSettings();
  onSelectGlobalMic(micOptionsFor(DEVICES, 'USB Mic', true, 'PulseAudio')[0].value);
  saveSettings();
  await settle();
  const [body] = sentTo('PUT /api/global');
  assert.deepEqual([body.mic, body.input_device_index], ['USB Mic', 3]);
  assert.equal(globalState.micSystem, 'ALSA');
});
