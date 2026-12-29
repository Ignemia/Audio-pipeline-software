// What OK and Cancel of the settings page send, also when the values changed while the page was open.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdNext, requests, resetPage, samples, sentTo, settle, writes } from './appHarness.ts';

const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { globalState, popup } = await import('../src/workstation/wsState.ts');
const { syncGlobalSettings } = await import('../src/workstation/settingsSave.ts');
const { engineHealth, loadInitialState, pollServerState } = await import('../src/workstation/statePoll.ts');
const { askForUsage } = await import('../src/workstation/profilesStore.ts');
const { discardSettings, enterSettings, saveSettings } = await import('../src/workstation/settingsSession.ts');
const { voiceDelayText } = await import('../src/workstation/statusBarTexts.ts');
const { onSelectGlobalMic, onSelectGlobalOverarching, setGameWarning, settingsDraft } = await import('../src/workstation/settingsEdit.ts');
const { loadOutputRouting } = await import('../src/workstation/wsOutputRouting.ts');
const { applyProfile } = await import('../src/workstation/profilesStore.ts');
const { importSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');

const MICS = [{ name: 'Old mic', index: 1 }, { name: 'New mic', index: 2 }];
const settingsWith = (mic: string): Record<string, unknown> => ({ global: { input_device_name: mic } });

/** Press OK and return the bodies of the saved global settings. */
async function okBodies(): Promise<Record<string, unknown>[]> {
  requests.length = 0;
  saveSettings();
  await settle();
  return writes().filter((request) => request.path === '/api/global').map((request) => request.body ?? {});
}

beforeEach(async () => {
  discardSettings();
  await settle();
  resetPage();
  connection.online = true;
  audioDevices.inputDevices = MICS;
  globalState.mic = 'Old mic';
  globalState.gameWarning = true;
  answers['GET /api/devices'] = { data: { inputs: MICS } };
});

test('OK after another view saves the microphone that is in use now', async () => {
  enterSettings();
  globalState.mic = 'New mic';
  enterSettings();
  const [sent] = await okBodies();
  assert.equal(sent.mic, 'New mic');
  assert.equal(sent.input_device_index, 2);
});

test('OK after the app restarted keeps the settings of the new process', async () => {
  answers['GET /api/state'] = { data: { instance: 1, settings: settingsWith('Old mic') } };
  await loadInitialState();
  enterSettings();
  answers['GET /api/state'] = { data: { instance: 2, settings: settingsWith('New mic') } };
  await pollServerState();
  await settle();
  const [sent] = await okBodies();
  assert.equal(sent.mic, 'New mic');
});

test('OK keeps a saved microphone that is not connected', async () => {
  answers['GET /api/state'] = { data: { settings: settingsWith('USB Headset') } };
  await loadInitialState();
  enterSettings();
  const [sent] = await okBodies();
  assert.equal(sent.mic, 'USB Headset');
  assert.equal('input_device_index' in sent, false, 'it has no number while it is away');
});

test('a restart whose settings cannot be read leaves the microphone', async () => {
  answers['GET /api/state'] = { data: { instance: 11, settings: settingsWith('New mic') } };
  await loadInitialState();
  const release = holdNext('GET /api/state');
  const polled = pollServerState();
  answers['GET /api/state'] = { isLost: true };
  release({ data: { instance: 12 } });
  await polled;
  assert.equal(globalState.mic, 'New mic');
});

/** The app or this page plays the monitor, on the device saved under this name. */
async function loadMonitor(target: 'browser' | 'hardware', device: string): Promise<void> {
  const route = { monitor_output_target: target, monitor_device_name: device };
  const routing = { ...samples['GET /api/output-routing'].data, ...route };
  answers['GET /api/output-routing'] = { data: routing };
  answers['PUT /api/output-routing'] = { data: routing };
  answers['GET /api/state'] = { data: { settings: { global: route } } };
  await loadOutputRouting();
  await loadInitialState();
}

test('the default device of the app stays chosen after a reload', async () => {
  globalState.phones = 'Headset';
  await loadMonitor('hardware', '');
  enterSettings();
  assert.deepEqual({ ...settingsDraft.monitorChoice }, { target: 'hardware', device: '' });
  const [sent] = await okBodies();
  assert.equal(sent.phones, '');
  assert.deepEqual(sentTo('PUT /api/output-routing'), [{ monitor_output_target: 'hardware', monitor_device_name: '' }]);
});

test('the default output of the page stays chosen after a reload', async () => {
  globalState.phones = 'Headset';
  await loadMonitor('browser', '');
  enterSettings();
  assert.deepEqual({ ...settingsDraft.monitorChoice }, { target: 'browser', device: '' });
  const [sent] = await okBodies();
  assert.equal(sent.phones, '');
});

test('OK after an import saves the imported microphone', async () => {
  answers['POST /api/settings/import'] = { data: { report: {}, settings: settingsWith('New mic') } };
  enterSettings();
  const file = { size: 2, text: async () => '{}' } as unknown as File;
  assert.equal(await importSettingsFile(file), true);
  const [sent] = await okBodies();
  assert.equal(sent.mic, 'New mic');
});

test('OK after a profile was applied saves the profile values', async () => {
  answers['POST /api/profiles/apply'] = { data: { settings: settingsWith('New mic') } };
  enterSettings();
  assert.equal(await applyProfile('gaming', false), true);
  const [sent] = await okBodies();
  assert.equal(sent.mic, 'New mic');
});

test('asking what the app is used for keeps the unsaved changes', async () => {
  enterSettings();
  onSelectGlobalMic('New mic');
  askForUsage();
  await settle();
  enterSettings();
  const [sent] = await okBodies();
  assert.equal(sent.mic, 'New mic');
});

test('Cancel sends and changes nothing', async () => {
  enterSettings();
  const before = { ...globalState };
  setGameWarning(false);
  onSelectGlobalMic('New mic');
  onSelectGlobalOverarching('far_quiet');
  requests.length = 0;
  discardSettings();
  await settle();
  assert.deepEqual(writes(), []);
  assert.deepEqual({ ...globalState }, before);
  enterSettings();
  const [sent] = await okBodies();
  assert.equal(sent.mic, 'Old mic');
});

test('OK sends the game warning once, and only when it was touched', async () => {
  enterSettings();
  requests.length = 0;
  setGameWarning(false);
  await settle();
  assert.deepEqual(writes(), []);
  const touched = await okBodies();
  assert.deepEqual(touched.filter((body) => 'game_warning' in body).map((body) => body.game_warning), [false]);
  enterSettings();
  const untouched = await okBodies();
  assert.equal(untouched.some((body) => 'game_warning' in body), false);
});

test('the game warning tick of a cancelled page is not sent later', async () => {
  enterSettings();
  setGameWarning(false);
  discardSettings();
  enterSettings();
  const sent = await okBodies();
  assert.equal(sent.some((body) => 'game_warning' in body), false);
  assert.equal(globalState.gameWarning, true);
});

test('loading the state leaves an open node dialog on its tab', async () => {
  answers['GET /api/state'] = { data: { settings: { global: { app_mode: 'basic' } } } };
  popup.nodeType = 'gate';
  popup.configMode = 'adv';
  await loadInitialState();
  assert.equal(popup.configMode, 'adv');
  popup.nodeType = null;
  await loadInitialState();
  assert.equal(popup.configMode, 'basic');
});

test('the total delay is taken over, and is unknown while no sound runs', async () => {
  answers['GET /api/state'] = { data: { voice_delay_ms: 98.6 } };
  await pollServerState();
  assert.equal(voiceDelayText(engineHealth.voiceDelayMs), '99 ms');
  answers['GET /api/state'] = { data: { voice_delay_ms: 0 } };
  await pollServerState();
  assert.equal(voiceDelayText(engineHealth.voiceDelayMs), '—');
});

test('a state asked for before the game warning tick changed does not put the old one back', async () => {
  const older = { data: { settings: { global: { game_warning: true } } } };
  for (const isSaved of [true, false]) {
    globalState.gameWarning = true;
    const release = holdNext('GET /api/state');
    const polled = pollServerState();
    const answerSave = isSaved ? null : holdNext('PUT /api/global');
    const saved = syncGlobalSettings({ game_warning: false });
    if (!answerSave) await saved;
    release(older);
    await polled;
    assert.equal(globalState.gameWarning, false, isSaved ? 'saved meanwhile' : 'still waiting');
    answerSave?.();
    await saved;
  }
  answers['GET /api/state'] = older;
  await pollServerState();
  assert.equal(globalState.gameWarning, true, 'a later question counts again');
});
