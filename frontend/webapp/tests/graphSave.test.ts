// The graph follows the server: what it refuses does not stay on screen, what it takes leaves the setup in use to the app.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, requests, resetPage, settle, writes } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { profileStore } = await import('../src/workstation/profileList.ts');
const { activeNodes, graphEdges, nodeStates } = await import('../src/workstation/wsState.ts');
const { addNode, disconnectNode, removeNode, resetDefaultWiring, setNodeBypassed } = await import('../src/workstation/wsGraph.ts');

beforeEach(async () => {
  await settle();
  connection.online = true;
  profileStore.current = 'meetings';
  nodeStates.gate.bypassed = false;
  resetPage();
});

test('after a node is switched off the app says whether its setup is still in use', async () => {
  answers['GET /api/profiles'] = { data: { profiles: [], current: 'skipped' } };
  await setNodeBypassed('gate', true);
  await settle();
  assert.equal(nodeStates.gate.bypassed, true);
  assert.equal(profileStore.current, 'skipped');
  assert.deepEqual(writes().map((request) => request.path), ['/api/nodes/gate']);
});

test('without a setup in use nothing is asked after a change', async () => {
  for (const answer of ['', 'skipped']) {
    profileStore.current = answer;
    resetPage();
    await setNodeBypassed('gate', !nodeStates.gate.bypassed);
    await settle();
    assert.deepEqual(requests.map((request) => request.path), ['/api/nodes/gate']);
  }
});

test('a refused switch changes neither the node nor the setup', async () => {
  answers['GET /api/profiles'] = { data: { profiles: [], current: 'skipped' } };
  answers['PUT /api/nodes/gate'] = { isRefused: true };
  await setNodeBypassed('gate', true);
  await settle();
  assert.equal(nodeStates.gate.bypassed, false);
  assert.equal(profileStore.current, 'meetings');
  assert.deepEqual(writes().map((request) => request.path), ['/api/nodes/gate']);
});

test('refused wires come back', async () => {
  answers['POST /api/graph/edges'] = { isRefused: true };
  const before = graphEdges.value.map((wire) => wire.id);
  disconnectNode('gate');
  assert.ok(graphEdges.value.length < before.length);
  await settle();
  assert.deepEqual(graphEdges.value.map((wire) => wire.id), before);
});

test('wires come back when the server gives no answer', async () => {
  globalThis.fetch = async () => Promise.reject(new Error('server gone'));
  const before = graphEdges.value.map((wire) => wire.id);
  disconnectNode('gate');
  await settle();
  assert.deepEqual(graphEdges.value.map((wire) => wire.id), before);
});

test('refused addNode, removeNode and resetDefaultWiring restore both activeNodes and edges', async () => {
  answers['POST /api/graph/edges'] = { isRefused: true };

  activeNodes.delete('hpf');
  const beforeAddNodes = Array.from(activeNodes);
  const beforeAddEdges = graphEdges.value.map((wire) => ({ ...wire }));
  addNode('hpf');
  assert.equal(activeNodes.has('hpf'), true);
  await settle();
  assert.deepEqual(Array.from(activeNodes), beforeAddNodes);
  assert.deepEqual(graphEdges.value, beforeAddEdges);

  activeNodes.add('gate');
  const beforeRemoveNodes = Array.from(activeNodes);
  const beforeRemoveEdges = graphEdges.value.map((wire) => ({ ...wire }));
  removeNode('gate');
  assert.equal(activeNodes.has('gate'), false);
  await settle();
  assert.deepEqual(Array.from(activeNodes), beforeRemoveNodes);
  assert.deepEqual(graphEdges.value, beforeRemoveEdges);

  const customEdges = graphEdges.value.slice(0, 1);
  graphEdges.value = customEdges;
  const beforeResetNodes = Array.from(activeNodes);
  resetDefaultWiring();
  await settle();
  assert.deepEqual(Array.from(activeNodes), beforeResetNodes);
  assert.deepEqual(graphEdges.value, customEdges);
});
