// A change counts as made only when the app says so: by the status of the answer and by its own word.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { resetPage } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { graphEdges, nodeStates, ui } = await import('../src/workstation/wsState.ts');
const { acceptedData, isSuccess } = await import('../src/workstation/wsHttp.ts');
const sync = {
  ...await import('../src/workstation/graphSave.ts'),
  ...await import('../src/workstation/nodeParamQueue.ts'),
  ...await import('../src/workstation/settingsSave.ts'),
};
const { deleteTake } = await import('../src/review/takeLibrary.ts');
const { putOutputRouting } = await import('../src/workstation/wsOutputRouting.ts');
const { syncAudition } = await import('../src/workstation/wsAudition.ts');

const CHANGES: Array<[string, () => Promise<boolean>]> = [
  ['a node', () => sync.syncNodeParams('gate', nodeStates.gate)],
  ['a global setting', () => sync.syncGlobalSettings({ buffer: 256 })],
  ['the card places', () => sync.syncLayout({ node_positions: {} })],
  ['the wiring', () => sync.syncGraphEdges([...graphEdges.value])],
  ['all settings', () => sync.syncFullSettingsSnapshot()],
  ['the output', () => putOutputRouting({ master_output_device: '' })],
  ['what is heard', () => syncAudition(['gate'])],
  ['a deleted take', () => deleteTake('rec_1')],
];

/** Every answer from here on has this status and says this. */
function serverSays(ok: boolean, success: boolean): void {
  globalThis.fetch = (async () => ({ ok, status: ok ? 200 : 500, json: async () => ({ success, message: 'No.', data: {} }) })) as unknown as typeof fetch;
}

beforeEach(() => {
  resetPage();
  connection.online = true;
  connection.isHydrating = false;
  Object.assign(ui.toast, { visible: false, message: '', variant: 'plain' });
});

for (const [name, change] of CHANGES) {
  test(`${name} was not changed when the status or the word of the app says no`, async () => {
    for (const [ok, success] of [[true, false], [false, true]] as const) {
      serverSays(ok, success);
      assert.equal(await change(), false, `status ${ok}, success ${success}`);
    }
  });
}

test('only a yes carries data to take over', () => {
  const answer = (ok: boolean, json: Record<string, unknown> | null) => ({ ok, status: ok ? 200 : 500, json });
  assert.deepEqual(acceptedData(answer(true, { success: true, data: { a: 1 } })), { a: 1 });
  for (const refused of [answer(true, { success: false, data: { a: 1 } }), answer(false, { success: true, data: { a: 1 } }), answer(true, null)]) {
    assert.deepEqual([isSuccess(refused), acceptedData(refused)], [false, null]);
  }
});
