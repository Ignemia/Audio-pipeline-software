// A change that never reaches the server is said in an error toast, not dropped in silence.
import assert from 'node:assert/strict';
import { afterEach, test } from 'node:test';
import './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { graphEdges, nodeStates, ui } = await import('../src/workstation/wsState.ts');
const sync = {
  ...await import('../src/workstation/graphSave.ts'),
  ...await import('../src/workstation/nodeParamQueue.ts'),
  ...await import('../src/workstation/settingsSave.ts'),
};
const realFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = realFetch;
  Object.assign(ui.toast, { visible: false, message: '', variant: '' });
});

const changes: Array<[string, () => Promise<boolean>]> = [
  ['a wire', () => sync.syncGraphEdges([...graphEdges.value])],
  ['a node switched off', () => sync.syncNodeParams('gate', { ...nodeStates.gate, bypassed: true })],
  ['an audio setting', () => sync.syncGlobalSettings({ buffer: '256' })],
  ['a saved preset', async () => (await sync.sendFullSettings()) !== false],
];

for (const [name, change] of changes) {
  test(`${name} that gets no answer shows an error`, async () => {
    globalThis.fetch = (async () => Promise.reject(new TypeError('Failed to fetch'))) as typeof fetch;
    connection.online = true;
    assert.equal(await change(), false);
    assert.equal(ui.toast.visible, true);
    assert.equal(ui.toast.message, 'The app does not answer. Your change was not saved.');
    assert.equal(ui.toast.variant, 'error');
  });
}

/** Make every request from here on fail. */
function loseServer(): void {
  globalThis.fetch = (async () => Promise.reject(new TypeError('Failed to fetch'))) as typeof fetch;
  connection.online = true;
}

test('a preview that gets no answer does not claim a lost change', async () => {
  loseServer();
  assert.equal(await sync.syncNodeParams('hpf', nodeStates.hpf, true), false);
  assert.equal(ui.toast.message, 'The app does not answer.');
  assert.equal(ui.toast.variant, 'error');
});

test('a preview that fails after a save keeps the message about the save', async () => {
  loseServer();
  await sync.syncGlobalSettings({ mic: 'Line' });
  await sync.syncNodeParams('input', nodeStates.input, true);
  assert.equal(ui.toast.message, 'The app does not answer. Your change was not saved.');
});
