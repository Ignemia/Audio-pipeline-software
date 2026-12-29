// OK in a node dialog or in Settings that the app refuses or never answers: the page says why.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdNext, REFUSAL, resetPage, sentTo, settle } from './appHarness.ts';

const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { globalState, nodeStates, popup, ui } = await import('../src/workstation/wsState.ts');
const { saveSettings } = await import('../src/workstation/settingsApply.ts');
const { discardSettings, enterSettings } = await import('../src/workstation/settingsSession.ts');
const { onSelectGlobalMic, onSelectProfile, selectGlobalMode, settingsDraft } = await import('../src/workstation/settingsEdit.ts');
const { loadInitialState } = await import('../src/workstation/statePoll.ts');
const { setNodeBypassed } = await import('../src/workstation/wsGraph.ts');
const { applyNodePopup, cancelNodePopup, openNodePopup } = await import('../src/workstation/wsPopup.ts');

const { createDefaultGlobalState, createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');

const NO_ANSWER = 'The app does not answer. Your change was not saved.';

/** Every OK: what is pressed, the request that carries the change, and how a refusal is told. */
const OKS: Array<{ name: string; request: string; told: string; lost?: string; press: () => void }> = [
  {
    name: 'a node dialog',
    request: 'PUT /api/nodes/gate',
    told: `Noise Gate was not changed. ${REFUSAL}`,
    press: () => {
      openNodePopup('gate');
      popup.tempState!.thresh = -33;
      applyNodePopup();
    },
  },
  {
    name: 'the microphone dialog',
    request: 'PUT /api/global',
    told: `The setting was not saved. ${REFUSAL}`,
    press: () => {
      openNodePopup('input');
      popup.tempState!.dev = 'New mic';
      applyNodePopup();
    },
  },
  {
    name: 'Settings',
    request: 'PUT /api/global',
    told: `The setting was not saved. ${REFUSAL}`,
    press: () => {
      enterSettings();
      onSelectGlobalMic('New mic');
      saveSettings();
    },
  },
  {
    name: 'Settings with a setup',
    request: 'POST /api/profiles/apply',
    told: REFUSAL,
    lost: 'The profile could not be applied. The app does not answer.',
    press: () => {
      enterSettings();
      onSelectProfile('far_quiet');
      saveSettings();
    },
  },
];

beforeEach(async () => {
  discardSettings();
  await settle();
  resetPage();
  connection.online = true;
  Object.assign(globalState, createDefaultGlobalState(), { mic: 'Old mic' });
  Object.assign(nodeStates, createDefaultNodeStates());
  Object.assign(nodeStates.input, { dev: 'Old mic', mode: 'basic' });
  audioDevices.inputDevices = [{ name: 'Old mic', index: 1, host_api: 'Windows WASAPI' }, { name: 'New mic', index: 2 }];
  Object.assign(ui.toast, { visible: false, message: '', variant: 'plain' });
});

/** Everything of the settings the page shows. */
const shownPage = (): unknown => JSON.parse(JSON.stringify({ globalState, nodeStates }));

for (const { name, request, told, lost = NO_ANSWER, press } of OKS) {
  test(`OK in ${name} that the app refuses tells its reason and brings the old values back`, async () => {
    answers[request] = { isRefused: true };
    const before = shownPage();
    press();
    await settle();
    assert.deepEqual(shownPage(), before);
    assert.equal(sentTo(request).length, 1);
    assert.deepEqual([ui.toast.visible, ui.toast.message, ui.toast.variant], [true, told, 'error']);
  });

  test(`OK in ${name} that gets no answer says that nothing was saved and brings the old values back`, async () => {
    answers[request] = { isLost: true };
    const before = shownPage();
    press();
    await settle();
    assert.deepEqual(shownPage(), before);
    assert.equal(sentTo(request).length, 1);
    assert.deepEqual([ui.toast.visible, ui.toast.message, ui.toast.variant], [true, lost, 'error']);
  });
}

for (const hasSetup of [false, true]) {
  test(`OK whose monitor device the app refuses keeps the old one and says so${hasSetup ? ', also with a setup' : ''}`, async () => {
    globalState.phones = 'Headphones';
    answers['PUT /api/output-routing'] = { isRefused: true };
    enterSettings();
    settingsDraft.monitorChoice = { target: 'hardware', device: 'Speakers' };
    if (hasSetup) onSelectProfile('far_quiet');
    saveSettings();
    await settle();
    assert.equal(sentTo('PUT /api/global').length, 1);
    assert.equal(sentTo('POST /api/profiles/apply').length, hasSetup ? 1 : 0);
    assert.equal(globalState.phones, 'Headphones');
    assert.match(ui.toast.message, /^The settings were saved, but the monitor stays where it was\./);
    assert.equal(ui.toast.variant, 'error');
  });
}

/** Press OK on the gate dialog with this threshold. */
function saveThresh(thresh: number): void {
  openNodePopup('gate');
  popup.tempState!.thresh = thresh;
  applyNodePopup();
}

test('of two quick OKs of one node the refused last one goes back to the first', async () => {
  const answerFirst = holdNext('PUT /api/nodes/gate');
  const answerSecond = holdNext('PUT /api/nodes/gate');
  saveThresh(-31);
  saveThresh(-32);
  answerFirst();
  await settle();
  assert.equal(nodeStates.gate.thresh, -32, 'the newer value waits for its own answer');
  answerSecond({ isRefused: true });
  await settle();
  assert.equal(nodeStates.gate.thresh, -31);
});

test('a node switched off right after a refused OK shows what that second request carried', async () => {
  const answer = holdNext('PUT /api/nodes/gate');
  saveThresh(-31);
  const switched = setNodeBypassed('gate', true);
  answer({ isRefused: true });
  await switched;
  const last = sentTo('PUT /api/nodes/gate').at(-1) as { bypassed: boolean; params: Record<string, unknown> };
  assert.deepEqual([nodeStates.gate.thresh, nodeStates.gate.bypassed], [last.params.thresh, last.bypassed]);
});

test('a value saved while Settings waits is not lost when Settings is refused', async () => {
  const answer = holdNext('PUT /api/global');
  enterSettings();
  onSelectGlobalMic('New mic');
  saveSettings();
  saveThresh(-31);
  await settle();
  answer({ isRefused: true });
  await settle();
  assert.deepEqual([globalState.mic, nodeStates.gate.thresh], ['Old mic', -31]);
});

test('an answer to an OK from before a new start of the page brings nothing old back', async () => {
  const answer = holdNext('PUT /api/nodes/gate');
  saveThresh(-31);
  await settle();
  answers['GET /api/state'] = { data: { settings: { nodes: { gate: { params: { thresh: -55 } } } } } };
  assert.equal(await loadInitialState(), true);
  answer({ isRefused: true });
  await settle();
  assert.equal(nodeStates.gate.thresh, -55);
});

test('a device of this page that Settings could not save is not kept as the monitor', async () => {
  globalState.phones = 'Headphones';
  answers['PUT /api/global'] = { isRefused: true };
  enterSettings();
  settingsDraft.monitorChoice = { target: 'browser', device: 'Speakers' };
  saveSettings();
  await settle();
  assert.equal(globalState.phones, 'Headphones');
  assert.equal(sentTo('PUT /api/global')[0].phones, 'Speakers');
});

test('a device the app took for its own monitor stays when the rest is refused', async () => {
  answers['PUT /api/output-routing'] = { data: { monitor_output_target: 'hardware', monitor_device_name: 'Speakers' } };
  answers['PUT /api/global'] = { isRefused: true };
  enterSettings();
  settingsDraft.monitorChoice = { target: 'hardware', device: 'Speakers' };
  onSelectGlobalMic('New mic');
  saveSettings();
  await settle();
  assert.deepEqual([globalState.phones, globalState.mic], ['Speakers', 'Old mic']);
  answers['PUT /api/output-routing'] = { data: { monitor_output_target: 'browser' } };
  settingsDraft.monitorChoice = { target: 'browser', device: '' };
  delete answers['PUT /api/global'];
  saveSettings();
  await settle();
});

test('a node dialog behind refused Settings has its own microphone and detail level back', async () => {
  for (const type of ['input', 'gate'] as const) {
    openNodePopup(type);
    const before = JSON.parse(JSON.stringify([popup.tempState, popup.snapshot, popup.configMode]));
    answers['PUT /api/global'] = { isRefused: true };
    enterSettings();
    onSelectGlobalMic('New mic');
    selectGlobalMode('adv');
    saveSettings();
    await settle();
    assert.deepEqual(JSON.parse(JSON.stringify([popup.tempState, popup.snapshot, popup.configMode])), before);
    cancelNodePopup();
    await settle();
  }
});

test('Settings opened again before the refusal shows the values in use after it', async () => {
  const answer = holdNext('PUT /api/global');
  enterSettings();
  onSelectGlobalMic('New mic');
  saveSettings();
  await settle();
  enterSettings();
  assert.equal(settingsDraft.mic, 'New mic');
  answer({ isRefused: true });
  await settle();
  assert.equal(settingsDraft.mic, 'Old mic');
});

test('OK in the microphone dialog does not send the microphone with the node', async () => {
  openNodePopup('input');
  popup.tempState!.dev = 'New mic';
  applyNodePopup();
  await settle();
  const [node] = sentTo('PUT /api/nodes/input');
  assert.equal('dev' in (node.params as object), false, 'the app would take it for the one in use');
  assert.equal(sentTo('PUT /api/global')[0].mic, 'New mic');
});
