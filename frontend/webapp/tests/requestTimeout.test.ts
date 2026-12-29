// An app that takes a request and never answers: the user is told, and the polls do not pile up.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { resetPage, settle } from './appHarness.ts';
import { FakeTimers } from './fakeEventSource.ts';

const { CHANGE_TIMEOUT_MS, READ_TIMEOUT_MS } = await import('../src/constants/pollingConstants.ts');
const { apiCall, failureText, fetchData } = await import('../src/workstation/wsHttp.ts');
const { createPoller } = await import('../src/workstation/polling.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { syncGlobalSettings } = await import('../src/workstation/settingsSave.ts');
const { toggleMonitor } = await import('../src/workstation/wsTransport.ts');
const { ui } = await import('../src/workstation/wsState.ts');

/** The limits of the requests sent so far; a test ends one itself. */
const limits: Array<{ afterMs: number; end: () => void }> = [];
AbortSignal.timeout = (afterMs: number): AbortSignal => {
  const control = new AbortController();
  limits.push({ afterMs, end: () => control.abort(new DOMException('signal timed out', 'TimeoutError')) });
  return control.signal;
};

/** Waits until the request is given up. */
const untilGivenUp = (signal: AbortSignal | null | undefined): Promise<never> => new Promise((_, reject) => {
  signal?.addEventListener('abort', () => reject(signal.reason));
});

beforeEach(() => {
  resetPage();
  limits.length = 0;
  connection.online = true;
  ui.toast.message = '';
  globalThis.fetch = (_path, init) => untilGivenUp(init?.signal);
});

test('a change that is never answered is told as lost', async () => {
  const saved = syncGlobalSettings({ app_mode: 'adv' });
  limits[0].end();
  assert.equal(await saved, false);
  assert.equal(limits[0].afterMs, CHANGE_TIMEOUT_MS);
  assert.equal(ui.toast.message, 'The app does not answer. Your change was not saved.');
});

test('an action that is never answered says that the app does not answer', async () => {
  const started = toggleMonitor();
  await settle();
  limits[0].end();
  assert.equal(await started, false);
  assert.equal(ui.toast.message, 'Live monitoring could not be started. The app does not answer.');
});

test('a read that is never answered ends without data', async () => {
  const read = fetchData('/api/state');
  limits[0].end();
  assert.equal(await read, null);
  assert.equal(limits[0].afterMs, READ_TIMEOUT_MS);
});

test('an answer that stops halfway is no refusal', async () => {
  globalThis.fetch = async (_path, init) => ({ ok: true, status: 200, json: () => untilGivenUp(init?.signal) }) as unknown as Response;
  const call = apiCall('PUT', '/api/layout', {});
  await settle();
  limits[0].end();
  await assert.rejects(call, (err) => failureText(err) === 'The app does not answer.');
});

test('a poll waits for the answer before it asks again', async () => {
  const timers = new FakeTimers();
  Object.assign(window, { setInterval: timers.set, clearInterval: timers.clear });
  const open: Array<() => void> = [];
  let asked = 0;
  const poller = createPoller(() => {
    asked += 1;
    return new Promise<void>((done) => open.push(done));
  }, 100);
  /** The interval passes once. */
  const tick = (): void => [...timers.waiting.values()].forEach(({ run }) => run());
  poller.ask();
  poller.start();
  tick();
  tick();
  assert.equal(asked, 1);
  open[0]();
  await settle();
  tick();
  assert.equal(asked, 2);
  poller.stop();
});
