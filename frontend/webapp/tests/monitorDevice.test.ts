// Which output of the browser the live monitor plays on: missing, renamed and equal devices (KD-006).
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, samples, settle } from './appHarness.ts';
import { playerCalls, playerFaults } from './fakePlayers.ts';

/** One device as the browser lists it. */
interface ListedDevice {
  kind: string;
  deviceId: string;
  label: string;
}

/** The browser's devices; a test sets the list. */
class FakeMediaDevices extends EventTarget {
  listed: ListedDevice[] = [];
  /** The names that show once the page may use the microphone. */
  afterGrant: ListedDevice[] | null = null;
  tracksStopped = 0;

  async enumerateDevices(): Promise<ListedDevice[]> {
    return this.listed;
  }

  async getUserMedia(): Promise<object> {
    if (!this.afterGrant) throw new Error('NotAllowedError');
    this.listed = this.afterGrant;
    return { getTracks: () => [{ stop: () => { this.tracksStopped += 1; } }] };
  }
}

const media = new FakeMediaDevices();
Object.defineProperty(globalThis, 'navigator', { value: { mediaDevices: media }, configurable: true });
Object.assign(globalThis, { AudioContext: class { setSinkId(): void {} } });

const { applyMonitorOutput, grantMonitorOutputLabels, initMonitorOutputWatcher, monitorOutput } = await import('../src/workstation/wsMonitorOutput.ts');
const { applyReplacedSettings } = await import('../src/workstation/applyReplacedSettings.ts');
const { loadOutputRouting } = await import('../src/workstation/wsOutputRouting.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { globalState, ui } = await import('../src/workstation/wsState.ts');
const { player } = await import('../src/workstation/wsTransport.ts');

/** An output of the browser. */
const output = (deviceId: string, label: string): ListedDevice => ({ kind: 'audiooutput', deviceId, label });
const HEADSET = output('id-headset', 'Headset');
const SPEAKERS = output('id-speakers', 'Speakers');

/** Lets the devices change and the page follow. */
async function plug(...listed: ListedDevice[]): Promise<void> {
  media.listed = listed;
  media.dispatchEvent(new Event('devicechange'));
  for (let turn = 0; turn < 5; turn++) await new Promise((done) => { setImmediate(done); });
}

/** Forgets the message shown last. */
function clearToast(): void {
  Object.assign(ui.toast, { visible: false, message: '', variant: 'plain' });
}

beforeEach(async () => {
  resetPage();
  connection.online = true;
  media.listed = [output('default', 'Default - Speakers'), HEADSET, SPEAKERS, { kind: 'audioinput', deviceId: 'id-mic', label: 'Headset' }];
  media.afterGrant = null;
  media.tracksStopped = 0;
  answers['GET /api/output-routing'] = { data: samples['GET /api/output-routing'].data };
  await loadOutputRouting();
  await applyMonitorOutput('');
  playerCalls.length = 0;
  clearToast();
});

test('the monitor plays on the output with the chosen name', async () => {
  assert.equal(monitorOutput.routingSupported, true);
  assert.deepEqual(monitorOutput.devices.map(({ label }) => label), ['Headset', 'Speakers'], 'no microphones and no system aliases');
  assert.equal(await applyMonitorOutput('Headset'), true);
  await applyMonitorOutput('');
  assert.deepEqual(playerCalls, ['sink id-headset', 'sink default']);
  assert.equal(ui.toast.visible, false);
});

test('a missing device plays on the default output and is told once', async () => {
  await applyMonitorOutput('Old headphones');
  assert.deepEqual(playerCalls, ['sink default']);
  assert.equal(ui.toast.message, '"Old headphones" not found. You hear yourself through the speakers Windows is using.');
  assert.equal(ui.toast.variant, 'error');
  assert.equal(monitorOutput.missingLabel, 'Old headphones');
  clearToast();
  await applyMonitorOutput('Old headphones');
  assert.equal(ui.toast.visible, false);
  await applyMonitorOutput('Other headphones');
  assert.match(ui.toast.message, /"Other headphones" not found/);
});

test('a device that is plugged in again is used again, and a second loss is told', async () => {
  const stopWatching = initMonitorOutputWatcher();
  globalState.phones = 'Headset';
  await plug(SPEAKERS);
  assert.match(ui.toast.message, /"Headset" not found/);
  await plug(SPEAKERS, HEADSET);
  assert.equal(monitorOutput.missingLabel, '');
  assert.deepEqual(playerCalls, ['sink default', 'sink id-headset']);
  clearToast();
  await plug(SPEAKERS);
  assert.match(ui.toast.message, /"Headset" not found/);
  stopWatching();
  playerCalls.length = 0;
  await plug(HEADSET);
  assert.deepEqual(playerCalls, [], 'a closed page follows no device');
});

test('an output that is there but cannot be opened is told, and the default one plays', async () => {
  const stopWatching = initMonitorOutputWatcher();
  playerFaults.badSink = 'id-headset';
  assert.equal(await applyMonitorOutput('Headset'), false);
  assert.equal(player.getOutputDevice(), '');
  assert.equal(ui.toast.message, 'Could not open the chosen device. You hear yourself through the speakers Windows is using.');
  assert.equal(ui.toast.variant, 'error');
  assert.equal(monitorOutput.missingLabel, '', 'the device is not missing');
  clearToast();
  playerFaults.badSink = '';
  assert.equal(await applyMonitorOutput('Headset'), true);
  assert.equal(player.getOutputDevice(), 'id-headset');
  assert.equal(ui.toast.visible, false);
  stopWatching();
});

test('two outputs with one name can be told apart', async () => {
  media.listed = [output('id-a', 'Monitor'), output('id-b', 'Monitor'), output('id-c', 'Monitor (2)'), output('id-d', 'Monitor')];
  await applyMonitorOutput('Monitor (3)');
  assert.deepEqual(
    monitorOutput.devices.map(({ deviceId, label }) => [deviceId, label]),
    [['id-a', 'Monitor'], ['id-b', 'Monitor (3)'], ['id-c', 'Monitor (2)'], ['id-d', 'Monitor (4)']],
  );
  assert.deepEqual(playerCalls, ['sink id-b']);
});

test('hidden names say where they can be shown, and show after access was given', async () => {
  media.listed = [output('', '')];
  globalState.phones = 'Headset';
  await applyMonitorOutput('Headset');
  assert.equal(monitorOutput.labelsHidden, true);
  assert.match(ui.toast.message, /Show device names/);
  assert.equal(await grantMonitorOutputLabels(), false, 'access was not given');
  assert.match(ui.toast.message, /still hidden/);
  media.afterGrant = [HEADSET];
  assert.equal(await grantMonitorOutputLabels(), true);
  assert.equal(media.tracksStopped, 1, 'the microphone is let go at once');
  assert.equal(playerCalls.at(-1), 'sink id-headset');
});

test('while the app plays the monitor itself the browser output is left alone', async () => {
  answers['GET /api/output-routing'] = { data: { ...samples['GET /api/output-routing'].data, monitor_output_target: 'hardware' } };
  await loadOutputRouting();
  assert.equal(await applyMonitorOutput('Old headphones'), false);
  assert.deepEqual(playerCalls, []);
  assert.equal(ui.toast.visible, false);
});

/** New settings with this monitor device, from an app that plays the monitor itself or lets the page do it. */
async function replaceSettings(target: 'browser' | 'hardware', device: string): Promise<void> {
  const routing = samples['GET /api/output-routing'].data;
  answers['GET /api/output-routing'] = { data: { ...routing, monitor_output_target: target, monitor_device_name: device } };
  await applyReplacedSettings({ settings: { global: { monitor_output_target: target, monitor_device_name: device } } });
  await settle();
}

test('new settings are judged with their own route of the monitor, not the old one', async () => {
  await replaceSettings('hardware', 'Mock Desk Speakers');
  assert.equal(ui.toast.message, '', 'a device of the app is not looked for in the browser');
  assert.deepEqual(playerCalls.filter((call) => call.startsWith('sink')), []);
  await replaceSettings('browser', 'Headset');
  assert.deepEqual(playerCalls.filter((call) => call.startsWith('sink')), ['sink id-headset']);
});
