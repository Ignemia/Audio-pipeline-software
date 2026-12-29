// The graph follows the server: what it refuses does not stay on screen, what it takes leaves the preset.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, settle, writes } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { activeNodes, globalState, graphEdges, nodeStates } = await import('../src/workstation/wsState.ts');
const { addNode, disconnectNode, removeNode, resetDefaultWiring, setNodeBypassed } = await import('../src/workstation/wsGraph.ts');

beforeEach(async () => {
  await settle();
  connection.online = true;
  globalState.activeOverarching = 'close_balanced';
  nodeStates.gate.bypassed = false;
  resetPage();
});

test('a node switched off leaves the application preset', async () => {
  await setNodeBypassed('gate', true);
  await settle();
  assert.equal(nodeStates.gate.bypassed, true);
  assert.equal(globalState.activeOverarching, 'custom');
  const preset = writes().find((request) => request.path === '/api/global');
  assert.equal(preset?.body?.active_overarching, 'custom');
});

test('a refused switch changes neither the node nor the preset', async () => {
  answers['PUT /api/nodes/gate'] = { isRefused: true };
  await setNodeBypassed('gate', true);
  await settle();
  assert.equal(nodeStates.gate.bypassed, false);
  assert.equal(globalState.activeOverarching, 'close_balanced');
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
