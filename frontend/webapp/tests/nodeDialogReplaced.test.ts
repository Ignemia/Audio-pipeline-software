// A node dialog that waits behind another view while Settings replaces the values it was filled with:
// neither its OK nor its Cancel may write the old values back.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, requests, settle, writes, type SentRequest } from './appHarness.ts';

const { bridge, globalState, nodeStates, popup } = await import('../src/workstation/wsState.ts');
const { loadInitialState, refreshDspHealth } = await import('../src/workstation/wsBridge.ts');
const { discardSettings, enterSettings, saveSettings } = await import('../src/workstation/settingsSession.ts');
const { onSelectGlobalMic, onSelectGlobalOverarching, selectGlobalMode } = await import('../src/workstation/wsGlobalPopup.ts');
const { applyNodePopup, cancelNodePopup, onPopupBodyMutated, openNodePopup, setNodeConfigMode } = await import(
  '../src/workstation/wsPopup.ts'
);
const { PREVIEW_DEBOUNCE_MS, resetAllSettings } = await import('../src/workstation/wsSync.ts');
const { importSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');
const { applyProfile } = await import('../src/workstation/profilesApi.ts');

const MICS = [{ name: 'Old mic', index: 1 }, { name: 'New mic', index: 2 }];
const OLD_THRESH = -40;
const EDITED_THRESH = -30;
const NEW_THRESH = -55;
const REPLACED = { nodes: { gate: { params: { thresh: NEW_THRESH }, mode: 'basic' } } };
const BUTTONS = [['OK', applyNodePopup], ['Cancel', cancelNodePopup]] as const;

/** Every way Settings has to replace the values of all nodes. */
const REPLACEMENTS: Record<string, () => unknown> = {
  'an import': () => {
    answers['POST /api/settings/import'] = { data: { report: {}, settings: REPLACED } };
    return importSettingsFile({ size: 2, text: async () => '{}' } as unknown as File);
  },
  'Reset Defaults': () => {
    answers['POST /api/settings/reset'] = { data: { settings: REPLACED } };
    return resetAllSettings();
  },
  'a profile': () => {
    answers['POST /api/profiles/apply'] = { data: { settings: REPLACED } };
    return applyProfile('streaming', false);
  },
  'an application preset': () => {
    onSelectGlobalOverarching('far_quiet');
    saveSettings();
  },
};

/** What was sent about nodes and settings; which node is listened to does not count. */
function valueWrites(): SentRequest[] {
  return writes().filter((request) => request.path !== '/api/audition');
}

/** Open the gate dialog, change a value without OK and go to Settings. */
function leaveGateDialogWaiting(): void {
  nodeStates.gate.thresh = OLD_THRESH;
  nodeStates.gate.mode = 'basic';
  openNodePopup('gate');
  popup.tempState!.thresh = EDITED_THRESH;
  enterSettings();
}

/** Press a button of the dialog and return what that sent. */
async function press(button: () => void): Promise<SentRequest[]> {
  requests.length = 0;
  button();
  await settle();
  return valueWrites();
}

/** The first request of a button press that carries the gate's values. */
async function gateWrite(button: () => void): Promise<Record<string, unknown>> {
  const sent = (await press(button)).find((request) => request.path === '/api/nodes/gate');
  assert.ok(sent?.body);
  return sent.body;
}

beforeEach(async () => {
  cancelNodePopup();
  discardSettings();
  await settle();
  bridge.online = true;
  bridge.inputDevices = MICS;
  globalState.mic = 'Old mic';
  globalState.appMode = 'basic';
  answers['GET /api/devices'] = { data: { inputs: MICS } };
});

for (const [source, replace] of Object.entries(REPLACEMENTS)) {
  for (const [name, button] of BUTTONS) {
    test(`${name} of a waiting dialog sends nothing after ${source}`, async () => {
      leaveGateDialogWaiting();
      onPopupBodyMutated(); // a preview that still waits for its delay
      requests.length = 0;
      await replace();
      await new Promise((done) => setTimeout(done, PREVIEW_DEBOUNCE_MS * 2));
      assert.equal(popup.nodeType, null);
      assert.equal(valueWrites().some((request) => request.path === '/api/nodes/gate'), false);
      const thresh = nodeStates.gate.thresh;
      assert.deepEqual(await press(button), []);
      assert.equal(nodeStates.gate.thresh, thresh);
    });
  }
}

test('Settings saved without new node values leaves the dialog and its changes', async () => {
  leaveGateDialogWaiting();
  setNodeConfigMode('adv');
  saveSettings();
  await settle();
  assert.equal(popup.nodeType, 'gate');
  assert.equal(popup.configMode, 'adv');
  assert.equal(popup.tempState!.thresh, EDITED_THRESH);
});

for (const [name, button] of BUTTONS) {
  test(`${name} of a waiting dialog keeps a detail level that Settings changed`, async () => {
    leaveGateDialogWaiting();
    selectGlobalMode('adv');
    saveSettings();
    await settle();
    assert.equal(popup.configMode, 'adv');
    assert.equal((await gateWrite(button)).mode, 'adv');
  });

  test(`${name} of a waiting Mic Input dialog keeps the microphone that Settings saved`, async () => {
    nodeStates.input.dev = 'Old mic';
    openNodePopup('input');
    enterSettings();
    onSelectGlobalMic('New mic');
    saveSettings();
    await settle();
    const sent = await press(button);
    assert.equal(globalState.mic, 'New mic');
    assert.equal(sent.some((request) => request.body?.mic === 'Old mic'), false);
    assert.equal(sent.some((request) => (request.body?.params as Record<string, unknown>)?.dev === 'Old mic'), false);
  });

  test(`${name} after the app restarted sends the new values, and the dialog keeps its tab`, async () => {
    const instance = name === 'OK' ? 10 : 20;
    answers['GET /api/state'] = { data: { instance } };
    await loadInitialState();
    leaveGateDialogWaiting();
    setNodeConfigMode('adv');
    answers['GET /api/state'] = { data: { instance: instance + 1, settings: REPLACED } };
    await refreshDspHealth();
    await settle();
    delete answers['GET /api/state'];
    assert.equal(popup.nodeType, 'gate');
    assert.equal(popup.configMode, 'adv');
    const { params } = await gateWrite(button);
    assert.equal((params as Record<string, unknown>).thresh, NEW_THRESH);
  });
}
