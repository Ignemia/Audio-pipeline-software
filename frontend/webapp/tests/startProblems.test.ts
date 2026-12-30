// What went wrong at the start of the app reaches the user: a message once, and No Sound for as long as it lasts.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { nextTick } from 'vue';
import { answers, resetPage, samples, settle } from './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const stored = new Map<string, string>();
Object.assign(window, {
  localStorage: { getItem: (key: string) => stored.get(key) ?? null, setItem: (key: string, value: string) => stored.set(key, value) },
});
const { default: RaAppStatusBar } = await import('../src/components/RaAppStatusBar.vue');
const { connection, setOffline } = await import('../src/workstation/connection.ts');
const { showSettingsNotice } = await import('../src/workstation/settingsNotice.ts');
const { loadInitialState, noteServerGone, pollServerState } = await import('../src/workstation/statePoll.ts');
const { showToast } = await import('../src/workstation/toast.ts');
const { ui } = await import('../src/workstation/wsState.ts');

const NO_MIC = 'Audio engine did not start: no microphone';

/** The app answers its state with these warnings and this engine. */
function appSays(warnings: string[], engineStatus = 'RUNNING'): void {
  const state = { ...samples['GET /api/state'].data, dsp_health: { degraded: false }, engine_status: engineStatus };
  answers['GET /api/state'] = { data: { ...state, settings_status: { warnings } } };
}

/** The message that the next poll shows; empty for none. */
async function toldByPoll(...warnings: string[]): Promise<string> {
  ui.toast.message = '';
  appSays(warnings);
  await pollServerState();
  return ui.toast.message;
}

beforeEach(() => {
  resetPage();
  connection.online = true;
});

test('the start tells the notice and the warnings in one message, and only once', async () => {
  const status = { notice: 'Your settings were updated.', warnings: [NO_MIC, 'Your settings were updated.'] };
  answers['GET /api/settings'] = { data: { settings_status: status } };
  assert.equal(await showSettingsNotice(), true);
  assert.deepEqual([ui.toast.message, ui.toast.variant], [`Your settings were updated. ${NO_MIC}.`, 'error']);
  assert.equal(await showSettingsNotice(), false);
  assert.deepEqual(JSON.parse(stored.get('ra.settings.warnings') ?? ''), status.warnings, 'a reload does not repeat them');
});

test('a warning is told when it is new, and again after it was gone', async () => {
  await toldByPoll();
  assert.equal(await toldByPoll(NO_MIC), `${NO_MIC}.`);
  assert.equal(await toldByPoll(NO_MIC), '');
  assert.equal(await toldByPoll(NO_MIC, 'Another one.'), 'Another one.');
  assert.equal(await toldByPoll(), '');
  assert.equal(await toldByPoll(NO_MIC), `${NO_MIC}.`);
  assert.equal(await toldByPoll('a', 'b', 'c', 'd', 'e'), 'a. b. c. And 2 more.');
});

test('a plain message waits for a start warning, an error does not', async () => {
  await toldByPoll();
  await toldByPoll(NO_MIC);
  showToast('Settings saved', 'success');
  assert.deepEqual([ui.toast.message, ui.toast.variant], [`${NO_MIC}.`, 'error'], 'a click does not take it away');
  appSays([]);
  await pollServerState();
  assert.deepEqual([ui.toast.visible, ui.toast.message], [true, 'Settings saved'], 'the microphone is back');
  await toldByPoll(NO_MIC);
  showToast('Settings saved', 'success');
  showToast('It failed', 'error');
  assert.equal(ui.toast.message, 'It failed');
  await pollServerState();
  assert.equal(ui.toast.message, 'It failed', 'what waited is older than the error');
  await toldByPoll(NO_MIC, 'Another one.');
  appSays([]);
  await pollServerState();
  assert.equal(ui.toast.visible, false, 'nothing waited');
});

test('a warning stays readable in the status bar until it is no longer true', async () => {
  const { page, unmount } = mountComponent(RaAppStatusBar);
  const pill = page.find('#ra-dsp-health-pill');
  /** The text of the entry after this answer of the app; its explanation has to hold every warning. */
  const seen = async (warnings: string[], engineStatus?: string): Promise<string> => {
    appSays(warnings, engineStatus);
    await pollServerState();
    showToast('Settings saved', 'success');
    await nextTick();
    for (const warning of warnings) assert.ok((pill.attr('aria-description') ?? '').includes(warning), warning);
    return pill.textContent;
  };
  assert.equal(await seen([NO_MIC, 'Another one.']), 'Notice');
  assert.ok(pill.matches('.is-warn'));
  assert.equal(await seen([NO_MIC], 'ERROR'), 'No Sound', 'what is worse comes first');
  assert.equal(await seen([]), 'All OK');
  assert.doesNotMatch(pill.attr('title') ?? '', /no microphone/);
  unmount();
});

