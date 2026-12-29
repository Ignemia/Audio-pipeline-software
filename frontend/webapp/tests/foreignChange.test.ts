// Settings that another tab changed: the page takes them over with a poll, and never over the user's own work.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdNext, requests, resetPage, sentTo, settle } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { CHANGED_ELSEWHERE_TOAST } = await import('../src/constants/toastConstants.ts');
const { loadInitialState, pollServerState } = await import('../src/workstation/statePoll.ts');
const { selectGlobalMode, settingsDraft } = await import('../src/workstation/settingsEdit.ts');
const { discardSettings, enterSettings } = await import('../src/workstation/settingsSession.ts');
const { saveCardPlaces } = await import('../src/workstation/settingsSave.ts');
const { watchPointer } = await import('../src/workstation/userInput.ts');
const { listening, resetAuditionToMaster } = await import('../src/workstation/wsAudition.ts');
const { setNodeBypassed } = await import('../src/workstation/wsGraph.ts');
const { applyNodePopup, cancelNodePopup, openNodePopup } = await import('../src/workstation/wsPopup.ts');
const { activeNodes, globalState, graphEdges, nodePositions, nodeStates, popup, ui } = await import('../src/workstation/wsState.ts');

const STATE = 'GET /api/state';
const OWN = { mode: 'multi', selected_node_ids: ['input', 'hpf'] };
let revision = 0;

/** The app holds these settings from now on; each call counts as one change. */
function holds(thresh: number, more: Record<string, unknown> = {}): void {
  revision += 1;
  const settings = { nodes: { gate: { params: { thresh }, mode: 'basic' } }, ...more };
  answers[STATE] = { data: { instance: 1, settings, settings_status: { revision } } };
}

/** Ask for the state once. */
async function poll(): Promise<void> {
  await pollServerState();
  await settle();
}

beforeEach(async () => {
  cancelNodePopup();
  discardSettings();
  await settle();
  resetPage();
  connection.online = true;
  resetAuditionToMaster();
  await settle();
  holds(-40);
  await loadInitialState();
  await settle();
  requests.length = 0;
});

test('filters, wires, microphone and the monitored nodes of another tab arrive with a poll, once', async () => {
  const edges = [{ source_id: 'input', target_id: 'gate' }, { source_id: 'gate', target_id: 'output' }];
  holds(-55, {
    global: { input_device_name: 'Other mic', app_mode: 'adv' },
    graph: { active_nodes: ['input', 'gate', 'hpf', 'output'], edges, audition: OWN },
    layout: { node_positions: { 'node-gate': { x: 7, y: 8 } } },
  });
  await poll();
  assert.deepEqual([nodeStates.gate.thresh, globalState.mic, globalState.appMode], [-55, 'Other mic', 'adv']);
  assert.deepEqual(graphEdges.value.map(({ fromNode, toNode }) => `${fromNode} ${toNode}`), ['input gate', 'gate output']);
  assert.deepEqual([activeNodes.size, { ...nodePositions.gate }, [...listening.generalMonitorIds]], [4, { x: 7, y: 8 }, OWN.selected_node_ids]);
  assert.deepEqual(requests.filter(({ method }) => method !== 'GET'), [], 'nothing is sent back');
  nodeStates.gate.thresh = -1;
  await poll();
  assert.equal(nodeStates.gate.thresh, -1, 'the same settings are not read again');
  assert.equal(sentTo(STATE).length, 2, 'one request per poll');
});

test('an own change that waits, or was made since the question, is not covered', async () => {
  const ways: Array<[string, () => unknown]> = [
    ['PUT /api/nodes/gate', () => setNodeBypassed('gate', true)],
    ['PUT /api/layout', () => saveCardPlaces()],
  ];
  for (const [address, change] of ways) {
    nodeStates.gate.bypassed = false;
    holds(-55);
    const answerState = holdNext(STATE);
    const answerChange = holdNext(address);
    const polled = poll();
    void change();
    answerState();
    await polled;
    assert.equal(nodeStates.gate.thresh, -40, `${address} waits`);
    const answerLater = holdNext(STATE);
    const second = poll();
    answerChange();
    await settle();
    answerLater();
    await second;
    assert.equal(nodeStates.gate.thresh, -40, `${address} was answered after the question`);
  }
  await poll();
  assert.equal(nodeStates.gate.thresh, -55, 'the next poll takes it over');
});

test('nothing changes under a held pointer or while the user types', async () => {
  const page = window as unknown as Record<string, unknown>;
  const listeners = new Map<string, (ev: unknown) => void>();
  page.addEventListener = (type: string, run: (ev: unknown) => void) => listeners.set(type, run);
  page.removeEventListener = (type: string) => listeners.delete(type);
  const stop = watchPointer();
  const focus = document as unknown as { activeElement?: unknown };
  try {
    holds(-55);
    listeners.get('pointerdown')?.({ buttons: 1 });
    await poll();
    assert.equal(nodeStates.gate.thresh, -40);
    listeners.get('pointermove')?.({ buttons: 0 });
    focus.activeElement = { matches: () => true };
    await poll();
    assert.equal(nodeStates.gate.thresh, -40);
    delete focus.activeElement;
    await poll();
    assert.equal(nodeStates.gate.thresh, -55);
  } finally {
    delete focus.activeElement;
    stop();
    assert.equal(listeners.size, 0);
  }
});

test('an open dialog takes the new values of its filter, says so, and OK keeps them', async () => {
  openNodePopup('gate');
  await settle();
  popup.tempState!.thresh = -30;
  holds(-55);
  await poll();
  assert.equal(popup.tempState!.thresh, -55);
  assert.equal(ui.toast.message, CHANGED_ELSEWHERE_TOAST);
  applyNodePopup();
  await settle();
  assert.equal((sentTo('PUT /api/nodes/gate').at(-1)?.params as Record<string, unknown>).thresh, -55);
});

test('a dialog of another filter keeps its edits and stays heard; closing it plays the new choice', async () => {
  openNodePopup('hpf');
  await settle();
  popup.tempState!.cutoff = 150;
  holds(-55, { graph: { audition: OWN } });
  await poll();
  assert.equal(popup.tempState!.cutoff, 150);
  assert.deepEqual([nodeStates.gate.thresh, ui.toast.message === CHANGED_ELSEWHERE_TOAST], [-55, false]);
  assert.deepEqual([listening.activeAudition.selected_node_ids, ui.selectedNodeId], [['hpf'], 'hpf']);
  assert.equal(sentTo('POST /api/audition').length, 1, 'only the opening was sent');
  cancelNodePopup();
  await settle();
  assert.deepEqual(sentTo('POST /api/audition').at(-1), { selected_node_ids: ['input', 'hpf'], mode: 'multi' });
});

test('unsaved changes in Settings stay', async () => {
  enterSettings();
  selectGlobalMode('adv');
  holds(-55, { global: { input_device_name: 'Other mic' } });
  await poll();
  assert.deepEqual([settingsDraft.mode, settingsDraft.mic], ['adv', 'Other mic']);
});
