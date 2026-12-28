// Filters that are not implemented stay locked in normal mode too.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { activeNodes, bridge, graphEdges, isNodeLocked } = await import('../src/workstation/wsState.ts');
const { addNode, connectNodes } = await import('../src/workstation/wsGraph.ts');
const { applyEnvironmentState } = await import('../src/workstation/wsBridge.ts');

test('a locked filter cannot be added, wired or monitored without the test environment', () => {
  const originalEnvironment = bridge.environment;
  bridge.generalMonitorIds.add('anc_input');
  applyEnvironmentState({ implemented_only: false, locked_nodes: ['anc_filter', 'anc_input'] } as unknown as typeof bridge.environment);
  const wired = graphEdges.value.length;
  assert.equal(isNodeLocked('anc_input'), true);
  assert.equal(bridge.generalMonitorIds.has('anc_input'), false);
  addNode('anc_input');
  assert.equal(activeNodes.has('anc_input'), false);
  assert.equal(connectNodes('input', 'pin-out', 'anc_filter', 'pin-in-main'), false);
  assert.equal(graphEdges.value.length, wired);
  bridge.environment = originalEnvironment;
});
