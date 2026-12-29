// The first-start question, the settings notice, Cancel after a new microphone and the room calibration.
import assert from 'node:assert/strict';
import { afterEach, beforeEach, test } from 'node:test';
import { nextTick } from 'vue';
import { answers, holdNext, REFUSAL, requests, resetPage, sentTo, settle, writes } from './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const { default: RaProfilePicker } = await import('../src/components/RaProfilePicker.vue');
const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { globalState, nodeStates, popup, ui } = await import('../src/workstation/wsState.ts');
const { profileStore } = await import('../src/workstation/profileList.ts');
const { askOnFirstStart, skipProfiles } = await import('../src/workstation/profilesStore.ts');
const { engineHealth } = await import('../src/workstation/statePoll.ts');
const { outputRouting } = await import('../src/workstation/wsOutputRouting.ts');
const { showSettingsNotice } = await import('../src/workstation/settingsNotice.ts');
const { cancelNodePopup, openNodePopup } = await import('../src/workstation/wsPopup.ts');
const { handleInputMicChange } = await import('../src/workstation/micInputDialog.ts');
const { syncGlobalSettings } = await import('../src/workstation/settingsSave.ts');
const { calibrateGateRoomFloor, calibration } = await import('../src/workstation/gateCalibration.ts');
const realTimeout = window.setTimeout;

beforeEach(() => {
  resetPage();
  connection.online = true;
  profileStore.open = false;
  profileStore.current = '';
});

afterEach(() => {
  window.setTimeout = realTimeout;
});

test('the first-start question is asked until it is answered, and closing it counts as skipped', async () => {
  answers['GET /api/profiles'] = { data: { profiles: [], current: '' } };
  assert.equal(await askOnFirstStart(), true);
  assert.equal(profileStore.open, true);
  assert.equal(await skipProfiles(), true);
  assert.deepEqual(writes().map((request) => [request.path, request.body]), [['/api/profiles/apply', { profile: 'skipped' }]]);
  answers['GET /api/profiles'] = { data: { profiles: [], current: 'skipped' } };
  requests.length = 0;
  assert.equal(await askOnFirstStart(), false);
  assert.equal(profileStore.open, false);
  assert.equal(await skipProfiles(), true);
  assert.deepEqual(writes(), [], 'an answered question is not answered again');
});

test('the question is not asked while the app does not answer', async () => {
  answers['GET /api/profiles'] = { isRefused: true };
  assert.equal(await askOnFirstStart(), false);
  assert.equal(profileStore.open, false);
});

test('a settings notice is shown once, a new one again, and always without storage', async () => {
  const stored = new Map<string, string>();
  const storage = { getItem: (key: string) => stored.get(key) ?? null, setItem: (key: string, value: string) => stored.set(key, value) };
  Object.assign(window, { localStorage: storage });
  answers['GET /api/settings'] = { data: { settings_status: { notice: 'Your settings were updated.' } } };
  assert.equal(await showSettingsNotice(), true);
  assert.deepEqual([ui.toast.message, ui.toast.variant], ['Your settings were updated.', 'plain']);
  assert.equal(await showSettingsNotice(), false);
  answers['GET /api/settings'] = { data: { settings_status: { notice: 'From a newer version.' } } };
  assert.equal(await showSettingsNotice(), true);
  Object.assign(window, { localStorage: undefined });
  assert.equal(await showSettingsNotice(), true);
  answers['GET /api/settings'] = { data: { settings_status: {} } };
  assert.equal(await showSettingsNotice(), false);
});

test('Cancel in Mic Input puts the microphone and the buffer size back', async () => {
  audioDevices.inputDevices = [{ name: 'Old mic', index: 1 }, { name: 'New mic', index: 2 }];
  globalState.mic = 'Old mic';
  globalState.buffer = '256';
  nodeStates.input.dev = 'Old mic';
  ui.justDraggedNode = false;
  openNodePopup('input');
  handleInputMicChange('New mic');
  globalState.buffer = '512'; // the server answers a new microphone with its own buffer size
  await settle();
  requests.length = 0;
  cancelNodePopup();
  await settle();
  assert.deepEqual([globalState.mic, globalState.buffer, nodeStates.input.dev], ['Old mic', '256', 'Old mic']);
  const [saved] = writes().filter((request) => request.path === '/api/global');
  assert.deepEqual([saved.body?.mic, saved.body?.input_device_index, saved.body?.buffer], ['Old mic', 1, 256]);
  assert.equal(popup.nodeType, null);
});

