// The status bar text follows what is monitored, and keeps naming the echo canceller guard.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, settle } from './appHarness.ts';

const { auditionPillText, enterPopupAudition, resetAuditionToMaster } = await import('../src/workstation/wsAudition.ts');
const { activeNodes, bridge, nodeStates } = await import('../src/workstation/wsState.ts');

beforeEach(resetPage);

test('the guard stays named after the app has answered, and goes with the guarded selection', async () => {
  bridge.online = true;
  bridge.monitorEnabled = true;
  bridge.keepAecOnMonitor = true;
  for (const id of ['input', 'aec', 'gate', 'output'] as const) activeNodes.add(id);
  nodeStates.aec.bypassed = false;
  answers['POST /api/audition'] = { data: { mode: 'multi', selected_node_ids: ['input', 'aec', 'gate'] } };
  assert.equal(enterPopupAudition('gate'), true);
  await settle();
  assert.match(auditionPillText.value, /^Chain \(.+\) \(AEC Guard\)$/);
  answers['POST /api/audition'] = { data: { mode: 'output', selected_node_ids: ['output'] } };
  resetAuditionToMaster();
  await settle();
  assert.equal(auditionPillText.value, 'Master Output');
});
