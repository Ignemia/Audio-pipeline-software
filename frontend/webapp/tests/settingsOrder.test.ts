// Whatever replaces all settings reaches the app after the changes the user made before it.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { holdNext, resetPage, settle, writes } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { applyProfile } = await import('../src/workstation/profilesStore.ts');
const { resetAllSettings } = await import('../src/workstation/settingsReset.ts');
const { saveCardPlaces, syncGlobalSettings } = await import('../src/workstation/settingsSave.ts');
const { disconnectNode } = await import('../src/workstation/wsGraph.ts');
const { importSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');

const settingsFile = { size: 2, text: async () => '{}' } as unknown as File;

const LATER: Record<string, () => unknown> = {
  '/api/settings/import': () => importSettingsFile(settingsFile),
  '/api/settings/reset': () => resetAllSettings(),
  '/api/profiles/apply': () => applyProfile('streaming', false),
  '/api/layout': () => saveCardPlaces(),
};

beforeEach(async () => {
  await settle();
  resetPage();
  connection.online = true;
});

/** The addresses of the changes sent so far. */
const sent = (): string[] => writes().map(({ path }) => path);

for (const [address, act] of Object.entries(LATER)) {
  test(`${address} waits for a slow device change and the wires behind it`, async () => {
    const answerDevice = holdNext('PUT /api/global');
    void syncGlobalSettings({ mic: 'Slow mic' });
    disconnectNode('gate');
    void act();
    await settle();
    assert.deepEqual(sent(), ['/api/global']);
    answerDevice();
    await settle();
    assert.deepEqual(sent().slice(0, 3), ['/api/global', '/api/graph/edges', address]);
  });
}
