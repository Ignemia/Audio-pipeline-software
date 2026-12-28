// What the entries of the right-click menu do to a node.
import assert from 'node:assert/strict';
import { afterEach, beforeEach, test } from 'node:test';
import { resetPage, settle, writes } from './appHarness.ts';

const { activeNodes, bridge, graphEdges, nodeStates } = await import('../src/workstation/wsState.ts');
const { contextMenu, openContextMenu, runMenuAction } = await import('../src/workstation/contextMenu.ts');

const originalEnvironment = bridge.environment;
afterEach(() => {
  bridge.environment = originalEnvironment;
});

beforeEach(async () => {
  await settle();
  resetPage();
  bridge.online = true;
  activeNodes.add('gate');
  nodeStates.gate.bypassed = false;
  graphEdges.value = [{ fromNode: 'input', toNode: 'gate' }, { fromNode: 'gate', toNode: 'output' }] as typeof graphEdges.value;
});

async function choose(action: 'power' | 'disconnect' | 'remove'): Promise<boolean> {
  openContextMenu({ kind: 'node', id: 'gate' }, 0, 0);
  runMenuAction(action);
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

test('remove takes the node off the graph', async () => {
  await choose('remove');
  assert.equal(activeNodes.has('gate'), false);
});

test('a locked node opens no menu', () => {
  bridge.environment = { implemented_only: true, locked_nodes: ['gate'] } as unknown as typeof bridge.environment;
  openContextMenu({ kind: 'node', id: 'gate' }, 0, 0);
  assert.equal(contextMenu.target, null);
  bridge.environment = null as unknown as typeof bridge.environment;
});
