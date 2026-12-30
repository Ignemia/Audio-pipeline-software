// The page connects to the app, keeps asking, falls back from the stream to asking, and stops again.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdNext, resetPage, samples, sentTo, settle } from './appHarness.ts';
import { FakeEventSource, FakeTimers, lastSource } from './fakeEventSource.ts';

const { DSP_HEALTH_POLL_MS, START_RETRY_MS, TELEMETRY_POLL_MS, TELEMETRY_STALE_MS } = await import('../src/constants/pollingConstants.ts');
const page = new EventTarget() as EventTarget & Record<string, unknown>;
Object.assign(page, { hidden: false, getElementById: () => null, querySelector: () => null, querySelectorAll: () => [] });
let repeats = new FakeTimers();
let waits = new FakeTimers();
let frames: (() => void)[] = [];
let nowMs = 1000; // the page's clock: with the real one a slow start would age the values
performance.now = () => nowMs;
Object.assign(globalThis, { document: page, EventSource: FakeEventSource });
Object.assign(window, {
  setInterval: (run: () => void, delayMs: number) => repeats.set(run, delayMs),
  clearInterval: (id: number) => repeats.clear(id),
  requestAnimationFrame: (run: () => void) => frames.push(run),
  cancelAnimationFrame: () => { frames = []; },
});