test('Cancel after going back to the first microphone also puts the buffer size back', async () => {
  audioDevices.inputDevices = [{ name: 'Old mic', index: 1 }, { name: 'New mic', index: 2 }];
  Object.assign(globalState, { mic: 'Old mic', buffer: '256' });
  nodeStates.input.dev = 'Old mic';
  openNodePopup('input');
  handleInputMicChange('New mic');
  handleInputMicChange('Old mic');
  globalState.buffer = '512'; // each microphone brings its own buffer size, also the first one
  await settle();
  requests.length = 0;
  cancelNodePopup();
  await settle();
  assert.deepEqual([globalState.mic, globalState.buffer], ['Old mic', '256']);
  const saved = writes().filter((request) => request.path === '/api/global').map((request) => request.body);
  assert.deepEqual(saved, [{ mic: 'Old mic', input_device_index: 1, buffer: 256 }]);
});

test('Cancel in Mic Input without another microphone saves no global setting', async () => {
  Object.assign(globalState, { mic: 'Old mic', buffer: '256' });
  nodeStates.input.dev = 'Old mic';
  openNodePopup('input');
  globalState.buffer = '512'; // Settings or the app changed it meanwhile
  cancelNodePopup();
  await settle();
  assert.equal(globalState.buffer, '512');
  assert.equal(writes().some((request) => request.path === '/api/global'), false);
});

test('a room calibration takes the measured thresholds to the gate and to its open dialog', async () => {
  window.setTimeout = ((run: () => void) => setImmediate(run)) as unknown as typeof window.setTimeout; // no real wait
  const answerAs = (result: string, thresh: number) => ({ data: { params: { thresh }, telemetry: { custom_metrics: { calibration_result: result } } } });
  answers['GET /api/nodes/gate'] = answerAs('DONE', -52);
  openNodePopup('gate');
  const answer = holdNext('GET /api/nodes/gate');
  const before = [nodeStates.gate.thresh, nodeStates.gate.closeThresh].map((level) => Number(level).toFixed(1).replace('-', '−'));
  const calibrated = calibrateGateRoomFloor();
  await settle();
  answer(answerAs('RUNNING', -48)); // the audio is late: the old level is no result
  assert.equal(await calibrated, true);
  assert.deepEqual([nodeStates.gate.thresh, nodeStates.gate.closeThresh], [-52, -58]);
  assert.deepEqual([popup.tempState?.thresh, popup.tempState?.closeThresh], [-52, -58]);
  assert.equal(ui.toast.message, `Room measured. The gate now opens at −52.0 dB (before ${before[0]}) and closes at −58.0 dB (before ${before[1]}).`);
  assert.equal(calibration.calibrating, false);
  cancelNodePopup();
});

test('a room calibration without a result says so and keeps the old levels', async () => {
  window.setTimeout = ((run: () => void) => setImmediate(run)) as unknown as typeof window.setTimeout; // no real wait
  const kept = nodeStates.gate.thresh;
  const wayOut: Array<[string, RegExp]> = [['CANCELLED', /switched off or set up anew/], ['SILENT', /not muted/], ['UNSTEADY', /Stay quiet/], ['RUNNING', /did not finish/]];
  for (const [result, reason] of wayOut) {
    answers['GET /api/nodes/gate'] = { data: { params: { thresh: -30 }, telemetry: { custom_metrics: { calibration_result: result } } } };
    assert.equal(await calibrateGateRoomFloor(), false);
    assert.match(ui.toast.message, reason);
    assert.equal(nodeStates.gate.thresh, kept);
    assert.equal(calibration.calibrating, false);
  }
});

test('a room calibration that cannot run says so', async () => {
  answers['POST /api/nodes/gate/calibrate'] = { isRefused: true };
  assert.equal(await calibrateGateRoomFloor(), false);
  assert.equal(ui.toast.message, `The room was not measured. ${REFUSAL}`);
  globalThis.fetch = (async () => Promise.reject(new TypeError('Failed to fetch'))) as typeof fetch;
  assert.equal(await calibrateGateRoomFloor(), false);
  assert.equal(ui.toast.message, 'The room was not measured. The app does not answer.');
  connection.online = false;
  assert.equal(await calibrateGateRoomFloor(), false);
  assert.match(ui.toast.message, /^The app is not running\. Start it to measure the room\.$/);
  assert.equal(calibration.calibrating, false);
});

/** The Mic Input dialog open on the old microphone, with a new one beside it. */
function openMicDialog(): void {
  audioDevices.inputDevices = [{ name: 'Old mic', index: 1 }, { name: 'New mic', index: 2 }];
  Object.assign(globalState, { mic: 'Old mic', buffer: '256', gameWarning: true });
  nodeStates.input.dev = 'Old mic';
  openNodePopup('input');
}
const savedMics = (): unknown[] => sentTo('PUT /api/global').map((body) => body.mic);

test('Cancel while the app still switches the microphone is sent after it and wins', async () => {
  openMicDialog();
  const answer = holdNext('PUT /api/global');
  handleInputMicChange('New mic');
  cancelNodePopup();
  await settle();
  assert.deepEqual(savedMics(), ['New mic'], 'the old microphone waits for the first answer');
  answer({ data: { engine_config: { buffer_size: 512 } } });
  await settle();
  assert.deepEqual(savedMics(), ['New mic', 'Old mic']);
  assert.deepEqual([globalState.mic, globalState.buffer, nodeStates.input.dev], ['Old mic', '256', 'Old mic']);
});

