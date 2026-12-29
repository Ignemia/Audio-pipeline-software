// What the entries of the right-click menu do to a node.
import assert from 'node:assert/strict';
import { afterEach, beforeEach, test } from 'node:test';
import { resetPage, sentTo, settle, writes } from './appHarness.ts';

const { appFacts } = await import('../src/workstation/appFacts.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { activeNodes, graphEdges, nodePositions, nodeStates, popup, ui } = await import('../src/workstation/wsState.ts');
const { contextMenu, openContextMenu, runMenuAction } = await import('../src/workstation/contextMenu.ts');
const { cancelNodePopup } = await import('../src/workstation/wsPopup.ts');
const { getAppliedMonitorNodeIds, resetAuditionToMaster } = await import('../src/workstation/wsAudition.ts');
const { createDefaultGraphEdges, createDefaultNodePositions, DEFAULT_CHAIN } = await import('../src/constants/pipelineDefaults.ts');
type MenuAction = Parameters<typeof runMenuAction>[0]['action'];

const originalEnvironment = appFacts.environment;
afterEach(() => {
  appFacts.environment = originalEnvironment;
});

beforeEach(async () => {
  await settle();
  resetPage();
  connection.online = true;
  activeNodes.add('gate');
  nodeStates.gate.bypassed = false;
  graphEdges.value = [{ fromNode: 'input', toNode: 'gate', toPin: 'pin-in' }, { fromNode: 'gate', toNode: 'output', toPin: 'pin-in' }] as typeof graphEdges.value;
});

async function choose(action: MenuAction, target: Parameters<typeof openContextMenu>[0] = { kind: 'node', id: 'gate' }): Promise<boolean> {
  openContextMenu(target, 0, 0);
  const item = contextMenu.items.find((entry) => entry.action === action);
  assert.ok(item, `${action} is offered`);
  runMenuAction(item);
  return settle();
}

const wiredToGate = (): boolean => graphEdges.value.some((edge) => edge.fromNode === 'gate' || edge.toNode === 'gate');

test('turn off switches the node off', async () => {
  await choose('power');
  assert.equal(nodeStates.gate.bypassed, true);
  assert.match(JSON.stringify(writes()), /"bypassed":true/);
});

test('disconnect takes the wires away and keeps the node', async () => {
  await choose('disconnect');
  assert.equal(wiredToGate(), false);
  assert.equal(activeNodes.has('gate'), true);
});

test('connect to lists the free inputs, and choosing one leads the wire there', async () => {
  activeNodes.add('hpf');
  activeNodes.delete('anc_filter');
  await choose('connect');
  const labels = contextMenu.items.map((item) => item.label);
  assert.ok(labels.includes('High-Pass Filter'));
  for (const label of ['Mic Input', 'Noise Gate', 'Virtual Output']) assert.ok(!labels.includes(label), `${label} has no free input`);
  runMenuAction(contextMenu.items.find((item) => item.label === 'High-Pass Filter') as never);
  await settle();
  assert.equal(contextMenu.target, null);
  assert.ok(graphEdges.value.some((edge) => edge.fromNode === 'gate' && edge.toNode === 'hpf'));
  assert.equal(sentTo('POST /api/graph/edges').length, 1);
});

test('the two inputs of one node are told apart, and the output leads nowhere', async () => {
  activeNodes.add('anc_filter');
  await choose('connect');
  const labels = contextMenu.items.map((item) => item.label);
  assert.ok(labels.includes('ANC Filter (voice)') && labels.includes('ANC Filter (room noise)'), labels.join());
  openContextMenu({ kind: 'node', id: 'output' }, 0, 0);
  assert.ok(!contextMenu.items.some((item) => item.action === 'connect'));
  activeNodes.delete('anc_filter');
});

test('remove takes the node off the graph', async () => {
  await choose('remove');
  assert.equal(activeNodes.has('gate'), false);
});

test('open settings opens the dialog of that node', async () => {
  await choose('open');
  assert.equal(popup.nodeType, 'gate');
  cancelNodePopup();
  await settle();
});

test('add to monitor and remove from monitor change what is heard', async () => {
  resetAuditionToMaster();
  await settle();
  await choose('monitor');
  assert.equal(getAppliedMonitorNodeIds().has('gate'), false);
  await choose('monitor');
  assert.equal(getAppliedMonitorNodeIds().has('gate'), true);
});

test('add node opens the list of nodes', async () => {
  ui.dropupOpen = false;
  await choose('add', { kind: 'canvas' });
  assert.equal(ui.dropupOpen, true);
  ui.dropupOpen = false;
});

test('arrange puts the cards back and saves their places', async () => {
  nodePositions.gate = { x: 900, y: 700 };
  await choose('arrange', { kind: 'canvas' });
  assert.deepEqual({ ...nodePositions.gate }, createDefaultNodePositions().gate);
  const [sent] = sentTo('PUT /api/layout');
  assert.deepEqual((sent.node_positions as Record<string, unknown>)['node-gate'], createDefaultNodePositions().gate);
});

test('reset wires connects the nodes on the canvas in the usual order', async () => {
  activeNodes.clear();
  for (const id of DEFAULT_CHAIN) activeNodes.add(id);
  const before = graphEdges.value;
  await choose('resetWiring', { kind: 'canvas' });
  assert.equal(graphEdges.value, before, 'the menu asks first');
  assert.deepEqual(contextMenu.items.map((item) => item.label), ['Really reset wires?']);
  runMenuAction(contextMenu.items[0]);
  await settle();
  const ends = (edges: typeof graphEdges.value): string[] => edges.map((edge) => `${edge.fromNode} ${edge.toNode}`);
  assert.deepEqual(ends(graphEdges.value), ends(createDefaultGraphEdges()));
  assert.equal(sentTo('POST /api/graph/edges').length, 1);
});

test('a locked node opens no menu', () => {
  appFacts.environment = { implemented_only: true, locked_nodes: ['gate'] } as unknown as typeof appFacts.environment;
  openContextMenu({ kind: 'node', id: 'gate' }, 0, 0);
  assert.equal(contextMenu.target, null);
  appFacts.environment = null as unknown as typeof appFacts.environment;
});