test('a chosen virtual input that does not run is a notice, with the reason', async () => {
  const { page, unmount } = mountComponent(RaAppStatusBar);
  const pill = page.find('#ra-dsp-health-pill');
  /** The text of the entry while the virtual input is in this state. */
  const seen = async (device: string, state: string, errors = 0, engineStatus = 'RUNNING'): Promise<string> => {
    appSays([], engineStatus);
    Object.assign(answers['GET /api/state'].data ?? {}, { dsp_errors: { count: errors } });
    answers['GET /api/output-routing'] = { data: { master_output_device: device, status: { master: { device, state, message: 'It was unplugged' } } } };
    await pollServerState();
    await settle();
    return pill.textContent;
  };
  assert.equal(await seen('Cable', 'streaming'), 'All OK');
  for (const state of ['error', 'missing']) {
    assert.equal(await seen('Cable', state), 'Notice');
    assert.match(pill.attr('aria-description') ?? '', /Others do not hear you: the virtual input "Cable".*\nIt was unplugged$/);
  }
  assert.equal(await seen('Cable', 'missing', 3), 'Notice', 'errors that are over are less than nobody hearing you');
  assert.equal(await seen('Cable', 'missing', 0, 'ERROR'), 'No Sound');
  assert.equal(await seen('', 'none'), 'All OK', 'none is chosen');
  unmount();
});

test('the status bar says that the page connects, and later that the app does not answer', async () => {
  Object.assign(connection, { isConnecting: true, isOffline: true });
  const { page } = mountComponent(RaAppStatusBar);
  const live = page.find('#ra-live-telemetry-text');
  assert.equal(live.textContent, 'Connecting…');
  noteServerGone();
  await nextTick();
  assert.equal(live.textContent, 'The app does not answer');
  assert.match(live.find('#ra-no-answer').attr('title') ?? '', /start it again/);
  setOffline(false);
  await nextTick();
  assert.match(live.textContent, /^Output/);
});

test('a screen reader hears once that the app stops answering, and once that it answers again', async () => {
  Object.assign(connection, { isConnecting: true, isOffline: true });
  const { page, unmount } = mountComponent(RaAppStatusBar);
  const news = page.find('#ra-status-news');
  assert.equal(news.attr('role'), 'status');
  /** What is said after this. */
  const said = async (change: () => unknown): Promise<string> => {
    await change();
    await nextTick();
    return news.textContent;
  };
  appSays([]);
  assert.equal(await said(pollServerState), '', 'a start without a problem says nothing');
  for (let round = 0; round < 2; round++) {
    assert.equal(await said(noteServerGone), 'The app does not answer.');
    assert.equal(await said(pollServerState), 'The app answers again.');
  }
  unmount();
});

test('a screen reader hears each new state of the health mark once, without the count', async () => {
  noteServerGone();
  const { page, unmount } = mountComponent(RaAppStatusBar);
  const news = page.find('#ra-status-news');
  /** What the spoken line holds after the app reports this. */
  const said = async (report: Record<string, unknown>, engineStatus?: string): Promise<string> => {
    appSays([], engineStatus);
    Object.assign(answers['GET /api/state'].data ?? {}, report);
    await pollServerState();
    await settle();
    return news.textContent;
  };
  /** The report of an app with these filters switched off. */
  const failing = (count: number, ...nodes: string[]): Record<string, unknown> => ({ dsp_health: { degraded: true, bypassed_nodes: nodes }, dsp_errors: { count } });
  assert.equal(await said(failing(8, 'gate')), 'The app answers again. Status: Filter problem.');
  assert.equal(await said({}), 'Status: All OK.');
  assert.equal(await said(failing(8, 'gate')), 'Status: Filter problem.');
  assert.equal(await said(failing(16, 'gate', 'hpf')), 'Status: Filter problem.');
  for (const count of [16, 17]) assert.equal(await said({ dsp_errors: { count } }), 'Status: Errors.');
  assert.equal(await said({}, 'ERROR'), 'Status: No Sound.');
  unmount();
});

test('an engine that could not start is no healthy one, for as long as that lasts', async () => {
  const { page } = mountComponent(RaAppStatusBar);
  /** What the status bar says about the filters. */
  const label = async (): Promise<string> => {
    await nextTick();
    return page.find('#ra-dsp-health-label').textContent;
  };
  appSays([], 'ERROR');
  await loadInitialState();
  assert.equal(await label(), 'No Sound');
  assert.match(page.find('#ra-dsp-health-pill').attr('aria-description') ?? '', /nobody hears you.*Settings/);
  await pollServerState();
  assert.equal(await label(), 'No Sound');
  appSays([]);
  await pollServerState();
  assert.equal(await label(), 'All OK');
  appSays([], 'ERROR');
  await pollServerState();
  noteServerGone();
  assert.notEqual(await label(), 'No Sound', 'an app that is gone says nothing about its sound');
});
