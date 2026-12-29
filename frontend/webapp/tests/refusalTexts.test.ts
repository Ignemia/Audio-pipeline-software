// What the page says when the app refuses something: its reason, or a sentence of its own.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, resetPage } from './appHarness.ts';

const { syncGlobalSettings } = await import('../src/workstation/settingsSave.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { ui } = await import('../src/workstation/wsState.ts');
const { BrowserAudioMonitorPlayer } = await import('../src/audio/BrowserAudioMonitorPlayer.ts');

/** Just enough of the browser's audio for starting the monitor. */
class SilentContext {
  state = 'running';
  currentTime = 0;
  destination = {};
}

/** Why a monitor stream ends that the app refuses with this answer. */
async function refusalOf(answer: Record<string, unknown>): Promise<string> {
  Object.assign(window, { AudioContext: SilentContext });
  globalThis.fetch = async () => ({ ok: false, status: 403, body: null, json: async () => answer }) as unknown as Response;
  return new Promise((done) => {
    void new BrowserAudioMonitorPlayer().start('/stream', (reason: string) => done(reason));
  });
}

test('a refused setting without a reason says that the app refused it', async () => {
  resetPage();
  connection.online = true;
  answers['PUT /api/global'] = { isRefused: true, message: '' };
  assert.equal(await syncGlobalSettings({ mic: 'Line' }), false);
  assert.equal(ui.toast.message, 'The setting was not saved. The app refused it.');
});

test('a refused monitor stream says the reason the app sends, else the status', async () => {
  assert.equal(await refusalOf({ success: false, message: 'Forbidden origin' }), 'Forbidden origin');
  assert.equal(await refusalOf({}), 'Monitor stream HTTP 403');
});
