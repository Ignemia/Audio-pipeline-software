// The levels a room calibration finds are in use at once, so closing the dialog must not undo them.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, resetPage, settle, writes } from './appHarness.ts';

const { cancelNodePopup, openNodePopup } = await import('../src/workstation/wsPopup.ts');
const { calibrateGateRoomFloor } = await import('../src/workstation/gateCalibration.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { nodeStates } = await import('../src/workstation/wsState.ts');

test('Cancel after a room calibration keeps the levels it found', async () => {
  resetPage();
  connection.online = true;
  Object.assign(nodeStates.gate, { thresh: -48, closeThresh: -54 });
  openNodePopup('gate');
  answers['GET /api/nodes/gate'] = {
    data: { params: { thresh: -41.5, closeThresh: -47.5 }, telemetry: { custom_metrics: { calibration_result: 'DONE' } } },
  };
  const awake = setInterval(() => {}, 1000); // the harness lets its timers end the process
  try {
    assert.equal(await calibrateGateRoomFloor(), true);
  } finally {
    clearInterval(awake);
  }
  cancelNodePopup();
  await settle();
  const sent = writes().filter((request) => request.path === '/api/nodes/gate').map((request) => request.body?.params);
  assert.equal(sent.length, 1);
  const { thresh, closeThresh } = sent[0] as { thresh: number; closeThresh: number };
  assert.deepEqual([thresh, closeThresh], [-41.5, -47.5]);
  assert.deepEqual([nodeStates.gate.thresh, nodeStates.gate.closeThresh], [-41.5, -47.5]);
});