test('a refused Cancel shows the microphone and the buffer size that are really in use', async () => {
  openMicDialog();
  const answer = holdNext('PUT /api/global');
  handleInputMicChange('New mic');
  cancelNodePopup();
  answers['PUT /api/global'] = { isRefused: true };
  answer({ data: { engine_config: { buffer_size: 512 } } });
  await settle();
  assert.deepEqual([globalState.mic, globalState.buffer, nodeStates.input.dev], ['New mic', '512', 'New mic']);
});

for (const failure of [{ isRefused: true }, { isLost: true }]) {
  test(`a microphone that is ${failure.isLost ? 'not answered' : 'refused'} stays neither on the card nor in the dialog`, async () => {
    openMicDialog();
    answers['PUT /api/global'] = failure;
    handleInputMicChange('New mic');
    await settle();
    assert.deepEqual([globalState.mic, nodeStates.input.dev, popup.tempState?.dev], ['Old mic', 'Old mic', 'Old mic']);
    assert.equal(ui.toast.variant, 'error');
    assert.equal(sentTo('PUT /api/nodes/input').length, 0, 'the node is not told of it either');
    cancelNodePopup();
    await settle();
  });
}

test('a new microphone says which buffer size it brought', async () => {
  openMicDialog();
  answers['PUT /api/global'] = { data: { engine_config: { buffer_size: 512 } } };
  handleInputMicChange('New mic');
  await settle();
  assert.equal(globalState.buffer, '512');
  assert.equal(ui.toast.message, 'Microphone switched. The buffer size is now 512 samples.');
  cancelNodePopup();
  await settle();
});

test('a refused game warning goes back', async () => {
  globalState.gameWarning = true;
  answers['PUT /api/global'] = { isRefused: true };
  void syncGlobalSettings({ game_warning: false });
  assert.equal(globalState.gameWarning, false, 'it shows at once');
  await settle();
  assert.equal(globalState.gameWarning, true);
});

test('the question about earbuds stands beside the buttons, where nothing cuts it off', async () => {
  const care = { id: 'care', title: 'Calls', text: 'Gentle.', asks_for_earbuds: true };
  Object.assign(profileStore, { open: true, profiles: [care] });
  const { page, unmount } = mountComponent(RaProfilePicker);
  page.find('#ra-card-profile-care').fire('click');
  await nextTick();
  assert.equal(page.find('.ra-modal__footer').findAll('#ra-chk-profile-earbuds').length, 1);
  unmount();
  Object.assign(profileStore, { open: false, profiles: [] });
});

test('the answered question says that others need a virtual input, and the delay once one is streaming', async () => {
  const calls = { id: 'calls', title: 'Calls', text: 'Gentle.', asks_for_earbuds: false };
  Object.assign(profileStore, { open: true, profiles: [calls], current: 'calls' });
  const { page, unmount } = mountComponent(RaProfilePicker);
  const hint = (): string => page.find('.ra-modal__body').find('.ra-hint').textContent.trim();
  page.find('#ra-card-profile-calls').fire('click');
  for (const [state, voiceDelayMs, expected] of [
    ['', 0, /^So that others hear it, open Virtual Output/], ['missing', 80, /^So that others hear it/],
    ['streaming', 80, /^Your voice now comes 80 ms later/], ['streaming', 0, /^Your answer sets up everything/],
  ] as [string, number, RegExp][]) {
    outputRouting.master = state ? ({ state } as never) : null;
    engineHealth.voiceDelayMs = voiceDelayMs;
    await nextTick();
    assert.match(hint(), expected, `${state} ${voiceDelayMs}`);
  }
  unmount();
  outputRouting.master = null;
  engineHealth.voiceDelayMs = 0;
  Object.assign(profileStore, { open: false, profiles: [], current: '' });
});

test('the question names the microphone that only delivers telephone quality', async () => {
  const mic = globalState.mic;
  audioDevices.inputDevices = [{ name: 'Desk mic', rates: [48000] }, { name: 'Earbuds', rates: [16000] }] as never;
  Object.assign(profileStore, { open: true, profiles: [] });
  const { page, unmount } = mountComponent(RaProfilePicker);
  globalState.mic = 'Earbuds';
  await nextTick();
  assert.match(page.find('#ra-profile-mic-hint').textContent, /Your microphone Earbuds only delivers telephone quality.*another one in Settings/);
  globalState.mic = 'Desk mic';
  await nextTick();
  assert.equal(page.findAll('#ra-profile-mic-hint').length, 0);
  unmount();
  audioDevices.inputDevices = [];
  globalState.mic = mic;
  profileStore.open = false;
});
