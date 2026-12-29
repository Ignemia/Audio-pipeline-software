// What the user listens to: the wired chain, an own selection, one node, and what the app answers.
import assert from 'node:assert/strict';
import { afterEach, beforeEach, test } from 'node:test';
import { answers, holdNext, requests, resetPage, sentTo, settle } from './appHarness.ts';

const { appFacts } = await import('../src/workstation/appFacts.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { listening } = await import('../src/workstation/wsAudition.ts');
const { liveMonitor } = await import('../src/workstation/wsTransport.ts');
const { activeNodes, graphEdges, nodeStates, popup, ui } = await import('../src/workstation/wsState.ts');
const { readAudition } = await import('../src/workstation/auditionAnswer.ts');
const audition = await import('../src/workstation/wsAudition.ts');
const { loadInitialState, pollServerState } = await import('../src/workstation/statePoll.ts');
const { importSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');
const { cancelNodePopup, openNodePopup } = await import('../src/workstation/wsPopup.ts');
const { DEFAULT_CHAIN } = await import('../src/constants/pipelineDefaults.ts');
const { LOCKED_NODE_TEXT } = await import('../src/constants/testEnvironment.ts');

const AUDITION = 'POST /api/audition';
const MASTER = { mode: 'output', selected_node_ids: ['output'] };
const WIRED = ['input', 'gate', 'hpf', 'output'];
const originalEnvironment = appFacts.environment;

/** Wire these nodes one after another. */
function wire(...ids: string[]): void {
  graphEdges.value = ids.slice(1).map((toNode, index) => (
    { id: `w${index}`, fromNode: ids[index], fromPin: 'pin-out', toNode, toPin: 'pin-in' }
  )) as typeof graphEdges.value;
}

/** Lock nodes as an environment without them does. */
function lock(...ids: string[]): void {
  appFacts.environment = { ...originalEnvironment, locked_nodes: ids } as typeof appFacts.environment;
}

/** Forget what was sent so far. */
function resetRequests(): void {
  requests.length = 0;
}

const heard = (): unknown => ({ ...listening.activeAudition, selected_node_ids: [...listening.activeAudition.selected_node_ids] });

beforeEach(async () => {
  cancelNodePopup();
  await settle();
  resetPage();
  connection.online = true;
  liveMonitor.monitorEnabled = false;
  listening.keepAecOnMonitor = true;
  activeNodes.clear();
  for (const id of DEFAULT_CHAIN) activeNodes.add(id);
  Object.assign(nodeStates.aec, { bypassed: false, cancelSpeakerLoop: true });
  wire(...WIRED);
  audition.resetAuditionToMaster();
  await settle();
  resetPage();
});

afterEach(() => {
  appFacts.environment = originalEnvironment;
});

test('the master chain is what is wired between microphone and output, in signal order', () => {
  assert.deepEqual(audition.computeMasterWiredNodeIds(), WIRED);
  wire('input', 'hpf', 'gate', 'output');
  assert.deepEqual(audition.computeMasterWiredNodeIds(), ['input', 'hpf', 'gate', 'output'], 'the wires count, not the usual order');
  graphEdges.value.push({ id: 'dead_end', fromNode: 'gate', fromPin: 'pin-out', toNode: 'eq', toPin: 'pin-in' });
  assert.deepEqual(audition.computeMasterWiredNodeIds(), ['input', 'hpf', 'gate', 'output'], 'a node that leads nowhere is not heard');
});

test('there is no master chain without a way to the output', () => {
  wire('input', 'gate', 'hpf');
  assert.deepEqual(audition.computeMasterWiredNodeIds(), []);
  wire(...WIRED);
  activeNodes.delete('output');
  assert.deepEqual(audition.computeMasterWiredNodeIds(), []);
});

test('a locked node breaks the chain it stands in', () => {
  lock('gate');
  assert.deepEqual(audition.computeMasterWiredNodeIds(), []);
});

test('taking one node out sends the others in signal order, and adding it goes back to master', async () => {
  assert.equal(audition.toggleGeneralMonitorNode('gate'), true);
  await settle();
  assert.deepEqual(sentTo(AUDITION), [{ selected_node_ids: ['input', 'hpf', 'output'], mode: 'multi' }]);
  assert.deepEqual(heard(), { mode: 'multi', selected_node_ids: ['input', 'hpf', 'output'] });
  audition.toggleGeneralMonitorNode('gate');
  await settle();
  assert.deepEqual(sentTo(AUDITION).at(-1), { selected_node_ids: ['output'] });
  assert.deepEqual(heard(), MASTER);
  assert.equal(listening.generalMonitorCustom, false);
});

test('a locked node and one that is not on the canvas cannot be heard', async () => {
  lock('hpf');
  assert.equal(audition.toggleGeneralMonitorNode('hpf'), false);
  assert.equal(ui.toast.message, LOCKED_NODE_TEXT.refusal('hpf'));
  activeNodes.delete('gate');
  assert.equal(audition.toggleGeneralMonitorNode('gate'), false);
  await settle();
  assert.deepEqual(sentTo(AUDITION), []);
});

test('an open dialog plays its node alone, and closing it plays the selection from before', async () => {
  audition.toggleGeneralMonitorNode('gate');
  await settle();
  openNodePopup('hpf');
  assert.deepEqual(heard(), { mode: 'solo', selected_node_ids: ['hpf'] });
  assert.deepEqual([...audition.getAppliedMonitorNodeIds()], ['input', 'hpf']);
  cancelNodePopup();
  await settle();
  assert.deepEqual(sentTo(AUDITION).slice(1), [
    { selected_node_ids: ['hpf'], preview: true },
    { selected_node_ids: ['input', 'hpf', 'output'], mode: 'multi' },
  ]);
});

test('microphone and output have their own way of being heard alone', () => {
  audition.enterPopupAudition('input');
  assert.deepEqual(heard(), { mode: 'input', selected_node_ids: ['input'] });
  audition.enterPopupAudition('output');
  assert.deepEqual(heard(), MASTER);
});

test('while the monitor plays, the echo canceller stays in front of a single node', async () => {
  liveMonitor.monitorEnabled = true;
  wire('input', 'aec', 'gate', 'output');
  audition.enterPopupAudition('gate');
  assert.deepEqual(heard(), { mode: 'multi', selected_node_ids: ['input', 'aec', 'gate'] });
  assert.match(audition.auditionPillText.value, /\(Echo Guard\)$/);
  await settle();
  assert.deepEqual(sentTo(AUDITION), [{ selected_node_ids: ['input', 'aec', 'gate'], mode: 'multi', preview: true }]);
  audition.enterPopupAudition('input');
  assert.deepEqual(heard(), { mode: 'multi', selected_node_ids: ['input', 'aec'] });
});

test('the echo guard is off without the monitor, for the canceller itself, and when it is not wanted', () => {
  const isGuarded = (type: 'gate' | 'aec' | 'output'): boolean => {
    audition.enterPopupAudition(type);
    return listening.auditionGuarded;
  };
  assert.equal(isGuarded('gate'), false);
  liveMonitor.monitorEnabled = true;
  assert.deepEqual([isGuarded('gate'), isGuarded('aec'), isGuarded('output')], [true, false, false]);
  nodeStates.aec.bypassed = true;
  assert.equal(isGuarded('gate'), false);
  nodeStates.aec.bypassed = false;
  nodeStates.aec.cancelSpeakerLoop = false;
  assert.equal(isGuarded('gate'), false);
  nodeStates.aec.cancelSpeakerLoop = true;
  popup.nodeType = 'gate';
  audition.toggleKeepAecOnMonitor(false);
  assert.equal(listening.auditionGuarded, false);
  audition.toggleKeepAecOnMonitor(true);
  assert.equal(listening.auditionGuarded, true);
});

test('a late answer does not replace a newer choice', async () => {
  const deliver = holdNext(AUDITION);
  const old = audition.syncAudition(['gate']);
  const newer = audition.syncAudition(['hpf']);
  deliver({ data: { mode: 'solo', selected_node_ids: ['gate'] } });
  assert.equal(await old, false);
  assert.equal(await newer, true);
  assert.deepEqual(heard(), { mode: 'solo', selected_node_ids: ['hpf'] });
});

test('quick choices reach the app one after another, and those overtaken meanwhile not at all', async () => {
  const deliver = holdNext(AUDITION);
  for (const id of ['gate', 'hpf', 'input'] as const) audition.enterPopupAudition(id);
  await settle();
  assert.deepEqual(sentTo(AUDITION), [{ selected_node_ids: ['gate'], preview: true }], 'the next one waits for the answer');
  deliver();
  await settle();
  assert.deepEqual(sentTo(AUDITION), [{ selected_node_ids: ['gate'], preview: true }, { selected_node_ids: ['input'], preview: true }]);
  assert.deepEqual(heard(), { mode: 'input', selected_node_ids: ['input'] });
});

test('a choice the app does not take is taken back and told', async () => {
  audition.toggleGeneralMonitorNode('gate');
  await settle();
  const before = heard();
  for (const answer of [{ isRefused: true, message: 'No such node.' }, { isLost: true }]) {
    ui.toast.message = '';
    answers[AUDITION] = answer;
    audition.toggleGeneralMonitorNode('hpf');
    assert.notDeepEqual(heard(), before);
    await settle();
    assert.deepEqual([heard(), [...listening.generalMonitorIds]], [before, ['input', 'hpf', 'output']]);
    assert.match(ui.toast.message, answer.isLost ? /^What you hear was not changed\. ./ : /No such node\.$/);
    assert.equal(ui.toast.variant, 'error');
    audition.resetAuditionToMaster();
    await settle();
    assert.deepEqual([heard(), listening.generalMonitorCustom], [before, true]);
  }
});

test('a refused choice goes back to the last one that was taken, not to one that was only shown', async () => {
  const deliver = holdNext(AUDITION);
  audition.enterPopupAudition('gate');
  audition.enterPopupAudition('hpf');
  answers[AUDITION] = { isRefused: true };
  deliver({ data: { mode: 'solo', selected_node_ids: ['gate'] } });
  await settle();
  assert.deepEqual(heard(), { mode: 'solo', selected_node_ids: ['gate'] });
});

test('a refused or lost request keeps the state', async () => {
  for (const answer of [{ isRefused: true }, { isLost: true }]) {
    answers[AUDITION] = answer;
    assert.equal(await audition.syncAudition(['gate']), false);
    assert.deepEqual(heard(), MASTER);
  }
});

test('the state of the app is taken over: a selection, one node, and nonsense', () => {
  audition.syncAuditionStateFromServer({ mode: 'multi', selected_node_ids: ['input', 'hpf'] });
  assert.deepEqual([heard(), [...listening.generalMonitorIds]], [{ mode: 'multi', selected_node_ids: ['input', 'hpf'] }, ['input', 'hpf']]);
  assert.equal(listening.generalMonitorCustom, true);
  audition.syncAuditionStateFromServer({ mode: 'solo', selected_node_ids: ['gate'] });
  assert.deepEqual([heard(), ui.selectedNodeId, listening.generalMonitorCustom], [{ mode: 'solo', selected_node_ids: ['gate'] }, 'gate', false]);
  assert.equal(audition.syncAuditionStateFromServer(readAudition({ mode: 'solo' })), false);
  audition.syncAuditionStateFromServer(readAudition({ mode: 'everything', selected_node_ids: ['output'] }));
  assert.equal(listening.activeAudition.mode, 'output');
});

test('a node that leaves the canvas leaves the selection too', async () => {
  audition.toggleGeneralMonitorNode('gate');
  await settle();
  activeNodes.delete('hpf');
  audition.onGraphTopologyChanged();
  await settle();
  assert.deepEqual(sentTo(AUDITION).at(-1), { selected_node_ids: ['input', 'output'], mode: 'multi' });
});

/** The app's state with a saved choice, while the node of a dialog is heard. */
function stateWithPreview(saved: { mode: string; selected_node_ids: string[] }): Record<string, unknown> {
  return { audition: { mode: 'solo', selected_node_ids: ['gate'] }, settings: { graph: { audition: saved } } };
}

test('a page that loads after one with an open dialog goes back to the saved choice', async () => {
  const own = { mode: 'multi', selected_node_ids: ['input', 'hpf'] };
  for (const saved of [own, MASTER]) {
    resetPage();
    connection.online = false; // as while the page loads
    answers['GET /api/state'] = { data: stateWithPreview(saved) };
    assert.equal(await loadInitialState(), true);
    await settle();
    assert.deepEqual(sentTo(AUDITION), [saved]);
    assert.deepEqual([heard(), listening.generalMonitorCustom], [saved, saved === own]);
    assert.equal(ui.selectedNodeId, null);
  }
});

test('a saved choice the app refuses leaves what is really heard', async () => {
  answers['GET /api/state'] = { data: stateWithPreview(MASTER) };
  answers[AUDITION] = { isRefused: true };
  await loadInitialState();
  await settle();
  assert.deepEqual(heard(), { mode: 'solo', selected_node_ids: ['gate'] });
});

test('after a restart an open dialog is heard again, and closing it brings the saved choice', async () => {
  const saved = { mode: 'multi', selected_node_ids: ['input', 'hpf'] };
  answers['GET /api/state'] = { data: { instance: 1, audition: saved, settings: { graph: { audition: saved } } } };
  await loadInitialState();
  openNodePopup('gate');
  await settle();
  answers['GET /api/state'] = { data: { instance: 2, audition: saved, settings: { graph: { audition: saved } } } };
  resetRequests();
  await pollServerState();
  await settle();
  assert.deepEqual(sentTo(AUDITION), [{ selected_node_ids: ['gate'], preview: true }]);
  assert.deepEqual([heard(), ui.selectedNodeId], [{ mode: 'solo', selected_node_ids: ['gate'] }, 'gate']);
  cancelNodePopup();
  await settle();
  assert.deepEqual(sentTo(AUDITION).at(-1), saved);
});

test('a refused import leaves the waiting dialog as what is heard', async () => {
  openNodePopup('gate');
  await settle();
  resetRequests();
  answers['POST /api/settings/import'] = { isRefused: true };
  await importSettingsFile({ size: 2, text: async () => '{}' } as unknown as File);
  await settle();
  assert.deepEqual(sentTo(AUDITION), [{ selected_node_ids: ['gate'], preview: true }]);
});
