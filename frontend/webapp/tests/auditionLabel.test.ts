// The status bar text follows what is monitored, and keeps naming the echo canceller guard.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, settle, writes } from './appHarness.ts';

const { auditionPillText, enterPopupAudition, listening, resetAuditionToMaster, toggleKeepAecOnMonitor } = await import('../src/workstation/wsAudition.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { liveMonitor } = await import('../src/workstation/wsTransport.ts');
const { activeNodes, graphEdges, nodeStates, popup } = await import('../src/workstation/wsState.ts');

beforeEach(resetPage);

test('the guard stays named after the app has answered, and goes with the guarded selection', async () => {
  connection.online = true;
  liveMonitor.monitorEnabled = true;
  listening.keepAecOnMonitor = true;
  for (const id of ['input', 'aec', 'gate', 'output'] as const) activeNodes.add(id);
  nodeStates.aec.bypassed = false;
  answers['POST /api/audition'] = { data: { mode: 'multi', selected_node_ids: ['input', 'aec', 'gate'] } };
  assert.equal(enterPopupAudition('gate'), true);
  await settle();
  assert.match(auditionPillText.value, /^Chain \(.+\) \(Echo Guard\)$/);
  answers['POST /api/audition'] = { data: { mode: 'output', selected_node_ids: ['output'] } };
  resetAuditionToMaster();
  await settle();
  assert.equal(auditionPillText.value, 'Master Output');
});

test('keeping the echo canceller on decides what an open node dialog plays', async () => {
  connection.online = true;
  liveMonitor.monitorEnabled = true;
  for (const id of ['input', 'aec', 'gate', 'output'] as const) activeNodes.add(id);
  nodeStates.aec.bypassed = false;
  graphEdges.value = []; // without wires the list of all nodes gives the order: the canceller before the gate
  popup.nodeType = 'gate';
  assert.equal(toggleKeepAecOnMonitor(true), true);
  await settle();
  assert.equal(toggleKeepAecOnMonitor(false), true);
  await settle();
  const heard = writes()
    .filter((request) => request.path === '/api/audition')
    .map((request) => request.body?.selected_node_ids);
  assert.deepEqual(heard, [['input', 'aec', 'gate'], ['gate']]);
  popup.nodeType = null;
});

test('a recording is named like the status bar, not with node ids', async () => {
  const { heardNameOf } = await import('../src/workstation/auditionLabel.ts');
  assert.match(heardNameOf('solo', ['gate'], 'Solo (input -> gate)'), /^Solo \(Mic Input → (?!gate\)).+\)$/);
  assert.equal(heardNameOf('multi', [], 'an older name'), 'Microphone without filters');
  assert.equal(heardNameOf(undefined, ['gate'], 'Solo (input -> gate)'), 'Solo (input -> gate)');
  assert.equal(heardNameOf('output', ['output'], 'Master Output'), 'Master Output');
});
