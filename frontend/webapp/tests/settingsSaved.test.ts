// What OK of the Settings page saves: the global values, and a chosen setup after them.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, samples, sentTo, settle, writes } from './appHarness.ts';

const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { globalState, nodeStates } = await import('../src/workstation/wsState.ts');
const { saveSettings } = await import('../src/workstation/settingsApply.ts');
const { discardSettings, enterSettings } = await import('../src/workstation/settingsSession.ts');
const { onSelectGlobalMic, onSelectProfile, selectGlobalMode, setSettingsDraftBuffer } = await import('../src/workstation/settingsEdit.ts');
const defaults = await import('../src/constants/pipelineDefaults.ts');

/** Press OK on a page where `choose` changed something. */
async function saveWith(choose: () => void): Promise<void> {
  enterSettings();
  choose();
  saveSettings();
  await settle();
}

beforeEach(async () => {
  discardSettings();
  await settle();
  resetPage();
  connection.online = true;
  audioDevices.inputDevices = samples['GET /api/devices'].data.inputs as typeof audioDevices.inputDevices;
  for (const key of ['GET /api/devices', 'GET /api/output-routing']) answers[key] = { data: samples[key].data };
  Object.assign(nodeStates, defaults.createDefaultNodeStates());
  Object.assign(globalState, defaults.createDefaultGlobalState(), { mic: 'Shure MV7' });
});

test('without a new setup only the global values are saved', async () => {
  await saveWith(() => {
    selectGlobalMode('adv');
    onSelectGlobalMic('Legacy Headset Mic');
  });
  assert.deepEqual(writes(), [{
    method: 'PUT',
    path: '/api/global',
    body: { app_mode: 'adv', mic: 'Legacy Headset Mic', input_device_index: 2, phones: '', buffer: 480 },
  }]);
});

test('a setup comes after a new level of detail, because its filters work in Basic', async () => {
  const settings = { global: { app_mode: 'adv', usage_profile: 'meetings' }, nodes: { gate: { params: { thresh: -36 }, mode: 'basic' } } };
  answers['POST /api/profiles/apply'] = { data: { settings } };
  await saveWith(() => {
    selectGlobalMode('adv');
    onSelectProfile('meetings');
  });
  assert.deepEqual(writes().map(({ path }) => path), ['/api/global', '/api/profiles/apply']);
  assert.deepEqual([globalState.appMode, nodeStates.gate.mode, nodeStates.gate.thresh], ['adv', 'basic', -36]);
});

test('a level of detail that was not changed leaves every node on its own, and is not sent', async () => {
  nodeStates.gate.mode = 'adv';
  await saveWith(() => setSettingsDraftBuffer('256'));
  const [sent] = sentTo('PUT /api/global');
  assert.equal(sent.buffer, 256);
  assert.equal('app_mode' in sent, false, 'the app would give it to every node');
  assert.deepEqual([nodeStates.gate.mode, nodeStates.comp.mode], ['adv', 'basic']);
});

test('a changed level of detail goes to every node', async () => {
  nodeStates.gate.mode = 'adv';
  for (const mode of ['adv', 'basic'] as const) {
    await saveWith(() => selectGlobalMode(mode));
    assert.equal(sentTo('PUT /api/global').at(-1)?.app_mode, mode);
    assert.deepEqual(new Set(Object.values(nodeStates).map((node) => node.mode)), new Set([mode]));
  }
});