const { recording } = await import('../src/workstation/abRecording.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { liveValues } = await import('../src/workstation/telemetryFeed.ts');
const { globalState, ui } = await import('../src/workstation/wsState.ts');
const { cancelSettingsDraft, openSettingsDraft, setSettingsDraftBuffer, settingsDraft } = await import('../src/workstation/settingsEdit.ts');
const { STREAM_RETRY_MS } = await import('../src/constants/pollingConstants.ts');
const { engineHealth, pollServerState } = await import('../src/workstation/statePoll.ts');
const { checkTelemetryAge, liveTelemetry } = await import('../src/workstation/telemetryAge.ts');
const { disposeBridge, initBridge } = await import('../src/workstation/wsBridge.ts');
const { denoiseStore } = await import('../src/workstation/denoiseStore.ts');
const { outputRouting, setMasterDestination } = await import('../src/workstation/wsOutputRouting.ts');

const START_READS = ['health', 'devices', 'output-routing', 'state', 'recordings'].map((name) => `GET /api/${name}`);
const SNAPSHOT = 'GET /api/telemetry/snapshot';

/** The next poll of the app's state finds this. */
async function pollFinds(state: Record<string, unknown>): Promise<void> {
  answers['GET /api/state'] = { data: { ...samples['GET /api/state'].data, ...state } };
  await pollServerState();
}

/** The server streams one packet. */
function sendPacket(data: Record<string, unknown>): void {
  lastSource().send('telemetry', JSON.stringify({ v: 1, seq: 1, t_ns: 1, data }));
}

/** The browser draws. */
function draw(): void {
  for (const run of frames.splice(0)) run();
}

beforeEach(() => {
  Object.assign(window, {
    setTimeout: (run: () => void, delayMs: number) => waits.set(run, delayMs),
    clearTimeout: (id: number) => waits.clear(id),
  });
  disposeBridge();
  checkTelemetryAge();
  resetPage();
  repeats = new FakeTimers();
  waits = new FakeTimers();
  frames = [];
  FakeEventSource.opened = [];
  Object.assign(connection, { online: false, isOffline: false });
  recording.recCount = 0;
  engineHealth.voiceDelayMs = 0;
  ui.toast.message = '';
  ui.toast.visible = false;
  for (const key of [...START_READS, SNAPSHOT]) answers[key] = { data: structuredClone(samples[key].data) };
  answers['GET /api/recordings'] = { data: { count: 4, recordings: [] } };
});

test('a start reads the devices, the routing and the state, and then listens', async () => {
  assert.equal(await initBridge(), true);
  for (const key of START_READS) assert.equal(sentTo(key).length, 1, key);
  assert.equal(connection.online, true);
  assert.equal(connection.isHydrating, false);
  assert.equal(recording.recCount, 4);
  assert.equal(globalState.mic, 'Legacy Headset Mic', 'the saved microphone, not the default one');
  assert.deepEqual(repeats.delays(), [DSP_HEALTH_POLL_MS], 'the live values come by stream');
  assert.equal(FakeEventSource.opened.length, 1);
});

test('without an app the page says so and only tries again', async () => {
  for (const answer of [{ isLost: true }, { isRefused: true }]) {
    answers['GET /api/health'] = answer;
    assert.equal(await initBridge(), false);
    assert.equal(connection.online, false);
    assert.equal(connection.isOffline, true);
    assert.equal(engineHealth.dspHealth, null);
    assert.equal(connection.isHydrating, false);
  }
  assert.equal(sentTo('GET /api/state').length, 0);
  assert.deepEqual(repeats.delays(), [START_RETRY_MS]);
  assert.equal(FakeEventSource.opened.length, 0);
});

test('a start whose settings cannot be read is repeated until they are there', async () => {
  let connections = 0;
  globalState.mic = 'Built-in default';
  answers['GET /api/state'] = { isRefused: true };
  assert.equal(await initBridge(() => { connections += 1; }), false);
  assert.deepEqual([connection.online, connection.isOffline, connections], [false, true, 0], 'the defaults are not taken for the settings');
  openSettingsDraft();
  setSettingsDraftBuffer('512');
  await settle();
  repeats.elapse(START_RETRY_MS, false);
  await settle();
  assert.equal(connection.online, false);
  answers['GET /api/state'] = { data: samples['GET /api/state'].data };
  repeats.elapse(START_RETRY_MS, false);
  await settle();
  assert.deepEqual([connection.online, connections], [true, 1]);
  assert.deepEqual([settingsDraft.mic, settingsDraft.buffer], ['Legacy Headset Mic', '512'], 'only the own change stays');
  assert.deepEqual(repeats.delays(), [DSP_HEALTH_POLL_MS]);
  cancelSettingsDraft();
});

test('a page closed during its start stays closed', async () => {
  for (const answer of [{}, { isLost: true }]) {
    const answerHealth = holdNext('GET /api/health');
    const started = initBridge();
    disposeBridge();
    answerHealth(answer);
    assert.equal(await started, false);
    assert.deepEqual([connection.online, repeats.delays(), FakeEventSource.opened.length], [false, [], 0]);
  }
});

test('a second start leaves one regular poll and one stream', async () => {
  await initBridge();
  await initBridge();
  assert.deepEqual(repeats.delays(), [DSP_HEALTH_POLL_MS]);
  assert.deepEqual(FakeEventSource.opened.map(({ isClosed }) => isClosed), [true, false]);
});

test('several packets before the browser draws show only the newest', async () => {
  await initBridge();
  liveValues.latestTelemetry = null;
  connection.isOffline = true;
  sendPacket({ total_dsp_us: 100, output_peak_dbfs: -9 });
  sendPacket({ total_dsp_us: 200, output_peak_dbfs: -6 });
  assert.equal(frames.length, 1);
  assert.equal(liveValues.latestTelemetry, null, 'nothing is shown before the browser draws');
  draw();
  assert.equal(liveValues.dspTimeUs, 200);
  assert.equal(liveValues.outputPeakDb, -6);
  assert.equal(connection.isOffline, false);
  sendPacket({});
  draw();
  assert.equal(liveValues.dspTimeUs, 0);
  assert.ok(liveValues.outputPeakDb <= -120, 'no measured level is silence, not 0 dB');
});

test('a lost stream is replaced by asking until packets come again', async () => {
  answers[SNAPSHOT] = { data: { total_dsp_us: 321, output_peak_dbfs: -12, node_metrics: {} } };
  await initBridge();
  lastSource().fail(true);
  await settle();
  assert.equal(liveValues.dspTimeUs, 321);
  assert.deepEqual(repeats.delays().sort((first, second) => first - second), [TELEMETRY_POLL_MS, DSP_HEALTH_POLL_MS].sort((first, second) => first - second));
  repeats.elapse(TELEMETRY_POLL_MS, false);
  await settle();
  assert.equal(sentTo(SNAPSHOT).length, 2);
  waits.elapse(STREAM_RETRY_MS);
  assert.ok(repeats.delays().includes(TELEMETRY_POLL_MS), 'an open stream alone says nothing');
  sendPacket({});
  assert.deepEqual(repeats.delays(), [DSP_HEALTH_POLL_MS]);
});

test('the last packet of a stopped engine, sent again and again, grows old', async () => {
  const packet = { timestamp_ns: 5_000_000, total_dsp_us: 321, node_metrics: {} };
  answers[SNAPSHOT] = { data: packet };
  await initBridge();
  lastSource().fail(true);
  await settle();
  assert.equal(liveTelemetry.value?.total_dsp_us, 321);
  for (const timestamp_ns of [packet.timestamp_ns, packet.timestamp_ns + 1]) {
    answers[SNAPSHOT] = { data: { ...packet, timestamp_ns } };
    nowMs += TELEMETRY_STALE_MS + 1;
    repeats.elapse(TELEMETRY_POLL_MS, false);
    await settle();
    checkTelemetryAge();
    assert.equal(liveTelemetry.value !== null, timestamp_ns !== packet.timestamp_ns);
    assert.equal(connection.isOffline, false, 'the app itself answers');
  }
});

test('the microphone toasts come once per change', async () => {
  await initBridge();
  await pollFinds({ engine_status: 'RUNNING' });
  assert.equal(ui.toast.message, '', 'a running microphone needs no message');
  await pollFinds({ engine_status: 'INPUT_LOST' });
  assert.match(ui.toast.message, /Microphone stream stopped/);
  assert.equal(ui.toast.variant, 'error');
  ui.toast.message = '';
  await pollFinds({ engine_status: 'INPUT_LOST' });
  assert.equal(ui.toast.message, '', 'the same loss is not told twice');
  await pollFinds({ engine_status: 'RUNNING' });
  assert.match(ui.toast.message, /Microphone reconnected/);
  assert.equal(ui.toast.variant, 'success');
});

test('a microphone switched off after a loss is no reconnection', async () => {
  await initBridge();
  await pollFinds({ engine_status: 'INPUT_LOST' });
  await pollFinds({ engine_status: 'STOPPED' });
  ui.toast.message = '';
  await pollFinds({ engine_status: 'RUNNING' });
  assert.equal(ui.toast.message, '');
});

test('an app that stops answering leaves nothing it said last, until it answers again', async () => {
  const health = { voice_delay_ms: 42, microphone_losses: 3, dsp_health: { degraded: false }, dsp_errors: { count: 0 } };
  await initBridge();
  sendPacket({ total_dsp_us: 100, output_peak_dbfs: -9 });
  draw();
  for (const answer of [{ isLost: true }, { isRefused: true }]) {
    await pollFinds(health);
    assert.deepEqual([engineHealth.voiceDelayMs, engineHealth.microphoneLosses, connection.isOffline], [42, 3, false]);
    assert.notEqual(engineHealth.dspHealth, null);
    assert.equal(liveTelemetry.value?.total_dsp_us, 100);
    answers['GET /api/state'] = answer;
    assert.equal(await pollServerState(), false);
    assert.deepEqual([engineHealth.voiceDelayMs, engineHealth.microphoneLosses, connection.isOffline], [0, null, true]);
    assert.deepEqual([engineHealth.dspHealth, liveTelemetry.value], [null, null]);
    assert.equal(connection.online, true, 'changes are still sent and say themselves when they are lost');
  }
});

test('each poll also asks what noise removal and the virtual input do', async () => {
  await initBridge();
  await settle();
  const denoise = samples['GET /api/denoise/status'].data;
  const routing = samples['GET /api/output-routing'].data;
  for (const [health, state] of [['running', 'streaming'], ['fault', 'failed']]) {
    answers['GET /api/denoise/status'] = { data: { ...denoise, node: { health } } };
    answers['GET /api/output-routing'] = { data: { ...routing, status: { master: { state } } } };
    await pollServerState();
    await settle();
    assert.equal(denoiseStore.status?.node.health, health);
    assert.equal(outputRouting.master?.state, state);
  }
});

/** The next poll finds the virtual input in this state; the message it shows, empty for none. */
async function toldAbout(device: string, state: string, app: Record<string, unknown> = {}): Promise<string> {
  const routing = samples['GET /api/output-routing'].data;
  answers['GET /api/output-routing'] = { data: { ...routing, master_output_device: device, status: { master: { device, state } } } };
  ui.toast.message = '';
  await pollFinds(app);
  await settle();
  return ui.toast.message;
}

test('a virtual input that stops by itself is told once, and once when it runs again', async () => {
  await initBridge();
  assert.equal(await toldAbout('Cable', 'missing'), '', 'it did not run before');
  assert.equal(await toldAbout('Cable', 'streaming'), '');
  for (const state of ['error', 'missing']) {
    assert.match(await toldAbout('Cable', state), /^Others do not hear you: the virtual input "Cable" does not run\./);
    assert.equal(ui.toast.variant, 'error');
    assert.equal(await toldAbout('Cable', state), '');
    assert.match(await toldAbout('Cable', 'streaming'), /"Cable" runs again/);
    assert.equal(await toldAbout('Cable', 'streaming'), '');
  }
});

test('a virtual input that the user changes, or an app that restarts, is no loss', async () => {
  await initBridge();
  await toldAbout('Cable', 'streaming');
  assert.equal(await toldAbout('', 'none'), '', 'switched off');
  await toldAbout('Cable', 'streaming');
  assert.equal(await toldAbout('Other cable', 'missing'), '', 'another one was chosen');
  await toldAbout('Cable', 'streaming');
  assert.equal(await toldAbout('Cable', 'error', { instance: 79 }), 'The app restarted');
  assert.equal(await toldAbout('Cable', 'streaming', { instance: 79 }), '');
  await toldAbout('Cable', 'error', { instance: 79 });
  const routing = answers['GET /api/output-routing'].data ?? {};
  answers['PUT /api/output-routing'] = { data: { ...routing, status: { master: { device: 'Cable', state: 'streaming' } } } };
  await setMasterDestination('Cable');
  assert.equal(await toldAbout('Cable', 'streaming', { instance: 79 }), '', 'the button already said that it works');
});

test('values are live only while packets keep coming', async () => {
  await initBridge();
  // Read through a function: an assertion on the value itself would narrow its type for good.
  const shownTotal = (): number | undefined => liveTelemetry.value?.total_dsp_us;
  sendPacket({ total_dsp_us: 100 });
  draw();
  checkTelemetryAge();
  assert.equal(shownTotal(), 100);
  nowMs += TELEMETRY_STALE_MS + 1;
  checkTelemetryAge();
  assert.equal(liveTelemetry.value, null);
  sendPacket({ total_dsp_us: 200 });
  draw();
  assert.equal(shownTotal(), 200);
});

test('a new process of the app is told once and its settings are read again', async () => {
  await initBridge();
  await pollFinds({ instance: 77 });
  assert.equal(ui.toast.message, 'The app restarted');
  assert.equal(sentTo('GET /api/devices').length, 2);
  ui.toast.message = '';
  await pollFinds({ instance: 77 });
  assert.equal(ui.toast.message, '');
});

test('a restart whose settings cannot be read says so', async () => {
  await initBridge();
  answers['GET /api/state'] = { data: { ...samples['GET /api/state'].data, instance: 78 } };
  const answerPoll = holdNext('GET /api/state');
  const polled = pollServerState();
  answerPoll({ data: { ...samples['GET /api/state'].data, instance: 78 } });
  answers['GET /api/state'] = { isLost: true };
  await polled;
  assert.match(ui.toast.message, /^The app restarted, but its settings could not be read\./);
  assert.equal(ui.toast.variant, 'error');
  await pollFinds({ instance: 78 });
  assert.equal(ui.toast.message, 'The app restarted', 'the next poll reads them');
});

test('a closed page neither listens nor asks', async () => {
  await initBridge();
  sendPacket({ total_dsp_us: 900 });
  disposeBridge();
  draw();
  assert.notEqual(liveValues.dspTimeUs, 900);
  assert.equal(lastSource().isClosed, true);
  assert.deepEqual(repeats.delays(), []);
});
