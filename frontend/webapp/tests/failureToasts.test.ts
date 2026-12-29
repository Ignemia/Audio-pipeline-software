// A failed action says in plain words what did not happen and why, never the words of the browser.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, resetPage } from './appHarness.ts';

const { resetAllSettings } = await import('../src/workstation/settingsReset.ts');
const { syncGraphEdges } = await import('../src/workstation/graphSave.ts');
const { syncNodeParams } = await import('../src/workstation/nodeParamQueue.ts');
const { putOutputRouting, refreshDevices } = await import('../src/workstation/wsOutputRouting.ts');
const { toggleRecord } = await import('../src/workstation/abRecording.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { nodeStates, ui } = await import('../src/workstation/wsState.ts');

const realFetch = globalThis.fetch;

/** The message after an action that no app answers. */
async function unanswered(action: () => Promise<boolean>): Promise<string> {
  globalThis.fetch = (async () => Promise.reject(new TypeError('Failed to fetch'))) as typeof fetch;
  try {
    assert.equal(await action(), false);
    return ui.toast.message;
  } finally {
    globalThis.fetch = realFetch;
  }
}

test('an action without an answer says that the app does not answer', async () => {
  resetPage();
  connection.online = true;
  assert.equal(await unanswered(() => resetAllSettings()), 'The settings were not reset. The app does not answer.');
  assert.equal(await unanswered(() => putOutputRouting({ master_output_device: 'Cable' })), 'The output was not changed. The app does not answer.');
  assert.equal(await unanswered(() => refreshDevices()), 'The device list was not refreshed. The app does not answer.');
  assert.equal(await unanswered(() => toggleRecord()), 'The recording did not start. The app does not answer.');
});

test('a refused wire and a refused node setting name what was not changed', async () => {
  resetPage();
  connection.online = true;
  answers['POST /api/graph/edges'] = { isRefused: true, message: 'It would run in a circle.' };
  assert.equal(await syncGraphEdges([]), false);
  assert.equal(ui.toast.message, 'The wiring was not changed. It would run in a circle.');
  answers['PUT /api/nodes/gate'] = { isRefused: true, message: '' };
  assert.equal(await syncNodeParams('gate', nodeStates.gate), false);
  assert.equal(ui.toast.message, 'Noise Gate was not changed. The app refused it.');
});
