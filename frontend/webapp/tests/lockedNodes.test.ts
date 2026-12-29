// Filters that are not implemented stay locked in normal mode too.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import './appHarness.ts';

const { appFacts, isNodeLocked } = await import('../src/workstation/appFacts.ts');
const { listening } = await import('../src/workstation/wsAudition.ts');
const { activeNodes, graphEdges, ui } = await import('../src/workstation/wsState.ts');
const { addBlockedReason, addNode, connectNodes } = await import('../src/workstation/wsGraph.ts');
const { applyEnvironmentState } = await import('../src/workstation/settingsHydration.ts');

test('a locked filter cannot be added, wired or monitored without the test environment', () => {
  const originalEnvironment = appFacts.environment;
  listening.generalMonitorIds.add('anc_input');
  applyEnvironmentState({ implemented_only: false, locked_nodes: ['anc_filter', 'anc_input'] } as unknown as typeof appFacts.environment);
  const wired = graphEdges.value.length;
  assert.equal(isNodeLocked('anc_input'), true);
  assert.equal(listening.generalMonitorIds.has('anc_input'), false);
  addNode('anc_input');
  assert.equal(activeNodes.has('anc_input'), false);
  assert.equal(ui.toast.message, 'ANC Mic Input is locked: it is not implemented yet.');
  assert.equal(connectNodes('input', 'pin-out', 'anc_filter', 'pin-in-main'), false);
  assert.equal(graphEdges.value.length, wired);
  appFacts.environment = originalEnvironment;
});

test('the add node menu says what the ANC Filter needs first', () => {
  assert.equal(addBlockedReason('anc_filter')?.menu, 'Add the ANC Mic Input first.');
});

test('no style changes a locked card or its button under the pointer', () => {
  const stylus = createRequire(import.meta.url)('stylus');
  const file = new URL('../src/styles/workstation.styl', import.meta.url);
  const css: string = stylus(readFileSync(file, 'utf8')).set('filename', fileURLToPath(file)).render();
  assert.match(css, /\.ra-node\.is-locked/);
  assert.doesNotMatch(css, /\.(ra-node|ra-monitor-btn)\.is-locked[^,{}\n]*:hover/);
});
