// A node dialog that waits behind another view while Settings replaces the values it was filled with:
// neither its OK nor its Cancel may write the old values back.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdPageTimers, requests, resetPage, sentTo, settle, writes, type SentRequest } from './appHarness.ts';

const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { globalState, nodeStates, popup, ui } = await import('../src/workstation/wsState.ts');
const { listening, syncAuditionStateFromServer } = await import('../src/workstation/wsAudition.ts');
const { loadInitialState, pollServerState } = await import('../src/workstation/statePoll.ts');
const { saveSettings } = await import('../src/workstation/settingsApply.ts');
const { discardSettings, enterSettings } = await import('../src/workstation/settingsSession.ts');
const { onSelectGlobalMic, onSelectProfile, selectGlobalMode } = await import('../src/workstation/settingsEdit.ts');
const { applyNodePopup, cancelNodePopup, onPopupBodyMutated, openNodePopup, setNodeConfigMode } = await import('../src/workstation/wsPopup.ts');
const { resetAllSettings } = await import('../src/workstation/settingsReset.ts');
const { syncNodeParams } = await import('../src/workstation/nodeParamQueue.ts');
const { eqPresetState } = await import('../src/workstation/eqPresetStore.ts');
const { API_PATHS } = await import('../src/constants/apiPaths.ts');
const { importSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');
const { applyProfile } = await import('../src/workstation/profilesStore.ts');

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
  'a setup chosen in Settings': () => {
    answers['POST /api/profiles/apply'] = { data: { settings: REPLACED } };
    onSelectProfile('far_quiet');
    saveSettings();
    return settle();
  },
};

let runTimers: () => Promise<boolean>;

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
  runTimers = holdPageTimers();
  cancelNodePopup();
  discardSettings();
  await settle();
  resetPage();
  connection.online = true;
  audioDevices.inputDevices = MICS;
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
      await runTimers();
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
    answers['GET /api/state'] = { data: { instance: 1 } };
    await loadInitialState();
    leaveGateDialogWaiting();
    setNodeConfigMode('adv');
    answers['GET /api/state'] = { data: { instance: 2, settings: REPLACED } };
    await pollServerState();
    await settle();
    delete answers['GET /api/state'];
    assert.equal(popup.nodeType, 'gate');
    assert.equal(popup.configMode, 'adv');
    const { params } = await gateWrite(button);
    assert.equal((params as Record<string, unknown>).thresh, NEW_THRESH);
  });
}

test('cancelNodePreview supersedes an already-queued preview in nodeSends', async () => {
  const realFetch = globalThis.fetch;
  let releaseInFlight = (): void => {};
  let blockFirstGateWrite = true;
  globalThis.fetch = (async (path: string, init: { method: string; body?: string }) => {
    const response = await realFetch(path as never, init as never);
    if (init.method === 'PUT' && path === '/api/nodes/gate' && blockFirstGateWrite) {
      blockFirstGateWrite = false;
      await new Promise<void>((resolve) => { releaseInFlight = resolve; });
    }
    return response;
  }) as typeof fetch;
  try {
    leaveGateDialogWaiting();
    const inFlight = syncNodeParams('gate', { ...nodeStates.gate, thresh: OLD_THRESH }, true);
    onPopupBodyMutated(); // fires debounce and queues a preview behind inFlight
    await runTimers();
    requests.length = 0;
    answers['POST /api/settings/reset'] = { data: { settings: REPLACED } };
    await resetAllSettings();
    releaseInFlight();
    await inFlight;
    await settle();
    assert.equal(valueWrites().some((request) => request.path === '/api/nodes/gate'), false);
  } finally {
    globalThis.fetch = realFetch;
  }
});

test('refillNodePopup reloads the EQ library after a restart so curve edits still clear _activePreset', async () => {
  const eqLibrary = {
    frequencies: [100, 1000, 8000],
    presets: [{ id: 'flat', title: 'Flat', note: '', hidden: false, curves: { general: [0, 0, 0] } }],
    own: [],
  };
  answers[`GET ${API_PATHS.eqPresets}`] = { data: eqLibrary };
  answers['GET /api/state'] = { data: { instance: 30 } };
  await loadInitialState();
  nodeStates.eq = {
    bypassed: false,
    bandCount: 3,
    frequencies: [100, 1000, 8000],
    gains: [0, 0, 0],
    slopes: [0, 0, 0],
    slopeManual: [0, 0, 0],
    curveType: 'pchip',
    outGain: 0,
    _activePreset: 'flat',
  };
  openNodePopup('eq');
  await settle();
  requests.length = 0;
  answers['GET /api/state'] = {
    data: {
      instance: 31,
      settings: {
        nodes: {
          eq: {
            params: {
              bandCount: 3,
              frequencies: [100, 1000, 8000],
              gains: [0, 0, 0],
              slopes: [0, 0, 0],
              slopeManual: [0, 0, 0],
              curveType: 'pchip',
              outGain: 0,
            },
            mode: 'basic',
            active_preset: 'flat',
          },
        },
      },
    },
  };
  await pollServerState();
  await settle();
  delete answers['GET /api/state'];
  assert.equal(requests.some((request) => request.method === 'GET' && request.path === API_PATHS.eqPresets), true);
  assert.ok(eqPresetState.library);
  assert.equal(popup.tempState?._activePreset, 'flat');
  (popup.tempState!.gains as number[])[0] = 6;
  await settle();
  assert.equal(popup.tempState?._activePreset, null);
});

/** What the answer of the app says is heard. */
const heardByApp = (mode: string, ids: string[]) => ({ ...REPLACED, graph: { audition: { mode, selected_node_ids: ids } } });

/** Own selection, then a dialog that waits behind Settings; returns what was asked to be heard since. */
async function replaceWithOwnSelection(replace: () => unknown): Promise<unknown[]> {
  syncAuditionStateFromServer({ mode: 'multi', selected_node_ids: ['input', 'hpf'] });
  leaveGateDialogWaiting();
  await settle();
  requests.length = 0;
  await replace();
  await settle();
  return sentTo('POST /api/audition').map((body) => body.selected_node_ids);
}

test('Reset and a profile keep what the app says is heard, not the selection from before a dialog', async () => {
  const ways = [
    ['POST /api/settings/reset', () => resetAllSettings()],
    ['POST /api/profiles/apply', () => applyProfile('streaming', false)],
  ] as const;
  for (const [address, replace] of ways) {
    answers[address] = { data: { settings: heardByApp('output', ['output']) } };
    assert.deepEqual(await replaceWithOwnSelection(replace), [], address);
    assert.equal(listening.activeAudition.mode, 'output', address);
    assert.equal(listening.generalMonitorCustom, false, address);
  }
});

test('an import goes back from the closed dialog to the own selection', async () => {
  const asked = await replaceWithOwnSelection(() => {
    const sent = REPLACEMENTS['an import']();
    answers['POST /api/settings/import'] = { data: { report: {}, settings: heardByApp('solo', ['gate']) } };
    return sent;
  });
  assert.deepEqual(asked, [['input', 'hpf']]);
  assert.equal(listening.generalMonitorCustom, true);
  assert.equal(ui.selectedNodeId, null, 'no card stays marked');
});
