// The virtual input the voice goes to, and reading the devices again (KD-011).
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdNext, REFUSAL, resetPage, samples, sentTo } from './appHarness.ts';

const routing = await import('../src/workstation/wsOutputRouting.ts');
const { flagVirtualInput, loadOutputRouting, outputRouting, refreshDevices, setMasterDestination, unflagVirtualInput } = routing;
const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { ui } = await import('../src/workstation/wsState.ts');

const READ = 'GET /api/output-routing';
const WRITE = 'PUT /api/output-routing';
const REFRESH = 'POST /api/devices/refresh';
const CABLE = 'CABLE Input';

/** The routing with the voice going to this device, in this state. */
function routed(device: string, state: string, message = ''): Record<string, unknown> {
  const status = { master: { device, state, message }, monitor: { device: '', state: 'none', message: '' } };
  return { ...samples[READ].data, master_output_device: device, status };
}

beforeEach(async () => {
  resetPage();
  connection.online = true;
  answers[READ] = { data: samples[READ].data };
  answers['GET /api/devices'] = { data: samples['GET /api/devices'].data };
  await loadOutputRouting();
  Object.assign(ui.toast, { visible: false, message: '', variant: 'plain' });
});

test('choosing a virtual input sends its name and says that it streams', async () => {
  answers[WRITE] = { data: routed(CABLE, 'streaming') };
  assert.equal(await setMasterDestination(CABLE), true);
  assert.deepEqual(sentTo(WRITE), [{ master_output_device: CABLE }]);
  assert.equal(outputRouting.masterDevice, CABLE);
  assert.deepEqual([ui.toast.message, ui.toast.variant], [`Streaming the master output into "${CABLE}"`, 'success']);
  answers[WRITE] = { data: routed('', 'none') };
  assert.equal(await setMasterDestination(''), true);
  assert.equal(outputRouting.masterDevice, '');
  assert.match(ui.toast.message, /no longer streams/);
});

test('a virtual input that is gone is no success', async () => {
  answers[WRITE] = { data: routed(CABLE, 'error', 'Device not found') };
  assert.equal(await setMasterDestination(CABLE), false);
  assert.deepEqual([ui.toast.message, ui.toast.variant], [`Could not open "${CABLE}": Device not found`, 'error']);
});

test('a refused or unanswered choice keeps the output in use', async () => {
  answers[WRITE] = { isRefused: true };
  assert.equal(await setMasterDestination(CABLE), false);
  assert.equal(ui.toast.message, `The output was not changed. ${REFUSAL}`);
  answers[WRITE] = { isLost: true };
  assert.equal(await setMasterDestination(CABLE), false);
  assert.match(ui.toast.message, /^The output was not changed\. /);
  assert.equal(ui.toast.variant, 'error');
  assert.equal(outputRouting.masterDevice, '');
});

test('a read sent before a change does not undo it', async () => {
  const release = holdNext(READ);
  const reading = loadOutputRouting();
  answers[WRITE] = { data: routed(CABLE, 'streaming') };
  await setMasterDestination(CABLE);
  release({ data: samples[READ].data });
  assert.equal(await reading, true);
  assert.equal(outputRouting.masterDevice, CABLE);
});

test('a device is marked once as a virtual input, and unmarking the one in use stops it', async () => {
  answers[WRITE] = { data: { ...routed('', 'none'), user_virtual_outputs: ['Line'] } };
  assert.equal(await flagVirtualInput('Line', false), true);
  await flagVirtualInput('Line', false);
  assert.deepEqual(sentTo(WRITE), [{ user_virtual_outputs: ['Line'] }, { user_virtual_outputs: ['Line'] }]);
  answers[WRITE] = { data: { ...routed('Line', 'streaming'), user_virtual_outputs: ['Line'] } };
  await flagVirtualInput('Line', true);
  assert.deepEqual(sentTo(WRITE).at(-1), { master_output_device: 'Line' });
  await unflagVirtualInput('Line');
  assert.deepEqual(sentTo(WRITE).at(-1), { user_virtual_outputs: [], master_output_device: '' });
});

test('reading the devices again shows the new lists and the routing after it', async () => {
  const plugged = { index: 9, name: 'New headset' };
  audioDevices.inputDevices = [];
  const lists = { ...samples[REFRESH].data, inputs: [plugged] };
  answers[REFRESH] = { data: lists };
  answers['GET /api/devices'] = { data: lists };
  answers[READ] = { data: routed(CABLE, 'streaming') };
  assert.equal(await refreshDevices(), true);
  assert.deepEqual(audioDevices.inputDevices.map(({ name }) => name), ['New headset']);
  assert.equal(outputRouting.masterDevice, CABLE);
  assert.deepEqual([ui.toast.message, ui.toast.variant], ['Device list refreshed', 'success']);
});

test('a refresh whose lists cannot be read afterwards is no success', async () => {
  answers[REFRESH] = { data: samples[REFRESH].data };
  answers[READ] = { isLost: true };
  assert.equal(await refreshDevices(), false);
  assert.deepEqual([ui.toast.message, ui.toast.variant], ['The device list was refreshed only in part. Try it again.', 'error']);
});

test('a refused or unanswered refresh keeps the lists and says why', async () => {
  const kept = [{ index: 1, name: 'Shure MV7' }];
  audioDevices.inputDevices = kept;
  answers[REFRESH] = { isRefused: true };
  assert.equal(await refreshDevices(), false);
  assert.equal(ui.toast.message, `The device list was not refreshed. ${REFUSAL}`);
  answers[REFRESH] = { isLost: true };
  assert.equal(await refreshDevices(), false);
  assert.match(ui.toast.message, /^The device list was not refreshed\. /);
  assert.deepEqual(audioDevices.inputDevices.map(({ name }) => name), ['Shure MV7']);
});
